# GRETIL — Göttingen Register of Electronic Texts in Indian Languages

Source: <https://gretil.sub.uni-goettingen.de/> (index: `gretil.html`).
GRETIL is a collection of machine-readable texts in Indian languages (Sanskrit, Pali,
Prakrit, Tamil, Old Javanese, New Indo-Aryan, Tibetan) in Latin-script transliteration
(IAST / GRETIL encoding), published by SUB Göttingen.

## What was harvested

| Corpus | Files | How |
|---|---|---|
| TEI XML (`gretil/corpustei/<id>.xml`) | 801 | downloaded from the official site; TEI header parsed; `<body>` serialised to clean UTF-8 plain text |
| Legacy `.htm` (cumulative zips `1_sanskr.zip` … `6_sres.zip`) | 489 | only index entries with **no** TEI XML (Pali, Prakrit, Tamil, Old Javanese, secondary resources, a few Sanskrit texts); GRETIL header/disclaimer stripped, body converted to text |

One item per text. Index entries that only link to external sites (TITUS, etc.),
in-page anchors, archive files or HTML-only indexes are not items; they are listed
under `skipped` in `manifest.json` (nothing is silently dropped).

## Output (Source raw contract)

```
catalog/raw/gretil/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts, bytes, languages, skipped entries, notes
  README.md
```

Item fields: `source="gretil"`, `source_item_id="gretil:<id>"`, `source_url` /
`download_url` = the GRETIL file URL, `text_path="text/<id>.txt.gz"`, `title`,
`author`, `commentator`, `editor`, `publisher`, `year`, `language` (ISO 639 code,
e.g. `sa`, `pi`, `pra`, `ta`, `jv`, `hi`, `bo`), `script` (`Latn`), `license`,
`rights`, and `metadata` with the full raw TEI header (`metadata.tei`: title,
author, editors, respStmt, publisher, date, licence URL/text, availability,
source bibl, keywords, legacy header note, revision changes), the index entry
(`index_title`, `index_section`, `index_span`, `contributors`), source file
path/sha256/bytes, text char/line counts and `quality` (`ok` / `empty`).

Notes:
- `title_sa` is `null`: GRETIL has no Devanagari titles (transliteration only).
- `author` comes from the TEI `<author>` element; when empty it is taken from the
  index title pattern `Author: Title` (conservative split; raw index title is kept
  in `metadata.index_title`).
- `commentator` is filled only when the title says "with commentary of X".
- `year` is the TEI publication date year (2020 for the TEI conversion) or the
  legacy `[GRETIL-Version vom DD.MM.YYYY]` year.
- `license`: TEI files are CC BY-NC-SA 4.0 (per-item `license` + `rights` text);
  legacy files are reference copies under the terms of their source file.

## How to run

```bash
python pipeline/sources/gretil/harvest_gretil.py            # full harvest (resumable)
python pipeline/sources/gretil/harvest_gretil.py --status   # progress from cache
python pipeline/sources/gretil/harvest_gretil.py --write    # rebuild items.jsonl/manifest from cache
python pipeline/sources/gretil/harvest_gretil.py --limit 5  # smoke test
```

Scratch (index page, TEI XML cache, cumulative zips, parse caches) lives in
`~/.capy/work/gk-sources/gretil/` — outside the project folder, so the project
disk budget only holds the final gzipped texts and metadata. Re-running skips
finished items; `--refresh` re-parses everything.

Cumulative zip archives (`1_sanskr.zip` … `6_sres.zip`, ~410 MB) are downloaded
into `~/.capy/work/gk-sources/gretil/zips/` with resumable curl, e.g.:

```bash
cd ~/.capy/work/gk-sources/gretil/zips
curl -L -C - --retry 20 --retry-all-errors -O https://gretil.sub.uni-goettingen.de/gretil/6_sres.zip
```

The harvester opens whatever archives are present; legacy files whose archive is
still missing are listed under `pending_legacy` in `manifest.json` and picked up
on the next run. TEI files that 404 on the site (17 renamed files) fall back to
the copy inside `1_sanskr.zip` (`metadata.zip_fallback`).

## Licence / rights

GRETIL TEI files: Creative Commons Attribution-NonCommercial-ShareAlike 4.0
International (CC BY-NC-SA 4.0), per the TEI `<licence>` element. GRETIL states
that e-texts were provided in good faith that no copyright is infringed; legacy
files are reference copies under the terms of their source file. Keep `rights`
and `source_url` with every redistributed text.
