# Valmiki Ramayana — valmikiramayan.net

**Source:** <https://valmikiramayan.net/> — Desiraju Hanumanta Rao's word-for-word translation of the Valmiki Ramayana (Sanskrit shloka, ITRANS, word-for-word, English translation, comments).

## What was harvested

All **534 sargas** of the six kandas the site publishes:

| kanda | id | sargas |
|---|---|---|
| Bala Kanda | `baala` | 77 |
| Ayodhya Kanda | `ayodhya` | 119 |
| Aranya Kanda | `aranya` | 75 |
| Kishkindha Kanda | `kish` | 67 |
| Sundara Kanda | `sundara` | 68 |
| Yuddha Kanda | `yuddha` | 128 |

The site has **no Uttara Kanda**. Each sarga page (`/{kanda}/sarga{n}/{prefix}sans{n}.htm`) is parsed into an introduction, verses (Sanskrit `SanSloka`, `ItrSloka` ITRANS, `pratipada` word-for-word, `tat` English translation, `comment`), a colophon and credits. Some sargas group two half-verse numbers under one verse block (e.g. `[19, 20]`); `metadata.raw.verse_numbers` lists every verse number on the page.

The site sits behind a JavaScript proof-of-work challenge ("One moment, please…"). `challenge.mjs` runs the challenge script in a Node `vm` sandbox with a minimal DOM shim, submits the computed form to the challenge endpoint, keeps the `wssplashchk` cookie in a shared jar, and retries the page. No browser is needed.

## Files

- `items.jsonl` — 534 items, one per sarga. Contract fields + `metadata.raw` = `{kanda, kanda_name, sarga, sarga_title, verse_count, verse_numbers, page_title, colophon, credits, source_url, fetched_at}`.
- `sargas.jsonl` — 534 structured records including every verse (`numbers`, `sanskrit`, `itrans`, `pratipada`, `translation`, `comment`, `other`).
- `text/valmikiramayan_<kanda>_<sarga>.txt.gz` — readable per-sarga text with `## Verse <kanda> <sarga>.<n>` markers and `### Sanskrit / Word-for-word / Translation / Comment` sections.
- `cache/<kanda>_<sarga>.json` — resumable parsed cache; `cache/_contents_<kanda>.json` — sarga titles from the contents pages.
- `manifest.json`, `harvest.log`.

## Counts (this run)

- 534 / 534 sargas, 0 missing, 0 errors.
- `text/` 5.9 MB gzip; `sargas.jsonl` 17.8 MB; `items.jsonl` 0.65 MB; cache 19 MB.

## How to run

```bash
node pipeline/sources/valmikiramayan/harvest.mjs                # harvest all + build (resumes from cache)
node pipeline/sources/valmikiramayan/harvest.mjs --workers 6
node pipeline/sources/valmikiramayan/harvest.mjs --limit 3      # smoke test
node pipeline/sources/valmikiramayan/harvest.mjs --build-only
node pipeline/sources/valmikiramayan/harvest.mjs --status
```

Node 25 (stdlib only, `fetch` + `node:vm`). The full run took ~4.5 minutes with 6 workers.

## License / rights

Site credits (footer of each page): "Edited By Dr. Kumuda Rao [Aug-2018] © 1998, Desiraju Hanumanta Rao [Revised: July, 2005]". No explicit open license is stated; `license` is recorded as `unknown` and the credits are kept in `rights` and `metadata.raw.credits`. Preserved with attribution.

## Gaps / notes

- No Uttara Kanda on the site.
- Sarga titles for Bala Kanda: 76 of 77 parsed from the contents page (one entry uses a different markup); missing titles are `null`.
- The site also offers `sans2003.zip` (bulk Sanskrit) and audio; neither was downloaded.
