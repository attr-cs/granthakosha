#!/usr/bin/env python3
"""Harvest the Vedic Scriptures JSON APIs (vedicscriptures.github.io).

Six open collections, static JSON on GitHub Pages (no key, no rate limit):
  bhagavad-gita  18 chapters, 701 verses with 25+ commentaries/translations per verse
  upanishads     108 Upanishads (Muktika order), 8,328 numbered passages
  rigveda        10 mandalas, 1,028 suktas, 10,552 mantras (accented Sanskrit + IAST + hi/en translations)
  yajurveda      Vajasaneyi Samhita, Madhyandina recension, 40 adhyayas, 1,975 mantras
  samaveda       Kauthuma Samaveda Samhita, 2 archikas, 1,875 mantras
  atharvaveda    Atharvaveda Samhita, Shaunaka recension, 20 kandas, 731 suktas, 5,933 mantras

Every verse / mantra / passage becomes one item in the Granthakosha source raw contract:

  catalog/raw/vedicscriptures/items.jsonl     one item per verse/mantra/passage
  catalog/raw/vedicscriptures/text/<id>.txt.gz readable text (Sanskrit, IAST, translations, commentaries)
  catalog/raw/vedicscriptures/manifest.json
  catalog/raw/vedicscriptures/README.md
  catalog/raw/vedicscriptures/cache/...       resumable JSON cache (one file per API response)
  catalog/raw/vedicscriptures/harvest.log

Usage:
  python pipeline/sources/vedicscriptures/harvest.py                    # all collections + build
  python pipeline/sources/vedicscriptures/harvest.py --workers 16
  python pipeline/sources/vedicscriptures/harvest.py --collection bhagavad-gita
  python pipeline/sources/vedicscriptures/harvest.py --limit 20         # smoke test
  python pipeline/sources/vedicscriptures/harvest.py --build-only
  python pipeline/sources/vedicscriptures/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "catalog" / "raw" / "vedicscriptures"
CACHE_DIR = RAW_DIR / "cache"
TEXT_DIR = RAW_DIR / "text"
ITEMS_PATH = RAW_DIR / "items.jsonl"
MANIFEST_PATH = RAW_DIR / "manifest.json"
LOG_PATH = RAW_DIR / "harvest.log"

SOURCE = "vedicscriptures"
BASE = "https://vedicscriptures.github.io"
UA = "Granthakosha/1.0 (open catalog of Hindu and Vedic texts; vedicscriptures.github.io JSON harvest)"
LICENSE = "GPL-3.0"
RIGHTS = "Vedic Scriptures (vedicscriptures.github.io), GPL-3.0 — https://github.com/vedicscriptures/vedicscriptures.github.io"

COLLECTIONS = ["bhagavad-gita", "upanishads", "rigveda", "yajurveda", "samaveda", "atharvaveda"]

_print_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    with _print_lock:
        print(line, flush=True)
        try:
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def fetch_json(url: str, retries: int = 5, timeout: int = 60):
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                raise
            time.sleep(1.0 * (2 ** attempt))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.0 * (2 ** attempt))
    raise RuntimeError(f"fetch failed {url}: {last}")


def cache_file(collection: str, name: str) -> Path:
    return CACHE_DIR / collection / f"{name}.json"


def load_cached(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_cached(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def get_catalog(collection: str, sub: str = ""):
    name = "_catalog_" + sub.replace("/", "_") if sub else "_catalog"
    cp = cache_file(collection, name)
    d = load_cached(cp)
    if d is not None:
        return d
    url = f"{BASE}/{collection}/{sub}"
    d = fetch_json(url)
    save_cached(cp, d)
    return d


# ---------------------------------------------------------------------------
# Task enumeration: each task is (collection, cache_name, url, meta)
# ---------------------------------------------------------------------------
def enumerate_tasks(collections: list[str]) -> list[dict]:
    tasks: list[dict] = []
    if "bhagavad-gita" in collections:
        cat = get_catalog("bhagavad-gita")
        for ch in cat:
            c = ch["chapter_number"]
            for v in range(1, ch["verses_count"] + 1):
                tasks.append({"collection": "bhagavad-gita", "name": f"{c}_{v}", "url": f"{BASE}/bhagavad-gita/{c}/{v}/",
                              "meta": {"chapter": c, "verse": v, "chapter_name": ch.get("name"), "chapter_title": ch.get("translation")}})
    if "upanishads" in collections:
        cat = get_catalog("upanishads")
        for w in cat:
            wid = w["id"]
            for n in range(1, w["mantra_count"] + 1):
                tasks.append({"collection": "upanishads", "name": f"{wid}_{n}", "url": f"{BASE}/upanishads/{wid}/{n}/",
                              "meta": {"work": wid, "number": n, "work_title": w.get("title"), "work_name": w.get("name"), "veda": w.get("veda")}})
    if "rigveda" in collections:
        cat = get_catalog("rigveda")
        for m in cat["mandalas"]:
            mn = m["number"]
            mc = get_catalog("rigveda", f"{mn}")
            for s in mc["suktas"]:
                sn = s["number"]
                tasks.append({"collection": "rigveda", "name": f"{mn}_{sn}", "url": f"{BASE}/rigveda/{mn}/{sn}/",
                              "meta": {"mandala": mn, "sukta": sn, "mantra_count": s.get("mantra_count")}})
    if "yajurveda" in collections:
        cat = get_catalog("yajurveda")
        ed = cat["editions"][0]
        mc = get_catalog("yajurveda", f"{ed['id']}")
        for ch in mc["chapters"]:
            a = ch["number"]
            tasks.append({"collection": "yajurveda", "name": f"{a}", "url": f"{BASE}/yajurveda/{ed['id']}/{a}/",
                          "meta": {"edition": ed["id"], "edition_title": ed.get("title"), "adhyaya": a, "mantra_count": ch.get("mantra_count")}})
    if "samaveda" in collections:
        cat = get_catalog("samaveda")
        ed = cat["editions"][0]
        mc = get_catalog("samaveda", f"{ed['id']}")
        for part in mc["parts"]:
            pid = part["id"]
            tasks.append({"collection": "samaveda", "name": f"{pid}", "url": f"{BASE}/samaveda/{ed['id']}/{pid}/",
                          "meta": {"edition": ed["id"], "edition_title": ed.get("title"), "part": pid, "part_name": part.get("name"),
                                   "first_mantra": part.get("first_mantra"), "last_mantra": part.get("last_mantra")}})
    if "atharvaveda" in collections:
        cat = get_catalog("atharvaveda")
        ed = cat["editions"][0]
        mc = get_catalog("atharvaveda", f"{ed['id']}")
        for k in mc["kandas"]:
            kn = k["number"]
            kc = get_catalog("atharvaveda", f"{ed['id']}/{kn}")
            for s in kc["suktas"]:
                sn = s["number"]
                mc = s.get("mantra_count") or len(s.get("mantras", []))
                tasks.append({"collection": "atharvaveda", "name": f"{kn}_{sn}", "url": f"{BASE}/atharvaveda/{ed['id']}/{kn}/{sn}/",
                              "meta": {"edition": ed["id"], "kanda": kn, "sukta": sn, "mantra_count": mc}})
    return tasks


def harvest_task(t: dict) -> str:
    cp = cache_file(t["collection"], t["name"])
    if cp.exists():
        d = load_cached(cp)
        if d is not None:
            return "cached"
    d = fetch_json(t["url"])
    save_cached(cp, d)
    return "fetched"


# ---------------------------------------------------------------------------
# Text rendering
# ---------------------------------------------------------------------------
SUB_LABELS = {
    "ht": "Hindi translation", "et": "English translation", "ec": "English commentary",
    "hc": "Hindi commentary", "sc": "Sanskrit commentary", "hi": "Hindi translation", "en": "English translation",
    "sa": "Sanskrit", "iast": "IAST transliteration", "text": "Sanskrit (Devanagari)",
}


def render_generic(obj, lines: list[str], indent: str = "") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str):
                lines.append(f"{indent}{k}: {v}")
            elif isinstance(v, (int, float, bool)) or v is None:
                lines.append(f"{indent}{k}: {v}")
            elif isinstance(v, list):
                lines.append(f"{indent}{k}:")
                for item in v:
                    if isinstance(item, str):
                        lines.append(f"{indent}  - {item}")
                    else:
                        lines.append(f"{indent}  - {json.dumps(item, ensure_ascii=False)}")
            elif isinstance(v, dict):
                lines.append(f"{indent}{k}:")
                render_generic(v, lines, indent + "  ")
    else:
        lines.append(f"{indent}{json.dumps(obj, ensure_ascii=False)}")


def render_verse(collection: str, rec: dict, meta: dict, url: str) -> tuple[str, str, str, list[str]]:
    """Return (title, title_sa, text, authors)."""
    lines: list[str] = []
    authors: list[str] = []
    if collection == "bhagavad-gita":
        ch, v = rec.get("chapter"), rec.get("verse")
        title = f"Bhagavad Gita {ch}.{v}"
        title_sa = f"श्रीमद्भगवद्गीता {ch}.{v}"
        lines.append(f"{title} — {meta.get('chapter_title') or ''} ({meta.get('chapter_name') or ''})")
        lines.append(f"Source: {url}")
        lines.append(f"Speaker: {rec.get('speaker')}")
        lines.append("")
        if rec.get("slok"):
            lines.append("=== Sanskrit (Devanagari) ===")
            lines.append(rec["slok"])
            lines.append("")
        if rec.get("transliteration"):
            lines.append("=== Transliteration ===")
            lines.append(rec["transliteration"])
            lines.append("")
        if rec.get("iast"):
            lines.append("=== IAST ===")
            lines.append(rec["iast"])
            lines.append("")
        for k, val in rec.items():
            if k in ("_id", "chapter", "verse", "speaker", "slok", "transliteration", "iast"):
                continue
            if isinstance(val, dict) and "author" in val:
                author = val.get("author") or ""
                authors.append(author)
                lines.append(f"=== {author} [{k}] ===")
                for sk, sv in val.items():
                    if sk == "author":
                        continue
                    label = SUB_LABELS.get(sk, sk)
                    lines.append(f"-- {label} ({sk}) --")
                    lines.append(str(sv))
                lines.append("")
            else:
                lines.append(f"=== {k} ===")
                render_generic(val, lines)
                lines.append("")
        yield (title, title_sa, "\n".join(lines).rstrip() + "\n", authors)
        return

    if collection == "upanishads":
        wid = rec.get("work") or meta.get("work")
        n = rec.get("number") or meta.get("number")
        wname = meta.get("work_name") or wid
        wtitle = meta.get("work_title") or wid
        title = f"{wtitle} {n}"
        title_sa = f"{wname} {n}"
        lines.append(f"{wtitle} — {wname} — passage {n}")
        lines.append(f"Source: {url}")
        if meta.get("veda"):
            lines.append(f"Veda: {meta['veda']}")
        lines.append("")
        if rec.get("text"):
            lines.append("=== Sanskrit (Devanagari) ===")
            lines.append(rec["text"])
            lines.append("")
        if rec.get("iast"):
            lines.append("=== IAST ===")
            lines.append(rec["iast"])
            lines.append("")
        extra = {k: v for k, v in rec.items() if k not in ("work", "language", "number", "text", "iast")}
        if extra:
            lines.append("=== Location ===")
            render_generic(extra, lines)
            lines.append("")
        yield (title, title_sa, "\n".join(lines).rstrip() + "\n", authors)
        return

    if collection == "rigveda":
        m, s = rec.get("mandala"), rec.get("sukta")
        for mantra in rec.get("mantras", []):
            n = mantra.get("number")
            title = f"Rigveda {m}.{s}.{n}"
            title_sa = f"ऋग्वेदः {m}.{s}.{n}"
            ml = [f"{title} — Rigveda Mandala {m}, Sukta {s}, Mantra {n}", f"Source: {url}", ""]
            if mantra.get("text"):
                ml += ["=== Sanskrit (Devanagari, accented) ===", mantra["text"], ""]
            if mantra.get("iast"):
                ml += ["=== IAST ===", mantra["iast"], ""]
            tr = mantra.get("translations") or {}
            for lang, txt in tr.items():
                ml += [f"=== Translation ({lang}) ===", str(txt), ""]
            extra = {k: v for k, v in mantra.items() if k not in ("number", "text", "iast", "translations")}
            if extra:
                ml += ["=== Extra ==="]
                render_generic(extra, ml)
                ml.append("")
            yield (title, title_sa, "\n".join(ml).rstrip() + "\n", authors)
        return

    if collection == "yajurveda":
        a = rec.get("adhyaya")
        for mantra in rec.get("mantras", []):
            n = mantra.get("number")
            title = f"Yajurveda (Madhyandina) {a}.{n}"
            title_sa = f"शुक्लयजुर्वेदः (माध्यन्दिन) {a}.{n}"
            ml = [f"{title} — Vajasaneyi Samhita, Madhyandina recension, Adhyaya {a}, Mantra {n}", f"Source: {url}", ""]
            if mantra.get("text"):
                ml += ["=== Sanskrit (Devanagari, accented) ===", mantra["text"], ""]
            if mantra.get("iast"):
                ml += ["=== IAST ===", mantra["iast"], ""]
            tr = mantra.get("translations") or {}
            for lang, txt in tr.items():
                ml += [f"=== Translation ({lang}) ===", str(txt), ""]
            extra = {k: v for k, v in mantra.items() if k not in ("number", "text", "iast", "translations")}
            if extra:
                ml += ["=== Extra ==="]
                render_generic(extra, ml)
                ml.append("")
            yield (title, title_sa, "\n".join(ml).rstrip() + "\n", authors)
        return

    if collection == "samaveda":
        for mantra in rec.get("mantras", []):
            n = mantra.get("number")
            title = f"Samaveda (Kauthuma) {n}"
            title_sa = f"सामवेदः (कौथुम) {n}"
            ml = [f"{title} — Kauthuma Samaveda Samhita, mantra {n} ({meta.get('part')})", f"Source: {url}", ""]
            if mantra.get("text"):
                ml += ["=== Sanskrit (Devanagari, accented) ===", mantra["text"], ""]
            if mantra.get("iast"):
                ml += ["=== IAST ===", mantra["iast"], ""]
            tr = mantra.get("translations") or {}
            for lang, txt in tr.items():
                ml += [f"=== Translation ({lang}) ===", str(txt), ""]
            extra = {k: v for k, v in mantra.items() if k not in ("number", "text", "iast", "translations")}
            if extra:
                ml += ["=== Extra ==="]
                render_generic(extra, ml)
                ml.append("")
            yield (title, title_sa, "\n".join(ml).rstrip() + "\n", authors)
        return

    if collection == "atharvaveda":
        k, s = rec.get("kanda"), rec.get("sukta")
        for mantra in rec.get("mantras", []):
            n = mantra.get("number")
            pn = mantra.get("printed_number")
            title = f"Atharvaveda (Shaunaka) {k}.{s}.{n}"
            title_sa = f"अथर्ववेदः (शौनक) {k}.{s}.{n}"
            ml = [f"{title} — Atharvaveda Samhita, Shaunaka recension, Kanda {k}, Sukta {s}, Mantra {n}" + (f" (printed {pn})" if pn is not None else ""), f"Source: {url}", ""]
            if mantra.get("text"):
                ml += ["=== Sanskrit (Devanagari, accented) ===", mantra["text"], ""]
            if mantra.get("iast"):
                ml += ["=== IAST ===", mantra["iast"], ""]
            tr = mantra.get("translations") or {}
            for lang, txt in tr.items():
                ml += [f"=== Translation ({lang}) ===", str(txt), ""]
            extra = {k2: v for k2, v in mantra.items() if k2 not in ("number", "printed_number", "text", "iast", "translations")}
            if extra:
                ml += ["=== Extra ==="]
                render_generic(extra, ml)
                ml.append("")
            yield (title, title_sa, "\n".join(ml).rstrip() + "\n", authors)
        return
    raise ValueError(collection)


def gzip_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)


def iter_records(t: dict):
    """Yield (item_id, title, title_sa, text, raw_record, extra_meta) for a cached task."""
    rec = load_cached(cache_file(t["collection"], t["name"]))
    if rec is None:
        return
    col = t["collection"]
    meta = t["meta"]
    if col == "bhagavad-gita":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            yield (f"bhagavad-gita:{meta['chapter']}.{meta['verse']}", title, title_sa, text, rec, {"authors": authors})
    elif col == "upanishads":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            yield (f"upanishads:{meta['work']}:{meta['number']}", title, title_sa, text, rec, {"authors": authors})
    elif col == "rigveda":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            n = int(title.rsplit(".", 1)[1])
            mantra = next((m for m in rec.get("mantras", []) if m.get("number") == n), {})
            yield (f"rigveda:{meta['mandala']}.{meta['sukta']}.{n}", title, title_sa, text, mantra, {"authors": authors, "mantra": n})
    elif col == "yajurveda":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            n = int(title.rsplit(".", 1)[1])
            mantra = next((m for m in rec.get("mantras", []) if m.get("number") == n), {})
            yield (f"yajurveda:{meta['adhyaya']}.{n}", title, title_sa, text, mantra, {"authors": authors, "mantra": n})
    elif col == "samaveda":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            n = int(title.rsplit(" ", 1)[1])
            mantra = next((m for m in rec.get("mantras", []) if m.get("number") == n), {})
            yield (f"samaveda:{n}", title, title_sa, text, mantra, {"authors": authors, "mantra": n})
    elif col == "atharvaveda":
        for (title, title_sa, text, authors) in render_verse(col, rec, meta, t["url"]):
            n = int(title.rsplit(".", 1)[1])
            mantra = next((m for m in rec.get("mantras", []) if m.get("number") == n), {})
            yield (f"atharvaveda:{meta['kanda']}.{meta['sukta']}.{n}", title, title_sa, text, mantra, {"authors": authors, "mantra": n})


def build(tasks: list[dict]) -> dict:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    counts: dict[str, int] = {}
    missing_tasks = []
    text_bytes = 0
    for t in tasks:
        if not cache_file(t["collection"], t["name"]).exists():
            missing_tasks.append(f"{t['collection']}:{t['name']}")
            continue
        for (iid, title, title_sa, text, raw, extra) in iter_records(t):
            counts[t["collection"]] = counts.get(t["collection"], 0) + 1
            tid = "vedicscriptures_" + re.sub(r"[^A-Za-z0-9._-]+", "_", iid)
            tp = TEXT_DIR / f"{tid}.txt.gz"
            gzip_write(tp, text)
            text_bytes += tp.stat().st_size
            authors = [a for a in extra.get("authors", []) if a]
            commentators, translators = [], []
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if isinstance(v, dict) and v.get("author"):
                        if any(sk in v for sk in ("sc", "ec", "hc")):
                            commentators.append(v["author"])
                        if any(sk in v for sk in ("et", "ht")):
                            translators.append(v["author"])
            langs = ["sa"]
            if isinstance(raw, dict):
                if raw.get("translations"):
                    langs += sorted(raw["translations"].keys())
                for k, v in raw.items():
                    if isinstance(v, dict) and "author" in v:
                        for sk in v:
                            if sk in ("ht", "hc"):
                                langs.append("hi")
                            elif sk in ("et", "ec"):
                                langs.append("en")
            langs = sorted(set(langs))
            col = t["collection"]
            author = "Vyasa (traditional attribution)" if col == "bhagavad-gita" else None
            item = {
                "source": SOURCE,
                "source_item_id": f"vedicscriptures:{iid}",
                "source_url": t["url"],
                "download_url": t["url"],
                "text_path": f"text/{tid}.txt.gz",
                "title": title,
                "title_sa": title_sa,
                "author": author,
                "commentator": "; ".join(dict.fromkeys(commentators)) if commentators else None,
                "translator": "; ".join(dict.fromkeys(translators)) if translators else None,
                "editor": None,
                "publisher": "Vedic Scriptures (vedicscriptures.github.io)",
                "year": None,
                "language": ", ".join(langs),
                "script": "Devanagari",
                "pages": None,
                "license": LICENSE,
                "rights": RIGHTS,
                "metadata": {
                    "raw": {
                        "collection": col,
                        "task_meta": t["meta"],
                        "source_url": t["url"],
                        "record": raw,
                    }
                },
            }
            items.append(item)
    with ITEMS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    manifest = {
        "source": SOURCE,
        "generated_at": now_iso(),
        "count": len(items),
        "counts_by_collection": counts,
        "tasks": len(tasks),
        "missing_tasks": missing_tasks[:200],
        "missing_task_count": len(missing_tasks),
        "bytes": {
            "items_jsonl": ITEMS_PATH.stat().st_size,
            "text_gz": text_bytes,
        },
        "notes": "Six Vedic Scriptures JSON collections: Bhagavad Gita (701 verses with commentaries/translations), 108 Upanishads (8,328 passages), Rigveda (10,552 mantras), Yajurveda Madhyandina (1,975), Samaveda Kauthuma (1,875), Atharvaveda Shaunaka (5,933). One item per verse/mantra/passage.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--collection", action="append", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cols = args.collection or COLLECTIONS
    log(f"enumerating tasks for {cols}")
    tasks = enumerate_tasks(cols)
    cached = sum(1 for t in tasks if cache_file(t["collection"], t["name"]).exists())
    if args.status:
        print(json.dumps({"tasks": len(tasks), "cached": cached, "missing": len(tasks) - cached}))
        return 0
    if args.build_only:
        m = build(tasks)
        log(f"build: {m['count']} items {m['counts_by_collection']} missing_tasks={m['missing_task_count']} bytes={m['bytes']}")
        return 0
    todo = [t for t in tasks if not cache_file(t["collection"], t["name"]).exists()]
    if args.limit:
        todo = todo[: args.limit]
    log(f"start: tasks={len(tasks)} cached={cached} todo={len(todo)} workers={args.workers}")
    t0 = time.time()
    done = 0
    errors = 0
    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(harvest_task, t): t for t in todo}
            for fut in as_completed(futs):
                t = futs[fut]
                try:
                    fut.result()
                    done += 1
                    if done % 250 == 0 or done == len(todo):
                        rate = done / max(time.time() - t0, 0.01)
                        log(f"progress {done}/{len(todo)} {rate:.1f} req/s errors={errors}")
                except Exception as e:  # noqa: BLE001
                    errors += 1
                    log(f"ERROR {t['collection']}:{t['name']}: {e}")
    m = build(tasks)
    log(f"done: items={m['count']} {m['counts_by_collection']} missing_tasks={m['missing_task_count']} errors={errors} elapsed={time.time()-t0:.1f}s")
    return 0 if not m["missing_task_count"] else 1


if __name__ == "__main__":
    sys.exit(main())
