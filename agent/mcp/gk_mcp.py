#!/usr/bin/env python3
"""Granthakosha MCP server (stdio, JSON-RPC 2.0, standard library only).

Backends:
  db        full local catalog (catalog/granthakosha.db, SQLite + FTS5 when indexed)
  api       static JSON API directory or HTTP base URL (agent/api/v1)
  fixtures  bundled sample fixture (agent/fixtures)

Usage:
  python agent/mcp/gk_mcp.py                    # auto: db -> api/v1 -> fixtures
  python agent/mcp/gk_mcp.py --backend api --api https://attr-cs.github.io/granthakosha/api/v1
  python agent/mcp/gk_mcp.py --backend fixtures
"""
from __future__ import annotations

import argparse
import heapq
import json
import random
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ROOT = AGENT_DIR.parent
sys.path.insert(0, str(AGENT_DIR / "client"))
sys.path.insert(0, str(AGENT_DIR / "api"))

from granthakosha import (  # noqa: E402
    EDITION_FIELDS,
    Granthakosha,
    NotFound,
    PERSON_FIELDS,
    TOPIC_FIELDS,
    WORK_FIELDS,
    _LATIN_DIACRITIC_RE,
    _fold_pairs,
    _lang_match,
    fold,
    make_snippet,
    search_records,
    tokens,
)
from build_api import SUBCATEGORY_LABELS, TAXONOMY  # noqa: E402

SERVER_NAME = "granthakosha"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSIONS = ["2025-06-18", "2025-03-26", "2024-11-05"]


def _pj(value, default):
    if value is None or value == "":
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        parsed = json.loads(value)
        return default if parsed is None else parsed
    except Exception:
        return default


def _clip(text, limit):
    if not text:
        return text
    return text if len(text) <= limit else text[:limit] + "…"


