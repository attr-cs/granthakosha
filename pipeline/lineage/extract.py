#!/usr/bin/env python3
"""Granthakosha lineage extractor.

Reads raw item metadata from:
  data/lineage-extracted/sample/items.jsonl   (IA sample, see sample_ia.py)
  catalog/raw/*/items.jsonl                   (sibling source threads, Source raw contract)
  catalog/raw/*.jsonl                         (e.g. data thread's internet_archive.jsonl)
and writes:
  data/lineage-extracted/edges_raw.jsonl      (one row per item evidence, resumable log)
  data/lineage-extracted/edges.jsonl          (deduplicated edges, one per relation pair)
  data/lineage-extracted/persons.jsonl        (extracted persons + roles + counts)
  data/lineage-extracted/stats.json
  data/lineage-extracted/summary.md
  data/lineage-extracted/state.json           (resume offsets)
  data/lineage-extracted/logs/extract.log

Resumable: per-input byte offsets are checkpointed; existing raw edge ids are
loaded on start so a crash between append and checkpoint cannot duplicate.

Usage:
  python pipeline/lineage/extract.py                 # resume / process new inputs
  python pipeline/lineage/extract.py --rebuild       # start from scratch
  python pipeline/lineage/extract.py --limit 2000    # smoke test
  python pipeline/lineage/extract.py --status
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from patterns import (  # noqa: E402
    PERSON_ALIASES, PERSON_GAZETTEER, WORK_GAZETTEER, classify_person, fold, is_junk_person,
    match_work, slugify, valid_person,
)
from relevance import is_relevant  # noqa: E402
from rules import (  # noqa: E402
    extract_title, new_findings, person_display, pick_base, split_persons_orig,
)

ROOT = HERE.parents[1]
OUT_DIR = ROOT / "data" / "lineage-extracted"
SAMPLE = OUT_DIR / "sample" / "items.jsonl"
EDGES = OUT_DIR / "edges.jsonl"
EDGES_RAW = OUT_DIR / "edges_raw.jsonl"
PERSONS = OUT_DIR / "persons.jsonl"
STATS = OUT_DIR / "stats.json"
SUMMARY = OUT_DIR / "summary.md"
STATE = OUT_DIR / "state.json"
LOG = OUT_DIR / "logs" / "extract.log"
CANON_WORKS = ROOT / "data" / "canon" / "works.yaml"
CANON_PERSONS = ROOT / "data" / "canon" / "persons.yaml"
CANON_LINEAGE = ROOT / "data" / "canon" / "lineage.yaml"

ROLE_BY_RELATION = {
    "commented_by": "commentator",
    "translated_by": "translator",
    "revised_by": "editor",
    "authored_by": "author",
}
REL_ORDER = ["commentary_on", "commented_by", "translation_of", "translated_by", "revised_by",
             "authored_by", "part_of"]
CONF_RANK = {"high": 3, "medium": 2, "low": 1}
QUALITY_RANK = {"canon": 3, "known": 2, "extracted": 1}
AGGREGATE_SOURCES = {"gitasupersite", "valmikiramayan", "vedicscriptures", "vedabase",
                     "mahabharata", "bhagavad-gita-org"}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"{now_iso()} {msg}\n")


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"inputs": {}, "updated_at": None}


def save_state(state: dict) -> None:
    state["updated_at"] = now_iso()
    tmp = STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, STATE)


# ---------------------------------------------------------------------------
# Canon resolution (data/canon/works.yaml, persons.yaml, lineage.yaml)
# ---------------------------------------------------------------------------

def _yaml_list(path: Path, keys: tuple[str, ...] = ("works", "persons", "edges", "items", "entries", "data")) -> list[dict]:
    if not path.exists():
        return []
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(data, dict):
        for k in keys:
            if isinstance(data.get(k), list):
                data = data[k]
                break
        else:
            data = list(data.values()) if data and all(isinstance(v, dict) for v in data.values()) else []
    if not isinstance(data, list):
        return []
    return [x for x in data if isinstance(x, dict)]


def _as_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if x is not None and str(x).strip()]
    s = str(v).strip()
    return [s] if s else []


def _key_variants(k: str) -> list[str]:
    out = [k]
    if k.endswith("s"):
        out.append(k[:-1])
    else:
        out.append(k + "s")
    for x in list(out):
        if "w" in x:
            out.append(x.replace("w", "v"))
        if "v" in x:
            out.append(x.replace("v", "w"))
    return list(dict.fromkeys(out))


class Resolver:
    def __init__(self) -> None:
        self.work_alias: dict[str, tuple[str, str]] = {}
        self.person_alias: dict[str, tuple[str, str]] = {}
        self.works_by_id: dict[str, dict] = {}
        self.persons_by_id: dict[str, str] = {}
        self.commentary_map: dict[tuple[str, str], tuple[str, str]] = {}
        self.parent_map: dict[str, str] = {}
        self.author_map: dict[str, str] = {}
        self.part_of_map: dict[str, str] = {}
        self.canon_edge_keys: set[tuple] = set()
        self.work_count = 0
        self.person_count = 0
        self._load_works()
        self._load_persons()
        self._load_lineage_keys()

    def _load_works(self) -> None:
        rows = _yaml_list(CANON_WORKS, ("works", "items", "entries", "data"))
        self.work_count = len(rows)
        for w in rows:
            wid = str(w.get("id") or "").strip()
            if not wid:
                continue
            display = (w.get("title_en") or w.get("title_translit") or w.get("title_sa")
                       or w.get("name") or w.get("title") or wid)
            display = str(display).strip()
            self.works_by_id[wid] = {"id": wid, "title": display}
            parent = w.get("parent_work_id")
            author = w.get("author_id")
            if parent:
                self.parent_map[wid] = str(parent)
            if author:
                self.author_map[wid] = str(author)
            if parent and author:
                self.commentary_map[(str(parent), str(author))] = (wid, display)
            po = w.get("part_of_work_id")
            if po:
                self.part_of_map[wid] = str(po)
            names = [wid.replace("-", " "), wid, display, w.get("title_sa"), w.get("title_translit"),
                     w.get("title_en"), w.get("name"), w.get("title")]
            names += _as_list(w.get("aliases"))
            for n in names:
                if not n:
                    continue
                k = slugify(fold(str(n)))
                if k and k != "unknown":
                    self.work_alias.setdefault(k, (wid, display))

    def _load_persons(self) -> None:
        rows = _yaml_list(CANON_PERSONS, ("persons", "items", "entries", "data"))
        self.person_count = len(rows)
        for p in rows:
            pid = str(p.get("id") or "").strip()
            if not pid:
                continue
            display = str(p.get("name") or p.get("display") or pid).strip()
            self.persons_by_id[pid] = display
            names = [pid.replace("-", " "), pid, display, p.get("name")]
            names += _as_list(p.get("aliases"))
            for n in names:
                if not n:
                    continue
                k = slugify(fold(str(n)))
                if k and k != "unknown":
                    self.person_alias.setdefault(k, (pid, display))

    def _load_lineage_keys(self) -> None:
        for e in _yaml_list(CANON_LINEAGE, ("edges", "lineage", "items")):
            rel = e.get("relation")
            fi, ti = e.get("from_id"), e.get("to_id")
            if rel and fi and ti:
                self.canon_edge_keys.add((e.get("from_type"), fi, e.get("to_type"), ti, rel))

    def _match(self, table: dict[str, tuple[str, str]], keys: list[str], allow_contains: bool = True):
        if not table:
            return None
        for k in keys:
            if not k:
                continue
            for v in _key_variants(k):
                if v in table:
                    return table[v]
        if not allow_contains:
            return None
        for k in keys:
            if not k:
                continue
            toks = k.split("-")
            n = len(toks)
            best = None
            for i in range(n):
                for j in range(i + 1, min(n, i + 8) + 1):
                    cand = "-".join(toks[i:j])
                    if len(cand) >= 5 and cand in table:
                        if best is None or len(cand) > best[0]:
                            best = (len(cand), table[cand])
            if best:
                return best[1]
        return None

    def resolve_work(self, display: str, key: str, raw: str) -> dict:
        keys = [key, slugify(fold(raw)), slugify(fold(display))]
        m = self._match(self.work_alias, keys)
        if m:
            return {"id": m[0], "title": m[1], "key": key, "canon": True}
        return {"id": None, "title": display, "key": key, "canon": False}

    def resolve_person(self, display: str, key: str) -> dict:
        keys = [key, slugify(fold(display))]
        if key in PERSON_ALIASES:
            ck = PERSON_ALIASES[key]
            keys.append(ck)
            keys.append(slugify(fold(PERSON_GAZETTEER[ck]["display"])))
            for a in PERSON_GAZETTEER[ck].get("aliases", []):
                keys.append(slugify(fold(a)))
        m = self._match(self.person_alias, keys, allow_contains=False)
        if m:
            return {"id": m[0], "name": m[1], "key": key, "canon": True}
        return {"id": None, "name": display, "key": key, "canon": False}


# ---------------------------------------------------------------------------
# Input normalization
# ---------------------------------------------------------------------------

def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, list):
        return "; ".join(str(x).strip() for x in v if x is not None and str(x).strip())
    return str(v).strip()


def normalize_record(rec: dict) -> dict | None:
    """Normalize either the Source raw contract shape or harvest_ia.py's shape."""
    if not isinstance(rec, dict):
        return None
    if rec.get("title") is not None:
        source = str(rec.get("source") or "unknown")
        sid = rec.get("source_item_id")
        source_url = rec.get("source_url")
        title = re.sub(r"^\s*Download Text\s*", "", _text(rec.get("title"))).strip()
        if source == "vedabase":
            title = re.sub(r"\s+[—–-]\s+.*$", "", title).strip()
            title = re.sub(r"\s+(?:[A-Za-z]+\.)?\d+(?:\.\d+)*[a-z]?\s*$", "", title).strip()
        meta = rec.get("metadata") if isinstance(rec.get("metadata"), dict) else {}
        raw = meta.get("raw") if isinstance(meta.get("raw"), dict) else {}
        return {
            "source": source,
            "source_item_id": str(sid) if sid else None,
            "source_url": str(source_url) if source_url else None,
            "title": title,
            "title_sa": _text(rec.get("title_sa")) or None,
            "author": _text(rec.get("author")) or None,
            "commentator": _text(rec.get("commentator")) or None,
            "translator": _text(rec.get("translator")) or None,
            "editor": _text(rec.get("editor")) or None,
            "description": _text(rec.get("description")) or _text(raw.get("description")) or None,
            "raw": raw,
        }
    raw = rec.get("raw")
    if isinstance(raw, dict):
        source = str(rec.get("source") or "internet_archive")
        ident = raw.get("identifier")
        sid = f"ia:{ident}" if ident else None
        source_url = rec.get("source_url") or (f"https://archive.org/details/{ident}" if ident else None)
        title = _text(raw.get("title")) or (str(ident) if ident else "")
        return {
            "source": source,
            "source_item_id": sid,
            "source_url": str(source_url) if source_url else None,
            "title": title,
            "title_sa": title if any("\u0900" <= ch <= "\u097f" for ch in title) else None,
            "author": None,
            "commentator": None,
            "translator": None,
            "editor": None,
            "description": _text(raw.get("description")) or None,
            "raw": raw,
        }
    return None


