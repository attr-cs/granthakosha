#!/usr/bin/env python3
"""Harvest Internet Archive metadata (JaiGyan books + digitallibraryindia + subject/language queries).

Writes the source raw contract:
  catalog/raw/ia/items.jsonl   (one JSON object per line: source, source_item_id, source_url, ... metadata.raw)
  catalog/raw/ia/state.json    (per-leaf cursor state — resumable)
  catalog/raw/ia/manifest.json
  catalog/raw/ia/README.md

Streaming, resumable, logged to harvest_log. Government gazettes (identifier:in.gazette*,
~846k periodical issues inside JaiGyan) are excluded as out of scope for the Hindu/Vedic catalog.

Leaves are a static balanced partition of the identifier space (no slow count queries):
each leaf is a scrape query; the scrape API reports `total` and a `cursor` for pagination.

Usage:
  python pipeline/harvest_ia.py                  # full harvest (resumes if interrupted)
  python pipeline/harvest_ia.py --max-items 5000 # smoke test / small batch
  python pipeline/harvest_ia.py --status
"""
from __future__ import annotations

import argparse
import string
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    RAW, append_jsonl, first, get_db, http_json, load_json, log_harvest, now_iso, save_json, upsert_source, year_from,
)

SOURCE_ID = "internet_archive"
RAW_DIR = RAW / "ia"
OUT_PATH = RAW_DIR / "items.jsonl"
STATE_PATH = RAW_DIR / "state.json"
MANIFEST_PATH = RAW_DIR / "manifest.json"
# `description` and other long text fields are omitted from the bulk scrape: including
# `description` makes IA's scrape API ~7x slower (26s vs 4s per 10k items). Titles,
# subjects, language, collection, publisher, year, size and downloads are kept; full
# metadata for any item remains available via https://archive.org/metadata/<id>.
FIELDS = (
    "identifier,title,creator,date,year,language,mediatype,collection,subject,"
    "downloads,item_size,publisher"
)
SCRAPE_URL = "https://archive.org/services/search/v1/scrape"
WORKERS = 12
PAGE_SIZE = 5000
ALNUM = string.digits + string.ascii_lowercase

JAIGYAN = "collection:JaiGyan AND NOT identifier:in.gazette*"
SUBJECT_Q = (
    "(subject:(hinduism OR vedas OR vedic OR upanishad OR upanishads OR purana OR puranas "
    "OR tantra OR ramayana OR mahabharata OR sanskrit OR shaivism OR vaishnavism OR shaktism "
    "OR smriti OR stotra OR bhashya) OR language:san) AND NOT collection:JaiGyan"
)
LANG_SAN_Q = "language:san AND NOT collection:JaiGyan"
DLI_OUT_Q = "collection:digitallibraryindia AND NOT collection:JaiGyan"


def build_leaf_plan() -> list[tuple[str, str, str]]:
    """Return list of (leaf_key, base_id, query). Static balanced partition."""
    leaves: list[tuple[str, str, str]] = []
    base = "jaigyan_books"
    # 1) DLI 2015 identifiers: in.ernet.dli.2015.<digit> (split 3* by second digit)
    for d in string.digits:
        q = f"{JAIGYAN} AND identifier:in.ernet.dli.2015.{d}*"
        if d == "3":
            for d2 in string.digits:
                leaves.append((f"{base}::in.ernet.dli.2015.3{d2}", base, f"{JAIGYAN} AND identifier:in.ernet.dli.2015.3{d2}*"))
        else:
            leaves.append((f"{base}::in.ernet.dli.2015.{d}", base, q))
    # 2) in.gov.* (government gazettes / tribal reports / IGNCA docs) are excluded as
    #    out-of-scope government documents, like in.gazette*. Note: queries combining
    #    `identifier:in* AND NOT identifier:in.ernet*` with a prefix take ~30 min/request
    #    on IA's search backend, so they are not used.
    # 3) dli.* identifiers
    for ch in ALNUM:
        leaves.append((f"{base}::dli.{ch}", base, f"{JAIGYAN} AND identifier:dli.{ch}*"))
    # 4) other dl* identifiers
    leaves.append((f"{base}::dl_other", base, f"{JAIGYAN} AND identifier:dl* AND NOT identifier:dli.*"))
    # 5) all other first-char buckets
    for ch in ALNUM:
        if ch in ("i", "d"):
            continue
        leaves.append((f"{base}::{ch}", base, f"{JAIGYAN} AND identifier:{ch}*"))
    # 6) catch-all for anything not covered by the first-char buckets
    all_nots = " OR ".join(f"identifier:{ch}*" for ch in ALNUM)
    leaves.append((f"{base}::~rest", base, f"{JAIGYAN} AND NOT ({all_nots})"))
    # 7) digitallibraryindia outside JaiGyan (expected 0)
    leaves.append(("dli_outside_jaigyan::_", "dli_outside_jaigyan", DLI_OUT_Q))
    # 8) Hindu subject query outside JaiGyan, split by first char
    for ch in ALNUM:
        leaves.append((f"subject_hindu_outside_jaigyan::{ch}", "subject_hindu_outside_jaigyan", f"{SUBJECT_Q} AND identifier:{ch}*"))
    all_nots2 = " OR ".join(f"identifier:{ch}*" for ch in ALNUM)
    leaves.append(("subject_hindu_outside_jaigyan::~rest", "subject_hindu_outside_jaigyan", f"{SUBJECT_Q} AND NOT ({all_nots2})"))
    # 9) language:san outside JaiGyan
    leaves.append(("language_san_outside_jaigyan::_", "language_san_outside_jaigyan", LANG_SAN_Q))
    return leaves


