# Granthakosha — subject-topic layer data

Book-level subject topics for the Granthakosha catalog. Every work gets 0–10 subject
tags from a taxonomy of ~3,000 subjects (canon + provisional), with broader/narrower/
related/part_of edges and Devanagari/IAST/English aliases. There is **no passage-level
mention counting** and no full-text keyphrase extraction: assignments come from canon
metadata, IA `dc.subject.classification` / `dc.subject.keywords`, title/alias matching,
keyword rules, category/subcategory rules and curated expansions.

Everything in this folder is produced by `pipeline/topics/` and is safe to re-run
(logged to `logs/run.log`). The data thread ingests `topics.jsonl`, `topic_edges.jsonl`
and `work_topics.jsonl` into the `topics`, `topic_edges` and `work_topics` tables
(`pipeline/ingest_layers.py`); `edition_topics.jsonl` is not produced.

## Files

| File | What it is | Schema |
|---|---|---|
| `topics.jsonl` | Subject taxonomy: `data/canon/topics.yaml` (327 curated topics) loaded first and wins on id/alias collision, then provisional taxonomy topics from `subject_taxonomy.yaml`. | `id`, `name`, `name_sa`, `aliases`, `type`, `description`, `parent_topic_id`, `source_url`, `status` (`canonical`/`provisional`), `part_of`, `seed_source` |
| `work_topics.jsonl` | Book-level topic assignments: one row per (work, topic). | `id` (`wt:<work_id>\|<topic_id>`), `work_id`, `work_title`, `topic_id`, `confidence` (`high`/`medium`/`low`), `method` (`canon-curated`/`canon-rule`/`ia-subject`/`title-rule`/`keyword-rule`/`category-rule`/`expansion`), `evidence` |
| `topic_edges.jsonl` | Topic graph: canon edges (`data/canon/topic_edges.yaml`), `broader`/`narrower` from `parent_topic_id`, `part_of`, and `related` from work-level co-occurrence. | `id`, `from_topic_id`, `to_topic_id`, `relation` (`broader`/`narrower`/`part_of`/`related`), `confidence`, `source` (`canon`/`parent`/`part_of`/`cooccurrence`), `weight` |
| `subject_taxonomy.yaml` | Generated provisional taxonomy (domains, curated children, derived templates) before merging with canon. | `version`, `generated_at`, `status`, `counts`, `topics` |
| `topics_report.json` | Merge stats: canon vs taxonomy counts, alias collisions, parent/part_of counts. | — |
| `taxonomy_stats.json` | Taxonomy build stats: by type/kind/domain, skipped ids/aliases. | — |
| `work_topics_stats.json` | Assignment stats: coverage, 3–10 distribution, methods, confidence, top topics, zero-by-category, spot checks. | — |
| `graph_stats.json` | Graph stats: edges by relation/source/confidence, components, isolated topics, top-degree topics. | — |
| `summary.md` | Human-readable run summary (counts, coverage, methods, graph, disk usage, gaps). | — |
| `manifest.json` | Run manifest: counts, bytes, elapsed time, file map. | — |
| `logs/run.log` | Append-only run log. | — |

## How to run

```bash
python pipeline/topics/run_all.py                 # all stages
python pipeline/topics/run_all.py --limit 500     # quick test on first N works
python pipeline/topics/run_all.py --min-cooc 5    # stricter related-edge threshold
python pipeline/topics/build_taxonomy.py          # stage 1: taxonomy_data_{a,b,c}.py -> subject_taxonomy.yaml
python pipeline/topics/build_topics.py            # stage 2: canon + taxonomy -> topics.jsonl
python pipeline/topics/assign_work_topics.py      # stage 3: work_topics.jsonl (+ --status, --limit N)
python pipeline/topics/build_graph.py             # stage 4: topic_edges.jsonl (+ --min-cooc N)
```

## Method

- **Taxonomy** (`pipeline/topics/taxonomy_data_{a,b,c}.py`): curated domains — philosophy,
  scriptures, mythology, society/law/polity/economics, ritual, festivals, medicine,
  yoga, tantra, astrology, sciences, arts, literature, related traditions, academic
  subjects — plus derived templates:
  - deity × temples / worship / mantras / stotras / festivals / iconography
  - text × commentaries / translations / recensions / study
  - place × pilgrimage / temples / legends
  - school × texts / teachers / doctrines
  - science × texts / history / terminology
  - festival × rituals / legends
  - ritual × procedure / mantras
