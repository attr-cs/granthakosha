#!/usr/bin/env python3
"""Build the cosmogony genealogy JSONL files.

Reads the curated data modules (beings_a..d, relations_a..c), resolves every
citation to a source string + URL, expands inverse relations, dedupes edges and
writes:
  data/genealogy/cosmogony/beings.jsonl
  data/genealogy/cosmogony/relations.jsonl
  data/genealogy/cosmogony/stats.json

Usage: python pipeline/genealogy/cosmogony/build.py [--check]
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "data" / "genealogy" / "cosmogony"
sys.path.insert(0, str(HERE))

from common import EXTRA_FEMALE  # noqa: E402
from beings_a import BEINGS_A  # noqa: E402
from beings_b import BEINGS_B  # noqa: E402
from beings_c import BEINGS_C  # noqa: E402
from beings_d import BEINGS_D  # noqa: E402
from relations_a import RELATIONS_A  # noqa: E402
from relations_b import RELATIONS_B  # noqa: E402
from relations_c import RELATIONS_C  # noqa: E402
import sources  # noqa: E402

TYPES = {"deva", "devi", "asura", "rakshasa", "yaksha", "kinnara", "naga", "gandharva", "apsara", "rishi", "prajapati", "manu", "king", "human", "avatar", "pitri", "other"}
RELATIONS = {"father_of", "mother_of", "son_of", "daughter_of", "spouse_of", "sibling_of", "guru_of", "shishya_of", "incarnation_of", "created_by", "descended_from"}
CONF = {"high": 3, "medium": 2, "low": 1}
INVERSE = {"father_of": "son_of", "mother_of": "son_of", "guru_of": "shishya_of"}
SYMMETRIC = {"spouse_of", "sibling_of"}


def build_beings():
    raw = BEINGS_A + BEINGS_B + BEINGS_C + BEINGS_D
    seen = {}
    dups = []
    for b in raw:
        bid = b["id"]
        if bid in seen:
            dups.append(bid)
            # merge aliases and source urls into the first record
            for a in b["aliases"]:
                if a not in seen[bid]["aliases"]:
                    seen[bid]["aliases"].append(a)
            for u in b["source_urls"]:
                if u not in seen[bid]["source_urls"]:
                    seen[bid]["source_urls"].append(u)
            continue
        seen[bid] = b
    beings = list(seen.values())
    for b in beings:
        assert b["type"] in TYPES, f"bad type {b['id']}: {b['type']}"
        assert b["description"], f"empty description {b['id']}"
        assert b["source_urls"], f"no source_urls {b['id']}"
    return beings, dups


def resolve_edge(from_id, to_id, relation, cite, confidence):
    src, url = sources.resolve(cite)
    return {
        "from_id": from_id,
        "to_id": to_id,
        "relation": relation,
        "source": src,
        "source_url": url,
        "confidence": confidence,
    }


def build_relations(beings):
    ids = {b["id"] for b in beings}
    female = {b["id"] for b in beings if b["type"] == "devi"} | (EXTRA_FEMALE & ids)
    raw = RELATIONS_A + RELATIONS_B + RELATIONS_C
    missing = []
    edges = {}
    dup_count = 0
    for (a, b, rel, cite, conf) in raw:
        if a not in ids:
            missing.append((a, rel, b, "from"))
            continue
        if b not in ids:
            missing.append((a, rel, b, "to"))
            continue
        if a == b:
            missing.append((a, rel, b, "self-loop"))
            continue
        assert rel in RELATIONS, f"bad relation {rel}"
        assert conf in CONF, f"bad confidence {conf}"
        pairs = [(a, b, rel)]
        if rel in ("father_of", "mother_of"):
            inv = "daughter_of" if b in female else "son_of"
            pairs.append((b, a, inv))
        elif rel in SYMMETRIC:
            pairs.append((b, a, rel))
        elif rel in INVERSE:
            pairs.append((b, a, INVERSE[rel]))
        for (x, y, r) in pairs:
            key = (x, y, r)
            edge = resolve_edge(x, y, r, cite, conf)
            if key in edges:
                dup_count += 1
                if CONF[conf] > CONF[edges[key]["confidence"]]:
                    edges[key] = edge
            else:
                edges[key] = edge
    return list(edges.values()), missing, dup_count


def main():
    check = "--check" in sys.argv
    beings, dups = build_beings()
    relations, missing, dup_count = build_relations(beings)
    if missing:
        print("MISSING ENDPOINTS / BAD RELATIONS:")
        for m in missing:
            print("  ", m)
        sys.exit(1)
    if dups:
        print("duplicate being ids merged:", dups)

    # sort beings by generation then id; relations by from, relation, to
    beings.sort(key=lambda b: (b["generation"] if b["generation"] is not None else 99, b["id"]))
    relations.sort(key=lambda r: (r["from_id"], r["relation"], r["to_id"]))

    stats = {
        "beings": len(beings),
        "relations": len(relations),
        "by_type": dict(sorted(Counter(b["type"] for b in beings).items())),
        "by_relation": dict(sorted(Counter(r["relation"] for r in relations).items())),
        "by_confidence": dict(sorted(Counter(r["confidence"] for r in relations).items())),
        "with_generation": sum(1 for b in beings if b["generation"] is not None),
        "duplicate_edges_collapsed": dup_count,
        "beings_with_no_relations": sorted(
            {b["id"] for b in beings} - {r["from_id"] for r in relations} - {r["to_id"] for r in relations}
        ),
    }

    if check:
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "beings.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for b in beings:
            fh.write(json.dumps(b, ensure_ascii=False) + "\n")
    with open(OUT / "relations.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in relations:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT / "stats.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)
    print(f"wrote {len(beings)} beings, {len(relations)} relations to {OUT}")
    print("by_type:", stats["by_type"])
    print("by_relation:", stats["by_relation"])
    print("by_confidence:", stats["by_confidence"])
    print("beings with no relations:", len(stats["beings_with_no_relations"]))


if __name__ == "__main__":
    main()
