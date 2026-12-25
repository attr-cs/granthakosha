"""Build data/genealogy/dynasties/{beings,relations}.jsonl from curated modules.

Usage: python pipeline/genealogy/dynasties/build.py
"""
from __future__ import annotations

import importlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import model  # noqa: E402

ROOT = HERE.parents[2]
OUT_DIR = ROOT / "data" / "genealogy" / "dynasties"

MODULES = ["common", "surya", "chandra", "yadu", "other", "gurus"]


def load_modules() -> list[str]:
    loaded = []
    for name in MODULES:
        try:
            importlib.import_module(f"curated.{name}")
            loaded.append(name)
        except ModuleNotFoundError as exc:
            if exc.name == f"curated.{name}":
                continue
            raise
    return loaded


def compute_generations(beings: dict[str, dict], rels: list[dict]) -> dict[str, int]:
    parents: dict[str, list[str]] = defaultdict(list)
    spouses: dict[str, list[str]] = defaultdict(list)
    for r in rels:
        if r["relation"] in ("father_of", "mother_of"):
            parents[r["to_id"]].append(r["from_id"])
        elif r["relation"] == "spouse_of":
            spouses[r["from_id"]].append(r["to_id"])
            spouses[r["to_id"]].append(r["from_id"])

    gen: dict[str, int] = {}
    visiting: set[str] = set()

    def resolve(bid: str) -> int:
        if bid in gen:
            return gen[bid]
        if bid in visiting:
            return 0
        visiting.add(bid)
        ps = [p for p in parents.get(bid, []) if p in beings]
        if ps:
            g = max(resolve(p) for p in ps) + 1
        else:
            g = None
        visiting.discard(bid)
        if g is None:
            # married-in or root: borrow spouse generation if known
            sp = [s for s in spouses.get(bid, []) if s in beings and s not in visiting]
            sp_gens = []
            for s in sp:
                if s in gen:
                    sp_gens.append(gen[s])
            g = min(sp_gens) if sp_gens else 0
        gen[bid] = g
        return g

    for bid in beings:
        resolve(bid)
    # second pass: spouses that were resolved before their partner got a generation
    for bid in beings:
        if not parents.get(bid):
            sp = [s for s in spouses.get(bid, []) if s in beings and parents.get(s)]
            if sp:
                gen[bid] = min(gen[s] for s in sp)
    return gen


def main() -> None:
    loaded = load_modules()
    beings = model.BEINGS
    rels = model.RELS

    # validate endpoints
    missing = set()
    for r in rels:
        for k in ("from_id", "to_id"):
            if r[k] not in beings:
                missing.add(r[k])
    if missing:
        raise SystemExit(f"relations reference unknown beings: {sorted(missing)}")

    gen = compute_generations(beings, rels)

    # URLs per being from relations
    rel_urls: dict[str, list[str]] = defaultdict(list)
    for r in rels:
        urls = model.urls_for_source(r["source"])
        for k in ("from_id", "to_id"):
            for u in urls:
                if u not in rel_urls[r[k]]:
                    rel_urls[r[k]].append(u)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    no_url = []
    with open(OUT_DIR / "beings.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for bid in model.BEING_ORDER:
            b = beings[bid]
            urls = list(b["source_urls"])
            for u in rel_urls.get(bid, []):
                if u not in urls:
                    urls.append(u)
            urls = urls[:5]
            if not urls:
                no_url.append(bid)
            rec = {
                "id": b["id"],
                "name": b["name"],
                "name_sa": b["name_sa"],
                "aliases": b["aliases"],
                "type": b["type"],
                "description": b["description"],
                "generation": gen.get(bid, 0),
                "source_urls": urls,
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with open(OUT_DIR / "relations.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in rels:
            rec = {
                "from_id": r["from_id"],
                "to_id": r["to_id"],
                "relation": r["relation"],
                "source": r["source"],
                "confidence": r["confidence"],
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("modules:", loaded)
    print("beings:", len(beings), "relations:", len(rels))
    print("types:", dict(Counter(b["type"] for b in beings.values()).most_common()))
    print("relations:", dict(Counter(r["relation"] for r in rels).most_common()))
    print("confidence:", dict(Counter(r["confidence"] for r in rels).most_common()))
    print("generation range:", min(gen.values()), "-", max(gen.values()))
    print("beings without URL:", no_url)
    print("wrote:", OUT_DIR / "beings.jsonl", OUT_DIR / "relations.jsonl")


if __name__ == "__main__":
    main()
