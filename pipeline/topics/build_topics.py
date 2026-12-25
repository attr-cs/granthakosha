#!/usr/bin/env python3
"""Stage 1 — build data/topics/topics.jsonl from canon topics + subject taxonomy.

Reads:  data/canon/topics.yaml (canonical, wins on collision)
        data/topics/subject_taxonomy.yaml (provisional, built by build_taxonomy.py)
Writes: data/topics/topics.jsonl, data/topics/topics_report.json

Usage:
  python pipeline/topics/build_topics.py
  python pipeline/topics/build_topics.py --status
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_topics import (  # noqa: E402
    AliasIndex, DATA, TOPICS_JSONL, load_all_topics, log, now_iso, save_json_atomic,
    topic_to_row, write_jsonl_atomic,
)

REPORT_PATH = DATA / "topics_report.json"


def run() -> dict:
    topics, meta = load_all_topics()
    rows = [topic_to_row(t) for t in topics]
    n = write_jsonl_atomic(TOPICS_JSONL, rows)

    idx = AliasIndex(topics)
    by_type = Counter(t["type"] for t in topics)
    by_status = Counter(t["status"] for t in topics)
    by_source = Counter(t.get("seed_source") or "unknown" for t in topics)
    alias_total = sum(len(t["aliases"]) for t in topics)
    dev_aliases = sum(1 for t in topics for a in t["aliases"] if any("\u0900" <= c <= "\u097f" for c in a))
    report = {
        "generated_at": now_iso(),
        "topics": n,
        "by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
        "by_status": dict(by_status),
        "by_source": dict(by_source),
        "aliases_total": alias_total,
        "aliases_devanagari": dev_aliases,
        "with_parent": sum(1 for t in topics if t["parent_topic_id"]),
        "part_of_links": sum(len(t.get("part_of") or []) for t in topics),
        "canon": meta,
        "dropped_ambiguous_aliases": idx.dropped_aliases,
        "resolved_ambiguous_aliases": len(idx.resolved_ambiguous),
        "lat_index_keys": len(idx.lat_index),
        "dev_alias_patterns": len(idx.dev_by_key) + len(idx.dev_multi),
    }
    save_json_atomic(REPORT_PATH, report)
    log(f"topics.jsonl: {n} topics ({meta['canon_count']} canon, {meta['taxonomy_added']} taxonomy), "
        f"{alias_total} aliases ({dev_aliases} Devanagari), {len(idx.dropped_aliases)} ambiguous aliases dropped", "topics")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    if args.status:
        p = REPORT_PATH
        print(p.read_text(encoding="utf-8") if p.exists() else "no topics_report.json yet")
        return 0
    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