def evidence_edition_id(item: dict) -> str | None:
    sid = item.get("source_item_id")
    source = item.get("source") or "unknown"
    if sid:
        if ":" in sid:
            return sid
        if source == "internet_archive":
            return f"ia:{sid}"
        return f"{source}:{sid}"
    return item.get("source_url")


def _subject(item: dict) -> str:
    raw = item.get("raw") or {}
    s = raw.get("subject")
    if isinstance(s, list):
        return " ".join(str(x) for x in s if x)
    return str(s or "")


# ---------------------------------------------------------------------------
# Findings -> edges
# ---------------------------------------------------------------------------

_ROLE_SUFFIX = re.compile(
    r"^(?:ed|ed\.|editor|edited|tr|tr\.|translator|translated|comp|comp\.|compiler|compiled|"
    r"joint editor|assistant editor|associate editor|general editor|chief editor|managing editor|"
    r"honorary editor|author|authors|foreword|preface|introduction)$",
    re.IGNORECASE,
)
_ROLE_WORDS = re.compile(
    r"\b(?:master|swami|sri|shri|pandit|editor|translator|compiler|author|publisher|proprietor|"
    r"secretary|president|director|manager|superintendent|collector|commissioner|saint|sage|"
    r"guru|acharya|professor|doctor|dr|rev|father|bishop|lord|lady|king|prince|maharaja|raja)\b",
    re.IGNORECASE,
)


