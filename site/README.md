# Granthakosha — site

Static front end for **Granthakosha** (ग्रन्थकोश), a public, deduplicated, structured catalog of Hindu and Vedic texts with lineage, versions, provenance, topics and full-text search.

Zero runtime dependencies. One command builds a complete static site into `site/dist/` that works offline — served by any static server or opened directly from disk.

## Quick start

```bash
cd site
npm run build      # generates site/dist/ (no npm install needed)
npm run preview    # serves site/dist/ at http://127.0.0.1:4173/
```

`npm run build` reads the catalog export from `../catalog/export/` when it exists and contains data; otherwise it falls back to the bundled sample fixture in `site/fixtures/`. The build prints which source it used and the counts it rendered.

To point at a different export directory:

```bash
node build.mjs --data ../catalog/export
# or
GRANTHAKOSHA_DATA=/path/to/export npm run build
```

You can also open `site/dist/index.html` directly in a browser (`file://`). All links are relative and the client-side search data is emitted as JS files (`data/*.js`) so no fetch/CORS is required.

## Pages

| Page | Path | What it shows |
|---|---|---|
| Home | `index.html` | Search bar, stats (works, editions, passages, persons, topics), category browse, topic browse, beginner paths, featured works |
| Search | `search.html` | Topic, work, edition, passage and person search; filters for category, language and work; snippets with highlighting; deep links to source pages |
| Work | `work/<work_id>.html` | Titles (Devanagari / IAST / English), aliases, category, tradition, period, author, description; editions table; versions timeline; lineage; **topics in this book**; related works; passage previews |
| Edition | `edition/<slug>.html` | Full provenance: source, URLs, publisher, year, language, script, pages, license, rights, file hash/size, quality flag + notes, duplicate link, raw metadata, lineage evidence |
| Person | `person/<slug>.html` | Dates, tradition, roles, bio, guru/shishya links, authored works and editions, lineage edges |
| Browse | `browse.html`, `browse/<category>.html` | Taxonomy from the master plan (Veda, Vedanga, Upanishad, Itihasa, Purana, Smriti, Darshana, Tantra–Agama, Stotra, Kavya, Bhashya, Bhakti, Modern Study, Other) with subcategory sections |
| Topics | `topics.html`, `topic/<slug>.html` | Browse topics by type; topic page with Devanagari/IAST/English names, type, description, broader/narrower/related topics, and the works and editions tagged with it |
| Lineage explorer | `lineage.html` | Curated graph by default (canon lineage + high-confidence canonical links); optional extracted edges; junk person names hidden; searchable edge list covering all edges with confidence and evidence |
| Genealogy | `genealogy.html` | Scriptural family tree: beings grouped top-down by generation, expandable tree, search any being, detail panel with parents, children, spouses, siblings, guru–shishya and incarnation relations with sources |
| Learn | `learn.html` | Editorial beginner paths, how to read the catalog, quality-flag legend, glossary |
| About | `about.html` | What the catalog is, data model, snapshot counts, truth and provenance notes |
| 404 | `404.html` | Not-found page |

## Data contract

The build reads `catalog/export/` (or `site/fixtures/`) per the master plan schema:

- `works.json`, `editions.json`, `persons.json`, `lineage.json`, `versions.json`, `stats.json`
- `works/<work_id>.json` — work + its `editions`, `versions`, `lineage`, `passages` (or `passages_index`) and `topics`
- `topics.json` — topics are book-level subject tags. Accepted as `{ topics, topic_edges, work_topics }` (where `work_topics` is `{ work_id: { topic_id: count } }`, `{ work_id: [{ topic_id, count }] }` or `[{ work_id, topic_id, count }]`) or `{ topics, edges, works }`; per-work `topics` arrays and legacy `topic_mentions` / per-topic `works` / `passages` arrays are rolled up to their work
- Optional full-text files: `passages.json`, `passages.jsonl`, `passages/*.jsonl`, `passages/*.json`
- Optional `topic_edges.json` / `topic_mentions.json`
- `genealogy.json` — `{ beings, relations, dynasties }` for the Genealogy explorer (`beings`: `id, name, name_sa, aliases[], type, description, generation?, source_urls[]`; `relations`: `from_id, to_id, relation, source, confidence`). Falls back to `site/fixtures/genealogy.json` (labeled sample fixture) until the export exists.

