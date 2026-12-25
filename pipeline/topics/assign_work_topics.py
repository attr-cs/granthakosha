#!/usr/bin/env python3
"""Stage 2 - assign book-level subject topics to works -> data/topics/work_topics.jsonl.

Inputs:
  data/topics/topics.jsonl            merged canon + taxonomy topics (with aliases)
  data/canon/work_topics.yaml         curated work -> topic rows for canonical works
  catalog/granthakosha.db             works + editions (metadata_json holds IA DLI dc.subject.*)

Output:
  data/topics/work_topics.jsonl       one row per (work_id, topic_id)
  data/topics/work_topics_stats.json  coverage, method/confidence breakdown, spot checks

Rules:
  * Canonical works: canon work_topics.yaml rows are authoritative (method canon-curated /
    canon-rule). They are capped at 10; if a work has fewer than 3, rule-based candidates
    from title / IA subject / category are added to reach 3 when evidence exists.
  * Provisional works: topics come from IA dc.subject.classification / dc.subject.keywords,
    title/alias matching against the full topic alias index, keyword rules, and
    category/subcategory rules. Expansions add closely related subjects for major texts.
  * Every assignment carries confidence, method and evidence. Works with no evidence get
    zero rows (no forced 3-10 tags on unrelated books).

Usage:
  python pipeline/topics/assign_work_topics.py
  python pipeline/topics/assign_work_topics.py --status
  python pipeline/topics/assign_work_topics.py --limit 500
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_topics import (  # noqa: E402
    AliasIndex, DATA, DB_PATH, TOPICS_JSONL, WORK_TOPICS_JSONL, alias_key, dc_subject_values,
    fold_latin, has_dev, load_canon_work_topics, load_json, log, norm_dev, now_iso, read_jsonl,
    save_json_atomic, write_jsonl_atomic,
)
from assign_data_subjects import SUBJECT_MAP_RAW  # noqa: E402
from assign_data_rules import (  # noqa: E402
    CATEGORY_MAP, EXPANSIONS, EXTRA_KEYWORD_RULES, KEYWORD_RULES, SUBCATEGORY_MAP,
    TITLE_EXCLUSIONS, VARIANT_ALIASES,
)

ALL_KEYWORD_RULES = KEYWORD_RULES + EXTRA_KEYWORD_RULES
_COMPILED_RULES = [(re.compile(pat), tids, conf) for pat, tids, conf in ALL_KEYWORD_RULES]

STATS_PATH = DATA / "work_topics_stats.json"
MAX_TOPICS = 10
MIN_TOPICS = 3

CONF_WEIGHT = {"high": 3, "medium": 2, "low": 1}
METHOD_WEIGHT = {
    "canon-curated": 100, "canon-rule": 90, "ia-subject": 40, "title-rule": 30,
    "keyword-rule": 25, "category-rule": 20, "expansion": 10,
}


def _norm_subject(s: str) -> str:
    s = (s or "").strip()
    if has_dev(s):
        return "dev:" + norm_dev(s)
    return "lat:" + fold_latin(s)


def _build_subject_map() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for keys, tids in SUBJECT_MAP_RAW:
        tl = [t.strip() for t in tids.split(",") if t.strip()]
        for k in keys.split("|"):
            k = k.strip()
            if not k:
                continue
            nk = _norm_subject(k)
            if nk and nk not in out:
                out[nk] = tl
    return out


SUBJECT_MAP = _build_subject_map()


def _build_exact_alias(topics: list[dict]) -> dict[str, str]:
    out: dict[str, str] = {}
    for t in topics:
        names = [t["name"]] + ([t["name_sa"]] if t.get("name_sa") else []) + list(t.get("aliases") or [])
        for a in names:
            if not a:
                continue
            k = alias_key(a)
            if k and k not in out:
                out[k] = t["id"]
    return out


def _add_cand(cands: dict, topic_ids: set, tid: str, conf: str, method: str, evidence: str) -> None:
    if tid not in topic_ids:
        return
    score = CONF_WEIGHT.get(conf, 1) * 10 + METHOD_WEIGHT.get(method, 0)
    cur = cands.get(tid)
    if cur is None:
        cands[tid] = {"tid": tid, "confidence": conf, "method": method,
                      "evidence": [evidence] if evidence else [], "score": score}
        return
    if evidence and evidence not in cur["evidence"] and len(cur["evidence"]) < 3:
        cur["evidence"].append(evidence)
    if score > cur["score"]:
        cur["score"] = score
        cur["confidence"] = conf
        cur["method"] = method


def _map_subject_value(val: str, idx: AliasIndex, exact: dict[str, str], topic_ids: set) -> list[tuple[str, str]]:
    val = (val or "").strip()
    if not val:
        return []
    nk = _norm_subject(val)
    if nk in SUBJECT_MAP:
        return [(t, "high") for t in SUBJECT_MAP[nk] if t in topic_ids]
    k = alias_key(val)
    if k in exact and exact[k] in topic_ids:
        return [(exact[k], "medium")]
    hits = idx.match_text(val)
    out: list[tuple[str, str]] = []
    for tid, h in hits.items():
        if tid not in topic_ids:
            continue
        conf = h.get("confidence") or "low"
        if h.get("tier") == "name" or conf in ("high", "medium"):
            out.append((tid, "medium" if conf == "low" else conf))
    return out[:6]


def _map_title(text: str, idx: AliasIndex, topic_ids: set) -> list[tuple[str, str, str]]:
    if not text.strip():
        return []
    hits = idx.match_text(text)
    out: list[tuple[str, str, str]] = []
    for tid, h in hits.items():
        if tid not in topic_ids:
            continue
        conf = h.get("confidence") or "low"
        alias = (h.get("aliases") or [""])[0]
        out.append((tid, conf, alias))
    return out


def _apply_keyword_rules(folded: str, topic_ids: set) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    folded = re.sub(r"\d+", " ", folded)
    for rx, tids, conf in _COMPILED_RULES:
        if rx.search(folded):
            for tid in tids:
                if tid in topic_ids:
                    out.append((tid, conf, rx.pattern))
    return out


def _extract_edition_signals(editions: list) -> dict:
    subjects: list[tuple[str, str]] = []
    extra_texts: list[str] = []
    sd_tokens: list[str] = []
    for e in editions:
        mj = e["metadata_json"]
        if not mj:
            continue
        try:
            m = json.loads(mj)
        except Exception:
            continue
        if not isinstance(m, dict):
            continue
        desc = m.get("description")
        if desc:
            cls, kws = dc_subject_values(desc if isinstance(desc, str) else " ".join(str(x) for x in desc))
            for v in cls:
                subjects.append((v, "dc.subject.classification"))
            for v in kws:
                subjects.append((v, "dc.subject.keywords"))
        raw = m.get("raw")
        if isinstance(raw, dict):
            docinfo = raw.get("docinfo")
            if isinstance(docinfo, dict):
                for key in ("Category", "SubDeity", "Subject", "Sublocation", "Location",
                            "Text title", "engtitle", "itxtitle", "Author"):
                    v = docinfo.get(key)
                    if isinstance(v, str) and v.strip():
                        if key in ("Category", "Subject"):
                            for part in re.split(r"[,/]", v):
                                part = part.strip()
                                if part:
                                    sd_tokens.append(part)
                        else:
                            extra_texts.append(v)
            coll = raw.get("collection")
            if isinstance(coll, str) and coll.strip():
                extra_texts.append(coll)
        for key in ("category", "categories", "subdeity", "subcategory", "texttype"):
            v = m.get(key)
            if isinstance(v, str) and v.strip():
                for part in re.split(r"[,/]", v):
                    part = part.strip()
                    if part:
                        sd_tokens.append(part)
            elif isinstance(v, list):
                for x in v:
                    if isinstance(x, str) and x.strip():
                        sd_tokens.append(x.strip())
        tei = m.get("tei")
        if isinstance(tei, dict):
            tm = tei.get("title_main")
            if isinstance(tm, str) and tm.strip():
                extra_texts.append(tm)
        for key in ("dataset",):
            v = m.get(key)
            if isinstance(v, str) and v.strip():
                extra_texts.append(v)
        if e["title"]:
            extra_texts.append(e["title"])
    return {"subjects": subjects, "extra_texts": extra_texts, "sd_tokens": sd_tokens}


def _select(cands: dict, topic_order: dict, limit: int = MAX_TOPICS) -> list[dict]:
    items = sorted(cands.values(), key=lambda c: (-c["score"], topic_order.get(c["tid"], 999999), c["tid"]))
    return items[:limit]


def _apply_expansions(selected: list[dict], topic_ids: set) -> list[dict]:
    if len(selected) >= MAX_TOPICS:
        return selected
    have = {c["tid"] for c in selected}
    out = list(selected)
    for c in list(selected):
        if len(out) >= MAX_TOPICS:
            break
        for exp in EXPANSIONS.get(c["tid"], []):
            if len(out) >= MAX_TOPICS:
                break
            if exp in have or exp not in topic_ids:
                continue
            have.add(exp)
            out.append({"tid": exp, "confidence": "medium", "method": "expansion",
                        "evidence": [f"related to {c['tid']}"], "score": 0})
    return out


def _row(work_id: str, work_title: str, c: dict) -> dict:
    ev = "; ".join(c.get("evidence") or [])
    if len(ev) > 400:
        ev = ev[:397] + "..."
    return {
        "id": f"wt:{work_id}|{c['tid']}",
        "work_id": work_id,
        "work_title": work_title,
        "topic_id": c["tid"],
        "confidence": c["confidence"],
        "method": c["method"],
        "evidence": ev,
    }


def run(limit: int = 0) -> dict:
    t0 = time.time()
    topics = list(read_jsonl(TOPICS_JSONL))
    if not topics:
        raise SystemExit("data/topics/topics.jsonl is missing; run build_topics.py first")
    topic_ids = {t["id"] for t in topics}
    topic_order = {t["id"]: i for i, t in enumerate(topics)}
    topic_by_id = {t["id"]: t for t in topics}

    for t in topics:
        extra = VARIANT_ALIASES.get(t["id"])
        if extra:
            seen = set(t.get("aliases") or [])
            for a in extra:
                if a not in seen:
                    t.setdefault("aliases", []).append(a)
                    seen.add(a)
    idx = AliasIndex(topics)
    exact = _build_exact_alias(topics)

    canon_wt = load_canon_work_topics()
    canon_rows_by_work: dict[str, list[dict]] = defaultdict(list)
    for r in canon_wt:
        wid = r.get("work_id")
        tid = r.get("topic_id")
        if wid and tid in topic_ids:
            canon_rows_by_work[wid].append(r)

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    works = conn.execute(
        "SELECT id, title_sa, title_translit, title_en, aliases, category, subcategory, "
        "tradition, language, description, status FROM works ORDER BY id"
    ).fetchall()
    editions_by_work: dict[str, list] = defaultdict(list)
    for e in conn.execute("SELECT id, work_id, title, source, metadata_json FROM editions WHERE work_id IS NOT NULL"):
        editions_by_work[e["work_id"]].append(e)
    conn.close()

    rows: list[dict] = []
    stats = Counter()
    by_method = Counter()
    by_conf = Counter()
    topic_counts = Counter()
    top_by_status = {"canonical": Counter(), "provisional": Counter()}
    zero_by_cat = Counter()
    spot_checks: dict[str, list[dict]] = {}
    spot_patterns = ("swapna", "sushruta", "rasaratna", "natya", "manusmriti", "bhagavad", "ramayan",
                     "mahabharat", "yoga", "ayurveda", "jyotish", "vastu", "sangita", "kavya", "purana",
                     "upanishad", "stotra", "sahasranama", "tantra", "jain")

    for wi, w in enumerate(works):
        if limit and wi >= limit:
            break
        wid = w["id"]
        status = w["status"] or "provisional"
        title_en = w["title_en"] or w["title_translit"] or w["title_sa"] or wid
        aliases_raw = w["aliases"]
        try:
            aliases = json.loads(aliases_raw) if aliases_raw else []
        except Exception:
            aliases = [aliases_raw] if aliases_raw else []
        title_text = " ".join(str(x) for x in [w["title_en"], w["title_translit"], w["title_sa"]] + list(aliases) if x)
        cat = (w["category"] or "").strip().lower()
        subcat = (w["subcategory"] or "").strip().lower()
        cands: dict[str, dict] = {}

        if status == "canonical" and wid in canon_rows_by_work:
            crows = canon_rows_by_work[wid]
            crows_sorted = sorted(crows, key=lambda r: (0 if (r.get("confidence") or "").lower() == "high" else 1))
            for r in crows_sorted[:MAX_TOPICS]:
                note = str(r.get("note") or "canon work_topics.yaml")
                method = "canon-curated" if "curated" in note.lower() else "canon-rule"
                conf = str(r.get("confidence") or "high").lower()
                _add_cand(cands, topic_ids, r["topic_id"], conf, method, f"canon work_topics.yaml: {note}")
            stats["canon_rows_used"] += min(len(crows_sorted), MAX_TOPICS)
            if len(crows_sorted) > MAX_TOPICS:
                stats["canon_rows_capped"] += len(crows_sorted) - MAX_TOPICS
            if len(cands) < MIN_TOPICS:
                for tid, conf, alias in _map_title(title_text, idx, topic_ids):
                    if conf in ("high", "medium"):
                        _add_cand(cands, topic_ids, tid, conf, "title-rule", f"title match: {alias}")
                for tid, conf, pat in _apply_keyword_rules(fold_latin(title_text), topic_ids):
                    _add_cand(cands, topic_ids, tid, conf, "keyword-rule", f"keyword: {pat}")
                for tid in CATEGORY_MAP.get(cat, []):
                    _add_cand(cands, topic_ids, tid, "medium", "category-rule", f"category: {cat}")
                for tid in SUBCATEGORY_MAP.get(subcat, []):
                    _add_cand(cands, topic_ids, tid, "medium", "category-rule", f"subcategory: {subcat}")
                stats["canon_supplemented"] += 1
        else:
            eds = editions_by_work.get(wid, [])
            sig = _extract_edition_signals(eds)
            for val, src in sig["subjects"]:
                for tid, conf in _map_subject_value(val, idx, exact, topic_ids):
                    _add_cand(cands, topic_ids, tid, conf, "ia-subject", f"{src}: {val}")
            for tok in sig["sd_tokens"]:
                for tid, conf in _map_subject_value(tok, idx, exact, topic_ids):
                    _add_cand(cands, topic_ids, tid, conf, "ia-subject", f"sd category: {tok}")
            title_hits = _map_title(title_text, idx, topic_ids)
            for tid, conf, alias in title_hits:
                if conf in ("high", "medium"):
                    _add_cand(cands, topic_ids, tid, conf, "title-rule", f"title match: {alias}")
            folded = fold_latin(title_text)
            for tid, conf, pat in _apply_keyword_rules(folded, topic_ids):
                _add_cand(cands, topic_ids, tid, conf, "keyword-rule", f"keyword: {pat}")
            extra_text = " ".join(sig["extra_texts"][:20])
            if extra_text:
                for tid, conf, alias in _map_title(extra_text, idx, topic_ids):
                    if conf in ("high", "medium"):
                        _add_cand(cands, topic_ids, tid, conf, "title-rule", f"edition metadata match: {alias}")
            if len(cands) < MIN_TOPICS:
                for tid in CATEGORY_MAP.get(cat, []):
                    _add_cand(cands, topic_ids, tid, "medium", "category-rule", f"category: {cat}")
                for tid in SUBCATEGORY_MAP.get(subcat, []):
                    _add_cand(cands, topic_ids, tid, "medium", "category-rule", f"subcategory: {subcat}")
            if len(cands) < MIN_TOPICS:
                for tid, conf, alias in title_hits:
                    if conf == "low":
                        _add_cand(cands, topic_ids, tid, "low", "title-rule", f"title match: {alias}")

        folded_title = fold_latin(title_text)
        dev_title = norm_dev(title_text)
        for pat, drop_tids in TITLE_EXCLUSIONS:
            if re.search(pat, folded_title):
                for tid in drop_tids:
                    cands.pop(tid, None)
        if "buddha" in folded_title and "avatara" not in folded_title:
            cands.pop("buddha-avatara", None)
        if "मित्रभेद" in dev_title or "पञ्चतन्त्र" in dev_title:
            for tid in ("tantra", "shaktism", "shakta-tantra", "vaishnava-agama", "mitra-aditya"):
                cands.pop(tid, None)
        if "chakradhara" in folded_title or "चक्रधर" in dev_title:
            cands.pop("chakras", None)

        selected = _select(cands, topic_order)
        if status != "canonical" or wid not in canon_rows_by_work:
            selected = _apply_expansions(selected, topic_ids)
        if not selected:
            stats["works_without_topics"] += 1
            zero_by_cat[cat or "none"] += 1
            continue
        stats["works_with_topics"] += 1
        n = len(selected)
        if MIN_TOPICS <= n <= MAX_TOPICS:
            stats["works_3_to_10"] += 1
        elif n < MIN_TOPICS:
            stats["works_lt3"] += 1
        else:
            stats["works_gt10"] += 1
        stats[f"works_{status}"] += 1
        for c in selected:
            rows.append(_row(wid, title_en, c))
            by_method[c["method"]] += 1
            by_conf[c["confidence"]] += 1
            topic_counts[c["tid"]] += 1
            top_by_status[status][c["tid"]] += 1
        low = title_en.lower()
        if any(p in low for p in spot_patterns) and len(spot_checks) < 60:
            key = f"{wid} | {title_en[:80]}"
            spot_checks[key] = [{"topic_id": c["tid"], "confidence": c["confidence"], "method": c["method"]}
                                for c in selected]

    n_rows = write_jsonl_atomic(WORK_TOPICS_JSONL, rows)
    total_works = len(works) if not limit else min(limit, len(works))
    stats_out = {
        "generated_at": now_iso(),
        "works_total": total_works,
        "works_with_topics": stats["works_with_topics"],
        "works_without_topics": stats["works_without_topics"],
        "works_3_to_10": stats["works_3_to_10"],
        "works_lt3": stats["works_lt3"],
        "works_gt10": stats["works_gt10"],
        "works_canonical_with_topics": stats["works_canonical"],
        "works_provisional_with_topics": stats["works_provisional"],
        "canon_rows_used": stats["canon_rows_used"],
        "canon_rows_capped": stats["canon_rows_capped"],
        "canon_supplemented": stats["canon_supplemented"],
        "rows": n_rows,
        "distinct_topics_used": len(topic_counts),
        "by_method": dict(by_method.most_common()),
        "by_confidence": dict(by_conf.most_common()),
        "top_topics": [{"topic_id": t, "works": c, "name": topic_by_id.get(t, {}).get("name")}
                       for t, c in topic_counts.most_common(40)],
        "top_topics_canonical": [{"topic_id": t, "works": c} for t, c in top_by_status["canonical"].most_common(20)],
        "top_topics_provisional": [{"topic_id": t, "works": c} for t, c in top_by_status["provisional"].most_common(30)],
        "zero_by_category": dict(zero_by_cat.most_common(20)),
        "spot_checks": spot_checks,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    save_json_atomic(STATS_PATH, stats_out)
    log(f"work_topics.jsonl: {n_rows} rows, {stats['works_with_topics']}/{total_works} works tagged "
        f"({stats['works_3_to_10']} with 3-10, {stats['works_lt3']} with <3, {stats['works_without_topics']} with 0), "
        f"{len(topic_counts)} distinct topics ({stats_out['elapsed_sec']}s)", "assign")
    return stats_out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    if args.status:
        print(json.dumps(load_json(STATS_PATH, default={}), ensure_ascii=False, indent=2))
        return 0
    out = run(limit=args.limit)
    print(json.dumps({k: v for k, v in out.items() if k not in ("spot_checks", "top_topics", "top_topics_canonical", "top_topics_provisional")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
