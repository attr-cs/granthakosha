#!/usr/bin/env python3
"""Harvest the Mahabharata (Kisari Mohan Ganguli English translation, 1883-1896) from mahabharataonline.com.

The live site's 18 parva index pages (translation/index1.php .. index18.php) list every section
(mahabharata_01000.php ... mahabharata_18NNN.php, with 12a/12b/12c and 13a/13b sub-parvas for
the Santi and Anusasana Parvas). The live section pages themselves now return 404, so each
section is fetched from the Internet Archive Wayback Machine snapshot (nearest snapshot to
2018-09-10, raw `id_` form). The original URL is kept as source_url and the snapshot URL as
download_url.

Output (Granthakosha source raw contract):
  catalog/raw/mahabharata/items.jsonl      one item per section
  catalog/raw/mahabharata/text/<id>.txt.gz readable text
  catalog/raw/mahabharata/manifest.json
  catalog/raw/mahabharata/README.md
  catalog/raw/mahabharata/cache/<file>.json  resumable cache
  catalog/raw/mahabharata/harvest.log

Usage:
  python pipeline/sources/mahabharata/harvest.py                  # all sections + build
  python pipeline/sources/mahabharata/harvest.py --workers 8
  python pipeline/sources/mahabharata/harvest.py --limit 5        # smoke test
  python pipeline/sources/mahabharata/harvest.py --build-only
  python pipeline/sources/mahabharata/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "catalog" / "raw" / "mahabharata"
CACHE_DIR = RAW_DIR / "cache"
TEXT_DIR = RAW_DIR / "text"
ITEMS_PATH = RAW_DIR / "items.jsonl"
MANIFEST_PATH = RAW_DIR / "manifest.json"
LOG_PATH = RAW_DIR / "harvest.log"

SOURCE = "mahabharata"
LIVE_BASE = "https://www.mahabharataonline.com/translation"
WAYBACK_TS = "20180910"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

_print_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    with _print_lock:
        print(line, flush=True)
        try:
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


_rate_lock = threading.Lock()
_rate_state = {"next": 0.0}
MIN_INTERVAL = 1.2  # seconds between requests to the Wayback Machine (shared across workers)


def _throttle() -> None:
    with _rate_lock:
        now = time.time()
        wait = _rate_state["next"] - now
        if wait > 0:
            time.sleep(wait)
        _rate_state["next"] = max(now, _rate_state["next"]) + MIN_INTERVAL


def http_get(url: str, retries: int = 8, timeout: int = 60, accept: str = "*/*") -> tuple[bytes, str]:
    """Return (body, final_url). Follows redirects manually to capture the final URL.
    Throttled globally; honours Retry-After on 429 and backs off hard."""
    last = None
    for attempt in range(retries + 1):
        _throttle()
        try:
            cur = url
            for _ in range(6):
                req = urllib.request.Request(cur, headers={"User-Agent": UA, "Accept": accept})
                try:
                    with urllib.request.urlopen(req, timeout=timeout) as r:
                        return r.read(), r.geturl()
                except urllib.error.HTTPError as e:
                    if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                        cur = urllib.parse.urljoin(cur, e.headers["Location"])
                        continue
                    raise
            raise RuntimeError("too many redirects")
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                raise
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.replace(".", "", 1).isdigit() else 15.0 * (attempt + 1)
                time.sleep(min(wait, 90.0) + 1.0)
            else:
                time.sleep(min(5.0 * (2 ** attempt), 60.0))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(5.0 * (2 ** attempt), 60.0))
    raise RuntimeError(f"get failed {url}: {last}")


def clean_html(frag: str) -> str:
    s = frag
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</p\s*>", "\n\n", s)
    s = re.sub(r"(?i)<p[^>]*>", "", s)
    s = re.sub(r"(?i)</h[1-6]\s*>", "\n", s)
    s = re.sub(r"(?i)<h[1-6][^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ").replace("\r", "").replace("\ufeff", "")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    out: list[str] = []
    for ln in lines:
        if ln == "" and (not out or out[-1] == ""):
            continue
        out.append(ln)
    return "\n".join(out).strip()


def parse_section(page: str, file: str, label: str, parva: int, parva_name: str) -> dict:
    title_m = re.search(r"<title>(.*?)</title>", page, flags=re.S | re.I)
    page_title = html.unescape(title_m.group(1)).strip() if title_m else ""
    start = page.find('<div class="row" style="margin-left:2px">')
    if start < 0:
        start = page.find('<div class="col-md-6">')
    region = page[start:] if start >= 0 else page
    # cut at the bottom navigation / ads / scripts
    cuts = []
    for pat in ["<script", '<ins class="adsbygoogle"', "Previous Page", "Next Page"]:
        j = region.find(pat)
        if j > 0:
            cuts.append(j)
    if cuts:
        region = region[: min(cuts)]
    # headings (site uses <font ...>TITLE</font></h1>)
    headings = [clean_html(m.group(1)) for m in re.finditer(r'<font[^>]*color="#c00000"[^>]*>(.*?)</font>', region, flags=re.S | re.I)]
    headings = [h for h in headings if h]
    # paragraphs
    paras = []
    for m in re.finditer(r"<p[^>]*>(.*?)</p>", region, flags=re.S | re.I):
        t = clean_html(m.group(1))
        if t:
            paras.append(t)
    # any leftover text outside <p> (e.g. text after headings)
    if not paras:
        t = clean_html(region)
        if t:
            paras = [t]
    body = "\n\n".join(paras).strip()
    return {
        "file": file,
        "parva": parva,
        "parva_name": parva_name,
        "label": label,
        "page_title": page_title,
        "headings": headings,
        "paragraphs": paras,
        "text": body,
        "fetched_at": now_iso(),
    }


def load_index() -> list[dict]:
    cp = CACHE_DIR / "_index.json"
    if cp.exists():
        try:
            return json.loads(cp.read_text(encoding="utf-8"))
        except Exception:
            pass
    sections: list[dict] = []
    for n in range(1, 19):
        url = f"{LIVE_BASE}/index{n}.php"
        body, _ = http_get(url)
        page = body.decode("utf-8", errors="replace")
        pm = re.search(r"Book\s*\n?\s*(\d+)\s*:\s*([^<\n]+)", page)
        parva_name = html.unescape(pm.group(2)).strip() if pm else f"Parva {n}"
        seen = set()
        for m in re.finditer(r'<a\s+href="(mahabharata_[^"]+\.php)"[^>]*>(.*?)</a>', page, flags=re.S | re.I):
            f = m.group(1)
            if f in seen:
                continue
            seen.add(f)
            label = clean_html(m.group(2)).replace("\n", " ").strip()
            sections.append({"parva": n, "parva_name": parva_name, "file": f, "label": label, "order": len(sections)})
        log(f"index{n}: {parva_name} -> {len(seen)} sections")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(sections, ensure_ascii=False, indent=1), encoding="utf-8")
    return sections


def cache_path(file: str) -> Path:
    return CACHE_DIR / (file.replace(".php", "") + ".json")


def harvest_one(sec: dict) -> str:
    cp = cache_path(sec["file"])
    if cp.exists():
        try:
            d = json.loads(cp.read_text(encoding="utf-8"))
            if d.get("text"):
                return "cached"
        except Exception:
            pass
    original = f"{LIVE_BASE}/{sec['file']}"
    wb = f"https://web.archive.org/web/{WAYBACK_TS}id_/http://www.mahabharataonline.com/translation/{sec['file']}"
    body, final_url = http_get(wb, accept="text/html,*/*")
    page = body.decode("utf-8", errors="replace")
    if "Section" not in page and "MAHABHARATA" not in page.upper() and len(page) < 2000:
        raise RuntimeError(f"suspicious page len={len(page)} for {sec['file']}")
    rec = parse_section(page, sec["file"], sec["label"], sec["parva"], sec["parva_name"])
    rec["original_url"] = original
    rec["wayback_url"] = final_url
    wm = re.search(r"/web/(\d{14})", final_url)
    rec["wayback_timestamp"] = wm.group(1) if wm else None
    if not rec["text"]:
        raise RuntimeError(f"no text parsed for {sec['file']} (len={len(page)})")
    tmp = cp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, cp)
    return "fetched"


def gzip_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)


def render_text(rec: dict) -> str:
    lines = [f"Mahabharata — {rec['parva_name']} — {rec['label']} (Ganguli translation)",
             f"Original URL: {rec['original_url']}",
             f"Wayback snapshot: {rec['wayback_url']}",
             f"Fetched: {rec['fetched_at']}", ""]
    if rec.get("headings"):
        lines.append("=== Headings ===")
        lines.extend(rec["headings"])
        lines.append("")
    lines.append("=== Text ===")
    lines.append(rec["text"])
    return "\n".join(lines).rstrip() + "\n"


def build(sections: list[dict]) -> dict:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    missing = []
    text_bytes = 0
    for sec in sections:
        cp = cache_path(sec["file"])
        if not cp.exists():
            missing.append(sec["file"])
            continue
        rec = json.loads(cp.read_text(encoding="utf-8"))
        stem = sec["file"].replace(".php", "")
        tid = f"mahabharata_ganguli_{stem}"
        tp = TEXT_DIR / f"{tid}.txt.gz"
        gzip_write(tp, render_text(rec))
        text_bytes += tp.stat().st_size
        item = {
            "source": SOURCE,
            "source_item_id": f"mahabharata:ganguli:{stem}",
            "source_url": rec["original_url"],
            "download_url": rec["wayback_url"],
            "text_path": f"text/{tid}.txt.gz",
            "title": f"Mahabharata — {rec['parva_name']} — {rec['label']} (Ganguli translation)",
            "title_sa": None,
            "author": "Vyasa (traditional attribution)",
            "commentator": None,
            "translator": "Kisari Mohan Ganguli",
            "editor": None,
            "publisher": "mahabharataonline.com (Wayback Machine snapshot)",
            "year": "1883-1896",
            "language": "en",
            "script": "Latin",
            "pages": None,
            "license": "public domain",
            "rights": "Kisari Mohan Ganguli translation (1883-1896), public domain; text from mahabharataonline.com via Internet Archive Wayback Machine.",
            "metadata": {
                "raw": {
                    "parva": rec["parva"],
                    "parva_name": rec["parva_name"],
                    "file": rec["file"],
                    "label": rec["label"],
                    "page_title": rec["page_title"],
                    "headings": rec["headings"],
                    "paragraph_count": len(rec["paragraphs"]),
                    "original_url": rec["original_url"],
                    "wayback_url": rec["wayback_url"],
                    "wayback_timestamp": rec.get("wayback_timestamp"),
                    "fetched_at": rec["fetched_at"],
                }
            },
        }
        items.append(item)
    with ITEMS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    manifest = {
        "source": SOURCE,
        "generated_at": now_iso(),
        "count": len(items),
        "expected": len(sections),
        "missing": missing[:200],
        "missing_count": len(missing),
        "bytes": {"items_jsonl": ITEMS_PATH.stat().st_size, "text_gz": text_bytes},
        "notes": "Mahabharata, Kisari Mohan Ganguli English translation (1883-1896), 18 parvas, one item per section. Live mahabharataonline.com section pages return 404; sections fetched from Internet Archive Wayback Machine snapshots (nearest to 2018-09-10).",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    sections = load_index()
    cached = sum(1 for s in sections if cache_path(s["file"]).exists())
    if args.status:
        print(json.dumps({"expected": len(sections), "cached": cached, "missing": len(sections) - cached}))
        return 0
    if args.build_only:
        m = build(sections)
        log(f"build: {m['count']} items missing={m['missing_count']} bytes={m['bytes']}")
        return 0
    todo = [s for s in sections if not cache_path(s["file"]).exists()]
    if args.limit:
        todo = todo[: args.limit]
    log(f"start: expected={len(sections)} cached={cached} todo={len(todo)} workers={args.workers}")
    t0 = time.time()
    done = 0
    errors = 0
    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(harvest_one, s): s for s in todo}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    fut.result()
                    done += 1
                    if done % 25 == 0 or done == len(todo):
                        rate = done / max(time.time() - t0, 0.01)
                        log(f"progress {done}/{len(todo)} {rate:.2f} sections/s errors={errors}")
                except Exception as e:  # noqa: BLE001
                    errors += 1
                    log(f"ERROR {s['file']}: {e}")
    m = build(sections)
    log(f"done: items={m['count']} missing={m['missing_count']} errors={errors} elapsed={time.time()-t0:.1f}s")
    return 0 if not m["missing_count"] else 1


if __name__ == "__main__":
    sys.exit(main())
