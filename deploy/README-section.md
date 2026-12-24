## Live site & deployment

- **Live site:** <https://attr-cs.github.io/granthakosha/>
- **Repository:** <https://github.com/attr-cs/granthakosha> (public)
- **Hosting:** GitHub Pages, deployed from GitHub Actions (`.github/workflows/pages.yml`)

Every push to `main` runs the workflow: it builds the catalog export when needed, builds the static site into `site/dist/` (zero-dependency Node generator), writes `.nojekyll`, and deploys `site/dist/` to GitHub Pages. Pull requests run the same build without deploying. Manual runs: **Actions → "Build catalog + site and deploy to GitHub Pages" → Run workflow** (tick `rebuild_catalog` to rebuild `catalog/export/` from `catalog/raw/` first).

```bash
# Local build (catalog when needed + site) and preview
python deploy/build_all.py
cd site && node serve.mjs          # http://127.0.0.1:4173/

# Publish current repo state to GitHub and verify Pages
python deploy/publish.py           # installs workflow, commits deploy/ + .github/workflows/, pushes main, verifies
python deploy/verify.py            # repo, Pages config, workflow runs, live site
```

The site reads `catalog/export/` when present and falls back to the clearly labelled sample fixture in `site/fixtures/` otherwise. Full steps, the catalog build contract and troubleshooting are in [`deploy/docs/deploy.md`](deploy/docs/deploy.md).
