#!/usr/bin/env python3
"""Write the JSON export contract to catalog/export/ for the site + downstream consumers.

Files:
  works.json, editions.json, persons.json, lineage.json, versions.json, stats.json
  topics.json (object: topics + topic_edges + work_topics/edition_topics + mention_counts)
  works/<work_id>.json (work + editions + versions + lineage + persons + passages index + topics)
  passages.jsonl (selected searchable passages for exported works)
  full/*.jsonl.gz (complete catalog dump, every row in the DB)
  SCHEMA.md (contract description)

The site builds one page per work/edition/person, so the top-level JSON files carry a
curated, deduplicated site catalog (canonical works + top provisional works by core-corpus
score); the complete catalog (all harvested editions) lives in the DB and in full/*.jsonl.gz.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CATALOG, EXPORT, ROOT, get_db, now_iso, save_json, slugify  # noqa: E402
from dedupe import GENERIC_NAMES, ORG_RE  # noqa: E402

CORE_PATTERNS = [
    ("bhagavad-gita", ["bhagavad gita", "bhagavadgita", "bhagavad-gita", "bhagwad gita", "srimad bhagavad gita", "gita"]),
    ("upanishads", ["upanishad", "upanisad", "isha upanishad", "kena upanishad", "katha upanishad", "prashna upanishad",
                    "mundaka upanishad", "mandukya upanishad", "aitareya upanishad", "taittiriya upanishad",
                    "chandogya upanishad", "brihadaranyaka upanishad", "shvetashvatara upanishad", "kaushitaki",
                    "maitrayani", "nrisimha tapaniya", "garbha upanishad", "sarvasara", "amritabindu", "tejobindu",
                    "yogatattva", "jabala", "paingala", "subala", "mantrika", "vajrasuchika", "maha upanishad"]),
    ("ramayana", ["ramayana", "ramayan", "valmiki ramayana", "ramayanam"]),
    ("mahabharata", ["mahabharata", "mahabharat", "mahabharatam"]),
    ("bhagavata-purana", ["bhagavata purana", "srimad bhagavatam", "bhagavatam", "bhagavata"]),
    ("puranas", ["purana", "puranas", "vishnu purana", "shiva purana", "devi bhagavata", "garuda purana",
                 "skanda purana", "padma purana", "markandeya purana", "linga purana", "kurma purana",
                 "matsya purana", "varaha purana", "vamana purana", "brahmanda purana", "brahma vaivarta",
                 "bhavishya purana", "narada purana", "agni purana", "brahma purana"]),
    ("vedas", ["rigveda", "rig veda", "rgveda", "yajurveda", "yajur veda", "samaveda", "sama veda",
               "atharvaveda", "atharva veda", "veda", "vedas", "samhita", "brahmana", "aranyaka"]),
    ("brahma-sutras", ["brahma sutra", "brahmasutra", "brahma-sutra", "vedanta sutra", "brahma sutras"]),
    ("yoga-sutras", ["yoga sutra", "yogasutra", "yoga-sutra", "patanjali yoga"]),
    ("manusmriti", ["manusmriti", "manu smriti", "laws of manu", "manava dharma", "manusmrti"]),
    ("ramcharitmanas", ["ramcharitmanas", "ramcharit manas"]),
    ("devi-mahatmya", ["devi mahatmya", "durga saptashati", "chandi path", "devi mahatmyam"]),
    ("gita-commentaries", ["gita bhashya", "bhagavad gita bhashya", "gita commentary", "gita rahasya", "gita tika"]),
    ("brahma-sutra-commentaries", ["brahma sutra bhashya", "brahmasutra bhashya", "brahma sutra commentary"]),
    ("upanishad-commentaries", ["upanishad bhashya", "upanishad commentary", "isha upanishad bhashya"]),
    ("stotras", ["sahasranama", "sahasranam", "ashtottara", "astottara", "stotra", "stotram", "stuti",
                 "suprabhatam", "vishnu sahasranama", "lalita sahasranama", "shiva sahasranama"]),
    ("dharma-shastra", ["dharmashastra", "dharma shastra", "yajnavalkya smriti", "parashara smriti",
                        "narada smriti", "gautama dharma", "apastamba", "baudhayana", "vasishtha dharma"]),
    ("vedanga", ["ashtadhyayi", "panini", "siddhanta kaumudi", "mahabhashya", "nirukta", "shiksha",
                 "jyotisha", "brihat parashara", "surya siddhanta", "grihya sutra", "shrauta sutra"]),
    ("darshana", ["samkhya", "sankhya", "nyaya", "vaisheshika", "vaisesika", "mimamsa", "vedanta",
                  "yoga vasishtha", "yogavasishtha", "vivekachudamani", "panchadashi", "atmabodha",
                  "aparokshanubhuti", "brahmajnanavali", "drig drishya", "advaita"]),
    ("tantra", ["tantra", "tantras", "tantraloka", "agama", "shakta", "saundaryalahari", "anandalahari",
                "kularnava", "mahanirvana", "rudrayamala", "vamakeshvara", "kubjika", "matangi"]),
    ("kavya", ["kavya", "raghuvamsha", "kumarasambhava", "meghaduta", "shakuntala", "abhijnana",
               "shishupalavadha", "naishadha", "bhattikavya", "kiratarjuniya", "mudrarakshasa"]),
    ("bhakti", ["ramcharitmanas", "surdas", "mirabai", "kabir", "tulsidas", "bhajan", "kirtan"]),
]


def core_group(*titles: str) -> tuple[int, str | None]:
    blob = " " + re.sub(r"[^a-z0-9]+", " ", " ".join(t or "" for t in titles).lower()) + " "
    for group, pats in CORE_PATTERNS:
        for p in pats:
            if f" {p} " in blob:
                return 0, group
    return 1, None


def parse_json_field(v, default):
    if v is None or v == "":
        return default
    if isinstance(v, (list, dict)):
        return v
    try:
        return json.loads(v)
    except Exception:
        return default


def work_row(r: dict) -> dict:
    d = dict(r)
    d["aliases"] = parse_json_field(d.get("aliases"), [])
    d["tradition"] = parse_json_field(d.get("tradition"), [])
    return d


def edition_row(r: dict, include_meta: bool = False) -> dict:
    d = dict(r)
    if not include_meta:
        d.pop("metadata_json", None)
    return d


def person_row(r: dict) -> dict:
    d = dict(r)
    for k in ("aliases", "roles", "guru_ids", "shishya_ids"):
        d[k] = parse_json_field(d.get(k), [])
    return d


JUNK_PERSON_RE = re.compile(
    r"\b(not available|traditional|attribution|vidyapith|vishwavidyalaya|gmail|yahoo|rediff|hotmail|outlook|"
    r"satyam|digital library|internet archive|archive\.org|unknown|anonymous|various|compiler|publisher|"
    r"editor|translator|author|museum|library|press|trust|society|institute|university|college|school|"
    r"department|government|committee|board|academy|mission|ashram|math|mutt|temple|parishad|samiti|sabha|"
    r"sahitya|prachar|vidyalaya|mahavidyalaya|steam|printing|works|house|bros|brothers|company|limited|ltd)\b",
    re.I,
)


def clean_person_name(name: str | None) -> str:
    if not name:
        return ""
    name = re.sub(r"&nbsp;?", " ", name)
    name = re.sub(r"&amp;", "&", name)
    name = re.sub(r"\s+", " ", name).strip(" .,:;-")
    return name


def person_ok(name: str | None) -> bool:
    name = clean_person_name(name)
    if len(name) < 3 or len(name) > 70:
        return False
    if not re.search(r"[A-Za-z\u0900-\u097f]", name):
        return False
    if re.search(r"\d", name):
        return False
    low = name.lower()
    if low in GENERIC_NAMES:
        return False
    if ORG_RE.search(name) or JUNK_PERSON_RE.search(name):
        return False
    if len(low.split()) > 6:
        return False
    return True


def split_person_names(name: str | None) -> list[str]:
    name = clean_person_name(name)
    if not name:
        return []
    parts = re.split(r"\s*;\s*|\s+and\s+|\s*&\s*", name)
    out: list[str] = []
    for p in parts:
        p = clean_person_name(p)
        if p and person_ok(p) and p not in out:
            out.append(p)
    return out


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(path)


def gzip_jsonl(path: Path, rows) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=5) as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-works", type=int, default=3500)
    ap.add_argument("--max-editions", type=int, default=18000)
    ap.add_argument("--per-work", type=int, default=12)
    ap.add_argument("--max-passages", type=int, default=12000)
    ap.add_argument("--per-work-passages", type=int, default=200)
    ap.add_argument("--no-full", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    conn = get_db()
    EXPORT.mkdir(parents=True, exist_ok=True)
    (EXPORT / "works").mkdir(exist_ok=True)
    for old in (EXPORT / "works").glob("*.json"):
        old.unlink()

    # ---------- Work selection ----------
    works_all = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM works")}
    ed_counts = {r["work_id"]: r["c"] for r in conn.execute(
        "SELECT work_id, COUNT(*) c FROM editions WHERE work_id IS NOT NULL AND duplicate_of IS NULL GROUP BY work_id")}
    pass_counts = {r["work_id"]: r["c"] for r in conn.execute(
        "SELECT work_id, COUNT(*) c FROM passages WHERE work_id IS NOT NULL GROUP BY work_id")}
    max_rel = {r["work_id"]: r["m"] for r in conn.execute(
        "SELECT e.work_id, MAX(n.relevance) m FROM editions e JOIN norm_meta n ON n.edition_id=e.id WHERE e.work_id IS NOT NULL GROUP BY e.work_id")}

    scored = []
    for wid, w in works_all.items():
        if w["status"] == "canonical":
            continue
        prio, group = core_group(w.get("title_en") or "", w.get("title_translit") or "", w.get("title_sa") or "")
        pc = pass_counts.get(wid, 0)
        ec = ed_counts.get(wid, 0)
        score = (100 if pc > 0 else 0) + (60 if prio == 0 else 0) + min(ec, 25) * 2 + min(pc, 500) / 50 + (max_rel.get(wid) or 0) / 10
        scored.append((score, wid, prio, group, pc, ec))
    scored.sort(key=lambda x: (-x[0], x[1]))
    selected_works: dict[str, dict] = {}
    for wid, w in works_all.items():
        if w["status"] == "canonical":
            selected_works[wid] = {"score": 10000, "prio": 0, "group": None, "passages": pass_counts.get(wid, 0), "editions": ed_counts.get(wid, 0)}
    for score, wid, prio, group, pc, ec in scored:
        if len(selected_works) >= args.max_works + sum(1 for w in works_all.values() if w["status"] == "canonical"):
            break
        if ec == 0 and pc == 0:
            continue
        selected_works[wid] = {"score": score, "prio": prio, "group": group, "passages": pc, "editions": ec}
    # include parents of selected commentary works
    for wid in list(selected_works):
        w = works_all.get(wid)
        if w and w.get("parent_work_id") and w["parent_work_id"] in works_all and w["parent_work_id"] not in selected_works:
            pw = works_all[w["parent_work_id"]]
            selected_works[w["parent_work_id"]] = {
                "score": 50, "prio": 0, "group": None, "passages": pass_counts.get(w["parent_work_id"], 0),
                "editions": ed_counts.get(w["parent_work_id"], 0),
            }
    print(f"selected works: {len(selected_works):,} (canonical {sum(1 for w in selected_works if works_all[w]['status']=='canonical')})", flush=True)

    # ---------- Edition selection ----------
    # rank works for edition allocation: canonical first, then score
    work_order = sorted(selected_works.items(), key=lambda kv: (0 if works_all[kv[0]]["status"] == "canonical" else 1, -kv[1]["score"], kv[0]))
    selected_editions: dict[str, dict] = {}
    ed_by_work: dict[str, list[dict]] = defaultdict(list)
    for wid, meta in work_order:
        rows = conn.execute(
            """SELECT e.*, n.relevance, n.author_name, n.commentator, n.translator, n.category, n.subcategory,
                      n.base_title, n.title_sa AS n_title_sa, n.title_translit AS n_title_translit, n.title_en AS n_title_en
               FROM editions e JOIN norm_meta n ON n.edition_id=e.id
               WHERE e.work_id=? AND e.duplicate_of IS NULL
               ORDER BY (e.source != 'internet_archive') DESC,
                        (SELECT COUNT(*) FROM text_files tf WHERE tf.edition_id=e.id AND tf.status='ok') DESC,
                        (e.year IS NULL), e.id
               LIMIT ?""",
            (wid, args.per_work),
        ).fetchall()
        for r in rows:
            if len(selected_editions) >= args.max_editions:
                break
            d = dict(r)
            selected_editions[d["id"]] = d
            ed_by_work[wid].append(d)
        if len(selected_editions) >= args.max_editions:
            break
    # ensure all sibling-source editions for selected works are included (even beyond per-work cap)
    for r in conn.execute(
        """SELECT e.*, n.relevance, n.author_name, n.commentator, n.translator, n.category, n.subcategory,
                  n.base_title, n.title_sa AS n_title_sa, n.title_translit AS n_title_translit, n.title_en AS n_title_en
           FROM editions e JOIN norm_meta n ON n.edition_id=e.id
           WHERE e.source != 'internet_archive' AND e.work_id IS NOT NULL AND e.duplicate_of IS NULL"""
    ):
        d = dict(r)
        if d["work_id"] in selected_works and d["id"] not in selected_editions and len(selected_editions) < args.max_editions + 3000:
            selected_editions[d["id"]] = d
            ed_by_work[d["work_id"]].append(d)
    print(f"selected editions: {len(selected_editions):,} ({time.time()-t0:.0f}s)", flush=True)

    # ---------- Passages selection ----------
    selected_passages: list[dict] = []
    passages_by_work: dict[str, list[dict]] = defaultdict(list)
    pass_total_by_work: dict[str, int] = {}
    for wid, meta in work_order:
        if len(selected_passages) >= args.max_passages:
            break
        total = pass_counts.get(wid, 0)
        pass_total_by_work[wid] = total
        if total == 0:
            continue
        cap = args.per_work_passages if (works_all[wid]["status"] == "canonical" or meta["prio"] == 0) else min(40, args.per_work_passages)
        remaining = args.max_passages - len(selected_passages)
        cap = min(cap, remaining)
        if cap <= 0:
            break
        rows = conn.execute(
            """SELECT id, edition_id, work_id, location, text, lang, translation, translation_lang, source_url
               FROM passages WHERE work_id=? ORDER BY rowid LIMIT ?""",
            (wid, cap),
        ).fetchall()
        for r in rows:
            d = dict(r)
            if d["text"] and len(d["text"]) > 6000:
                d["text"] = d["text"][:6000]
            if d["translation"] and len(d["translation"]) > 6000:
                d["translation"] = d["translation"][:6000]
            selected_passages.append(d)
            passages_by_work[wid].append(d)
    print(f"selected passages: {len(selected_passages):,} across {len(passages_by_work):,} works ({time.time()-t0:.0f}s)", flush=True)

    # ---------- Persons ----------
    # Curated canon persons + filtered lineage persons (data/lineage-extracted/persons.jsonl)
    # + authors referenced by exported works/editions that pass the junk blocklist.
    canon_person_ids: set[str] = set()
    canon_yaml = ROOT / "data" / "canon" / "persons.yaml"
    if canon_yaml.exists():
        try:
            import yaml  # type: ignore
            cy = yaml.safe_load(canon_yaml.read_text(encoding="utf-8")) or {}
            canon_person_ids = {p["id"] for p in (cy.get("persons") or []) if p.get("id")}
        except Exception as e:  # noqa: BLE001
            print(f"  WARN canon persons: {e}")
    all_persons = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM persons")}
    persons_by_id: dict[str, dict] = {}
    for pid in sorted(canon_person_ids):
        if pid in all_persons:
            persons_by_id[pid] = person_row(all_persons[pid])
    lin_person_count = 0
    lin_persons_path = ROOT / "data" / "lineage-extracted" / "persons.jsonl"
    if lin_persons_path.exists():
        for line in lin_persons_path.open("r", encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("person_quality") in ("junk", "low", "rejected", "bad", "invalid"):
                continue
            name = clean_person_name(d.get("name"))
            if not person_ok(name):
                continue
            pid = d.get("canon_id") or d.get("key") or slugify(name, 60)
            if pid in persons_by_id:
                continue
            persons_by_id[pid] = {
                "id": pid, "name": name, "aliases": [], "roles": d.get("roles") or [],
                "dates": None, "tradition": None, "bio": None, "guru_ids": [], "shishya_ids": [],
                "source_url": (d.get("sample_source_urls") or [None])[0],
                "person_quality": d.get("person_quality"),
                "lineage_edges": d.get("total"),
            }
            lin_person_count += 1
    # authors referenced by exported works/editions (filtered + split multi-name strings)
    person_remap: dict[str, str | None] = {}
    ref_author_ids = set()
    for wid in selected_works:
        if works_all[wid].get("author_id"):
            ref_author_ids.add(works_all[wid]["author_id"])
    for e in selected_editions.values():
        if e.get("author_id"):
            ref_author_ids.add(e["author_id"])
    added_ref = 0
    for aid in sorted(ref_author_ids):
        if aid in persons_by_id:
            continue
        rec = all_persons.get(aid)
        if not rec:
            person_remap[aid] = None
            continue
        names = split_person_names(rec.get("name"))
        if not names:
            person_remap[aid] = None
            continue
        first_id = None
        for nm in names:
            pid = slugify(nm, 60)
            if pid in persons_by_id and persons_by_id[pid]["name"].lower() != nm.lower():
                base, n = pid, 2
                while pid in persons_by_id:
                    pid = f"{base}-{n}"
                    n += 1
            if pid not in persons_by_id:
                persons_by_id[pid] = {
                    "id": pid, "name": nm, "aliases": [],
                    "roles": parse_json_field(rec.get("roles"), []),
                    "dates": None, "tradition": None, "bio": None, "guru_ids": [], "shishya_ids": [],
                    "source_url": None, "person_quality": "metadata",
                }
                added_ref += 1
            if first_id is None:
                first_id = pid
        person_remap[aid] = first_id
    person_ids = set(persons_by_id)
    persons = sorted(
        persons_by_id.values(),
        key=lambda p: (0 if p["id"] in canon_person_ids else 1, p["name"] or p["id"]),
    )
    print(f"persons: {len(persons):,} (canon {len(canon_person_ids & person_ids):,}, lineage {lin_person_count:,}, metadata {added_ref:,})", flush=True)

    def map_author(rec: dict) -> dict:
        aid = rec.get("author_id")
        if aid and aid not in person_ids:
            rec["author_id"] = person_remap.get(aid)
        return rec

    # ---------- Lineage ----------
    # Keep only edges whose endpoints are all exported (works in selected_works, persons in person_ids);
    # translation edges are kept when their target work is exported.
    lineage = []
    for r in conn.execute("SELECT * FROM lineage_edges"):
        d = dict(r)
        if d["from_type"] == "person":
            fid = person_remap.get(d["from_id"], d["from_id"])
            if fid not in person_ids:
                continue
            d["from_id"] = fid
        elif d["from_type"] == "work":
            if d["from_id"] not in selected_works:
                continue
        elif d["from_type"] == "translation":
            pass
        else:
            continue
        if d["to_type"] == "person":
            tid = person_remap.get(d["to_id"], d["to_id"])
            if tid not in person_ids:
                continue
            d["to_id"] = tid
        elif d["to_type"] == "work":
            if d["to_id"] not in selected_works:
                continue
        elif d["to_type"] == "translation":
            pass
        else:
            continue
        lineage.append(d)
    print(f"lineage edges: {len(lineage):,}", flush=True)

    # ---------- Versions ----------
    versions = []
    per_work_v = Counter()
    for r in conn.execute("SELECT * FROM versions ORDER BY work_id, seq"):
        d = dict(r)
        if d["work_id"] in selected_works:
            if per_work_v[d["work_id"]] < 40:
                versions.append(d)
                per_work_v[d["work_id"]] += 1
    print(f"versions: {len(versions):,}", flush=True)

    # ---------- Topics ----------
    topics = []
    for r in conn.execute("SELECT * FROM topics ORDER BY id"):
        d = dict(r)
        d["aliases"] = parse_json_field(d.get("aliases"), [])
        topics.append(d)
    topic_ids = {t["id"] for t in topics}
    topic_edges = []
    for r in conn.execute("SELECT * FROM topic_edges ORDER BY id"):
        d = dict(r)
        if d["from_topic_id"] in topic_ids and d["to_topic_id"] in topic_ids:
            topic_edges.append(d)
    # Book-level topic tags: work_topics (grouped works) + edition_topics (ungrouped items).
    # topics.json keeps a work-level `topic_mentions` array for site-loader compatibility.
    work_topic_rows = []
    work_topics: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in conn.execute("SELECT work_id, topic_id, confidence, method, evidence FROM work_topics"):
        d = dict(r)
        if d["topic_id"] not in topic_ids or not d["work_id"]:
            continue
        work_topics[d["work_id"]][d["topic_id"]] += 1
        if d["work_id"] in selected_works:
            work_topic_rows.append({
                "id": f"wt:{d['work_id']}|{d['topic_id']}", "topic_id": d["topic_id"], "work_id": d["work_id"],
                "count": 1, "method": d["method"] or "extracted", "confidence": d["confidence"] or "medium",
                "evidence": d["evidence"],
            })
    edition_topic_rows = []
    for r in conn.execute("SELECT edition_id, topic_id, confidence, method, evidence FROM edition_topics"):
        d = dict(r)
        if d["topic_id"] in topic_ids and d["edition_id"] in selected_editions:
            edition_topic_rows.append({
                "id": f"et:{d['edition_id']}|{d['topic_id']}", "topic_id": d["topic_id"],
                "edition_id": d["edition_id"], "method": d["method"] or "extracted",
                "confidence": d["confidence"] or "medium", "evidence": d["evidence"],
            })
    mention_counts = {}
    for tid, inner in work_topics.items():
        mention_counts[tid] = {"count": sum(inner.values()), "works": len(inner)}
    for r in conn.execute("SELECT topic_id, COUNT(*) c FROM edition_topics GROUP BY topic_id"):
        if r["topic_id"] in mention_counts:
            mention_counts[r["topic_id"]]["editions"] = r["c"]
        else:
            mention_counts[r["topic_id"]] = {"count": r["c"], "works": 0, "editions": r["c"]}
    print(f"topics: {len(topics):,}, edges: {len(topic_edges):,}, work_topics exported: {len(work_topic_rows):,}, edition_topics exported: {len(edition_topic_rows):,}", flush=True)

    # ---------- Write top-level files ----------
    works_out = [map_author(work_row(works_all[wid])) for wid in selected_works]
    editions_out = [map_author(edition_row(e)) for e in selected_editions.values()]
    write_json(EXPORT / "works.json", works_out)
    write_json(EXPORT / "editions.json", editions_out)
    write_json(EXPORT / "persons.json", persons)
    write_json(EXPORT / "lineage.json", lineage)
    write_json(EXPORT / "versions.json", versions)
    write_json(EXPORT / "topics.json", {
        "generated_at": now_iso(),
        "topics": topics,
        "topic_edges": topic_edges,
        "topic_mentions": work_topic_rows,
        "work_topics": work_topic_rows,
        "edition_topics": edition_topic_rows,
        "mention_counts": mention_counts,
    })
    with (EXPORT / "passages.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for p in selected_passages:
            f.write(json.dumps(p, ensure_ascii=False, separators=(",", ":")) + "\n")

    # ---------- Per-work detail files ----------
    persons_by_id = {p["id"]: p for p in persons}
    lineage_by_work: dict[str, list[dict]] = defaultdict(list)
    for e in lineage:
        if e["from_type"] == "work":
            lineage_by_work[e["from_id"]].append(e)
        if e["to_type"] == "work":
            lineage_by_work[e["to_id"]].append(e)
    versions_by_work: dict[str, list[dict]] = defaultdict(list)
    for v in versions:
        versions_by_work[v["work_id"]].append(v)
    for wid in selected_works:
        w = map_author(work_row(works_all[wid]))
        eds = [map_author(edition_row(e)) for e in ed_by_work.get(wid, [])]
        lin = lineage_by_work.get(wid, [])
        pids = set()
        if w.get("author_id"):
            pids.add(w["author_id"])
        for e in eds:
            if e.get("author_id"):
                pids.add(e["author_id"])
        for l in lin:
            if l["from_type"] == "person":
                pids.add(l["from_id"])
            if l["to_type"] == "person":
                pids.add(l["to_id"])
        wpersons = [persons_by_id[p] for p in pids if p in persons_by_id]
        wt = [{"topic_id": tid, "count": c} for tid, c in sorted(work_topics.get(wid, {}).items(), key=lambda kv: -kv[1])[:60]]
        detail = {
            "work": w,
            "editions": eds,
            "versions": versions_by_work.get(wid, []),
            "lineage": lin,
            "persons": wpersons,
            "passages": passages_by_work.get(wid, []),
            "passages_total": pass_total_by_work.get(wid, pass_counts.get(wid, 0)),
            "topics": wt,
        }
        write_json(EXPORT / "works" / f"{wid}.json", detail)
    print(f"per-work detail files: {len(selected_works):,} ({time.time()-t0:.0f}s)", flush=True)

    # ---------- Full dump (complete catalog) ----------
    full_dir = EXPORT / "full"
    full_counts_path = EXPORT / "full_counts.json"
    full_counts = {}
    if not args.no_full:
        full_dir.mkdir(exist_ok=True)
        full_counts["works"] = gzip_jsonl(full_dir / "works.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM works")))
        full_counts["editions"] = gzip_jsonl(full_dir / "editions.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM editions")))
        full_counts["persons"] = gzip_jsonl(full_dir / "persons.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM persons")))
        full_counts["lineage"] = gzip_jsonl(full_dir / "lineage.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM lineage_edges")))
        full_counts["versions"] = gzip_jsonl(full_dir / "versions.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM versions")))
        full_counts["topics"] = gzip_jsonl(full_dir / "topics.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM topics")))
        full_counts["topic_edges"] = gzip_jsonl(full_dir / "topic_edges.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM topic_edges")))
        full_counts["work_topics"] = gzip_jsonl(full_dir / "work_topics.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM work_topics")))
        full_counts["edition_topics"] = gzip_jsonl(full_dir / "edition_topics.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM edition_topics")))
        full_counts["passages"] = gzip_jsonl(full_dir / "passages.jsonl.gz", (dict(r) for r in conn.execute("SELECT * FROM passages")))
        save_json(full_counts_path, full_counts)
        print(f"full dump: {full_counts} ({time.time()-t0:.0f}s)", flush=True)
    elif full_counts_path.exists():
        try:
            full_counts = json.loads(full_counts_path.read_text(encoding="utf-8"))
        except Exception:
            full_counts = {}

    # ---------- Stats ----------
    def count(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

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
        "work_topics": count("SELECT COUNT(*) FROM work_topics"),
        "edition_topics": count("SELECT COUNT(*) FROM edition_topics"),
        "sources": count("SELECT COUNT(*) FROM sources"),
        "quality": {r[0]: r[1] for r in conn.execute("SELECT quality, COUNT(*) FROM editions GROUP BY quality")},
        "categories": {r[0]: r[1] for r in conn.execute("SELECT category, COUNT(*) FROM works GROUP BY category")},
        "sources_items": {r[0]: r[1] for r in conn.execute("SELECT source, COUNT(*) FROM editions GROUP BY source")},
    }
    stats = {
        "generated_at": now_iso(),
        "export_scope": {
            "works": len(works_out), "editions": len(editions_out), "persons": len(persons),
            "lineage_edges": len(lineage), "versions": len(versions), "passages": len(selected_passages),
            "topics": len(topics), "topic_edges": len(topic_edges), "work_topics": len(work_topic_rows), "edition_topics": len(edition_topic_rows),
            "note": "Top-level JSON files are the curated site catalog (canonical works + top provisional works by core-corpus score, deduplicated). The complete catalog is in full/*.jsonl.gz and catalog/granthakosha.db.",
        },
        "db": db_stats,
        "full_dump": full_counts,
        "sources": [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY id")],
    }
    write_json(EXPORT / "stats.json", stats)

    # ---------- Scriptural genealogy (optional sibling output) ----------
    gen_dir = ROOT / "data" / "genealogy" / "merged"
    if gen_dir.is_dir():
        def read_jsonl_file(p: Path) -> list:
            out = []
            if p.exists():
                for line in p.open("r", encoding="utf-8", errors="replace"):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        continue
            return out
        dynasties = []
        for name in ("dynasties.yaml", "dynasties.yml", "dynasties.json"):
            dp = gen_dir / name
            if dp.exists():
                try:
                    if name.endswith(".json"):
                        d = json.loads(dp.read_text(encoding="utf-8"))
                    else:
                        import yaml  # type: ignore
                        d = yaml.safe_load(dp.read_text(encoding="utf-8"))
                    dynasties = d if isinstance(d, (list, dict)) else []
                except Exception as e:  # noqa: BLE001
                    print(f"  WARN genealogy dynasties: {e}")
                break
        gen = {
            "generated_at": now_iso(),
            "beings": read_jsonl_file(gen_dir / "beings.jsonl"),
            "relations": read_jsonl_file(gen_dir / "relations.jsonl"),
            "dynasties": dynasties,
        }
        write_json(EXPORT / "genealogy.json", gen)
        print(f"genealogy: {len(gen['beings'])} beings, {len(gen['relations'])} relations, {len(gen['dynasties'])} dynasties", flush=True)
    print("export done:", json.dumps({"works": len(works_out), "editions": len(editions_out), "persons": len(persons),
                                      "lineage": len(lineage), "versions": len(versions), "passages": len(selected_passages),
                                      "topics": len(topics), "topic_edges": len(topic_edges), "work_topics": len(work_topic_rows), "edition_topics": len(edition_topic_rows)}))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
