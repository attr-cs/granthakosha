# Granthakosha API v1

Static, versioned, CORS-open JSON over the Granthakosha catalog. No server code is required: every endpoint is a file.

- Local base URL: `http://127.0.0.1:8787/api/v1/` (run `python agent/api/serve.py`)
- GitHub Pages base URL (once deploy copies the output into `site/dist/api/v1`): `https://attr-cs.github.io/granthakosha/api/v1/`
- Local files: `agent/api/v1/` (built from `catalog/export/`), `agent/api/v1-fixtures/` (built from `agent/fixtures/`)

## Conventions

- **Versioning**: the major version is in the path (`/api/v1/`). `index.json` carries `"api_version": "v1"`. Breaking changes get `/api/v2/`.
- **CORS**: `Access-Control-Allow-Origin: *` on every response (GitHub Pages sends it; `serve.py` sends it, including `OPTIONS` preflight).
- **Encoding**: UTF-8 JSON (`application/json; charset=utf-8`); `passages.jsonl` is newline-delimited JSON (`application/x-ndjson; charset=utf-8`).
- **Unknown values**: `null`. Nothing is guessed or filled in.
- **Ids**: work ids are slugs (`bhagavad-gita`, `w-...` for provisional works); edition ids are `source:item` (`ia:...`, `sd:...`, `sarit:...`, `gitasupersite:...`, `vedicscriptures:...`, `valmikiramayan:...`, `sanskrit-data:...`); person ids are slugs (`vyasa`, `shankara`); topic ids are slugs (`yoga`, `dreams`).
- **Citations**: every edition carries `source_url` (and usually `download_url`, `text_url`); every passage carries `source_url` when the source provides a deep link. Cite the id plus `source_url` (or the `api_path`).
- **Fixture marker**: `index.json` and `stats.json` have `"fixture": true` when built from `agent/fixtures/`. Never present fixture data as real catalog data.
- **`api_path`**: relative path of the record's detail file (for example `works/bhagavad-gita.json`), when one exists.

## Endpoint index

| Endpoint | Returns |
|---|---|
| `GET index.json` | API metadata, counts, endpoint map |
| `GET stats.json` | Catalog statistics (export scope, DB counts, sources) |
| `GET works.json` | All works (full records) |
| `GET works-index.json` | Compact work list for browse/search |
| `GET works/{work_id}.json` | One work with editions, versions, lineage, persons, topics, passages |
| `GET editions.json` | All editions (full records, without raw `metadata_json`) |
| `GET editions-index.json` | Compact edition list |
| `GET persons.json` | All persons |
| `GET topics.json` | Topics, topic edges, work-topic assignments, mention counts |
| `GET topics/{topic_id}.json` | One topic with related topics and tagged works |
| `GET lineage.json` | All lineage edges (with evidence) |
| `GET lineage-index.json` | Compact lineage edges |
| `GET versions.json` | All version timeline events |
| `GET search-index.json` | Compact searchable records for works, topics, persons, editions |
| `GET passages.jsonl` | All exported passages, one JSON object per line |
| `GET categories.json` | Taxonomy with work counts by category and subcategory |

## `index.json`

```json
{
  "api_version": "v1",
  "name": "Granthakosha API",
  "generated_at": "2026-12-24T19:01:07Z",
  "source": "export",
  "fixture": false,
  "counts": {"works": 4098, "works_canonical": 585, "editions": 4393, "persons": 11204,
             "lineage_edges": 19907, "versions": 889, "topics": 797, "topic_edges": 2294,
             "work_topics": 0, "passages": 12000},
  "endpoints": {"works": "works.json", "work_detail": "works/{work_id}.json", "...": "..."},
  "cors": "Access-Control-Allow-Origin: *",
  "citation": "Granthakosha API v1 (https://github.com/attr-cs/granthakosha). Cite the work/edition id and source_url of each record."
}
```

`source` is `export`, `db`, or `fixtures`.