BASE_QUERIES = [
    ("jaigyan_books", JAIGYAN),
    ("dli_outside_jaigyan", DLI_OUT_Q),
    ("subject_hindu_outside_jaigyan", SUBJECT_Q),
    ("language_san_outside_jaigyan", LANG_SAN_Q),
]

_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def scrape_page(q: str, cursor: str | None, count: int = PAGE_SIZE) -> dict:
    params = {"q": q, "fields": FIELDS, "count": count}
    if cursor:
        params["cursor"] = cursor
    url = SCRAPE_URL + "?" + urllib.parse.urlencode(params)
    return http_json(url, timeout=35, retries=1)


def to_contract_item(it: dict, query: str, ts: str) -> dict | None:
    if not isinstance(it, dict):
        return None
    ident = it.get("identifier")
    if not ident:
        return None
    return {
        "source": SOURCE_ID,
        "source_item_id": ident,
        "source_url": f"https://archive.org/details/{ident}",
        "download_url": f"https://archive.org/download/{ident}",
        "title": first(it.get("title")),
        "author": first(it.get("creator")),
        "publisher": first(it.get("publisher")),
        "year": year_from(it.get("year"), it.get("date")),
        "language": first(it.get("language")),
        "license": first(it.get("licenseurl")),
        "rights": first(it.get("rights")),
        "metadata": {"raw": it, "query": query, "harvested_at": ts},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-items", type=int, default=0, help="stop after this many new items (smoke test)")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    state = load_json(STATE_PATH, default={}) or {}
    leaves = state.setdefault("leaves", {})

    if args.status:
        done = [l for l in leaves.values() if l.get("done")]
        print(f"leaves: {len(leaves)} total, {len(done)} done, {sum(l.get('items', 0) for l in leaves.values()):,} items")
        for base_id, _ in BASE_QUERIES:
            ls = [l for l in leaves.values() if l.get("base") == base_id]
            print(f"  {base_id}: {len(ls)} leaves, {sum(1 for l in ls if l.get('done'))} done, {sum(l.get('items', 0) for l in ls):,} items")
        return 0

    for key, base_id, q in build_leaf_plan():
        if key not in leaves:
            leaves[key] = {
                "base": base_id, "q": q, "cursor": None, "done": False, "items": 0,
                "errors": 0, "started_at": None, "finished_at": None, "total": None,
            }
    state["updated_at"] = now_iso()
    save_json(STATE_PATH, state)

    t0 = time.time()
    pending = [k for k, l in leaves.items() if not l.get("done")]
    log(f"{len(pending)} pending leaves, {len(leaves)} total")

    lock = threading.Lock()
    stop = threading.Event()
    new_items = [0]
    last_report = [time.time()]
    start_items = sum(l.get("items", 0) for l in leaves.values())

    def save_state() -> None:
        state["updated_at"] = now_iso()
        save_json(STATE_PATH, state)

    def process_leaf(key: str) -> None:
        leaf = leaves[key]
        if leaf.get("done") or stop.is_set():
            return
        if not leaf.get("started_at"):
            leaf["started_at"] = now_iso()
        fails = 0
        while not stop.is_set():
            try:
                d = scrape_page(leaf["q"], leaf.get("cursor"))
            except Exception as e:  # noqa: BLE001
                fails += 1
                with lock:
                    leaf["errors"] = leaf.get("errors", 0) + 1
                    save_state()
                log(f"ERROR {key}: {e} (fail {fails})")
                if fails >= 6:
                    return
                time.sleep(min(2 * fails, 8))
                continue
            fails = 0
            if not isinstance(d, dict):
                with lock:
                    leaf["errors"] = leaf.get("errors", 0) + 1
                    save_state()
                log(f"ERROR {key}: unexpected response type {type(d).__name__}")
                fails += 1
                if fails >= 6:
                    return
                time.sleep(2)
                continue
            items = d.get("items") or []
            cursor = d.get("cursor")
            if leaf.get("total") is None and d.get("total") is not None:
                leaf["total"] = d.get("total")
            ts = now_iso()
            recs = []
            for it in items:
                rec = to_contract_item(it, leaf["q"], ts)
                if rec:
                    recs.append(rec)
            with lock:
                if recs:
                    append_jsonl(OUT_PATH, recs)
                leaf["items"] = leaf.get("items", 0) + len(recs)
                seen = leaf.setdefault("seen_cursors", [])
                if cursor and cursor in seen:
                    # cursor cycle (IA sometimes loops after a stale resume) -> stop leaf
                    leaf["done"] = True
                    leaf["finished_at"] = now_iso()
                    leaf["cursor"] = None
                else:
                    leaf["cursor"] = cursor
                    if cursor:
                        seen.append(cursor)
                        if len(seen) > 60:
                            del seen[:20]
                total = leaf.get("total")
                if total and leaf["items"] >= total:
                    leaf["done"] = True
                    leaf["finished_at"] = now_iso()
                if not cursor or not items:
                    leaf["done"] = True
                    leaf["finished_at"] = now_iso()
                new_items[0] += len(recs)
                save_state()
                if args.max_items and new_items[0] >= args.max_items:
                    stop.set()
                if time.time() - last_report[0] > 15:
                    last_report[0] = time.time()
                    total = start_items + new_items[0]
                    rate = new_items[0] / max(time.time() - t0, 1)
                    done_n = sum(1 for l in leaves.values() if l.get("done"))
                    log(f"progress: {total:,} items ({new_items[0]:,} new, {rate:.0f}/s, {done_n}/{len(leaves)} leaves) — {key}")
            if leaf.get("done"):
                return

    for pass_no in (1, 2):
        pending = [k for k, l in leaves.items() if not l.get("done")]
        if not pending or stop.is_set():
            break
        log(f"pass {pass_no}: {len(pending)} leaves")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(process_leaf, k): k for k in pending}
            for f in as_completed(futs):
                try:
                    f.result()
                except Exception as e:  # noqa: BLE001
                    log(f"worker error {futs[f]}: {e}")

    save_state()
    total_items = sum(l.get("items", 0) for l in leaves.values())
    done = sum(1 for l in leaves.values() if l.get("done"))
    log(f"harvest finished: {total_items:,} items across {len(leaves)} leaves ({done} done) in {time.time()-t0:.0f}s")

    conn = get_db()
    for key, leaf in leaves.items():
        if leaf.get("items", 0) == 0 and not leaf.get("done"):
            continue
        log_harvest(
            conn, SOURCE_ID, leaf["q"], leaf.get("cursor"), leaf.get("items", 0),
            leaf.get("errors", 0), leaf.get("started_at") or now_iso(), leaf.get("finished_at") or now_iso(),
        )
    upsert_source(
        conn, SOURCE_ID, "Internet Archive", "https://archive.org", "archive",
        license_="mixed (per item: metadata.raw.rights / licenseurl)",
        notes="JaiGyan books (excluding in.gazette* periodicals) + digitallibraryindia + Hindu subject/language queries outside JaiGyan",
        item_count=total_items, last_harvested_at=now_iso(),
    )
    conn.commit()
    conn.close()

    save_json(MANIFEST_PATH, {
        "source": SOURCE_ID, "generated_at": now_iso(), "count": total_items,
        "bytes": OUT_PATH.stat().st_size if OUT_PATH.exists() else 0,
        "leaves": len(leaves), "leaves_done": done,
        "queries": [q for _, q in BASE_QUERIES],
        "notes": "Internet Archive metadata via services/search/v1/scrape; excludes in.gazette* periodicals; raw item kept in metadata.raw",
    })
    (RAW_DIR / "README.md").write_text(
        "# Internet Archive raw harvest\n\n"
        "- Source: Internet Archive (`archive.org`), metadata via `services/search/v1/scrape` (10k items/page, cursor pagination).\n"
        "- Queries: JaiGyan books (`collection:JaiGyan AND NOT identifier:in.gazette*`), digitallibraryindia outside JaiGyan, "
        "Hindu subject query outside JaiGyan, `language:san` outside JaiGyan.\n"
        "- Excluded: `in.gazette*` (~846k government gazette issues inside JaiGyan) — out of scope periodicals.\n"
        "- `items.jsonl`: one item per line in the source raw contract; full IA metadata in `metadata.raw`.\n"
        "- `state.json`: per-leaf cursor state (resumable). `manifest.json`: counts + bytes.\n"
        "- License: mixed per item (see `metadata.raw.rights` / `licenseurl`); metadata is public.\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
