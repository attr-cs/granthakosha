"""Shared helpers for the Granthakosha OCR pilot (stdlib + pymupdf for rendering).

Everything the OCR pilot writes lives under catalog/ocr/:
  queue.jsonl        candidate items (image-only / low-OCR / broken candidates)
  meta/<id>.json.gz  raw Internet Archive metadata for every queued item
  text/<id>.txt.gz   OCR text, pages separated by form feed (\\f), page-aligned
  results.jsonl      one result record per processed item (append-only, resumable)
  tmp/               single-PDF download + page images (deleted after each item)
  logs/              run logs
  manifest.json      counts / bytes / disk usage
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OCR_DIR = ROOT / "catalog" / "ocr"
TEXT_DIR = OCR_DIR / "text"
META_DIR = OCR_DIR / "meta"
TMP_DIR = OCR_DIR / "tmp"
LOG_DIR = OCR_DIR / "logs"
QUEUE_PATH = OCR_DIR / "queue.jsonl"
RESULTS_PATH = OCR_DIR / "results.jsonl"
MANIFEST_PATH = OCR_DIR / "manifest.json"
QUEUE_MANIFEST_PATH = OCR_DIR / "queue_manifest.json"
SELFTEST_PATH = OCR_DIR / "validator_selftest.json"

for _d in (OCR_DIR, TEXT_DIR, META_DIR, TMP_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; OCR pilot; metadata + text only)"
TOOLS_DIR = Path(os.environ.get("GRANTHAKOSHA_OCR_TOOLS", str(Path.home() / ".capy" / "work" / "ocr-tools")))
TESS_DIR = TOOLS_DIR / "tess"
TESS_EXE = TESS_DIR / "tesseract.exe"
TESSDATA_DIR = TESS_DIR / "tessdata"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str, logfile: str = "pilot.log") -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / logfile).open("a", encoding="utf-8") as f:
            f.write(f"{now_iso()} {msg}\n")
    except Exception:
        pass


def find_tesseract() -> str | None:
    cands = []
    if os.environ.get("TESSERACT_EXE"):
        cands.append(os.environ["TESSERACT_EXE"])
    cands.append(str(TESS_EXE))
    w = shutil.which("tesseract")
    if w:
        cands.append(w)
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def read_jsonl(path: Path):
    if not path.exists():
        return
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue


def append_jsonl(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def gzip_write_text(path: Path, text: str) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(text.encode("utf-8", errors="replace"))
    os.replace(tmp, path)
    return path.stat().st_size


def gzip_write_json(path: Path, obj) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    os.replace(tmp, path)
    return path.stat().st_size


def gzip_read_text(path: Path) -> str:
    with gzip.open(path, "rb") as f:
        return f.read().decode("utf-8", errors="replace")


def http_get(url: str, timeout: int = 45, retries: int = 3, headers: dict | None = None, backoff: float = 1.5) -> bytes:
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404, 410):
                raise
            if attempt < retries:
                time.sleep(backoff * (2**attempt))
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < retries:
                time.sleep(backoff * (2**attempt))
    raise last  # type: ignore[misc]


def http_json(url: str, timeout: int = 45, retries: int = 3, headers: dict | None = None):
    return json.loads(http_get(url, timeout=timeout, retries=retries, headers=headers).decode("utf-8", errors="replace"))


def ia_metadata(identifier: str, timeout: int = 40, retries: int = 3) -> dict:
    return http_json(f"https://archive.org/metadata/{urllib.parse.quote(identifier)}", timeout=timeout, retries=retries)


def ia_download_url(identifier: str, filename: str) -> str:
    return f"https://archive.org/download/{urllib.parse.quote(identifier)}/{urllib.parse.quote(filename, safe='')}"


def download_file(url: str, dest: Path, timeout: int = 90, retries: int = 3, max_bytes: int | None = None) -> dict:
    """Stream a URL to disk. Returns {ok, bytes, expected, sha256, seconds, error}."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                expected = r.headers.get("Content-Length")
                expected = int(expected) if expected and expected.isdigit() else None
                if max_bytes and expected and expected > max_bytes:
                    return {"ok": False, "bytes": 0, "expected": expected, "sha256": None, "seconds": 0.0, "error": f"too_large:{expected}"}
                h = hashlib.sha256()
                n = 0
                with dest.open("wb") as f:
                    while True:
                        chunk = r.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        h.update(chunk)
                        n += len(chunk)
                        if max_bytes and n > max_bytes:
                            f.close()
                            dest.unlink(missing_ok=True)
                            return {"ok": False, "bytes": n, "expected": expected, "sha256": None, "seconds": round(time.time() - t0, 2), "error": f"too_large:{n}"}
                return {
                    "ok": True,
                    "bytes": n,
                    "expected": expected,
                    "sha256": h.hexdigest(),
                    "seconds": round(time.time() - t0, 2),
                    "error": None if (expected is None or n == expected) else f"size_mismatch:{n}/{expected}",
                }
        except Exception as e:  # noqa: BLE001
            last_err = e
            dest.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(2.0 * (2**attempt))
    return {"ok": False, "bytes": 0, "expected": None, "sha256": None, "seconds": 0.0, "error": f"{type(last_err).__name__}: {last_err}"}