## `stats.json`

The export's `stats.json` (or the DB-computed equivalent): `generated_at`, `export_scope` (counts of exported records), `db` (full catalog counts, quality distribution, categories, source item counts), `full_dump` (when present), `sources` (source registry). Fixture builds add `"fixture": true`.

## Works

### `works.json`

Array of work records:

| Field | Type | Notes |
|---|---|---|
| `id` | string | slug |
| `title_sa`, `title_translit`, `title_en` | string \| null | Devanagari, IAST, English |
| `aliases` | string[] | alternate titles |
| `category`, `subcategory` | string \| null | taxonomy ids (see `categories.json`) |
| `tradition` | string[] | e.g. `["vedic", "vedanta"]` |
| `language`, `script` | string \| null | e.g. `sanskrit`, `devanagari` |
| `period_traditional`, `period_scholarly` | string \| null | as recorded |
| `author_id` | string \| null | person id |
| `parent_work_id`, `part_of_work_id` | string \| null | commentary parent / part-of |
| `description` | string \| null | |
| `status` | `canonical` \| `provisional` | |
| `created_at`, `updated_at` | ISO timestamp \| null | |

### `works-index.json`

Compact array sorted by `id`:

```json
{"id": "bhagavad-gita", "title_sa": "भगवद्गीता", "title_translit": "Bhagavadgītā", "title_en": "Bhagavad Gita",
 "category": "itihasa", "subcategory": "mahabharata", "author_id": null, "status": "canonical",
 "editions": 12, "passages": 0, "topics": [], "api_path": "works/bhagavad-gita.json"}
```

`editions` counts non-duplicate editions; `passages` is `passages_total` from the work detail; `topics` lists topic ids assigned to the work. `file` is present only when the detail filename differs from the id.

### `works/{work_id}.json`

```json
{
  "work": { "...": "work record" },
  "editions": [ { "...": "edition records" } ],
  "versions": [ { "...": "version records" } ],
  "lineage": [ { "...": "lineage edges touching this work" } ],
  "persons": [ { "...": "person records referenced by the work, its editions, or its lineage" } ],
  "passages": [ { "...": "up to 200 passages for this work" } ],
  "passages_total": 0,
  "topics": [ {"id": "dreams", "name": "Dreams", "name_sa": "स्वप्न", "type": "concept",
               "count": 3, "method": "curated", "confidence": "high"} ],
  "counts": {"editions": 12, "editions_total": 12, "versions": 36, "lineage": 28, "passages_total": 0},
  "api_path": "works/bhagavad-gita.json"
}
```

- `passages_total` is the total known for the work in the source catalog; `passages` is capped at 200 (export contract).
- `topics` is populated from work-topic assignments (`work_topics` / `topic_mentions`). It is `[]` when the source has no assignments.
- Work ids containing characters unsafe for filenames get a `file` mapping in `works-index.json`; use `api_path` to fetch the detail file.

## Editions

### `editions.json`

Array of edition records (raw `metadata_json` is omitted to keep the payload small; the DB backend and `catalog/export/full/editions.jsonl.gz` carry it):

`id`, `work_id`, `title`, `type` (`original`, `commentary`, `translation`, `transliteration`, `study`, `compilation`, `periodical`, `unknown`), `author_id`, `editor`, `publisher`, `place`, `year`, `language`, `script`, `pages`, `source`, `source_item_id`, `source_url`, `download_url`, `text_url`, `file_sha256`, `file_size`, `license`, `rights`, `quality` (`ok`, `broken`, `truncated`, `partial`, `low_ocr`, `unverified`, `unknown`), `quality_notes`, `duplicate_of`, `harvested_at`. Export records may also carry normalization fields (`author_name`, `commentator`, `translator`, `category`, `subcategory`, `base_title`, `relevance`, `n_title_sa`, `n_title_translit`, `n_title_en`).

### `editions-index.json`

