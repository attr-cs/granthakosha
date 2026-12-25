# Vedic Scriptures — six JSON scripture collections (vedicscriptures.github.io)

**Source:** <https://vedicscriptures.github.io/> — "Vedic Scriptures · Sanskrit API Library", six open static JSON collections (no key, no rate limit), GPL-3.0. The site is built from six public GitHub dataset repositories (`github.com/vedicscriptures/{bhagavad-gita,upanishads,rigveda,yajurveda,samaveda,atharvaveda}`), each storing one verse / mantra / passage per JSON file under `data/`; the API responses are assembled from those records.

## What was harvested

| collection | work | units | items |
|---|---|---|---|
| `bhagavad-gita` | Bhagavad Gita, 18 chapters | 701 verses, each with 25+ commentaries/translations (Shankara, Ramanuja, Madhva, Sridhara, Abhinavagupta, Jayatirtha, Vallabha, Madhusudana, Dhanapati, Venkatanatha, Purushottamji, Neelakantha, Anandagiri, Sivananda, Gambirananda, Adidevananda, Sankaranarayan, Purohit Swami, Tejomayananda, Ramsukhdas, Chinmayananda, Prabhupada…) | 701 |
| `upanishads` | 108 Upanishads in Muktika order | 8,328 numbered passages (Sanskrit + IAST; opening/closing invocations in the work catalog) | 8,328 |
| `rigveda` | Rigveda, 10 mandalas, 1,028 suktas | 10,552 mantras (accented Devanagari + IAST + Hindi/English translations where present) | 10,552 |
| `yajurveda` | Vajasaneyi Samhita, Madhyandina recension, 40 adhyayas | 1,975 mantras | 1,975 |
| `samaveda` | Kauthuma Samaveda Samhita, 2 archikas | 1,875 mantras | 1,875 |
| `atharvaveda` | Atharvaveda Samhita, Shaunaka recension, 20 kandas, 731 suktas | 5,933 mantras (with printed_number) | 5,933 |

**Total: 29,364 items** (701 + 8,328 + 10,552 + 1,975 + 1,875 + 5,933).

## How it was harvested

The API is static JSON on GitHub Pages with ~1 s latency per request (~10,800 requests for all verses). Two paths are supported and produce identical cache records:

1. **API** (`harvest.py`): fetches catalogs and each verse/sukta/adhyaya endpoint (`/bhagavad-gita/{ch}/{v}/`, `/upanishads/{work}/{n}/`, `/rigveda/{m}/{s}/`, `/yajurveda/madhyandina/{a}/`, `/samaveda/kauthuma/{part}/`, `/atharvaveda/shaunaka/{k}/{s}/`) into `cache/`.
2. **Dataset repositories** (`import_repos.py`): reads a local shallow clone of the six GPL-3.0 repos (`git clone --depth 1 https://github.com/vedicscriptures/<collection>.git ~/.capy/work/vs_repos/<collection>`) and assembles the same cache records. Sampled records (e.g. BG 2.47) were verified identical to the API responses; the repo files carry one extra `reference` field, which is dropped.

This run used path 2 for the bulk records (the six repos were cloned to `~/.capy/work/vs_repos`, ~180 MB) and the API for the catalogs, then `harvest.py --build-only` assembled the outputs. `source_url` / `download_url` of every item is the canonical API endpoint.

## Files

- `items.jsonl` — 29,364 items, one per verse / mantra / passage. Contract fields + `metadata.raw` = `{collection, task_meta, source_url, record}` where `record` is the full JSON record (for BG: slok, transliteration, iast, speaker and every commentary/translation with its `author`).
- `text/vedicscriptures_<collection>_<id>.txt.gz` — readable text: Sanskrit (Devanagari), IAST/transliteration, then each translation/commentary under `=== <author> [key] ===` with `-- <language> <type> (key) --` sub-sections.
- `cache/<collection>/...` — resumable cache (catalog files `_catalog*.json`, one JSON per API response).
- `manifest.json`, `harvest.log`.

## Counts (this run)

- 29,364 items; 29,364 text files; `items.jsonl` ~150 MB; `text/` ~45 MB gzip; cache ~150 MB.
- Per collection: bhagavad-gita 701, upanishads 8,328, rigveda 10,552, yajurveda 1,975, samaveda 1,875, atharvaveda 5,933.

## How to run

```bash
# Option A: from the API (resumable, ~10,800 requests)
python pipeline/sources/vedicscriptures/harvest.py --workers 16
# Option B: from the six dataset repos (fast)
git clone --depth 1 https://github.com/vedicscriptures/bhagavad-gita.git ~/.capy/work/vs_repos/bhagavad-gita
#   ... repeat for upanishads, rigveda, yajurveda, samaveda, atharvaveda
python pipeline/sources/vedicscriptures/import_repos.py --repos ~/.capy/work/vs_repos
python pipeline/sources/vedicscriptures/harvest.py --build-only
# Other flags
python pipeline/sources/vedicscriptures/harvest.py --collection bhagavad-gita --limit 20
python pipeline/sources/vedicscriptures/harvest.py --status
```

## License / rights

GPL-3.0 (the six dataset repositories and the site repository `vedicscriptures/vedicscriptures.github.io` are GPL-3.0). `license` = `GPL-3.0`; `rights` cites the repository.

## Gaps / notes

- The Upanishads passages carry Sanskrit + IAST only (the API has no translations for them).
- Rigveda/Yajurveda/Samaveda/Atharvaveda translations are included where the API provides them (Hindi and/or English); some mantras have none.
- The `bhagavad-gita` collection's commentaries/translations are attributed by the `author` field of each block (e.g. `sankar`, `raman`, `madhav`, `srid`, `abhinav`, `jaya`, `vallabh`, `ms`, `dhan`, `venkat`, `puru`, `neel`, `anand`, `siva`, `gambir`, `adi`, `san`, `purohit`, `tej`, `rams`, `chinmay`, `prabhu`).
