"""Thin Python client for the Granthakosha static JSON API (v1).

Works against a local API directory (agent/api/v1, agent/fixtures) or an HTTP
base URL (for example https://attr-cs.github.io/granthakosha/api/v1).
Standard library only.

    from granthakosha import Granthakosha
    gk = Granthakosha()                       # auto: env GRANTHAKOSHA_API -> api/v1 -> fixtures
    gk.search("dreams")
    gk.work("swapna-shastra")
    gk.search_text("karma")
    gk.random_passage(topic="dreams")
"""
from __future__ import annotations

import heapq
import json
import os
import random
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterator

AGENT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_API_DIR = AGENT_DIR / "api" / "v1"
DEFAULT_FIXTURES_DIR = AGENT_DIR / "fixtures"

_FOLD_PAIRS = (
    ("sh", "s"), ("ch", "c"), ("ph", "f"), ("th", "t"), ("dh", "d"),
    ("bh", "b"), ("kh", "k"), ("gh", "g"), ("jh", "j"),
    ("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"), ("w", "v"),
)

_DIACRITIC_MAP = str.maketrans({
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ḹ": "l", "ṅ": "n", "ñ": "n",
    "ṭ": "t", "ḍ": "d", "ṇ": "n", "ś": "s", "ṣ": "s", "ṃ": "m", "ṁ": "m", "ḥ": "h",
    "Ā": "a", "Ī": "i", "Ū": "u", "Ṛ": "r", "Ṝ": "r", "Ḷ": "l", "Ṅ": "n", "Ñ": "n",
    "Ṭ": "t", "Ḍ": "d", "Ṇ": "n", "Ś": "s", "Ṣ": "s", "Ṃ": "m", "Ṁ": "m", "Ḥ": "h",
    "á": "a", "à": "a", "â": "a", "ä": "a", "ã": "a", "å": "a",
    "é": "e", "è": "e", "ê": "e", "ë": "e", "ē": "e",
    "í": "i", "ì": "i", "î": "i", "ï": "i", "ō": "o", "ó": "o", "ò": "o", "ô": "o", "ö": "o", "õ": "o",
    "ú": "u", "ù": "u", "û": "u", "ü": "u", "ç": "c", "č": "c", "š": "s", "ž": "z",
})

WORK_FIELDS = [("title_translit", 1.0), ("title_en", 1.0), ("title_sa", 1.0), ("aliases", 0.7), ("description", 0.2)]
TOPIC_FIELDS = [("name", 1.0), ("name_sa", 1.0), ("aliases", 0.7), ("description", 0.2)]
PERSON_FIELDS = [("name", 1.0), ("aliases", 0.7)]
EDITION_FIELDS = [("title", 1.0), ("author_name", 0.5)]


class NotFound(LookupError):
    """Raised when a work, edition, person, topic, or passage cannot be found."""

    def __init__(self, message: str, suggestions: list | None = None):
        super().__init__(message)
        self.suggestions = suggestions or []


_COMBINING_RE = re.compile(r"[\u0300-\u036f]")
_LATIN_DIACRITIC_RE = re.compile(r"[\u00c0-\u024f\u1e00-\u1eff]")


def _fold_pairs(s: str) -> str:
    for a, b in _FOLD_PAIRS:
        if a in s:
            s = s.replace(a, b)
    return s


def fold(text: Any) -> str:
    """Diacritic- and transliteration-insensitive lowercase form used for matching."""
    if text is None:
        return ""
    s = str(text)
    if not s.isascii():
        s = s.translate(_DIACRITIC_MAP)
        if _COMBINING_RE.search(s):
            s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    return _fold_pairs(s.lower())


def tokens(text: Any) -> list[str]:
    return [t for t in re.split(r"[\W_]+", fold(text), flags=re.UNICODE) if t]