class DbBackend:
    name = "db"

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.con = sqlite3.connect(
            f"file:{self.db_path.as_posix()}?mode=ro", uri=True, timeout=15.0, check_same_thread=False
        )
        self.con.row_factory = sqlite3.Row
        self._load_catalog()
        self._fts_ready = self._check_fts()

    def _rows(self, sql, args=()):
        return [dict(r) for r in self.con.execute(sql, args)]

    def _one(self, sql, args=()):
        row = self.con.execute(sql, args).fetchone()
        return dict(row) if row else None

    def _check_fts(self):
        try:
            return self.con.execute("SELECT COUNT(*) FROM passages_fts").fetchone()[0] > 0
        except Exception:
            return False

    def _load_catalog(self):
        self.tables = {r[0] for r in self.con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.works = {}
        for r in self.con.execute(
            "SELECT id, title_sa, title_translit, title_en, aliases, category, subcategory, author_id, status, "
            "description, parent_work_id, part_of_work_id FROM works"
        ):
            d = dict(r)
            d["aliases"] = _pj(d.get("aliases"), [])
            self.works[d["id"]] = d
        self.edition_counts = {
            r[0]: r[1] for r in self.con.execute(
                "SELECT work_id, COUNT(*) FROM editions WHERE work_id IS NOT NULL AND duplicate_of IS NULL GROUP BY work_id"
            )
        }
        self.passage_counts = {
            r[0]: r[1] for r in self.con.execute(
                "SELECT work_id, COUNT(*) FROM passages WHERE work_id IS NOT NULL GROUP BY work_id"
            )
        }
        self.topics = {}
        for r in self.con.execute("SELECT * FROM topics"):
            d = dict(r)
            d["aliases"] = _pj(d.get("aliases"), [])
            self.topics[d["id"]] = d
        self.persons = {}
        for r in self.con.execute("SELECT * FROM persons"):
            d = dict(r)
            for key in ("aliases", "roles", "guru_ids", "shishya_ids"):
                d[key] = _pj(d.get(key), [])
            self.persons[d["id"]] = d
        self.editions = {}
        self.edition_list = []
        for r in self.con.execute(
            "SELECT e.id, e.work_id, e.title, e.type, e.author_id, e.year, e.language, e.source, e.pages, "
            "e.quality, e.duplicate_of, e.source_url, COALESCE(p.name, n.author_name) AS author_name "
            "FROM editions e LEFT JOIN persons p ON p.id = e.author_id "
            "LEFT JOIN norm_meta n ON n.edition_id = e.id"
        ):
            d = dict(r)
            self.editions[d["id"]] = d
            self.edition_list.append(d)

        self.search_works = [{
            "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "aliases": w.get("aliases", []), "category": w.get("category"),
            "subcategory": w.get("subcategory"), "author_id": w.get("author_id"), "status": w.get("status"),
            "description": w.get("description"),
        } for w in self.works.values()]
        self.search_topics = [{
            "id": t["id"], "name": t.get("name"), "name_sa": t.get("name_sa"),
            "aliases": t.get("aliases", []), "type": t.get("type"), "description": t.get("description"),
        } for t in self.topics.values()]
        self.search_persons = [{
            "id": p["id"], "name": p.get("name"), "aliases": p.get("aliases", []), "roles": p.get("roles", []),
        } for p in self.persons.values()]
        self.search_editions = [{
            "id": e["id"], "work_id": e.get("work_id"), "title": e.get("title"),
            "author_name": e.get("author_name"), "year": e.get("year"), "source": e.get("source"),
            "language": e.get("language"), "type": e.get("type"), "source_url": e.get("source_url"),
        } for e in self.edition_list]

        agg = {}
        if "topic_mentions" in self.tables:
            for r in self.con.execute(
                "SELECT work_id, topic_id, SUM(count) c, MAX(method) m, MAX(confidence) cf "
                "FROM topic_mentions WHERE work_id IS NOT NULL GROUP BY work_id, topic_id"
            ):
                agg[(r["work_id"], r["topic_id"])] = {
                    "work_id": r["work_id"], "topic_id": r["topic_id"], "count": r["c"] or 1,
                    "method": r["m"], "confidence": r["cf"],
                }
        if "work_topics" in self.tables:
            for r in self.con.execute("SELECT work_id, topic_id, count, method, confidence FROM work_topics"):
                key = (r["work_id"], r["topic_id"])
                if key in agg:
                    agg[key]["count"] = max(agg[key]["count"], r["count"] or 1)
                    agg[key]["method"] = r["method"] or agg[key]["method"]
                    agg[key]["confidence"] = r["confidence"] or agg[key]["confidence"]
                else:
                    agg[key] = {"work_id": r["work_id"], "topic_id": r["topic_id"], "count": r["count"] or 1,
                                "method": r["method"], "confidence": r["confidence"]}
        self.work_topics = sorted(agg.values(), key=lambda x: (x["work_id"], -x["count"], x["topic_id"]))
        self.wt_by_work = defaultdict(list)
        self.wt_by_topic = defaultdict(list)
        for r in self.work_topics:
            self.wt_by_work[r["work_id"]].append(r)
            self.wt_by_topic[r["topic_id"]].append(r)

    # ---------- helpers ----------
    def _label(self, ntype, nid):
        if ntype == "person":
            p = self.persons.get(nid)
            return p.get("name") if p else nid
        if ntype == "work":
            w = self.works.get(nid)
            return (w.get("title_en") or w.get("title_translit")) if w else nid
        return nid

    def _resolve_edges(self, edges):
        out = []
        for l in edges:
            d = dict(l)
            d["from_label"] = self._label(l.get("from_type"), l.get("from_id"))
            d["to_label"] = self._label(l.get("to_type"), l.get("to_id"))
            out.append(d)
        return out

    def _node(self, ntype, nid):
        if ntype == "person":
            p = self.persons.get(nid)
            return {"type": ntype, "id": nid, "label": p.get("name") if p else nid, "api_path": "persons.json"}
        if ntype == "work":
            w = self.works.get(nid)
            return {"type": ntype, "id": nid, "label": (w.get("title_en") or w.get("title_translit")) if w else nid,
                    "api_path": f"works/{nid}.json"}
        return {"type": ntype, "id": nid, "label": nid, "api_path": None}

    def _person_compact(self, p):
        return {"id": p["id"], "name": p.get("name"), "roles": p.get("roles", []),
                "dates": p.get("dates"), "tradition": p.get("tradition")}

    def _hit(self, p, snippet_tokens):
        w = self.works.get(p.get("work_id")) or {}
        e = self.editions.get(p.get("edition_id")) or {}
        return {
            "passage_id": p.get("id"), "work_id": p.get("work_id"),
            "work_title": w.get("title_en") or w.get("title_translit"),
            "edition_id": p.get("edition_id"), "edition_title": e.get("title"),
            "location": p.get("location"), "lang": p.get("lang"),
            "snippet": make_snippet(p.get("text") or p.get("translation") or "", snippet_tokens),
            "text": _clip(p.get("text"), 1200), "translation": _clip(p.get("translation"), 800),
            "source_url": p.get("source_url"),
            "api_path": f"works/{w['id']}.json" if w else None,
        }

    def _passage_result(self, p, max_chars=1200):
        w = self.works.get(p.get("work_id")) or {}
        e = self.editions.get(p.get("edition_id")) or {}
        out = dict(p)
        text = out.get("text") or ""
        tr = out.get("translation") or ""
        if max_chars and len(text) > max_chars:
            out["text"] = text[:max_chars] + "…"
            out["text_truncated"] = True
        if max_chars and len(tr) > max_chars:
            out["translation"] = tr[:max_chars] + "…"
            out["translation_truncated"] = True
        out["work"] = {
            "id": w.get("id"), "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "category": w.get("category"), "subcategory": w.get("subcategory"),
            "api_path": f"works/{w['id']}.json" if w else None,
        }
        out["edition"] = {
            "id": e.get("id"), "title": e.get("title"), "type": e.get("type"), "year": e.get("year"),
            "language": e.get("language"), "source": e.get("source"), "source_url": e.get("source_url"),
        }
        return out

    # ---------- tools ----------
    def search_catalog(self, query, type="all", category=None, limit=10):
        limit = max(1, min(int(limit or 10), 50))
        types = ["works", "topics", "persons", "editions"] if type in (None, "", "all") else [type]
        results = {}
        if "works" in types:
            pre = (lambda r: (r.get("category") or "unclassified") == category) if category else None
            res = search_records(query, self.search_works, WORK_FIELDS, limit, prefilter=pre)
            for r in res:
                r["editions"] = self.edition_counts.get(r["id"], 0)
                r["passages"] = self.passage_counts.get(r["id"], 0)
                r["api_path"] = f"works/{r['id']}.json"
            results["works"] = res
        if "topics" in types:
            res = search_records(query, self.search_topics, TOPIC_FIELDS, limit)
            for r in res:
                r["works_count"] = len({x["work_id"] for x in self.wt_by_topic.get(r["id"], [])})
                r["api_path"] = f"topics/{r['id']}.json"
            results["topics"] = res
        if "persons" in types:
            results["persons"] = search_records(query, self.search_persons, PERSON_FIELDS, limit)
        if "editions" in types:
            results["editions"] = search_records(query, self.search_editions, EDITION_FIELDS, limit)
        return {"query": query, "type": type or "all", "category": category, "results": results,
                "counts": {k: len(v) for k, v in results.items()}}

    def search_text(self, query, work_id=None, edition_id=None, language=None, limit=10):
        limit = max(1, min(int(limit or 10), 50))
        q_tokens = tokens(query)
        if not q_tokens:
            return {"query": query, "index": "none", "total_matched": 0, "hits": []}
        if self._fts_ready:
            try:
                return self._search_text_fts(query, q_tokens, work_id, edition_id, language, limit)
            except sqlite3.OperationalError:
                pass
        return self._search_text_scan(query, q_tokens, work_id, edition_id, language, limit)

    def _search_text_fts(self, query, q_tokens, work_id, edition_id, language, limit):
        match = " AND ".join(f"{t}*" for t in q_tokens)
        where = ["passages_fts MATCH ?"]
        args = [match]
        if work_id:
            where.append("p.work_id = ?")
            args.append(work_id)
        if edition_id:
            where.append("p.edition_id = ?")
            args.append(edition_id)
        clause = " AND ".join(where)
        total = self.con.execute(
            "SELECT COUNT(*) FROM passages_fts JOIN passages p ON p.rowid = passages_fts.rowid WHERE " + clause, args
        ).fetchone()[0]
        rows = self._rows(
            "SELECT p.id, p.edition_id, p.work_id, p.location, p.text, p.lang, p.translation, p.translation_lang, "
            "p.source_url, bm25(passages_fts) AS rank FROM passages_fts "
            "JOIN passages p ON p.rowid = passages_fts.rowid WHERE " + clause + " ORDER BY rank LIMIT ?",
            args + [limit * 3],
        )
        raw_tokens = [t for t in re.split(r"[\W_]+", query, flags=re.UNICODE) if t]
        hits = []
        for r in rows:
            if language and not _lang_match(r, language):
                continue
            r.pop("rank", None)
            hits.append(self._hit(r, q_tokens + raw_tokens))
            if len(hits) >= limit:
                break
        return {"query": query, "index": "fts5", "total_matched": total, "hits": hits}

    def _search_text_scan(self, query, q_tokens, work_id, edition_id, language, limit):
        raw_tokens = [t.lower() for t in re.split(r"[\W_]+", query, flags=re.UNICODE) if t]
        base_where = []
        base_args = []
        if work_id:
            base_where.append("work_id = ?")
            base_args.append(work_id)
        if edition_id:
            base_where.append("edition_id = ?")
            base_args.append(edition_id)
        if language:
            base_where.append("(lang LIKE ? OR translation_lang LIKE ?)")
            base_args += [f"%{language}%", f"%{language}%"]
        like_where = list(base_where)
        like_args = list(base_args)
        for t in raw_tokens:
            like_where.append("(lower(text) LIKE ? OR lower(coalesce(translation,'')) LIKE ?)")
            pat = f"%{t}%"
            like_args += [pat, pat]
        sql = ("SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url "
               "FROM passages" + (" WHERE " + " AND ".join(like_where) if like_where else ""))
        rows = self._rows(sql, like_args)
        if not rows and all(t.isascii() for t in q_tokens):
            return self._search_text_fullscan(query, q_tokens, work_id, edition_id, language, limit)
        q_phrase = " ".join(q_tokens)
        matched = 0
        heap = []
        for p in rows:
            raw = ((p.get("text") or "") + " " + (p.get("translation") or "")).lower()
            blob = fold(raw) if _LATIN_DIACRITIC_RE.search(raw) else _fold_pairs(raw)
            if not all(t in blob for t in q_tokens):
                continue
            matched += 1
            score = float(sum(blob.count(t) for t in q_tokens))
            if q_phrase in blob:
                score += 25.0
            pid = p.get("id") or ""
            if len(heap) < limit:
                heapq.heappush(heap, (score, pid, p))
            elif score > heap[0][0]:
                heapq.heapreplace(heap, (score, pid, p))
        hits = [self._hit(p, q_tokens + raw_tokens) for _, _, p in sorted(heap, key=lambda x: (-x[0], x[1]))]
        return {"query": query, "index": "like-prefilter", "total_matched": matched, "hits": hits}

    def _search_text_fullscan(self, query, q_tokens, work_id, edition_id, language, limit):
        where = []
        args = []
        if work_id:
            where.append("work_id = ?")
            args.append(work_id)
        if edition_id:
            where.append("edition_id = ?")
            args.append(edition_id)
        sql = ("SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url "
               "FROM passages" + (" WHERE " + " AND ".join(where) if where else ""))
        q_phrase = " ".join(q_tokens)
        raw_tokens = [t for t in re.split(r"[\W_]+", query, flags=re.UNICODE) if t]
        matched = 0
        heap = []
        for row in self.con.execute(sql, args):
            p = dict(row)
            if language and not _lang_match(p, language):
                continue
            raw = ((p.get("text") or "") + " " + (p.get("translation") or "")).lower()
            blob = fold(raw) if _LATIN_DIACRITIC_RE.search(raw) else _fold_pairs(raw)
            if not all(t in blob for t in q_tokens):
                continue
            matched += 1
            score = float(sum(blob.count(t) for t in q_tokens))
            if q_phrase in blob:
                score += 25.0
            pid = p.get("id") or ""
            if len(heap) < limit:
                heapq.heappush(heap, (score, pid, p))
            elif score > heap[0][0]:
                heapq.heapreplace(heap, (score, pid, p))
        hits = [self._hit(p, q_tokens + raw_tokens) for _, _, p in sorted(heap, key=lambda x: (-x[0], x[1]))]
        return {"query": query, "index": "scan-fallback", "total_matched": matched, "hits": hits}

    def get_work(self, id, passages_limit=5, include_editions=True):
        wid = str(id).strip()
        w = self.works.get(wid)
        if w is None:
            alt = next((k for k in self.works if k.lower() == wid.lower()), None)
            if alt:
                wid, w = alt, self.works[alt]
        if w is None:
            sugg = search_records(wid, self.search_works, WORK_FIELDS, 5)
            raise NotFound(f"work not found: {wid}", [
                {"id": s["id"], "title": s.get("title_en") or s.get("title_translit")} for s in sugg
            ])
        full = self._one("SELECT * FROM works WHERE id=?", (wid,))
        full["aliases"] = _pj(full.get("aliases"), [])
        full["tradition"] = _pj(full.get("tradition"), [])
        eds = []
        if include_editions:
            for r in self.con.execute(
                "SELECT * FROM editions WHERE work_id=? ORDER BY (source != 'internet_archive') DESC, (year IS NULL), id",
                (wid,),
            ):
                d = dict(r)
                d.pop("metadata_json", None)
                eds.append(d)
        versions = self._rows("SELECT * FROM versions WHERE work_id=? ORDER BY seq, id", (wid,))
        lineage = self._rows(
            "SELECT * FROM lineage_edges WHERE (from_type='work' AND from_id=?) OR (to_type='work' AND to_id=?) ORDER BY id",
            (wid, wid),
        )
        pids = set()
        if full.get("author_id"):
            pids.add(full["author_id"])
        for e in eds:
            if e.get("author_id"):
                pids.add(e["author_id"])
        for l in lineage:
            if l.get("from_type") == "person":
                pids.add(l["from_id"])
            if l.get("to_type") == "person":
                pids.add(l["to_id"])
        persons = [self._person_compact(self.persons[p]) for p in sorted(pids) if p in self.persons]
        total = self.passage_counts.get(wid, 0)
        plimit = max(0, min(int(passages_limit if passages_limit is not None else 5), 50))
        passages = self._rows(
            "SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url "
            "FROM passages WHERE work_id=? ORDER BY rowid LIMIT ?", (wid, plimit),
        ) if plimit else []
        topics = []
        for r in self.wt_by_work.get(wid, []):
            t = self.topics.get(r["topic_id"])
            if t:
                topics.append({"id": t["id"], "name": t.get("name"), "name_sa": t.get("name_sa"),
                               "type": t.get("type"), "count": r.get("count", 1),
                               "method": r.get("method"), "confidence": r.get("confidence")})
        return {
            "work": full, "editions": eds, "versions": versions, "lineage": self._resolve_edges(lineage),
            "persons": persons, "passages": passages, "passages_total": total, "topics": topics,
            "counts": {
                "editions": len([e for e in eds if not e.get("duplicate_of")]), "editions_total": len(eds),
                "versions": len(versions), "lineage": len(lineage), "passages_total": total,
            },
            "api_path": f"works/{wid}.json",
        }

    def get_edition(self, id):
        eid = str(id).strip()
        row = self._one("SELECT * FROM editions WHERE id=?", (eid,))
        if row is None:
            alt = next((k for k in self.editions if k.lower() == eid.lower()), None)
            if alt:
                eid = alt
                row = self._one("SELECT * FROM editions WHERE id=?", (eid,))
        if row is None:
            sugg = search_records(eid, self.search_editions, EDITION_FIELDS, 5)
            raise NotFound(f"edition not found: {eid}", [{"id": s["id"], "title": s.get("title")} for s in sugg])
        ed = dict(row)
        meta_raw = ed.pop("metadata_json", None)
        if meta_raw:
            try:
                ed["metadata"] = json.loads(meta_raw)
            except Exception:
                ed["metadata_raw"] = meta_raw
        work = None
        if ed.get("work_id") and ed["work_id"] in self.works:
            w = self.works[ed["work_id"]]
            work = {"id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
                    "title_en": w.get("title_en"), "category": w.get("category"), "subcategory": w.get("subcategory"),
                    "status": w.get("status"), "author_id": w.get("author_id"), "api_path": f"works/{w['id']}.json"}
        lineage = self._rows("SELECT * FROM lineage_edges WHERE evidence_edition_id=? ORDER BY id", (eid,))
        text_file = self._one("SELECT * FROM text_files WHERE edition_id=?", (eid,)) if "text_files" in self.tables else None
        passages_count = self.con.execute("SELECT COUNT(*) FROM passages WHERE edition_id=?", (eid,)).fetchone()[0]
        return {"edition": ed, "work": work, "lineage": self._resolve_edges(lineage),
                "text_file": text_file, "passages_count": passages_count, "api_path": "editions.json"}

    def get_person(self, id, limit=50):
        pid = str(id).strip()
        p = self.persons.get(pid)
        if p is None:
            alt = next((k for k in self.persons if k.lower() == pid.lower()), None)
            if alt:
                pid, p = alt, self.persons[alt]
        if p is None:
            sugg = search_records(pid, self.search_persons, PERSON_FIELDS, 5)
            raise NotFound(f"person not found: {pid}", [{"id": s["id"], "name": s.get("name")} for s in sugg])
        works = [{
            "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "category": w.get("category"), "subcategory": w.get("subcategory"),
            "status": w.get("status"), "api_path": f"works/{w['id']}.json",
        } for w in self.works.values() if w.get("author_id") == pid]
        editions = [e for e in self.edition_list if e.get("author_id") == pid][:max(1, int(limit or 50))]
        lineage = self._rows(
            "SELECT * FROM lineage_edges WHERE (from_type='person' AND from_id=?) OR (to_type='person' AND to_id=?) ORDER BY id",
            (pid, pid),
        )
        guru = [{"id": g, "name": (self.persons.get(g) or {}).get("name", g)} for g in (p.get("guru_ids") or [])]
        shishya = [{"id": s, "name": (self.persons.get(s) or {}).get("name", s)} for s in (p.get("shishya_ids") or [])]
        return {**p, "works": works, "editions": editions, "lineage": self._resolve_edges(lineage),
                "guru": guru, "shishya": shishya}

    def get_lineage(self, id=None, type=None, relation=None, depth=1, limit=100):
        counts = {r[0]: r[1] for r in self.con.execute("SELECT relation, COUNT(*) FROM lineage_edges GROUP BY relation")}
        limit = max(1, min(int(limit or 100), 500))
        if not id:
            where = []
            args = []
            if relation:
                where.append("relation = ?")
                args.append(relation)
            if type and type != "auto":
                where.append("(from_type = ? OR to_type = ?)")
                args += [type, type]
            clause = (" WHERE " + " AND ".join(where)) if where else ""
            total = self.con.execute("SELECT COUNT(*) FROM lineage_edges" + clause, args).fetchone()[0]
            edges = self._rows("SELECT * FROM lineage_edges" + clause + " ORDER BY id LIMIT ?", args + [limit])
            return {"relation": relation, "type": type, "total": total, "edges": self._resolve_edges(edges),
                    "counts_by_relation": counts}
        eid = str(id).strip()
        etype = type
        if not etype or etype == "auto":
            if eid in self.persons:
                etype = "person"
            elif eid in self.works:
                etype = "work"
            else:
                pid = next((k for k in self.persons if k.lower() == eid.lower()), None)
                wid = next((k for k in self.works if k.lower() == eid.lower()), None)
                if pid:
                    eid, etype = pid, "person"
                elif wid:
                    eid, etype = wid, "work"
                else:
                    sugg = search_records(eid, self.search_works, WORK_FIELDS, 3) + \
                        search_records(eid, self.search_persons, PERSON_FIELDS, 3)
                    raise NotFound(f"entity not found: {eid}", [
                        {"id": s["id"], "label": s.get("title_en") or s.get("title_translit") or s.get("name")}
                        for s in sugg
                    ])
        visited = {(etype, eid)}
        frontier = [(etype, eid)]
        collected = []
        seen = set()
        max_depth = max(1, min(int(depth or 1), 3))
        for _ in range(max_depth):
            nxt = []
            for t, i in frontier:
                sql = ("SELECT * FROM lineage_edges WHERE ((from_type=? AND from_id=?) OR (to_type=? AND to_id=?))"
                       + (" AND relation=?" if relation else "") + " ORDER BY id")
                args = (t, i, t, i) + ((relation,) if relation else ())
                for l in self._rows(sql, args):
                    if (l.get("from_type"), l.get("from_id")) == (t, i):
                        other = (l.get("to_type"), l.get("to_id"))
                    else:
                        other = (l.get("from_type"), l.get("from_id"))
                    if l["id"] not in seen:
                        seen.add(l["id"])
                        collected.append(l)
                    if other not in visited:
                        visited.add(other)
                        nxt.append(other)
            frontier = nxt
            if not frontier:
                break
        total = len(collected)
        collected = collected[:limit]
        nodes = [self._node(t, i) for t, i in sorted(visited)]
        return {"id": eid, "type": etype, "total": total, "nodes": nodes,
                "edges": self._resolve_edges(collected), "counts_by_relation": counts}

    def get_topics(self, id=None, query=None, type=None, limit=50):
        limit = max(1, min(int(limit or 50), 200))
        if id:
            tid = str(id).strip()
            t = self.topics.get(tid)
            if t is None:
                alt = next((k for k in self.topics if k.lower() == tid.lower()), None)
                if alt:
                    tid, t = alt, self.topics[alt]
            if t is None:
                matches = search_records(tid, self.search_topics, TOPIC_FIELDS, 5)
                exact = [
                    m for m in matches
                    if fold(m.get("name")) == fold(tid)
                    or any(fold(a) == fold(tid) for a in (m.get("aliases") or []))
                ]
                if len(exact) == 1:
                    tid = exact[0]["id"]
                    t = self.topics[tid]
                else:
                    raise NotFound(f"topic not found: {tid}", [{"id": m["id"], "name": m.get("name")} for m in matches])
            related = []
            for e in self._rows("SELECT * FROM topic_edges WHERE from_topic_id=? OR to_topic_id=? ORDER BY id", (tid, tid)):
                if e.get("from_topic_id") == tid:
                    other = self.topics.get(e.get("to_topic_id"))
                    related.append({"id": e.get("to_topic_id"), "name": other.get("name") if other else None,
                                    "relation": e.get("relation"), "direction": "out", "confidence": e.get("confidence")})
                else:
                    other = self.topics.get(e.get("from_topic_id"))
                    related.append({"id": e.get("from_topic_id"), "name": other.get("name") if other else None,
                                    "relation": e.get("relation"), "direction": "in", "confidence": e.get("confidence")})
            works = []
            for r in self.wt_by_topic.get(tid, []):
                w = self.works.get(r["work_id"])
                if not w:
                    continue
                works.append({
                    "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
                    "title_en": w.get("title_en"), "category": w.get("category"), "count": r.get("count", 1),
                    "method": r.get("method"), "confidence": r.get("confidence"), "api_path": f"works/{w['id']}.json",
                })
            works.sort(key=lambda x: (-int(x.get("count") or 1), x["id"]))
            mc = sum(int(r.get("count") or 1) for r in self.wt_by_topic.get(tid, []))
            return {"topic": t, "related": related, "works": works, "mention_count": mc,
                    "works_count": len(works), "api_path": f"topics/{tid}.json"}
        items = list(self.topics.values())
        if type:
            items = [t for t in items if (t.get("type") or "") == type]
        if query:
            items = search_records(query, items, TOPIC_FIELDS, limit)
        else:
            items = sorted(items, key=lambda t: t["id"])[:limit]
        out = []
        for t in items:
            d = dict(t)
            d["works_count"] = len({r["work_id"] for r in self.wt_by_topic.get(t["id"], [])})
            d["api_path"] = f"topics/{t['id']}.json"
            out.append(d)
        by_type = Counter(t.get("type") or "other" for t in self.topics.values())
        return {"topics": out, "total": len(self.topics), "by_type": dict(by_type)}

    def list_category(self, category=None, subcategory=None, limit=50, offset=0):
        limit = max(1, min(int(limit or 50), 200))
        offset = max(0, int(offset or 0))
        if not category:
            by_cat = defaultdict(Counter)
            for w in self.works.values():
                by_cat[w.get("category") or "unclassified"][w.get("subcategory") or ""] += 1
            known = {cid for cid, _ in TAXONOMY}
            order = list(TAXONOMY) + [(cid, cid.replace("-", " ").title()) for cid in sorted(by_cat) if cid not in known]
            cats = []
            for cid, label in order:
                subs = by_cat.get(cid, Counter())
                cats.append({
                    "id": cid, "name": label, "works": sum(subs.values()),
                    "subcategories": [
                        {"id": sid, "name": SUBCATEGORY_LABELS.get(sid, sid.replace("-", " ").title()), "works": n}
                        for sid, n in sorted(subs.items(), key=lambda kv: (-kv[1], kv[0])) if sid
                    ],
                })
            return {"total_works": len(self.works), "categories": cats}
        items = [w for w in self.works.values() if (w.get("category") or "unclassified") == category]
        subs = Counter(w.get("subcategory") or "" for w in items if w.get("subcategory"))
        if subcategory:
            items = [w for w in items if (w.get("subcategory") or "") == subcategory]
        items.sort(key=lambda w: (0 if w.get("status") == "canonical" else 1,
                                  -self.edition_counts.get(w["id"], 0), w["id"]))
        total = len(items)
        page = items[offset: offset + limit]
        works_out = [{
            "id": w["id"], "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "category": w.get("category"), "subcategory": w.get("subcategory"),
            "author_id": w.get("author_id"), "status": w.get("status"),
            "editions": self.edition_counts.get(w["id"], 0), "passages": self.passage_counts.get(w["id"], 0),
            "api_path": f"works/{w['id']}.json",
        } for w in page]
        return {"category": category, "subcategory": subcategory, "total": total, "offset": offset,
                "works": works_out,
                "subcategories": [{"id": k, "works": v} for k, v in sorted(subs.items(), key=lambda kv: (-kv[1], kv[0]))]}

    def random_passage(self, work_id=None, edition_id=None, topic=None, language=None, seed=None, max_chars=1200):
        where = []
        args = []
        if work_id:
            where.append("work_id = ?")
            args.append(work_id)
        if edition_id:
            where.append("edition_id = ?")
            args.append(edition_id)
        if topic:
            t = self.get_topics(id=topic)
            wids = [w["id"] for w in t.get("works", [])]
            if not wids:
                raise NotFound(f"no works are tagged with topic '{topic}' in this dataset")
            where.append("work_id IN (%s)" % ",".join("?" * len(wids)))
            args += wids
        if language:
            where.append("(lang LIKE ? OR translation_lang LIKE ?)")
            args += [f"%{language}%", f"%{language}%"]
        clause = (" WHERE " + " AND ".join(where)) if where else ""
        total = self.con.execute("SELECT COUNT(*) FROM passages" + clause, args).fetchone()[0]
        if not total:
            raise NotFound("no passages match the given filters")
        rng = random.Random(seed) if seed is not None else random.SystemRandom()
        offset = rng.randrange(total)
        row = self._one(
            "SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url "
            "FROM passages" + clause + " ORDER BY rowid LIMIT 1 OFFSET ?", args + [offset],
        )
        return self._passage_result(row, max_chars=max_chars)


class ApiBackend:
    def __init__(self, base):
        self.client = Granthakosha(base)
        self.name = "fixtures" if self.client.is_fixture else "api"
        self._topic_counts = None

    def _topic_work_counts(self):
        if self._topic_counts is None:
            self._topic_counts = {t["id"]: t.get("works_count", 0) for t in self.client.topics()}
        return self._topic_counts

    def search_catalog(self, query, type="all", category=None, limit=10):
        res = self.client.search(query, type=type, category=category, limit=limit)
        lookups = self.client._get_lookups()
        for w in res["results"].get("works", []):
            wi = lookups["works"].get(w["id"], {})
            w["editions"] = wi.get("editions", 0)
            w["passages"] = wi.get("passages", 0)
        tc = self._topic_work_counts()
        for t in res["results"].get("topics", []):
            t["works_count"] = tc.get(t["id"], 0)
        return res

    def search_text(self, query, work_id=None, edition_id=None, language=None, limit=10):
        return self.client.search_text(query, work_id=work_id, edition_id=edition_id, language=language, limit=limit)

    def get_work(self, id, passages_limit=5, include_editions=True):
        detail = self.client.work(id, passages_limit=passages_limit)
        if not include_editions:
            detail = {**detail, "editions": []}
        return detail

    def get_edition(self, id):
        return self.client.edition(id)

    def get_person(self, id, limit=50):
        p = self.client.person(id)
        p["editions"] = p.get("editions", [])[:max(1, int(limit or 50))]
        return p

    def get_lineage(self, id=None, type=None, relation=None, depth=1, limit=100):
        return self.client.lineage(entity_id=id, type=type, relation=relation, depth=depth, limit=limit)

    def get_topics(self, id=None, query=None, type=None, limit=50):
        limit = max(1, min(int(limit or 50), 200))
        if id:
            return self.client.topic(id)
        all_topics = self.client.topics()
        items = self.client.topics(type=type, query=query)
        by_type = Counter(t.get("type") or "other" for t in all_topics)
        return {"topics": items[:limit], "total": len(all_topics), "by_type": dict(by_type)}

    def list_category(self, category=None, subcategory=None, limit=50, offset=0):
        return self.client.list_category(category=category, subcategory=subcategory, limit=limit, offset=offset)

    def random_passage(self, work_id=None, edition_id=None, topic=None, language=None, seed=None, max_chars=1200):
        return self.client.random_passage(work_id=work_id, edition_id=edition_id, topic=topic,
                                          language=language, seed=seed, max_chars=max_chars)


TOOLS = [
    {
        "name": "search_catalog",
        "description": "Search the Granthakosha catalog for works, topics, persons, and editions by title, alias, name, or description. Diacritic-insensitive (ramayana matches Rāmāyaṇa). Returns ids for get_work, get_person, get_topics, get_edition.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Words to search for."},
                "type": {"type": "string", "enum": ["all", "works", "topics", "persons", "editions"], "default": "all"},
                "category": {"type": "string", "description": "Optional work category filter (veda, vedanga, upanishad, itihasa, purana, smriti, darshana, tantra-agama, stotra, kavya, bhashya, bhakti, modern-study, other)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_text",
        "description": "Full-text search inside passages (Sanskrit, English translations, other languages). Returns passage id, work, edition, location, snippet, and source_url. Use work_id or edition_id to restrict to one text.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Words or phrase to find in passage text or translation."},
                "work_id": {"type": "string", "description": "Optional work id filter."},
                "edition_id": {"type": "string", "description": "Optional edition id filter."},
                "language": {"type": "string", "description": "Optional language code filter (sa, en, hi, ...)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_work",
        "description": "Get one work by id: titles, category, author, description, editions with provenance links, versions timeline, lineage edges, persons, topics, and sample passages.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Work id/slug, e.g. bhagavad-gita, rigveda, swapna-shastra."},
                "passages_limit": {"type": "integer", "minimum": 0, "maximum": 50, "default": 5},
                "include_editions": {"type": "boolean", "default": True},
            },
            "required": ["id"],
        },
    },
    {
        "name": "get_edition",
        "description": "Get one edition by id (e.g. ia:in.ernet.dli.2015.101359, sd:doc_yoga/yogasuutra): full provenance, source/download/text URLs, quality flags, raw source metadata (db backend), lineage evidence, and passage count (db backend).",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Edition id."}},
            "required": ["id"],
        },
    },
    {
        "name": "get_person",
        "description": "Get one person (author, commentator, translator, guru) by id: dates, tradition, bio, guru/shishya links, authored works and editions, and lineage edges.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Person id, e.g. vyasa, shankara, patanjali."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50, "description": "Max editions to return."},
            },
            "required": ["id"],
        },
    },
    {
        "name": "get_lineage",
        "description": "Explore lineage edges (guru_of, shishya_of, commentary_on, translation_of, cites, part_of, authored_by, commented_by, translated_by, revised_by). Pass id for the subgraph around a person or work (depth 1-3), or omit id to list edges by relation/type.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Person or work id. Omit to list edges."},
                "type": {"type": "string", "enum": ["auto", "person", "work"], "default": "auto"},
                "relation": {"type": "string", "description": "Optional relation filter."},
                "depth": {"type": "integer", "minimum": 1, "maximum": 3, "default": 1},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
            },
        },
    },
    {
        "name": "get_topics",
        "description": "List or search topics (book-level subject headings: dreams, subconsciousness, divination, dharma, ...). Pass id for one topic with related topics and tagged works; omit id to list/filter by query or type.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Topic id for full detail."},
                "query": {"type": "string", "description": "Search topics by name, alias, or description."},
                "type": {"type": "string", "description": "Topic type filter (concept, deity, place, text, ritual, practice, school, ...)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
        },
    },
    {
        "name": "list_category",
        "description": "Browse the taxonomy. Omit category for all categories with counts; pass category (and optional subcategory) for its works, canonical first.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Category id (veda, vedanga, upanishad, itihasa, purana, smriti, darshana, tantra-agama, stotra, kavya, bhashya, bhakti, modern-study, other)."},
                "subcategory": {"type": "string", "description": "Optional subcategory id."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
    },
    {
        "name": "random_passage",
        "description": "Return one random passage (with work, edition, location, and source_url) for discovery. Optional filters: work_id, edition_id, topic, language, seed.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "work_id": {"type": "string"},
                "edition_id": {"type": "string"},
                "topic": {"type": "string", "description": "Topic id or name; restricts to works tagged with the topic."},
                "language": {"type": "string"},
                "seed": {"type": "integer", "description": "Optional seed for a reproducible pick."},
                "max_chars": {"type": "integer", "minimum": 100, "maximum": 6000, "default": 1200},
            },
        },
    },
]


