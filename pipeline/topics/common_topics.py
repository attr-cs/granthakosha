"""Shared helpers for the Granthakosha book-level subject-topic layer (stdlib + PyYAML only).

Owns: pipeline/topics/ and data/topics/.
Reads: data/canon/topics.yaml, data/canon/works.yaml, data/canon/work_topics.yaml,
       data/topics/subject_taxonomy.yaml, data/topics/topics.jsonl,
       catalog/granthakosha.db (works + editions metadata).
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except Exception:  # pragma: no cover
    yaml = None

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "topics"
CATALOG = ROOT / "catalog"
RAW = CATALOG / "raw"
TEXT = CATALOG / "text"
CANON = ROOT / "data" / "canon"
LOGS = DATA / "logs"
DB_PATH = CATALOG / "granthakosha.db"

CANON_YAML = CANON / "topics.yaml"
CANON_WORKS_YAML = CANON / "works.yaml"
CANON_WORK_TOPICS_YAML = CANON / "work_topics.yaml"
TAXONOMY_YAML = DATA / "subject_taxonomy.yaml"
TOPICS_JSONL = DATA / "topics.jsonl"
WORK_TOPICS_JSONL = DATA / "work_topics.jsonl"
EDGES_JSONL = DATA / "topic_edges.jsonl"
MANIFEST_JSON = DATA / "manifest.json"
SUMMARY_MD = DATA / "summary.md"
RUN_LOG = LOGS / "run.log"

TOPIC_TYPES = {
    "concept", "deity", "person", "place", "text", "ritual", "mantra",
    "herb", "festival", "school", "term", "other",
}
TYPE_ALIASES = {
    "concepts": "concept", "deities": "deity", "god": "deity", "gods": "deity",
    "people": "person", "persons": "person", "places": "place", "texts": "text",
    "rituals": "ritual", "mantras": "mantra", "herbs": "herb",
    "festivals": "festival", "schools": "school", "terms": "term",
}

for _d in (DATA, LOGS):
    _d.mkdir(parents=True, exist_ok=True)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# ---------------------------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str, stage: str = "topics") -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [{stage}] {msg}"
    print(line, flush=True)
    try:
        with RUN_LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def read_jsonl(path: Path):
    if not path.exists():
        return
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue


def write_jsonl_atomic(path: Path, records) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    os.replace(tmp, path)
    return n


def save_json_atomic(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def dir_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, _dirs, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def human_bytes(n: int) -> str:
    x = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if x < 1024 or unit == "TB":
            return f"{x:.1f} {unit}" if unit != "B" else f"{int(x)} B"
        x /= 1024
    return f"{n} B"


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

_DIA = {
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ḹ": "l",
    "ṅ": "n", "ñ": "n", "ṭ": "t", "ḍ": "d", "ṇ": "n", "ś": "s", "ṣ": "s",
    "ṃ": "m", "ṁ": "m", "ḥ": "h", "ē": "e", "ō": "o", "ḻ": "l", "ṟ": "r",
    "Ā": "a", "Ī": "i", "Ū": "u", "Ṛ": "r", "Ṝ": "r", "Ḷ": "l", "Ḹ": "l",
    "Ṅ": "n", "Ñ": "n", "Ṭ": "t", "Ḍ": "d", "Ṇ": "n", "Ś": "s", "Ṣ": "s",
    "Ṃ": "m", "Ṁ": "m", "Ḥ": "h", "Ē": "e", "Ō": "o", "Ḻ": "l",
    "’": " ", "‘": " ", "“": " ", "”": " ", "–": " ", "—": " ", "'": " ",
}
_DIA_TABLE = str.maketrans(_DIA)

_DEV_RE = re.compile(r"[\u0900-\u097f]")
_DEV_RUN_RE = re.compile(r"[\u0900-\u0963\u0971-\u097f]+")
_GAP_OK = re.compile(r"^[ \t]+$")
_LAT_TOKEN_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u1E00-\u1EFF][A-Za-z\u00C0-\u024F\u1E00-\u1EFF0-9]*")
_DEV_COMBINING = "\u0900-\u0903\u093a-\u094f\u0951-\u0957\u0962\u0963"
# Devanagari aliases that are common prefixes of other words -> strict boundaries.
STRICT_DEV = {"वर्ण", "ब्रह्म"}
_DEV_COMBINING_SET = set(chr(c) for c in (list(range(0x0900, 0x0904)) + list(range(0x093A, 0x0950)) + list(range(0x0951, 0x0958)) + [0x0962, 0x0963]))


def fold_latin(s: str) -> str:
    """Lowercase, fold diacritics, strip punctuation to single spaces."""
    s = (s or "").translate(_DIA_TABLE).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_dev(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"[^\u0900-\u0963\u0971-\u097f]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def has_dev(s: str) -> bool:
    return bool(_DEV_RE.search(s or ""))


def slugify(s: str, maxlen: int = 80) -> str:
    s = fold_latin(s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:maxlen].strip("-") or "unknown"


def norm_type(t: str | None) -> str:
    if not t:
        return "other"
    k = slugify(str(t))
    if k in TOPIC_TYPES:
        return k
    return TYPE_ALIASES.get(k, "other")


def alias_key(a: str) -> str:
    """Canonical key for an alias: dev:<normalized> or lat:<folded tokens>."""
    if has_dev(a):
        return "dev:" + norm_dev(a)
    return "lat:" + fold_latin(a)


def singular_key(k: str) -> str:
    """Loose singular form for dedupe (lat keys only)."""
    if not k.startswith("lat:"):
        return k
    toks = k[4:].split()
    if not toks:
        return k
    last = toks[-1]
    if len(last) > 4 and last.endswith("ies"):
        last = last[:-3] + "y"
    elif len(last) > 3 and last.endswith("s") and not last.endswith("ss"):
        last = last[:-1]
    toks[-1] = last
    return "lat:" + " ".join(toks)


# ---------------------------------------------------------------------------
# Seed topics
# ---------------------------------------------------------------------------

def _normalize_topic(raw: dict, seed_source: str, seen_ids: set[str]) -> dict | None:
    if not isinstance(raw, dict):
        return None
    name = str(raw.get("name") or raw.get("name_en") or raw.get("name_sa") or raw.get("id") or "").strip()
    if not name:
        return None
    tid = slugify(str(raw.get("id") or name))
    base = tid
    i = 2
    while tid in seen_ids:
        tid = f"{base}-{i}"
        i += 1
    seen_ids.add(tid)
    aliases = []
    raw_aliases = raw.get("aliases") or []
    if isinstance(raw_aliases, str):
        raw_aliases = [x.strip() for x in raw_aliases.split(",") if x.strip()]
    for a in raw_aliases:
        if isinstance(a, str) and a.strip():
            aliases.append(a.strip())
    name_sa = str(raw.get("name_sa") or "").strip()
    if name_sa and name_sa not in aliases:
        aliases.append(name_sa)
    if name not in aliases:
        aliases.insert(0, name)
    part_of = raw.get("part_of") or []
    if isinstance(part_of, str):
        part_of = [part_of]
    part_of = [slugify(str(p)) for p in part_of if p]
    return {
        "id": tid,
        "name": name,
        "name_sa": name_sa or None,
        "aliases": aliases,
        "type": norm_type(raw.get("type")),
        "description": str(raw.get("description") or "").strip() or None,
        "parent_topic_id": slugify(str(raw["parent_topic_id"])) if raw.get("parent_topic_id") else None,
        "source_url": raw.get("source_url") or None,
        "status": str(raw.get("status") or ("canonical" if seed_source == "seed" else "canonical")).lower(),
        "part_of": part_of,
        "seed_source": seed_source,
    }


def _read_yaml_topics(path: Path):
    if yaml is None or not path.exists():
        return []
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"failed to parse {path}: {e}", "seed")
        return []
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for k in ("topics", "items", "rows"):
            if isinstance(doc.get(k), list):
                return doc[k]
    return []


def load_canon_topics() -> tuple[list[dict], dict]:
    """Load canonical subject topics from data/canon/topics.yaml."""
    topics: list[dict] = []
    seen_ids: set[str] = set()
    raw = _read_yaml_topics(CANON_YAML)
    for r in raw:
        t = _normalize_topic(r, "canon", seen_ids)
        if t:
            t["status"] = "canonical"
            t["seed_source"] = "canon"
            topics.append(t)
    ids = {t["id"] for t in topics}
    for t in topics:
        if t["parent_topic_id"] and t["parent_topic_id"] not in ids:
            t["parent_topic_id"] = None
        t["part_of"] = [p for p in t["part_of"] if p in ids and p != t["id"]]
    return topics, {"canon_count": len(topics), "canon_path": str(CANON_YAML)}


def load_taxonomy_topics() -> tuple[list[dict], dict]:
    """Load provisional taxonomy topics from data/topics/subject_taxonomy.yaml."""
    topics: list[dict] = []
    seen_ids: set[str] = set()
    raw = _read_yaml_topics(TAXONOMY_YAML)
    for r in raw:
        t = _normalize_topic(r, "taxonomy", seen_ids)
        if t:
            t["status"] = str(r.get("status") or "provisional").lower()
            t["seed_source"] = "taxonomy"
            t["taxonomy_domain"] = r.get("taxonomy_domain")
            t["taxonomy_kind"] = r.get("taxonomy_kind")
            topics.append(t)
    return topics, {"taxonomy_count": len(topics), "taxonomy_path": str(TAXONOMY_YAML)}


def load_all_topics() -> tuple[list[dict], dict]:
    """Merge canon topics (first, canonical) with taxonomy topics (provisional)."""
    canon, cmeta = load_canon_topics()
    tax, tmeta = load_taxonomy_topics()
    topics = list(canon)
    seen_ids = {t["id"] for t in topics}
    alias_keys = {alias_key(a) for t in topics for a in t["aliases"]}
    added = 0
    skipped_id = 0
    skipped_alias = 0
    for t in tax:
        if t["id"] in seen_ids:
            skipped_id += 1
            continue
        primary = {alias_key(t["name"])}
        if t.get("name_sa"):
            primary.add(alias_key(t["name_sa"]))
        if primary & alias_keys:
            skipped_alias += 1
            continue
        topics.append(t)
        seen_ids.add(t["id"])
        alias_keys.update(alias_key(a) for a in t["aliases"])
        added += 1
    ids = {t["id"] for t in topics}
    for t in topics:
        if t["parent_topic_id"] and t["parent_topic_id"] not in ids:
            t["parent_topic_id"] = None
        t["part_of"] = [p for p in t["part_of"] if p in ids and p != t["id"]]
    meta = {"canon_count": cmeta["canon_count"], "taxonomy_count": tmeta["taxonomy_count"],
            "taxonomy_added": added, "taxonomy_skipped_id": skipped_id,
            "taxonomy_skipped_alias": skipped_alias}
    return topics, meta


def load_canon_works() -> list[dict]:
    if yaml is None or not CANON_WORKS_YAML.exists():
        return []
    try:
        doc = yaml.safe_load(CANON_WORKS_YAML.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"failed to parse {CANON_WORKS_YAML}: {e}", "canon")
        return []
    if isinstance(doc, dict):
        doc = doc.get("works") or doc.get("items") or []
    return doc if isinstance(doc, list) else []


def load_canon_work_topics() -> list[dict]:
    if yaml is None or not CANON_WORK_TOPICS_YAML.exists():
        return []
    try:
        doc = yaml.safe_load(CANON_WORK_TOPICS_YAML.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"failed to parse {CANON_WORK_TOPICS_YAML}: {e}", "canon")
        return []
    if isinstance(doc, dict):
        doc = doc.get("work_topics") or doc.get("items") or []
    return doc if isinstance(doc, list) else []


def topic_to_row(t: dict) -> dict:
    return {
        "id": t["id"],
        "name": t["name"],
        "name_sa": t["name_sa"],
        "aliases": t["aliases"],
        "type": t["type"],
        "description": t["description"],
        "parent_topic_id": t["parent_topic_id"],
        "source_url": t["source_url"],
        "status": t["status"],
        "part_of": t.get("part_of") or [],
        "seed_source": t.get("seed_source") or "seed",
    }


# ---------------------------------------------------------------------------
# Alias index + matcher
# ---------------------------------------------------------------------------

class AliasIndex:
    """Token n-gram index for Latin aliases + run-indexed matcher for Devanagari."""

    def __init__(self, topics: list[dict]):
        self.topics = topics
        self.topic_by_id = {t["id"]: t for t in topics}
        self.topic_order = {t["id"]: i for i, t in enumerate(topics)}
        self.dropped_aliases: list[dict] = []
        self.resolved_ambiguous: list[dict] = []
        self.primary_keys: dict[str, set[str]] = {}
        for t in topics:
            keys = {alias_key(t["name"])}
            if t.get("name_sa"):
                keys.add(alias_key(t["name_sa"]))
            self.primary_keys[t["id"]] = keys

        by_key: dict[str, list[dict]] = defaultdict(list)
        for t in topics:
            for a in t["aliases"]:
                a = (a or "").strip()
                if not a:
                    continue
                if has_dev(a):
                    k = alias_key(a)
                    by_key[k].append({"topic_id": t["id"], "alias": a, "kind": "dev"})
                else:
                    folded = fold_latin(a)
                    toks = folded.split()
                    if not toks:
                        continue
                    k = "lat:" + " ".join(toks)
                    by_key[k].append({"topic_id": t["id"], "alias": a, "kind": "lat", "tokens": toks})
                    if len(toks) > 1:
                        joined = "".join(toks)
                        if len(joined) >= 8:
                            jk = "lat:" + joined
                            by_key[jk].append({"topic_id": t["id"], "alias": a, "kind": "lat",
                                               "tokens": [joined], "joined": True})

        self.lat_index: dict[str, list[dict]] = defaultdict(list)
        self.lat_sensitive: list[dict] = []
        self.dev_by_key: dict[str, list[dict]] = defaultdict(list)
        self.dev_multi: list[dict] = []
        self.dev_multi_by_first: dict[str, list[dict]] = defaultdict(list)

        for k, entries in by_key.items():
            tids = {e["topic_id"] for e in entries}
            if len(tids) > 1:
                prim = [e for e in entries if k in self.primary_keys[e["topic_id"]]]
                prim_tids = sorted({e["topic_id"] for e in prim}, key=lambda x: self.topic_order[x])
                if prim_tids:
                    chosen = prim_tids[0]
                    entries = [e for e in entries if e["topic_id"] == chosen]
                    self.resolved_ambiguous.append({"key": k, "chosen": chosen, "others": prim_tids[1:],
                                                    "aliases": sorted({e["alias"] for e in prim})})
                else:
                    if k.startswith("lat:"):
                        raw_sets: dict[str, set] = defaultdict(set)
                        for e in entries:
                            raw_sets[e["topic_id"]].add(e["alias"])
                        if len({frozenset(v) for v in raw_sets.values()}) == len(raw_sets):
                            for e in entries:
                                self.lat_sensitive.append({
                                    "topic_id": e["topic_id"], "alias": e["alias"],
                                    "tier": self._tier(e),
                                    "regex": self._sensitive_regex(e["alias"]),
                                })
                            continue
                    self.dropped_aliases.append({"key": k, "topics": sorted(tids),
                                                 "aliases": sorted({e["alias"] for e in entries})})
                    continue
            for e in entries:
                tid = e["topic_id"]
                tier = self._tier(e)
                if e["kind"] == "lat":
                    self.lat_index[k[4:]].append({"topic_id": tid, "alias": e["alias"], "tier": tier,
                                                  "n": len(e["tokens"])})
                else:
                    alias_norm = norm_dev(e["alias"])
                    if not alias_norm:
                        continue
                    if " " in alias_norm:
                        parts = alias_norm.split()
                        entry = {"topic_id": tid, "alias": e["alias"], "tier": tier,
                                 "norm": alias_norm, "parts": parts}
                        self.dev_multi.append(entry)
                        self.dev_multi_by_first[parts[0]].append(entry)
                    else:
                        key2 = alias_norm[:2] if len(alias_norm) >= 2 else alias_norm
                        self.dev_by_key[key2].append({
                            "topic_id": tid, "alias": e["alias"], "tier": tier, "norm": alias_norm,
                            "strict": alias_norm in STRICT_DEV, "short": len(alias_norm) <= 3,
                        })

        self.lat_max_n = 1
        self.lat_first_tokens: set[str] = set()
        for k, entries in self.lat_index.items():
            toks = k.split()
            if not toks:
                continue
            self.lat_first_tokens.add(toks[0])
            for e in entries:
                self.lat_max_n = max(self.lat_max_n, e["n"])
        self.lat_max_n = min(self.lat_max_n, 6)

    def _tier(self, e: dict) -> str:
        t = self.topic_by_id[e["topic_id"]]
        is_name = (e["alias"] == t["name"] or (t.get("name_sa") and e["alias"] == t["name_sa"])
                   or (e["kind"] == "lat" and e["alias"][:1].isupper())
                   or e["kind"] == "dev")
        return "name" if is_name else "gloss"

    @staticmethod
    def _sensitive_regex(alias: str) -> re.Pattern:
        parts = [re.escape(p) for p in alias.split()]
        body = r"[\s\-]+".join(parts)
        return re.compile(r"(?<![A-Za-z\u00C0-\u024F\u1E00-\u1EFF])" + body +
                          r"(?![A-Za-z\u00C0-\u024F\u1E00-\u1EFF])", re.IGNORECASE | re.UNICODE)

    @staticmethod
    def _dev_regex(alias_norm: str) -> re.Pattern:
        esc = re.escape(alias_norm)
        if alias_norm in STRICT_DEV:
            start = r"(?<![\u0900-\u097f])"
            end = r"(?![\u0900-\u097f])"
        elif len(alias_norm) <= 3:
            start = r"(?<![\u0900-\u097f])"
            end = f"(?![{_DEV_COMBINING}])"
        else:
            start = r"(?<!\u094d)"
            end = r"(?!\u094d)"
        return re.compile(start + esc + end)

    def match_text(self, text: str) -> dict[str, dict]:
        """Return {topic_id: {"count", "tier", "confidence", "aliases"}} for one text."""
        hits: list[tuple[int, int, str, str, str]] = []

        # --- Latin token n-grams ---
        tokens: list[str] = []
        for m in _LAT_TOKEN_RE.finditer(text):
            raw = m.group(0)
            if raw.isascii() and raw.isalpha():
                tokens.append(raw.lower())
            else:
                folded = fold_latin(raw)
                if folded and " " not in folded:
                    tokens.append(folded)
        n_tok = len(tokens)
        if n_tok and self.lat_first_tokens:
            first = self.lat_first_tokens
            idx = self.lat_index
            max_n = self.lat_max_n
            for i in range(n_tok):
                if tokens[i] not in first:
                    continue
                key = tokens[i]
                for n in range(1, max_n + 1):
                    if i + n > n_tok:
                        break
                    if n > 1:
                        key = key + " " + tokens[i + n - 1]
                    entries = idx.get(key)
                    if entries:
                        for e in entries:
                            if e["n"] == n:
                                hits.append((i, i + n, e["topic_id"], e["alias"], e["tier"]))

        # --- Latin diacritic-sensitive aliases (collisions like Śrāddha / Śraddhā) ---
        if self.lat_sensitive:
            for e in self.lat_sensitive:
                for m in e["regex"].finditer(text):
                    hits.append((2_000_000_000_000 + m.start(), 2_000_000_000_000 + m.end(),
                                 e["topic_id"], e["alias"], e["tier"]))

        # --- Devanagari ---
        if (self.dev_by_key or self.dev_multi) and _DEV_RE.search(text):
            runs = [(m.group(0), m.start(), m.end()) for m in _DEV_RUN_RE.finditer(text)]
            dev_by_key = self.dev_by_key
            multi_first = self.dev_multi_by_first
            n_runs = len(runs)
            for ri in range(n_runs):
                run, rstart, rend = runs[ri]
                if len(run) < 2:
                    continue
                base = ri * 100000
                cands = dev_by_key.get(run[:2])
                if not cands:
                    cands = dev_by_key.get(run[:1])
                if cands:
                    for e in cands:
                        al = e["norm"]
                        la = len(al)
                        if la > len(run):
                            continue
                        pos = run.find(al)
                        while pos != -1:
                            end = pos + la
                            ok = True
                            if e["strict"]:
                                if pos != 0 or end != len(run):
                                    ok = False
                            elif e["short"]:
                                if pos != 0:
                                    ok = False
                                elif end < len(run) and run[end] in _DEV_COMBINING_SET:
                                    ok = False
                            else:
                                if pos > 0 and run[pos - 1] == "\u094d":
                                    ok = False
                                elif end < len(run) and run[end] == "\u094d":
                                    ok = False
                            if ok:
                                hits.append((base + pos, base + end, e["topic_id"], e["alias"], e["tier"]))
                            pos = run.find(al, pos + 1)
                mlist = multi_first.get(run)
                if mlist:
                    for e in mlist:
                        parts = e["parts"]
                        k = len(parts)
                        if ri + k > n_runs:
                            continue
                        ok = True
                        prev_end = rend
                        for j in range(1, k):
                            rj, sj, ej = runs[ri + j]
                            if rj != parts[j] or not _GAP_OK.match(text[prev_end:sj]):
                                ok = False
                                break
                            prev_end = ej
                        if ok:
                            last_run = runs[ri + k - 1][0]
                            hits.append((base, (ri + k - 1) * 100000 + len(last_run),
                                         e["topic_id"], e["alias"], e["tier"]))

        if not hits:
            return {}

        # Resolve overlaps: earliest start, then longest span, then name tier
        hits.sort(key=lambda h: (h[0], -(h[1] - h[0]), 0 if h[4] == "name" else 1))
        used_until = -1
        counts: Counter = Counter()
        tiers: dict[str, str] = {}
        aliases: dict[str, set] = defaultdict(set)
        for start, end, tid, alias, tier in hits:
            if start < used_until:
                continue
            used_until = end
            counts[tid] += 1
            aliases[tid].add(alias)
            if tiers.get(tid) != "name":
                tiers[tid] = tier

        out: dict[str, dict] = {}
        for tid, cnt in counts.items():
            tier = tiers.get(tid, "gloss")
            primary = self.primary_keys[tid]
            matched_primary = any(alias_key(a) in primary for a in aliases[tid])
            if tier == "name" and (cnt >= 2 or matched_primary):
                conf = "high"
            elif tier == "name" or cnt >= 3:
                conf = "medium"
            else:
                conf = "low"
            out[tid] = {"count": int(cnt), "tier": tier, "confidence": conf,
                        "aliases": sorted(aliases[tid])[:8]}
        return out


# ---------------------------------------------------------------------------
# Corpus discovery
# ---------------------------------------------------------------------------

EDITION_PREFIX = {
    "internet_archive": "ia", "ia": "ia", "gretil": "gretil", "sarit": "sarit",
    "sanskrit-data": "sd", "sanskritdocuments": "sd", "sanskrit-documents": "sd",
    "sanskrit_data": "sd", "sacred-texts": "st", "sacred_texts": "st",
    "wikisource": "ws", "gitasupersite": "gs", "valmikiramayan": "vr",
    "vedabase": "vb", "vedicscriptures": "vs", "mahabharata": "mb",
    "bhagavad-gita-org": "bg", "catalog-text": "ct",
}

TEXT_SUFFIXES = (".txt.gz", ".txt.gzip", ".txt")


def _sanitize_variants(s: str) -> set[str]:
    s = (s or "").strip()
    if not s:
        return set()
    out = {s, s.lower()}
    for ch in ("_", "-", "."):
        out.add(re.sub(r"[^A-Za-z0-9]+", ch, s).strip(ch))
    out.add(re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_"))
    out.add(re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-"))
    return {x for x in out if x}


def _is_text_file(p: Path) -> bool:
    n = p.name.lower()
    return any(n.endswith(sfx) for sfx in TEXT_SUFFIXES)


def _read_items_index(wanted_rel: set[str], wanted_stems: set[str]) -> dict:
    """Stream catalog/raw/*/items.jsonl, keeping only items matching text files."""
    by_rel: dict[str, dict] = {}
    by_stem: dict[str, dict] = {}
    stats = {"items_files": 0, "items_scanned": 0, "items_matched": 0}
    if not RAW.exists():
        return {"by_rel": by_rel, "by_stem": by_stem, "stats": stats}
    for src_dir in sorted(RAW.iterdir()):
        if not src_dir.is_dir():
            continue
        items_path = src_dir / "items.jsonl"
        if not items_path.exists():
            continue
        stats["items_files"] += 1
        source_dir = src_dir.name
        with items_path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                stats["items_scanned"] += 1
                try:
                    it = json.loads(line)
                except Exception:
                    continue
                sid = str(it.get("source_item_id") or "")
                tp = str(it.get("text_path") or "")
                rel_key = tp.replace("\\", "/").lstrip("./")
                stems = _sanitize_variants(sid)
                if tp:
                    stems.add(Path(rel_key).name.replace(".txt.gz", "").replace(".txt", ""))
                hit = (rel_key and rel_key in wanted_rel) or bool(stems & wanted_stems)
                if not hit:
                    continue
                rec = {
                    "source": it.get("source") or source_dir,
                    "source_dir": source_dir,
                    "source_item_id": sid,
                    "title": it.get("title"),
                    "text_path": rel_key,
                    "source_url": it.get("source_url"),
                }
                stats["items_matched"] += 1
                if rel_key:
                    by_rel[f"{source_dir}/{rel_key}"] = rec
                for st in stems:
                    by_stem.setdefault(st, rec)
    return {"by_rel": by_rel, "by_stem": by_stem, "stats": stats}


def _read_db_index() -> dict:
    """Optional: map source_item_id / edition id -> (edition_id, work_id) from catalog DB."""
    out = {"by_item": {}, "by_edition": {}, "available": False}
    if not DB_PATH.exists():
        return out
    try:
        import sqlite3
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute("SELECT id, work_id, source_item_id, source FROM editions").fetchall()
        except Exception:
            rows = []
        for r in rows:
            rec = {"edition_id": r["id"], "work_id": r["work_id"], "source": r["source"]}
            if r["source_item_id"]:
                out["by_item"][str(r["source_item_id"])] = rec
            out["by_edition"][str(r["id"])] = rec
        out["available"] = True
        conn.close()
    except Exception as e:  # noqa: BLE001
        log(f"DB lookup skipped: {e}", "corpus")
    return out


def discover_corpus() -> dict:
    """Find all available text files and resolve source/item/edition/work ids."""
    files: list[dict] = []
    seen: set[str] = set()

    def add_file(p: Path, source_dir: str | None):
        if not p.is_file() or not _is_text_file(p):
            return
        try:
            st = p.stat()
        except OSError:
            return
        if st.st_size < 20:
            return
        rel = p.relative_to(ROOT).as_posix()
        if rel in seen:
            return
        seen.add(rel)
        files.append({"path": p, "rel": rel, "source_dir": source_dir, "size": st.st_size,
                      "mtime": int(st.st_mtime)})

    if TEXT.exists():
        for p in sorted(TEXT.rglob("*")):
            add_file(p, None)
    if RAW.exists():
        for src_dir in sorted(RAW.iterdir()):
            tdir = src_dir / "text"
            if tdir.is_dir():
                for p in sorted(tdir.rglob("*")):
                    add_file(p, src_dir.name)

    wanted_rel: set[str] = set()
    wanted_stems: set[str] = set()
    for f in files:
        p: Path = f["path"]
        name = p.name
        stem = name
        for sfx in (".txt.gz", ".txt.gzip", ".txt"):
            if stem.lower().endswith(sfx):
                stem = stem[: -len(sfx)]
                break
        f["stem"] = stem
        wanted_stems.add(stem)
        wanted_stems.update(_sanitize_variants(stem))
        if f["source_dir"]:
            rel_in_raw = p.relative_to(RAW / f["source_dir"]).as_posix()
            wanted_rel.add(rel_in_raw)

    idx = _read_items_index(wanted_rel, wanted_stems)
    db = _read_db_index()

    corpus: list[dict] = []
    unresolved = 0
    for f in files:
        p: Path = f["path"]
        stem = f["stem"]
        source_dir = f["source_dir"]
        item = None
        if source_dir:
            rel_in_raw = p.relative_to(RAW / source_dir).as_posix()
            item = idx["by_rel"].get(f"{source_dir}/{rel_in_raw}")
            if not item:
                item = idx["by_stem"].get(stem)
        else:
            item = idx["by_stem"].get(stem)
            if not item:
                for st in _sanitize_variants(stem):
                    item = idx["by_stem"].get(st)
                    if item:
                        break

        if item:
            source = item["source"]
            item_id = item["source_item_id"] or stem
        else:
            unresolved += 1
            source = source_dir or "catalog-text"
            item_id = stem
            # Infer source from "<source>__<id>" or "<source>-<id>" stems
            if not source_dir and "__" in stem:
                pref, rest = stem.split("__", 1)
                if pref.lower() in EDITION_PREFIX:
                    source = pref.lower()
                    item_id = rest
            elif not source_dir and ":" in stem:
                pref, rest = stem.split(":", 1)
                if pref.lower() in EDITION_PREFIX:
                    source = pref.lower()
                    item_id = rest

        prefix = EDITION_PREFIX.get(source, slugify(source))
        edition_id = item_id if item_id.startswith(prefix + ":") else f"{prefix}:{item_id}"
        work_id = None
        db_rec = db["by_item"].get(item_id) or db["by_edition"].get(edition_id)
        if db_rec:
            edition_id = db_rec.get("edition_id") or edition_id
            work_id = db_rec.get("work_id")
        corpus.append({
            "rel": f["rel"], "path": p, "source": source, "item_id": item_id,
            "edition_id": edition_id, "work_id": work_id, "size": f["size"],
            "mtime": f["mtime"], "title": (item or {}).get("title"),
        })

    corpus.sort(key=lambda c: c["rel"])
    return {"files": corpus, "unresolved": unresolved, "items_stats": idx["stats"],
            "db_available": db["available"]}


_DC_FIELD_RE = re.compile(r"dc\.([a-zA-Z0-9_.]+):\s*")


def parse_dc_fields(desc: str) -> dict[str, list[str]]:
    """Parse DLI 'dc.field: value' blocks from an Internet Archive description string."""
    out: dict[str, list[str]] = defaultdict(list)
    if not desc:
        return out
    if isinstance(desc, list):
        desc = " ".join(str(x) for x in desc)
    matches = list(_DC_FIELD_RE.finditer(desc))
    for i, m in enumerate(matches):
        key = m.group(1).lower()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(desc)
        val = desc[start:end].strip()
        if val:
            out[key].append(val)
    return out


def dc_subject_values(desc: str) -> tuple[list[str], list[str]]:
    """Return (classification values, keyword values) from an IA description."""
    d = parse_dc_fields(desc)
    cls = [x.strip() for x in d.get("subject.classification", []) if x.strip()]
    kws: list[str] = []
    for raw in d.get("subject.keywords", []):
        for part in re.split(r"[,;]", raw):
            part = part.strip()
            if part:
                kws.append(part)
    return cls, kws


def read_text_file(path: Path) -> str | None:
    try:
        if path.name.lower().endswith((".gz", ".gzip")):
            with gzip.open(path, "rb") as f:
                data = f.read()
        else:
            data = path.read_bytes()
        return data.decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        log(f"read failed {path}: {e}", "corpus")
        return None
