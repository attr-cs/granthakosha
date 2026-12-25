#!/usr/bin/env python3
"""Build the static Granthakosha JSON API (v1).

Reads the catalog export contract (catalog/export/), the local SQLite catalog
(catalog/granthakosha.db), or the bundled fixture (agent/fixtures/) and writes a
versioned static JSON API to agent/api/v1/ (or --out).

Usage:
  python agent/api/build_api.py                      # auto: export -> db -> fixtures
  python agent/api/build_api.py --source export
  python agent/api/build_api.py --source db --out agent/api/v1-full
  python agent/api/build_api.py --source fixtures --out agent/api/v1-fixtures
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ROOT = AGENT_DIR.parent
DEFAULT_EXPORT = ROOT / "catalog" / "export"
DEFAULT_DB = ROOT / "catalog" / "granthakosha.db"
DEFAULT_FIXTURES = AGENT_DIR / "fixtures"
DEFAULT_OUT = AGENT_DIR / "api" / "v1"
API_VERSION = "v1"

TAXONOMY = [
    ("veda", "Veda"),
    ("vedanga", "Vedanga"),
    ("upanishad", "Upanishad"),
    ("itihasa", "Itihasa"),
    ("purana", "Purana"),
    ("smriti", "Smriti"),
    ("darshana", "Darshana"),
    ("tantra-agama", "Tantra & Agama"),
    ("stotra", "Stotra"),
    ("kavya", "Kavya"),
    ("bhashya", "Bhashya"),
    ("bhakti", "Bhakti"),
    ("modern-study", "Modern Study"),
    ("other", "Other"),
    ("unclassified", "Unclassified"),
]

SUBCATEGORY_LABELS = {
    "rigveda": "Rigveda", "yajurveda": "Yajurveda", "samaveda": "Samaveda", "atharvaveda": "Atharvaveda",
    "samhita": "Samhita", "brahmana": "Brahmana", "aranyaka": "Aranyaka", "upanishad": "Upanishad",
    "shiksha": "Shiksha", "kalpa": "Kalpa", "vyakarana": "Vyakarana", "nirukta": "Nirukta",
    "chandas": "Chandas", "jyotisha": "Jyotisha",
    "ramayana": "Ramayana", "mahabharata": "Mahabharata", "harivamsha": "Harivamsha",
    "mahapurana": "Mahapurana", "upapurana": "Upapurana", "sthala": "Sthala Purana",
    "dharmashastra": "Dharmashastra", "grihya": "Grihya", "shrauta": "Shrauta",
    "nyaya": "Nyaya", "vaisheshika": "Vaisheshika", "samkhya": "Samkhya", "yoga": "Yoga",
    "mimamsa": "Mimamsa", "vedanta": "Vedanta",
    "shaiva": "Shaiva", "shakta": "Shakta", "vaishnava": "Vaishnava", "kaula": "Kaula",
    "kashmir-shaivism": "Kashmir Shaivism",
    "principal": "Principal Upanishads", "samanya-vedanta": "Samanya Vedanta", "sannyasa": "Sannyasa",
    "brahma-sutra": "Brahma Sutra", "bhagavad-gita": "Bhagavad Gita", "esoteric": "Esoteric",
}

UNSAFE_FILENAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_json_field(value, default):
    if value is None or value == "":
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        parsed = json.loads(value)
        return default if parsed is None else parsed
    except Exception:
        return default


def norm_work(w: dict) -> dict:
    d = dict(w)
    d["aliases"] = parse_json_field(d.get("aliases"), [])
    d["tradition"] = parse_json_field(d.get("tradition"), [])
    return d


def norm_person(p: dict) -> dict:
    d = dict(p)
    for key in ("aliases", "roles", "guru_ids", "shishya_ids"):
        d[key] = parse_json_field(d.get(key), [])
    return d


def norm_topic(t: dict) -> dict:
    d = dict(t)
    d["aliases"] = parse_json_field(d.get("aliases"), [])
    return d


def norm_edition(e: dict) -> dict:
    d = dict(e)
    d.pop("metadata_json", None)
    return d


def safe_name(value: str) -> str:
    return UNSAFE_FILENAME.sub("_", str(value))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(path)


def aggregate_work_topics(topics_raw: dict) -> list[dict]:
    agg: dict[tuple[str, str], dict] = {}

    def add(wid, tid, count=1, method=None, confidence=None):
        if not wid or not tid:
            return
        key = (str(wid), str(tid))
        cur = agg.get(key)
        if cur is None:
            agg[key] = {"work_id": key[0], "topic_id": key[1], "count": int(count or 1),
                        "method": method, "confidence": confidence}
        else:
            cur["count"] += int(count or 1)
            if method and not cur.get("method"):
                cur["method"] = method
            if confidence and not cur.get("confidence"):
                cur["confidence"] = confidence

    wt = topics_raw.get("work_topics")
    if isinstance(wt, list):
        for r in wt:
            if isinstance(r, dict):
                add(r.get("work_id"), r.get("topic_id"), r.get("count", 1), r.get("method"), r.get("confidence"))
    elif isinstance(wt, dict):
        for wid, lst in wt.items():
            if isinstance(lst, list):
                for r in lst:
                    if isinstance(r, dict):
                        add(wid, r.get("topic_id") or r.get("id"), r.get("count", 1), r.get("method"), r.get("confidence"))
                    elif isinstance(r, str):
                        add(wid, r)
    for r in topics_raw.get("topic_mentions", []) or []:
        if isinstance(r, dict):
            add(r.get("work_id"), r.get("topic_id"), r.get("count", 1), r.get("method"), r.get("confidence"))
    return sorted(agg.values(), key=lambda x: (x["work_id"], -x["count"], x["topic_id"]))


def load_export(export_dir: Path, source: str) -> dict:
    export_dir = Path(export_dir)

    def rj(name):
        return json.loads((export_dir / name).read_text(encoding="utf-8"))

    works = [norm_work(w) for w in rj("works.json")]
    editions = [norm_edition(e) for e in rj("editions.json")]
    persons = [norm_person(p) for p in rj("persons.json")]
    lineage = rj("lineage.json")
    versions = rj("versions.json")
    topics_raw = rj("topics.json")
    if isinstance(topics_raw, list):
        topics_raw = {"topics": topics_raw, "topic_edges": [], "topic_mentions": []}
    topics = [norm_topic(t) for t in topics_raw.get("topics", [])]
    topic_edges = topics_raw.get("topic_edges", [])
    stats = rj("stats.json") if (export_dir / "stats.json").exists() else {}
    work_topics = aggregate_work_topics(topics_raw)

    details: dict[str, dict] = {}
    wdir = export_dir / "works"
    if wdir.is_dir():
        for path in wdir.glob("*.json"):
            try:
                detail = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            wid = (detail.get("work") or {}).get("id") or path.stem
            details[wid] = detail

    return {
        "source": source,
        "fixture": bool(stats.get("fixture")) or source == "fixtures",
        "generated_at": stats.get("generated_at") or now_iso(),
        "works": works,
        "editions": editions,
        "persons": persons,
        "lineage": lineage,
        "versions": versions,
        "topics": topics,
        "topic_edges": topic_edges,
        "work_topics": work_topics,
        "mention_counts": topics_raw.get("mention_counts", {}) or {},
        "stats": stats,
        "details": details,
        "passages": None,
        "passages_path": export_dir / "passages.jsonl",
    }


def load_db(db_path: Path) -> dict:
    db_path = Path(db_path)
    con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=15.0)
    con.row_factory = sqlite3.Row

    def rows(sql, args=()):
        return [dict(r) for r in con.execute(sql, args)]

    works = [norm_work(r) for r in rows("SELECT * FROM works ORDER BY id")]
    editions = [norm_edition(r) for r in rows("SELECT * FROM editions ORDER BY id")]
    persons = [norm_person(r) for r in rows("SELECT * FROM persons ORDER BY id")]
    lineage = rows("SELECT * FROM lineage_edges ORDER BY id")
    versions = rows("SELECT * FROM versions ORDER BY work_id, seq, id")
    topics = [norm_topic(r) for r in rows("SELECT * FROM topics ORDER BY id")]
    topic_edges = rows("SELECT * FROM topic_edges ORDER BY id")
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    wt_rows = []
    if "work_topics" in tables:
        wt_rows = rows("SELECT work_id, topic_id, count, method, confidence FROM work_topics")
    agg: dict[tuple[str, str], dict] = {}
    if "topic_mentions" in tables:
        for r in con.execute(
            "SELECT work_id, topic_id, SUM(count) c, MAX(method) m, MAX(confidence) cf "
            "FROM topic_mentions WHERE work_id IS NOT NULL GROUP BY work_id, topic_id"
        ):
            agg[(r["work_id"], r["topic_id"])] = {
                "work_id": r["work_id"], "topic_id": r["topic_id"], "count": r["c"] or 1,
                "method": r["m"], "confidence": r["cf"],
            }
    for r in wt_rows:
        key = (r["work_id"], r["topic_id"])
        if key in agg:
            agg[key]["count"] = max(agg[key]["count"], r.get("count") or 1)
            agg[key]["method"] = r.get("method") or agg[key]["method"]
            agg[key]["confidence"] = r.get("confidence") or agg[key]["confidence"]
        else:
            agg[key] = {"work_id": r["work_id"], "topic_id": r["topic_id"], "count": r.get("count") or 1,
                        "method": r.get("method"), "confidence": r.get("confidence")}
    work_topics = sorted(agg.values(), key=lambda x: (x["work_id"], -x["count"], x["topic_id"]))

    passages = rows(
        "SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url "
        "FROM passages ORDER BY rowid"
    )

    ed_by_work: dict[str, list] = defaultdict(list)
    ver_by_work: dict[str, list] = defaultdict(list)
    lin_by_work: dict[str, list] = defaultdict(list)
    pass_by_work: dict[str, list] = defaultdict(list)
    pass_total: Counter = Counter()
    for e in editions:
        if e.get("work_id"):
            ed_by_work[e["work_id"]].append(e)
    for v in versions:
        if v.get("work_id"):
            ver_by_work[v["work_id"]].append(v)
    for l in lineage:
        if l.get("from_type") == "work":
            lin_by_work[l["from_id"]].append(l)
        if l.get("to_type") == "work":
            lin_by_work[l["to_id"]].append(l)
    for p in passages:
        wid = p.get("work_id")
        if wid:
            pass_total[wid] += 1
            if len(pass_by_work[wid]) < 200:
                pass_by_work[wid].append(p)

    person_by_id = {p["id"]: p for p in persons}
    details: dict[str, dict] = {}
    for w in works:
        wid = w["id"]
        eds = ed_by_work.get(wid, [])
        lin = lin_by_work.get(wid, [])
        pids = set()
        if w.get("author_id"):
            pids.add(w["author_id"])
        for e in eds:
            if e.get("author_id"):
                pids.add(e["author_id"])
        for l in lin:
            if l.get("from_type") == "person":
                pids.add(l["from_id"])
            if l.get("to_type") == "person":
                pids.add(l["to_id"])
        details[wid] = {
            "work": w,
            "editions": eds,
            "versions": ver_by_work.get(wid, []),
            "lineage": lin,
            "persons": [person_by_id[p] for p in pids if p in person_by_id],
            "passages": pass_by_work.get(wid, []),
            "passages_total": pass_total.get(wid, 0),
        }

    def count(sql):
        return con.execute(sql).fetchone()[0]

    db_stats = {
        "works": count("SELECT COUNT(*) FROM works"),
        "works_canonical": count("SELECT COUNT(*) FROM works WHERE status='canonical'"),
        "works_provisional": count("SELECT COUNT(*) FROM works WHERE status='provisional'"),
        "editions": count("SELECT COUNT(*) FROM editions"),
        "editions_linked": count("SELECT COUNT(*) FROM editions WHERE work_id IS NOT NULL"),
        "editions_duplicates": count("SELECT COUNT(*) FROM editions WHERE duplicate_of IS NOT NULL"),
        "persons": count("SELECT COUNT(*) FROM persons"),
        "lineage_edges": count("SELECT COUNT(*) FROM lineage_edges"),
        "versions": count("SELECT COUNT(*) FROM versions"),
        "passages": count("SELECT COUNT(*) FROM passages"),
        "topics": count("SELECT COUNT(*) FROM topics"),
        "topic_edges": count("SELECT COUNT(*) FROM topic_edges"),
        "topic_mentions": count("SELECT COUNT(*) FROM topic_mentions") if "topic_mentions" in tables else 0,
        "sources": count("SELECT COUNT(*) FROM sources"),
        "quality": {r[0]: r[1] for r in con.execute("SELECT quality, COUNT(*) FROM editions GROUP BY quality")},
        "categories": {r[0]: r[1] for r in con.execute("SELECT category, COUNT(*) FROM works GROUP BY category")},
        "sources_items": {r[0]: r[1] for r in con.execute("SELECT source, COUNT(*) FROM editions GROUP BY source")},
    }
    stats = {
        "generated_at": now_iso(),
        "export_scope": {
            "works": len(works), "editions": len(editions), "persons": len(persons),
            "lineage_edges": len(lineage), "versions": len(versions), "passages": len(passages),
            "topics": len(topics), "topic_edges": len(topic_edges), "topic_mentions": len(work_topics),
            "note": "Built directly from catalog/granthakosha.db (complete catalog).",
        },
        "db": db_stats,
        "sources": rows("SELECT * FROM sources ORDER BY id"),
    }
    con.close()

    return {
        "source": "db",
        "fixture": False,
        "generated_at": stats["generated_at"],
        "works": works,
        "editions": editions,
        "persons": persons,
        "lineage": lineage,
        "versions": versions,
        "topics": topics,
        "topic_edges": topic_edges,
        "work_topics": work_topics,
        "mention_counts": {},
        "stats": stats,
        "details": details,
        "passages": passages,
        "passages_path": None,
    }


def resolve_source(args) -> str:
    if args.source != "auto":
        return args.source
    exp = Path(args.export)
    if (exp / "works.json").exists() and (exp / "works.json").stat().st_size > 2:
        return "export"
    if Path(args.db).exists():
        return "db"
    if (Path(args.fixtures) / "works.json").exists():
        return "fixtures"
    raise SystemExit(
        "No data source found: catalog/export/works.json is missing, "
        "catalog/granthakosha.db is missing, and agent/fixtures/works.json is missing."
    )


def build_categories(works: list[dict]) -> dict:
    by_cat: dict[str, Counter] = defaultdict(Counter)
    for w in works:
        cat = w.get("category") or "unclassified"
        sub = w.get("subcategory") or ""
        by_cat[cat][sub] += 1
    known = {cid for cid, _ in TAXONOMY}
    order = list(TAXONOMY) + [(cid, cid.replace("-", " ").title()) for cid in sorted(by_cat) if cid not in known]
    out = []
    for cid, label in order:
        subs = by_cat.get(cid, Counter())
        sub_list = [
            {"id": sid, "name": SUBCATEGORY_LABELS.get(sid, sid.replace("-", " ").title()), "works": n}
            for sid, n in sorted(subs.items(), key=lambda kv: (-kv[1], kv[0])) if sid
        ]
        out.append({"id": cid, "name": label, "works": sum(subs.values()), "subcategories": sub_list})
    return {"generated_at": now_iso(), "total_works": len(works), "categories": out}


def write_api(ds: dict, out_dir: Path, quiet: bool = False) -> dict:
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("works", "topics"):
        target = out_dir / sub
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)

    works = sorted(ds["works"], key=lambda w: w["id"])
    editions = sorted(ds["editions"], key=lambda e: e["id"])
    persons = sorted(ds["persons"], key=lambda p: p["id"])
    lineage = sorted(ds["lineage"], key=lambda l: str(l.get("id", "")))
    versions = sorted(ds["versions"], key=lambda v: (str(v.get("work_id", "")), v.get("seq") or 0, str(v.get("id", ""))))
    topics = sorted(ds["topics"], key=lambda t: t["id"])
    topic_edges = sorted(ds["topic_edges"], key=lambda e: str(e.get("id", "")))
    work_topics = ds["work_topics"]

    work_by_id = {w["id"]: w for w in works}
    person_by_id = {p["id"]: p for p in persons}
    topic_by_id = {t["id"]: t for t in topics}
    edition_by_id = {e["id"]: e for e in editions}

    # safe file names for work ids
    work_files: dict[str, str] = {}
    used: set[str] = set()
    for w in works:
        wid = w["id"]
        fname = safe_name(wid)
        if fname != wid or fname in used:
            fname = f"{safe_name(wid)[:60]}-{hashlib.sha1(wid.encode('utf-8')).hexdigest()[:8]}"
        used.add(fname)
        work_files[wid] = fname

    work_topics_by_work: dict[str, list] = defaultdict(list)
    work_topics_by_topic: dict[str, list] = defaultdict(list)
    for r in work_topics:
        work_topics_by_work[r["work_id"]].append(r)
        work_topics_by_topic[r["topic_id"]].append(r)

    mention_counts: dict[str, dict] = {}
    for tid, rows in work_topics_by_topic.items():
        mention_counts[tid] = {"count": sum(int(r.get("count") or 1) for r in rows),
                               "works": len({r["work_id"] for r in rows})}
    if not mention_counts and ds.get("mention_counts"):
        mention_counts = ds["mention_counts"]

    # ---------- per-work detail ----------
    details_out: dict[str, dict] = {}
    works_index = []
    for w in works:
        wid = w["id"]
        raw = ds["details"].get(wid) or {}
        eds = [norm_edition(e) for e in raw.get("editions", [])]
        vers = raw.get("versions", []) or []
        lin = raw.get("lineage", []) or []
        pers = [norm_person(p) for p in raw.get("persons", [])]
        passages = raw.get("passages", []) or []
        passages_total = raw.get("passages_total", len(passages))
        raw_topics = raw.get("topics", []) or []

        wt = work_topics_by_work.get(wid, [])
        topics_out = []
        if wt:
            for r in wt:
                t = topic_by_id.get(r["topic_id"])
                if not t:
                    continue
                topics_out.append({
                    "id": t["id"], "name": t.get("name"), "name_sa": t.get("name_sa"),
                    "type": t.get("type"), "count": r.get("count", 1),
                    "method": r.get("method"), "confidence": r.get("confidence"),
                })
        else:
            for r in raw_topics:
                if not isinstance(r, dict):
                    continue
                tid = r.get("topic_id") or r.get("id")
                t = topic_by_id.get(tid)
                if not t:
                    continue
                topics_out.append({
                    "id": t["id"], "name": t.get("name"), "name_sa": t.get("name_sa"),
                    "type": t.get("type"), "count": r.get("count", 1),
                    "method": r.get("method"), "confidence": r.get("confidence"),
                })

        fname = work_files[wid]
        detail = {
            "work": w,
            "editions": eds,
            "versions": vers,
            "lineage": lin,
            "persons": pers,
            "passages": passages,
            "passages_total": passages_total,
            "topics": topics_out,
            "counts": {
                "editions": len([e for e in eds if not e.get("duplicate_of")]),
                "editions_total": len(eds),
                "versions": len(vers),
                "lineage": len(lin),
                "passages_total": passages_total,
            },
            "api_path": f"works/{fname}.json",
        }
        details_out[wid] = detail
        write_json(out_dir / "works" / f"{fname}.json", detail)
        entry = {
            "id": wid,
            "title_sa": w.get("title_sa"),
            "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"),
            "category": w.get("category"),
            "subcategory": w.get("subcategory"),
            "author_id": w.get("author_id"),
            "status": w.get("status"),
            "editions": detail["counts"]["editions"],
            "passages": passages_total,
            "topics": [t["id"] for t in topics_out],
            "api_path": f"works/{fname}.json",
        }
        if fname != wid:
            entry["file"] = fname
        works_index.append(entry)

    # ---------- editions ----------
    editions_index = []
    for e in editions:
        author_name = e.get("author_name")
        if not author_name and e.get("author_id"):
            p = person_by_id.get(e["author_id"])
            author_name = p.get("name") if p else None
        editions_index.append({
            "id": e["id"], "work_id": e.get("work_id"), "title": e.get("title"),
            "type": e.get("type"), "author_id": e.get("author_id"), "author_name": author_name,
            "year": e.get("year"), "language": e.get("language"), "source": e.get("source"),
            "pages": e.get("pages"), "quality": e.get("quality"), "duplicate_of": e.get("duplicate_of"),
        })

    # ---------- topics ----------
    topics_out = []
    for t in topics:
        tid = t["id"]
        related = []
        for e in topic_edges:
            if e.get("from_topic_id") == tid:
                other = topic_by_id.get(e.get("to_topic_id"))
                related.append({
                    "id": e.get("to_topic_id"), "name": other.get("name") if other else None,
                    "relation": e.get("relation"), "direction": "out", "confidence": e.get("confidence"),
                })
            elif e.get("to_topic_id") == tid:
                other = topic_by_id.get(e.get("from_topic_id"))
                related.append({
                    "id": e.get("from_topic_id"), "name": other.get("name") if other else None,
                    "relation": e.get("relation"), "direction": "in", "confidence": e.get("confidence"),
                })
        tagged = []
        for r in work_topics_by_topic.get(tid, []):
            w = work_by_id.get(r["work_id"])
            if not w:
                continue
            tagged.append({
                "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
                "title_en": w.get("title_en"), "category": w.get("category"),
                "count": r.get("count", 1), "method": r.get("method"), "confidence": r.get("confidence"),
                "api_path": f"works/{work_files[w['id']]}.json",
            })
        tagged.sort(key=lambda x: (-int(x.get("count") or 1), x["id"]))
        mc = mention_counts.get(tid, {})
        detail = {
            "topic": t,
            "related": related,
            "works": tagged,
            "mention_count": mc.get("count", 0),
            "works_count": mc.get("works", len(tagged)),
            "api_path": f"topics/{safe_name(tid)}.json",
        }
        write_json(out_dir / "topics" / f"{safe_name(tid)}.json", detail)
        topics_out.append({**t, "works_count": detail["works_count"], "mention_count": detail["mention_count"]})

    write_json(out_dir / "topics.json", {
        "generated_at": ds.get("generated_at") or now_iso(),
        "topics": topics_out,
        "topic_edges": topic_edges,
        "work_topics": work_topics,
        "mention_counts": mention_counts,
    })

    # ---------- lineage ----------
    lineage_index = [{
        "id": l.get("id"), "from_type": l.get("from_type"), "from_id": l.get("from_id"),
        "to_type": l.get("to_type"), "to_id": l.get("to_id"), "relation": l.get("relation"),
        "confidence": l.get("confidence"),
    } for l in lineage]

    # ---------- search index ----------
    search_index = {
        "generated_at": ds.get("generated_at") or now_iso(),
        "works": [{
            "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "aliases": w.get("aliases", []),
            "category": w.get("category"), "subcategory": w.get("subcategory"),
            "author_id": w.get("author_id"), "status": w.get("status"),
            "description": w.get("description"), "api_path": f"works/{work_files[w['id']]}.json",
        } for w in works],
        "topics": [{
            "id": t["id"], "name": t.get("name"), "name_sa": t.get("name_sa"),
            "aliases": t.get("aliases", []), "type": t.get("type"),
            "description": t.get("description"), "api_path": f"topics/{safe_name(t['id'])}.json",
        } for t in topics],
        "persons": [{
            "id": p["id"], "name": p.get("name"), "aliases": p.get("aliases", []),
            "roles": p.get("roles", []), "api_path": "persons.json",
        } for p in persons],
        "editions": [{
            "id": e["id"], "work_id": e.get("work_id"), "title": e.get("title"),
            "author_name": e.get("author_name"), "year": e.get("year"), "source": e.get("source"),
            "language": e.get("language"), "type": e.get("type"), "source_url": e.get("source_url"),
            "api_path": "editions.json",
        } for e in editions],
    }

    # ---------- passages ----------
    passages_count = 0
    passages_out = out_dir / "passages.jsonl"
    if ds.get("passages") is not None:
        with passages_out.open("w", encoding="utf-8", newline="\n") as f:
            for p in ds["passages"]:
                f.write(json.dumps(p, ensure_ascii=False, separators=(",", ":")) + "\n")
                passages_count += 1
    elif ds.get("passages_path") and Path(ds["passages_path"]).exists():
        with Path(ds["passages_path"]).open("r", encoding="utf-8") as src, \
                passages_out.open("w", encoding="utf-8", newline="\n") as dst:
            for line in src:
                if line.strip():
                    dst.write(line if line.endswith("\n") else line + "\n")
                    passages_count += 1
    else:
        passages_out.write_text("", encoding="utf-8")

    # ---------- top-level files ----------
    write_json(out_dir / "works.json", works)
    write_json(out_dir / "works-index.json", works_index)
    write_json(out_dir / "editions.json", editions)
    write_json(out_dir / "editions-index.json", editions_index)
    write_json(out_dir / "persons.json", persons)
    write_json(out_dir / "lineage.json", lineage)
    write_json(out_dir / "lineage-index.json", lineage_index)
    write_json(out_dir / "versions.json", versions)
    write_json(out_dir / "search-index.json", search_index)
    categories = build_categories(works)
    write_json(out_dir / "categories.json", categories)

    stats = ds.get("stats") or {}
    if not stats:
        stats = {
            "generated_at": ds.get("generated_at") or now_iso(),
            "export_scope": {
                "works": len(works), "editions": len(editions), "persons": len(persons),
                "lineage_edges": len(lineage), "versions": len(versions), "passages": passages_count,
                "topics": len(topics), "topic_edges": len(topic_edges), "work_topics": len(work_topics),
            },
        }
    if ds.get("fixture"):
        stats = {**stats, "fixture": True}
    write_json(out_dir / "stats.json", stats)

    counts = {
        "works": len(works),
        "works_canonical": sum(1 for w in works if w.get("status") == "canonical"),
        "editions": len(editions),
        "persons": len(persons),
        "lineage_edges": len(lineage),
        "versions": len(versions),
        "topics": len(topics),
        "topic_edges": len(topic_edges),
        "work_topics": len(work_topics),
        "passages": passages_count,
    }
    index = {
        "api_version": API_VERSION,
        "name": "Granthakosha API",
        "description": "Static JSON API for the Granthakosha catalog of Hindu and Vedic texts.",
        "generated_at": ds.get("generated_at") or now_iso(),
        "source": ds.get("source"),
        "fixture": bool(ds.get("fixture")),
        "counts": counts,
        "endpoints": {
            "index": "index.json",
            "stats": "stats.json",
            "works": "works.json",
            "works_index": "works-index.json",
            "work_detail": "works/{work_id}.json",
            "editions": "editions.json",
            "editions_index": "editions-index.json",
            "persons": "persons.json",
            "topics": "topics.json",
            "topic_detail": "topics/{topic_id}.json",
            "lineage": "lineage.json",
            "lineage_index": "lineage-index.json",
            "versions": "versions.json",
            "search_index": "search-index.json",
            "passages": "passages.jsonl",
            "categories": "categories.json",
        },
        "cors": "Access-Control-Allow-Origin: *",
        "citation": "Granthakosha API v1 (https://github.com/attr-cs/granthakosha). Cite the work/edition id and source_url of each record.",
    }
    write_json(out_dir / "index.json", index)

    total_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    summary = {"out": str(out_dir), "source": ds.get("source"), "fixture": bool(ds.get("fixture")),
               "counts": counts, "bytes": total_bytes, "seconds": round(time.time() - t0, 1)}
    if not quiet:
        print(json.dumps(summary, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the static Granthakosha JSON API (v1).")
    ap.add_argument("--source", choices=["auto", "export", "db", "fixtures"], default="auto")
    ap.add_argument("--export", default=str(DEFAULT_EXPORT), help="catalog/export directory")
    ap.add_argument("--db", default=str(DEFAULT_DB), help="catalog/granthakosha.db path")
    ap.add_argument("--fixtures", default=str(DEFAULT_FIXTURES), help="agent/fixtures directory")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output directory (default agent/api/v1)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    source = resolve_source(args)
    if source == "export":
        ds = load_export(Path(args.export), "export")
    elif source == "db":
        ds = load_db(Path(args.db))
    else:
        ds = load_export(Path(args.fixtures), "fixtures")
    write_api(ds, Path(args.out), quiet=args.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
