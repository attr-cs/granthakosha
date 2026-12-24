# sanskrit GitHub org — e-text repositories

Source: <https://github.com/orgs/sanskrit/repositories>.
The `sanskrit` GitHub org maintains raw e-text dumps, linguistic data and
commentary collections. This harvest covers the text-bearing repositories that
fit the project disk budget.

## What was harvested

| Repo | Items | What |
|---|---|---|
| `sanskrit/ebhAratI-sampat` | 1236 | Markdown books (restored dump of `sanskrit/raw_etexts`) with frontmatter: title, author, publisher, publish year, pages, language, editor, printer, serial no., source_url (ebharatisampat.in). One item per book. **Metadata-only** (frontmatter read via HTTP Range; full markdown text not downloaded — see `download_url`). |
| `sanskrit/raw_etexts_english` | 222 | English translations / studies / OCR texts (txt, md, html). One item per file. |
| `sanskrit/ashtadhyayi` | 9 | Aṣṭādhyāyī of Pāṇini per-sūtra collections (vAsu-summary, padachcheda, topic, adhikara, full_sutra, anuvritti, satishabodha, archive) + data tables. One item per collection. |
| `sanskrit/data` | 25 | Sanskrit linguistic CSV datasets (monier-williams, sanskrit-heritage-site, learnsanskrit.org, ashtadhyayi.com). One item per CSV. |
| `sanskrit/texts` | 1 | TEI text (Meghadūta). One item per text. |
| `sanskrit/raw_etexts` | 2 | Umbrella repo of submodules; its own catalogs/*.csv and mixed/ files as collection items. |
| `sanskrit/people` | 1 | Narasiṃhācārya markdown writings as one collection item. |

Not harvested (see `manifest.json` notes): `raw_etexts` submodules (huge
third-party repos), `samskrtam.ru` (528 MB backup with only 3.9 MB of tiny OCR
fragments), `telugu-texts` (PDF only), `mattUru-shrauta-book` (LaTeX/EPS/PNG
sources), `tts-corpus` (speech), `sanskrit-ocr-r0` (OCR project), and code-only
repos.

## Output (Source raw contract)

```
catalog/raw/sanskrit-data/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts by repo, bytes, languages, notes
  README.md
```

Item fields: `source="sanskrit-data"`, `source_item_id="sanskrit-data:<id>"`
(id = `<repo>__<slug>`), `source_url` (GitHub blob URL, or the ebharatisampat.in
URL for ebhAratI-sampat books), `download_url` (raw.githubusercontent URL),
`text_path="text/<id>.txt.gz"`, `title`, `title_sa` (Devanagari title when the
source title is Devanagari), `author`, `editor`, `publisher`, `year`, `pages`,
`language` (ISO 639 code when known: `sa`, `hi`, `en`, …), `script` (`Deva` /
`Latn`), `license`, `rights`, and `metadata` (repo, repo_path, repo_commit,
source sha256/bytes, text chars/lines, frontmatter for ebhAratI-sampat,
collection/file counts, quality).

Notes:
- Items **without** `text_path` are metadata-only: `sanskrit/ebhAratI-sampat`
  books carry full frontmatter metadata (title, author, publisher, year, pages,
  editor, serial no., ebharatisampat.in source_url) but no text file, because the
  repository is ~1.1 GB and the shared network budget did not allow cloning it.
  `download_url` points to the raw markdown file; re-run with a clone in
  `~/.capy/work/gk-sources/sanskrit-data/ebharati/` to add full texts.
- ebhAratI-sampat frontmatter is kept verbatim in `metadata.frontmatter`
  (Devanagari title/author/publisher/editor, domain, sub-domain, serial no.,
  printer, books contributor, source_url).
- `license`: `sanskrit/data` CSVs carry the dataset LICENSE (public domain /
  CC0 for learnsanskrit.org, LGPL-LR for sanskrit-heritage-site, Monier-Williams
  availability); other repos state no licence — `rights` says so.
- ashtadhyayi collection text concatenates every per-sūtra file with a
  `### <path>` header so the full collection is searchable as one item.

## How to run

```bash
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py                  # all repos
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --repos data,texts
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --status
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --write
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --refresh
```

Shallow clones live in `~/.capy/work/gk-sources/sanskrit-data/<repo>/` (outside
the project folder); parse cache in `~/.capy/work/gk-sources/sanskrit_data_cache.json`.
