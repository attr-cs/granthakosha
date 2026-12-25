#!/usr/bin/env python3
"""Dedupe + group normalized editions into works; build persons, lineage, versions.

Rules (master plan):
- Canonical seed (data/canon/*.yaml) wins: editions matching a canonical work alias are linked to it.
- Exact duplicates (same normalized title + author + pages + year + type, or same file hash)
  are flagged duplicate_of; the best copy stays primary.
- Fuzzy grouping merges provisional works only when base title similarity >= 0.93 AND
  type/author/commentator/translator agree; ambiguous cases stay separate provisional works
  (never a silent merge).
- Commentary editions become commentary works (parent_work_id = base work) with a
  commentary_on lineage edge; translations stay editions of the base work.
- Unknown stays unknown: no invented dates or authors.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CANON, ROOT, clean_text, get_db, load_json, now_iso, save_json, slugify, strip_diacritics,
)

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


def short_hash(s: str, n: int = 6) -> str:
    return hashlib.sha1(s.encode("utf-8", errors="replace")).hexdigest()[:n]


def compact(s: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f]", "", strip_diacritics(s or "").lower())


def load_yaml_list(path: Path, keys: tuple[str, ...]) -> list[dict]:
    if not path.exists() or yaml is None:
        return []
    try:
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"  WARN could not parse {path.name}: {e}")
        return []
    if d is None:
        return []
    if isinstance(d, list):
        return [x for x in d if isinstance(x, dict)]
    if isinstance(d, dict):
        for k in keys:
            if isinstance(d.get(k), list):
                return [x for x in d[k] if isinstance(x, dict)]
        # dict keyed by id
        out = []
        for k, v in d.items():
            if isinstance(v, dict):
                v = dict(v)
                v.setdefault("id", k)
                out.append(v)
        return out
    return []


def jdump(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------------------
# Canon seed
# ---------------------------------------------------------------------------

def load_canon(conn) -> tuple[dict, dict]:
    """Insert canon works/persons/lineage/versions; return (alias_map, canon_works)."""
    alias_map: dict[str, str] = {}
    canon_works: dict[str, dict] = {}
    now = now_iso()

    works = load_yaml_list(CANON / "works.yaml", ("works", "items"))
    for w in works:
        wid = str(w.get("id") or slugify(w.get("title_en") or w.get("title_translit") or w.get("title_sa") or "work"))
        w = dict(w)
        w["id"] = wid
        canon_works[wid] = w
        conn.execute(
            """INSERT INTO works(id, title_sa, title_translit, title_en, aliases, category, subcategory, tradition,
                 language, script, period_traditional, period_scholarly, author_id, parent_work_id, part_of_work_id,
                 description, status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET
                 title_sa=excluded.title_sa, title_translit=excluded.title_translit, title_en=excluded.title_en,
                 aliases=excluded.aliases, category=excluded.category, subcategory=excluded.subcategory,
                 tradition=excluded.tradition, language=excluded.language, script=excluded.script,
                 period_traditional=excluded.period_traditional, period_scholarly=excluded.period_scholarly,
                 author_id=excluded.author_id, parent_work_id=excluded.parent_work_id,
                 part_of_work_id=excluded.part_of_work_id, description=excluded.description,
                 status='canonical', updated_at=excluded.updated_at""",
            (
                wid, w.get("title_sa"), w.get("title_translit"), w.get("title_en"), jdump(w.get("aliases")),
                w.get("category"), w.get("subcategory"), jdump(w.get("tradition")), w.get("language"),
                w.get("script"), w.get("period_traditional"), w.get("period_scholarly"),
                w.get("author_id") or (slugify(w["author"]) if w.get("author") else None),
                w.get("parent_work_id"), w.get("part_of_work_id"), w.get("description"), "canonical", now, now,
            ),
        )
        keys = [wid, w.get("title_sa"), w.get("title_translit"), w.get("title_en")]
        for a in (w.get("aliases") or []):
            keys.append(a)
        for k in keys:
            if not k:
                continue
            ck = compact(str(k))
            if len(ck) >= 3:
                alias_map.setdefault(ck, wid)
            # also without trailing "a"/"am" transliteration variants
            if len(ck) >= 6 and ck[-1] in "a":
                alias_map.setdefault(ck[:-1], wid)
    conn.commit()

    persons = load_yaml_list(CANON / "persons.yaml", ("persons", "items"))
    for p in persons:
        pid = str(p.get("id") or slugify(p.get("name") or "person"))
        conn.execute(
            """INSERT INTO persons(id, name, aliases, roles, dates, tradition, bio, guru_ids, shishya_ids, source_url)
               VALUES (?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name, aliases=excluded.aliases, roles=excluded.roles,
                 dates=excluded.dates, tradition=excluded.tradition, bio=excluded.bio,
                 guru_ids=excluded.guru_ids, shishya_ids=excluded.shishya_ids, source_url=excluded.source_url""",
            (
                pid, p.get("name") or pid, jdump(p.get("aliases")), jdump(p.get("roles")), p.get("dates"),
                p.get("tradition"), p.get("bio"), jdump(p.get("guru_ids")), jdump(p.get("shishya_ids")),
                p.get("source_url"),
            ),
        )
    conn.commit()

    edges = load_yaml_list(CANON / "lineage.yaml", ("edges", "lineage", "items"))
    for i, e in enumerate(edges):
        eid = str(e.get("id") or f"canon:{short_hash(json.dumps(e, sort_keys=True), 10)}")
        conn.execute(
            """INSERT OR IGNORE INTO lineage_edges(id, from_type, from_id, to_type, to_id, relation,
                 evidence_edition_id, evidence_quote, source_url, confidence) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                eid, e.get("from_type"), e.get("from_id"), e.get("to_type"), e.get("to_id"), e.get("relation"),
                e.get("evidence_edition_id"), e.get("evidence_quote"), e.get("source_url"),
                e.get("confidence") or "medium",
            ),
        )
    conn.commit()

    versions = load_yaml_list(CANON / "versions.yaml", ("versions", "items"))
    for i, v in enumerate(versions):
        vid = str(v.get("id") or f"canon:{short_hash(json.dumps(v, sort_keys=True), 10)}")
        conn.execute(
            """INSERT OR IGNORE INTO versions(id, work_id, edition_id, seq, date_label, date_start, date_end,
                 event, actor_id, notes, source_url) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                vid, v.get("work_id"), v.get("edition_id"), v.get("seq"), v.get("date_label"),
                str(v.get("date_start")) if v.get("date_start") is not None else None,
                str(v.get("date_end")) if v.get("date_end") is not None else None,
                v.get("event"), v.get("actor_id"), v.get("notes"), v.get("source_url"),
            ),
        )
    conn.commit()
    print(f"canon: {len(canon_works)} works, {len(persons)} persons, {len(edges)} lineage edges, {len(versions)} versions")
    return alias_map, canon_works


# ---------------------------------------------------------------------------
# Persons registry
# ---------------------------------------------------------------------------

ORG_RE = re.compile(
    r"\b(press|society|institute|university|department|government|committee|board|academy|library|museum|"
    r"office|limited|ltd|publishing|publications?|books?|book depot|sahitya|parishad|samiti|sabha|trust|"
    r"mission|ashram|math|mutt|temple|college|school|association|council|bureau|survey|ministry|division|"
    r"branch|series|editors?|compiler|publisher|anonymous|unknown|various|editor|author|translator|director|"
    r"superintendent|manager|secretary|proprietor|arranged|compiled|translated|edited|introduction|foreword|"
    r"preface|notes|commentary|illustrated|volume|vol\.?|part|no\.?\s*\d|bros|brothers|company|co\.?|sons|"
    r"depot|house|works|agency|agents|booksellers?|stationers?|printers?|lithograph|photograph|"
    r"madras|bombay|calcutta|delhi|india|indian|bengal|punjab|madras presidency)\b",
    re.I,
)
GENERIC_NAMES = {
    "various", "unknown", "anonymous", "editor", "author", "translator", "compiler", "publisher",
    "editors", "authors", "translators", "compilers", "none", "na", "n a", "not known", "unidentified",
    "sanskrit", "hindi", "english", "india", "indian", "government", "central government", "state government",
}


class Persons:
    def __init__(self, conn):
        self.conn = conn
        self.cache: dict[str, str] = {}
        self.rows: dict[str, dict] = {}
        for r in conn.execute("SELECT id, name, aliases, roles, source_url FROM persons"):
            self.cache[compact(r["name"])] = r["id"]
            self.rows[r["id"]] = {
                "name": r["name"], "aliases": json.loads(r["aliases"]) if r["aliases"] else [],
                "roles": set(json.loads(r["roles"]) if r["roles"] else []), "source_url": r["source_url"],
            }

    def get(self, name: str | None, role: str | None = None) -> str | None:
        if not name:
            return None
        name = clean_text(name)
        key = compact(name)
        pid = self.cache.get(key)
        if pid:
            if role:
                self.rows[pid]["roles"].add(role)
            return pid
        if len(name) < 3 or len(name) > 70:
            return None
        if not re.search(r"[A-Za-z\u0900-\u097f]", name):
            return None
        if re.search(r"\d", name):
            return None
        low = name.lower().strip(" .,:;-")
        if low in GENERIC_NAMES:
            return None
        if ORG_RE.search(name):
            return None
        if len(low.split()) > 6:
            return None
        if not pid:
            pid = slugify(name, 60)
            base = pid
            n = 2
            while pid in self.rows and compact(self.rows[pid]["name"]) != key:
                pid = f"{base}-{n}"
                n += 1
            self.cache[key] = pid
            self.rows.setdefault(pid, {"name": name, "aliases": [], "roles": set(), "source_url": None})
            if name != self.rows[pid]["name"] and name not in self.rows[pid]["aliases"]:
                self.rows[pid]["aliases"].append(name)
        if role:
            self.rows[pid]["roles"].add(role)
        return pid

    def flush(self) -> None:
        for pid, r in self.rows.items():
            self.conn.execute(
                """INSERT INTO persons(id, name, aliases, roles, dates, tradition, bio, guru_ids, shishya_ids, source_url)
                   VALUES (?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET aliases=excluded.aliases, roles=excluded.roles""",
                (
                    pid, r["name"], json.dumps(r["aliases"], ensure_ascii=False),
                    json.dumps(sorted(r["roles"]), ensure_ascii=False), None, None, None, None, None, r["source_url"],
                ),
            )
        self.conn.commit()


# ---------------------------------------------------------------------------
# Main grouping
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-relevance", type=int, default=3)
    args = ap.parse_args()
    t0 = time.time()
    conn = get_db()
    alias_map, canon_works = load_canon(conn)
    persons = Persons(conn)
    now = now_iso()

    # Reset derived state (idempotent re-runs)
    conn.execute("DELETE FROM lineage_edges WHERE id LIKE 'meta:%'")
    conn.execute("DELETE FROM versions WHERE id LIKE 'meta:%'")
    conn.execute("UPDATE editions SET work_id=NULL, duplicate_of=NULL, author_id=NULL")
    conn.execute("DELETE FROM works WHERE status='provisional'")
    conn.commit()

    # Provisional works registry
    prov_works: dict[str, dict] = {}
    # base compact -> work id (for commentary parent lookup)
    base_to_work: dict[str, str] = {}
    for ck, wid in alias_map.items():
        base_to_work.setdefault(ck, wid)

    def make_prov_work(wkey: str, base: str, etype: str, cat: str, sub: str | None,
                       author: str | None, commentator: str | None, translator: str | None,
                       title: str, title_sa: str | None, title_translit: str | None,
                       language: str | None, script: str | None, parent_id: str | None = None) -> str:
        if wkey in prov_works:
            return prov_works[wkey]["id"]
        if etype == "commentary" and commentator:
            wid = f"w-{slugify(base, 40)}-comm-{slugify(commentator, 24)}-{short_hash(wkey)}"
            title_en = f"{base.title() if base.isascii() else base} — commentary by {commentator}"
            category, subcat = "bhashya", None
        else:
            wid = f"w-{slugify(base or title, 48)}-{short_hash(wkey)}"
            title_en = title
            category, subcat = cat, sub
        rec = {
            "id": wid, "title_sa": title_sa, "title_translit": title_translit, "title_en": title_en,
            "aliases": [], "category": category, "subcategory": subcat, "tradition": None,
            "language": language, "script": script, "period_traditional": None, "period_scholarly": None,
            "author_id": None, "parent_work_id": parent_id, "part_of_work_id": None, "description": None,
            "status": "provisional", "created_at": now, "updated_at": now,
            "_base": base, "_type": etype, "_author": author, "_commentator": commentator,
            "_translator": translator, "_wkey": wkey, "_count": 0,
        }
        prov_works[wkey] = rec
        return wid

    def match_canon(base: str) -> str | None:
        ck = compact(base)
        if not ck:
            return None
        if ck in alias_map:
            return alias_map[ck]
        if len(ck) >= 6 and ck.endswith("a") and ck[:-1] in alias_map:
            return alias_map[ck[:-1]]
        if len(ck) >= 6 and (ck + "a") in alias_map:
            return alias_map[ck + "a"]
        # "srimad bhagavad gita" -> "bhagavad gita" (leading honorific already stripped in base_title)
        return None

    # Stream editions ordered by work_key
    cur = conn.execute(
        """SELECT e.id, e.title, e.type, e.year, e.pages, e.language, e.script, e.source, e.source_url,
                  e.download_url, e.file_sha256, e.metadata_json,
                  n.relevance, n.category, n.subcategory, n.base_title, n.work_key, n.author_name,
                  n.commentator, n.translator, n.editor_name, n.title_sa, n.title_translit, n.title_en
           FROM editions e JOIN norm_meta n ON n.edition_id = e.id
           WHERE n.relevance >= ?
           ORDER BY n.work_key, n.relevance DESC, e.id""",
        (args.min_relevance,),
    )

    ed_updates: list[tuple] = []
    work_edits: dict[str, list[tuple]] = defaultdict(list)  # work_id -> [(edition_id, ...)]
    lineage_rows: list[tuple] = []
    version_rows: list[tuple] = []
    dup_groups: dict[tuple, list[dict]] = defaultdict(list)
    n_rows = 0
    cur_wkey = None
    group: list[dict] = []

    def flush_group(rows: list[dict]) -> None:
        if not rows:
            return
        nonlocal n_rows
        n_rows += len(rows)
        # Representative fields
        first = rows[0]
        base = first["base_title"] or ""
        wkey = first["work_key"]
        etype = first["type"]
        cat = first["category"] or "other"
        sub = first["subcategory"]
        # majority category among rows (prefer non-other)
        cats = Counter((r["category"], r["subcategory"]) for r in rows if r["category"] and r["category"] not in ("other", "unclassified"))
        if cats:
            (cat, sub), _ = cats.most_common(1)[0]
        author = first["author_name"]
        commentator = first["commentator"]
        translator = first["translator"]
        langs = Counter(r["language"] for r in rows if r["language"])
        lang = langs.most_common(1)[0][0] if langs else None
        scripts = Counter(r["script"] for r in rows if r["script"])
        script = scripts.most_common(1)[0][0] if scripts else None
        title_sa = next((r["title_sa"] for r in rows if r["title_sa"]), None)
        title_translit = next((r["title_translit"] for r in rows if r["title_translit"]), None)
        title_en = next((r["title_en"] for r in rows if r["title_en"]), None)

        canon_id = match_canon(base)
        base_work_id = canon_id
        if not base_work_id and base:
            base_work_id = base_to_work.get(compact(base))

        # Commentary work (separate work with parent = base work)
        if etype == "commentary" and (commentator or author):
            who = commentator or author
            ckey = f"comm::{compact(base)}::{compact(who)}"
            parent = base_work_id
            if parent is None and base:
                # create/find a base provisional work for the parent
                bkey = f"base::{compact(base)}"
                parent = make_prov_work(bkey, base, "original", cat, sub, None, None, None,
                                        title_en or base, title_sa, title_translit, lang, script)
                base_to_work[compact(base)] = parent
            wid = make_prov_work(ckey, base, "commentary", "bhashya", None, author, who, translator,
                                 title_en or base, title_sa, title_translit, lang, script, parent_id=parent)
            pw = prov_works[ckey]
            pw["_count"] += len(rows)
            if parent:
                lineage_rows.append((
                    f"meta:comm:{short_hash(ckey + parent)}", "work", wid, "work", parent, "commentary_on",
                    rows[0]["id"], None, rows[0]["source_url"], "medium",
                ))
            if who:
                pid = persons.get(who, "commentator")
                if pid:
                    pw["author_id"] = pid
                    lineage_rows.append((
                        f"meta:cby:{short_hash(wid + pid)}", "work", wid, "person", pid, "commented_by",
                        rows[0]["id"], None, rows[0]["source_url"], "medium",
                    ))
            work_id = wid
        elif canon_id:
            work_id = canon_id
        else:
            wid = make_prov_work(wkey, base, etype, cat, sub, author, commentator, translator,
                                 title_en or base, title_sa, title_translit, lang, script)
            pw = prov_works[wkey]
            pw["_count"] += len(rows)
            if base:
                base_to_work.setdefault(compact(base), wid)
            if author:
                pid = persons.get(author, "author")
                if pid:
                    pw["author_id"] = pid
                    lineage_rows.append((
                        f"meta:aby:{short_hash(wid + pid)}", "work", wid, "person", pid, "authored_by",
                        rows[0]["id"], None, rows[0]["source_url"], "medium",
                    ))
            work_id = wid

        # Edition updates + duplicate keys + translation lineage
        for r in rows:
            author_pid = None
            if etype == "commentary" and (commentator or author):
                author_pid = persons.get(commentator or author, "commentator")
            elif author:
                author_pid = persons.get(author, "author")
            elif translator:
                author_pid = persons.get(translator, "translator")
            ed_updates.append((work_id, author_pid, r["id"]))
            if translator and work_id:
                tpid = persons.get(translator, "translator")
                if tpid:
                    lineage_rows.append((
                        f"meta:tby:{short_hash(work_id + tpid + r['id'])}", "work", work_id, "person", tpid,
                        "translated_by", r["id"], None, r["source_url"], "medium",
                    ))
            dkey = (
                compact(base), compact(author or ""), r["pages"], r["year"], etype,
                compact(commentator or ""), compact(translator or ""),
            )
            dup_groups[dkey].append(r)
            if r["year"]:
                version_rows.append((
                    f"meta:printed:{short_hash(r['id'])}", work_id, r["id"], None, str(r["year"]),
                    str(r["year"]), str(r["year"]), "printed", None,
                    f"edition published {r['year']}", r["source_url"],
                ))
            if r["source"] == "internet_archive":
                version_rows.append((
                    f"meta:digitized:{short_hash(r['id'])}", work_id, r["id"], None, None, None, None,
                    "digitized", None, "Internet Archive scan", r["source_url"],
                ))

    for row in cur:
        r = dict(row)
        if r["work_key"] != cur_wkey:
            flush_group(group)
            group = []
            cur_wkey = r["work_key"]
        group.append(r)
    flush_group(group)
    print(f"grouped {n_rows:,} relevant editions into {len(prov_works):,} provisional works in {time.time()-t0:.0f}s", flush=True)

    # ---- Fuzzy merge of provisional works (conservative, blocked by type + people) ----
    merged = 0
    by_block: dict[tuple, list[dict]] = defaultdict(list)
    for pw in prov_works.values():
        ck = compact(pw["_base"])
        if len(ck) >= 5:
            key = (
                ck[:3], pw["_type"], compact(pw["_author"] or ""),
                compact(pw["_commentator"] or ""), compact(pw["_translator"] or ""),
            )
            by_block[key].append(pw)
    parent_map: dict[str, str] = {}

    def find_root(wid: str) -> str:
        while wid in parent_map:
            wid = parent_map[wid]
        return wid

    for block in by_block.values():
        if len(block) < 2:
            continue
        block.sort(key=lambda w: (-w["_count"], w["id"]))
        # 1) exact compact base duplicates (O(n))
        exact: dict[str, dict] = {}
        for w in block:
            ck = compact(w["_base"])
            if ck in exact:
                parent_map[w["id"]] = exact[ck]["id"]
                exact[ck]["_count"] += w["_count"]
                if w["title_en"] and w["title_en"] not in exact[ck]["aliases"] and len(exact[ck]["aliases"]) < 12:
                    exact[ck]["aliases"].append(w["title_en"])
                merged += 1
            else:
                exact[ck] = w
        reps = [w for w in block if w["id"] not in parent_map]
        if len(reps) > 300:
            continue  # too large for pairwise fuzzy; exact merges only
        # 2) near-identical base titles (ratio >= 0.93, length diff <= 3)
        for i in range(len(reps)):
            a = reps[i]
            if a["id"] in parent_map:
                continue
            ca = compact(a["_base"])
            for j in range(i + 1, len(reps)):
                b = reps[j]
                if b["id"] in parent_map:
                    continue
                cb = compact(b["_base"])
                if abs(len(ca) - len(cb)) > 3 or ca[0] != cb[0]:
                    continue
                if difflib.SequenceMatcher(None, ca, cb).ratio() >= 0.93:
                    parent_map[b["id"]] = a["id"]
                    a["_count"] += b["_count"]
                    if b["title_en"] and b["title_en"] not in a["aliases"] and len(a["aliases"]) < 12:
                        a["aliases"].append(b["title_en"])
                    merged += 1
    print(f"fuzzy merge: {merged} provisional works merged (threshold 0.93)", flush=True)

    # ---- Duplicate detection ----
    dup_updates: list[tuple] = []
    exact_dups = 0
    for dkey, rows in dup_groups.items():
        if len(rows) < 2:
            continue
        # primary: prefer non-IA, then has year, then smallest id
        rows_sorted = sorted(rows, key=lambda r: (r["source"] == "internet_archive", r["year"] is None, r["id"]))
        primary = rows_sorted[0]["id"]
        for r in rows_sorted[1:]:
            dup_updates.append((primary, r["id"]))
            exact_dups += 1
    # file hash duplicates
    hash_groups: dict[str, list[str]] = defaultdict(list)
    for r in conn.execute("SELECT id, file_sha256 FROM editions WHERE file_sha256 IS NOT NULL AND file_sha256 != ''"):
        hash_groups[r["file_sha256"]].append(r["id"])
    for h, ids in hash_groups.items():
        if len(ids) > 1:
            ids.sort()
            for other in ids[1:]:
                dup_updates.append((ids[0], other))
    print(f"duplicates: {exact_dups:,} exact metadata duplicates + hash duplicates flagged", flush=True)

    # ---- Write works ----
    def write_works() -> None:
        rows = []
        for pw in prov_works.values():
            if pw["id"] in parent_map:
                continue
            rows.append((
                pw["id"], pw["title_sa"], pw["title_translit"], pw["title_en"],
                json.dumps(pw["aliases"][:12], ensure_ascii=False), pw["category"], pw["subcategory"],
                pw["tradition"], pw["language"], pw["script"], pw["period_traditional"], pw["period_scholarly"],
                pw["author_id"], pw["parent_work_id"], pw["part_of_work_id"], pw["description"],
                "provisional", pw["created_at"], pw["updated_at"],
            ))
        conn.executemany(
            """INSERT INTO works(id, title_sa, title_translit, title_en, aliases, category, subcategory, tradition,
                 language, script, period_traditional, period_scholarly, author_id, parent_work_id, part_of_work_id,
                 description, status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET title_sa=excluded.title_sa, title_translit=excluded.title_translit,
                 title_en=excluded.title_en, aliases=excluded.aliases, category=excluded.category,
                 subcategory=excluded.subcategory, language=excluded.language, script=excluded.script,
                 author_id=excluded.author_id, parent_work_id=excluded.parent_work_id, updated_at=excluded.updated_at""",
            rows,
        )
    write_works()

    # Apply merge map to edition work_ids
    if parent_map:
        for wid, root in list(parent_map.items()):
            root = find_root(wid)
            conn.execute("UPDATE works SET parent_work_id=? WHERE parent_work_id=?", (root, wid))
            conn.execute("UPDATE lineage_edges SET from_id=? WHERE from_id=?", (root, wid))
            conn.execute("UPDATE lineage_edges SET to_id=? WHERE to_id=?", (root, wid))
            conn.execute("UPDATE versions SET work_id=? WHERE work_id=?", (root, wid))
        conn.commit()
        # rewrite ed_updates work ids
        ed_updates = [(find_root(w), a, e) if w in parent_map else (w, a, e) for (w, a, e) in ed_updates]

    # Apply edition updates in batches
    conn.executemany("UPDATE editions SET work_id=?, author_id=? WHERE id=?", ed_updates)
    conn.executemany("UPDATE editions SET duplicate_of=? WHERE id=?", dup_updates)
    conn.commit()
    print(f"editions updated: {len(ed_updates):,}; duplicates flagged: {len(dup_updates):,}", flush=True)

    # Lineage + versions (dedupe by id)
    conn.executemany(
        """INSERT OR IGNORE INTO lineage_edges(id, from_type, from_id, to_type, to_id, relation,
             evidence_edition_id, evidence_quote, source_url, confidence) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        lineage_rows,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO versions(id, work_id, edition_id, seq, date_label, date_start, date_end,
             event, actor_id, notes, source_url) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        version_rows,
    )
    conn.commit()

    # Sequence versions per work
    conn.execute("UPDATE versions SET seq = NULL")
    cur = conn.execute("SELECT id, work_id FROM versions ORDER BY work_id, COALESCE(date_start, '9999'), id")
    seq_map = []
    last_w, seq = None, 0
    for r in cur:
        if r["work_id"] != last_w:
            last_w, seq = r["work_id"], 0
        seq += 1
        seq_map.append((seq, r["id"]))
    conn.executemany("UPDATE versions SET seq=? WHERE id=?", seq_map)
    conn.commit()

    persons.flush()

    # ---- Ingest sibling lineage-extracted edges ----
    lin_path = ROOT / "data" / "lineage-extracted" / "edges.jsonl"
    n_lin = 0
    if lin_path.exists():
        rows = []
        for line in lin_path.open("r", encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            if str(e.get("person_quality") or "").lower() in ("junk", "low", "rejected", "bad", "invalid"):
                continue
            eid = str(e.get("id") or f"ext:{short_hash(json.dumps(e, sort_keys=True), 12)}")
            rows.append((
                eid, e.get("from_type"), e.get("from_id"), e.get("to_type"), e.get("to_id"), e.get("relation"),
                e.get("evidence_edition_id"), e.get("evidence_quote"), e.get("source_url"),
                e.get("confidence") or "medium",
            ))
        conn.executemany(
            """INSERT OR IGNORE INTO lineage_edges(id, from_type, from_id, to_type, to_id, relation,
                 evidence_edition_id, evidence_quote, source_url, confidence) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            rows,
        )
        conn.commit()
        n_lin = len(rows)
    print(f"lineage-extracted edges ingested: {n_lin}", flush=True)

    # Stats
    stats = {}
    for t in ("works", "editions", "persons", "lineage_edges", "versions"):
        stats[t] = conn.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
    stats["works_canonical"] = conn.execute("SELECT COUNT(*) c FROM works WHERE status='canonical'").fetchone()["c"]
    stats["works_provisional"] = conn.execute("SELECT COUNT(*) c FROM works WHERE status='provisional'").fetchone()["c"]
    stats["editions_linked"] = conn.execute("SELECT COUNT(*) c FROM editions WHERE work_id IS NOT NULL").fetchone()["c"]
    stats["editions_duplicates"] = conn.execute("SELECT COUNT(*) c FROM editions WHERE duplicate_of IS NOT NULL").fetchone()["c"]
    stats["at"] = now_iso()
    save_json(ROOT / "catalog" / "dedupe_stats.json", stats)
    print("dedupe stats:", json.dumps(stats))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
