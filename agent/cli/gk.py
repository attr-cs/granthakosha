#!/usr/bin/env python3
"""gk — command-line client for Granthakosha.

Examples:
  gk search "dreams"
  gk search-text "karma" --work bhagavad-gita
  gk work swapna-shastra
  gk text sd:doc_yoga/yogasuutra --limit 5
  gk topics --query dream
  gk lineage vyasa --depth 2
  gk random --topic dreams
  gk stats
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AGENT_DIR / "client"))

from granthakosha import Granthakosha, NotFound  # noqa: E402


def _title(w: dict) -> str:
    parts = []
    if w.get("title_en"):
        parts.append(w["title_en"])
    if w.get("title_translit") and w.get("title_translit") != w.get("title_en"):
        parts.append(w["title_translit"])
    if w.get("title_sa"):
        parts.append(w["title_sa"])
    return " / ".join(parts) if parts else (w.get("id") or "?")


def _work_line(w: dict) -> str:
    cat = w.get("category") or "unclassified"
    if w.get("subcategory"):
        cat += "/" + w["subcategory"]
    meta = []
    if w.get("status"):
        meta.append(w["status"])
    if w.get("editions") is not None:
        meta.append(f"{w['editions']} ed.")
    if w.get("passages") is not None:
        meta.append(f"{w['passages']} pass.")
    if w.get("author_id"):
        meta.append(f"by {w['author_id']}")
    return f"{w.get('id')} — {_title(w)} [{cat}] ({', '.join(meta)})"


def cmd_search(gk: Granthakosha, args) -> int:
    res = gk.search(args.query, type=args.type, category=args.category, limit=args.limit)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    total = sum(res["counts"].values())
    if not total:
        print(f"No results for {args.query!r}.")
        return 1
    print(f"Search: {args.query!r}  ({total} results)")
    for kind in ("works", "topics", "persons", "editions"):
        items = res["results"].get(kind) or []
        if not items:
            continue
        print(f"\n{kind} ({len(items)})")
        for it in items:
            if kind == "works":
                print("  " + _work_line(it))
            elif kind == "topics":
                sa = f" / {it['name_sa']}" if it.get("name_sa") else ""
                wc = f", {it['works_count']} works" if it.get("works_count") else ""
                print(f"  {it['id']} — {it.get('name')}{sa} [{it.get('type') or 'other'}]{wc}")
            elif kind == "persons":
                roles = f" ({', '.join(it.get('roles') or [])})" if it.get("roles") else ""
                print(f"  {it['id']} — {it.get('name')}{roles}")
            elif kind == "editions":
                url = f"  {it['source_url']}" if it.get("source_url") else ""
                print(f"  {it['id']} — {it.get('title')} [{it.get('source')}, {it.get('year') or 'n.d.'}, {it.get('language') or '?'}]{url}")
    return 0


def cmd_search_text(gk: Granthakosha, args) -> int:
    res = gk.search_text(args.query, work_id=args.work, edition_id=args.edition,
                         language=args.language, limit=args.limit)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    hits = res["hits"]
    if not hits:
        print(f"No passages match {args.query!r}.")
        return 1
    print(f"Passages: {args.query!r}  ({res['total_matched']} matched, showing {len(hits)}, index: {res['index']})")
    for i, h in enumerate(hits, 1):
        print(f"\n[{i}] {h.get('work_title') or h.get('work_id')} · {h.get('edition_title') or h.get('edition_id')} · {h.get('location') or '?'}")
        print("    " + (h.get("snippet") or "").replace("\n", " "))
        if h.get("source_url"):
            print("    " + h["source_url"])
    return 0


def cmd_work(gk: Granthakosha, args) -> int:
    d = gk.work(args.id, passages_limit=args.passages)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    w = d["work"]
    print(_title(w))
    print(f"id: {w['id']}  status: {w.get('status')}  category: {w.get('category')}/{w.get('subcategory') or '-'}")
    if w.get("author_id"):
        print(f"author: {w['author_id']}")
    if w.get("period_traditional"):
        print(f"period (traditional): {w['period_traditional']}")
    if w.get("period_scholarly"):
        print(f"period (scholarly): {w['period_scholarly']}")
    if w.get("description"):
        print(f"\n{w['description']}")
    if w.get("aliases"):
        print(f"\naliases: {', '.join(w['aliases'])}")
    topics = d.get("topics") or []
    if topics:
        print("\ntopics: " + ", ".join(f"{t.get('name') or t.get('id')} ({t.get('id')})" for t in topics))
    eds = d.get("editions") or []
    print(f"\neditions ({len(eds)})")
    for e in eds:
        flags = []
        if e.get("duplicate_of"):
            flags.append("duplicate of " + e["duplicate_of"])
        if e.get("quality") and e["quality"] != "unknown":
            flags.append("quality: " + e["quality"])
        print(f"  {e['id']} — {e.get('title')} [{e.get('source')}, {e.get('type')}, {e.get('year') or 'n.d.'}, {e.get('language') or '?'}]"
              + (" (" + "; ".join(flags) + ")" if flags else ""))
        if e.get("source_url"):
            print(f"      {e['source_url']}")
    versions = d.get("versions") or []
    if versions:
        print(f"\nversions ({len(versions)})")
        for v in versions:
            note = f": {v['notes']}" if v.get("notes") else ""
            print(f"  {v.get('seq')}. {v.get('event')} — {v.get('date_label') or '?'}{note}")
    lineage = d.get("lineage") or []
    if lineage:
        print(f"\nlineage ({len(lineage)})")
        for l in lineage:
            url = f"  {l['source_url']}" if l.get("source_url") else ""
            print(f"  {l.get('from_type')}:{l.get('from_id')} —{l.get('relation')}→ {l.get('to_type')}:{l.get('to_id')} [{l.get('confidence') or '?'}]{url}")
    persons = d.get("persons") or []
    if persons:
        print(f"\npersons ({len(persons)})")
        for p in persons:
            dates = f" ({p.get('dates')})" if p.get("dates") else ""
            print(f"  {p['id']} — {p.get('name')}{dates}")
    passages = d.get("passages") or []
    print(f"\npassages: {d.get('passages_total', len(passages))} total" + (f", showing {len(passages)}" if passages else ""))
    for p in passages:
        print(f"  [{p.get('location') or '?'}] {(p.get('text') or '').strip()[:220]}")
        if p.get("translation"):
            print(f"      {(p['translation'] or '').strip()[:220]}")
        if p.get("source_url"):
            print(f"      {p['source_url']}")
    return 0


def cmd_edition(gk: Granthakosha, args) -> int:
    d = gk.edition(args.id)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    e = d["edition"]
    print(f"{e.get('title')}  [{e['id']}]")
    for k in ("type", "author_id", "author_name", "editor", "publisher", "place", "year", "language", "script",
              "pages", "source", "quality", "quality_notes", "duplicate_of", "license", "rights", "file_size", "file_sha256"):
        if e.get(k) not in (None, ""):
            print(f"{k}: {e[k]}")
    for k in ("source_url", "download_url", "text_url"):
        if e.get(k):
            print(f"{k}: {e[k]}")
    if d.get("work"):
        print(f"work: {d['work']['id']} — {_title(d['work'])}")
    for l in d.get("lineage") or []:
        print(f"lineage: {l.get('from_type')}:{l.get('from_id')} —{l.get('relation')}→ {l.get('to_type')}:{l.get('to_id')} [{l.get('confidence') or '?'}]")
    if d.get("text_file"):
        print(f"text_file: {d['text_file'].get('status')} ({d['text_file'].get('pages')} pages)")
    if d.get("passages_count") is not None:
        print(f"passages: {d['passages_count']}")
    return 0


def cmd_person(gk: Granthakosha, args) -> int:
    p = gk.person(args.id)
    if args.json:
        print(json.dumps(p, ensure_ascii=False, indent=2))
        return 0
    print(f"{p.get('name')}  [{p['id']}]")
    for k in ("dates", "tradition", "roles", "aliases", "source_url"):
        if p.get(k):
            val = ", ".join(p[k]) if isinstance(p[k], list) else p[k]
            print(f"{k}: {val}")
    if p.get("bio"):
        print(f"\n{p['bio']}")
    if p.get("guru"):
        print("\nguru: " + ", ".join(f"{g['name']} ({g['id']})" for g in p["guru"]))
    if p.get("shishya"):
        print("shishya: " + ", ".join(f"{s['name']} ({s['id']})" for s in p["shishya"]))
    if p.get("works"):
        print(f"\nworks ({len(p['works'])})")
        for w in p["works"][:30]:
            print("  " + _work_line(w))
    if p.get("editions"):
        print(f"\neditions ({len(p['editions'])})")
        for e in p["editions"][:20]:
            print(f"  {e['id']} — {e.get('title')} [{e.get('source')}, {e.get('year') or 'n.d.'}]")
    if p.get("lineage"):
        print(f"\nlineage ({len(p['lineage'])})")
        for l in p["lineage"]:
            print(f"  {l.get('from_label')} —{l.get('relation')}→ {l.get('to_label')} [{l.get('confidence') or '?'}]")
    return 0


def cmd_text(gk: Granthakosha, args) -> int:
    limit = args.limit if args.limit and args.limit > 0 else None
    passages = gk.passages(edition_id=args.id, limit=limit)
    label = f"edition {args.id}"
    if not passages:
        passages = gk.passages(work_id=args.id, limit=limit)
        label = f"work {args.id}"
    if not passages:
        print(f"No passages found for {args.id!r}.", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(passages, ensure_ascii=False, indent=2))
        return 0
    print(f"{label}: {len(passages)} passage(s)" + (f" (limit {args.limit})" if limit else ""))
    for p in passages:
        print(f"\n--- {p.get('location') or '?'}  [{p.get('edition_id')}] ---")
        if p.get("text"):
            print(p["text"].strip())
        if p.get("translation"):
            print("\n" + p["translation"].strip())
        if p.get("source_url"):
            print(f"\n{p['source_url']}")
    return 0


def cmd_topics(gk: Granthakosha, args) -> int:
    topics = gk.topics(type=args.type, query=args.query)
    shown = topics[:args.limit] if args.limit else topics
    if args.json:
        print(json.dumps(shown, ensure_ascii=False, indent=2))
        return 0
    if not topics:
        print("No topics found.")
        return 1
    print(f"topics: {len(topics)}" + (f", showing {len(shown)}" if len(shown) < len(topics) else ""))
    for t in shown:
        sa = f" / {t['name_sa']}" if t.get("name_sa") else ""
        wc = f", {t['works_count']} works" if t.get("works_count") else ""
        print(f"  {t['id']} — {t.get('name')}{sa} [{t.get('type') or 'other'}]{wc}")
    return 0


def cmd_topic(gk: Granthakosha, args) -> int:
    d = gk.topic(args.id)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    t = d["topic"]
    sa = f" / {t['name_sa']}" if t.get("name_sa") else ""
    print(f"{t.get('name')}{sa}  [{t['id']}, {t.get('type') or 'other'}]")
    if t.get("aliases"):
        print("aliases: " + ", ".join(t["aliases"]))
    if t.get("description"):
        print(f"\n{t['description']}")
    if d.get("related"):
        print("\nrelated:")
        for r in d["related"]:
            print(f"  {r.get('relation')} ({r.get('direction')}) → {r.get('name') or r.get('id')} [{r.get('id')}]")
    works = d.get("works") or []
    print(f"\nworks ({len(works)})")
    for w in works:
        count = f" ({w.get('count')} mentions)" if w.get("count") else ""
        print(f"  {w['id']} — {_title(w)} [{w.get('category') or 'unclassified'}]{count}")
    if not works:
        print("  (no work-topic assignments in this dataset yet)")
    return 0


def cmd_lineage(gk: Granthakosha, args) -> int:
    d = gk.lineage(entity_id=args.id, type=args.type, relation=args.relation, depth=args.depth, limit=args.limit)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    if args.id:
        print(f"lineage around {d.get('type')}:{d.get('id')}  ({len(d.get('edges') or [])} edges, depth {args.depth})")
        for l in d.get("edges") or []:
            print(f"  {l.get('from_label')} ({l.get('from_type')}:{l.get('from_id')}) —{l.get('relation')}→ {l.get('to_label')} ({l.get('to_type')}:{l.get('to_id')}) [{l.get('confidence') or '?'}]")
            if l.get("evidence_quote"):
                print(f"      evidence: {l['evidence_quote']}")
            if l.get("source_url"):
                print(f"      {l['source_url']}")
    else:
        counts = d.get("counts_by_relation") or {}
        print("lineage edges by relation: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])))
        print(f"showing {len(d.get('edges') or [])} of {d.get('total', 0)}")
        for l in d.get("edges") or []:
            print(f"  {l.get('from_label')} —{l.get('relation')}→ {l.get('to_label')} [{l.get('confidence') or '?'}]")
    return 0


def cmd_random(gk: Granthakosha, args) -> int:
    p = gk.random_passage(work_id=args.work, edition_id=args.edition, topic=args.topic,
                          language=args.language, seed=args.seed, max_chars=args.max_chars)
    if args.json:
        print(json.dumps(p, ensure_ascii=False, indent=2))
        return 0
    w = p.get("work") or {}
    e = p.get("edition") or {}
    print(f"{w.get('title_en') or w.get('title_translit') or p.get('work_id')} · {e.get('title') or p.get('edition_id')} · {p.get('location') or '?'}")
    if p.get("text"):
        print("\n" + p["text"].strip())
    if p.get("translation"):
        print("\n" + p["translation"].strip())
    if p.get("source_url"):
        print(f"\n{p['source_url']}")
    return 0


def cmd_categories(gk: Granthakosha, args) -> int:
    d = gk.list_category(category=args.category, subcategory=args.subcategory, limit=args.limit, offset=args.offset)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    if not args.category:
        print(f"categories ({d.get('total_works')} works)")
        for c in d.get("categories") or []:
            print(f"  {c['id']} — {c['name']}: {c['works']} works")
            for s in c.get("subcategories") or []:
                print(f"      {s['id']}: {s['works']}")
    else:
        sub = f"/{d['subcategory']}" if d.get("subcategory") else ""
        print(f"{d['category']}{sub}: {d['total']} works (showing {len(d.get('works') or [])})")
        for w in d.get("works") or []:
            print("  " + _work_line(w))
    return 0


def cmd_stats(gk: Granthakosha, args) -> int:
    s = gk.stats()
    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return 0
    print(f"generated_at: {s.get('generated_at')}")
    if s.get("fixture"):
        print("dataset: FIXTURE (sample data)")
    scope = s.get("export_scope") or {}
    if scope:
        print("export scope: " + ", ".join(f"{k}={v}" for k, v in scope.items() if isinstance(v, (int, float))))
    db = s.get("db") or {}
    if db:
        print("catalog db: " + ", ".join(f"{k}={v}" for k, v in db.items() if isinstance(v, (int, float))))
    return 0


def cmd_serve(gk: Granthakosha, args) -> int:
    spec = importlib.util.spec_from_file_location("gk_serve", AGENT_DIR / "api" / "serve.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    argv = ["--port", str(args.port), "--host", args.host]
    if args.dir:
        argv += ["--dir", args.dir]
    return mod.main(argv)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--api", default=None, help="API directory or base URL (default: env GRANTHAKOSHA_API, agent/api/v1, agent/fixtures)")
    common.add_argument("--json", action="store_true", help="Print raw JSON")

    p = argparse.ArgumentParser(prog="gk", description="Granthakosha CLI — search and read the catalog of Hindu and Vedic texts.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("search", parents=[common], help="Search works, topics, persons, editions")
    sp.add_argument("query")
    sp.add_argument("--type", choices=["all", "works", "topics", "persons", "editions"], default="all")
    sp.add_argument("--category")
    sp.add_argument("--limit", type=int, default=10)
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("search-text", parents=[common], help="Full-text search inside passages")
    sp.add_argument("query")
    sp.add_argument("--work")
    sp.add_argument("--edition")
    sp.add_argument("--language")
    sp.add_argument("--limit", type=int, default=10)
    sp.set_defaults(func=cmd_search_text)

    sp = sub.add_parser("work", parents=[common], help="Show one work with editions, versions, lineage, topics, passages")
    sp.add_argument("id")
    sp.add_argument("--passages", type=int, default=3)
    sp.set_defaults(func=cmd_work)

    sp = sub.add_parser("edition", parents=[common], help="Show one edition with provenance")
    sp.add_argument("id")
    sp.set_defaults(func=cmd_edition)

    sp = sub.add_parser("person", parents=[common], help="Show one person with works and lineage")
    sp.add_argument("id")
    sp.set_defaults(func=cmd_person)

    sp = sub.add_parser("text", parents=[common], help="Print passages of an edition (or a work id)")
    sp.add_argument("id")
    sp.add_argument("--limit", type=int, default=20, help="Max passages (0 = all)")
    sp.set_defaults(func=cmd_text)

    sp = sub.add_parser("topics", parents=[common], help="List or search topics")
    sp.add_argument("--type")
    sp.add_argument("--query")
    sp.add_argument("--limit", type=int, default=50)
    sp.set_defaults(func=cmd_topics)

    sp = sub.add_parser("topic", parents=[common], help="Show one topic with related topics and tagged works")
    sp.add_argument("id")
    sp.set_defaults(func=cmd_topic)

    sp = sub.add_parser("lineage", parents=[common], help="Show lineage edges around an entity, or list edges")
    sp.add_argument("id", nargs="?")
    sp.add_argument("--type", choices=["auto", "person", "work"], default="auto")
    sp.add_argument("--relation")
    sp.add_argument("--depth", type=int, default=1)
    sp.add_argument("--limit", type=int, default=100)
    sp.set_defaults(func=cmd_lineage)

    sp = sub.add_parser("random", parents=[common], help="Show a random passage")
    sp.add_argument("--work")
    sp.add_argument("--edition")
    sp.add_argument("--topic")
    sp.add_argument("--language")
    sp.add_argument("--seed", type=int)
    sp.add_argument("--max-chars", type=int, default=1200)
    sp.set_defaults(func=cmd_random)

    sp = sub.add_parser("categories", parents=[common], help="Browse the taxonomy or a category's works")
    sp.add_argument("category", nargs="?")
    sp.add_argument("--subcategory")
    sp.add_argument("--limit", type=int, default=50)
    sp.add_argument("--offset", type=int, default=0)
    sp.set_defaults(func=cmd_categories)

    sp = sub.add_parser("stats", parents=[common], help="Show catalog statistics")
    sp.set_defaults(func=cmd_stats)

    sp = sub.add_parser("serve", parents=[common], help="Serve the static API locally with CORS")
    sp.add_argument("--port", type=int, default=8787)
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--dir")
    sp.set_defaults(func=cmd_serve)

    return p


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "serve":
        return cmd_serve(None, args)
    try:
        gk = Granthakosha(args.api)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        return args.func(gk, args)
    except NotFound as exc:
        print(f"not found: {exc}", file=sys.stderr)
        for s in exc.suggestions:
            label = s.get("title") or s.get("name") or s.get("label") or ""
            print(f"  did you mean: {s.get('id')} — {label}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
