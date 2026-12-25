# Data model

SQLite database: `catalog/granthakosha.db` (SQLite 3.50, WAL mode). Schema source:
`pipeline/schema.sql`. JSON export contract: `catalog/export/SCHEMA.md`.

## Public tables (master plan)

### `works` — canonical texts
`id` (slug PK) · `title_sa` · `title_translit` (IAST) · `title_en` · `aliases` (JSON array) ·
`category` · `subcategory` · `tradition` (JSON array) · `language` · `script` ·
`period_traditional` · `period_scholarly` · `author_id` · `parent_work_id` (commentary/part-of) ·
`part_of_work_id` · `description` · `status` (`canonical` | `provisional`) · `created_at` · `updated_at`

Indexes: `category`, `status`, `author_id`, `parent_work_id`.

### `editions` — every concrete item (scan, e-text, translation, commentary)
`id` (PK: `ia:<identifier>`, `gretil:<id>`, `sd:<path>`, ...) · `work_id` (nullable — unclassified
items are still catalogued) · `title` · `type` (`original` | `commentary` | `translation` |
`transliteration` | `study` | `compilation` | `periodical` | `unknown`) · `author_id` · `editor` ·
`publisher` · `place` · `year` · `language` · `script` · `pages` · `source` · `source_item_id` ·
`source_url` · `download_url` · `text_url` · `file_sha256` · `file_size` · `license` · `rights` ·
`quality` (`ok` | `broken` | `truncated` | `partial` | `low_ocr` | `unverified` | `unknown`) ·
`quality_notes` · `duplicate_of` (edition id when exact duplicate) · `harvested_at` ·
`metadata_json` (raw source metadata — provenance)

Indexes: `work_id`, `duplicate_of`, `source`, `quality`, `year`.

### `persons`
`id` (PK) · `name` · `aliases` (JSON) · `roles` (JSON: author, commentator, translator, editor,
publisher, guru, shishya) · `dates` · `tradition` · `bio` · `guru_ids` (JSON) · `shishya_ids` (JSON) ·
`source_url`

### `lineage_edges`
`id` (PK) · `from_type` (`person` | `work`) · `from_id` · `to_type` · `to_id` · `relation`
(`guru_of` | `shishya_of` | `commentary_on` | `translation_of` | `quotes` | `cites` | `part_of` |
`authored_by` | `commented_by` | `translated_by` | `revised_by`) · `evidence_edition_id` ·
`evidence_quote` · `source_url` · `confidence` (`high` | `medium` | `low`)

### `versions` — git-log-like timeline per work
`id` (PK) · `work_id` · `edition_id` · `seq` · `date_label` · `date_start` · `date_end` ·
`event` (`composed` | `revised` | `commented` | `translated` | `printed` | `scanned` | `digitized`) ·
`actor_id` · `notes` · `source_url`

Canon versions come from `data/canon/versions.yaml`; metadata-derived events are `printed`
(edition year, when known) and `digitized` (Internet Archive scan, date unknown → NULL).

### `passages` — searchable text units
`id` (PK) · `edition_id` · `work_id` · `location` (e.g. `2.47`, `p. 123`, `§12`) · `text` · `lang` ·
`translation` · `translation_lang` · `source_url` (deep link to scan page / e-text)

IA passages are page-level (`p. N`, deep link `https://archive.org/details/<id>/page/n<N-1>`);
sibling e-texts are chunked (`§N`).

### `topics` — book-level subject tags
`id` (PK slug) · `name` · `name_sa` · `aliases` (JSON: Devanagari, IAST, English, regional) ·
`type` (`concept` | `deity` | `person` | `place` | `text` | `ritual` | `mantra` | `herb` |
`festival` | `school` | `term` | `other`) · `description` · `parent_topic_id` · `source_url` ·
`status` (`canonical` | `provisional`)

### `topic_edges`
`id` (PK) · `from_topic_id` · `to_topic_id` · `relation` (`broader` | `narrower` | `related` |
`synonym` | `part_of`) · `confidence`

### `work_topics` / `edition_topics` — book-level topic tags (updated 2026-12-24)
- `work_topics`: `id` · `work_id` · `topic_id` · `confidence` · `method` (`seed` | `extracted` |
  `curated`) · `evidence`
- `edition_topics`: `id` · `edition_id` · `topic_id` · `confidence` · `method` · `evidence`

`topic_mentions` (legacy passage-level) remains in the schema but is no longer populated or
exported.

### `sources` / `harvest_log`
- `sources`: `id` · `name` · `base_url` · `kind` · `license` · `notes` · `last_harvested_at` · `item_count`
- `harvest_log`: `id` · `source` · `query` · `cursor` · `items` · `errors` · `started_at` · `finished_at`

## FTS5 (standalone; rowid mirrors the base table rowid; rebuilt by `index.py`)

| FTS table | Columns | Mirrors |
|---|---|---|
| `passages_fts` | `text`, `translation` | `passages` |
| `works_fts` | `title_sa`, `title_translit`, `title_en`, `aliases`, `description` | `works` |
| `editions_fts` | `title`, `author`, `publisher` | `editions` (+ person name / author_name) |
| `topics_fts` | `name`, `aliases`, `description` | `topics` |

Tokenizer: `unicode61 remove_diacritics 2` (IAST diacritics fold: ā→a, ṛ→r, ś→s, ...; Devanagari
words are indexed as tokens).

## Internal pipeline tables (not part of the export contract)

- `norm_meta` — per-edition normalized fields: `source`, `relevance` (Hindu/Vedic score),
  `category`, `subcategory`, `type_guess`, `base_title`, `norm_title`, `norm_author`, `work_key`,
  `author_name`, `commentator`, `translator`, `editor_name`, `title_sa`, `title_translit`,
  `title_en`, `pages_guess`, `year_guess`, `language_guess`, `script_guess`, `text_path`, `updated_at`
- `text_files` — fetched text metadata: `edition_id`, `path`, `bytes_gz`, `bytes_raw`, `pages`,
  `sha256`, `fetched_at`, `status` (`ok` | `error`), `notes`

## JSON export contract (`catalog/export/`)

See `catalog/export/SCHEMA.md` for the full contract. Summary:

- `works.json`, `editions.json`, `persons.json`, `lineage.json`, `versions.json` — arrays of
  objects mirroring the tables above (curated site catalog: canonical works + top provisional
  works, deduplicated editions, capped passages).
- `topics.json` — `{generated_at, topics[], topic_edges[], topic_mentions[] (work-level rows),
  work_topics[], edition_topics[], mention_counts{}}`.
- `passages.jsonl` — selected searchable passages (core corpus first).
- `stats.json` — `export_scope`, `db` counts, `full_dump`, `sources`.
- `works/<work_id>.json` — `{work, editions, versions, lineage, persons, passages,
  passages_total, topics}`.
- `full/*.jsonl.gz` — complete catalog dump (works, editions, persons, lineage, versions,
  topics, topic_edges, work_topics, edition_topics, passages).
