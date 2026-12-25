#!/usr/bin/env python3
"""Harvest the Bhagavad Gita with all commentaries and translations from Gita Supersite (IIT Kanpur).

The original host gitasupersite.iitk.ac.in now redirects to heritage.iitk.ac.in; the legacy
Drupal portal that renders every verse with all 28 commentary/translation blocks is preserved
at https://old.gitasupersite.in/srimad (linked from heritage.iitk.ac.in/gitasupersite).

For every verse (701 verses: 18 chapters) the page is fetched with every commentary and
translation checkbox enabled, parsed into blocks (mool shloka + 28 attributed blocks), cached
as JSON, and assembled into the Granthakosha source raw contract:

  catalog/raw/gitasupersite/items.jsonl     one item per verse (contract fields + metadata.raw)
  catalog/raw/gitasupersite/verses.jsonl    one structured record per verse (mool + blocks)
  catalog/raw/gitasupersite/text/<id>.txt.gz  readable per-verse text with attribution headers
  catalog/raw/gitasupersite/manifest.json
  catalog/raw/gitasupersite/README.md
  catalog/raw/gitasupersite/cache/bg_<ch>_<v>.json   resumable per-verse cache
  catalog/raw/gitasupersite/harvest.log

Usage:
  python pipeline/sources/gitasupersite/harvest.py                 # harvest all + build
  python pipeline/sources/gitasupersite/harvest.py --workers 5
  python pipeline/sources/gitasupersite/harvest.py --limit 5       # smoke test
  python pipeline/sources/gitasupersite/harvest.py --build-only    # rebuild outputs from cache
  python pipeline/sources/gitasupersite/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import html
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
RAW_DIR = ROOT / "catalog" / "raw" / "gitasupersite"
CACHE_DIR = RAW_DIR / "cache"
TEXT_DIR = RAW_DIR / "text"
ITEMS_PATH = RAW_DIR / "items.jsonl"
VERSES_PATH = RAW_DIR / "verses.jsonl"
MANIFEST_PATH = RAW_DIR / "manifest.json"
README_PATH = RAW_DIR / "README.md"
LOG_PATH = RAW_DIR / "harvest.log"

SOURCE = "gitasupersite"
BASE = "https://old.gitasupersite.in/srimad"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

# Verse counts per chapter as published by the site's own Shloka selector (field_nsutra_value).
CHAPTER_VERSES = {1: 47, 2: 72, 3: 43, 4: 42, 5: 29, 6: 47, 7: 30, 8: 28, 9: 34, 10: 42,
                  11: 55, 12: 20, 13: 35, 14: 27, 15: 20, 16: 24, 17: 28, 18: 78}

# (param, key, exact label on the site, role, commentator, translator, language, script)
# Labels are copied verbatim from the checkbox labels of the legacy portal.
FIELDS = [
    ("htrskd", "htrskd", "Hindi Translation By Swami Ramsukhdas", "translation", None, "Swami Ramsukhdas", "hi", "Devanagari"),
    ("httyn", "httyn", "Hindi Translation By Swami Tejomayananda", "translation", None, "Swami Tejomayananda", "hi", "Devanagari"),
    ("htshg", "htshg", "Hindi Translation Of Sri Shankaracharya's Sanskrit Commentary By Sri Harikrishna", "commentary-translation", "Adi Shankaracharya", "Sri Harikrishna", "hi", "Devanagari"),
    ("scsh", "scsh", "Sanskrit Commentary By Sri Shankaracharya", "commentary", "Adi Shankaracharya", None, "sa", "Devanagari"),
    ("hcchi", "hcchi", "Hindi Commentary By Swami Chinmayananda", "commentary", "Swami Chinmayananda", None, "hi", "Devanagari"),
    ("hcrskd", "hcrskd", "Hindi Commentary By Swami Ramsukhdas", "commentary", "Swami Ramsukhdas", None, "hi", "Devanagari"),
    ("scang", "scang", "Sanskrit Commentary By Sri Abhinavgupta", "commentary", "Abhinavagupta", None, "sa", "Devanagari"),
    ("scram", "scram", "Sanskrit Commentary By Sri Ramanujacharya", "commentary", "Ramanujacharya", None, "sa", "Devanagari"),
    ("scanand", "scanand", "Sanskrit Commentary By Sri Anandgiri", "commentary", "Anandagiri", None, "sa", "Devanagari"),
    ("scjaya", "scjaya", "Sanskrit Commentary By Sri Jayatirtha", "commentary", "Jayatirtha", None, "sa", "Devanagari"),
    ("scmad", "scmad", "Sanskrit Commentary By Sri Madhvacharya", "commentary", "Madhvacharya", None, "sa", "Devanagari"),
    ("scval", "scval", "Sanskrit Commentary By Sri Vallabhacharya", "commentary", "Vallabhacharya", None, "sa", "Devanagari"),
    ("scms", "scms", "Sanskrit Commentary By Sri Madhusudan Saraswati", "commentary", "Madhusudana Saraswati", None, "sa", "Devanagari"),
    ("scsri", "scsri", "Sanskrit Commentary By Sri Sridhara Swami", "commentary", "Sridhara Swami", None, "sa", "Devanagari"),
    ("scvv", "scvv", "Sanskrit Commentary By Sri Vedantadeshikacharya Venkatanatha", "commentary", "Vedanta Deshika (Venkatanatha)", None, "sa", "Devanagari"),
    ("scpur", "scpur", "Sanskrit Commentary By Sri Purushottamji", "commentary", "Purushottamji", None, "sa", "Devanagari"),
    ("scneel", "scneel", "Sanskrit Commentary By Sri Neelkanth", "commentary", "Neelakantha", None, "sa", "Devanagari"),
    ("scdhan", "scdhan", "Sanskrit Commentary By Sri Dhanpati", "commentary", "Dhanapati", None, "sa", "Devanagari"),
    ("ecsiva", "ecsiva", "English Commentary By Swami Sivananda", "commentary", "Swami Sivananda", None, "en", "Latin"),
    ("etsiva", "etsiva", "English Translation By Swami Sivananda", "translation", None, "Swami Sivananda", "en", "Latin"),
    ("etpurohit", "etpurohit", "English Translation By Purohit Swami", "translation", None, "Purohit Swami", "en", "Latin"),
    ("etgb", "etgb", "English Translation By Swami Gambirananda", "translation", None, "Swami Gambirananda", "en", "Latin"),
    ("setgb", "setgb", "English Translation Of Sri Shankaracharya By Swami Gambirananda", "commentary-translation", "Adi Shankaracharya", "Swami Gambirananda", "en", "Latin"),
    ("etssa", "etssa", "English Translation By Dr. S. Sankaranarayan", "translation", None, "Dr. S. Sankaranarayan", "en", "Latin"),
    ("etassa", "etassa", "English Translation of Abhinavgupta's Sanskrit Commentary By Dr. S. Sankaranarayan", "commentary-translation", "Abhinavagupta", "Dr. S. Sankaranarayan", "en", "Latin"),
    ("etradi", "etradi", "English Translation of Ramanujacharya's Sanskrit Commentary By Swami Adidevananda", "commentary-translation", "Ramanujacharya", "Swami Adidevananda", "en", "Latin"),
    ("etadi", "etadi", "English Translation By Swami Adidevananda", "translation", None, "Swami Adidevananda", "en", "Latin"),
]
FIELD_MAP = {f[1]: f for f in FIELDS}
MOOL_TITLE = "मूल श्लोकः"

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


def verse_url(ch: int, v: int) -> str:
    params = [("language", "dv"), ("field_chapter_value", str(ch)), ("field_nsutra_value", str(v)),
              ("show_mool", "1")] + [(f[0], "1") for f in FIELDS]
    return BASE + "?" + "&".join(f"{k}={val}" for k, val in params)


def fetch(url: str, retries: int = 5, timeout: int = 90) -> str:
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"fetch failed {url}: {last}")


def html_to_text(fragment: str) -> str:
    s = fragment
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</p\s*>", "\n", s)
    s = re.sub(r"(?i)</div\s*>", "\n", s)
    s = re.sub(r"(?i)<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    out: list[str] = []
    for ln in lines:
        if ln == "" and (not out or out[-1] == ""):
            continue
        out.append(ln)
    return "\n".join(out).strip()


def parse_verse(page: str, ch: int, v: int, url: str) -> dict:
    # The verse content lives inside <div class="view-content"> ... after the exposed filter form.
    idx = page.find('<div class="view-content">')
    region = page[idx:] if idx >= 0 else page
    parts = re.split(r'<div class="views-field views-field-(?:field-)?([a-z0-9_]+)"[^>]*>', region)
    blocks: list[dict] = []
    mool = None
    for k in range(1, len(parts), 2):
        key = parts[k]
        body = parts[k + 1]
        # stop at the next wrapper boundary
        body = re.split(r'<div class="views-field views-field-|<div class="views-table|class="custom_display_', body)[0]
        tm = re.search(r'<font color="#2c44bd"[^>]*>\s*<b>(.*?)</b>', body, flags=re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", tm.group(1))).strip() if tm else ""
        text = html_to_text(body)
        if title and text.startswith(title):
            text = text[len(title):].strip()
        if key == "body":
            mool = {"title": title or MOOL_TITLE, "text": text, "language": "sa", "script": "Devanagari"}
            continue
        f = FIELD_MAP.get(key)
        if not f:
            # unknown field: keep it, flagged, never silently drop
            blocks.append({"key": key, "title": title, "role": "unknown", "commentator": None, "translator": None,
                           "language": None, "script": None, "text": text, "placeholder": False})
            continue
        _, _, label, role, commentator, translator, lang, script = f
        placeholder = bool(re.search(r"did not co(mment|mment)|did not write|not available", text[:200], flags=re.I)) and len(text) < 400
        blocks.append({
            "key": key,
            "title": title or label,
            "site_label": label,
            "role": role,
            "commentator": commentator,
            "translator": translator,
            "language": lang,
            "script": script,
            "text": text,
            "placeholder": placeholder,
        })
    # order blocks by the site's field order (FIELDS), unknown last
    order = {f[1]: i for i, f in enumerate(FIELDS)}
    blocks.sort(key=lambda b: order.get(b["key"], 999))
    return {
        "chapter": ch,
        "verse": v,
        "ref": f"{ch}.{v}",
        "source_url": url,
        "mool": mool,
        "blocks": blocks,
        "block_count": len(blocks),
        "non_placeholder_count": sum(1 for b in blocks if not b["placeholder"]),
        "fetched_at": now_iso(),
    }


def cache_path(ch: int, v: int) -> Path:
    return CACHE_DIR / f"bg_{ch}_{v}.json"


def harvest_one(ch: int, v: int) -> tuple[int, int, str]:
    cp = cache_path(ch, v)
    if cp.exists():
        try:
            d = json.loads(cp.read_text(encoding="utf-8"))
            if d.get("blocks") is not None and d.get("mool") is not None:
                return ch, v, "cached"
        except Exception:
            pass
    url = verse_url(ch, v)
    page = fetch(url)
    rec = parse_verse(page, ch, v, url)
    if rec["mool"] is None or not rec["blocks"]:
        raise RuntimeError(f"parse produced no content for {ch}.{v} (len={len(page)})")
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, cp)
    return ch, v, "fetched"


def gzip_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)


def render_text(rec: dict) -> str:
    lines = [
        f"श्रीमद्भगवद्गीता {rec['chapter']}.{rec['verse']} — Bhagavad Gita {rec['chapter']}.{rec['verse']}",
        f"Source: {rec['source_url']}",
        f"Fetched: {rec['fetched_at']}",
        "",
    ]
    m = rec.get("mool") or {}
    lines.append(f"=== {m.get('title', MOOL_TITLE)} [mool; sa; Devanagari] ===")
    lines.append(m.get("text", ""))
    lines.append("")
    for b in rec.get("blocks", []):
        attrs = [b["key"], b["role"]]
        if b.get("commentator"):
            attrs.append(f"commentator: {b['commentator']}")
        if b.get("translator"):
            attrs.append(f"translator: {b['translator']}")
        if b.get("language"):
            attrs.append(b["language"])
        if b.get("placeholder"):
            attrs.append("placeholder")
        lines.append(f"=== {b['title']} [{'; '.join(attrs)}] ===")
        lines.append(b.get("text", ""))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build() -> dict:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    verses = []
    missing = []
    total_bytes = 0
    for ch in sorted(CHAPTER_VERSES):
        for v in range(1, CHAPTER_VERSES[ch] + 1):
            cp = cache_path(ch, v)
            if not cp.exists():
                missing.append(f"{ch}.{v}")
                continue
            rec = json.loads(cp.read_text(encoding="utf-8"))
            verses.append(rec)
            text = render_text(rec)
            tid = f"gitasupersite_bg_{ch}.{v}"
            tp = TEXT_DIR / f"{tid}.txt.gz"
            gzip_write(tp, text)
            total_bytes += tp.stat().st_size
            commentators = sorted({b["commentator"] for b in rec["blocks"] if b.get("commentator") and not b.get("placeholder")})
            translators = sorted({b["translator"] for b in rec["blocks"] if b.get("translator") and not b.get("placeholder")})
            langs = sorted({b["language"] for b in rec["blocks"] if b.get("language")})
            mool_text = (rec.get("mool") or {}).get("text", "")
            item = {
                "source": SOURCE,
                "source_item_id": f"gitasupersite:bg:{ch}.{v}",
                "source_url": rec["source_url"],
                "download_url": rec["source_url"],
                "text_path": f"text/{tid}.txt.gz",
                "title": f"Bhagavad Gita {ch}.{v} — mool shloka with {rec['block_count']} commentaries and translations (Gita Supersite)",
                "title_sa": f"श्रीमद्भगवद्गीता {ch}.{v}",
                "author": "Vyasa (traditional attribution)",
                "commentator": "; ".join(commentators) if commentators else None,
                "translator": "; ".join(translators) if translators else None,
                "editor": None,
                "publisher": "Gita Supersite, IIT Kanpur (legacy portal old.gitasupersite.in)",
                "year": None,
                "language": ", ".join(langs),
                "script": "Devanagari",
                "pages": None,
                "license": "unknown",
                "rights": "No explicit license stated on old.gitasupersite.in; preserved with attribution to Gita Supersite, IIT Kanpur.",
                "metadata": {
                    "raw": {
                        "chapter": ch,
                        "verse": v,
                        "ref": f"{ch}.{v}",
                        "mool": rec.get("mool"),
                        "blocks": rec["blocks"],
                        "block_count": rec["block_count"],
                        "non_placeholder_count": rec["non_placeholder_count"],
                        "source_url": rec["source_url"],
                        "fetched_at": rec["fetched_at"],
                    }
                },
            }
            items.append(item)
    with ITEMS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    with VERSES_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rec in verses:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
    manifest = {
        "source": SOURCE,
        "generated_at": now_iso(),
        "count": len(items),
        "expected": sum(CHAPTER_VERSES.values()),
        "missing": missing,
        "bytes": {
            "items_jsonl": ITEMS_PATH.stat().st_size,
            "verses_jsonl": VERSES_PATH.stat().st_size,
            "text_gz": total_bytes,
        },
        "notes": "Bhagavad Gita 701 verses; each item = one verse with mool shloka + 27 attributed commentary/translation blocks from old.gitasupersite.in (legacy Gita Supersite, IIT Kanpur).",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    all_pairs = [(ch, v) for ch in sorted(CHAPTER_VERSES) for v in range(1, CHAPTER_VERSES[ch] + 1)]
    cached = sum(1 for ch, v in all_pairs if cache_path(ch, v).exists())

    if args.status:
        print(json.dumps({"expected": len(all_pairs), "cached": cached, "missing": len(all_pairs) - cached}))
        return 0
    if args.build_only:
        m = build()
        log(f"build: {m['count']} items, missing={len(m['missing'])}, bytes={m['bytes']}")
        return 0

    todo = [(ch, v) for ch, v in all_pairs if not cache_path(ch, v).exists()]
    if args.limit:
        todo = todo[: args.limit]
    log(f"start: expected={len(all_pairs)} cached={cached} todo={len(todo)} workers={args.workers}")
    t0 = time.time()
    done = 0
    errors = 0
    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(harvest_one, ch, v): (ch, v) for ch, v in todo}
            for fut in as_completed(futs):
                ch, v = futs[fut]
                try:
                    _, _, how = fut.result()
                    done += 1
                    if done % 25 == 0 or done == len(todo):
                        rate = done / max(time.time() - t0, 0.01)
                        log(f"progress {done}/{len(todo)} ({how}) {rate:.2f} verses/s errors={errors}")
                except Exception as e:  # noqa: BLE001
                    errors += 1
                    log(f"ERROR {ch}.{v}: {e}")
    m = build()
    log(f"done: items={m['count']} missing={len(m['missing'])} errors={errors} elapsed={time.time()-t0:.1f}s")
    return 0 if not m["missing"] else 1


if __name__ == "__main__":
    sys.exit(main())
