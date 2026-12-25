#!/usr/bin/env python3
"""Stage 3 - build the subject-topic graph -> data/topics/topic_edges.jsonl.

Edge sources (deduplicated, canon wins):
  1. data/canon/topic_edges.yaml        curated broader/narrower/related/part_of edges
  2. topics.jsonl parent_topic_id       broader (child -> parent) + narrower (parent -> child)
  3. topics.jsonl part_of               part_of links
  4. work_topics.jsonl co-occurrence    related edges between topics assigned to the same work
                                        (threshold >= 3 works; parent/child pairs skipped)

Outputs:
  data/topics/topic_edges.jsonl         id, from_topic_id, to_topic_id, relation, confidence, source, weight
  data/topics/graph_stats.json          counts by relation/source, top-degree topics, components

Usage:
  python pipeline/topics/build_graph.py
  python pipeline/topics/build_graph.py --min-cooc 5
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from collections import Counter, defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_topics import (  # noqa: E402
    DATA, EDGES_JSONL, TOPICS_JSONL, WORK_TOPICS_JSONL, load_canon_topics, log, now_iso,
    read_jsonl, save_json_atomic, write_jsonl_atomic,
)

STATS_PATH = DATA / "graph_stats.json"


def _edge_id(source: str, frm: str, to: str, rel: str) -> str:
    if source == "canon":
        return f"te-canon:{frm}|{rel}|{to}"
    if source == "parent":
        return f"te-parent:{frm}|{rel}|{to}"
    if source == "part_of":
        return f"te-partof:{frm}|{to}"
    return f"te-cooc:{frm}|{to}"


def run(min_cooc: int = 3) -> dict:
    t0 = time.time()
    topics = list(read_jsonl(TOPICS_JSONL))
    if not topics:
        raise SystemExit("data/topics/topics.jsonl is missing; run build_topics.py first")
    topic_ids = {t["id"] for t in topics}
    topic_by_id = {t["id"]: t for t in topics}

    edges: dict[tuple[str, str, str], dict] = {}
    pair_relations: dict[frozenset, set[str]] = defaultdict(set)

    def add(frm: str, to: str, rel: str, conf: str, source: str, weight: int = 1, eid: str | None = None) -> bool:
        if not frm or not to or frm == to:
            return False
        if frm not in topic_ids or to not in topic_ids:
            return False
        key = (frm, to, rel)
        if key in edges:
            return False
        edges[key] = {
            "id": eid or _edge_id(source, frm, to, rel),
            "from_topic_id": frm,
            "to_topic_id": to,
            "relation": rel,
            "confidence": conf,
            "source": source,
            "weight": weight,
        }
        pair_relations[frozenset((frm, to))].add(rel)
        return True

    # 1) canon edges
    canon_edges = []
    try:
        import yaml
        doc = yaml.safe_load((DATA.parent / "canon" / "topic_edges.yaml").read_text(encoding="utf-8"))
        if isinstance(doc, dict):
            canon_edges = doc.get("topic_edges") or doc.get("edges") or []
        elif isinstance(doc, list):
            canon_edges = doc
    except Exception as e:  # noqa: BLE001
        log(f"could not read canon topic_edges.yaml: {e}", "graph")
    n_canon = 0
    for e in canon_edges:
        frm = e.get("from_topic_id") or e.get("from")
        to = e.get("to_topic_id") or e.get("to")
        rel = e.get("relation") or "related"
        conf = str(e.get("confidence") or "high").lower()
        if add(frm, to, rel, conf, "canon", eid=e.get("id")):
            n_canon += 1

    # 2) parent hierarchy from topics.jsonl
    n_parent = 0
    for t in topics:
        pid = t.get("parent_topic_id")
        if not pid or pid not in topic_ids or pid == t["id"]:
            continue
        conf = "high" if t.get("status") == "canonical" else "medium"
        if add(t["id"], pid, "broader", conf, "parent"):
            n_parent += 1
        if add(pid, t["id"], "narrower", conf, "parent"):
            n_parent += 1

    # 3) part_of links
    n_partof = 0
    for t in topics:
        for p in t.get("part_of") or []:
            pid = p if isinstance(p, str) else (p.get("id") if isinstance(p, dict) else None)
            if pid and add(t["id"], pid, "part_of", "medium", "part_of"):
                n_partof += 1

    # 4) related edges from work-level co-occurrence
    by_work: dict[str, list[str]] = defaultdict(list)
    for r in read_jsonl(WORK_TOPICS_JSONL):
        wid = r.get("work_id")
        tid = r.get("topic_id")
        if wid and tid in topic_ids:
            by_work[wid].append(tid)
    pair_counts: Counter = Counter()
    for wid, tids in by_work.items():
        uniq = sorted(set(tids))
        for a, b in itertools.combinations(uniq, 2):
            pair_counts[(a, b)] += 1

    n_cooc = 0
    skipped_parent = 0
    for (a, b), cnt in pair_counts.items():
        if cnt < min_cooc:
            continue
        rels = pair_relations.get(frozenset((a, b)), set())
        if rels & {"broader", "narrower", "part_of"}:
            skipped_parent += 1
            continue
        conf = "high" if cnt >= 20 else ("medium" if cnt >= 5 else "low")
        if add(a, b, "related", conf, "cooccurrence", weight=int(cnt)):
            n_cooc += 1

    rows = sorted(edges.values(), key=lambda e: (e["relation"], e["from_topic_id"], e["to_topic_id"]))
    n_rows = write_jsonl_atomic(EDGES_JSONL, rows)

    # --- stats ---
    by_rel = Counter(e["relation"] for e in rows)
    by_src = Counter(e["source"] for e in rows)
    by_conf = Counter(e["confidence"] for e in rows)
    out_deg = Counter(e["from_topic_id"] for e in rows)
    in_deg = Counter(e["to_topic_id"] for e in rows)
    adj: dict[str, set[str]] = defaultdict(set)
    for e in rows:
        adj[e["from_topic_id"]].add(e["to_topic_id"])
        adj[e["to_topic_id"]].add(e["from_topic_id"])
    seen: set[str] = set()
    comp_sizes: list[int] = []
    for tid in topic_ids:
        if tid in seen:
            continue
        q = deque([tid])
        seen.add(tid)
        size = 0
        while q:
            cur = q.popleft()
            size += 1
            for nb in adj.get(cur, ()):
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        comp_sizes.append(size)
    comp_sizes.sort(reverse=True)
    isolated = sum(1 for tid in topic_ids if tid not in adj)

    stats = {
        "generated_at": now_iso(),
        "topics": len(topic_ids),
        "edges": n_rows,
        "by_relation": dict(by_rel.most_common()),
        "by_source": dict(by_src.most_common()),
        "by_confidence": dict(by_conf.most_common()),
        "canon_edges_loaded": len(canon_edges),
        "canon_edges_used": n_canon,
        "parent_edges_added": n_parent,
        "part_of_edges_added": n_partof,
        "cooccurrence_pairs_total": len(pair_counts),
        "cooccurrence_pairs_ge_threshold": sum(1 for v in pair_counts.values() if v >= min_cooc),
        "cooccurrence_edges_added": n_cooc,
        "cooccurrence_skipped_parent_child": skipped_parent,
        "min_cooc_threshold": min_cooc,
        "top_out_degree": [{"topic_id": t, "degree": c, "name": topic_by_id.get(t, {}).get("name")}
                           for t, c in out_deg.most_common(25)],
        "top_in_degree": [{"topic_id": t, "degree": c, "name": topic_by_id.get(t, {}).get("name")}
                          for t, c in in_deg.most_common(25)],
        "top_total_degree": [{"topic_id": t, "degree": len(adj.get(t, ())), "name": topic_by_id.get(t, {}).get("name")}
                             for t in sorted(adj, key=lambda x: -len(adj[x]))[:25]],
        "components": len(comp_sizes),
        "largest_component": comp_sizes[0] if comp_sizes else 0,
        "isolated_topics": isolated,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    save_json_atomic(STATS_PATH, stats)
    log(f"topic_edges.jsonl: {n_rows} edges ({dict(by_rel)}), {len(comp_sizes)} components, "
        f"{isolated} isolated topics ({stats['elapsed_sec']}s)", "graph")
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-cooc", type=int, default=3)
    args = ap.parse_args()
    out = run(min_cooc=args.min_cooc)
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("top_")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