```json
{"id": "ia:in.ernet.dli.2015.101359", "work_id": "bhagavad-gita", "title": "The Bhagavad Gita",
 "type": "unknown", "author_id": "franklin-edgerton", "author_name": "Franklin_edgerton",
 "year": "1946", "language": "en", "source": "internet_archive", "pages": null,
 "quality": "unknown", "duplicate_of": null}
```

There are no per-edition files; look up an edition in `editions.json` by `id`, or use `get_edition` in the MCP server (DB backend adds parsed `metadata`, `text_file`, and `passages_count`).

## Persons

### `persons.json`

Array of person records: `id`, `name`, `aliases` (string[]), `roles` (string[]), `dates`, `tradition`, `bio`, `guru_ids` (string[]), `shishya_ids` (string[]), `source_url`.

There are no per-person files; look up by `id` in `persons.json`, or use the MCP `get_person` tool / Python client `person(id)`, which enrich the record with authored works, editions, and lineage edges.

## Topics

### `topics.json`

```json
{
  "generated_at": "2026-12-24T19:01:07Z",
  "topics": [ {"id": "yoga", "name": "Yoga", "name_sa": "योग", "aliases": ["Yoga", "योग", "union"],
               "type": "concept", "description": "...", "parent_topic_id": null,
               "source_url": "...", "status": "canonical", "works_count": 0, "mention_count": 0} ],
  "topic_edges": [ {"id": "te-0001", "from_topic_id": "asteya", "to_topic_id": "yama",
                    "relation": "broader", "confidence": "high"} ],
  "work_topics": [ {"work_id": "swapna-shastra", "topic_id": "dreams", "count": 3,
                    "method": "curated", "confidence": "high"} ],
  "mention_counts": {"dreams": {"count": 3, "works": 1}}
}
```

`work_topics` is aggregated from `topic_mentions` (and any explicit `work_topics` in the export). It is empty in the current real export because `topic_mentions` has no rows yet.

### `topics/{topic_id}.json`

```json
{
  "topic": { "...": "topic record" },
  "related": [ {"id": "subconsciousness", "name": "Subconsciousness", "relation": "related",
                "direction": "out", "confidence": "medium"} ],
  "works": [ {"id": "swapna-shastra", "title_sa": "स्वप्नशास्त्र", "title_translit": "Svapnaśāstra",
              "title_en": "Swapna Shastra", "category": "other", "count": 3,
              "method": "curated", "confidence": "high", "api_path": "works/swapna-shastra.json"} ],
  "mention_count": 3,
  "works_count": 1,
  "api_path": "topics/dreams.json"
}
```

`related` lists outgoing edges (`direction: "out"`) and incoming edges (`direction: "in"`) exactly as stored in `topic_edges`; the relation label is not reinterpreted.

## Lineage

### `lineage.json`

Array of edges: `id`, `from_type` (`person` \| `work` \| other as stored), `from_id`, `to_type`, `to_id`, `relation` (`guru_of`, `shishya_of`, `commentary_on`, `translation_of`, `quotes`, `cites`, `part_of`, `authored_by`, `commented_by`, `translated_by`, `revised_by`), `evidence_edition_id`, `evidence_quote`, `source_url`, `confidence` (`high`, `medium`, `low`).

### `lineage-index.json`

Compact edges: `id`, `from_type`, `from_id`, `to_type`, `to_id`, `relation`, `confidence`.

## Versions

### `versions.json`

Array of timeline events: `id`, `work_id`, `edition_id`, `seq`, `date_label`, `date_start`, `date_end`, `event` (`composed`, `revised`, `commented`, `translated`, `printed`, `scanned`, `digitized`), `actor_id`, `notes`, `source_url`.

## Search

### `search-index.json`

