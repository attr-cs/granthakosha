# Internet Archive raw harvest

- Source: Internet Archive (`archive.org`), metadata via `services/search/v1/scrape` (10k items/page, cursor pagination).
- Queries: JaiGyan books (`collection:JaiGyan AND NOT identifier:in.gazette*`), digitallibraryindia outside JaiGyan, Hindu subject query outside JaiGyan, `language:san` outside JaiGyan.
- Excluded: `in.gazette*` (~846k government gazette issues inside JaiGyan) — out of scope periodicals.
- `items.jsonl`: one item per line in the source raw contract; full IA metadata in `metadata.raw`.
- `state.json`: per-leaf cursor state (resumable). `manifest.json`: counts + bytes.
- License: mixed per item (see `metadata.raw.rights` / `licenseurl`); metadata is public.
