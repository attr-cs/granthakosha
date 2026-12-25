# Wikisource — raw harvest

**Source:** [sa.wikisource.org](https://sa.wikisource.org/) (Sanskrit) and
[hi.wikisource.org](https://hi.wikisource.org/) (Hindi) — the Wikimedia Wikisource
libraries of typed/transcribed texts.

**How harvested:** MediaWiki API (`https://<wiki>.wikisource.org/w/api.php`, POST, batched 50 titles).
All main-namespace non-redirect pages are listed (`list=allpages`), their wikitext,
categories, revision ids and timestamps are fetched (`prop=revisions|categories`), and
pages are grouped into **one item per text** by root title (the part before the first `/`):
a book split into chapter subpages becomes one item whose text concatenates the pages in
natural order with `===== <page title> =====` markers. Pages that transclude ProofreadPage
scans (`<pages index="X.djvu" from=.. to=.. />`) are resolved to their `Page:`-namespace
wikitext (sa: ns 104 `पृष्ठम्`, hi: ns 250 `पृष्ठ`) and concatenated with `[p. N]` markers;
`{पृष्ठम्:Title}` / `{Page:Title}` transclusions are resolved the same way. Wikitext is cleaned to plain text
(templates, links, tables, headings, `<noinclude>` blocks stripped; visible text kept).

**Count:** 7,179 texts · **text (gzip):** 1530.9 MB uncompressed · **total dir:** 319.4 MB

**By wiki:** hi: 253, sa: 6926
**By language (detected):** hi: 252, sa: 6876, en: 51
**Quality:** ok: 7112, empty: 29, partial: 38

**License / rights:** Wikisource content is available under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) unless a page carries another
license template (PD-1996, PD-old, etc. — collected in `metadata.raw.license_templates`).
Attribution: Wikisource contributors; each item links to its source page.

**Item fields:** `source` = `wikisource`, `source_item_id` = `ws:<wiki>:<root title>`,
`source_url` = wiki page of the root text, `text_path` = `text/<wiki>__<sha1(root)[:16]>.txt.gz`,
`title` = header-template title or root title, `title_sa` = root title (Devanagari),
`author` / `translator` / `editor` / `publisher` / `year` from the page's `{{header}}`
template when present, `language` = `sa` / `hi` / `en` (detected from script ratio),
`script` = `Devanagari` / `Latn`, `metadata.raw` = header template, categories, per-page
revision metadata, license templates, text hash.

**Run:**
```
python pipeline/sources/wikisource/harvest.py                # all phases (resumable)
python pipeline/sources/wikisource/harvest.py --phase build  # rebuild items from cache
python pipeline/sources/wikisource/harvest.py --status
```
Cache lives in `pipeline/sources/wikisource/cache/` (gzipped JSONL). Log: `harvest.log`.

**Gaps:** Some root pages are index/disambiguation stubs (header + links only) and are
flagged `quality=partial` or `quality=empty`; a few `<pages>` transclusions point at indexes
whose `Page:` pages are missing or unnumbered. Some root pages are redirects (their subpages
are still grouped under the redirect title; `source_url` follows the redirect). Wikitext
cleaning is heuristic — tables and complex templates may lose some formatting.
hi.wikisource contains much general Hindi literature (not only Hindu texts); the data
thread's relevance filter decides scope.
