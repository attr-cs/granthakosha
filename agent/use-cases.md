# Granthakosha use cases

Concrete ways to use the agent access layer. Every example runs against the real export (`agent/api/v1/`, built from `catalog/export/`) or the full DB (`--backend db`). Commands assume `cd C:\Users\dhruv\Documents\granthakosha` and `PYTHONUTF8=1` on Windows.

Data reality check (2026-12-25): the export has 4,098 works, 4,393 editions, 11,204 persons, 19,907 lineage edges, 797 topics, and 12,000 selected passages; the DB has 20,819 works, 78,797 editions, and 95,196 passages. Topic-to-work assignments (`work_topics`) are empty in the real export until `topic_mentions` is populated, so topic pages currently show related topics but no tagged works; the fixture (`agent/api/v1-fixtures/`) demonstrates the full topic layer with 36 assignments. `catalog/granthakosha.db` FTS tables are empty, so MCP DB `search_text` uses a LIKE prefilter + folded ranking until `pipeline/index.py` runs.

## 1. Research (philology, history, comparative work)

- Find a text and its witnesses: `gk search "brahma sutra"` then `gk work brahma-sutra` (editions with source URLs, versions timeline, lineage edges, persons).
- Trace commentaries: `gk lineage brahma-sutra-bhashya-shankara --depth 2` or MCP `get_lineage(id="brahma-sutra", relation="commentary_on")`.
- Compare authors: `gk person shankara`, `gk person ramanuja` (works, editions, guru/shishya, lineage).
- Full-text evidence: `gk search-text "karma" --work <work_id> --limit 20` or MCP `search_text(query="karma", work_id=..., limit=20)`; each hit has `edition_id`, `location`, `snippet`, `source_url`.
- Bulk analysis: `agent/api/v1/passages.jsonl` (12,000 passages) and `catalog/export/full/*.jsonl.gz` (complete catalog dump: works, editions, persons, lineage, versions, topics, passages).

Example: the Bhagavad Gita work record has 12 editions, 36 version events, 28 lineage edges (commentaries by Shankara, Ramanuja, Madhva, and others), and 11 persons.

## 2. Question answering with citations

- Ask the catalog first: `gk search "<topic or title>"`, then `gk work <id>` and `gk search-text "<phrase>"`.
- Cite `work_id`, `edition_id`, `location`, and `source_url` from each hit; if a field is `null`, say unknown rather than filling it in.
- The MCP server returns `source_url` on every passage hit and edition; `get_work` returns edition links and lineage evidence.

Example: `gk search-text "yoga" --limit 5` returns passages with edition, location, and source link; `gk edition <edition_id>` shows provenance, quality flags, and download/text URLs.

## 3. Game lore and worldbuilding

- Pull authentic names, epithets, and motifs: `gk topics --query durga`, `gk topic devi-mahatmya`, `gk work devi-mahatmya`.
- Discover obscure texts: `gk random --seed 42`, `gk categories tantra-agama`, `gk categories stotra`.
- Build genealogies and lineages: `gk lineage vyasa --depth 2`, `gk lineage shankara --depth 2`.
- Real topic coverage includes `yantra`, `shri-yantra`, `sri-chakra`, `kundalini`, `chakra`, `bija-mantra`, `kavacha`, `mandala`, `mudra`, `durga`, `kali`, `bhairava`, `navagraha`, `nakshatra`, `vastu-shastra`, `dhanurveda`, `gandharva-veda`, `shilpa-shastra`, `natyashastra`.

## 4. Education and beginner paths

- Start from the taxonomy: `gk categories` then `gk categories veda --limit 20`.
- Read a short text with translation: `gk text <edition_id> --limit 5` (for example `sd:doc_purana/brahmapur` in the export).
- Explain terms with sources: `gk search "moksha"`, `gk topic moksha`, `gk search-text "moksha" --limit 5`.
- The site's Learn paths and the catalog's `status: canonical` works give a curated starting set (585 canonical works in the export).

## 5. Mantra and yantra lookup

