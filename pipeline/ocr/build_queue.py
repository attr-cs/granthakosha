#!/usr/bin/env python3
"""Build the OCR queue from Internet Archive.

Three candidate pools:
  image_only       items with a PDF but NO _djvu.txt (no OCR text at all)
  low_ocr          items whose _djvu.txt is tiny or garbled (sampled via HTTP Range)
  broken_candidate items with missing/0-byte/tiny PDFs, restricted access, or tiny _djvu.txt

If catalog/raw/ia/items.jsonl exists (data thread harvest), identifiers are sampled from it
as an extra pool; otherwise archive.org advancedsearch + metadata API are queried directly.

Outputs:
  catalog/ocr/queue.jsonl           sorted by priority (1 = best pilot candidate)
  catalog/ocr/meta/<id>.json.gz     raw Internet Archive metadata for every queued item
  catalog/ocr/queue_manifest.json   counts by reason / priority / language

Usage:
  python pipeline/ocr/build_queue.py
  python pipeline/ocr/build_queue.py --max-image 150 --max-low 160
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocr_common import (  # noqa: E402
    META_DIR, QUEUE_MANIFEST_PATH, QUEUE_PATH, ROOT, UA,
    djvu_sample_quality, gzip_write_json, http_get_prefix, http_json, ia_download_url, ia_metadata,
    log, now_iso, save_json, text_metrics,
)

SEARCH_URL = "https://archive.org/advancedsearch.php"
RAW_IA_ITEMS = ROOT / "catalog" / "raw" / "ia" / "items.jsonl"

HINDU_KW = [
    "veda", "vedic", "vedas", "rigveda", "yajurveda", "samaveda", "atharvaveda", "upanishad",
    "upanishads", "purana", "puranas", "puran", "gita", "geeta", "bhagavad", "shastra", "shastras",
    "sastra", "sutra", "sutras", "bhashya", "tika", "teeka", "vartika", "stotra", "stotras", "stuti",
    "sahasranama", "ashtottara", "tantra", "agama", "ramayana", "ramayan", "mahabharata", "mahabharat",
    "sanskrit", "samskrita", "hindu", "hinduism", "dharma", "dharmashastra", "smriti", "nyaya",
    "vedanta", "mimamsa", "samkhya", "yoga", "jyotisha", "ayurveda", "mantra", "brahmana", "aranyaka",
    "bhakti", "shaiva", "saiva", "vaishnava", "vaisnava", "shakta", "sakta", "darshana", "darshan",
    "kosha", "kosa", "kavya", "nataka", "grihya", "grhya", "shrauta", "srauta", "shiksha", "siksha",
    "kalpa", "vyakarana", "nirukta", "chandas", "puja", "gayatri", "sandhya", "homa", "yajna", "yagna",
    "paddhati", "nighantu", "abhidhana", "shabdakosha", "upanishada", "sanhita", "samhita", "brahman",
    "ishavasya", "isha", "kena", "katha", "prashna", "mundaka", "mandukya", "aitareya", "taittiriya",
    "chandogya", "brihadaranyaka", "shvetashvatara", "kaushitaki", "maitrayani", "gopatha", "aitareya",
    "vishnu", "shiva", "devi", "durga", "lakshmi", "saraswati", "ganesha", "hanuman", "krishna", "rama",
    "ganga", "gayatri", "vishnu", "narayana", "rudra", "indra", "agni", "surya", "chandra", "shani",
]
KW_RE = re.compile(r"(?<![a-z])(" + "|".join(sorted(set(HINDU_KW), key=len, reverse=True)) + r")(?![a-z])", re.I)


def norm_langs(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    out = []
    for x in v:
        s = str(x).strip().lower()
        if not s:
            continue
        if s in ("san", "sanskrit", "sa"):
            out.append("san")
        elif s in ("hin", "hindi", "hi"):
            out.append("hin")
        elif s in ("eng", "english", "en"):
            out.append("eng")
        else:
            out.append(s)
    return out


def hindu_score(title: str, langs: list[str]) -> int:
    score = len(set(m.group(1).lower() for m in KW_RE.finditer(title or "")))
    if "san" in langs:
        score += 1
    if "hin" in langs:
        score += 1
    return score


def search(q: str, rows: int, page: int = 1, sort: str | None = None) -> list[dict]:
    params = {
        "q": q, "rows": rows, "page": page, "output": "json",
        "fl[]": ["identifier", "title", "language", "imagecount", "collection", "item_size", "downloads"],
    }
    if sort:
        params["sort[]"] = sort
    url = SEARCH_URL + "?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(3):
        try:
            d = http_json(url, timeout=60, retries=1)
            return d.get("response", {}).get("docs", [])
        except Exception as e:  # noqa: BLE001
            log(f"search failed ({attempt + 1}/3): {e}", "queue.log")
            time.sleep(2 * (attempt + 1))
    return []


def pick_pdf(files: list[dict]) -> dict | None:
    pdfs = [f for f in files if str(f.get("name", "")).lower().endswith(".pdf") or "PDF" in str(f.get("format", ""))]
    if not pdfs:
        return None
    for fmt in ("Image Container PDF", "Text PDF"):
        for f in pdfs:
            if f.get("format") == fmt:
                return f
    return pdfs[0]


def pick_djvu(files: list[dict]) -> dict | None:
    for f in files:
        if str(f.get("name", "")).endswith("_djvu.txt") or f.get("format") == "DjVuTXT":
            return f
    return None


def fetch_meta(ident: str) -> tuple[str, dict | None, str | None]:
    cache = META_DIR / f"{ident}.json.gz"
    if cache.exists():
        try:
            with gzip.open(cache, "rb") as f:
                return ident, json.loads(f.read().decode("utf-8")), None
        except Exception:
            pass
    try:
        return ident, ia_metadata(ident, timeout=25, retries=2), None
    except Exception as e:  # noqa: BLE001
        return ident, None, f"{type(e).__name__}: {e}"[:160]


def fetch_djvu_head(ident: str, name: str, nbytes: int = 8192) -> bytes:
    url = ia_download_url(ident, name)
    try:
        return http_get_prefix(url, nbytes=nbytes, timeout=20, retries=1)
    except Exception:
        return b""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-image", type=int, default=220)
    ap.add_argument("--max-low", type=int, default=140)
    ap.add_argument("--max-low-eng", type=int, default=40)
    ap.add_argument("--max-broken", type=int, default=40)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    t0 = time.time()
    pools: dict[str, dict] = {}  # id -> {pool, search_doc}

    def add(docs: list[dict], pool: str):
        for d in docs:
            i = d.get("identifier")
            if i and i not in pools:
                pools[i] = {"pool": pool, "doc": d}

    # Pool A: image-only (PDF, no _djvu.txt)
    q_img = "collection:digitallibraryindia AND format:(PDF) AND NOT format:(DjVuTXT) AND mediatype:texts"
    add(search(q_img, rows=args.max_image, sort="downloads desc"), "image_only")
    kw = "(veda OR vedic OR upanishad OR purana OR gita OR shastra OR sutra OR bhashya OR stotra OR tantra OR ramayana OR mahabharata OR sanskrit OR hindu OR dharma OR vedanta OR nyaya OR mimamsa OR samkhya OR yoga OR jyotisha OR ayurveda OR mantra OR brahmana OR aranyaka OR bhakti OR shaiva OR vaishnava OR shakta OR smriti OR agama)"
    add(search(f"collection:digitallibraryindia AND format:(PDF) AND NOT format:(DjVuTXT) AND mediatype:texts AND (language:(san OR hin) OR title:{kw})", rows=120), "image_only")
    log(f"image_only pool: {sum(1 for v in pools.values() if v['pool'] == 'image_only')} ids", "queue.log")

    # Pool B: low-OCR (has _djvu.txt, language san/hin)
    q_low = "collection:digitallibraryindia AND format:(DjVuTXT) AND language:(san OR hin) AND mediatype:texts"
    add(search(q_low, rows=80, sort="downloads desc"), "low_ocr")
    for page in (2, 4, 6, 8):
        add(search(q_low, rows=20, page=page), "low_ocr")
    # Pool B2: low-OCR English with Hindu/Vedic title keywords
    q_low_eng = f"collection:digitallibraryindia AND format:(DjVuTXT) AND language:eng AND mediatype:texts AND title:{kw}"
    add(search(q_low_eng, rows=args.max_low_eng, sort="downloads desc"), "low_ocr_eng")
    # Pool D: real broken candidates — tiny items (PDF of a few KB, 0-byte _djvu.txt)
    q_broken = "collection:digitallibraryindia AND format:(PDF) AND item_size:[1 TO 60000]"
    add(search(q_broken, rows=args.max_broken), "broken_scan")
    log(f"low_ocr pools: {sum(1 for v in pools.values() if v['pool'] == 'low_ocr')} san/hin, {sum(1 for v in pools.values() if v['pool'] == 'low_ocr_eng')} eng", "queue.log")

    # Pool C: sample from catalog/raw/ia/items.jsonl if the data thread has harvested it
    raw_used = 0
    if RAW_IA_ITEMS.exists() and RAW_IA_ITEMS.stat().st_size > 0:
        try:
            with RAW_IA_ITEMS.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if raw_used >= 80:
                        break
                    try:
                        it = json.loads(line)
                    except Exception:
                        continue
                    i = it.get("source_item_id")
                    if not i or i in pools:
                        continue
                    lang = str(it.get("language") or "").lower()
                    if lang in ("san", "hin", "sanskrit", "hindi"):
                        pools[i] = {"pool": "low_ocr", "doc": {"identifier": i, "title": it.get("title"), "language": it.get("language")}}
                        raw_used += 1
            log(f"sampled {raw_used} ids from catalog/raw/ia/items.jsonl", "queue.log")
        except Exception as e:  # noqa: BLE001
            log(f"raw ia sample failed: {e}", "queue.log")
    else:
        log("catalog/raw/ia/items.jsonl not present yet; using archive.org API directly", "queue.log")

    ids = list(pools.keys())
    log(f"fetching metadata for {len(ids)} candidates with {args.workers} workers", "queue.log")
    metas: dict[str, dict] = {}
    errors = 0
    with cf.ThreadPoolExecutor(args.workers) as ex:
        for ident, meta, err in ex.map(fetch_meta, ids):
            if meta:
                metas[ident] = meta
            else:
                errors += 1
    log(f"metadata ok={len(metas)} errors={errors} in {time.time() - t0:.1f}s", "queue.log")

    # Evaluate candidates
    cands: list[dict] = []
    djvu_checks: list[tuple[str, str, str]] = []  # (id, pool, djvu_name)
    for ident, meta in metas.items():
        pool = pools[ident]["pool"]
        m = meta.get("metadata", {}) or {}
        files = meta.get("files", []) or []
        pdf = pick_pdf(files)
        djvu = pick_djvu(files)
        langs = norm_langs(m.get("language"))
        title = m.get("title")
        if isinstance(title, list):
            title = title[0] if title else ""
        title = str(title or "")
        restricted = str(m.get("access-restricted-item", "")).lower() in ("true", "1", "yes")
        try:
            imagecount = int(m.get("imagecount")) if m.get("imagecount") else None
        except Exception:
            imagecount = None
        pdf_size = int(pdf.get("size") or 0) if pdf else 0
        djvu_size = int(djvu.get("size") or 0) if djvu else 0
        rec = {
            "id": ident,
            "source": "internet_archive",
            "source_item_id": ident,
            "source_url": f"https://archive.org/details/{ident}",
            "title": title,
            "language": langs[0] if langs else None,
            "languages": langs,
            "collection": m.get("collection") if isinstance(m.get("collection"), list) else [m.get("collection")] if m.get("collection") else [],
            "publisher": m.get("publisher") if not isinstance(m.get("publisher"), list) else (m.get("publisher") or [None])[0],
            "year": m.get("year") or m.get("date"),
            "imagecount": imagecount,
            "restricted": restricted,
            "pdf_name": pdf.get("name") if pdf else None,
            "pdf_format": pdf.get("format") if pdf else None,
            "pdf_size": pdf_size,
            "download_url": ia_download_url(ident, pdf.get("name")) if pdf else None,
            "djvu_txt": {"name": djvu.get("name"), "size": djvu_size} if djvu else None,
            "hindu_score": hindu_score(title, langs),
            "pool": pool,
            "queued_at": now_iso(),
        }
        # broken candidates: no PDF, 0/tiny PDF, restricted, or tiny _djvu.txt
        broken_reasons = []
        if restricted:
            broken_reasons.append("access_restricted")
        if not pdf:
            broken_reasons.append("no_pdf_file")
        elif pdf_size == 0:
            broken_reasons.append("pdf_size_0")
        elif pdf_size < 20_000:
            broken_reasons.append(f"pdf_tiny_{pdf_size}b")
        if djvu and djvu_size < 200:
            broken_reasons.append(f"djvu_tiny_{djvu_size}b")
        if broken_reasons:
            rec["reason"] = "broken_candidate"
            rec["broken_reasons"] = broken_reasons
            cands.append(rec)
            continue
        if pool in ("low_ocr", "low_ocr_eng"):
            if not djvu:
                rec["reason"] = "broken_candidate"
                rec["broken_reasons"] = ["djvu_missing"]
                cands.append(rec)
                continue
            djvu_checks.append((ident, pool, djvu["name"]))
        elif pool == "broken_scan":
            continue
        else:
            rec["reason"] = "image_only"
            cands.append(rec)

    # Check _djvu.txt samples for low-OCR pools
    log(f"sampling _djvu.txt heads for {len(djvu_checks)} items", "queue.log")
    def check_djvu(item):
        ident, pool, name = item
        b = fetch_djvu_head(ident, name, 8192)
        t = b.decode("utf-8", errors="replace")
        met = text_metrics(t)
        return ident, pool, name, len(b), met

    low_kept = 0
    with cf.ThreadPoolExecutor(args.workers) as ex:
        for ident, pool, name, got, met in ex.map(check_djvu, djvu_checks):
            rec = next((c for c in cands if c["id"] == ident), None)
            if rec is None:
                # build from metas
                meta = metas[ident]
                m = meta.get("metadata", {}) or {}
                files = meta.get("files", []) or []
                pdf = pick_pdf(files)
                djvu = pick_djvu(files)
                langs = norm_langs(m.get("language"))
                title = m.get("title")
                if isinstance(title, list):
                    title = title[0] if title else ""
                title = str(title or "")
                rec = {
                    "id": ident, "source": "internet_archive", "source_item_id": ident,
                    "source_url": f"https://archive.org/details/{ident}", "title": title,
                    "language": langs[0] if langs else None, "languages": langs,
                    "collection": m.get("collection") if isinstance(m.get("collection"), list) else [m.get("collection")] if m.get("collection") else [],
                    "publisher": m.get("publisher") if not isinstance(m.get("publisher"), list) else (m.get("publisher") or [None])[0],
                    "year": m.get("year") or m.get("date"),
                    "imagecount": int(m.get("imagecount")) if str(m.get("imagecount") or "").isdigit() else None,
                    "restricted": False,
                    "pdf_name": pdf.get("name") if pdf else None,
                    "pdf_format": pdf.get("format") if pdf else None,
                    "pdf_size": int(pdf.get("size") or 0) if pdf else 0,
                    "download_url": ia_download_url(ident, pdf.get("name")) if pdf else None,
                    "djvu_txt": {"name": djvu.get("name"), "size": int(djvu.get("size") or 0)} if djvu else None,
                    "hindu_score": hindu_score(title, langs),
                    "pool": pool,
                    "queued_at": now_iso(),
                }
            size = rec["djvu_txt"]["size"] if rec.get("djvu_txt") else None
            q = djvu_sample_quality(met, size)
            rec["djvu_sample"] = {"bytes_read": got, "quality": q, **met}
            if q in ("low", "tiny"):
                rec["reason"] = "low_ocr"
                rec["low_ocr_kind"] = q
                cands.append(rec)
                low_kept += 1
    log(f"low_ocr kept={low_kept} of {len(djvu_checks)} sampled", "queue.log")

    # Priority: 1 low_ocr san/hin hindu, 2 image_only san/hin hindu, 3 broken_candidate,
    #           4 image_only eng, 5 low_ocr eng, 6 other
    def priority(r: dict) -> int:
        langs = r.get("languages") or []
        indian = any(x in ("san", "hin") for x in langs)
        if r["reason"] == "low_ocr" and indian and r["hindu_score"] >= 1:
            return 1
        if r["reason"] == "image_only" and indian and r["hindu_score"] >= 1:
            return 2
        if r["reason"] == "broken_candidate":
            return 3
        if r["reason"] == "image_only" and "eng" in langs:
            return 4
        if r["reason"] == "low_ocr":
            return 5
        if r["reason"] == "image_only":
            return 6
        return 7

    for r in cands:
        r["priority"] = priority(r)
    cands.sort(key=lambda r: (r["priority"], -r["hindu_score"], r["pdf_size"] or 0, r["id"]))

    # Write queue + raw metadata for queued items
    seen = set()
    queue = []
    for r in cands:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        queue.append(r)
        if r["id"] in metas:
            gzip_write_json(META_DIR / f"{r['id']}.json.gz", metas[r["id"]])
    with QUEUE_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for r in queue:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")

    by_reason: dict[str, int] = {}
    by_prio: dict[str, int] = {}
    by_lang: dict[str, int] = {}
    for r in queue:
        by_reason[r["reason"]] = by_reason.get(r["reason"], 0) + 1
        by_prio[str(r["priority"])] = by_prio.get(str(r["priority"]), 0) + 1
        by_lang[str(r.get("language"))] = by_lang.get(str(r.get("language")), 0) + 1
    manifest = {
        "generated_at": now_iso(),
        "source": "internet_archive",
        "candidates_checked": len(metas),
        "metadata_errors": errors,
        "raw_ia_items_used": raw_used,
        "queue_count": len(queue),
        "by_reason": by_reason,
        "by_priority": by_prio,
        "by_language": dict(sorted(by_lang.items(), key=lambda kv: -kv[1])[:15]),
        "seconds": round(time.time() - t0, 1),
        "notes": "priority 1=low_ocr san/hin, 2=image_only san/hin, 3=broken_candidate, 4=image_only eng, 5=low_ocr eng, 6=other",
    }
    save_json(QUEUE_MANIFEST_PATH, manifest)
    log(f"queue written: {len(queue)} items {by_reason} {by_prio} in {time.time() - t0:.1f}s", "queue.log")
    print(json.dumps(manifest, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
