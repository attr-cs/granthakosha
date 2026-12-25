#!/usr/bin/env python3
"""Populate the Vedic Scriptures harvest cache from the six GPL-3.0 dataset repositories.

vedicscriptures.github.io is built from six public GitHub repositories
(github.com/vedicscriptures/{bhagavad-gita,upanishads,rigveda,yajurveda,samaveda,atharvaveda}),
each storing one verse / mantra / passage per JSON file under data/. The API responses are
assembled from these records; sampled records were verified identical to the API responses
(the repo files carry one extra `reference` field, which is dropped here).

This script reads a local clone of the six repositories (default ~/.capy/work/vs_repos) and
writes the same cache files harvest.py would have fetched from the API, so that
`harvest.py --build-only` can assemble items.jsonl and text/ without ~10,800 HTTP requests.

Usage:
  git clone --depth 1 https://github.com/vedicscriptures/<collection>.git ~/.capy/work/vs_repos/<collection>
  python pipeline/sources/vedicscriptures/import_repos.py --repos ~/.capy/work/vs_repos
  python pipeline/sources/vedicscriptures/harvest.py --build-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harvest as H  # noqa: E402


def read_json(p: Path):
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def strip_ref(d: dict) -> dict:
    d = dict(d)
    d.pop("reference", None)
    return d


def import_bg(repos: Path) -> int:
    cat = H.get_catalog("bhagavad-gita")
    n = 0
    for ch in cat:
        c = ch["chapter_number"]
        for v in range(1, ch["verses_count"] + 1):
            src = repos / "bhagavad-gita" / "data" / str(c) / str(v) / "index.json"
            if not src.exists():
                continue
            H.save_cached(H.cache_file("bhagavad-gita", f"{c}_{v}"), strip_ref(read_json(src)))
            n += 1
    return n


def import_upanishads(repos: Path) -> int:
    cat = H.get_catalog("upanishads")
    n = 0
    for w in cat:
        wid = w["id"]
        for k in range(1, w["mantra_count"] + 1):
            src = repos / "upanishads" / "data" / wid / str(k) / "index.json"
            if not src.exists():
                continue
            H.save_cached(H.cache_file("upanishads", f"{wid}_{k}"), strip_ref(read_json(src)))
            n += 1
    return n


def import_rigveda(repos: Path) -> int:
    cat = H.get_catalog("rigveda")
    n = 0
    for m in cat["mandalas"]:
        mn = m["number"]
        mc = H.get_catalog("rigveda", f"{mn}")
        for s in mc["suktas"]:
            sn = s["number"]
            mantras = []
            for k in range(1, s["mantra_count"] + 1):
                src = repos / "rigveda" / "data" / str(mn) / str(sn) / str(k) / "index.json"
                if not src.exists():
                    continue
                mantras.append(strip_ref(read_json(src)))
            if not mantras:
                continue
            rec = {"work": "rigveda", "language": "sa", "script": "Devanagari", "mandala": mn, "sukta": sn,
                   "mantra_count": len(mantras), "mantras": mantras}
            H.save_cached(H.cache_file("rigveda", f"{mn}_{sn}"), rec)
            n += 1
    return n


def import_yajurveda(repos: Path) -> int:
    cat = H.get_catalog("yajurveda")
    ed = cat["editions"][0]
    mc = H.get_catalog("yajurveda", f"{ed['id']}")
    n = 0
    for ch in mc["chapters"]:
        a = ch["number"]
        mantras = []
        for k in range(1, ch["mantra_count"] + 1):
            src = repos / "yajurveda" / "data" / ed["id"] / str(a) / str(k) / "index.json"
            if not src.exists():
                continue
            mantras.append(strip_ref(read_json(src)))
        if not mantras:
            continue
        rec = {"work": "yajurveda", "edition": ed["id"], "language": "sa", "script": "Devanagari", "adhyaya": a,
               "mantra_count": len(mantras), "mantras": mantras}
        H.save_cached(H.cache_file("yajurveda", f"{a}"), rec)
        n += 1
    return n


def import_samaveda(repos: Path) -> int:
    cat = H.get_catalog("samaveda")
    ed = cat["editions"][0]
    mc = H.get_catalog("samaveda", f"{ed['id']}")
    n = 0
    for part in mc["parts"]:
        pid = part["id"]
        mantras = []
        for k in range(part["first_mantra"], part["last_mantra"] + 1):
            src = repos / "samaveda" / "data" / ed["id"] / pid / str(k) / "index.json"
            if not src.exists():
                continue
            mantras.append(strip_ref(read_json(src)))
        if not mantras:
            continue
        rec = {"work": "samaveda", "edition": ed["id"], "part": pid, "language": "sa", "script": "Devanagari",
               "id": pid, "name": part.get("name"), "first_mantra": part.get("first_mantra"),
               "last_mantra": part.get("last_mantra"), "mantra_count": len(mantras), "mantras": mantras}
        H.save_cached(H.cache_file("samaveda", pid), rec)
        n += 1
    return n


def import_atharvaveda(repos: Path) -> int:
    cat = H.get_catalog("atharvaveda")
    ed = cat["editions"][0]
    mc = H.get_catalog("atharvaveda", f"{ed['id']}")
    n = 0
    for kd in mc["kandas"]:
        kn = kd["number"]
        kc = H.get_catalog("atharvaveda", f"{ed['id']}/{kn}")
        for s in kc["suktas"]:
            sn = s["number"]
            # the kanda catalog already carries the full mantra records (assembled from the repo)
            mantras = [strip_ref(m) for m in s.get("mantras", [])]
            if not mantras:
                continue
            rec = {"work": "atharvaveda", "edition": ed["id"], "language": "sa", "script": "Devanagari",
                   "kanda": kn, "sukta": sn, "mantra_count": len(mantras), "mantras": mantras}
            H.save_cached(H.cache_file("atharvaveda", f"{kn}_{sn}"), rec)
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", default=str(Path.home() / ".capy" / "work" / "vs_repos"))
    ap.add_argument("--collection", action="append", default=None)
    args = ap.parse_args()
    repos = Path(args.repos)
    cols = args.collection or H.COLLECTIONS
    funcs = {
        "bhagavad-gita": import_bg, "upanishads": import_upanishads, "rigveda": import_rigveda,
        "yajurveda": import_yajurveda, "samaveda": import_samaveda, "atharvaveda": import_atharvaveda,
    }
    H.RAW_DIR.mkdir(parents=True, exist_ok=True)
    H.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for c in cols:
        t0 = time.time()
        n = funcs[c](repos)
        H.log(f"import {c}: {n} cache records from {repos / c} in {time.time()-t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