Lineage edges are marked `curated` when they come from the canon lineage (`le-…` ids) or are high-confidence links between canonical works/persons; extracted edges are available behind the “Include extracted edges” toggle. Person names matching junk patterns (libraries, vidyapith, press, uploaders, “Not Available”, “Traditional”, URLs, emails, …) are never shown in the lineage explorer.

The loader is tolerant of JSON-encoded array fields (`aliases`, `tradition`, `roles`, `guru_ids`, `shishya_ids`, `metadata_json`) and of missing fields. **Nothing is invented:** missing values render as `—` (with a tooltip), unresolved ids render as flagged plain text, and quality flags (`ok`, `broken`, `truncated`, `partial`, `low_ocr`, `unverified`, `unknown`) are shown as badges rather than hidden.

Guessed `text_url` values matching the old archive.org `<id>/<id>_djvu.txt` pattern for `in.ernet.dli` / `in.gov` items are dropped at load time (those files 404 because the real file names differ); the build lists every dropped URL, records the count in `build-info.json`, and the site falls back to `source_url` ("Open on archive.org") as the primary link.

When the build uses `site/fixtures/` instead of `catalog/export/`, every page carries a visible “Sample fixture data” banner and the footer says so.

## Search

Search is fully client-side:

- `data/index.js` — works, editions, persons, category labels (loaded with the page)
- `data/topics.js` — topics, topic edges, mention counts per work/edition/passage (loaded on first search)
- `data/passages.js` — passages (loaded on first search)
- `data/lineage.js` — lineage graph payload (lineage page only)

Matching is case- and diacritic-insensitive (`ramayana` matches `Rāmāyaṇa`), supports quoted phrases, and searches titles, aliases, authors, publishers, descriptions, locations, passage text and translations. Typing a topic name or alias returns the topic page plus the works and editions tagged with it, ranked with direct text matches and marked with a `topic:` badge.

## Project layout

```
site/
  build.mjs          # build entry point (zero dependencies)
  serve.mjs          # tiny static preview server
  package.json       # scripts: build, preview
  lib/
    data.mjs         # export/fixture loader + normalization + indexes
    taxonomy.mjs     # categories, subcategories, topic types
    html.mjs         # escaping, formatting, shared layout
    pages.mjs        # page renderers
    genealogy.mjs    # genealogy loader + page renderer
    search.mjs       # client search + lineage + topic payload builders
    learn.mjs        # editorial Learn content
  assets/
    style.css        # light/dark responsive styles, Devanagari + Latin stacks
    app.js           # theme toggle
    search.js        # search page logic
    lineage.js       # lineage graph + panel + searchable edge list
    genealogy.js     # genealogy tree + search + detail panel
  fixtures/          # sample data matching the export schema (clearly labeled)
  dist/              # build output (gitignored)
```

## Design notes

- Manuscript / printed-book aesthetic: aged parchment ground (CSS gradients and an inline SVG grain, no image files), ink-brown text, vermilion and maroon accents, serif typography throughout, small-caps letterpress labels, double-rule folio panels, ornamental lotus-rosette dividers (inline SVG), drop caps, Devanagari verse markers (`॥ १ ॥`) on reading-path steps, and a colophon footer.
- Navigation reads as a manuscript index: centered Devanagari masthead, uppercase index links separated by `·`, and a plain text theme toggle ("Night" / "Day").
- No frameworks, no external fonts, no network requests at runtime. System font stacks cover Devanagari (`Noto Serif/Sans Devanagari`, `Nirmala UI`, `Mangal`) and Latin.
- Light and dark ("night reading") themes follow `prefers-color-scheme`; the header toggle stores the choice in `localStorage`.
- Responsive down to 360 px; tables scroll horizontally on narrow screens.
- All catalog values are HTML-escaped; external URLs are restricted to `http(s)`.
- Build output is deterministic apart from `build-info.json` (`built_at`).

## Fixture

`site/fixtures/` contains a small, clearly labeled sample dataset (12 works, 23 editions, 11 persons, 23 lineage edges, 27 versions, 8 passages, 20 topics, 18 topic edges, 27 topic mentions) used only until `catalog/export/` is populated. Fixture editions have `source: "fixture"`, no URLs and notes saying they are not real catalog items; a few carry illustrative quality flags (`partial`, `low_ocr`, `truncated`, `broken`) to exercise the UI.
