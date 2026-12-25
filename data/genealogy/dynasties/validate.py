#!/usr/bin/env python3
"""Validate the dynasties genealogy JSONL files.

Checks:
  - every line parses as a JSON object (UTF-8)
  - beings: required fields, unique ids, slug format, valid type enum,
    aliases list, non-empty description, non-empty http(s) source_urls,
    integer generation
  - relations: required fields, valid relation enum, valid confidence enum,
    non-empty source with a parseable text + verse/chapter citation, endpoints
    exist, no self-loops, no duplicate (from_id, to_id, relation) edges
  - inverse consistency (warnings): father_of/mother_of <-> son_of/daughter_of,
    guru_of <-> shishya_of. spouse_of and sibling_of are stored as single
    (undirected) edges, so no reverse edge is expected for them.

Usage: python data/genealogy/dynasties/validate.py [--strict]
Exit code 0 if no errors (warnings allowed unless --strict).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BEINGS = HERE / "beings.jsonl"
RELATIONS = HERE / "relations.jsonl"

TYPES = {"deva", "devi", "asura", "rakshasa", "yaksha", "kinnara", "naga", "gandharva", "apsara", "rishi", "prajapati", "manu", "king", "human", "avatar", "pitri", "other"}
RELATIONS_ENUM = {"father_of", "mother_of", "son_of", "daughter_of", "spouse_of", "sibling_of", "guru_of", "shishya_of", "incarnation_of", "created_by", "descended_from"}
CONFIDENCE = {"high", "medium", "low"}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL = re.compile(r"^https?://\S+$")
CITE = re.compile(
    r"(Ramayana\s+\d\.\d+\.\d+)|(Mahabharata\s+\d+\.\d+\.\d+)|(Bhagavata\s+\d+\.\d+\.\d+)|"
    r"(Vishnu Purana\s+\d+\.\d+\.\d+)|(Harivamsha\s+\d+)|(Matsya Purana\s+\d+)|"
    r"(Vamana Purana\s+\d+\.\d+)|(Brahmanda Purana\s+\d+\.\d+\.\d+)|(Agni Purana\s+\d+\.\d+)|"
    r"(Garuda Purana\s+\d+\.\d+\.\d+)|(Kurma Purana\s+\d+\.\d+\.\d+)|(Markandeya Purana\s+\d+\.\d+)|"
    r"(Narada Purana\s+\d+\.\d+\.\d+)|(Bhagavad Gita\s+\d+\.\d+)"
)

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def load_jsonl(path: Path):
    rows = []
    if not path.exists():
        err(f"missing file: {path}")
        return rows
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if not line.strip():
                err(f"{path.name}:{i}: blank line")
                continue
            try:
                o = json.loads(line)
            except Exception as e:
                err(f"{path.name}:{i}: invalid JSON: {e}")
                continue
            if not isinstance(o, dict):
                err(f"{path.name}:{i}: not a JSON object")
                continue
            rows.append((i, o))
    return rows


def main() -> int:
    strict = "--strict" in sys.argv
    beings_rows = load_jsonl(BEINGS)
    rel_rows = load_jsonl(RELATIONS)

    ids: dict[str, dict] = {}
    for i, b in beings_rows:
        bid = b.get("id")
        if not isinstance(bid, str) or not bid:
            err(f"beings:{i}: missing id")
            continue
        if not SLUG.match(bid):
            err(f"beings:{i}: id not a slug: {bid!r}")
        if bid in ids:
            err(f"beings:{i}: duplicate id: {bid}")
        ids[bid] = b
        for field in ("name", "name_sa", "type", "description"):
            if not isinstance(b.get(field), str) or not b[field].strip():
                err(f"beings:{bid}: missing/empty {field}")
        if b.get("type") not in TYPES:
            err(f"beings:{bid}: invalid type {b.get('type')!r}")
        if not isinstance(b.get("aliases"), list) or not all(isinstance(a, str) for a in b["aliases"]):
            err(f"beings:{bid}: aliases must be a list of strings")
        if not isinstance(b.get("generation"), int) or isinstance(b.get("generation"), bool):
            err(f"beings:{bid}: generation must be an integer")
        urls = b.get("source_urls")
        if not isinstance(urls, list) or not urls:
            err(f"beings:{bid}: source_urls must be a non-empty list")
        else:
            for u in urls:
                if not isinstance(u, str) or not URL.match(u):
                    err(f"beings:{bid}: bad source_url {u!r}")

    edge_keys = set()
    rel_counts = Counter()
    conf_counts = Counter()
    for i, r in rel_rows:
        for field in ("from_id", "to_id", "relation", "source", "confidence"):
            if not isinstance(r.get(field), str) or not r[field].strip():
                err(f"relations:{i}: missing/empty {field}")
        a, b, rel = r.get("from_id"), r.get("to_id"), r.get("relation")
        if rel not in RELATIONS_ENUM:
            err(f"relations:{i}: invalid relation {rel!r}")
        if r.get("confidence") not in CONFIDENCE:
            err(f"relations:{i}: invalid confidence {r.get('confidence')!r}")
        if a not in ids:
            err(f"relations:{i}: unknown from_id {a!r}")
        if b not in ids:
            err(f"relations:{i}: unknown to_id {b!r}")
        if a == b:
            err(f"relations:{i}: self-loop {a} --{rel}--> {b}")
        if isinstance(r.get("source"), str) and not CITE.search(r["source"]):
            err(f"relations:{i}: source has no parseable citation: {r['source']!r}")
        key = (a, b, rel)
        if key in edge_keys:
            err(f"relations:{i}: duplicate edge {key}")
        edge_keys.add(key)
        rel_counts[rel] += 1
        conf_counts[r.get("confidence")] += 1

    # inverse consistency warnings
    for (a, b, rel) in edge_keys:
        if rel in ("father_of", "mother_of"):
            if (b, a, "son_of") not in edge_keys and (b, a, "daughter_of") not in edge_keys:
                warn(f"missing inverse child->parent edge for {a} --{rel}--> {b}")
        elif rel in ("son_of", "daughter_of"):
            if (b, a, "father_of") not in edge_keys and (b, a, "mother_of") not in edge_keys:
                warn(f"missing inverse parent->child edge for {a} --{rel}--> {b}")
        elif rel == "guru_of" and (b, a, "shishya_of") not in edge_keys:
            warn(f"missing inverse shishya_of for {a} --guru_of--> {b}")
        elif rel == "shishya_of" and (b, a, "guru_of") not in edge_keys:
            warn(f"missing inverse guru_of for {a} --shishya_of--> {b}")

    print(f"beings: {len(ids)}  relations: {len(rel_rows)}")
    print("types:", dict(sorted(Counter(b.get("type") for b in ids.values()).items())))
    print("relations:", dict(sorted(rel_counts.items())))
    print("confidence:", dict(sorted(conf_counts.items())))
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings[:40]:
            print("  -", w)
        if len(warnings) > 40:
            print(f"  ... and {len(warnings) - 40} more")
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors[:60]:
            print("  -", e)
        if len(errors) > 60:
            print(f"  ... and {len(errors) - 60} more")
        print("RESULT: FAIL")
        return 1
    if strict and warnings:
        print("RESULT: FAIL (strict: warnings treated as errors)")
        return 1
    print("RESULT: OK" + (f" ({len(warnings)} warnings)" if warnings else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
