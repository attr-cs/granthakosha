#!/usr/bin/env python3
"""Harvest the Vedabase JSON API (vedabase.cc/api/v1) — Śrīla Prabhupāda's books as structured JSON.

API (open, no key, CORS): https://vedabase.cc/api/v1/
  GET /books                          list of books (code, title, type, languages)
  GET /books/{code}/toc?lang=en       whole tree of a book (10 requests/min)
  GET /verse/{ref}?lang=en            one verse: devanagari, verse_text, synonyms, translation,
                                      purport, prev, next, references, url (120 verse requests/min)

Every leaf of every book's table of contents is fetched (English) and cached as JSON, then
assembled into the Granthakosha source raw contract:

  catalog/raw/vedabase/items.jsonl      one item per verse / section
  catalog/raw/vedabase/text/<id>.txt.gz readable text (devanagari, transliteration, synonyms, translation, purport)
  catalog/raw/vedabase/manifest.json
  catalog/raw/vedabase/README.md
  catalog/raw/vedabase/cache/...        resumable JSON cache (toc + one file per verse)
  catalog/raw/vedabase/harvest.log

Priority order: Bhagavad-gītā, the smaller books, then Śrīmad-Bhāgavatam and Caitanya-caritāmṛta
(the two long books). The harvest is resumable at any point; --build-only assembles whatever is cached.

Usage:
  python pipeline/sources/vedabase/harvest.py                  # all books (resumes)
  python pipeline/sources/vedabase/harvest.py --workers 3
  python pipeline/sources/vedabase/harvest.py --book bg --book iso
  python pipeline/sources/vedabase/harvest.py --limit 20       # smoke test
  python pipeline/sources/vedabase/harvest.py --build-only
  python pipeline/sources/vedabase/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "catalog" / "raw" / "vedabase"
CACHE_DIR = RAW_DIR / "cache"
TEXT_DIR = RAW_DIR / "text"
ITEMS_PATH = RAW_DIR / "items.jsonl"
MANIFEST_PATH = RAW_DIR / "manifest.json"
LOG_PATH = RAW_DIR / "harvest.log"

SOURCE = "vedabase"
BASE = "https://vedabase.cc/api/v1"
UA = "Granthakosha/1.0 (open catalog of Hindu and Vedic texts; vedabase.cc JSON API harvest)"
AUTHOR = "A.C. Bhaktivedanta Swami Prabhupada"
RIGHTS = ("Texts are the works of Śrīla Prabhupāda, offered by vedabase.cc for educational and devotional purposes; "
          "cite vedabase.cc and do not alter the text; not offered for commercial use without permission.")

# Priority order: BG, smaller books, then the two long books.
BOOK_ORDER = ["bg", "iso", "noi", "bbd", "ej", "ekc", "kb", "lcfl", "lob", "nod", "owk", "pop", "poy", "pqpa",
              "rv", "ssr", "tlc", "tqk", "ttp", "krp", "sb", "cc"]

_print_lock = threading.Lock()
_rate_lock = threading.Lock()
_rate_state = {"next_ok": 0.0}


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


def cache_path(name: str) -> Path:
    return CACHE_DIR / f"{name}.json"


def ref_to_name(ref: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", ref).strip("_")


def load_cached(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_cached(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def api_get(url: str, retries: int = 6, timeout: int = 45):
    """GET JSON with 429 Retry-After handling and backoff."""
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.replace(".", "", 1).isdigit() else 5.0
                time.sleep(min(wait + 0.5, 30.0))
                continue
            if e.code == 404:
                raise
            time.sleep(1.5 * (2 ** attempt))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"api failed {url}: {last}")


def get_books() -> list[dict]:
    cp = cache_path("_books")
    d = load_cached(cp)
    if d is None:
        d = api_get(f"{BASE}/books")
        save_cached(cp, d)
    return d["books"]


def get_toc(code: str) -> dict:
    cp = cache_path(f"toc_{code}")
    d = load_cached(cp)
    if d is None:
        d = api_get(f"{BASE}/books/{code}/toc?lang=en")
        save_cached(cp, d)
        time.sleep(6.5)
    return d


def flatten_toc(node: dict, out: list[dict], path: list[str]) -> None:
    children = node.get("children") or []
    if not children:
        if node.get("ref"):
            out.append({"ref": node["ref"], "title": node.get("title"), "label": node.get("label"), "path": " > ".join(path)})
        return
    for ch in children:
        title = ch.get("title")
        flatten_toc(ch, out, path + ([title] if title else []))


def book_leaves(code: str) -> list[dict]:
    toc = get_toc(code)
    out: list[dict] = []
    flatten_toc(toc, out, [toc.get("title") or code])
    return out


def harvest_ref(ref: str) -> str:
    cp = cache_path(f"verse_{ref_to_name(ref)}")
    if cp.exists():
        d = load_cached(cp)
        if d is not None and d.get("ref"):
            return "cached"
    url = f"{BASE}/verse/{ref}?lang=en"
    d = api_get(url)
    if not isinstance(d, dict) or not d.get("ref"):
        raise RuntimeError(f"unexpected response for {ref}")
    save_cached(cp, d)
    return "fetched"


def gzip_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".gz.tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)


def render_text(rec: dict, book_title: str, leaf_title: str | None) -> str:
    lines = [f"{book_title} — {rec.get('ref')}" + (f" — {leaf_title}" if leaf_title else "")]
    lines.append(f"Page: {rec.get('url')}")
    lines.append(f"API: {BASE}/verse/{rec.get('ref')}?lang=en")
    lines.append("")
    if rec.get("devanagari"):
        lines += ["=== Devanagari ===", rec["devanagari"], ""]
    if rec.get("verse_text"):
        lines += ["=== Verse text (transliteration) ===", rec["verse_text"], ""]
    if rec.get("synonyms"):
        lines += ["=== Synonyms ===", rec["synonyms"], ""]
    if rec.get("translation"):
        lines += ["=== Translation ===", rec["translation"], ""]
    if rec.get("purport"):
        lines += ["=== Purport ===", rec["purport"], ""]
    if rec.get("document"):
        lines += ["=== Document ===", json.dumps(rec["document"], ensure_ascii=False, indent=1), ""]
    return "\n".join(lines).rstrip() + "\n"


def build(books: list[dict], order: list[str]) -> dict:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    book_titles = {b["code"]: b["title"] for b in books}
    items = []
    counts: dict[str, int] = {}
    missing: list[str] = []
    text_bytes = 0
    for code in order:
        if code not in book_titles:
            continue
        try:
            leaves = book_leaves(code)
        except Exception as e:  # noqa: BLE001
            log(f"toc missing for {code}: {e}")
            continue
        for leaf in leaves:
            ref = leaf["ref"]
            cp = cache_path(f"verse_{ref_to_name(ref)}")
            rec = load_cached(cp)
            if rec is None:
                missing.append(ref)
                continue
            counts[code] = counts.get(code, 0) + 1
            tid = f"vedabase_{ref_to_name(ref)}"
            tp = TEXT_DIR / f"{tid}.txt.gz"
            gzip_write(tp, render_text(rec, book_titles.get(code, code), leaf.get("title")))
            text_bytes += tp.stat().st_size
            label = leaf.get("label") or ref.split("/", 1)[-1]
            title = f"{book_titles.get(code, code)} {label}" + (f" — {leaf['title']}" if leaf.get("title") and leaf.get("title") != label else "")
            langs = ["en"]
            if rec.get("devanagari"):
                langs.append("sa")
            item = {
                "source": SOURCE,
                "source_item_id": f"vedabase:{ref}",
                "source_url": rec.get("url") or f"https://vedabase.cc/{ref}/",
                "download_url": f"{BASE}/verse/{ref}?lang=en",
                "text_path": f"text/{tid}.txt.gz",
                "title": title,
                "title_sa": None,
                "author": AUTHOR,
                "commentator": AUTHOR if rec.get("purport") else None,
                "translator": AUTHOR if rec.get("translation") else None,
                "editor": None,
                "publisher": "Bhaktivedanta Book Trust (vedabase.cc)",
                "year": None,
                "language": ", ".join(langs),
                "script": "Devanagari, Latin" if rec.get("devanagari") else "Latin",
                "pages": None,
                "license": "unknown",
                "rights": RIGHTS,
                "metadata": {
                    "raw": {
                        "book": code,
                        "book_title": book_titles.get(code),
                        "ref": ref,
                        "leaf_title": leaf.get("title"),
                        "leaf_label": leaf.get("label"),
                        "toc_path": leaf.get("path"),
                        "record": rec,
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
        "counts_by_book": counts,
        "missing_count": len(missing),
        "missing_sample": missing[:100],
        "bytes": {"items_jsonl": ITEMS_PATH.stat().st_size, "text_gz": text_bytes},
        "notes": "Vedabase JSON API (vedabase.cc/api/v1), English: every TOC leaf of Śrīla Prabhupāda's books (Bhagavad-gītā As It Is, Śrīmad-Bhāgavatam, Caitanya-caritāmṛta, and 19 smaller books). One item per verse/section with devanagari, transliteration, synonyms, translation and purport.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--book", action="append", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    books = get_books()
    codes = [b["code"] for b in books if b["code"] not in ("letters", "transcripts")]
    order = [c for c in BOOK_ORDER if c in codes] + [c for c in codes if c not in BOOK_ORDER]
    if args.book:
        order = [c for c in order if c in args.book]
    leaves: list[dict] = []
    for code in order:
        try:
            ls = book_leaves(code)
        except Exception as e:  # noqa: BLE001
            log(f"ERROR toc {code}: {e}")
            continue
        for leaf in ls:
            leaf["book"] = code
        leaves.extend(ls)
    cached = sum(1 for l in leaves if cache_path(f"verse_{ref_to_name(l['ref'])}").exists())
    if args.status:
        print(json.dumps({"leaves": len(leaves), "cached": cached, "missing": len(leaves) - cached}))
        return 0
    if args.build_only:
        m = build(books, order)
        log(f"build: {m['count']} items {m['counts_by_book']} missing={m['missing_count']} bytes={m['bytes']}")
        return 0
    todo = [l for l in leaves if not cache_path(f"verse_{ref_to_name(l['ref'])}").exists()]
    if args.limit:
        todo = todo[: args.limit]
    log(f"start: books={order} leaves={len(leaves)} cached={cached} todo={len(todo)} workers={args.workers}")
    t0 = time.time()
    done = 0
    errors = 0
    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(harvest_ref, l["ref"]): l for l in todo}
            for fut in as_completed(futs):
                l = futs[fut]
                try:
                    fut.result()
                    done += 1
                    if done % 50 == 0 or done == len(todo):
                        rate = done / max(time.time() - t0, 0.01)
                        log(f"progress {done}/{len(todo)} {rate*60:.0f}/min errors={errors}")
                except Exception as e:  # noqa: BLE001
                    errors += 1
                    log(f"ERROR {l['ref']}: {e}")
    m = build(books, order)
    log(f"done: items={m['count']} {m['counts_by_book']} missing={m['missing_count']} errors={errors} elapsed={time.time()-t0:.1f}s")
    return 0 if not m["missing_count"] else 1


if __name__ == "__main__":
    sys.exit(main())