def parse_field_persons(val: str) -> list[str]:
    """Parse a structured metadata field (author/commentator/translator/editor)."""
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(val or ""))
    s = re.sub(r"\s+", " ", s).strip(" ,;:")
    if not s:
        return []
    out: list[str] = []
    for chunk in re.split(r"\s*[;|]\s*", s):
        chunk = chunk.strip(" ,;:")
        if not chunk:
            continue
        m = re.match(r"^([^,]+),\s*([^,]+?)(?:,\s*([^,]+))?$", chunk)
        if m and not re.search(r"\band\b|&", chunk, re.IGNORECASE):
            last, first, extra = m.group(1).strip(), m.group(2).strip(), (m.group(3) or "").strip()
            if last.lower().startswith("the ") or _ROLE_WORDS.search(last):
                # "The Samvat Master, Iswarananda Giriji" -> use the second part
                out.append(first)
                continue
            if len(first.split()) <= 4 and len(last.split()) <= 3:
                out.append(f"{first} {last}".strip())
                continue
        for p in split_persons_orig(chunk):
            out.append(p)
    return out


def extract_fields(item: dict, F: dict) -> None:
    """Merge structured metadata fields (commentator/translator/editor/author)."""
    source = item.get("source") or ""
    for field, bucket, flag in (
        ("commentator", "commentators", "commentary"),
        ("translator", "translators", "translation"),
        ("editor", "editors", None),
        ("author", "authors", None),
    ):
        if field == "author" and source == "internet_archive":
            # IA/DLI `creator` is usually the scanning centre / uploader, not the author.
            continue
        val = item.get(field)
        if not val:
            continue
        ev = f"metadata.{field}: {val}"[:240]
        added = False
        for p in parse_field_persons(val):
            if not valid_person(p, explicit=True):
                continue
            pd = person_display(p)
            if not pd:
                continue
            key, name, known = pd
            if any(x["key"] == key for x in F[bucket]):
                continue
            F[bucket].append({"key": key, "name": name, "known": known, "evidence": ev,
                              "conf": "high", "rule": f"field_{field}"})
            added = True
        if added:
            if flag == "commentary":
                if not F["commentary"] or F["commentary_conf"] != "high":
                    F["commentary"] = True
                    F["commentary_conf"] = "high"
                    F["commentary_evidence"] = ev
                if "field_commentator" not in F["rules"]:
                    F["rules"].append("field_commentator")
            elif flag == "translation":
                if not F["translation"] or F["translation_conf"] != "high":
                    F["translation"] = True
                    F["translation_conf"] = "high"
                    F["translation_evidence"] = ev
                if "field_translator" not in F["rules"]:
                    F["rules"].append("field_translator")
            else:
                r = f"field_{field}"
                if r not in F["rules"]:
                    F["rules"].append(r)


def raw_edge_id(source: str, sid: str | None, relation: str, from_key: str, to_key: str, to_title: str) -> str:
    if source in AGGREGATE_SOURCES:
        sid = None
    h = hashlib.sha1(f"{source}|{sid}|{relation}|{from_key}|{to_key}|{to_title}".encode("utf-8")).hexdigest()
    return "lnr:" + h[:16]


def agg_edge_id(from_type: str, from_ref: str, to_type: str, to_ref: str, relation: str) -> str:
    h = hashlib.sha1(f"{from_type}|{from_ref}|{to_type}|{to_ref}|{relation}".encode("utf-8")).hexdigest()
    return "ln:" + h[:16]


