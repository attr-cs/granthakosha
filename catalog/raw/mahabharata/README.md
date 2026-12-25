# Mahabharata — Kisari Mohan Ganguli English translation (mahabharataonline.com)

**Source:** <https://www.mahabharataonline.com/translation/> — the Ganguli English translation of the Mahabharata (1883–1896), 18 parvas.

## What was harvested

- The 18 parva index pages (`translation/index1.php` … `index18.php`) on the live site list **2,128 sections** (`mahabharata_01000.php` … `mahabharata_18NNN.php`; parvas 12 and 13 use sub-parva prefixes `12a/12b/12c` and `13a/13b`). The index (parva, parva name, file, link label) is cached in `cache/_index.json`.
- **The live site's section pages now return 404** (only the index pages and other sections such as `/stories/`, `/rajaji/`, `/articles/` still work). Each section is therefore fetched from the Internet Archive Wayback Machine: `https://web.archive.org/web/20180910id_/http://www.mahabharataonline.com/translation/<file>.php` (nearest snapshot to 2018-09-10, raw `id_` form). The original URL is kept as `source_url`, the snapshot URL as `download_url`, and the snapshot timestamp in `metadata.raw.wayback_timestamp`.
- Each section page is parsed into headings (`THE MAHABHARATA`, parva, `Section …`) and paragraphs.

## Status (this run)

**Partial: 24 of 2,128 sections cached** (the title page, translator's preface and first sections of Adi Parva). After the first 24 sections the Wayback Machine began returning **HTTP 429 Too Many Requests** for this network (headers `X-AS: 212238`, `X-RL: 0`), and stayed rate-limited for the rest of the run even at 1 request per 1.2 s with 2 workers and Retry-After backoff. The harvester is resumable and throttled; re-running it when the Wayback rate limit clears will fill the remaining sections.

## Files

- `items.jsonl` — one item per cached section. Contract fields + `metadata.raw` = `{parva, parva_name, file, label, page_title, headings, paragraph_count, original_url, wayback_url, wayback_timestamp, fetched_at}`.
- `text/mahabharata_ganguli_<file>.txt.gz` — readable section text.
- `cache/_index.json` — the 18-parva section index (2,128 entries); `cache/mahabharata_*.json` — parsed sections.
- `manifest.json` (with `missing_count`), `harvest.log`.

## How to run

```bash
python pipeline/sources/mahabharata/harvest.py                 # all sections + build (resumes, throttled)
python pipeline/sources/mahabharata/harvest.py --workers 2
python pipeline/sources/mahabharata/harvest.py --limit 5       # smoke test
python pipeline/sources/mahabharata/harvest.py --build-only
python pipeline/sources/mahabharata/harvest.py --status
```

Stdlib only (Python 3.14). A global throttle (1.2 s between requests) and Retry-After handling are built in.

## License / rights

Kisari Mohan Ganguli translation (1883–1896) is in the public domain. `license` = `public domain`; `rights` notes the text comes from mahabharataonline.com via Internet Archive Wayback Machine snapshots.

## Gaps / notes

- 2,104 sections remain uncached because of the Wayback 429 rate limit (see Status).
- The site's `/rajaji/` (Rajaji's Mahabharata retelling), `/stories/` and `/articles/` were not harvested.
- The same Ganguli translation is also on sacred-texts.com (owned by another source thread); this source keeps the mahabharataonline.com provenance.
