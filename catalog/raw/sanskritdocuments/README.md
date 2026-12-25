# Sanskrit Documents — raw harvest

**Source:** [sanskritdocuments.org](https://sanskritdocuments.org/) — volunteer-run collection of
Sanskrit stotras, upanishads, veda excerpts, kavya, shastra and other texts in Devanagari
(plus transliteration and other scripts on the live site).

**How harvested:** from the offline GitHub mirror
[`lalitaalaalitah/sanskrit-documents-dump`](https://github.com/lalitaalaalitah/sanskrit-documents-dump) (shallow clone, commit
`d9eb44f9a48d2c40aa994479e00689d5b7476c07`, commit date `2024-01-12T05:45:20+05:30`),
which mirrors the site as of January 2024. Every HTML page carrying the site's `id="content"`
body under `doc_*` (and the Hindi text pages under `hindi/`) is one item. The document body
(Devanagari) is extracted to plain text and gzipped; the site's `docinfo` block, breadcrumb
category, keywords and all PDF links are kept in `metadata.raw`. PDFs are **not** downloaded —
`download_url` points at the Devanagari PDF on sanskritdocuments.org (or the first PDF link).

**Count:** 4,684 documents · **text (gzip):** 146.1 MB · **total dir:** 47.7 MB

**Languages (ISO):** sa: 4611, hi: 53, mr: 17, gu: 5, en: 1

**Top categories (site `Category` field, first value):** devii (802), vishhnu (588), deities_misc (312), shiva (305), misc (296), aShTaka (203), upanishhat (202), aShTottarashatanAmAvalI (175), sahasranAma (165), kavacha (128), ganesha (127), major_works (120), aShTottarashatanAma (103), sahasranAmAvalI (100), gItA (92), raama (88), navagraha (79), subrahmanya (62), hanumaana (61), suprabhAta (37), hRidaya (35), sUkta (35), natyashastra (35), vedanta (34), veda (32)

**License / rights:** volunteer-prepared e-texts. The site states: *"This text is prepared by volunteers and is to be used for personal study and research. The file is not to be copied or reposted for promotion of any website or individuals or for commercial purpose without permission. Please help to maintain respect for volunteer spirit."*
Each item carries this in `rights`; `license` is a short summary. Some documents add an
`Acknowledge-Permission` note (kept in `metadata.permission`).

**Item fields:** `source` = `sanskritdocuments`, `source_item_id` = `sd:<path-without-extension>`,
`source_url` = live HTML page, `download_url` = Devanagari PDF (or first PDF / HTML page),
`text_path` = `text/<id>.txt.gz` (plain Devanagari text), `title` = English/ITRANS title
(`engtitle`), `title_sa` = Devanagari title, `title_translit` = site `itxtitle` (ITRANS),
`author` = site `Author`, `translator` = `Translated by`, `language` = ISO code(s),
`script` = `Devanagari`, `metadata.raw` = docinfo + PDF links + dump provenance.

**Run:**
```
python pipeline/sources/sanskritdocuments/harvest.py --dump-dir <path-to-sanskritdocuments.org>
```
Resumable (`state.json`); `--force` rebuilds; `--status` prints counts. Log: `harvest.log`.

**Gaps:** snapshot is the 2024-01-12 dump, not the live 2026 site (newer additions are not
included). PDFs are linked, not stored. A handful of documents have no PDF link or an empty
body (flagged `quality`). Some `Author` values are ITRANS handles rather than normalised names.
