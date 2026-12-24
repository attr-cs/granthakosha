# Deploying Granthakosha

Granthakosha is a static site: a Python pipeline builds the catalog export (`catalog/export/`), the zero-dependency Node generator builds `site/dist/`, and GitHub Actions publishes `site/dist/` to GitHub Pages.

| | |
|---|---|
| Repository | <https://github.com/attr-cs/granthakosha> (public) |
| Live site | <https://attr-cs.github.io/granthakosha/> |
| Pages source | **GitHub Actions** (`build_type: workflow`, already enabled) |
| Workflow | `.github/workflows/pages.yml` (source of truth: `deploy/.github/workflows/pages.yml`) |
| Trigger | push to `main`, pull requests (build only), manual `workflow_dispatch` |

## What is already set up (2026-12-24)

- Public repo `attr-cs/granthakosha` created under the authenticated account (`attr-cs`, Dhruv Bhardwaj).
- GitHub Pages enabled with `build_type: workflow` (Actions deploys, no `gh-pages` branch, no Jekyll build).
- Workflow installed at `.github/workflows/pages.yml`; `deploy/.github/workflows/pages.yml` is the canonical copy.
- `origin` remote configured in `C:\Users\dhruv\Documents\granthakosha\`.
- Credentials: `~/.git-credentials` holds a `github.com` token for `attr-cs` with scopes `gist, repo, workflow` (never commit or print it; `gh` CLI is not installed and not needed).

## How the pipeline runs in CI

`.github/workflows/pages.yml` has two jobs:

1. **build** (every push, PR and manual run)
   - `actions/checkout@v7`, `actions/setup-python@v7` (3.14), `actions/setup-node@v7` (24), `actions/configure-pages@v6`
   - `python deploy/build_all.py`
     - **Catalog step**: if `catalog/export/` already has data (committed export), it is used as-is. If the export is missing/empty (or `--rebuild-catalog` is passed), and `catalog/raw/*/items.jsonl` exists, the first available build entry point is run from the repo root:
       1. `$CATALOG_BUILD_CMD` (shell command)
       2. `pipeline/build.py`
       3. `pipeline/build_catalog.py`
       4. `pipeline/run.py`
       5. `pipeline/run_all.py`
       6. `Makefile` target `build` (`make build`)
       7. `run.sh` (`bash run.sh build`)
       8. `pipeline/export.py`
     - **Site step**: `node site/build.mjs` (reads `catalog/export/`, falls back to `site/fixtures/` with a visible "Sample fixture data" banner when the export is absent).
     - Writes `site/dist/.nojekyll` and prints a summary from `site/dist/build-info.json`.
   - `actions/upload-pages-artifact@v5` uploads `site/dist` with `include-hidden-files: true` (so `.nojekyll` is included).
2. **deploy** (only on push to `main` or manual run; skipped on PRs)
   - `actions/deploy-pages@v5` publishes the artifact to the `github-pages` environment.

> **Catalog build contract:** the data pipeline should expose one of the entry points above (preferred: `python pipeline/build.py`, which builds/normalizes/dedupes/indexes/exports from `catalog/raw/` without network access). If the pipeline's command differs, set the repository variable `CATALOG_BUILD_CMD` (Settings → Secrets and variables → Actions → Variables) or edit `deploy/build_all.py`.

## Run locally

```powershell
cd C:\Users\dhruv\Documents\granthakosha

# 1. Build catalog (only if catalog/export is missing and raw data exists) + site
python deploy\build_all.py

# Force a catalog rebuild from catalog/raw, then the site
python deploy\build_all.py --rebuild-catalog

# Site only (use committed catalog/export, or fixtures if absent)
python deploy\build_all.py --site-only

# 2. Preview the built site
cd site
node serve.mjs            # http://127.0.0.1:4173/
```

`python deploy\build_all.py` prints the data source (`catalog/export` vs `site/fixtures`), counts, page count, `site/dist` size and `.nojekyll` status.

## Publish (commit + push + verify)

One command installs the workflow, commits only `deploy/` and `.github/workflows/`, adds `origin` if missing, pushes `main`, and verifies repo + Pages + live site:

```powershell
cd C:\Users\dhruv\Documents\granthakosha
python deploy\publish.py                 # waits up to 180s for the live site to return HTTP 200
python deploy\publish.py --no-push       # commit locally only
```

Manual equivalent:

```powershell
python deploy\install.py                 # copies deploy/.github/workflows/*.yml -> .github/workflows/
git add deploy .github/workflows
git commit -m "deploy: GitHub Actions workflow for catalog + site build and GitHub Pages deploy" -- deploy .github/workflows
git push -u origin main
```

After the push, the workflow starts automatically. Check it with:

```powershell
python deploy\verify.py                  # repo, Pages config, workflows, recent runs, live site
python deploy\verify.py --wait 180       # poll the live URL until HTTP 200
```

Or open <https://github.com/attr-cs/granthakosha/actions>.

### Manual deploy / rebuild

- **Actions → "Build catalog + site and deploy to GitHub Pages" → Run workflow** (branch `main`). Tick `rebuild_catalog` to force `catalog/export` to be rebuilt from `catalog/raw` before the site build.
- Re-running the workflow redeploys the current `main` without a new commit.

## Verify

```powershell
python deploy\verify.py
```

Expected output when everything is healthy:

```
credential store : github.com token found
authenticated as : attr-cs (Dhruv Bhardwaj)
repository       : attr-cs/granthakosha | private=False | default_branch=main | ...
pages            : enabled | build_type=workflow | url=https://attr-cs.github.io/granthakosha/
workflow         : Build catalog + site and deploy to GitHub Pages | state=active | path=.github/workflows/pages.yml
run              : ... | push | completed/success | ...
live site        : HTTP 200 | https://attr-cs.github.io/granthakosha/ | title: ...
RESULT           : OK
```

## What to commit (and what not to)

The repo is public and GitHub rejects files over 100 MB (recommended repo size < 1 GB; Pages published site soft limit 1 GB, 100 GB/month bandwidth, 10 builds/hour).

Commit:
- `pipeline/`, `site/` (without `site/dist/`), `data/canon/`, `docs/`, `deploy/`, `.github/workflows/`, `README.md`
- `catalog/export/` JSON (the site's data contract) and small raw metadata (`catalog/raw/*/items.jsonl`, `manifest.json`, `README.md`)

Do **not** commit:
- `catalog/text/` (OCR text cache), `catalog/granthakosha.db`, `catalog/ocr/`, PDFs, `site/dist/`, `site/node_modules/`, `__pycache__/`, `*.pyc`, `.env`, credentials

If the export or raw metadata grows past ~1 GB, keep only the export in git and rebuild it in CI from a smaller committed raw subset, or move the data to a release asset / object storage later.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Live URL returns 404 right after the first deploy | Pages can take 1–2 minutes to propagate. Re-run `python deploy\verify.py --wait 180`; check the Actions run finished green. |
| Workflow does not appear under Actions | `.github/workflows/pages.yml` must be committed on the default branch `main` (run `python deploy\install.py` and push). |
| `Get Pages site failed` / `Not Found` in configure-pages | Pages source must be **GitHub Actions**: Settings → Pages → Build and deployment → Source = GitHub Actions (already set; re-check if changed). |
| Deploy job fails with environment protection | Settings → Environments → `github-pages` → allow `main` branch deployments. |
| Site deploys but shows "Sample fixture data" | `catalog/export/` is empty or not committed. Commit the export or commit `catalog/raw` + a pipeline build entry point, then re-run the workflow (tick `rebuild_catalog`). |
| `git push` rejected (non-fast-forward) | Someone else pushed first: `git pull --rebase origin main`, resolve, then `git push -u origin main`. Never force-push. |
| `git push` asks for credentials / 403 | Token in `~/.git-credentials` expired or lacks `repo`/`workflow` scope. Re-authenticate the `attr-cs` account and update the credential store; never paste tokens into files or chat. |
| Catalog build step fails in CI | The workflow fails on purpose instead of deploying stale/fixture data. Run `python deploy\build_all.py --rebuild-catalog` locally to reproduce, or set `CATALOG_BUILD_CMD` to the correct command. |
| `site/dist` approaches 1 GB | GitHub Pages soft limit. Reduce generated pages (e.g. cap edition pages) or move hosting to Cloudflare Pages / R2 later; the site is plain static files so it is portable. |

## Custom domain (later)

1. Add a `CNAME` file containing the domain to `site/dist/` during the build (copy `deploy/CNAME` in `deploy/build_all.py` if added).
2. Settings → Pages → Custom domain, then configure DNS (`A`/`AAAA` or `CNAME` to `attr-cs.github.io`).
3. Enable "Enforce HTTPS".

## Files in `deploy/`

| File | Purpose |
|---|---|
| `.github/workflows/pages.yml` | Canonical GitHub Actions workflow (installed to `.github/workflows/pages.yml`) |
| `.nojekyll` | Empty marker copied into `site/dist/.nojekyll` on every build |
| `build_all.py` | One command: catalog build (when needed/possible) + site build + `.nojekyll` + summary |
| `install.py` | Copies workflows into `.github/workflows/` and `.nojekyll` into `site/dist/` (`--check` to verify) |
| `publish.py` | Install + commit `deploy/` and `.github/workflows/` + add `origin` + push `main` + verify |
| `verify.py` | Checks repo, Pages config, workflows, recent runs and the live site (token read in-process, never printed) |
| `README-section.md` | Draft section for the repository root `README.md` |
| `docs/deploy.md` | This document |