def call_tool(backend, name, args):
    if name == "search_catalog":
        return backend.search_catalog(args.get("query", ""), args.get("type", "all"), args.get("category"), args.get("limit", 10))
    if name == "search_text":
        return backend.search_text(args.get("query", ""), args.get("work_id"), args.get("edition_id"), args.get("language"), args.get("limit", 10))
    if name == "get_work":
        return backend.get_work(args.get("id", ""), args.get("passages_limit", 5), args.get("include_editions", True))
    if name == "get_edition":
        return backend.get_edition(args.get("id", ""))
    if name == "get_person":
        return backend.get_person(args.get("id", ""), args.get("limit", 50))
    if name == "get_lineage":
        return backend.get_lineage(args.get("id"), args.get("type", "auto"), args.get("relation"), args.get("depth", 1), args.get("limit", 100))
    if name == "get_topics":
        return backend.get_topics(args.get("id"), args.get("query"), args.get("type"), args.get("limit", 50))
    if name == "list_category":
        return backend.list_category(args.get("category"), args.get("subcategory"), args.get("limit", 50), args.get("offset", 0))
    if name == "random_passage":
        return backend.random_passage(args.get("work_id"), args.get("edition_id"), args.get("topic"), args.get("language"), args.get("seed"), args.get("max_chars", 1200))
    raise ValueError(f"unknown tool: {name}")


