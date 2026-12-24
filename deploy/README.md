# deploy/ — GitHub repo, Actions CI and Pages

Everything needed to build the catalog + static site and publish it to GitHub Pages.

- Repo: <https://github.com/attr-cs/granthakosha> (public)
- Live site: <https://attr-cs.github.io/granthakosha/>
- Pages source: GitHub Actions (`build_type: workflow`)

## Quick start

```powershell
cd C:\Users\dhruv\Documents\granthakosha

python deploy\build_all.py        # build catalog (when needed) + site -> site/dist/ (+ .nojekyll)
python deploy\install.py          # copy deploy/.github/workflows/*.yml -> .github/workflows/
python deploy\publish.py          # install + commit deploy/ & .github/workflows/ + push main + verify
python deploy\verify.py           # check repo, Pages config, workflow runs, live site
```

Preview locally: `cd site && node serve.mjs` → <http://127.0.0.1:4173/>

## Files

| File | Purpose |
|---|---|
| `.github/workflows/pages.yml` | Canonical workflow: build catalog + site, upload Pages artifact, deploy (push to `main`, PR build-only, `workflow_dispatch` with `rebuild_catalog`) |
| `.nojekyll` | Empty marker copied to `site/dist/.nojekyll` on every build |
| `build_all.py` | One command: catalog build (if export missing / `--rebuild-catalog`) + `node site/build.mjs` + `.nojekyll` + summary |
| `install.py` | Copies workflows to `.github/workflows/` and `.nojekyll` to `site/dist/`; `--check` verifies |
| `publish.py` | Install, commit only `deploy/` + `.github/workflows/`, add `origin`, push `main`, verify |
| `verify.py` | Repo, Pages config, workflows, recent runs, live site (token read in-process from `~/.git-credentials`, never printed) |
| `README-section.md` | Draft section for the repository root `README.md` |
| `docs/deploy.md` | Exact steps, catalog build contract, limits, troubleshooting |

## Catalog build contract

`build_all.py` uses the committed `catalog/export/` when it has data. If the export is missing/empty (or `--rebuild-catalog` is passed) and `catalog/raw/*/items.jsonl` exists, it runs the first available entry point from the repo root:

1. `$CATALOG_BUILD_CMD` (shell command)
2. `pipeline/build.py`
3. `pipeline/build_catalog.py`
4. `pipeline/run.py`
5. `pipeline/run_all.py`
6. `Makefile` target `build` (`make build`)
7. `run.sh` (`bash run.sh build`)
8. `pipeline/export.py`

If none exists, the catalog step is skipped and the site builds from `site/fixtures/` (clearly labelled "Sample fixture data").