def build_edges(item: dict, F: dict, resolver: Resolver) -> list[dict]:
    title = item["title"]
    if not title or len(title.strip()) < 3 or title.strip().lower() in ("download text", "download", "text", "pdf"):
        return []
    base = pick_base(F, title)
    item_key = slugify(title)
    item_res = resolver.resolve_work(title, item_key, title)
    base_res = None
    if base:
        display, key, raw_clean, base_rule = base
        base_res = resolver.resolve_work(display, key, raw_clean)
    src = item["source"]
    sid = item.get("source_item_id")
    eid = evidence_edition_id(item)
    url = item.get("source_url")
    seen: dict[tuple, dict] = {}

    def add(from_type, from_id, from_title, from_key, to_type, to_id, to_title, to_key,
            relation, evidence, confidence, rule, person_quality=None):
        if not from_title or not to_title:
            return
        if from_id and to_id and from_id == to_id:
            return
        if relation == "part_of" and from_key == to_key:
            return
        k = (relation, from_key, to_key, to_title)
        canon_dup = bool(
            from_id and to_id and (from_type, from_id, to_type, to_id, relation) in resolver.canon_edge_keys
        )
        e = {
            "id": raw_edge_id(src, sid, relation, from_key, to_key, to_title),
            "from_type": from_type,
            "from_id": from_id,
            "from_title": from_title,
            "to_type": to_type,
            "to_id": to_id,
            "to_title": to_title,
            "relation": relation,
            "evidence": (evidence or "")[:240],
            "evidence_quote": (evidence or "")[:240],
            "source_url": url,
            "confidence": confidence,
            "evidence_edition_id": eid,
            "source": src,
            "source_item_id": sid,
            "from_key": from_key,
            "to_key": to_key,
            "rule": rule,
            "canon_duplicate": canon_dup,
        }
        if to_type == "person" and person_quality:
            e["person_quality"] = person_quality
        old = seen.get(k)
        if old is None or CONF_RANK.get(confidence, 0) > CONF_RANK.get(old["confidence"], 0):
            seen[k] = e

    base_title = base_res["title"] if base_res else None
    base_id = base_res["id"] if base_res else None
    base_key = base_res["key"] if base_res else None

    # resolve persons once
    person_res: dict[tuple[str, str], dict] = {}
    for bucket in ("commentators", "translators", "editors", "authors"):
        for p in F[bucket]:
            person_res[(bucket, p["key"])] = resolver.resolve_person(p["name"], p["key"])

    # canon commentary work for (base work, commentator)
    commentary_from = None
    if F["commentary"] and base_res and base_res["id"]:
        for p in F["commentators"]:
            pr = person_res.get(("commentators", p["key"]))
            if pr and pr["id"] and (base_res["id"], pr["id"]) in resolver.commentary_map:
                wid, wtitle = resolver.commentary_map[(base_res["id"], pr["id"])]
                commentary_from = {"id": wid, "title": wtitle, "key": wid}
                break

    # work -> work
    if F["commentary"] and base_res and src not in AGGREGATE_SOURCES:
        if commentary_from:
            add("work", commentary_from["id"], commentary_from["title"], commentary_from["key"],
                "work", base_id, base_title, base_key, "commentary_on",
                F["commentary_evidence"], F["commentary_conf"] or "medium", "commentary_on")
        else:
            add("work", None, title, item_key, "work", base_id, base_title, base_key,
                "commentary_on", F["commentary_evidence"], F["commentary_conf"] or "medium",
                "commentary_on")
    if F["translation"] and base_res and src not in AGGREGATE_SOURCES:
        add("work", None, title, item_key, "work", base_id, base_title, base_key,
            "translation_of", F["translation_evidence"], F["translation_conf"] or "medium",
            "translation_of")
    if src not in AGGREGATE_SOURCES:
        for p in F["part_of"]:
            whole = resolver.resolve_work(p["name"], p["key"], p["raw"])
            if p["rule"] in ("part_n", "canto_of") and not whole["id"]:
                continue
            if item_res["canon"]:
                fid, ftitle, fkey = item_res["id"], item_res["title"], item_res["key"]
            else:
                fid, ftitle, fkey = None, title, item_key
            add("work", fid, ftitle, fkey, "work", whole["id"], whole["title"], whole["key"],
                "part_of", p["evidence"], p["conf"], p["rule"])

    # canon fallbacks when the item title itself is a canon work
    if item_res["canon"]:
        wid = item_res["id"]
        if wid in resolver.parent_map and not F["commentary"]:
            parent_id = resolver.parent_map[wid]
            parent = resolver.works_by_id.get(parent_id)
            if parent:
                add("work", wid, item_res["title"], wid, "work", parent_id, parent["title"], parent_id,
                    "commentary_on", title, "medium", "canon_work_parent")
            aid = resolver.author_map.get(wid)
            if aid and aid in resolver.persons_by_id:
                add("work", parent_id, parent["title"] if parent else parent_id, parent_id,
                    "person", aid, resolver.persons_by_id[aid], aid, "commented_by",
                    title, "medium", "canon_work_parent", person_quality="canon")
        if wid in resolver.part_of_map:
            po_id = resolver.part_of_map[wid]
            po = resolver.works_by_id.get(po_id)
            if po:
                add("work", wid, item_res["title"], wid, "work", po_id, po["title"], po_id,
                    "part_of", title, "medium", "canon_work_part_of")

    # work -> person
    def from_work():
        if base_res:
            return base_id, base_title, base_key
        if item_res["canon"]:
            return item_res["id"], item_res["title"], item_res["key"]
        return None, title, item_key

    for bucket, relation in (("commentators", "commented_by"), ("translators", "translated_by"),
                             ("editors", "revised_by"), ("authors", "authored_by")):
        for p in F[bucket]:
            pr = person_res.get((bucket, p["key"]))
            if not pr:
                continue
            if is_junk_person(pr["name"]) or is_junk_person(p["name"]):
                continue
            fid, ftitle, fkey = from_work()
            quality = classify_person(pr["id"], pr["key"], bool(p.get("known")), fid, fkey)
            if quality is None:
                continue
            add("work", fid, ftitle, fkey, "person", pr["id"], pr["name"], pr["key"],
                relation, p["evidence"], p["conf"], p["rule"], person_quality=quality)

    return list(seen.values())