def search_records(query: str, records: list[dict], fields: list[tuple[str, float]],
                   limit: int = 10, prefilter=None) -> list[dict]:
    """Rank records by folded exact/prefix/substring/token match over the given fields."""
    q = fold(query).strip()
    if not q:
        return []
    q_compact = re.sub(r"\s+", " ", q)
    q_tokens = tokens(query)
    scored = []
    for rec in records:
        if prefilter is not None and not prefilter(rec):
            continue
        best = 0.0
        combined = []
        for key, weight in fields:
            val = rec.get(key)
            if isinstance(val, (list, tuple)):
                vals = [str(v) for v in val if v]
            elif val:
                vals = [str(val)]
            else:
                vals = []
            for v in vals:
                fv = fold(v)
                combined.append(fv)
                if not fv:
                    continue
                if fv == q_compact:
                    score = 100.0 * weight
                elif fv.startswith(q_compact):
                    score = 60.0 * weight
                elif q_compact in fv:
                    score = 40.0 * weight
                else:
                    score = 0.0
                if score > best:
                    best = score
        if best == 0.0 and q_tokens:
            blob = " ".join(combined)
            if all(t in blob for t in q_tokens):
                best = 12.0
            elif len(q_tokens) > 1 and any(t in blob for t in q_tokens):
                best = 3.0
        if best > 0:
            scored.append((best, rec))
    scored.sort(key=lambda x: (-x[0], str(x[1].get("id", ""))))
    out = []
    for score, rec in scored[:limit]:
        item = dict(rec)
        item["score"] = round(score, 1)
        out.append(item)
    return out


