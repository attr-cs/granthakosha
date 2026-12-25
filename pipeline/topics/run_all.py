#!/usr/bin/env python3
"""Run the whole book-level subject-topic layer end to end and write manifest.json + summary.md.

Stages:
  1. build_taxonomy      taxonomy_data_{a,b,c}.py -> data/topics/subject_taxonomy.yaml
  2. build_topics        canon topics.yaml + taxonomy -> data/topics/topics.jsonl
  3. assign_work_topics  canon work_topics.yaml + IA subject metadata + title/keyword rules
                         -> data/topics/work_topics.jsonl
  4. build_graph         canon edges + parent/part_of + work co-occurrence -> data/topics/topic_edges.jsonl
  5. summary             data/topics/manifest.json + data/topics/summary.md

Usage:
  python pipeline/topics/run_all.py
  python pipeline/topics/run_all.py --limit 500        # quick test on first N works
  python pipeline/topics/run_all.py --min-cooc 5       # stricter related-edge threshold
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assign_work_topics  # noqa: E402
import build_graph  # noqa: E402
import build_taxonomy  # noqa: E402
import build_topics  # noqa: E402
from common_topics import (  # noqa: E402
    DATA, EDGES_JSONL, ROOT, SUMMARY_MD, TOPICS_JSONL, WORK_TOPICS_JSONL, dir_size,
    human_bytes, load_json, log, now_iso, read_jsonl, save_json_atomic,
)


def write_summary(manifest: dict) -> None:
    topics = list(read_jsonl(TOPICS_JSONL))
    by_type = Counter(t.get("type") for t in topics)
    by_status = Counter(t.get("status") for t in topics)
    t_report = load_json(DATA / "topics_report.json", default={}) or {}
    w_stats = load_json(DATA / "work_topics_stats.json", default={}) or {}
    g_stats = load_json(DATA / "graph_stats.json", default={}) or {}
    tax_stats = load_json(DATA / "taxonomy_stats.json", default={}) or {}
    canon_meta = t_report.get("canon") or {}
    canon_count = canon_meta.get("canon_count", 0)
    taxonomy_count = canon_meta.get("taxonomy_count", 0)
    resolved_ambiguous = t_report.get("resolved_ambiguous_aliases", 0)
    name_by_id = {t["id"]: t for t in topics}

    lines: list[str] = []
    lines.append("# Granthakosha subject-topic layer — summary")
    lines.append("")
    lines.append(f"Generated: {manifest['generated_at']}")
    lines.append("")
    lines.append("Book-level subject topics: every work gets 0–10 subject tags drawn from a taxonomy of "
                 f"{len(topics):,} subjects. No passage-level mention counting is performed.")
    lines.append("")
    lines.append("## Topics")
    lines.append("")
    lines.append(f"- Total topics: **{len(topics):,}** — canonical {by_status.get('canonical', 0):,}, "
                 f"provisional {by_status.get('provisional', 0):,}")
    lines.append(f"- Taxonomy topics generated: {tax_stats.get('taxonomy_topics', 0):,} "
                 f"(domains {tax_stats.get('by_kind', {}).get('domain', 0)}, curated "
                 f"{tax_stats.get('by_kind', {}).get('curated', 0)}, derived {tax_stats.get('by_kind', {}).get('derived', 0)}, "
                 f"text/place bases {tax_stats.get('by_kind', {}).get('text-base', 0) + tax_stats.get('by_kind', {}).get('place-base', 0)})")
    lines.append(f"- Aliases: {sum(len(t.get('aliases') or []) for t in topics):,} "
                 f"(Devanagari {sum(1 for t in topics for a in (t.get('aliases') or []) if any(chr(0x900) <= c <= chr(0x97f) for c in a)):,})")
    lines.append(f"- Ambiguous aliases dropped: {len(t_report.get('dropped_ambiguous_aliases') or [])}; "
                 f"resolved by primary-name preference: {resolved_ambiguous}")
    lines.append(f"- Topics with parent: {t_report.get('with_parent', 0):,}; with part_of links: {t_report.get('part_of_links', 0):,}")
    lines.append("")
    lines.append("| Type | Topics |")
    lines.append("|---|---:|")
    for typ, cnt in sorted(by_type.items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"| {typ} | {cnt:,} |")
    lines.append("")
    lines.append("## Work topics")
    lines.append("")
    lines.append(f"- Assignment rows: **{w_stats.get('rows', 0):,}**")
    lines.append(f"- Works with at least one topic: **{w_stats.get('works_with_topics', 0):,}** / "
                 f"{w_stats.get('works_total', 0):,} ({100.0 * w_stats.get('works_with_topics', 0) / max(1, w_stats.get('works_total', 0)):.1f}%)")
    lines.append(f"- Works with 3–10 topics: {w_stats.get('works_3_to_10', 0):,}; fewer than 3: {w_stats.get('works_lt3', 0):,}; "
                 f"zero: {w_stats.get('works_without_topics', 0):,}")
    lines.append(f"- Canonical works tagged: {w_stats.get('works_canonical_with_topics', 0):,} "
                 f"(canon rows used {w_stats.get('canon_rows_used', 0):,}, capped {w_stats.get('canon_rows_capped', 0)}, "
                 f"supplemented {w_stats.get('canon_supplemented', 0)})")
    lines.append(f"- Provisional works tagged: {w_stats.get('works_provisional_with_topics', 0):,}")
    lines.append(f"- Distinct topics used: {w_stats.get('distinct_topics_used', 0):,}")
    lines.append("")
    lines.append("### Assignment methods")
    lines.append("")
    lines.append("| Method | Rows |")
    lines.append("|---|---:|")
    for m, c in (w_stats.get("by_method") or {}).items():
        lines.append(f"| {m} | {c:,} |")
    lines.append("")
    lines.append("### Confidence")
    lines.append("")
    lines.append("| Confidence | Rows |")
    lines.append("|---|---:|")
    for m, c in (w_stats.get("by_confidence") or {}).items():
        lines.append(f"| {m} | {c:,} |")
    lines.append("")
    top_topics = w_stats.get("top_topics") or []
    if top_topics:
        lines.append("### Top topics by works")
        lines.append("")
        lines.append("| Topic | Works |")
        lines.append("|---|---:|")
        for r in top_topics[:25]:
            lines.append(f"| {r.get('name') or r['topic_id']} (`{r['topic_id']}`) | {r['works']:,} |")
        lines.append("")
    lines.append("## Topic graph")
    lines.append("")
    lines.append(f"- Edges: **{g_stats.get('edges', 0):,}** — {g_stats.get('by_relation', {})}")
    lines.append(f"- By source: {g_stats.get('by_source', {})}")
    lines.append(f"- By confidence: {g_stats.get('by_confidence', {})}")
    lines.append(f"- Canon edges loaded: {g_stats.get('canon_edges_loaded', 0):,}; parent edges added: "
                 f"{g_stats.get('parent_edges_added', 0):,}; co-occurrence related added: "
                 f"{g_stats.get('cooccurrence_edges_added', 0):,} (threshold ≥ {g_stats.get('min_cooc_threshold', 3)} works; "
                 f"{g_stats.get('cooccurrence_skipped_parent_child', 0):,} parent/child pairs skipped)")
    lines.append(f"- Connected components: {g_stats.get('components', 0):,} (largest {g_stats.get('largest_component', 0):,}); "
                 f"isolated topics: {g_stats.get('isolated_topics', 0):,}")
    top_deg = g_stats.get("top_total_degree") or []
    if top_deg:
        lines.append("")
        lines.append("### Most connected topics")
        lines.append("")
        lines.append("| Topic | Degree |")
        lines.append("|---|---:|")
        for r in top_deg[:15]:
            lines.append(f"| {r.get('name') or r['topic_id']} (`{r['topic_id']}`) | {r['degree']:,} |")
    lines.append("")
    lines.append("## Disk usage")
    lines.append("")
    lines.append(f"- `data/topics/`: **{human_bytes(manifest['bytes']['data_topics'])}** (budget 1 GB)")
    lines.append(f"- `pipeline/topics/`: {human_bytes(manifest['bytes']['pipeline_topics'])}")
    lines.append(f"- Project folder `{ROOT}`: **{human_bytes(manifest['bytes']['project_root'])}** (budget 30 GB)")
    lines.append("")
    lines.append("## Method")
    lines.append("")
    lines.append("- **Taxonomy**: `pipeline/topics/taxonomy_data_{a,b,c}.py` defines curated domains (philosophy, "
                 "scriptures, mythology, society/law/polity/economics, ritual, festivals, medicine, yoga, tantra, "
                 "astrology, sciences, arts, literature, related traditions, academic subjects) plus derived "
                 "templates (deity × temples/worship/mantras/stotras/festivals/iconography; text × commentaries/"
                 "translations/recensions/study; place × pilgrimage/temples/legends; school × texts/teachers/doctrines; "
                 "science × texts/history/terminology; festival × rituals/legends; ritual × procedure/mantras).")
    lines.append("- **Merge**: `data/canon/topics.yaml` (327 curated topics) is loaded first and wins on id/alias "
                 "collision; taxonomy adds provisional subjects. `data/canon/topic_edges.yaml` (854 edges) is the "
                 "curated graph core.")
    lines.append("- **Work assignment**: canonical works use `data/canon/work_topics.yaml` (curated, capped at 10, "
                 "supplemented to 3 only when fewer than 3). Provisional works combine IA `dc.subject.classification` / "
                 "`dc.subject.keywords` from linked editions, title/alias matching against the full alias index, "
                 "keyword rules, category/subcategory rules (only when fewer than 3 candidates), and curated "
                 "expansions for major texts. Every row carries confidence, method and evidence; works with no "
                 "evidence get zero rows.")
    lines.append("- **Graph**: canon edges + broader/narrower from `parent_topic_id` + `part_of` + `related` from "
                 "work-level topic co-occurrence (≥ 3 works; parent/child pairs skipped).")
    lines.append("")
    lines.append("## How to run")
    lines.append("")
    lines.append("```bash")
    lines.append("python pipeline/topics/run_all.py                 # all stages")
    lines.append("python pipeline/topics/run_all.py --limit 500   # quick test on first N works")
    lines.append("python pipeline/topics/build_taxonomy.py         # stage 1 only")
    lines.append("python pipeline/topics/build_topics.py           # stage 2 only")
    lines.append("python pipeline/topics/assign_work_topics.py     # stage 3 only")
    lines.append("python pipeline/topics/build_graph.py            # stage 4 only")
    lines.append("```")
    lines.append("")
    lines.append("## Gaps / notes")
    lines.append("")
    lines.append("- Works with zero topics are provisional works whose titles/metadata carry no recognizable subject "
                 "signal (mostly Hindi general literature, politics, history and biography with no IA subject fields). "
                 "They are left untagged rather than forced to 3–10.")
    lines.append("- Works with 1–2 topics are usually works with a single IA subject value or a single title match; "
                 "expansions only fire for major texts with curated expansion lists.")
    lines.append("- IA subject metadata is noisy (e.g. a work may carry unrelated classification values); every "
                 "assignment records the exact source value in `evidence` so it can be audited or filtered.")
    lines.append("- `source_url` is null for seed/taxonomy topics: descriptions are short editorial glosses, not "
                 "harvested claims. Devanagari/IAST names are only present where curated; missing names are null.")
    lines.append("- `edition_topics.jsonl` is not produced; book-level tags live in `work_topics.jsonl`.")
    lines.append("")
    SUMMARY_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--min-cooc", type=int, default=3)
    ap.add_argument("--summary-only", action="store_true",
                    help="rebuild manifest.json + summary.md from existing stage stats without re-running stages")
    args = ap.parse_args()

    t0 = time.time()
    old_manifest = load_json(DATA / "manifest.json", default={}) or {}
    if args.summary_only:
        tax_stats = load_json(DATA / "taxonomy_stats.json", default={}) or {}
        t_report = load_json(DATA / "topics_report.json", default={}) or {}
        w_stats = load_json(DATA / "work_topics_stats.json", default={}) or {}
        g_stats = load_json(DATA / "graph_stats.json", default={}) or {}
    else:
        log("=== topic layer run start ===", "run")
        tax_stats = build_taxonomy.run()
        t_report = build_topics.run()
        w_stats = assign_work_topics.run(limit=args.limit)
        g_stats = build_graph.run(min_cooc=args.min_cooc)

    canon_meta = t_report.get("canon") or {}
    canon_count = canon_meta.get("canon_count", 0)
    taxonomy_count = canon_meta.get("taxonomy_count", 0)

    manifest = {
        "generated_at": now_iso(),
        "elapsed_sec": old_manifest.get("elapsed_sec", 0) if args.summary_only else round(time.time() - t0, 2),
        "topics": t_report.get("topics", 0),
        "canon_topics": canon_count,
        "taxonomy_topics": taxonomy_count,
        "work_topics": w_stats.get("rows", 0),
        "works_total": w_stats.get("works_total", 0),
        "works_with_topics": w_stats.get("works_with_topics", 0),
        "works_3_to_10": w_stats.get("works_3_to_10", 0),
        "works_without_topics": w_stats.get("works_without_topics", 0),
        "edges": g_stats.get("edges", 0),
        "bytes": {
            "data_topics": dir_size(DATA),
            "pipeline_topics": dir_size(Path(__file__).resolve().parent),
            "project_root": dir_size(ROOT),
        },
        "files": {
            "topics": "data/topics/topics.jsonl",
            "work_topics": "data/topics/work_topics.jsonl",
            "edges": "data/topics/topic_edges.jsonl",
            "taxonomy": "data/topics/subject_taxonomy.yaml",
            "summary": "data/topics/summary.md",
            "readme": "data/topics/README.md",
        },
    }
    save_json_atomic(DATA / "manifest.json", manifest)
    write_summary(manifest)
    log(f"=== done in {manifest['elapsed_sec']}s: {manifest['topics']} topics, {manifest['work_topics']} work_topics, "
        f"{manifest['edges']} edges; data/topics={human_bytes(manifest['bytes']['data_topics'])}, "
        f"project={human_bytes(manifest['bytes']['project_root'])} ===", "run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
