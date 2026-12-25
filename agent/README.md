# Granthakosha — agent & research access layer

Everything an agent or researcher needs to read, search, and cite the Granthakosha catalog: a static JSON API, a stdio MCP server, a CLI, a Python client, and docs.

## Layout

| Path | What |
|---|---|
| `api/build_api.py` | Builds the static API from `catalog/export/` (default), `catalog/granthakosha.db`, or `fixtures/` |
| `api/serve.py` | Local static server with CORS (`/api/v1/`) |
| `api/v1/` | Generated API from the real export (gitignored; rebuild with `build_api.py`) |
| `api/v1-fixtures/` | Generated API from the bundled fixture (committed, 0.16 MB) |
| `fixtures/` | Sample dataset mirroring the export contract (9 works, 17 editions, 12 passages, 23 topics) |
| `mcp/gk_mcp.py` | stdio MCP server (JSON-RPC 2.0, standard library only) |
| `mcp/config.claude.json`, `mcp/config.capy.json` | Config examples |
| `cli/gk.py`, `cli/gk`, `cli/gk.cmd` | `gk` CLI |
| `client/granthakosha.py` | Python client (standard library only) |
| `API.md` | Endpoint reference |
| `llms.txt` | Short machine-readable guide for agents |
| `use-cases.md` | Research, Q&A, game lore, education, mantra/yantra, astrology, ayurveda, comparative study, discovery |
| `tests/test_agent.py` | End-to-end tests (fixture + real export/DB when present) |

## Quick start

```powershell
cd C:\Users\dhruv\Documents\granthakosha

# 1. Build the static API from the real export -> agent/api/v1/
python agent\api\build_api.py

# 2. Serve it locally with CORS -> http://127.0.0.1:8787/api/v1/
python agent\api\serve.py

# 3. CLI (uses agent/api/v1 by default; --api to override)
python agent\cli\gk.py search "ramayana"
python agent\cli\gk.py work bhagavad-gita
python agent\cli\gk.py text sd:doc_purana/brahmapur --limit 2
python agent\cli\gk.py topics --query yoga
python agent\cli\gk.py lineage vyasa --depth 2
python agent\cli\gk.py random --seed 42
python agent\cli\gk.py stats

# 4. MCP server (auto: DB -> api/v1 -> fixtures)
python agent\mcp\gk_mcp.py
```

Windows shims: `agent\cli\gk.cmd ...` (cmd/PowerShell) or `bash agent/cli/gk ...` (Git Bash). Add `agent\cli` to PATH to call `gk` directly.

## Data sources and backends

| Backend | Source | Scope | Used by |
|---|---|---|---|
| `export` (default for API) | `catalog/export/` | 4,098 works, 4,393 editions, 11,204 persons, 19,907 lineage edges, 889 versions, 797 topics, 12,000 passages | Static API, CLI, Python client, MCP `--backend api` |
| `db` (default for MCP auto) | `catalog/granthakosha.db` | 20,819 works, 78,797 editions, 95,196 passages, 11,204 persons, 20,326 lineage edges, 33,051 versions, 797 topics | Full-catalog research via MCP `--backend db` |
| `fixtures` | `agent/fixtures/` | 9 works, 17 editions, 11 persons, 26 lineage edges, 20 versions, 23 topics, 36 work-topics, 12 passages | Tests and demos (marked `fixture: true`) |

Notes on the current data (2026-12-25):

- `catalog/granthakosha.db` FTS tables (`passages_fts`, `works_fts`, `editions_fts`, `topics_fts`) are empty. MCP DB mode detects this and uses a SQL LIKE prefilter + folded ranking (`index: "like-prefilter"`), falling back to a full scan when needed. Once `python pipeline/index.py` populates FTS5, MCP DB mode uses FTS5 automatically (`index: "fts5"`).
- `topic_mentions` is empty in both export and DB, so topic-to-work assignments are empty in the real API (`work_topics: 0`). The fixture includes 36 assignments to exercise the topic layer. When the topics thread populates `topic_mentions` or `work_topics`, rebuild the API to expose them.
- The export is a curated selection (canonical + top provisional works, 12,000 selected passages); the DB has the complete catalog.

## MCP server

Tools (all return JSON text + `structuredContent`; errors set `isError: true` with `suggestions` when an id is not found):

| Tool | Arguments | Returns |
|---|---|---|
| `search_catalog` | `query`, `type` (all/works/topics/persons/editions), `category`, `limit` | Ranked works, topics, persons, editions with ids and counts |
| `search_text` | `query`, `work_id`, `edition_id`, `language`, `limit` | Passage hits with work, edition, location, snippet, `source_url` |
| `get_work` | `id`, `passages_limit`, `include_editions` | Work + editions + versions + lineage + persons + topics + sample passages |
| `get_edition` | `id` | Edition provenance + work + lineage evidence (+ `metadata`, `text_file`, `passages_count` on DB) |
| `get_person` | `id`, `limit` | Person + guru/shishya + works + editions + lineage |
| `get_lineage` | `id`, `type`, `relation`, `depth`, `limit` | Subgraph around a person/work (depth 1-3) or edge list by relation |
| `get_topics` | `id`, `query`, `type`, `limit` | One topic with related topics + tagged works, or a filtered list |
| `list_category` | `category`, `subcategory`, `limit`, `offset` | Taxonomy with counts, or works in a category |
| `random_passage` | `work_id`, `edition_id`, `topic`, `language`, `seed`, `max_chars` | One random passage with work, edition, location, `source_url` |