def make_snippet(text: str, query_tokens: list[str], width: int = 260) -> str:
    if not text:
        return ""
    flat = re.sub(r"\s+", " ", text).strip()
    low = flat.lower()
    pos = -1
    for t in query_tokens:
        if not t:
            continue
        i = low.find(t.lower())
        if i >= 0 and (pos < 0 or i < pos):
            pos = i
    if pos < 0:
        return flat[:width] + ("…" if len(flat) > width else "")
    start = max(0, pos - width // 3)
    end = min(len(flat), start + width)
    start = max(0, end - width)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(flat) else ""
    return prefix + flat[start:end].strip() + suffix


def _lang_match(passage: dict, language: str) -> bool:
    want = language.strip().lower()
    for key in ("lang", "translation_lang"):
        val = (passage.get(key) or "").lower()
        if want in [x.strip() for x in val.split(",") if x.strip()]:
            return True
    return False


class Granthakosha:
    """Client for the Granthakosha API v1 (local directory or HTTP base URL)."""

    def __init__(self, base: str | os.PathLike | None = None, timeout: float = 30.0):
        self.base = self._resolve_base(base)
        self.is_remote = self.base.startswith("http://") or self.base.startswith("https://")
        self.timeout = timeout
        self._cache: dict[str, Any] = {}
        self._passages_cache: list[dict] | None = None
        self._passage_fold_cache: list[tuple[dict, str]] | None = None
        self._search_cache: dict[str, list[dict]] | None = None
        self._lookups: dict[str, dict] | None = None

    @staticmethod
    def _resolve_base(base) -> str:
        if base is None or str(base).strip() == "":
            env = os.environ.get("GRANTHAKOSHA_API")
            if env:
                base = env
            elif (DEFAULT_API_DIR / "index.json").exists():
                base = str(DEFAULT_API_DIR)
            elif (AGENT_DIR / "api" / "v1-fixtures" / "index.json").exists():
                base = str(AGENT_DIR / "api" / "v1-fixtures")
            elif (DEFAULT_FIXTURES_DIR / "index.json").exists():
                base = str(DEFAULT_FIXTURES_DIR)
            else:
                raise FileNotFoundError(
                    "No Granthakosha API found. Run `python agent/api/build_api.py` first "
                    "or pass base=<directory or URL>."
                )
        s = str(base).strip()
        if s.startswith("http://") or s.startswith("https://"):
            return s.rstrip("/")
        p = Path(s).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"API path not found: {p}")
        return str(p)

    @property
    def is_fixture(self) -> bool:
        try:
            return bool(self.index().get("fixture"))
        except Exception:
            return False

    def _url(self, name: str) -> str:
        quoted = "/".join(urllib.parse.quote(part, safe="") for part in name.split("/"))
        return f"{self.base}/{quoted}"

    def _load(self, name: str):
        if name in self._cache:
            return self._cache[name]
        if self.is_remote:
            url = self._url(name)
            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    raise FileNotFoundError(name) from exc
                raise
        else:
            path = Path(self.base) / name
            if not path.is_file():
                raise FileNotFoundError(name)
            data = json.loads(path.read_text(encoding="utf-8"))
        self._cache[name] = data
        return data

    def _iter_passages(self) -> Iterator[dict]:
        if self.is_remote:
            url = self._url("passages.jsonl")
            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                    for raw in resp:
                        line = raw.decode("utf-8").strip()
                        if line:
                            yield json.loads(line)
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    return
                raise
        else:
            path = Path(self.base) / "passages.jsonl"
            if not path.is_file():
                return
            with path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        yield json.loads(line)

    def _all_passages(self) -> list[dict]:
        if self._passages_cache is None:
            self._passages_cache = list(self._iter_passages())
        return self._passages_cache

    def _search_index(self) -> dict:
        if self._search_cache is None:
            self._search_cache = self._load("search-index.json")
        return self._search_cache

    def _get_lookups(self) -> dict:
        if self._lookups is None:
            self._lookups = {
                "works": {w["id"]: w for w in self._load("works-index.json")},
                "editions": {e["id"]: e for e in self._load("editions-index.json")},
                "persons": {p["id"]: p for p in self._load("persons.json")},
            }
        return self._lookups

    # ---------- metadata ----------
    def index(self) -> dict:
        return self._load("index.json")

    def stats(self) -> dict:
        return self._load("stats.json")

    def categories(self) -> dict:
        return self._load("categories.json")

    # ---------- works ----------
    def works(self, category: str | None = None, subcategory: str | None = None,
              status: str | None = None) -> list[dict]:
        items = self._load("works-index.json")
        out = []
        for w in items:
            if category and (w.get("category") or "unclassified") != category:
                continue
            if subcategory and (w.get("subcategory") or "") != subcategory:
                continue
            if status and (w.get("status") or "") != status:
                continue
            out.append(w)
        return out

    def work(self, work_id: str, passages_limit: int | None = None) -> dict:
        wid = str(work_id).strip()
        index = self._load("works-index.json")
        entry = next((w for w in index if w["id"] == wid), None)
        if entry is None:
            entry = next((w for w in index if w["id"].lower() == wid.lower()), None)
        if entry is None:
            sugg = search_records(wid, self._search_index().get("works", []), WORK_FIELDS, 5)
            raise NotFound(f"work not found: {wid}", [
                {"id": s["id"], "title": s.get("title_en") or s.get("title_translit")} for s in sugg
            ])
        fname = entry.get("file") or entry["id"]
        detail = self._load(f"works/{fname}.json")
        if passages_limit is not None:
            detail = dict(detail)
            detail["passages"] = (detail.get("passages") or [])[:max(0, int(passages_limit))]
        return detail

    # ---------- editions ----------
    def editions(self, work_id: str | None = None) -> list[dict]:
        items = self._load("editions-index.json")
        if work_id:
            return [e for e in items if e.get("work_id") == work_id]
        return items

    def edition(self, edition_id: str) -> dict:
        eid = str(edition_id).strip()
        items = self._load("editions.json")
        ed = next((e for e in items if e["id"] == eid), None)
        if ed is None:
            ed = next((e for e in items if e["id"].lower() == eid.lower()), None)
        if ed is None:
            sugg = search_records(eid, self._search_index().get("editions", []), EDITION_FIELDS, 5)
            raise NotFound(f"edition not found: {eid}", [
                {"id": s["id"], "title": s.get("title")} for s in sugg
            ])
        work = None
        if ed.get("work_id"):
            try:
                work = self.work(ed["work_id"], passages_limit=0).get("work")
            except NotFound:
                work = None
        lineage = [l for l in self._load("lineage.json") if l.get("evidence_edition_id") == ed["id"]]
        return {"edition": ed, "work": work, "lineage": lineage}

    # ---------- persons ----------
    def persons(self) -> list[dict]:
        return self._load("persons.json")

    def person(self, person_id: str) -> dict:
        pid = str(person_id).strip()
        persons = self._load("persons.json")
        p = next((x for x in persons if x["id"] == pid), None)
        if p is None:
            p = next((x for x in persons if x["id"].lower() == pid.lower()), None)
        if p is None:
            sugg = search_records(pid, self._search_index().get("persons", []), PERSON_FIELDS, 5)
            raise NotFound(f"person not found: {pid}", [
                {"id": s["id"], "name": s.get("name")} for s in sugg
            ])
        lookups = self._get_lookups()
        works = [w for w in self._load("works-index.json") if w.get("author_id") == p["id"]]
        editions = [e for e in self._load("editions-index.json") if e.get("author_id") == p["id"]]
        lineage = [
            l for l in self._load("lineage.json")
            if (l.get("from_type") == "person" and l.get("from_id") == p["id"])
            or (l.get("to_type") == "person" and l.get("to_id") == p["id"])
        ]
        edges = self._resolve_edges(lineage, lookups)
        guru = [{"id": g, "name": (lookups["persons"].get(g) or {}).get("name", g)} for g in (p.get("guru_ids") or [])]
        shishya = [{"id": s, "name": (lookups["persons"].get(s) or {}).get("name", s)} for s in (p.get("shishya_ids") or [])]
        return {**p, "works": works, "editions": editions, "lineage": edges, "guru": guru, "shishya": shishya}

    # ---------- topics ----------
    def topics(self, type: str | None = None, query: str | None = None) -> list[dict]:
        data = self._load("topics.json")
        topics = data.get("topics", [])
        if type:
            topics = [t for t in topics if (t.get("type") or "") == type]
        if query:
            topics = search_records(query, topics, TOPIC_FIELDS, limit=max(1, len(topics)))
        return topics

    def topic(self, topic_id: str) -> dict:
        tid = str(topic_id).strip()
        data = self._load("topics.json")
        topics = data.get("topics", [])
        t = next((x for x in topics if x["id"] == tid), None)
        if t is None:
            t = next((x for x in topics if x["id"].lower() == tid.lower()), None)
        if t is None:
            matches = search_records(tid, topics, TOPIC_FIELDS, 5)
            exact = [
                m for m in matches
                if fold(m.get("name")) == fold(tid)
                or any(fold(a) == fold(tid) for a in (m.get("aliases") or []))
            ]
            if len(exact) == 1:
                t = exact[0]
            else:
                raise NotFound(f"topic not found: {tid}", [
                    {"id": m["id"], "name": m.get("name")} for m in matches
                ])
        try:
            return self._load(f"topics/{t['id']}.json")
        except FileNotFoundError:
            edges = data.get("topic_edges", [])
            related = []
            for e in edges:
                if e.get("from_topic_id") == t["id"]:
                    related.append({"id": e.get("to_topic_id"), "relation": e.get("relation"), "direction": "out", "confidence": e.get("confidence")})
                elif e.get("to_topic_id") == t["id"]:
                    related.append({"id": e.get("from_topic_id"), "relation": e.get("relation"), "direction": "in", "confidence": e.get("confidence")})
            return {"topic": t, "related": related, "works": [], "mention_count": 0, "works_count": 0}

    # ---------- lineage ----------
    def _resolve_edges(self, edges: list[dict], lookups: dict | None = None) -> list[dict]:
        lookups = lookups or self._get_lookups()
        persons = lookups["persons"]
        works = lookups["works"]

        def label(t, i):
            if t == "person":
                x = persons.get(i)
                return x.get("name") if x else i
            if t == "work":
                x = works.get(i)
                return (x.get("title_en") or x.get("title_translit")) if x else i
            return i

        out = []
        for l in edges:
            item = dict(l)
            item["from_label"] = label(l.get("from_type"), l.get("from_id"))
            item["to_label"] = label(l.get("to_type"), l.get("to_id"))
            out.append(item)
        return out

    def _node(self, ntype: str, nid: str, lookups: dict) -> dict:
        if ntype == "person":
            p = lookups["persons"].get(nid)
            return {"type": ntype, "id": nid, "label": p.get("name") if p else nid, "api_path": "persons.json"}
        if ntype == "work":
            w = lookups["works"].get(nid)
            return {
                "type": ntype, "id": nid,
                "label": (w.get("title_en") or w.get("title_translit")) if w else nid,
                "api_path": w.get("api_path") if w else None,
            }
        return {"type": ntype, "id": nid, "label": nid, "api_path": None}

    def lineage(self, entity_id: str | None = None, type: str | None = None,
                relation: str | None = None, depth: int = 1, limit: int = 500) -> dict:
        edges_all = self._load("lineage.json")
        counts: dict[str, int] = {}
        for l in edges_all:
            r = l.get("relation") or "unknown"
            counts[r] = counts.get(r, 0) + 1
        lookups = self._get_lookups()
        if not entity_id:
            edges = edges_all
            if relation:
                edges = [l for l in edges if l.get("relation") == relation]
            if type and type != "auto":
                edges = [l for l in edges if l.get("from_type") == type or l.get("to_type") == type]
            total = len(edges)
            edges = edges[:max(1, int(limit))]
            return {"relation": relation, "type": None if type == "auto" else type, "total": total,
                    "edges": self._resolve_edges(edges, lookups), "counts_by_relation": counts}

        eid = str(entity_id).strip()
        etype = type
        if not etype or etype == "auto":
            if eid in lookups["persons"]:
                etype = "person"
            elif eid in lookups["works"]:
                etype = "work"
            else:
                pid = next((k for k in lookups["persons"] if k.lower() == eid.lower()), None)
                wid = next((k for k in lookups["works"] if k.lower() == eid.lower()), None)
                if pid:
                    eid, etype = pid, "person"
                elif wid:
                    eid, etype = wid, "work"
                else:
                    sugg = search_records(eid, self._search_index().get("works", []), WORK_FIELDS, 3)
                    sugg += search_records(eid, self._search_index().get("persons", []), PERSON_FIELDS, 3)
                    raise NotFound(f"entity not found: {eid}", [
                        {"id": s["id"], "label": s.get("title_en") or s.get("title_translit") or s.get("name")} for s in sugg
                    ])
        start = (etype, eid)
        visited = {start}
        frontier = [start]
        collected = []
        seen_edges = set()
        max_depth = max(1, min(int(depth or 1), 3))
        for _ in range(max_depth):
            next_frontier = []
            for t, i in frontier:
                for l in edges_all:
                    if relation and l.get("relation") != relation:
                        continue
                    if (l.get("from_type"), l.get("from_id")) == (t, i):
                        other = (l.get("to_type"), l.get("to_id"))
                    elif (l.get("to_type"), l.get("to_id")) == (t, i):
                        other = (l.get("from_type"), l.get("from_id"))
                    else:
                        continue
                    if l.get("id") not in seen_edges:
                        seen_edges.add(l.get("id"))
                        collected.append(l)
                    if other not in visited:
                        visited.add(other)
                        next_frontier.append(other)
            frontier = next_frontier
            if not frontier:
                break
        total = len(collected)
        collected = collected[:max(1, int(limit))]
        nodes = [self._node(t, i, lookups) for (t, i) in sorted(visited)]
        return {"id": eid, "type": etype, "total": total, "nodes": nodes,
                "edges": self._resolve_edges(collected, lookups), "counts_by_relation": counts}

    # ---------- versions ----------
    def versions(self, work_id: str | None = None) -> list[dict]:
        items = self._load("versions.json")
        if work_id:
            return [v for v in items if v.get("work_id") == work_id]
        return items

    # ---------- categories ----------
    def list_category(self, category: str | None = None, subcategory: str | None = None,
                      limit: int = 50, offset: int = 0) -> dict:
        if not category:
            return self._load("categories.json")
        works = self._load("works-index.json")
        in_cat = [w for w in works if (w.get("category") or "unclassified") == category]
        subs: dict[str, int] = {}
        for w in in_cat:
            s = w.get("subcategory") or ""
            if s:
                subs[s] = subs.get(s, 0) + 1
        items = in_cat
        if subcategory:
            items = [w for w in items if (w.get("subcategory") or "") == subcategory]
        items = sorted(items, key=lambda w: (0 if w.get("status") == "canonical" else 1,
                                             -(w.get("editions") or 0), w["id"]))
        total = len(items)
        page = items[offset: offset + limit] if limit else items[offset:]
        return {
            "category": category, "subcategory": subcategory, "total": total, "offset": offset,
            "works": page,
            "subcategories": [{"id": k, "works": v} for k, v in sorted(subs.items(), key=lambda kv: (-kv[1], kv[0]))],
        }

    # ---------- search ----------
    def search(self, query: str, type: str = "all", category: str | None = None,
               limit: int = 10) -> dict:
        idx = self._search_index()
        types = ["works", "topics", "persons", "editions"] if type in (None, "", "all") else [type]
        field_map = {"works": WORK_FIELDS, "topics": TOPIC_FIELDS, "persons": PERSON_FIELDS, "editions": EDITION_FIELDS}
        results = {}
        for t in types:
            if t not in idx or t not in field_map:
                continue
            prefilter = None
            if t == "works" and category:
                prefilter = lambda r, c=category: (r.get("category") or "unclassified") == c
            results[t] = search_records(query, idx[t], field_map[t], limit, prefilter=prefilter)
        lookups = self._get_lookups()
        topic_counts = {t["id"]: t.get("works_count", 0) for t in self._load("topics.json").get("topics", [])}
        for w in results.get("works", []):
            wi = lookups["works"].get(w["id"], {})
            w["editions"] = wi.get("editions", 0)
            w["passages"] = wi.get("passages", 0)
        for t in results.get("topics", []):
            t["works_count"] = topic_counts.get(t["id"], 0)
        return {"query": query, "type": type or "all", "category": category,
                "results": results, "counts": {k: len(v) for k, v in results.items()}}

    def search_text(self, query: str, work_id: str | None = None, edition_id: str | None = None,
                    language: str | None = None, limit: int = 10) -> dict:
        q_tokens = tokens(query)
        if not q_tokens:
            return {"query": query, "index": "scan", "total_matched": 0, "hits": []}
        q_phrase = " ".join(q_tokens)
        if self._passage_fold_cache is None:
            cache = []
            for p in self._all_passages():
                raw = ((p.get("text") or "") + " " + (p.get("translation") or "")).lower()
                blob = fold(raw) if _LATIN_DIACRITIC_RE.search(raw) else _fold_pairs(raw)
                cache.append((p, blob))
            self._passage_fold_cache = cache
        lookups = self._get_lookups()
        works = lookups["works"]
        editions = lookups["editions"]
        raw_tokens = [t for t in re.split(r"[\W_]+", query, flags=re.UNICODE) if t]
        matched = 0
        heap: list[tuple[float, str, dict]] = []
        for p, blob in self._passage_fold_cache:
            if work_id and p.get("work_id") != work_id:
                continue
            if edition_id and p.get("edition_id") != edition_id:
                continue
            if language and not _lang_match(p, language):
                continue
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
        hits = []
        for score, _, p in sorted(heap, key=lambda x: (-x[0], x[1])):
            w = works.get(p.get("work_id")) or {}
            e = editions.get(p.get("edition_id")) or {}
            hits.append({
                **p,
                "snippet": make_snippet(p.get("text") or p.get("translation") or "", q_tokens + raw_tokens),
                "work_title": w.get("title_en") or w.get("title_translit"),
                "edition_title": e.get("title"),
                "score": score,
                "api_path": w.get("api_path"),
            })
        return {"query": query, "index": "scan", "total_matched": matched, "hits": hits}

    # ---------- passages ----------
    def passages(self, edition_id: str | None = None, work_id: str | None = None,
                 location: str | None = None, limit: int | None = None) -> list[dict]:
        out = []
        for p in self._iter_passages():
            if edition_id and p.get("edition_id") != edition_id:
                continue
            if work_id and p.get("work_id") != work_id:
                continue
            if location is not None and str(p.get("location") or "") != str(location):
                continue
            out.append(p)
            if limit and len(out) >= limit:
                break
        return out

    def _passage_result(self, p: dict, max_chars: int = 1200) -> dict:
        lookups = self._get_lookups()
        w = lookups["works"].get(p.get("work_id")) or {}
        e = lookups["editions"].get(p.get("edition_id")) or {}
        out = dict(p)
        text = out.get("text") or ""
        translation = out.get("translation") or ""
        if max_chars and len(text) > max_chars:
            out["text"] = text[:max_chars] + "…"
            out["text_truncated"] = True
        if max_chars and len(translation) > max_chars:
            out["translation"] = translation[:max_chars] + "…"
            out["translation_truncated"] = True
        out["work"] = {
            "id": w.get("id"), "title_sa": w.get("title_sa"), "title_translit": w.get("title_translit"),
            "title_en": w.get("title_en"), "category": w.get("category"), "subcategory": w.get("subcategory"),
            "api_path": w.get("api_path"),
        }
        out["edition"] = {
            "id": e.get("id"), "title": e.get("title"), "type": e.get("type"), "year": e.get("year"),
            "language": e.get("language"), "source": e.get("source"), "source_url": e.get("source_url"),
        }
        return out

    def random_passage(self, work_id: str | None = None, edition_id: str | None = None,
                       topic: str | None = None, language: str | None = None,
                       seed: int | None = None, max_chars: int = 1200) -> dict:
        work_ids = None
        if topic:
            t = self.topic(topic)
            work_ids = {w["id"] for w in t.get("works", [])}
            if not work_ids:
                raise NotFound(f"no works are tagged with topic '{topic}' in this dataset")
        candidates = []
        for p in self._all_passages():
            if work_id and p.get("work_id") != work_id:
                continue
            if edition_id and p.get("edition_id") != edition_id:
                continue
            if work_ids is not None and p.get("work_id") not in work_ids:
                continue
            if language and not _lang_match(p, language):
                continue
            candidates.append(p)
        if not candidates:
            raise NotFound("no passages match the given filters")
        rng = random.Random(seed) if seed is not None else random.SystemRandom()
        return self._passage_result(rng.choice(candidates), max_chars=max_chars)


Client = Granthakosha
