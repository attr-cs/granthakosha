#!/usr/bin/env python3
"""Install Granthakosha deploy files into the repository root.

Copies:
  deploy/.github/workflows/*.yml  ->  .github/workflows/
  deploy/.nojekyll                ->  site/dist/.nojekyll  (only when site/dist exists)

Usage:
  python deploy/install.py          # install
  python deploy/install.py --check  # verify installed copies are up to date (exit 1 if not)
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

DEPLOY = Path(__file__).resolve().parent
ROOT = DEPLOY.parent
SRC_WORKFLOWS = DEPLOY / ".github" / "workflows"
DST_WORKFLOWS = ROOT / ".github" / "workflows"
DIST = ROOT / "site" / "dist"


def main() -> int:
    ap = argparse.ArgumentParser(description="Install deploy workflows into the repository root.")
    ap.add_argument("--check", action="store_true", help="only check that installed copies are up to date")
    args = ap.parse_args()

    if not SRC_WORKFLOWS.is_dir():
        print(f"ERROR: {SRC_WORKFLOWS} not found", file=sys.stderr)
        return 1

    files = sorted(SRC_WORKFLOWS.glob("*.yml")) + sorted(SRC_WORKFLOWS.glob("*.yaml"))
    if not files:
        print(f"ERROR: no workflow files in {SRC_WORKFLOWS}", file=sys.stderr)
        return 1

    stale = 0
    if not args.check:
        DST_WORKFLOWS.mkdir(parents=True, exist_ok=True)

    for src in files:
        dst = DST_WORKFLOWS / src.name
        same = dst.is_file() and dst.read_bytes() == src.read_bytes()
        if args.check:
            print(f"{'ok     ' if same else 'MISSING/DIFF'} .github/workflows/{src.name}")
            if not same:
                stale += 1
            continue
        if same:
            print(f"up to date  .github/workflows/{src.name}")
        else:
            shutil.copyfile(src, dst)
            print(f"installed   .github/workflows/{src.name}")

    nojekyll_src = DEPLOY / ".nojekyll"
    nojekyll_dst = DIST / ".nojekyll"
    if DIST.is_dir():
        same = nojekyll_dst.is_file() and (not nojekyll_src.is_file() or nojekyll_dst.read_bytes() == nojekyll_src.read_bytes())
        if args.check:
            print(f"{'ok     ' if same else 'MISSING/DIFF'} site/dist/.nojekyll")
            if not same:
                stale += 1
        elif not same:
            if nojekyll_src.is_file():
                shutil.copyfile(nojekyll_src, nojekyll_dst)
            else:
                nojekyll_dst.write_bytes(b"")
            print("installed   site/dist/.nojekyll")

    if args.check:
        if stale:
            print(f"{stale} file(s) out of date - run: python deploy/install.py")
            return 1
        print("all deploy files installed and up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