def handle_tool_call(backend, name, args):
    try:
        result = call_tool(backend, name, args)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        return {"content": [{"type": "text", "text": text}], "structuredContent": result}
    except NotFound as exc:
        err = {"error": str(exc), "suggestions": exc.suggestions}
        return {"content": [{"type": "text", "text": json.dumps(err, ensure_ascii=False, indent=2)}],
                "structuredContent": err, "isError": True}
    except Exception as exc:
        err = {"error": f"{type(exc).__name__}: {exc}"}
        return {"content": [{"type": "text", "text": json.dumps(err, ensure_ascii=False)}],
                "structuredContent": err, "isError": True}


def handle_message(backend, msg):
    if isinstance(msg, list):
        return [r for r in (handle_message(backend, m) for m in msg) if r is not None]
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    method = msg.get("method")
    mid = msg.get("id")
    is_notification = "id" not in msg
    if method == "initialize":
        params = msg.get("params") or {}
        requested = params.get("protocolVersion")
        version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": (
                "Granthakosha: catalog of Hindu and Vedic texts. Use search_catalog to find works, topics, persons, "
                "and editions; search_text for full-text passages; get_work, get_edition, get_person, get_lineage, "
                "get_topics for detail; list_category to browse; random_passage for discovery. Every record carries "
                "ids and source_url: cite them and never invent facts that are not in the returned data."
            ),
        }
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": result}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        result = handle_tool_call(backend, params.get("name"), params.get("arguments") or {})
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": result}
    if method == "resources/list":
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": {"resources": []}}
    if method == "prompts/list":
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": {"prompts": []}}
    if method == "logging/setLevel":
        return None if is_notification else {"jsonrpc": "2.0", "id": mid, "result": {}}
    if is_notification:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def ensure_fixture_api(fixtures_dir: Path) -> Path:
    built = AGENT_DIR / "api" / "v1-fixtures"
    if (built / "index.json").exists():
        return built
    if (Path(fixtures_dir) / "index.json").exists():
        return Path(fixtures_dir)
    from build_api import load_export, write_api
    ds = load_export(Path(fixtures_dir), "fixtures")
    write_api(ds, built, quiet=True)
    return built


