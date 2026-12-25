# Sacred-Texts (Hinduism) — raw harvest

**Source:** [sacred-texts.com/hin](https://sacred-texts.com/hin/index.htm) — the Internet Sacred
Text Archive's Hinduism section: English translations of the Vedas, Upanishads, Puranas,
Mahabharata, Ramayana, Bhagavad Gita, Smriti, Vedanta and later texts, plus Sanskrit texts
(Rig Veda, Mahabharata, Ramayana, Bhagavad Gita in Devanagari + romanization).
The live `sacred-texts.com/hin/` now redirects to a redesigned site; the original static
archive is served at `https://archive.sacred-texts.com/hin/index.htm`, which is what was
harvested (canonical URLs are recorded in `metadata.raw.canonical_url`).

**How harvested:** the Hinduism index is parsed into book entries (title, translator/author,
year, description, section). For each book:
- if the book offers the site's own full-text archive (`*.txt.gz` or `*txt.zip`), that archive
  is downloaded and used as the text (plain text with `[p. N]` page markers);
- otherwise the book's HTML pages are crawled inside its directory (BFS, relative links only)
  and converted to plain text, concatenated with `===== [<page>] <url> =====` markers;
- section index pages (Upanishads, Satapatha Brahmana, Nivedita, Tagore, Bain) are expanded
  to their sub-books; the Mahabharata (Ganguli) uses `maha/mahatxt.zip`.

**Count:** 90 books · **text (gzip):** 96.8 MB uncompressed · **total dir:** 32.3 MB

**By language:** en: 85, sa: 5
**By source kind:** txt.gz: 22, html: 62, zip: 6
**By section:** Atharva Veda: 2, Modern Books: 26, Bhagavad Gita: 4, Later Texts: 13, Vedanta: 6, Puranas: 7, Abridged Versions: 3, ?: 1, Upanishads: 4, Mahabharata: 2, Other Primary Texts: 12, The Ramayana: 2, Rig Veda: 5, Yajur Veda: 2, Sama Veda: 1
**Quality:** ok: 90

**License / rights:** most texts are public domain in the US (published <=1922, or 1923-1964
without renewal); some are Creative Commons or used with permission. See
[sacred-texts.com/cnote.htm](https://sacred-texts.com/cnote.htm). The site's meta copyright
("Public Domain and Creative Commons") is kept per item in `metadata.raw.copyright`.

**Item fields:** `source` = `sacred-texts`, `source_item_id` = `st:<book-key>` (e.g. `st:rigveda`,
`st:sbe01`, `st:sbr__sbe12`, `st:gita__agsgita`), `source_url` = book index page on
archive.sacred-texts.com, `download_url` = full-text archive URL when present else the index page,
`text_path` = `text/<book-key>.txt.gz`, `title`, `author` / `translator` (parsed from the index
entry), `year`, `language` (`en` or `sa`), `script`, `metadata.raw` = index entry, root-page
metadata, page list, copyright, text hash.

**Run:**
```
python pipeline/sources/sacred-texts/harvest.py                  # discover + fetch + build (resumable)
python pipeline/sources/sacred-texts/harvest.py --phase fetch --workers 8
python pipeline/sources/sacred-texts/harvest.py --phase build
python pipeline/sources/sacred-texts/harvest.py --status
```
Cache lives in `pipeline/sources/sacred-texts/cache/`. Log: `harvest.log`.

**Gaps:** the archive site is slow (~2 pages/s); a few pages may time out and are retried on
re-run. Some books are single long HTML pages (e.g. `gita/agsgita.htm`, `tagore/gitnjali.htm`).
The `etc/` journal-articles collection is harvested as one book. `maha` uses the site's
`mahatxt.zip` (Ganguli translation, 18 parvas in one archive) rather than the 18 `m01..m18`
chapter directories, so the parvas are not separate items.