# ---------------------------------------------------------------------------
# Input discovery
# ---------------------------------------------------------------------------

def discover_inputs(include_sample: bool, extra: list[str], only_extra: bool = False) -> list[Path]:
    paths: list[Path] = []
    if only_extra:
        for x in extra:
            p = Path(x)
            if not p.is_absolute():
                p = ROOT / p
            if p.is_file():
                paths.append(p.resolve())
        return paths
    if include_sample and SAMPLE.exists():
        paths.append(SAMPLE)
    raw_dir = ROOT / "catalog" / "raw"
    if raw_dir.exists():
        for p in sorted(raw_dir.glob("*/items.jsonl")):
            if p.is_file():
                dedup = p.with_name("items_dedup.jsonl")
                paths.append(dedup if dedup.is_file() else p)
        for p in sorted(raw_dir.glob("*.jsonl")):
            if p.is_file() and not p.name.endswith("_state.json"):
                paths.append(p)
    for x in extra:
        p = Path(x)
        if not p.is_absolute():
            p = ROOT / p
        if p.is_file():
            paths.append(p)
    seen = set()
    out = []
    for p in paths:
        rp = str(p.resolve())
        if rp not in seen:
            seen.add(rp)
            out.append(p.resolve())
    return out


# ---------------------------------------------------------------------------
# Aggregation: edges.jsonl, persons.jsonl, stats.json, summary.md
# ---------------------------------------------------------------------------

def aggregate_edges() -> int:
    groups: dict[tuple, dict] = {}
    if not EDGES_RAW.exists():
        EDGES.write_text("", encoding="utf-8")
        return 0
    with EDGES_RAW.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            key = (e.get("from_type"), e.get("from_id") or e.get("from_key"),
                   e.get("to_type"), e.get("to_id") or e.get("to_key"), e.get("relation"))
            g = groups.get(key)
            if g is None:
                g = dict(e)
                g["count"] = 1
                g["source_urls"] = [e["source_url"]] if e.get("source_url") else []
                g["evidence_edition_ids"] = [e["evidence_edition_id"]] if e.get("evidence_edition_id") else []
                g["evidence_variants"] = [e["evidence"]] if e.get("evidence") else []
                g["rules"] = [e["rule"]] if e.get("rule") else []
                g["sources"] = [e["source"]] if e.get("source") else []
                g["canon_duplicate"] = bool(e.get("canon_duplicate"))
                groups[key] = g
            else:
                g["count"] += 1
                if CONF_RANK.get(e.get("confidence"), 0) > CONF_RANK.get(g.get("confidence"), 0):
                    for k in ("from_id", "from_title", "from_key", "to_id", "to_title", "to_key",
                              "evidence", "evidence_quote", "source_url", "confidence",
                              "evidence_edition_id", "source", "source_item_id", "rule",
                              "person_quality"):
                        g[k] = e.get(k)
                for field, val, cap in (("source_urls", e.get("source_url"), 5),
                                        ("evidence_edition_ids", e.get("evidence_edition_id"), 5),
                                        ("evidence_variants", e.get("evidence"), 3),
                                        ("rules", e.get("rule"), 6),
                                        ("sources", e.get("source"), 5)):
                    if val and val not in g[field] and len(g[field]) < cap:
                        g[field].append(val)
                if e.get("canon_duplicate"):
                    g["canon_duplicate"] = True
    rows = list(groups.values())
    rel_idx = {r: i for i, r in enumerate(REL_ORDER)}
    rows.sort(key=lambda e: (rel_idx.get(e.get("relation"), 99), -e.get("count", 0), e.get("to_title") or ""))
    with EDGES.open("w", encoding="utf-8", newline="\n") as f:
        for g in rows:
            g["id"] = agg_edge_id(g["from_type"], g.get("from_id") or g.get("from_key") or "",
                                  g["to_type"], g.get("to_id") or g.get("to_key") or "", g["relation"])
            f.write(json.dumps(g, ensure_ascii=False, separators=(",", ":")) + "\n")
    return len(rows)


