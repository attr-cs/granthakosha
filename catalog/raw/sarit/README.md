# SARIT — Search and Retrieval of Indic Texts corpus

Source: <https://github.com/sarit/SARIT-corpus> (git clone, branch `master`).
SARIT publishes TEI XML editions of Sanskrit and Indic texts (philosophy, grammar,
Ayurveda, dharmaśāstra, kāvya, Purāṇa, Tantra, …) in Latin transliteration and
Devanagari.

## What was harvested

- Every TEI XML text at the repository root (83 texts; `00-sarit-tei-header-template.xml`
  and `saritcorpus.xml` — collection metadata with an empty body — are not texts).
- TEI header parsed into item fields + `metadata.tei` (titles, author, editors,
  funders, respStmt, publisher, availability status/text, licence URLs, notes,
  source bibl, keywords, revision changes).
- `<body>` serialised to clean UTF-8 plain text: verse lines (`<l>`) preserved,
  `<lb/>`/`<pb/>` become line breaks, `<app>`/`<choice>` resolved to lemma/regularised
  form, editorial `<note>` apparatus omitted (counted in `metadata.notes_omitted`;
  the raw XML is at `source_url`).

## Output (Source raw contract)

```
catalog/raw/sarit/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts, bytes, languages, scripts, licences, repo commit
  README.md
```

Item fields: `source="sarit"`, `source_item_id="sarit:<id>"` (id = XML filename
stem), `source_url` = GitHub blob URL, `download_url` = raw.githubusercontent URL,
`text_path="text/<id>.txt.gz"`, `title`, `author`, `commentator` (only when the
title names a commentary), `editor`, `publisher`, `year` (publication date year),
`language` (ISO 639: `sa`, `hi`, `braj`, …; `null` when the TEI `<text>` has no
`xml:lang`), `script` (`Latn` / `Deva`), `license`, `rights`, and `metadata`
with the full raw TEI header, repo file, sha256, bytes, text chars/lines,
`notes_omitted`, `quality`.

Notes:
- `title_sa` is `null` (the TEI title is kept as-is in `title`; Devanagari titles
  are not separately provided by SARIT).
- `license`: normalised short name when a licence URL/text is present
  (`CC BY-SA 3.0/4.0`, `MIT`, …); otherwise `Restricted — see rights (SARIT availability)`.
  `rights` holds the SARIT availability text. Many SARIT files are marked
  `availability status="restricted"` — respect the per-item rights.
- `year` is the SARIT publication date year (from `publicationStmt/date` or
  `idno` date); source edition dates are in `metadata.tei.bibl` / `dates`.

## How to run

```bash
python pipeline/sources/sarit/harvest_sarit.py            # clone/update + parse + write
python pipeline/sources/sarit/harvest_sarit.py --status   # cache status
python pipeline/sources/sarit/harvest_sarit.py --write    # rebuild outputs from cache
python pipeline/sources/sarit/harvest_sarit.py --refresh  # re-parse all texts
```

The git clone lives in `~/.capy/work/gk-sources/sarit/` (outside the project
folder); parse cache in `~/.capy/work/gk-sources/sarit_cache.json`. Re-running
skips finished items.

## Licence / rights

Per-file: see `license` and `rights` on each item and the TEI `<availability>`
element in the raw XML. SARIT states no responsibility for unauthorised use that
infringes the rights of copyright owners.
