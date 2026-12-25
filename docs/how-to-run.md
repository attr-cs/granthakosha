# How to run

All commands run from `C:\Users\dhruv\Documents\granthakosha\` (Git Bash, WSL, PowerShell or
Linux/macOS). Python 3.14 is required; the core pipeline uses the standard library only
(`PyYAML` is optional and used to read `data/canon/*.yaml` when installed).

## One-command targets

```bash
./run.sh harvest      # Internet Archive metadata -> catalog/raw/ia/items.jsonl (resumable)
./run.sh normalize    # raw JSONL -> editions + norm_meta
./run.sh dedupe       # group into works, duplicates, persons, lineage, versions
./run.sh layers       # ingest topics / work_topics / edition_topics from data/
./run.sh validate     # quality flags + notes
./run.sh text         # fetch IA _djvu.txt + sibling texts -> passages
./run.sh index        # rebuild FTS5 tables
./run.sh export       # write catalog/export/ JSON contract
./run.sh build        # normalize + dedupe + layers + validate
./run.sh all          # harvest + build + text + index + export
./run.sh status       # table counts, export scope, du -sh
```

With GNU make / `mingw32-make` on Windows:

```bash
mingw32-make harvest
mingw32-make build
mingw32-make index
mingw32-make export
mingw32-make all
mingw32-make status
```

## Useful flags

```bash
python pipeline/harvest_ia.py --status          # leaf progress (done/total, items)
python pipeline/harvest_ia.py --workers 12      # parallel scrape workers (default 12)
python pipeline/harvest_ia.py --max-items 5000  # smoke test / partial batch
python pipeline/normalize.py --only internet_archive,gretil
python pipeline/fetch_text.py --max-books 300 --max-bytes 2147483648 --per-work 3
python pipeline/fetch_text.py --siblings-only   # only sibling e-texts
python pipeline/fetch_text.py --ia-only --all-relevant   # include non-core relevant works
python pipeline/fetch_text.py --retry-failed    # retry previously failed downloads
python pipeline/export.py --max-works 3500 --max-editions 18000 --max-passages 12000
python pipeline/export.py --no-full             # skip full/*.jsonl.gz dump
```

## Resuming and re-running

- **IA harvest** is resumable: `catalog/raw/ia/state.json` stores each leaf's cursor and item
  count. Re-running `harvest_ia.py` continues where it stopped. Delete `state.json` to start
  over (append to `items.jsonl` is idempotent at normalize time — editions are upserted by id).
- **normalize / dedupe / layers / validate / index / export** are idempotent re-runs.
- **fetch_text** skips editions already recorded as `ok` in `text_files`; failed downloads are
  retried with `--retry-failed`.

## Typical full rebuild

```bash
./run.sh harvest          # ~10-20 min for ~1.02M IA items (network dependent)
./run.sh normalize        # ~5-10 min for ~1M items
./run.sh dedupe           # ~1-3 min
./run.sh layers           # seconds
./run.sh text --max-books 300   # core corpus texts (IA + sibling e-texts)
./run.sh validate         # ~1-2 min
./run.sh index            # ~1-3 min
./run.sh export           # ~1-2 min
./run.sh status
```

## Troubleshooting

- **IA scrape stalls / times out**: the scrape API is slow when `description` is requested;
  `harvest_ia.py` deliberately requests a 12-field fast set. If requests still time out, the
  worker retries with backoff and leaves the leaf pending for the next pass; re-run to resume.
- **IA `_djvu.txt` 503**: `fetch_text.py` retries with backoff and falls back to the metadata
  API to find the `_djvu.txt` filename; failures are recorded in `text_files` with
  `status='error'` and flagged `broken` by `validate.py`.
- **No `make` on Windows**: use `./run.sh` (Git Bash) or `mingw32-make`.
- **Sibling raw outputs**: any `catalog/raw/<source>/items.jsonl` following the source raw
  contract is picked up automatically by `normalize.py`; texts referenced by `text_path` are
  ingested by `fetch_text.py`.
- **Disk**: check `du -sh .`; text cache is capped by `--max-bytes` (default 2 GB per run,
  hard budget 20 GB); no PDFs are stored.
