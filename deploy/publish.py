#!/usr/bin/env python3
"""Publish the Granthakosha repository state to GitHub and verify Pages.

Steps:
  1. install workflows (.github/workflows/) via deploy/install.py
  2. git add deploy/ .github/workflows/ and commit (only those paths)
  3. add the `origin` remote if missing
  4. git push -u origin main
  5. verify repo + Pages via deploy/verify.py

Credentials are never printed: git uses the device credential store
(~/.git-credentials); verify.py reads the GitHub API token in-process.

Usage:
  python deploy/publish.py [--remote URL] [--branch main] [--no-push] [--message TEXT] [--wait 180]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

DEPLOY = Path(__file__).resolve().parent
ROOT = DEPLOY.parent
DEFAULT_REMOTE = "https://github.com/attr-cs/granthakosha.git"
DEFAULT_MESSAGE = "deploy: GitHub Actions workflow for catalog + site build and GitHub Pages deploy"
OWNED_PATHS = ["deploy", ".github/workflows"]


def run(argv: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    print("$ " + " ".join(argv))
    proc = subprocess.run(argv, cwd=ROOT, text=True, capture_output=capture)
    if check and proc.returncode != 0:
        if capture:
            sys.stderr.write(proc.stdout or "")
            sys.stderr.write(proc.stderr or "")
        raise SystemExit(f"command failed (exit {proc.returncode}): {' '.join(argv)}")
    return proc


def main() -> int:
    ap = argparse.ArgumentParser(description="Publish Granthakosha repo state to GitHub and verify Pages.")
    ap.add_argument("--remote", default=DEFAULT_REMOTE, help=f"origin URL to add if missing (default: {DEFAULT_REMOTE})")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--message", default=DEFAULT_MESSAGE)
    ap.add_argument("--no-push", action="store_true", help="commit locally but do not push")
    ap.add_argument("--wait", type=int, default=180, help="seconds verify.py waits for the live site (0 = no wait)")
    args = ap.parse_args()

    if not (ROOT / ".git").exists():
        print(f"ERROR: {ROOT} is not a git repository", file=sys.stderr)
        return 1

    # 1. install workflows into the repo root
    run([sys.executable, str(DEPLOY / "install.py")])

    # 2. commit only deploy/ and .github/workflows/
    run(["git", "add", "--"] + OWNED_PATHS)
    staged = run(["git", "status", "--porcelain", "--"] + OWNED_PATHS, capture=True).stdout.strip()
    if staged:
        print("staged changes:\n" + staged)
        run(["git", "commit", "-m", args.message, "--"] + OWNED_PATHS)
    else:
        print("no changes to commit under deploy/ or .github/workflows/")

    # 3. remote
    cur = run(["git", "remote", "get-url", "origin"], check=False, capture=True)
    if cur.returncode != 0:
        run(["git", "remote", "add", "origin", args.remote])
        print(f"added remote origin -> {args.remote}")
    else:
        print(f"remote origin -> {cur.stdout.strip()}")

    # 4. push
    if args.no_push:
        print("--no-push: skipping git push")
    else:
        run(["git", "push", "-u", "origin", args.branch])

    # 5. verify
    verify_cmd = [sys.executable, str(DEPLOY / "verify.py")]
    if args.wait > 0 and not args.no_push:
        verify_cmd += ["--wait", str(args.wait)]
    proc = subprocess.run(verify_cmd, cwd=ROOT)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
