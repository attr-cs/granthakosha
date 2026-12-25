# bhagavad-gita.org — Bhagavad Gita with the four Vaisnava sampradaya commentaries

**Source:** <https://www.bhagavad-gita.org/Gita/> — Bhagavad-Gita Trust (1998–2015).

## What was harvested

Every verse page linked from the site's 18 chapter pages: **653 pages** (the site does not host all 701 standard verses and combines some verses on one page, e.g. URL `verse-02-42.html` is labelled "Chapter 2, Verse 42, 43"). Each page carries the commentaries of the four authorised Vaisnava sampradayas in HTML text:

- Rudra Vaisnava Sampradaya — Sridhara Swami's Commentary (acharya: Visnuswami)
- Brahma Vaisnava Sampradaya — Madhvacarya's Commentary (some verses: Baladeva Vidyabhusana's commentary, as noted on the page)
- Sri Vaisnava Sampradaya — Ramanuja's Commentary
- Kumara Vaisnava Sampradaya — Kesava Kasmiri's Commentary (acharya: Nimbaditya)

On this site the Sanskrit shloka, transliteration, anvaya and translation are **PNG images** (`png/verse-XX-YY-1.png` … `-4.png`); their URLs and the audio URLs are recorded in `metadata.raw.images` / `metadata.raw.audio`, not downloaded.

**Verse numbering:** the site's own numbering differs from the standard 701-verse numbering (e.g. URL `verse-02-47.html` is labelled "Chapter 2, Verse 48"; `verse-02-46.html` is "Verse 47"). The site's label is stored verbatim as `metadata.raw.site_label` and in the item title; `metadata.raw.chapter` / `verse_url_number` keep the URL numbers. Do not assume URL number = standard verse number.

The site sits behind the same JavaScript proof-of-work challenge as valmikiramayan.net; `challenge.mjs` solves it in a Node `vm` sandbox and keeps the `wssplashchk` cookie.

## Files

- `items.jsonl` — 653 items, one per verse page. Contract fields + `metadata.raw` = `{chapter, verse_url_number, site_label, page_title, chapter_title, commentaries[{sampradaya, acharya, title, text}], images[], audio[], source_url, fetched_at, note}`.
- `text/bhagavad-gita-org_<ch>_<v>.txt.gz` — readable text: header, note, each commentary under `=== <Sampradaya> — <commentary title> ===`, image and audio URLs.
- `cache/<ch>_<v>.json` — resumable parsed cache; `cache/_chapters.json` — verse link lists per chapter.
- `manifest.json`, `harvest.log`.

## Counts (this run)

- 653 / 653 pages, 0 missing, 0 errors (105 s with 4 workers).
- `text/` 2.5 MB gzip; `items.jsonl` 4.4 MB; cache 6 MB.

## How to run

```bash
node pipeline/sources/bhagavad-gita-org/harvest.mjs                # harvest all + build (resumes)
node pipeline/sources/bhagavad-gita-org/harvest.mjs --workers 4
node pipeline/sources/bhagavad-gita-org/harvest.mjs --limit 3      # smoke test
node pipeline/sources/bhagavad-gita-org/harvest.mjs --build-only
node pipeline/sources/bhagavad-gita-org/harvest.mjs --status
```

## License / rights

Footer of the site: "Copyright © Bhagavad-Gita Trust 1998-2015". No explicit open license is stated; `license` is `unknown`, preserved with attribution.

## Gaps / notes

- Sanskrit verse text is image-only on this site; use the `gitasupersites` / `vedicscriptures` / `vedabase` sources for the Sanskrit text of the Gita.
- 653 pages vs 701 standard verses: the site's coverage is what it publishes; missing standard verses are not fabricated.