DEVANAGARI_RE = re.compile(r"[\u0900-\u097f]")
COMMON_PUNCT = set(".,;:!?()[]{}<>\"'`~@#$%^&*_-+=/\\|।॥·•–—‘’“”…₹°")


def _is_dev(c: str) -> bool:
    return "\u0900" <= c <= "\u097f"


def _is_dev_mark(c: str) -> bool:
    return _is_dev(c) and unicodedata.category(c).startswith("M")


def text_metrics(text: str) -> dict:
    """Character-level quality metrics used for OCR assessment and _djvu.txt triage.

    Devanagari vowel signs (matras, Unicode Mn/Mc) count as letters, not garbage.
    devanagari_ratio / ascii_ratio are shares of Devanagari vs Latin letters (sum to 1).
    """
    if not text:
        return {
            "chars": 0, "nonspace": 0, "letters": 0, "devanagari": 0, "ascii_letters": 0,
            "digits": 0, "words": 0, "letter_ratio": 0.0, "devanagari_ratio": 0.0,
            "ascii_ratio": 0.0, "avg_word_len": 0.0, "garbage_ratio": 0.0,
        }
    nonspace = [c for c in text if not c.isspace()]
    dev = sum(1 for c in nonspace if _is_dev(c))
    asc = sum(1 for c in nonspace if c.isascii() and c.isalpha())
    letters = sum(1 for c in nonspace if c.isalpha() or _is_dev_mark(c))
    digits = sum(1 for c in nonspace if c.isdigit())
    words = [w for w in re.split(r"\s+", text) if w]
    word_chars = sum(len(w) for w in words)
    garbage = sum(1 for c in nonspace if not (c.isalpha() or c.isdigit() or _is_dev_mark(c) or c in COMMON_PUNCT))
    n = max(1, len(nonspace))
    alpha_total = max(1, dev + asc)
    return {
        "chars": len(text),
        "nonspace": len(nonspace),
        "letters": letters,
        "devanagari": dev,
        "ascii_letters": asc,
        "digits": digits,
        "words": len(words),
        "letter_ratio": round(letters / n, 3),
        "devanagari_ratio": round(dev / alpha_total, 3),
        "ascii_ratio": round(asc / alpha_total, 3),
        "avg_word_len": round(word_chars / max(1, len(words)), 2),
        "garbage_ratio": round(garbage / n, 3),
    }


def djvu_sample_quality(metrics: dict, size: int | None) -> str:
    """Classify an existing _djvu.txt sample as ok / low / tiny."""
    if size is not None and size < 8000:
        return "tiny"
    if metrics["nonspace"] < 150:
        return "tiny"
    if metrics["letter_ratio"] < 0.6 or metrics["avg_word_len"] < 2.0 or metrics["garbage_ratio"] > 0.12:
        return "low"
    return "ok"


def http_get_prefix(url: str, nbytes: int = 8192, timeout: int = 20, retries: int = 1, headers: dict | None = None) -> bytes:
    """Fetch at most nbytes from a URL (Range request, but never reads more than nbytes)."""
    h = {"User-Agent": UA, "Accept": "*/*", "Range": f"bytes=0-{nbytes - 1}"}
    if headers:
        h.update(headers)
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(nbytes)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < retries:
                time.sleep(1.0)
    raise last  # type: ignore[misc]


def dir_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for p in path.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            pass
    return total


def human_bytes(n: int | float) -> str:
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} TB"
