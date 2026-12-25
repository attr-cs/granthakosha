# Granthakosha subject-topic layer — summary

Generated: 2026-12-25T05:36:03Z

Book-level subject topics: every work gets 0–10 subject tags drawn from a taxonomy of 2,964 subjects. No passage-level mention counting is performed.

## Topics

- Total topics: **2,964** — canonical 327, provisional 2,637
- Taxonomy topics generated: 2,637 (domains 6, curated 1622, derived 964, text/place bases 43)
- Aliases: 11,099 (Devanagari 2,042)
- Ambiguous aliases dropped: 24; resolved by primary-name preference: 70
- Topics with parent: 2,897; with part_of links: 9

| Type | Topics |
|---|---:|
| concept | 1,857 |
| text | 508 |
| ritual | 182 |
| place | 157 |
| mantra | 68 |
| festival | 67 |
| deity | 47 |
| term | 32 |
| person | 27 |
| school | 19 |

## Work topics

- Assignment rows: **49,700**
- Works with at least one topic: **14,776** / 20,819 (71.0%)
- Works with 3–10 topics: 8,570; fewer than 3: 6,206; zero: 6,043
- Canonical works tagged: 585 (canon rows used 2,429, capped 3, supplemented 5)
- Provisional works tagged: 14,191
- Distinct topics used: 961

### Assignment methods

| Method | Rows |
|---|---:|
| ia-subject | 25,534 |
| title-rule | 10,503 |
| expansion | 5,467 |
| keyword-rule | 4,394 |
| canon-curated | 2,301 |
| category-rule | 1,373 |
| canon-rule | 128 |

### Confidence

| Confidence | Rows |
|---|---:|
| high | 35,983 |
| medium | 13,217 |
| low | 500 |

### Top topics by works

| Topic | Works |
|---|---:|
| Hinduism (`hinduism`) | 5,199 |
| Philosophy (`philosophy`) | 4,560 |
| Mantra (`mantra`) | 2,069 |
| Jainism (`jainism`) | 1,426 |
| Vedic studies (`vedic-studies`) | 1,357 |
| Vedanta (`vedanta`) | 1,274 |
| Devi (`devi`) | 1,252 |
| Literature and Literary Studies (`literature`) | 1,118 |
| Veda Corpus (`veda-corpus`) | 1,106 |
| Krishna (`krishna`) | 1,097 |
| Mythology (`mythology`) | 1,076 |
| Bhashya (`bhashya`) | 856 |
| Bhakti (`bhakti`) | 741 |
| Stotra (`stotra`) | 663 |
| Mahabharata (`mahabharata`) | 608 |
| Kavya (`kavya`) | 580 |
| Language (`language`) | 566 |
| History (`history`) | 562 |
| Shiva (Mythology) (`shiva-mythology`) | 546 |
| Rama (`rama`) | 505 |
| Poetics (`poetics`) | 488 |
| Poetry (`poetry`) | 445 |
| Deities (`deities`) | 433 |
| Vishnu (Mythology) (`vishnu-mythology`) | 409 |
| Ramayana (`ramayana`) | 395 |

## Topic graph

- Edges: **9,280** — {'related': 3477, 'broader': 2897, 'narrower': 2897, 'part_of': 9}
- By source: {'parent': 5260, 'cooccurrence': 3166, 'canon': 854}
- By confidence: {'medium': 6935, 'low': 1228, 'high': 1117}
- Canon edges loaded: 854; parent edges added: 5,260; co-occurrence related added: 3,166 (threshold ≥ 3 works; 179 parent/child pairs skipped)
- Connected components: 1 (largest 2,964); isolated topics: 0

### Most connected topics

| Topic | Degree |
|---|---:|
| Philosophy (`philosophy`) | 403 |
| Mythology (`mythology`) | 362 |
| Hinduism (`hinduism`) | 311 |
| Scriptures and Textual Corpora (`scriptures`) | 235 |
| Modern Study and Scholarship (`modern-study`) | 228 |
| Bhashya (`bhashya`) | 209 |
| Mantra (`mantra`) | 203 |
| Ritual (`ritual`) | 190 |
| Medicine (`medicine`) | 164 |
| Yoga (`yoga`) | 159 |
| Vedic studies (`vedic-studies`) | 129 |
| Literature and Literary Studies (`literature`) | 129 |
| Pilgrimage (`pilgrimage`) | 127 |
| Stotra (`stotra`) | 126 |
| Vedanta (`vedanta`) | 122 |

## Disk usage

- `data/topics/`: **17.0 MB** (budget 1 GB)
- `pipeline/topics/`: 1.0 MB
- Project folder `C:\Users\dhruv\Documents\granthakosha`: **6.2 GB** (budget 30 GB)

## Method

- **Taxonomy**: `pipeline/topics/taxonomy_data_{a,b,c}.py` defines curated domains (philosophy, scriptures, mythology, society/law/polity/economics, ritual, festivals, medicine, yoga, tantra, astrology, sciences, arts, literature, related traditions, academic subjects) plus derived templates (deity × temples/worship/mantras/stotras/festivals/iconography; text × commentaries/translations/recensions/study; place × pilgrimage/temples/legends; school × texts/teachers/doctrines; science × texts/history/terminology; festival × rituals/legends; ritual × procedure/mantras).
- **Merge**: `data/canon/topics.yaml` (327 curated topics) is loaded first and wins on id/alias collision; taxonomy adds provisional subjects. `data/canon/topic_edges.yaml` (854 edges) is the curated graph core.
- **Work assignment**: canonical works use `data/canon/work_topics.yaml` (curated, capped at 10, supplemented to 3 only when fewer than 3). Provisional works combine IA `dc.subject.classification` / `dc.subject.keywords` from linked editions, title/alias matching against the full alias index, keyword rules, category/subcategory rules (only when fewer than 3 candidates), and curated expansions for major texts. Every row carries confidence, method and evidence; works with no evidence get zero rows.
- **Graph**: canon edges + broader/narrower from `parent_topic_id` + `part_of` + `related` from work-level topic co-occurrence (≥ 3 works; parent/child pairs skipped).

## How to run

```bash
python pipeline/topics/run_all.py                 # all stages
python pipeline/topics/run_all.py --limit 500   # quick test on first N works
python pipeline/topics/build_taxonomy.py         # stage 1 only
python pipeline/topics/build_topics.py           # stage 2 only
python pipeline/topics/assign_work_topics.py     # stage 3 only
python pipeline/topics/build_graph.py            # stage 4 only
```

## Gaps / notes

- Works with zero topics are provisional works whose titles/metadata carry no recognizable subject signal (mostly Hindi general literature, politics, history and biography with no IA subject fields). They are left untagged rather than forced to 3–10.
- Works with 1–2 topics are usually works with a single IA subject value or a single title match; expansions only fire for major texts with curated expansion lists.
- IA subject metadata is noisy (e.g. a work may carry unrelated classification values); every assignment records the exact source value in `evidence` so it can be audited or filtered.
- `source_url` is null for seed/taxonomy topics: descriptions are short editorial glosses, not harvested claims. Devanagari/IAST names are only present where curated; missing names are null.
- `edition_topics.jsonl` is not produced; book-level tags live in `work_topics.jsonl`.