```json
{
  "generated_at": "...",
  "works": [ {"id": "bhagavad-gita", "title_sa": "...", "title_translit": "...", "title_en": "...",
              "aliases": [], "category": "itihasa", "subcategory": "mahabharata",
              "author_id": null, "status": "canonical", "description": "...",
              "api_path": "works/bhagavad-gita.json"} ],
  "topics": [ {"id": "yoga", "name": "Yoga", "name_sa": "योग", "aliases": [], "type": "concept",
               "description": "...", "api_path": "topics/yoga.json"} ],
  "persons": [ {"id": "vyasa", "name": "Vyasa", "aliases": [], "roles": [], "api_path": "persons.json"} ],
  "editions": [ {"id": "ia:...", "work_id": "bhagavad-gita", "title": "...", "author_name": "...",
                 "year": "1946", "source": "internet_archive", "language": "en", "type": "unknown",
                 "source_url": "https://archive.org/details/...", "api_path": "editions.json"} ]
}
```

The index is data only; clients rank it. The bundled client (`agent/client/granthakosha.py`) and MCP server use this scoring:

1. Fold both sides: lowercase, strip diacritics (`ā → a`, `ṛ → r`, `ś → s`, ...), and normalize common transliteration variants (`sh → s`, `ch → c`, `ph → f`, `th → t`, `dh → d`, `bh → b`, `kh → k`, `gh → g`, `jh → j`, `aa → a`, `ee/ii → i`, `oo/uu → u`, `w → v`). Devanagari is preserved.
2. Score a field by exact match (100 × weight), prefix (60 × weight), substring (40 × weight), or all-token match (12); weights: primary titles/names 1.0, aliases 0.7, description 0.2, edition author 0.5.
3. Sort by score, then id.

### `passages.jsonl`

One passage per line:

```json
{"id": "p-...", "edition_id": "sd:doc_purana/brahmapur", "work_id": "brahma-purana",
 "location": "§1", "text": "...", "lang": "sa", "translation": null,
 "translation_lang": null, "source_url": "https://sanskritdocuments.org/doc_purana/brahmapur.html"}
```

The export carries 12,000 selected passages (up to 200 per work); the DB has 95,196. For full-text search use the MCP server (`search_text`): DB backend uses FTS5 when populated, otherwise a LIKE prefilter + folded ranking; API backend scans `passages.jsonl` with the same folding.

## Categories

### `categories.json`

```json
{
  "generated_at": "...",
  "total_works": 4098,
  "categories": [
    {"id": "veda", "name": "Veda", "works": 64,
     "subcategories": [{"id": "yajurveda", "name": "Yajurveda", "works": 17}]}
  ]
}
```

Category order follows the master-plan taxonomy (`veda`, `vedanga`, `upanishad`, `itihasa`, `purana`, `smriti`, `darshana`, `tantra-agama`, `stotra`, `kavya`, `bhashya`, `bhakti`, `modern-study`, `other`, `unclassified`), followed by any extra category found in the data.

## Errors and limits

- `serve.py` returns `404` with `{"error": "not found", "path": "..."}` and `403` for path traversal; static hosts return their own 404 page.
- No pagination on top-level files; use `works-index.json` / `editions-index.json` and slice client-side, or use the MCP `list_category` tool (`limit`, `offset`).
- Top-level files are the curated export; the complete catalog is `catalog/granthakosha.db` and `catalog/export/full/*.jsonl.gz`.
- `passages.jsonl` is 41 MB in the export build; stream it line by line rather than loading it in a browser.

## Rebuilding

```powershell
python agent\api\build_api.py                                  # auto: export -> db -> fixtures, out agent/api/v1
python agent\api\build_api.py --source export --out agent\api\v1
python agent\api\build_api.py --source fixtures --out agent\api\v1-fixtures
python agent\api\build_api.py --source db --out C:\temp\gk-api-db   # full catalog, ~715 MB
python agent\api\serve.py --dir agent\api\v1 --port 8787
```

## Citation format

```
Granthakosha <work_id> / <edition_id> — <source_url> (accessed YYYY-MM-DD)
```

For passages, include `work_id`, `edition_id`, `location`, and `source_url`.
