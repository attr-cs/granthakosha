# Gita Supersite — Bhagavad Gita with commentaries and translations

**Source:** Gita Supersite, IIT Kanpur — legacy Drupal portal preserved at <https://old.gitasupersite.in/srimad> (the original host `gitasupersite.iitk.ac.in` now redirects to `heritage.iitk.ac.in/gitasupersite`, which links to `old.gitasupersite.in`).

## What was harvested

All **701 verses** of the Bhagavad Gita (18 chapters: 47, 72, 43, 42, 29, 47, 30, 28, 34, 42, 55, 20, 35, 27, 20, 24, 28, 78). For every verse the page is requested with the mool shloka and **all 27 commentary/translation checkboxes** enabled, so each item carries the root verse plus every commentary and translation the site offers for that verse, each with its own attribution header.

| key | site title | role | commentator | translator | lang |
|---|---|---|---|---|---|
| `mool` | मूल श्लोकः | root verse | — | — | sa |
| `htrskd` | Hindi Translation By Swami Ramsukhdas | translation | — | Swami Ramsukhdas | hi |
| `httyn` | Hindi Translation By Swami Tejomayananda | translation | — | Swami Tejomayananda | hi |
| `htshg` | Hindi Translation Of Sri Shankaracharya's Sanskrit Commentary By Sri Harikrishnadas Goenka | commentary-translation | Adi Shankaracharya | Sri Harikrishnadas Goenka | hi |
| `scsh` | Sanskrit Commentary By Sri Shankaracharya | commentary | Adi Shankaracharya | — | sa |
| `hcchi` | Hindi Commentary By Swami Chinmayananda | commentary | Swami Chinmayananda | — | hi |
| `hcrskd` | Hindi Commentary By Swami Ramsukhdas | commentary | Swami Ramsukhdas | — | hi |
| `scang` | Sanskrit Commentary By Sri Abhinavgupta | commentary | Abhinavagupta | — | sa |
| `scram` | Sanskrit Commentary By Sri Ramanujacharya | commentary | Ramanujacharya | — | sa |
| `scanand` | Sanskrit Commentary By Sri Anandgiri | commentary | Anandagiri | — | sa |
| `scjaya` | Sanskrit Commentary By Sri Jayatirtha | commentary | Jayatirtha | — | sa |
| `scmad` | Sanskrit Commentary By Sri Madhvacharya | commentary | Madhvacharya | — | sa |
| `scval` | Sanskrit Commentary By Sri Vallabhacharya | commentary | Vallabhacharya | — | sa |
| `scms` | Sanskrit Commentary By Sri Madhusudan Saraswati | commentary | Madhusudana Saraswati | — | sa |
| `scsri` | Sanskrit Commentary By Sri Sridhara Swami | commentary | Sridhara Swami | — | sa |
| `scvv` | Sanskrit Commentary By Sri Vedantadeshikacharya Venkatanatha | commentary | Vedanta Deshika (Venkatanatha) | — | sa |
| `scpur` | Sanskrit Commentary By Sri Purushottamji | commentary | Purushottamji | — | sa |
| `scneel` | Sanskrit Commentary By Sri Neelkanth | commentary | Neelakantha | — | sa |
| `scdhan` | Sanskrit Commentary By Sri Dhanpati | commentary | Dhanapati | — | sa |
| `ecsiva` | English Commentary By Swami Sivananda | commentary | Swami Sivananda | — | en |
| `etsiva` | English Translation By Swami Sivananda | translation | — | Swami Sivananda | en |
| `etpurohit` | English Translation By Purohit Swami | translation | — | Purohit Swami | en |
| `etgb` | English Translation By Swami Gambirananda | translation | — | Swami Gambirananda | en |
| `setgb` | English Translation Of Sri Shankaracharya By Swami Gambirananda | commentary-translation | Adi Shankaracharya | Swami Gambirananda | en |
| `etssa` | English Translation By Dr. S. Sankaranarayan | translation | — | Dr. S. Sankaranarayan | en |
| `etassa` | English Translation of Abhinavgupta's Sanskrit Commentary By Dr. S. Sankaranarayan | commentary-translation | Abhinavagupta | Dr. S. Sankaranarayan | en |
| `etradi` | English Translation of Ramanujacharya's Sanskrit Commentary By Swami Adidevananda | commentary-translation | Ramanujacharya | Swami Adidevananda | en |
| `etadi` | English Translation By Swami Adidevananda | translation | — | Swami Adidevananda | en |

Where a commentator did not comment on a verse the site shows a short note (e.g. "Sri Sankaracharya did not comment on this sloka. The commentary starts from 2.10."); such blocks are kept verbatim and flagged `"placeholder": true` in `metadata.raw.blocks[]` (and in `verses.jsonl`).

## Files

- `items.jsonl` — 701 items, one per verse. Contract fields + `metadata.raw` = `{chapter, verse, ref, mool, blocks[], block_count, non_placeholder_count, source_url, fetched_at}`.
- `verses.jsonl` — 701 structured verse records (same `mool` + `blocks[]` as `metadata.raw`, top level).
- `text/gitasupersite_bg_<ch>.<v>.txt.gz` — readable per-verse text: mool shloka then each block under `=== <site title> [key; role; commentator/translator; language] ===`.
- `cache/bg_<ch>_<v>.json` — resumable per-verse parsed cache.
- `manifest.json`, `harvest.log`.

## Counts (this run)

- 701 / 701 verses, 0 missing, 0 errors.
- 701 text files (8.2 MB gzip); `items.jsonl` 41 MB; `verses.jsonl` 40 MB; cache 31 MB.
- Every verse has 27 commentary/translation blocks; non-placeholder blocks per verse vary (e.g. 22 for 1.1).

## How to run

```bash
python pipeline/sources/gitasupersite/harvest.py                # harvest all + build (resumes from cache)
python pipeline/sources/gitasupersite/harvest.py --workers 6
python pipeline/sources/gitasupersite/harvest.py --limit 5      # smoke test
python pipeline/sources/gitasupersite/harvest.py --build-only   # rebuild items/text/manifest from cache
python pipeline/sources/gitasupersite/harvest.py --status
```

Stdlib only (Python 3.14). Each verse page is ~110 KB HTML; the legacy server is slow (~3–25 s per request), so the full run takes 10–40 minutes depending on server load. The script is resumable: cached verses are skipped.

## License / rights

The legacy site states no explicit license (footer: "Copyright © 2026"). The texts are preserved here with attribution to Gita Supersite, IIT Kanpur, and to each commentator/translator named in the block headers. `license` is recorded as `unknown`.

## Gaps / notes

- Only the Bhagavad Gita section of the legacy portal was harvested. The same portal also hosts Brahma Sutra (`/bs_home`), Yoga Sutra (`/ysbkv`), other Gitas (`/minigita/texts`) and Srimad Bhagavatam (`/srimad/texts`); those were out of scope for this run.
- The site's `language=ro` (Roman) mode transliterates the Sanskrit text; it was not fetched (the mool shloka in IAST is available from the `vedicscriptures` and `vedabase` sources).
- Block titles are taken from the page headings; the checkbox label is kept as `site_label` (they differ slightly for `htshg`: label says "Sri Harikrishna", heading says "Sri Harikrishnadas Goenka").
