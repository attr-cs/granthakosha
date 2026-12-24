#!/usr/bin/env python3
"""Verify the Granthakosha GitHub repository, Pages configuration, workflow runs and live site.

The GitHub token is read from ~/.git-credentials in-process and is never printed or logged.

Usage:
  python deploy/verify.py                 # one-shot check
  python deploy/verify.py --wait 180      # wait up to 180s for the live site to return HTTP 200
  python deploy/verify.py --repo owner/name
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_REPO = "attr-cs/granthakosha"
DEFAULT_SITE = "https://attr-cs.github.io/granthakosha/"
UA = "granthakosha-deploy-verify"


def read_github_token() -> str | None:
    cred = Path(os.path.expanduser("~/.git-credentials"))
    if not cred.is_file():
        return None
    for line in cred.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"https?://([^:@/]+):([^@]*)@github\.com/?$", line.strip())
        if m:
            return m.group(2)
    return None


def api(token: str | None, path: str) -> tuple[int, dict]:
    req = urllib.request.Request("https://api.github.com" + path)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", UA)
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except Exception:
            payload = {"raw": raw[:200]}
        return e.code, payload
    except Exception as e:
        return -1, {"error": str(e)}


def fetch_site(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read(200000).decode("utf-8", errors="replace")
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return -1, str(e)


def title_of(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Granthakosha repo, Pages config, workflow runs and live site.")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--site", default=DEFAULT_SITE)
    ap.add_argument("--wait", type=int, default=0, help="seconds to wait for the live site to return HTTP 200")
    args = ap.parse_args()

    token = read_github_token()
    print(f"credential store : {'github.com token found' if token else 'NO github.com token in ~/.git-credentials'}")

    ok = True
    st, user = api(token, "/user")
    if st == 200:
        print(f"authenticated as : {user.get('login')} ({user.get('name')})")
    else:
        print(f"authenticated as : FAILED ({st} {user.get('message')})")
        ok = False

    st, repo = api(token, f"/repos/{args.repo}")
    if st == 200:
        print(f"repository       : {repo.get('full_name')} | private={repo.get('private')} | default_branch={repo.get('default_branch')} | pushed_at={repo.get('pushed_at')}")
        print(f"repo url         : {repo.get('html_url')}")
    else:
        print(f"repository       : NOT FOUND ({st} {repo.get('message')})")
        ok = False

    st, pages = api(token, f"/repos/{args.repo}/pages")
    if st == 200:
        print(f"pages            : enabled | build_type={pages.get('build_type')} | status={pages.get('status')} | url={pages.get('html_url')}")
    else:
        print(f"pages            : NOT ENABLED ({st} {pages.get('message')})")
        ok = False

    st, wfs = api(token, f"/repos/{args.repo}/actions/workflows")
    if st == 200:
        wf_list = wfs.get("workflows") or []
        if wf_list:
            for w in wf_list:
                print(f"workflow         : {w.get('name')} | state={w.get('state')} | path={w.get('path')}")
        else:
            print("workflow         : none registered yet (push .github/workflows/pages.yml to main)")
    else:
        print(f"workflow         : could not list ({st} {wfs.get('message')})")

    st, runs = api(token, f"/repos/{args.repo}/actions/runs?per_page=5")
    if st == 200:
        run_list = runs.get("workflow_runs") or []
        if not run_list:
            print("runs             : none yet")
        for r in run_list[:5]:
            print(
                f"run              : {r.get('name')} | {r.get('event')} | {r.get('status')}/{r.get('conclusion')} | "
                f"{(r.get('head_sha') or '')[:7]} | {r.get('created_at')} | {r.get('html_url')}"
            )
    else:
        print(f"runs             : could not list ({st} {runs.get('message')})")

    deadline = time.time() + max(0, args.wait)
    while True:
        st, body = fetch_site(args.site)
        if st == 200:
            print(f"live site        : HTTP 200 | {args.site} | title: {title_of(body)}")
            break
        if time.time() >= deadline:
            print(f"live site        : HTTP {st} | {args.site}" + (f" ({body[:120]})" if st == -1 else ""))
            if args.wait > 0:
                ok = False
            break
        print(f"live site        : HTTP {st} - waiting for deploy...")
        time.sleep(5)

    print("RESULT           :", "OK" if ok else "NOT READY")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
