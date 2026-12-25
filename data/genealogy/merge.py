#!/usr/bin/env python3
"""Merge the genealogy parts (cosmogony, dynasties, rishis) into data/genealogy/merged/.

Each part lives in data/genealogy/<part>/ with beings.jsonl and relations.jsonl.
Missing parts are skipped (a part may still be under construction) and reported.

Merge rules
-----------
Beings (key: id):
  * aliases and source_urls are unioned (order preserved, case-insensitive dedupe).
  * name / name_sa / type / description / generation: the first part in priority
    order (cosmogony > dynasties > rishis) wins; a differing value from a later
    part is recorded in conflicts.json. An empty/None value is filled from a later
    part without a conflict.
Relations (key: from_id, to_id, relation):
  * duplicates keep the highest confidence (high > medium > low); on a tie the
    earlier part wins. The dropped record is recorded in conflicts.json.
  * a missing source_url on the kept record is filled from the dropped one.
  * relations whose endpoints are not in the merged beings, or whose relation is
    not in the schema enum, are dropped and recorded in conflicts.json.

Outputs (data/genealogy/merged/):
  beings.jsonl, relations.jsonl, dynasties.yaml, conflicts.json, README.md

Usage:
  python data/genealogy/merge.py            # write merged output
  python data/genealogy/merge.py --check    # verify merged output is up to date
  python data/genealogy/merge.py --strict   # exit 1 on conflicts/dangling/invalid
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_PARTS = ["cosmogony", "dynasties", "rishis"]
DEFAULT_OUT = HERE / "merged"

RELATIONS = {
    "father_of", "mother_of", "son_of", "daughter_of", "spouse_of", "sibling_of",
    "guru_of", "shishya_of", "incarnation_of", "created_by", "descended_from",
}
CONF_RANK = {"high": 3, "medium": 2, "low": 1}
BEING_FIELDS = ["id", "name", "name_sa", "aliases", "type", "description", "generation", "source_urls"]


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def merge_parts(parts: list[str], base: Path) -> dict:
    part_status: dict[str, dict] = {}
    beings: dict[str, dict] = {}
    being_origin: dict[str, str] = {}
    conflicts: dict[str, list] = {
        "name": [], "name_sa": [], "type": [], "description": [], "generation": [],
        "duplicate_relations": [],
    }
    dangling: list[dict] = []
    invalid: list[dict] = []
    rels: dict[tuple, dict] = {}
    rel_origin: dict[tuple, str] = {}

    for part in parts:
        pdir = base / part
        bpath, rpath = pdir / "beings.jsonl", pdir / "relations.jsonl"
        if not bpath.exists() or not rpath.exists():
            part_status[part] = {"present": False, "beings": 0, "relations": 0}
            continue
        pb, pr = load_jsonl(bpath), load_jsonl(rpath)
        part_status[part] = {"present": True, "beings": len(pb), "relations": len(pr)}

        for b in pb:
            bid = b.get("id")
            if not bid:
                continue
            if bid not in beings:
                rec = {k: b.get(k) for k in BEING_FIELDS}
                rec["aliases"] = list(b.get("aliases") or [])
                rec["source_urls"] = list(b.get("source_urls") or [])
                beings[bid] = rec
                being_origin[bid] = part
                continue
            cur = beings[bid]
            seen = {a.lower() for a in cur["aliases"]}
            for a in b.get("aliases") or []:
                if a.lower() not in seen:
                    cur["aliases"].append(a)
                    seen.add(a.lower())
            seen_urls = set(cur["source_urls"])
            for u in b.get("source_urls") or []:
                if u not in seen_urls:
                    cur["source_urls"].append(u)
                    seen_urls.add(u)
            for field in ("name", "name_sa", "type", "description", "generation"):
                old, new = cur.get(field), b.get(field)
                if new in (None, "", []):
                    continue
                if old in (None, "", []):
                    cur[field] = new
                elif old != new:
                    conflicts[field].append({
                        "id": bid,
                        "kept": {"part": being_origin[bid], "value": old},
                        "other": {"part": part, "value": new},
                    })

        for r in pr:
            key = (r.get("from_id"), r.get("to_id"), r.get("relation"))
            if not all(key):
                invalid.append({"part": part, "relation": r, "reason": "missing from_id/to_id/relation"})
                continue
            if key[2] not in RELATIONS:
                invalid.append({"part": part, "relation": r, "reason": f"unknown relation {key[2]!r}"})
                continue
            if key[0] == key[1]:
                invalid.append({"part": part, "relation": r, "reason": "self relation"})
                continue
            if key not in rels:
                rels[key] = dict(r)
                rel_origin[key] = part
                continue
            cur = rels[key]
            cur_rank = CONF_RANK.get(cur.get("confidence"), 0)
            new_rank = CONF_RANK.get(r.get("confidence"), 0)
            if new_rank > cur_rank:
                keep, drop = dict(r), cur
                keep_part, drop_part = part, rel_origin[key]
                rels[key] = keep
                rel_origin[key] = part
            else:
                keep, drop = cur, r
                keep_part, drop_part = rel_origin[key], part
            if not keep.get("source_url") and drop.get("source_url"):
                keep["source_url"] = drop["source_url"]
            conflicts["duplicate_relations"].append({
                "key": list(key),
                "kept": {"part": keep_part, "source": keep.get("source"), "confidence": keep.get("confidence")},
                "dropped": {"part": drop_part, "source": drop.get("source"), "confidence": drop.get("confidence")},
            })

    # drop relations with unknown endpoints
    merged_rels = []
    for key in sorted(rels, key=lambda k: (k[0], k[1], k[2])):
        r = rels[key]
        missing = [x for x in (key[0], key[1]) if x not in beings]
        if missing:
            dangling.append({"key": list(key), "part": rel_origin[key], "missing": missing, "source": r.get("source")})
            continue
        out = {
            "from_id": r["from_id"],
            "to_id": r["to_id"],
            "relation": r["relation"],
            "source": r.get("source", ""),
            "confidence": r.get("confidence", "medium"),
        }
        if r.get("source_url"):
            out["source_url"] = r["source_url"]
        merged_rels.append(out)

    merged_beings = [beings[k] for k in sorted(beings)]
    return {
        "parts": part_status,
        "beings": merged_beings,
        "relations": merged_rels,
        "conflicts": conflicts,
        "dangling": dangling,
        "invalid": invalid,
    }


def compute_dynasties(beings: list[dict], relations: list[dict], part_status: dict) -> dict:
    """Summarise the dynasties part: root lineages and their descendant counts."""
    by_id = {b["id"]: b for b in beings}
    children: dict[str, list[str]] = defaultdict(list)
    parents: dict[str, list[str]] = defaultdict(list)
    for r in relations:
        if r["relation"] in ("father_of", "mother_of"):
            children[r["from_id"]].append(r["to_id"])
            parents[r["to_id"]].append(r["from_id"])

    def king_root(bid: str) -> str:
        seen: set[str] = set()
        cur = bid
        while True:
            ps = [p for p in parents.get(cur, []) if p in by_id and by_id[p].get("type") == "king" and p not in seen]
            if not ps:
                return cur
            seen.add(cur)
            cur = ps[0]

    groups: dict[str, list[str]] = defaultdict(list)
    for bid, b in by_id.items():
        if b.get("type") == "king":
            groups[king_root(bid)].append(bid)
    lineages = []
    for root, members in groups.items():
        if len(members) >= 3:
            lineages.append({
                "root": root,
                "name": by_id[root].get("name", root),
                "members": len(members),
            })
    lineages.sort(key=lambda x: (-x["members"], x["root"]))

    return {
        "generated_by": "data/genealogy/merge.py",
        "parts": part_status,
        "totals": {"beings": len(beings), "relations": len(relations)},
        "by_type": dict(sorted(Counter(b.get("type") for b in beings).items())),
        "by_relation": dict(sorted(Counter(r["relation"] for r in relations).items())),
        "by_confidence": dict(sorted(Counter(r.get("confidence") for r in relations).items())),
        "lineages": lineages,
    }


def render_readme(result: dict, dyn: dict) -> str:
    parts = result["parts"]
    c = result["conflicts"]
    lines = [
        "# Merged scriptural genealogy",
        "",
        "Generated by `data/genealogy/merge.py` from the genealogy parts. Do not edit by hand;",
        "re-run the merge after rebuilding a part.",
        "",
        "## Parts",
        "",
        "| Part | Present | Beings | Relations |",
        "|---|---|---|---|",
    ]
    for name, st in parts.items():
        lines.append(f"| {name} | {'yes' if st['present'] else 'no'} | {st['beings']} | {st['relations']} |")
    lines += [
        "",
        f"Totals: **{len(result['beings'])} beings**, **{len(result['relations'])} relations**.",
        "",
        "## Files",
        "",
        "- `beings.jsonl` — merged beings, one JSON object per line, sorted by `id`.",
        "- `relations.jsonl` — merged relations, one JSON object per line, sorted by `(from_id, to_id, relation)`.",
        "- `dynasties.yaml` — counts and the major royal lineages (king lineages with 3+ members).",
        "- `conflicts.json` — every disagreement between parts, duplicate relations, dangling and invalid rows.",
        "",
        "## Merge rules",
        "",
        "- Beings are keyed by `id`; `aliases` and `source_urls` are unioned.",
        "- `name`, `name_sa`, `type`, `description`, `generation`: the first part in priority order",
        "  (`cosmogony` > `dynasties` > `rishis`) wins; differing later values are recorded in `conflicts.json`.",
        "- Relations are keyed by `(from_id, to_id, relation)`; duplicates keep the highest confidence",
        "  (`high` > `medium` > `low`), ties keep the earlier part. A missing `source_url` is filled from the dropped row.",
        "- Relations with unknown endpoints, unknown relation names, or self-relations are dropped and listed in `conflicts.json`.",
        "",
        "## Conflicts",
        "",
        f"- type: {len(c['type'])}",
        f"- description: {len(c['description'])}",
        f"- name: {len(c['name'])}",
        f"- name_sa: {len(c['name_sa'])}",
        f"- generation: {len(c['generation'])}",
        f"- duplicate relations: {len(c['duplicate_relations'])}",
        f"- dangling relations: {len(result['dangling'])}",
        f"- invalid relations: {len(result['invalid'])}",
        "",
        "## Usage",
        "",
        "```bash",
        "python data/genealogy/merge.py            # write merged output",
        "python data/genealogy/merge.py --check    # verify merged output is up to date",
        "python data/genealogy/merge.py --strict   # exit 1 on conflicts/dangling/invalid",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge genealogy parts into data/genealogy/merged/")
    ap.add_argument("--parts", default=",".join(DEFAULT_PARTS), help="comma-separated part names in priority order")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output directory")
    ap.add_argument("--check", action="store_true", help="do not write; verify merged output is up to date")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any conflict, dangling or invalid row exists")
    args = ap.parse_args()

    parts = [p.strip() for p in args.parts.split(",") if p.strip()]
    out = Path(args.out)
    result = merge_parts(parts, HERE)
    dyn = compute_dynasties(result["beings"], result["relations"], result["parts"])
    conflicts = {
        "parts": result["parts"],
        "counts": {
            "beings": len(result["beings"]),
            "relations": len(result["relations"]),
            "conflicts": {k: len(v) for k, v in result["conflicts"].items()},
            "dangling_relations": len(result["dangling"]),
            "invalid_relations": len(result["invalid"]),
        },
        "conflicts": result["conflicts"],
        "dangling_relations": result["dangling"],
        "invalid_relations": result["invalid"],
    }

    try:
        import yaml
        yaml_text = yaml.safe_dump(dyn, sort_keys=False, allow_unicode=True, default_flow_style=False)
    except Exception:
        yaml_text = json.dumps(dyn, ensure_ascii=False, indent=2) + "\n"

    outputs = {
        "beings.jsonl": "".join(json.dumps(b, ensure_ascii=False) + "\n" for b in result["beings"]),
        "relations.jsonl": "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in result["relations"]),
        "dynasties.yaml": yaml_text,
        "conflicts.json": json.dumps(conflicts, ensure_ascii=False, indent=2) + "\n",
        "README.md": render_readme(result, dyn),
    }

    n_conf = sum(len(v) for v in result["conflicts"].values())
    n_bad = len(result["dangling"]) + len(result["invalid"])
    summary = ", ".join((k + "=" + str(v["beings"]) + "b/" + str(v["relations"]) + "r") if v["present"] else (k + "=missing") for k, v in result["parts"].items())
    print("parts: " + summary)
    print(f"merged: {len(result['beings'])} beings, {len(result['relations'])} relations; conflicts: {n_conf}; dangling/invalid: {n_bad}")

    if args.check:
        stale = []
        for name, text in outputs.items():
            path = out / name
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        if stale:
            print("STALE: " + ", ".join(stale))
            return 1
        print("merged output is up to date")
        return 1 if (args.strict and (n_conf or n_bad)) else 0

    out.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    if args.strict and (n_conf or n_bad):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
