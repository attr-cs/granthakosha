#!/usr/bin/env python3
"""Build the Granthakosha catalog (when possible) and the static site in one command.

Used locally and by the GitHub Actions workflow (.github/workflows/pages.yml).

Steps:
  1. Catalog: if catalog/export is missing or empty (or --rebuild-catalog), run the
     catalog build entry point when one exists and raw data is present.
  2. Site: run `node site/build.mjs` (reads catalog/export, falls back to site/fixtures).
  3. Write site/dist/.nojekyll.
  4. Print a summary from site/dist/build-info.json.

Catalog build entry point (first match wins):
  $CATALOG_BUILD_CMD               shell command run from the repo root
  pipeline/build.py                python pipeline/build.py
  pipeline/build_catalog.py        python pipeline/build_catalog.py
  pipeline/run.py                  python pipeline/run.py
  pipeline/run_all.py              python pipeline/run_all.py
  Makefile with a `build` target   make build
  run.sh                           bash run.sh build
  pipeline/export.py               python pipeline/export.py

Usage:
  python deploy/build_all.py                    # catalog only if export missing; then site
  python deploy/build_all.py --rebuild-catalog  # force catalog rebuild from catalog/raw
  python deploy/build_all.py --site-only        # skip catalog build
  python deploy/build_all.py --data <dir>       # explicit export dir for the site build
  python deploy/build_all.py --allow-catalog-failure
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEPLOY = Path(__file__).resolve().parent
ROOT = DEPLOY.parent
EXPORT = ROOT / "catalog" / "export"
RAW = ROOT / "catalog" / "raw"
SITE = ROOT / "site"
DIST = SITE / "dist"
EXPORT_MARKERS = ("works.json", "editions.json", "persons.json", "lineage.json", "versions.json")


def has_export() -> bool:
    if not EXPORT.is_dir():
        return False
    for name in EXPORT_MARKERS:
        p = EXPORT / name
        if p.is_file() and p.stat().st_size > 2:
            return True
    works_dir = EXPORT / "works"
    return works_dir.is_dir() and any(works_dir.glob("*.json"))


def has_raw() -> bool:
    if not RAW.is_dir():
        return False
    if any(p.stat().st_size > 0 for p in RAW.glob("*/items.jsonl")):
        return True
    return any(p.stat().st_size > 0 for p in RAW.glob("*.jsonl"))


def find_catalog_cmd() -> tuple[list[str] | None, str]:
    env_cmd = os.environ.get("CATALOG_BUILD_CMD", "").strip()
    if env_cmd:
        return None, env_cmd
    for rel in ("pipeline/build.py", "pipeline/build_catalog.py", "pipeline/run.py", "pipeline/run_all.py"):
        if (ROOT / rel).is_file():
            return [sys.executable, rel], f"python {rel}"
    makefile = ROOT / "Makefile"
    if makefile.is_file():
        text = makefile.read_text(encoding="utf-8", errors="replace")
        if any(line.startswith("build:") or line.startswith("build :") for line in text.splitlines()):
            make = shutil.which("make")
            if make:
                return [make, "build"], "make build"
    run_sh = ROOT / "run.sh"
    if run_sh.is_file():
        bash = shutil.which("bash")
        if bash:
            return [bash, "run.sh", "build"], "bash run.sh build"
    if (ROOT / "pipeline" / "export.py").is_file():
        return [sys.executable, "pipeline/export.py"], "python pipeline/export.py"
    return None, ""


def run_catalog_build(force: bool, allow_failure: bool) -> int:
    if not force and has_export():
        print("[catalog] catalog/export already present - using committed export (pass --rebuild-catalog to rebuild)")
        return 0
    if not has_raw():
        print("[catalog] no raw data under catalog/raw/*/items.jsonl - skipping catalog build")
        return 0
    argv, label = find_catalog_cmd()
    if not argv and not label:
        print(
            "[catalog] no build entry point found (expected pipeline/build.py, pipeline/build_catalog.py, "
            "pipeline/run.py, pipeline/run_all.py, Makefile `build`, run.sh, pipeline/export.py, or "
            "$CATALOG_BUILD_CMD) - skipping catalog build"
        )
        return 0
    print(f"[catalog] running: {label}")
    t0 = time.time()
    if argv is None:
        proc = subprocess.run(label, shell=True, cwd=ROOT)
    else:
        proc = subprocess.run(argv, cwd=ROOT)
    dt = time.time() - t0
    if proc.returncode != 0:
        print(f"[catalog] FAILED (exit {proc.returncode}) after {dt:.1f}s: {label}")
        return 0 if allow_failure else 1
    print(f"[catalog] done in {dt:.1f}s")
    if not has_export():
        print("[catalog] WARNING: build finished but catalog/export is still empty")
    return 0


def build_site(data_dir: str | None) -> int:
    node = shutil.which("node")
    if not node:
        print("[site] ERROR: node not found on PATH", file=sys.stderr)
        return 1
    argv = [node, "build.mjs"]
    if data_dir:
        argv += ["--data", data_dir]
    print(f"[site] running: node build.mjs{' --data ' + data_dir if data_dir else ''} (cwd: {SITE})")
    t0 = time.time()
    proc = subprocess.run(argv, cwd=SITE)
    dt = time.time() - t0
    if proc.returncode != 0:
        print(f"[site] FAILED (exit {proc.returncode}) after {dt:.1f}s")
        return 1
    print(f"[site] done in {dt:.1f}s")
    return 0


def write_nojekyll() -> None:
    if not DIST.is_dir():
        return
    src = DEPLOY / ".nojekyll"
    dst = DIST / ".nojekyll"
    if src.is_file():
        shutil.copyfile(src, dst)
    else:
        dst.write_bytes(b"")


def dir_size(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def summarize() -> None:
    info_path = DIST / "build-info.json"
    print("")
    print("=" * 60)
    if info_path.is_file():
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[summary] could not read build-info.json: {exc}")
            info = {}
        counts = info.get("counts", {})
        fixture_note = "  (SAMPLE FIXTURE - not real catalog data)" if info.get("is_fixture") else ""
        print(f"data source : {info.get('data_source')}{fixture_note}")
        print(f"snapshot    : {info.get('snapshot_date')}")
        print("counts      : " + ", ".join(f"{k}={v}" for k, v in counts.items()))
        print(f"pages       : {info.get('pages')}")
        warnings = info.get("warnings") or []
        if warnings:
            print(f"warnings    : {len(warnings)}")
            for w in warnings[:5]:
                print(f"  - {w}")
    if DIST.is_dir():
        size = dir_size(DIST)
        print(f"dist size   : {size / 1024 / 1024:.2f} MB ({size} bytes) at {DIST}")
        print(f".nojekyll   : {'present' if (DIST / '.nojekyll').is_file() else 'MISSING'}")
    print("=" * 60)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Granthakosha catalog (when possible) + static site.")
    ap.add_argument("--rebuild-catalog", action="store_true", help="force catalog rebuild even if catalog/export exists")
    ap.add_argument("--site-only", action="store_true", help="skip the catalog build step")
    ap.add_argument("--data", default=None, help="explicit export directory for the site build")
    ap.add_argument("--allow-catalog-failure", action="store_true", help="continue to the site build if the catalog build fails")
    args = ap.parse_args()

    if not args.site_only:
        rc = run_catalog_build(force=args.rebuild_catalog, allow_failure=args.allow_catalog_failure)
        if rc != 0:
            return rc

    rc = build_site(args.data)
    if rc != 0:
        return rc
    write_nojekyll()
    summarize()
    return 0


if __name__ == "__main__":
    sys.exit(main())