def aggregate(resolver: Resolver, inputs: list[Path], state: dict) -> dict:
    rel_counts = Counter()
    rel_support = Counter()
    conf_counts = Counter()
    source_counts = Counter()
    rule_counts = Counter()
    persons: dict[str, dict] = {}
    works_to: Counter = Counter()
    unique_pairs = set()
    total = 0
    canon_dups = 0
    edge_quality_counts: Counter = Counter()
    with EDGES.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            total += 1
            cnt = int(e.get("count") or 1)
            rel = e.get("relation")
            rel_counts[rel] += 1
            rel_support[rel] += cnt
            conf_counts[e.get("confidence")] += 1
            for s in (e.get("sources") or [e.get("source")]):
                if s:
                    source_counts[s] += 1
            for r in (e.get("rules") or [e.get("rule")]):
                if r:
                    rule_counts[r] += 1
            if e.get("canon_duplicate"):
                canon_dups += 1
            unique_pairs.add((e.get("from_key"), e.get("to_key"), rel))
            if e.get("to_type") == "work":
                works_to[(e.get("to_key"), e.get("to_title"))] += cnt
            if e.get("to_type") == "person":
                key = e.get("to_key") or slugify(e.get("to_title") or "")
                q = e.get("person_quality") or (
                    "canon" if e.get("to_id") else ("known" if key in PERSON_ALIASES else "extracted")
                )
                edge_quality_counts[q] += 1
                p = persons.get(key)
                if p is None:
                    p = {
                        "key": key,
                        "name": e.get("to_title"),
                        "canon_id": e.get("to_id"),
                        "person_quality": q,
                        "roles": [],
                        "counts": {},
                        "edges": {},
                        "total": 0,
                        "sample_works": [],
                        "sample_evidence": [],
                        "sample_source_urls": [],
                    }
                    persons[key] = p
                if QUALITY_RANK.get(q, 0) > QUALITY_RANK.get(p.get("person_quality"), 0):
                    p["person_quality"] = q
                role = ROLE_BY_RELATION.get(rel, rel)
                p["counts"][role] = p["counts"].get(role, 0) + cnt
                p["edges"][role] = p["edges"].get(role, 0) + 1
                if role not in p["roles"]:
                    p["roles"].append(role)
                p["total"] += cnt
                if e.get("to_id") and not p["canon_id"]:
                    p["canon_id"] = e.get("to_id")
                ft = e.get("from_title")
                if ft and ft not in p["sample_works"] and len(p["sample_works"]) < 6:
                    p["sample_works"].append(ft)
                ev = e.get("evidence")
                if ev and ev not in p["sample_evidence"] and len(p["sample_evidence"]) < 4:
                    p["sample_evidence"].append(ev)
                for su in (e.get("source_urls") or [e.get("source_url")]):
                    if su and su not in p["sample_source_urls"] and len(p["sample_source_urls"]) < 4:
                        p["sample_source_urls"].append(su)

    person_rows = sorted(persons.values(), key=lambda p: (-p["total"], p["name"] or ""))
    persons_by_quality = Counter(p.get("person_quality") or "extracted" for p in person_rows)
    with PERSONS.open("w", encoding="utf-8", newline="\n") as f:
        for p in person_rows:
            p["roles"] = sorted(p["roles"])
            f.write(json.dumps(p, ensure_ascii=False, separators=(",", ":")) + "\n")

    items_total = sum(v.get("items", 0) for v in state.get("inputs", {}).values())
    items_with_edges = sum(v.get("items_with_edges", 0) for v in state.get("inputs", {}).values())
    items_skipped = sum(v.get("skipped_irrelevant", 0) for v in state.get("inputs", {}).values())
    raw_total = 0
    if EDGES_RAW.exists():
        with EDGES_RAW.open("r", encoding="utf-8", errors="replace") as f:
            for _ in f:
                raw_total += 1
    stats = {
        "generated_at": now_iso(),
        "items_processed": items_total,
        "items_with_edges": items_with_edges,
        "items_skipped_irrelevant": items_skipped,
        "edges_raw": raw_total,
        "edges_total": total,
        "edges_unique_triples": len(unique_pairs),
        "edges_canon_duplicate": canon_dups,
        "edges_by_relation": dict(sorted(rel_counts.items(), key=lambda x: -x[1])),
        "evidence_by_relation": dict(sorted(rel_support.items(), key=lambda x: -x[1])),
        "edges_by_confidence": dict(conf_counts),
        "edges_by_source": dict(source_counts),
        "edges_by_rule": dict(sorted(rule_counts.items(), key=lambda x: -x[1])),
        "persons_total": len(person_rows),
        "persons_by_quality": dict(persons_by_quality),
        "edges_by_person_quality": dict(edge_quality_counts),
        "top_persons": [{"name": p["name"], "key": p["key"], "quality": p.get("person_quality"),
                         "count": p["total"]} for p in person_rows[:20]],
        "top_commentators": [{"name": p["name"], "key": p["key"], "count": p["counts"].get("commentator", 0)}
                             for p in sorted(person_rows, key=lambda x: -x["counts"].get("commentator", 0))
                             if p["counts"].get("commentator", 0) > 0][:25],
        "top_translators": [{"name": p["name"], "key": p["key"], "count": p["counts"].get("translator", 0)}
                            for p in sorted(person_rows, key=lambda x: -x["counts"].get("translator", 0))
                            if p["counts"].get("translator", 0) > 0][:25],
        "top_editors": [{"name": p["name"], "key": p["key"], "count": p["counts"].get("editor", 0)}
                        for p in sorted(person_rows, key=lambda x: -x["counts"].get("editor", 0))
                        if p["counts"].get("editor", 0) > 0][:25],
        "top_authors": [{"name": p["name"], "key": p["key"], "count": p["counts"].get("author", 0)}
                        for p in sorted(person_rows, key=lambda x: -x["counts"].get("author", 0))
                        if p["counts"].get("author", 0) > 0][:25],
        "top_target_works": [{"key": k, "title": t, "count": c} for (k, t), c in works_to.most_common(30)],
        "canon": {"works": resolver.work_count, "persons": resolver.person_count,
                  "lineage_edges": len(resolver.canon_edge_keys)},
        "inputs": [{"path": str(p), "items": state.get("inputs", {}).get(str(p), {}).get("items", 0),
                    "edges": state.get("inputs", {}).get(str(p), {}).get("edges", 0),
                    "skipped_irrelevant": state.get("inputs", {}).get(str(p), {}).get("skipped_irrelevant", 0),
                    "done": state.get("inputs", {}).get(str(p), {}).get("done", False)}
                   for p in inputs],
    }
    STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    write_summary(stats)
    return stats


