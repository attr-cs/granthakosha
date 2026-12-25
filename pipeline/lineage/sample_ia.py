#!/usr/bin/env python3
"""Sample Internet Archive metadata for lineage extraction.

Writes normalized items (Source raw contract) to
  data/lineage-extracted/sample/items.jsonl
with resumable cursor state in sample/state.json and a log in
data/lineage-extracted/logs/sample.log.

This is a *sample* for the lineage extractor, not the full IA harvest
(the data thread owns catalog/raw/).  The extractor also reads
catalog/raw/*/items.jsonl and catalog/raw/*.jsonl when present.

Usage:
  python pipeline/lineage/sample_ia.py                 # resume / finish sample
  python pipeline/lineage/sample_ia.py --max-items 5000
  python pipeline/lineage/sample_ia.py --status
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "lineage-extracted" / "sample"
OUT_PATH = OUT_DIR / "items.jsonl"
STATE_PATH = OUT_DIR / "state.json"
MANIFEST_PATH = OUT_DIR / "manifest.json"
LOG_PATH = ROOT / "data" / "lineage-extracted" / "logs" / "sample.log"

UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; lineage metadata sample)"
SCRAPE_URL = "https://archive.org/services/search/v1/scrape"
FIELDS = (
    "identifier,title,creator,date,year,language,publisher,subject,description,"
    "collection,mediatype,volume,contributor,notes,rights,licenseurl,imagecount"
)

COMMENT_TERMS = (
    "bhashya OR bhasya OR tika OR teeka OR tippani OR vyakhya OR vartika OR varttika "
    "OR dipika OR deepika OR commentary OR commentaries OR vyakhyana OR vritti OR tippan "
    "OR panjika OR manjari OR prakasha OR prabha OR kaumudi OR chandrika OR viveka "
    "OR vivecana OR vichara OR bodhini OR subodhini OR ratnavali OR kusumanjali "
    "OR anuvad OR anuwad OR sahit OR savyakhya OR satika OR sateeka OR translated OR translation"
)
CORE_TERMS = (
    "gita OR geeta OR upanishad OR upanisad OR ramayana OR ramayan OR mahabharata OR mahabharat "
    "OR purana OR puranam OR veda OR vedas OR rigveda OR yajurveda OR samaveda OR atharvaveda "
    "OR brahmasutra OR \"brahma sutra\" OR yogasutra OR \"yoga sutra\" OR nyaya OR mimamsa "
    "OR vedanta OR shankara OR sankara OR ramanuja OR madhva OR bhagavata OR tantra OR stotra "
    "OR sahasranama OR smriti OR grihya OR shrauta OR dharmashastra"
)
EDITOR_TERMS = (
    "\"translated by\" OR \"translation by\" OR \"edited by\" OR \"critically edited\" "
    "OR \"with english translation\" OR \"with hindi translation\" OR \"english translation\" "
    "OR \"hindi translation\" OR \"translated into english\" OR \"with commentary\" "
    "OR \"commentary by\" OR \"sanskrit text\""
)

# (name, query, cap) — cap is max items written for that query (0 = no cap).
QUERIES = [
    ("jaigyan_commentary", f"collection:JaiGyan AND title:({COMMENT_TERMS})", 0),
    ("jaigyan_core", f"collection:JaiGyan AND title:({CORE_TERMS})", 0),
    ("jaigyan_editors", f"collection:JaiGyan AND title:({EDITOR_TERMS})", 0),
    ("san_outside", "language:san AND NOT collection:JaiGyan", 18000),
    (
        "hindu_subject_outside",
        "(subject:(hinduism OR vedas OR vedic OR upanishad OR upanishads OR purana OR puranas "
        "OR tantra OR ramayana OR mahabharata OR bhashya OR stotra OR shaivism OR vaishnavism "
        "OR shaktism OR smriti) OR title:(bhashya OR tika OR commentary OR upanishad OR ramayana "
        "OR mahabharata OR purana OR vedas OR gita)) AND NOT collection:JaiGyan "
        "AND NOT collection:digitallibraryindia",
        18000,
    ),
]

_print_lock = threading.Lock()
_log_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    with _print_lock:
        print(line, flush=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _log_lock:
        with LOG_PATH.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"{now_iso()} {msg}\n")


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"queries": {}, "updated_at": None}


def save_state(state: dict) -> None:
    state["updated_at"] = now_iso()
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, STATE_PATH)


def http_json(url: str, timeout: int = 150, retries: int = 4) -> dict:
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", errors="replace"))
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < retries:
                time.sleep(2.0 * (2**attempt))
    raise RuntimeError(f"request failed: {last}")


def as_text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, list):
        parts = [str(x).strip() for x in v if x is not None and str(x).strip()]
        return "; ".join(parts) if parts else None
    s = str(v).strip()
    return s or None


def has_devanagari(s: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in s)


def normalize_item(doc: dict, query: str, harvested_at: str) -> dict | None:
    ident = doc.get("identifier")
    if not ident:
        return None
    title = as_text(doc.get("title")) or ident
    year = doc.get("year")
    if year is None and doc.get("date"):
        import re

        m = re.search(r"(1[0-9]{3}|20[0-2][0-9])", str(doc.get("date")))
        year = m.group(1) if m else None
    pages = doc.get("imagecount")
    try:
        pages = int(pages) if pages is not None else None
    except Exception:
        pages = None
    return {
        "source": "internet_archive",
        "source_item_id": f"ia:{ident}",
        "source_url": f"https://archive.org/details/{ident}",
        "download_url": None,
        "title": title,
        "title_sa": title if has_devanagari(title) else None,
        "author": None,
        "commentator": None,
        "translator": None,
        "editor": None,
        "publisher": as_text(doc.get("publisher")),
        "year": str(year) if year is not None else None,
        "language": as_text(doc.get("language")),
        "script": None,
        "pages": pages,
        "license": as_text(doc.get("licenseurl")),
        "rights": as_text(doc.get("rights")),
        "metadata": {"raw": doc, "query": query, "harvested_at": harvested_at},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-items", type=int, default=0, help="stop after this many new items this run")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    state = load_state()
    state.setdefault("queries", {})
    for name, q, cap in QUERIES:
        st = state["queries"].setdefault(
            name,
            {"q": q, "cap": cap, "cursor": None, "done": False, "items": 0, "errors": 0,
             "started_at": None, "finished_at": None, "total": None},
        )
        st["q"] = q
        st["cap"] = cap

    if args.status:
        for name, _, _ in QUERIES:
            st = state["queries"][name]
            print(f"{name}: items={st['items']} cap={st['cap']} done={st['done']} errors={st['errors']} total={st['total']}")
        n = sum(1 for _ in OUT_PATH.open(encoding="utf-8")) if OUT_PATH.exists() else 0
        print(f"items.jsonl: {n} lines, {OUT_PATH.stat().st_size if OUT_PATH.exists() else 0} bytes")
        return 0

    seen: set[str] = set()
    if OUT_PATH.exists():
        with OUT_PATH.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    sid = rec.get("source_item_id")
                    if sid:
                        seen.add(sid)
                except Exception:
                    continue
    log(f"sample start: {len(seen)} existing items, {sum(1 for s in state['queries'].values() if not s['done'])} queries pending")

    lock = threading.Lock()
    stop = threading.Event()
    new_count = [0]
    t0 = time.time()
    last_report = [time.time()]

    def flush(recs: list[dict]) -> None:
        if not recs:
            return
        with OUT_PATH.open("a", encoding="utf-8", newline="\n") as f:
            for rec in recs:
                f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            f.flush()

    def run_query(name: str) -> None:
        st = state["queries"][name]
        if st.get("done") or stop.is_set():
            return
        if not st.get("started_at"):
            st["started_at"] = now_iso()
        fails = 0
        while not stop.is_set():
            if st.get("cap") and st["items"] >= st["cap"]:
                st["done"] = True
                st["finished_at"] = now_iso()
                st["note"] = "cap reached"
                with lock:
                    save_state(state)
                log(f"{name}: cap {st['cap']} reached")
                return
            params = {"q": st["q"], "fields": FIELDS, "count": 10000}
            if st.get("cursor"):
                params["cursor"] = st["cursor"]
            url = SCRAPE_URL + "?" + urllib.parse.urlencode(params)
            try:
                d = http_json(url)
            except Exception as e:  # noqa: BLE001
                fails += 1
                with lock:
                    st["errors"] = st.get("errors", 0) + 1
                    save_state(state)
                log(f"ERROR {name}: {e} (fail {fails})")
                if fails >= 4:
                    return
                time.sleep(2 * (2**fails))
                continue
            fails = 0
            items = d.get("items") or []
            cursor = d.get("cursor")
            ts = now_iso()
            recs = []
            with lock:
                if st.get("total") is None and d.get("total") is not None:
                    st["total"] = d.get("total")
                for doc in items:
                    rec = normalize_item(doc, st["q"], ts)
                    if not rec:
                        continue
                    sid = rec["source_item_id"]
                    if sid in seen:
                        continue
                    if st.get("cap") and st["items"] + len(recs) >= st["cap"]:
                        break
                    seen.add(sid)
                    recs.append(rec)
                flush(recs)
                st["items"] = st.get("items", 0) + len(recs)
                st["cursor"] = cursor
                new_count[0] += len(recs)
                if not cursor or not items:
                    st["done"] = True
                    st["finished_at"] = now_iso()
                save_state(state)
                if args.max_items and new_count[0] >= args.max_items:
                    stop.set()
                if time.time() - last_report[0] > 10:
                    last_report[0] = time.time()
                    rate = new_count[0] / max(time.time() - t0, 1)
                    log(f"progress: +{new_count[0]} new ({rate:.0f}/s) — {name} {st['items']}/{st.get('total') or '?'}")
            if st.get("done"):
                log(f"{name}: done ({st['items']} items, total {st.get('total')})")
                return

    pending = [name for name, _, _ in QUERIES if not state["queries"][name].get("done")]
    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, len(pending) or 1))) as ex:
        futs = {ex.submit(run_query, name): name for name in pending}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                log(f"worker error {futs[f]}: {e}")

    with lock:
        save_state(state)
    total_lines = 0
    with OUT_PATH.open("r", encoding="utf-8", errors="replace") as f:
        for _ in f:
            total_lines += 1
    manifest = {
        "source": "internet_archive",
        "generated_at": now_iso(),
        "count": total_lines,
        "bytes": OUT_PATH.stat().st_size if OUT_PATH.exists() else 0,
        "queries": [
            {"name": n, "q": state["queries"][n]["q"], "items": state["queries"][n]["items"],
             "total": state["queries"][n].get("total"), "done": state["queries"][n]["done"],
             "errors": state["queries"][n].get("errors", 0)}
            for n, _, _ in QUERIES
        ],
        "notes": "Sample of Internet Archive metadata for lineage extraction (not the full harvest; data thread owns catalog/raw/).",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"sample finished: {total_lines} items, {manifest['bytes']} bytes, +{new_count[0]} this run in {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
