# Vedabase JSON API — Śrīla Prabhupāda's books (vedabase.cc/api/v1)

**Source:** <https://vedabase.cc/en/api/> — open, keyless, CORS-enabled JSON API. Base URL `https://vedabase.cc/api/v1/`.
- `GET /books` — list of books (code, title, type, languages).
- `GET /books/{code}/toc?lang=en` — whole tree of a book (10 requests/min).
- `GET /verse/{ref}?lang=en` — one verse: `devanagari`, `verse_text` (transliteration), `synonyms`, `translation`, `purport`, `prev`, `next`, `references`, `url` (120 verse requests/min; 429 carries `Retry-After`).

## What was harvested

Every leaf of every book's table of contents (English), one item per verse/section:

| book | code | leaves | status |
|---|---|---|---|
| Bhagavad-gītā As It Is | `bg` | 657 | complete |
| Śrī Īśopaniṣad | `iso` | 20 | complete |
| Nectar of Instruction | `noi` | 12 | complete |
| Beyond Birth and Death | `bbd` | 5 | complete |
| Easy Journey to Other Planets | `ej` | 3 | complete |
| Elevation to Kṛṣṇa Consciousness | `ekc` | 6 | complete |
| Kṛṣṇa, the Supreme Personality of Godhead | `kb` | 93 | complete |
| Life Comes from Life | `lcfl` | 18 | complete |
| Light of the Bhāgavata | `lob` | 49 | complete |
| The Nectar of Devotion | `nod` | 54 | complete |
| On the Way to Kṛṣṇa | `owk` | 5 | complete |
| The Path of Perfection | `pop` | 11 | complete |
| Perfection of Yoga | `poy` | 8 | complete |
| Perfect Questions, Perfect Answers | `pqpa` | 11 | complete |
| Rāja-Vidyā: The King of Knowledge | `rv` | 8 | complete |
| The Science of Self-Realization | `ssr` | 11 | complete |
| Teachings of Lord Caitanya | `tlc` | 36 | complete |
| Teachings of Queen Kuntī | `tqk` | 27 | complete |
| The Topmost Yoga System | `ttp` | 9 | complete |
| Kṛṣṇa, the Reservoir of Pleasure | `krp` | 1 | complete |
| Śrīmad-Bhāgavatam | `sb` | 8,265 | in progress (resumable) |
| Śrī Caitanya-caritāmṛta | `cc` | 11,363 | queued (resumable) |

Total leaves across all 22 books: **20,667**. The API's rate limit (120 verse requests/min) makes the two long books (SB 8,265 + CC 11,363 = 19,628 leaves) a ~3-hour background job; the harvest script runs in priority order (BG → 19 smaller books → SB → CC), caches every verse as JSON, and can be resumed at any time. `--build-only` assembles `items.jsonl` and `text/` from whatever is cached, so the output is valid at any point (see `manifest.json` for `counts_by_book` and `missing_count`).

Not harvested: `letters` (letters) and `transcripts` (lectures/conversations) — not scripture; `music`, `audio`, `qa`, `btg` endpoints; non-English languages (`?lang=es|pt|hi|bn|zh|bul|fr|ru`).

## Files

- `items.jsonl` — one item per cached verse/section. Contract fields + `metadata.raw` = `{book, book_title, ref, leaf_title, leaf_label, toc_path, record}` where `record` is the full API verse JSON.
- `text/vedabase_<ref>.txt.gz` — readable text: Devanagari, verse text (transliteration), synonyms, translation, purport.
- `cache/_books.json`, `cache/toc_<code>.json`, `cache/verse_<ref>.json` — resumable cache.
- `manifest.json`, `harvest.log`.

## Counts (this run, partial)

- 7,456 items built at 10:50 UTC: `bg` 657, 19 smaller books 387, `sb` 6,412 (of 8,265); `cc` 0 (of 11,363). The background harvest continues at ~98 verses/min; re-run `--build-only` to refresh `items.jsonl`/`text/`/`manifest.json`.
- `items.jsonl` 34.4 MB; `text/` 12.3 MB gzip; cache ~35 MB.

## How to run

```bash
python pipeline/sources/vedabase/harvest.py                  # all books, priority order (resumes from cache)
python pipeline/sources/vedabase/harvest.py --workers 3
python pipeline/sources/vedabase/harvest.py --book bg --book iso
python pipeline/sources/vedabase/harvest.py --limit 20       # smoke test
python pipeline/sources/vedabase/harvest.py --build-only     # assemble items/text/manifest from cache
python pipeline/sources/vedabase/harvest.py --status
```

Stdlib only (Python 3.14). The script honours `Retry-After` on HTTP 429 and retries with backoff.

## License / rights

API documentation: "The texts are the works of Śrīla Prabhupāda, offered for educational and devotional purposes. Please cite the source (vedabase.cc) and do not alter the text. They are not offered for commercial use without permission." `license` is recorded as `unknown`; `rights` carries that statement. Publisher: Bhaktivedanta Book Trust (vedabase.cc). Author/commentator/translator: A.C. Bhaktivedanta Swami Prabhupada.

## Gaps / notes

- SB and CC are long; at 120 verse requests/min they need ~2.7 more hours after the smaller books. The harvest is resumable and idempotent.
- `letters` and `transcripts` (documents, not verses) were not harvested.
- The API's `references` field (cross-quotations) is kept inside `metadata.raw.record`.
