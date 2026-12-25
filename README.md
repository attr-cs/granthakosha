# Granthakosha (ग्रन्थकोश)

A public, deduplicated, structured catalog of Hindu and Vedic texts — with provenance,
lineage, versions, book-level topics and full-text search. Everything lives in this one
folder (`C:\Users\dhruv\Documents\granthakosha\`), capped at 30 GB.

> Working name: **Granthakosha** ("treasury of books"). See `docs/` for the data model,
> architecture and runbook, and `catalog/export/SCHEMA.md` for the JSON export contract.

## What is here

| Path | Owner | What |
|---|---|---|
| `pipeline/` | data foundation | core pipeline: IA harvest, normalize, dedupe, validate, text fetch, FTS index, layer ingest, export |
| `pipeline/sources/`, `pipeline/topics/`, `pipeline/lineage/`, `pipeline/ocr/` | sibling threads | source harvesters (GRETIL, SARIT, Sanskrit Documents, Gita Supersite, Vedabase, ...), topic tagging, lineage extraction, OCR pilot |
| `catalog/raw/ia/` | data foundation | Internet Archive raw metadata (`items.jsonl`, `state.json`, `manifest.json`) |
| `catalog/raw/<source>/` | sibling threads | source raw contract (`items.jsonl`, `text/`, `manifest.json`, `README.md`) |
| `catalog/granthakosha.db` | data foundation | SQLite catalog (works, editions, persons, lineage_edges, versions, passages, topics, work_topics, edition_topics, sources, harvest_log + FTS5) |
| `catalog/text/` | data foundation | gzipped text cache (IA `_djvu.txt` OCR text) |
| `catalog/export/` | data foundation | JSON export contract read by the site, agent access layer and deploy |
| `data/canon/` | canon thread | canonical seed: works, persons, lineage, versions, topics, topic edges |
| `data/topics/`, `data/lineage-extracted/` | topics / lineage threads | book-level topic tags, extracted lineage edges |
| `site/` | site thread | static platform UI |
| `agent/` | agent access thread | static JSON API, MCP server, CLI, docs |
| `deploy/` | deploy thread | GitHub Pages build + deploy |
| `docs/` | data foundation | architecture, data model, how to run |

## Quick start

```bash
# from C:\Users\dhruv\Documents\granthakosha (Git Bash / WSL / Linux / macOS)
./run.sh harvest      # Internet Archive metadata -> catalog/raw/ia/items.jsonl (resumable)
./run.sh build        # normalize + dedupe + ingest sibling layers + validate
./run.sh text         # fetch IA _djvu.txt + sibling texts -> passages
./run.sh index        # rebuild FTS5 (passages, works, editions, topics)
./run.sh export       # write catalog/export/ JSON contract
./run.sh all          # harvest -> build -> text -> index -> export
./run.sh status       # table counts + export scope + du -sh
```

`Makefile` exposes the same targets (`mingw32-make build`, `make all`, ...). Python 3.14
stdlib only for the core pipeline; `PyYAML` is used when available to read `data/canon/*.yaml`
(already installed on this machine).

## Data sources

- **Internet Archive** (primary): JaiGyan books (`collection:JaiGyan AND NOT identifier:in.gazette*`,
  ~1.02M items), `digitallibraryindia` (subset of JaiGyan), plus Hindu subject and `language:san`
  queries outside JaiGyan. Metadata via `services/search/v1/scrape`; OCR text via
  `https://archive.org/download/<id>/<id>_djvu.txt`, split on form-feed `\f` into page-level
  passages with deep links `https://archive.org/details/<id>/page/n<page>`.
- **Sibling source threads** (raw contract `catalog/raw/<source>/items.jsonl`): GRETIL, SARIT,
  sanskrit/data, Sanskrit Documents, Sacred-Texts, Wikisource, Gita Supersite, Valmiki Ramayana,
  Vedabase, Vedic Scriptures, Mahabharata, Bhagavad-Gita.org. The data pipeline ingests every
  `catalog/raw/*/items.jsonl` it finds; their harvesters live in `pipeline/sources/`.

## Truth & provenance rules

- Unknown stays unknown: missing fields are `NULL`, never invented.
- Every edition keeps its `source`, `source_url`, `download_url`, `text_url` and raw source
  metadata (`metadata_json` in the DB; `metadata.raw` in raw JSONL).
- Broken / truncated / partial / low-OCR items are flagged in `editions.quality` +
  `quality_notes`; nothing is silently dropped.
- Duplicates are flagged (`editions.duplicate_of`), ambiguous matches stay separate
  provisional works (never a silent merge).
- No PDFs are bulk-downloaded; metadata + OCR/e-text only.

## Storage

Total folder must stay ≤ 30 GB. Text cache target ≤ 20 GB (gzip). Run `./run.sh status` or
`du -sh .` for current usage; the latest measured numbers are in the run report.

## Docs

- [`docs/architecture.md`](docs/architecture.md) — pipeline stages, data flow, design decisions
- [`docs/data-model.md`](docs/data-model.md) — SQLite schema, FTS5, internal tables, export contract
- [`docs/how-to-run.md`](docs/how-to-run.md) — commands, flags, resume, troubleshooting
- [`catalog/export/SCHEMA.md`](catalog/export/SCHEMA.md) — JSON export contract for site/agent/deploy
