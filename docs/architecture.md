# Architecture

Granthakosha is a single-folder, file-based data platform. Everything is plain files
(JSONL, gzip, SQLite, JSON) so any thread or tool can read it without a server.

```
sources (Internet Archive + sibling harvesters)
        │  raw contract: catalog/raw/<source>/items.jsonl (+ text/)
        ▼
   normalize.py      title/author/commentator/translator extraction, type, taxonomy,
        │            relevance, language/script/year/pages guesses  -> editions + norm_meta
        ▼
   dedupe.py         canon seed match, exact + fuzzy grouping into works, duplicate_of,
        │            persons, lineage edges, versions timeline      -> works/persons/lineage/versions
        ▼
   ingest_layers.py  sibling topics (topics, topic_edges, work_topics, edition_topics)
        │            + canon topics/edges                           -> topics tables
        ▼
   fetch_text.py     IA _djvu.txt (gzip) + sibling texts -> passages (page/verse level)
        │
        ▼
   validate.py       quality flags + notes (ok/broken/truncated/partial/low_ocr/unverified)
        │
        ▼
   index.py          FTS5: passages_fts, works_fts, editions_fts, topics_fts
        │
        ▼
   export.py         catalog/export/: works.json, editions.json, persons.json, lineage.json,
                     versions.json, topics.json, stats.json, passages.jsonl, works/<id>.json,
                     full/*.jsonl.gz
```

## Stages

1. **Harvest (`harvest_ia.py`)** — Internet Archive metadata via `services/search/v1/scrape`
   with cursor pagination, 12 parallel workers, 5,000-item pages. The identifier space is
   partitioned into 166 static leaves (JaiGyan DLI 2015 numeric buckets, `in.*`, `dli.*`,
   first-character buckets, Hindu subject query, `language:san`), so no slow count queries
   are needed and leaves run in parallel. State (`catalog/raw/ia/state.json`) stores each
   leaf's cursor; the harvest is resumable and logs to `harvest_log`.
   - `in.gazette*` (~846k government gazette issues inside JaiGyan) are excluded as
     out-of-scope periodicals; the exclusion is part of the query and documented in
     `catalog/raw/ia/README.md`.
   - `description` is omitted from the bulk scrape fields: including it makes IA's scrape
     API ~7× slower (26s vs 4s per 10k items). Titles, subjects, language, collection,
     publisher, year, size and downloads are kept; full metadata for any item remains at
     `https://archive.org/metadata/<id>`.
2. **Normalize (`normalize.py`)** — reads `catalog/raw/ia/items.jsonl` and every sibling
   `catalog/raw/*/items.jsonl`. Extracts commentator/translator/editor/author from title
   patterns (`with commentary of …`, `bhashya`, `tika`, `translated by …`, `edited by …`),
   edition type, taxonomy category/subcategory, a Hindu/Vedic relevance score (title,
   subject, description keywords + language + collection), language codes, script, year,
   pages, and a conservative base title + work key. Raw metadata is preserved in
   `editions.metadata_json`; derived fields live in `norm_meta`.
3. **Dedupe + group (`dedupe.py`)** — loads `data/canon/*.yaml` (works, persons, lineage,
   versions) as canonical; matches editions to canonical works by normalized alias; groups
   the rest by work key (base title + type + author/commentator/translator). Commentary
   editions become commentary works (`parent_work_id` = base work, `commentary_on` edge);
   translations stay editions of the base work. Fuzzy merge only when base-title similarity
   ≥ 0.93 and type/author/commentator/translator agree; ambiguous cases stay separate
   provisional works. Exact duplicates (same base title + author + pages + year + type, or
   same file hash) get `duplicate_of`. Builds persons, metadata-derived lineage edges
   (`authored_by`, `commented_by`, `translated_by`, `commentary_on`), printed/digitized
   version events, and ingests `data/lineage-extracted/edges.jsonl`.
4. **Layers (`ingest_layers.py`)** — loads topics from `data/canon/topics.yaml`,
   `data/canon/topic_edges.yaml`, `data/topics/topics.jsonl`, `candidate_topics.jsonl`,
   `topic_edges.jsonl`, and book-level tags from `data/topics/work_topics.jsonl` and
   `edition_topics.jsonl`. Topics are book-level subject tags (not passage-level mentions).
5. **Text (`fetch_text.py`)** — sibling e-texts from `catalog/raw/<source>/<text_path>` are
   chunked into passages; IA `_djvu.txt` files are downloaded core-corpus-first (Gita,
   Upanishads, Ramayana, Mahabharata, Puranas, Vedas, Brahma Sutras, Yoga Sutras,
   Manusmriti, ...), gzipped to `catalog/text/ia/`, split on `\f` into page passages with
   deep links. Measures bytes/book and enforces a cache budget (default 2 GB per run,
   hard cap 20 GB).
6. **Validate (`validate.py`)** — assigns `quality` + `quality_notes` to every edition:
   metadata-only items stay `unverified`; fetched texts are checked for gzip integrity,
   length, OCR character quality (`low_ocr`), page coverage (`partial`), short last page
   (`truncated`), unreadable/empty (`broken`). Retries file reads with backoff.
7. **Index (`index.py`)** — rebuilds standalone FTS5 tables (`unicode61 remove_diacritics 2`)
   whose rowids mirror the base tables: `passages_fts(text, translation)`,
   `works_fts(title_sa, title_translit, title_en, aliases, description)`,
   `editions_fts(title, author, publisher)`, `topics_fts(name, aliases, description)`.
8. **Export (`export.py`)** — writes the JSON contract in `catalog/export/` (see
   `catalog/export/SCHEMA.md`). The top-level files are a curated, deduplicated site catalog
   (all canonical works + top provisional works by core-corpus score, capped editions and
   passages) because the static site writes one page per work/edition/person. The complete
   catalog (every harvested edition, including unclassified items) is in
   `catalog/granthakosha.db` and `catalog/export/full/*.jsonl.gz`.

## Design decisions

- **SQLite + JSON exports, no server.** SQLite gives fast joins/FTS for the pipeline and
  agent access; JSON exports give the static site and deploy a stable, cacheable contract.
- **Curated export vs full catalog.** ~1M IA editions cannot each become a static HTML page;
  the export selects the core corpus and canonical works, while the full catalog stays in
  the DB and gzipped JSONL dump. Selection caps are CLI flags.
- **Internal tables.** `norm_meta`, `text_files` hold pipeline state; they are not part of
  the public export contract.
- **Topics are book-level tags.** `work_topics` (grouped works) and `edition_topics`
  (ungrouped items) replace passage-level topic mention counting; `topics.json` still
  carries a work-level `topic_mentions` array for the site loader.
- **Disk budget.** No PDFs; text cache gzipped; raw IA JSONL is ~1.5 GB for ~1M items;
  DB ~2-3 GB; export ~200 MB (full dump ~85 MB gzipped). Total stays far below 30 GB.
- **Resumability.** IA harvest state per leaf; text fetch skips `text_files.status='ok'`;
  normalize/dedupe/validate/index/export are idempotent re-runs.