def write_summary(stats: dict) -> None:
    lines = []
    lines.append("# Lineage extraction — summary")
    lines.append("")
    lines.append(f"Generated: {stats['generated_at']}")
    lines.append("")
    lines.append("## Totals")
    lines.append("")
    lines.append(f"- Items processed: **{stats['items_processed']:,}** ({stats['items_with_edges']:,} produced at least one edge; {stats.get('items_skipped_irrelevant', 0):,} IA/Wikisource items skipped as non-Hindu/non-Vedic)")
    lines.append(f"- Raw evidence rows: **{stats['edges_raw']:,}**")
    lines.append(f"- Deduplicated edges: **{stats['edges_total']:,}** ({stats['edges_unique_triples']:,} unique from→to→relation triples; {stats.get('edges_canon_duplicate', 0):,} already present in canon lineage.yaml)")
    lines.append(f"- Persons kept (strict quality filter): **{stats['persons_total']:,}**")
    pq = stats.get("persons_by_quality") or {}
    if pq:
        lines.append(f"- Persons by quality: canon={pq.get('canon', 0):,}, known={pq.get('known', 0):,}, extracted={pq.get('extracted', 0):,}")
    eq = stats.get("edges_by_person_quality") or {}
    if eq:
        lines.append(f"- Person edges by quality: canon={eq.get('canon', 0):,}, known={eq.get('known', 0):,}, extracted={eq.get('extracted', 0):,}")
    lines.append(f"- Canon resolved: works.yaml={stats['canon']['works']} entries, persons.yaml={stats['canon']['persons']} entries, lineage.yaml={stats['canon']['lineage_edges']} edges")
    lines.append("")
    lines.append("Person quality filter: junk/IA-creator/publisher strings are dropped; canon = resolved to data/canon/persons.yaml, known = built-in gazetteer, extracted = passes filter and is tied to a canon/gazetteer work. See README.md for the full blocklist.")
    lines.append("")
    lines.append("## Edges by relation")
    lines.append("")
    lines.append("| relation | edges | supporting items |")
    lines.append("|---|---:|---:|")
    for rel in REL_ORDER:
        if rel in stats["edges_by_relation"]:
            lines.append(f"| {rel} | {stats['edges_by_relation'][rel]:,} | {stats['evidence_by_relation'].get(rel, 0):,} |")
    for rel, c in stats["edges_by_relation"].items():
        if rel not in REL_ORDER:
            lines.append(f"| {rel} | {c:,} | {stats['evidence_by_relation'].get(rel, 0):,} |")
    lines.append("")
    lines.append("## Edges by confidence")
    lines.append("")
    lines.append("| confidence | edges |")
    lines.append("|---|---:|")
    for k in ("high", "medium", "low"):
        if k in stats["edges_by_confidence"]:
            lines.append(f"| {k} | {stats['edges_by_confidence'][k]:,} |")
    lines.append("")
    lines.append("## Edges by source")
    lines.append("")
    lines.append("| source | edges |")
    lines.append("|---|---:|")
    for k, c in sorted(stats["edges_by_source"].items(), key=lambda x: -x[1]):
        lines.append(f"| {k} | {c:,} |")
    lines.append("")
    lines.append("## Rules fired")
    lines.append("")
    lines.append("| rule | edges |")
    lines.append("|---|---:|")
    for k, c in stats["edges_by_rule"].items():
        lines.append(f"| {k} | {c:,} |")
    lines.append("")
    if stats.get("top_persons"):
        lines.append("## Top persons (all relations)")
        lines.append("")
        lines.append("| person | quality | supporting items |")
        lines.append("|---|---|---:|")
        for p in stats["top_persons"]:
            lines.append(f"| {p['name']} | {p.get('quality') or ''} | {p['count']:,} |")
        lines.append("")
    for title, key in (("Top commentators", "top_commentators"), ("Top translators", "top_translators"),
                       ("Top editors / revisers", "top_editors"), ("Top authors", "top_authors")):
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| person | supporting items |")
        lines.append("|---|---:|")
        for p in stats[key]:
            lines.append(f"| {p['name']} | {p['count']:,} |")
        lines.append("")
    lines.append("## Top target works")
    lines.append("")
    lines.append("| work | supporting items |")
    lines.append("|---|---:|")
    for w in stats["top_target_works"]:
        lines.append(f"| {w['title']} | {w['count']:,} |")
    lines.append("")
    lines.append("## Inputs")
    lines.append("")
    lines.append("| file | items | raw edges | skipped (irrelevant) | done |")
    lines.append("|---|---:|---:|---:|---|")
    for i in stats["inputs"]:
        lines.append(f"| {i['path']} | {i['items']:,} | {i['edges']:,} | {i.get('skipped_irrelevant', 0):,} | {i['done']} |")
    lines.append("")
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true", help="truncate outputs and reprocess all inputs")
    ap.add_argument("--no-sample", action="store_true", help="skip data/lineage-extracted/sample/items.jsonl")
    ap.add_argument("--inputs", nargs="*", default=[], help="extra input jsonl files")
    ap.add_argument("--only-inputs", action="store_true", help="process only --inputs (testing)")
    ap.add_argument("--limit", type=int, default=0, help="stop after N new items this run")
    ap.add_argument("--all-items", action="store_true", help="do not filter out non-Hindu/non-Vedic IA items")
    ap.add_argument("--batch", type=int, default=500, help="checkpoint every N items")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.rebuild:
        for p in (EDGES, EDGES_RAW, PERSONS, STATS, SUMMARY, STATE):
            if p.exists():
                p.unlink()
        log("rebuild: cleared outputs and state")

    state = load_state()
    state.setdefault("inputs", {})
    inputs = discover_inputs(not args.no_sample, args.inputs, only_extra=args.only_inputs)

    if args.status:
        for p in inputs:
            st = state["inputs"].get(str(p), {})
            print(f"{p}: offset={st.get('offset', 0)} items={st.get('items', 0)} edges={st.get('edges', 0)} done={st.get('done', False)}")
        n = sum(1 for _ in EDGES.open(encoding="utf-8")) if EDGES.exists() else 0
        r = sum(1 for _ in EDGES_RAW.open(encoding="utf-8")) if EDGES_RAW.exists() else 0
        print(f"edges.jsonl: {n} lines; edges_raw.jsonl: {r} lines")
        return 0

    resolver = Resolver()
    log(f"start: {len(inputs)} inputs, canon works={resolver.work_count}, persons={resolver.person_count}, "
        f"lineage_edges={len(resolver.canon_edge_keys)}")

    existing_ids: set[str] = set()
    if EDGES_RAW.exists():
        with EDGES_RAW.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    existing_ids.add(json.loads(line)["id"])
                except Exception:
                    continue
    log(f"loaded {len(existing_ids)} existing raw edge ids")

    t0 = time.time()
    new_items = 0
    new_edges = 0
    parse_errors = 0
    stop = False

    for path in inputs:
        key = str(path)
        st = state["inputs"].setdefault(key, {"offset": 0, "items": 0, "edges": 0,
                                              "items_with_edges": 0, "skipped_irrelevant": 0, "done": False})
        if st.get("done") and st.get("offset", 0) >= path.stat().st_size:
            continue
        if stop:
            break
        size = path.stat().st_size
        offset = int(st.get("offset", 0))
        if offset > size:
            offset = 0
        log(f"input {path.name}: resume at {offset}/{size} bytes")
        pending_edges: list[dict] = []
        last_flush = time.time()
        with path.open("rb") as f:
            f.seek(offset)
            while True:
                line = f.readline()
                if not line:
                    break
                offset = f.tell()
                try:
                    rec = json.loads(line.decode("utf-8", errors="replace"))
                except Exception:
                    parse_errors += 1
                    st["items"] = st.get("items", 0) + 1
                    continue
                item = normalize_record(rec)
                st["items"] = st.get("items", 0) + 1
                new_items += 1
                if item and item.get("title"):
                    if not args.all_items and not is_relevant(
                        item["source"], item["title"], item.get("description") or "", _subject(item)
                    ):
                        st["skipped_irrelevant"] = st.get("skipped_irrelevant", 0) + 1
                    else:
                        F = extract_title(item["title"])
                        extract_fields(item, F)
                        edges = build_edges(item, F, resolver)
                        if edges:
                            st["items_with_edges"] = st.get("items_with_edges", 0) + 1
                            for e in edges:
                                if e["id"] in existing_ids:
                                    continue
                                existing_ids.add(e["id"])
                                pending_edges.append(e)
                if len(pending_edges) >= args.batch or (time.time() - last_flush) > 3:
                    if pending_edges:
                        with EDGES_RAW.open("a", encoding="utf-8", newline="\n") as ef:
                            for e in pending_edges:
                                ef.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
                        st["edges"] = st.get("edges", 0) + len(pending_edges)
                        new_edges += len(pending_edges)
                        pending_edges = []
                    st["offset"] = offset
                    save_state(state)
                    last_flush = time.time()
                if args.limit and new_items >= args.limit:
                    stop = True
                    break
            if pending_edges:
                with EDGES_RAW.open("a", encoding="utf-8", newline="\n") as ef:
                    for e in pending_edges:
                        ef.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
                st["edges"] = st.get("edges", 0) + len(pending_edges)
                new_edges += len(pending_edges)
                pending_edges = []
            st["offset"] = offset
            if not stop and offset >= size:
                st["done"] = True
            save_state(state)
        log(f"input {path.name}: done={st.get('done')} items={st.get('items')} edges={st.get('edges')}")

    save_state(state)
    n_agg = aggregate_edges()
    stats = aggregate(resolver, inputs, state)
    log(f"finished: +{new_items} items, +{new_edges} raw edges in {time.time()-t0:.1f}s; "
        f"edges={stats['edges_total']} (raw {stats['edges_raw']}) persons={stats['persons_total']} parse_errors={parse_errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