Backends: `--backend auto` (default; DB if present and non-empty, else `api/v1`, else fixtures), `db`, `api` (`--api <dir|url>`), `fixtures`.

### Claude config

Copy `mcp/config.claude.json` into your Claude Desktop/Code `mcpServers` config (or paste it into Capy's MCP add form under Advanced, Import):

```json
{
  "mcpServers": {
    "granthakosha": {
      "command": "python",
      "args": ["C:\\Users\\dhruv\\Documents\\granthakosha\\agent\\mcp\\gk_mcp.py", "--backend", "auto"]
    }
  }
}
```

### Capy config

Settings, MCP & plugins, Add server, STDIO:

- Command to launch: `python`
- Arguments: `C:\Users\dhruv\Documents\granthakosha\agent\mcp\gk_mcp.py --backend auto`
- Working directory: `C:\Users\dhruv\Documents\granthakosha`

Or paste `mcp/config.claude.json` into Advanced, Import. `mcp/config.capy.json` holds the same settings as a form-style JSON.

## CLI

| Command | What |
|---|---|
| `gk search "dreams" [--type works\|topics\|persons\|editions] [--category C] [--limit N]` | Catalog search |
| `gk search-text "karma" [--work ID] [--edition ID] [--language L] [--limit N]` | Full-text passage search |
| `gk work <id> [--passages N]` | Work detail |
| `gk edition <id>` | Edition provenance |
| `gk person <id>` | Person detail |
| `gk text <edition-or-work-id> [--limit N]` | Passages of an edition (or work) |
| `gk topics [--type T] [--query Q] [--limit N]` | List/search topics |
| `gk topic <id>` | Topic detail |
| `gk lineage [<id>] [--type person\|work] [--relation R] [--depth N] [--limit N]` | Lineage subgraph or edge list |
| `gk random [--work ID] [--edition ID] [--topic T] [--language L] [--seed N]` | Random passage |
| `gk categories [<category>] [--subcategory S]` | Taxonomy / category works |
| `gk stats` | Catalog statistics |
| `gk serve [--port 8787] [--dir DIR]` | Serve the static API locally with CORS |

Every command accepts `--api <dir|url>` (or environment variable `GRANTHAKOSHA_API`) and `--json`.

## Python client

```python
import sys
sys.path.insert(0, r"C:\Users\dhruv\Documents\granthakosha\agent\client")
from granthakosha import Granthakosha, NotFound

gk = Granthakosha()                          # env GRANTHAKOSHA_API -> api/v1 -> api/v1-fixtures
gk = Granthakosha("agent/api/v1-fixtures")   # or a directory / HTTP base URL

gk.search("ramayana", limit=5)
gk.work("bhagavad-gita")
gk.edition("ia:in.ernet.dli.2015.101359")
gk.person("shankara")
gk.topic("yoga")
gk.lineage("vyasa", depth=2)
gk.search_text("karma", limit=5)
gk.passages(edition_id="sd:doc_purana/brahmapur", limit=2)
gk.random_passage(seed=42)
gk.list_category("veda")
gk.stats()
```

## Tests

```powershell
python agent\tests\test_agent.py
python agent\tests\test_agent.py --fixture-only
```

## Disk usage

- `agent/` = 125.2 MB apparent, 131 MB on disk (`du -sh agent`), budget 0.5 GB: `api/v1/` 124.6 MB (4,098 work files + 797 topic files + 41 MB `passages.jsonl`), `api/v1-fixtures/` 0.16 MB, `fixtures/` 0.13 MB, code and docs under 0.3 MB.
- Project folder `C:\Users\dhruv\Documents\granthakosha\` = 5.18 GB across 94,552 files (cap 30 GB), measured 2026-12-25.
- `api/v1/` is generated and gitignored; rebuild with `python agent/api/build_api.py`.
- Building from the DB (`--source db`) produces about 715 MB (20,819 work files + 95,196 passages); write it outside the project folder if you need it.

## Truth and citation rules

- Never invent facts: every record carries ids and `source_url` where the source provides one; unknown fields are `null`.
- Cite the work or edition id and `source_url` (or `api_path`) for every claim.
- `quality` flags (`broken`, `truncated`, `partial`, `low_ocr`, `unverified`, `unknown`) and `duplicate_of` are part of the record; surface them rather than hiding them.
- Fixture data is marked `"fixture": true` in `index.json` and `stats.json`; never present it as real catalog data.

## Deploying the static API (GitHub Pages)

The deploy workflow publishes `site/dist/` to `https://attr-cs.github.io/granthakosha/`. To serve the API at `/api/v1/`, run the builder into the site output before upload (the deploy thread owns `deploy/` and `site/`):

```bash
python agent/api/build_api.py --out site/dist/api/v1
```

GitHub Pages sends `Access-Control-Allow-Origin: *`; `agent/api/serve.py` sends the same headers locally.