def make_backend(args):
    if args.backend == "db":
        return DbBackend(Path(args.db))
    if args.backend == "fixtures":
        if args.api:
            return ApiBackend(args.api)
        return ApiBackend(ensure_fixture_api(Path(args.fixtures)))
    if args.backend == "api":
        base = args.api or str(AGENT_DIR / "api" / "v1")
        if not (str(base).startswith("http") or (Path(base) / "index.json").exists() or (Path(base) / "works.json").exists()):
            raise SystemExit(f"API not found at {base}; run `python agent/api/build_api.py` or pass --api <dir|url>")
        return ApiBackend(base)
    db = Path(args.db)
    if db.exists():
        try:
            con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=5.0)
            n = con.execute("SELECT COUNT(*) FROM works").fetchone()[0]
            con.close()
            if n > 0:
                return DbBackend(db)
        except Exception:
            pass
    api_dir = AGENT_DIR / "api" / "v1"
    if (api_dir / "index.json").exists():
        return ApiBackend(api_dir)
    if (Path(args.fixtures) / "works.json").exists():
        return ApiBackend(ensure_fixture_api(Path(args.fixtures)))
    raise SystemExit("No Granthakosha data source found (db, api/v1, fixtures).")


def _write(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main(argv=None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Granthakosha MCP server (stdio).")
    ap.add_argument("--backend", choices=["auto", "db", "api", "fixtures"], default="auto")
    ap.add_argument("--db", default=str(ROOT / "catalog" / "granthakosha.db"))
    ap.add_argument("--api", default=None, help="API directory or base URL")
    ap.add_argument("--fixtures", default=str(AGENT_DIR / "fixtures"))
    args = ap.parse_args(argv)
    backend = make_backend(args)
    sys.stderr.write(f"granthakosha-mcp: backend={backend.name}\n")
    sys.stderr.flush()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            _write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        try:
            resp = handle_message(backend, msg)
        except Exception as exc:
            mid = msg.get("id") if isinstance(msg, dict) else None
            resp = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": f"Internal error: {exc}"}}
        if resp is not None:
            _write(resp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
