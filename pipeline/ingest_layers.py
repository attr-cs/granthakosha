#!/usr/bin/env python3
"""Ingest sibling layer outputs into the catalog DB:

- Topics: data/canon/topics.yaml, data/canon/topic_edges.yaml, data/topics/topics.jsonl,
  data/topics/candidate_topics.jsonl, data/topics/topic_edges.jsonl, data/topics/topic_mentions.jsonl
- (Lineage-extracted edges are ingested by dedupe.py from data/lineage-extracted/edges.jsonl.)

The topics/lineage extraction logic itself lives in the sibling threads (pipeline/topics/,
pipeline/lineage/); this script only loads their JSONL/YAML outputs into topics, topic_edges,
topic_mentions so they are indexed (topics_fts) and exported (topics.json, works/<id>.json).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CANON, ROOT, get_db, now_iso  # noqa: E402

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


def short_hash(s: str, n: int = 12) -> str:
    return hashlib.sha1(s.encode("utf-8", errors="replace")).hexdigest()[:n]


def jdump(v):
    if v is None:
        return None
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def load_yaml_list(path: Path, keys: tuple[str, ...]) -> list[dict]:
    if not path.exists() or yaml is None:
        return []
    try:
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"  WARN could not parse {path.name}: {e}")
        return []
    if isinstance(d, list):
        return [x for x in d if isinstance(x, dict)]
    if isinstance(d, dict):
        for k in keys:
            if isinstance(d.get(k), list):
                return [x for x in d[k] if isinstance(x, dict)]
    return []


def main() -> int:
    conn = get_db()
    conn.execute("DELETE FROM topic_edges")
    conn.execute("DELETE FROM topic_mentions")
    conn.execute("DELETE FROM topics")
    conn.commit()

    topics: dict[str, dict] = {}
    edges: dict[str, dict] = {}

    def add_topic(t: dict, default_status: str = "provisional") -> None:
        tid = str(t.get("id") or "").strip()
        if not tid:
            return
        cur = topics.get(tid)
        status = t.get("status") or default_status
        rec = {
            "id": tid,
            "name": t.get("name") or tid,
            "name_sa": t.get("name_sa"),
            "aliases": t.get("aliases") or [],
            "type": t.get("type") or "other",
            "description": t.get("description"),
            "parent_topic_id": t.get("parent_topic_id"),
            "source_url": t.get("source_url"),
            "status": status,
        }
        if cur:
            # canonical wins; merge aliases
            if cur["status"] == "canonical" and rec["status"] != "canonical":
                rec["status"] = "canonical"
            merged = list(dict.fromkeys((cur.get("aliases") or []) + (rec.get("aliases") or [])))
            rec["aliases"] = merged
            for k in ("name_sa", "description", "parent_topic_id", "source_url", "type"):
                if not rec.get(k) and cur.get(k):
                    rec[k] = cur[k]
        topics[tid] = rec
        for p in (t.get("part_of") or []):
            pid = p if isinstance(p, str) else (p.get("id") if isinstance(p, dict) else None)
            if pid:
                eid = f"te:{tid}|part_of|{pid}"
                edges[eid] = {"id": eid, "from_topic_id": tid, "to_topic_id": pid, "relation": "part_of", "confidence": "medium"}

    def add_edge(e: dict, default_conf: str = "medium") -> None:
        f = e.get("from_topic_id") or e.get("from")
        t = e.get("to_topic_id") or e.get("to")
        rel = e.get("relation") or "related"
        if not f or not t:
            return
        eid = str(e.get("id") or f"te:{f}|{rel}|{t}")
        edges[eid] = {
            "id": eid, "from_topic_id": str(f), "to_topic_id": str(t), "relation": rel,
            "confidence": e.get("confidence") or default_conf,
        }

    # 1) canon topics + edges
    for t in load_yaml_list(CANON / "topics.yaml", ("topics", "items")):
        add_topic(t, "canonical")
    for e in load_yaml_list(CANON / "topic_edges.yaml", ("topic_edges", "edges", "items")):
        add_edge(e)
    # 2) topics thread outputs
    for name in ("topics.jsonl", "candidate_topics.jsonl"):
        p = ROOT / "data" / "topics" / name
        if p.exists():
            for line in p.open("r", encoding="utf-8", errors="replace"):
                line = line.strip()
                if not line:
                    continue
                try:
                    add_topic(json.loads(line), "provisional")
                except Exception:
                    continue
    p = ROOT / "data" / "topics" / "topic_edges.jsonl"
    if p.exists():
        for line in p.open("r", encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                add_edge(json.loads(line))
            except Exception:
                continue
    # drop edges whose endpoints are unknown topics
    edges = {k: v for k, v in edges.items() if v["from_topic_id"] in topics and v["to_topic_id"] in topics}

    conn.executemany(
        """INSERT INTO topics(id, name, name_sa, aliases, type, description, parent_topic_id, source_url, status)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            (t["id"], t["name"], t["name_sa"], jdump(t["aliases"]), t["type"], t["description"],
             t["parent_topic_id"], t["source_url"], t["status"])
            for t in topics.values()
        ],
    )
    conn.executemany(
        "INSERT INTO topic_edges(id, from_topic_id, to_topic_id, relation, confidence) VALUES (?,?,?,?,?)",
        [(e["id"], e["from_topic_id"], e["to_topic_id"], e["relation"], e["confidence"]) for e in edges.values()],
    )
    conn.commit()

    # 3) book-level topic tags: work_topics.jsonl + edition_topics.jsonl
    conn.execute("DELETE FROM work_topics")
    conn.execute("DELETE FROM edition_topics")
    conn.commit()

    def load_topic_tags(fname: str, table: str, key_col: str) -> int:
        p = ROOT / "data" / "topics" / fname
        if not p.exists():
            return 0
        n = 0
        batch = []
        for line in p.open("r", encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                m = json.loads(line)
            except Exception:
                continue
            tid = m.get("topic_id") or m.get("topic")
            key = m.get(key_col) or (m.get("work_id") if key_col == "work_id" else m.get("edition_id"))
            if not tid or tid not in topics or not key:
                continue
            ev = m.get("evidence")
            if ev is not None and not isinstance(ev, str):
                ev = json.dumps(ev, ensure_ascii=False, separators=(",", ":"))
            mid = str(m.get("id") or f"{table}:{key}|{tid}")
            batch.append((mid, str(key), str(tid), m.get("confidence") or "medium", m.get("method") or "extracted", ev))
            if len(batch) >= 5000:
                conn.executemany(
                    f"INSERT OR REPLACE INTO {table}(id, {key_col}, topic_id, confidence, method, evidence) VALUES (?,?,?,?,?,?)",
                    batch,
                )
                n += len(batch)
                batch = []
        if batch:
            conn.executemany(
                f"INSERT OR REPLACE INTO {table}(id, {key_col}, topic_id, confidence, method, evidence) VALUES (?,?,?,?,?,?)",
                batch,
            )
            n += len(batch)
        conn.commit()
        return n

    n_work_topics = load_topic_tags("work_topics.jsonl", "work_topics", "work_id")
    n_edition_topics = load_topic_tags("edition_topics.jsonl", "edition_topics", "edition_id")

    stats = {
        "at": now_iso(),
        "topics": conn.execute("SELECT COUNT(*) c FROM topics").fetchone()["c"],
        "topics_canonical": conn.execute("SELECT COUNT(*) c FROM topics WHERE status='canonical'").fetchone()["c"],
        "topic_edges": conn.execute("SELECT COUNT(*) c FROM topic_edges").fetchone()["c"],
        "work_topics": conn.execute("SELECT COUNT(*) c FROM work_topics").fetchone()["c"],
        "edition_topics": conn.execute("SELECT COUNT(*) c FROM edition_topics").fetchone()["c"],
    }
    print("ingest_layers:", json.dumps(stats))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