- Topics: `gk topics --query mantra` (e.g. `gayatri`, `bija-mantra`, `ashtakshara`, `dvadashakshara`, `kavacha`), `gk topics --query yantra` (`yantra`, `shri-yantra`, `sri-chakra`).
- Texts: `gk search "devi mahatmya"`, `gk work devi-mahatmya`, `gk search "lalita sahasranama"`.
- Passages: `gk search-text "durga" --limit 10` or MCP `search_text(query="durga")`.
- Note: topic pages show related topics; tagged works appear once `work_topics` is populated. Use `gk search` and `gk search-text` for works and passages now.

## 6. Astrology (Jyotisha)

- Works: `gk search "jyotisha"` (e.g. `vedanga-jyotisha`, `brihat-parashara-hora-shastra`, `brihat-samhita`), `gk categories vedanga`.
- Topics: `gk topics --query jyotisha`, `gk topics --query nakshatra`, `gk topics --query navagraha`, `gk topics --query graha`.
- Passages: `gk search-text "nakshatra" --limit 10`.
- Editions: `gk work brihat-parashara-hora-shastra` lists scans and e-texts with source links.

## 7. Ayurveda and medicine

- Works: `gk search "ayurveda"` / `gk search "charaka"` / `gk search "sushruta"`; `gk work charaka-samhita` (the export includes 200 Charaka passages).
- Topics: `gk topics --query ayurveda`, `gk topics --query herb` (`ashwagandha`, `amalaki`, `brahmi`, `giloy`, `tulasi`, `turmeric`, ...), `gk topics --query surgery`.
- Passages: `gk search-text "charaka" --limit 10` or `gk search-text "herb" --limit 10`.
- Editions: `gk edition <id>` gives source, download, and text URLs plus quality flags.

## 8. Comparative study

- Same root, different commentaries: `gk lineage bhagavad-gita --relation commentary_on` (or `get_lineage(id="bhagavad-gita", relation="commentary_on")`), then `gk work <commentary_id>` for each.
- Same concept across schools: `gk search-text "brahman" --limit 20`, `gk search-text "maya" --limit 20`, `gk search-text "karma" --limit 20`.
- Persons and schools: `gk person shankara`, `gk person ramanuja`, `gk person madhva`; topics `advaita-vedanta`, `vishishtadvaita`, `dvaita`.
- Timeline: `gk work <id>` shows `versions` (composed, commented, translated, printed, scanned, digitized) with dates and sources.

## 9. "Mysterious things" discovery

- Random passage: `gk random` (add `--seed N` for reproducibility, `--language sa` for Sanskrit, `--work <id>` to stay in one text).
- Random walk through the catalog: `gk random --seed 1`, then `gk work <work_id>`, then `gk lineage <work_id>`.
- Browse esoteric shelves: `gk categories tantra-agama`, `gk categories stotra`, `gk categories other`; topics `yantra`, `kundalini`, `chakra`, `kavacha`, `mandala`, `mudra`, `bija-mantra`, `shraddha`, `pitri`, `tirtha`, `vrata`, `homa`, `yajna`.
- Dream/omen material: the real export does not yet include a `dreams` or `svapna` topic or a `swapna-shastra` work; the fixture includes `swapna-shastra` with topics `dreams`, `subconsciousness`, `divination`, `omens` to show the intended shape. Search the real catalog with `gk search "svapna"` and `gk search "swapna"` for related items (for example `svapnavasavadatta`, `w-svapna-darshan-508263` in the DB).
- MCP: `random_passage(topic="yantra")` works once `work_topics` is populated; until then use `random_passage(work_id=..., seed=...)` or `random_passage(language="sa")`.

## 10. Building applications

- Static site or widget: fetch `agent/api/v1/search-index.json` (compact) and `works/<id>.json`; CORS is open.
- Chatbot / agent: connect the MCP server (`agent/mcp/config.claude.json` or `agent/mcp/config.capy.json`) and instruct the model to cite ids and `source_url`.
- Batch jobs: stream `passages.jsonl`, or query `catalog/granthakosha.db` directly (SQLite + FTS5 once indexed).
- Python: `from granthakosha import Granthakosha` (see `agent/README.md`).