- **Merge**: `data/canon/topics.yaml` is loaded first; taxonomy topics whose id or
  primary alias collides with canon are skipped. Ambiguous aliases shared by two
  topics are dropped (or resolved to the primary-name owner) and listed in
  `topics_report.json`.
- **Work assignment**:
  - **Canonical works**: `data/canon/work_topics.yaml` rows are authoritative
    (`canon-curated` / `canon-rule`), capped at 10. If a work has fewer than 3, rule
    candidates from title / IA subject / category are added to reach 3 when evidence
    exists.
  - **Provisional works**: IA `dc.subject.classification` and `dc.subject.keywords`
    from linked editions (parsed from DLI `dc.field: value` descriptions), title/alias
    matching against the full alias index (including common spelling variants such as
    `Shiv`, `Ganesh`, `Ramayan`, `Bhagwat Gita`), keyword rules (English + Hindi/ASCII
    spellings), category/subcategory rules (only when fewer than 3 candidates), and
    curated expansions for major texts (Bhagavad Gita, Ramayana, Mahabharata, Puranas,
    Vedas, Yoga Sutra, Natya Shastra, etc.).
  - Every row carries `confidence`, `method` and `evidence` (the exact IA subject value,
    title alias, keyword pattern or canon note). Works with no evidence get zero rows —
    the pipeline does not force 3–10 tags on unrelated books.
- **Graph**: canon edges are kept with their canon ids; `broader`/`narrower` are added
  from `parent_topic_id` (canon `high`, taxonomy `medium`); `part_of` links come from
  `part_of`; `related` edges come from work-level co-occurrence (≥ 3 works; `high` ≥ 20,
  `medium` ≥ 5, `low` ≥ 3; parent/child and part_of pairs skipped).

## Current coverage (latest run)

- Topics: **2,964** (327 canon + 2,637 taxonomy), 11,099 aliases (2,042 Devanagari).
- Work topics: **49,700** rows; **14,776 / 20,819** works tagged (71.0%):
  - 8,570 works with 3–10 topics, 6,206 with 1–2, 6,043 with 0.
  - Canonical works: 585/585 tagged (2,429 canon rows used; 3 rows capped from two
    works with 11–12 curated rows; 5 works supplemented to reach 3).
  - Provisional works: 14,191 tagged.
  - Methods: ia-subject 25,534; title-rule 10,503; expansion 5,467; keyword-rule 4,394;
    canon-curated 2,301; category-rule 1,373; canon-rule 128.
- Graph: **9,280** edges — related 3,477, broader 2,897, narrower 2,897, part_of 9;
  sources: parent 5,260, co-occurrence 3,166, canon 854; 1 connected component,
  0 isolated topics.

## Notes and limits

- **Zero-topic works** are provisional works whose titles/metadata carry no recognizable
  subject signal (mostly Hindi general literature, politics, history and biography with
  no IA subject fields). They are left untagged rather than forced.
- **IA subject metadata is noisy**: a work may carry unrelated classification values
  (e.g. a Sushruta edition with no subject fields, or an Arthashastra edition with
  `philosophy/hinduism/religion`). Every assignment records the source value in
  `evidence` so it can be audited or filtered.
- **Category/subcategory rules** are applied only when a provisional work has fewer
  than 3 other candidates, because some catalog categories are title-derived (e.g.
  `veda/samhita` for a Sushruta Samhita edition).
- `source_url` is null for seed/taxonomy topics: descriptions are short editorial
  glosses, not harvested claims. Devanagari/IAST names are present only where curated;
  missing names are null.
- **Re-ingest needed**: the data thread previously ingested the old passage-level
  `topics.jsonl`; re-run `pipeline/ingest_layers.py` (or the data thread's rebuild) to
  load the new `topics.jsonl`, `work_topics.jsonl` and `topic_edges.jsonl`.
- Ownership: this pipeline owns only `pipeline/topics/` and `data/topics/`; canon files
  under `data/canon/` are read-only inputs.
