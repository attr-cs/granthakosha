#!/usr/bin/env python3
"""Fetch texts and split them into page/verse-level passages.

- Internet Archive: `_djvu.txt` OCR text (gzip to catalog/text/ia/), split on form-feed
  `\\f` into page-level passages with deep links https://archive.org/details/<id>/page/n<page>.
- Sibling sources: read `catalog/raw/<source>/<text_path>` (contract) and split into chunks.
- Prioritizes the core corpus (Gita, Upanishads, Ramayana, Mahabharata, Puranas, Vedas,
  Brahma Sutras, Yoga Sutras, Manusmriti, ...), measures bytes/book, caps the text cache
  (default 20 GB; --max-bytes for this run).
- Resumable: skips editions already fetched ok; --retry-failed retries errors.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CATALOG, RAW, TEXT, clean_text, get_db, gzip_write, http_get, http_json, now_iso, save_json, sha256_bytes,
)

IA_TEXT_DIR = TEXT / "ia"
CORE_PATTERNS: list[tuple[str, list[str]]] = [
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
                 "bhavishya purana", "narada purana", "agni purana", "brahma purana", "shrimad devi"]),
    ("vedas", ["rigveda", "rig veda", "rgveda", "yajurveda", "yajur veda", "samaveda", "sama veda",
               "atharvaveda", "atharva veda", "veda", "vedas", "samhita", "brahmana", "aranyaka"]),
    ("brahma-sutras", ["brahma sutra", "brahmasutra", "brahma-sutra", "vedanta sutra", "brahma sutras"]),
    ("yoga-sutras", ["yoga sutra", "yogasutra", "yoga-sutra", "patanjali yoga"]),
    ("manusmriti", ["manusmriti", "manu smriti", "laws of manu", "manava dharma", "manusmrti"]),
    ("ramcharitmanas", ["ramcharitmanas", "ramcharit manas", "ramayan tulsidas"]),
    ("devi-mahatmya", ["devi mahatmya", "durga saptashati", "chandi path", "chandipath", "devi mahatmyam"]),
    ("gita-commentaries", ["gita bhashya", "bhagavad gita bhashya", "gita commentary", "bhagavadgita bhashya",
                           "gita rahasya", "gita tika"]),
    ("brahma-sutra-commentaries", ["brahma sutra bhashya", "brahmasutra bhashya", "brahma sutra commentary",
                                   "brahmasutri bhashya", "shariraka bhashya"]),
    ("upanishad-commentaries", ["upanishad bhashya", "upanishad commentary", "isha upanishad bhashya",
                                "katha upanishad bhashya", "chandogya bhashya", "brihadaranyaka bhashya"]),
    ("stotras", ["sahasranama", "sahasranam", "ashtottara", "astottara", "stotra", "stotram", "stuti",
                 "suprabhatam", "harivara", "vishnu sahasranama", "lalita sahasranama", "shiva sahasranama"]),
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
    ("bhakti", ["ramcharitmanas", "surdas", "mirabai", "kabir", "tulsidas", "bhajan", "kirtan", "guru granth"]),
]


def core_group(base_title: str, title: str) -> tuple[int, str | None]:
    """Return (priority, group): priority 0 = core match, 1 = other relevant."""
    blob = " " + re.sub(r"[^a-z0-9]+", " ", (base_title or title or "").lower()) + " "
    for group, pats in CORE_PATTERNS:
        for p in pats:
            if f" {p} " in blob:
                return 0, group
    return 1, None


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s)[:150]


def split_ia_pages(text: str) -> list[str]:
    return text.split("\f")


def chunk_text(text: str, target: int = 1400) -> list[tuple[str, str]]:
    """Split e-text into chunks on blank lines, accumulating to ~target chars."""
    text = clean_text(text)
    if not text:
        return []
    blocks = re.split(r"\n\s*\n", text)
    out: list[tuple[str, str]] = []
    buf: list[str] = []
    size = 0
    start_line = 1
    line = 1
    for b in blocks:
        b = b.strip()
        if not b:
            line += 1
            continue
        if size + len(b) > target and buf:
            out.append((f"§{len(out)+1}", "\n\n".join(buf)))
            buf = []
            size = 0
            start_line = line
        buf.append(b)
        size += len(b) + 2
        line += b.count("\n") + 2
    if buf:
        out.append((f"§{len(out)+1}", "\n\n".join(buf)))
    return out


def passage_id(edition_id: str, location: str) -> str:
    return "p-" + hashlib.sha1(f"{edition_id}|{location}".encode("utf-8", errors="replace")).hexdigest()[:16]


def insert_passages(conn, edition_id: str, work_id: str | None, lang: str | None, rows: list[tuple]) -> None:
    """rows: list of (location, text, translation, translation_lang, source_url)"""
    if not rows:
        return
    conn.executemany(
        """INSERT OR REPLACE INTO passages(id, edition_id, work_id, location, text, lang, translation,
             translation_lang, source_url) VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            (passage_id(edition_id, loc), edition_id, work_id, loc, txt, lang, tr, trl, url)
            for (loc, txt, tr, trl, url) in rows
        ],
    )


def fetch_ia_text(ident: str) -> tuple[bytes | None, str | None, str | None]:
    """Download _djvu.txt for an IA identifier. Returns (bytes, url, error)."""
    url = f"https://archive.org/download/{ident}/{ident}_djvu.txt"
    try:
        data = http_get(url, timeout=90, retries=2, headers={"User-Agent": "Granthakosha/0.1"})
        if data and len(data) > 200 and not data.lstrip().startswith(b"<html"):
            return data, url, None
        err = "empty or html response"
    except Exception as e:  # noqa: BLE001
        err = str(e)[:200]
    # fallback: metadata API to find the djvu.txt filename
    try:
        meta = http_json(f"https://archive.org/metadata/{ident}", timeout=45, retries=1)
        files = meta.get("files") or []
        cand = None
        for f in files:
            n = f.get("name") or ""
            if n.endswith("_djvu.txt"):
                cand = n
                break
        if cand:
            url2 = f"https://archive.org/download/{ident}/{urllib.parse.quote(cand)}"
            data = http_get(url2, timeout=90, retries=2, headers={"User-Agent": "Granthakosha/0.1"})
            if data and len(data) > 200:
                return data, url2, None
            err = "fallback empty"
        else:
            err = (err + "; no _djvu.txt in metadata files")[:250]
    except Exception as e:  # noqa: BLE001
        err = (err + f"; metadata fallback: {e}")[:250]
    return None, url, err


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-books", type=int, default=400, help="max IA books to fetch this run")
    ap.add_argument("--max-bytes", type=int, default=2 * 1024**3, help="text cache budget for this run (default 2 GB)")
    ap.add_argument("--per-work", type=int, default=3, help="max IA editions per work")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--siblings-only", action="store_true")
    ap.add_argument("--ia-only", action="store_true")
    ap.add_argument("--all-relevant", action="store_true", help="include non-core relevant works too")
    args = ap.parse_args()
    t0 = time.time()
    IA_TEXT_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_db()

    done_ok = {r["edition_id"] for r in conn.execute("SELECT edition_id FROM text_files WHERE status='ok'")}
    failed = {r["edition_id"] for r in conn.execute("SELECT edition_id FROM text_files WHERE status='error'")}
    if args.retry_failed:
        failed = set()

    # ---------------- Sibling e-texts ----------------
    n_sib_books = 0
    n_sib_pass = 0
    if not args.ia_only:
        cur = conn.execute(
            """SELECT e.id, e.work_id, e.source, e.source_url, e.language, n.text_path, n.language_guess
               FROM editions e JOIN norm_meta n ON n.edition_id=e.id
               WHERE n.text_path IS NOT NULL AND n.text_path != '' AND e.source != 'internet_archive'"""
        )
        rows = cur.fetchall()
        print(f"sibling text files: {len(rows):,} candidates", flush=True)
        for r in rows:
            eid = r["id"]
            if eid in done_ok:
                continue
            p = RAW / r["source"] / r["text_path"]
            if not p.exists():
                conn.execute(
                    """INSERT OR REPLACE INTO text_files(edition_id, path, bytes_gz, bytes_raw, pages, sha256, fetched_at, status, notes)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (eid, str(p.relative_to(CATALOG)) if p.is_relative_to(CATALOG) else str(p), 0, 0, 0, None, now_iso(), "error", "text_path missing"),
                )
                continue
            try:
                if str(p).endswith(".gz"):
                    data = gzip.open(p, "rb").read()
                else:
                    data = p.read_bytes()
            except Exception as e:  # noqa: BLE001
                conn.execute(
                    """INSERT OR REPLACE INTO text_files(edition_id, path, bytes_gz, bytes_raw, pages, sha256, fetched_at, status, notes)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (eid, str(p), p.stat().st_size if p.exists() else 0, 0, 0, None, now_iso(), "error", f"read error: {e}"[:200]),
                )
                continue
            text = data.decode("utf-8", errors="replace")
            chunks = chunk_text(text)
            lang = (r["language_guess"] or r["language"] or "sa").split(",")[0]
            insert_passages(conn, eid, r["work_id"], lang, [
                (loc, txt, None, None, r["source_url"]) for loc, txt in chunks
            ])
            conn.execute(
                """INSERT OR REPLACE INTO text_files(edition_id, path, bytes_gz, bytes_raw, pages, sha256, fetched_at, status, notes)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (eid, str(p.relative_to(CATALOG)) if p.is_relative_to(CATALOG) else str(p),
                 p.stat().st_size, len(data), len(chunks), sha256_bytes(data), now_iso(), "ok", None),
            )
            n_sib_books += 1
            n_sib_pass += len(chunks)
            if n_sib_books % 200 == 0:
                conn.commit()
                print(f"  sibling texts: {n_sib_books:,} books, {n_sib_pass:,} passages", flush=True)
        conn.commit()
        print(f"sibling texts done: {n_sib_books:,} books, {n_sib_pass:,} passages in {time.time()-t0:.0f}s", flush=True)

    # ---------------- IA texts ----------------
    n_ia_books = 0
    n_ia_pass = 0
    bytes_raw_total = 0
    bytes_gz_total = 0
    if not args.siblings_only:
        cur = conn.execute(
            """SELECT e.id, e.source_item_id, e.work_id, e.title, e.pages, e.language, e.source_url,
                      n.base_title, n.relevance, n.language_guess, w.title_en AS work_title, w.status AS work_status
               FROM editions e JOIN norm_meta n ON n.edition_id=e.id
               LEFT JOIN works w ON w.id=e.work_id
               WHERE e.source='internet_archive' AND n.relevance >= 3 AND e.work_id IS NOT NULL
                 AND e.duplicate_of IS NULL"""
        )
        cands = []
        for r in cur:
            if r["id"] in done_ok or r["id"] in failed:
                continue
            prio, group = core_group(r["base_title"] or "", r["work_title"] or r["title"] or "")
            if prio > 0 and not args.all_relevant:
                continue
            score = (0 if prio == 0 else 1, 0 if r["work_status"] == "canonical" else 1, -(r["relevance"] or 0),
                     0 if (r["language_guess"] or "").startswith(("sa", "hi", "en")) else 1, r["id"])
            cands.append((score, r, group))
        cands.sort(key=lambda x: x[0])
        # cap per work
        per_work: dict[str, int] = {}
        selected = []
        for score, r, group in cands:
            wid = r["work_id"] or ""
            if per_work.get(wid, 0) >= args.per_work:
                continue
            per_work[wid] = per_work.get(wid, 0) + 1
            selected.append((r, group))
            if len(selected) >= args.max_books:
                break
        print(f"IA text candidates: {len(cands):,}; selected {len(selected):,} (core-first, max {args.per_work}/work)", flush=True)

        lock = threading.Lock()
        stop = threading.Event()

        def work_one(r):
            if stop.is_set():
                return None
            ident = r["source_item_id"]
            data, url, err = fetch_ia_text(ident)
            return (r, data, url, err)

        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(work_one, r) for r, _ in selected]
            for f in as_completed(futs):
                res = f.result()
                if not res:
                    continue
                r, data, url, err = res
                eid = r["id"]
                if data is None:
                    conn.execute(
                        """INSERT OR REPLACE INTO text_files(edition_id, path, bytes_gz, bytes_raw, pages, sha256, fetched_at, status, notes)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (eid, None, 0, 0, 0, None, now_iso(), "error", err),
                    )
                    continue
                text = data.decode("utf-8", errors="replace")
                pages = split_ia_pages(text)
                lang = (r["language_guess"] or r["language"] or "sa").split(",")[0]
                rows = []
                for i, pg in enumerate(pages):
                    pg_clean = clean_text(pg)
                    if len(pg_clean) < 20:
                        continue
                    loc = f"p. {i+1}"
                    deep = f"https://archive.org/details/{r['source_item_id']}/page/n{i}"
                    rows.append((loc, pg_clean, None, None, deep))
                gz_path = IA_TEXT_DIR / f"{safe_name(r['source_item_id'])}.txt.gz"
                gzip_write(gz_path, data)
                insert_passages(conn, eid, r["work_id"], lang, rows)
                if url:
                    conn.execute("UPDATE editions SET text_url=? WHERE id=?", (url, eid))
                conn.execute(
                    """INSERT OR REPLACE INTO text_files(edition_id, path, bytes_gz, bytes_raw, pages, sha256, fetched_at, status, notes)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (eid, str(gz_path.relative_to(CATALOG)), gz_path.stat().st_size, len(data), len(rows),
                     sha256_bytes(data), now_iso(), "ok", None),
                )
                n_ia_books += 1
                n_ia_pass += len(rows)
                bytes_raw_total += len(data)
                bytes_gz_total += gz_path.stat().st_size
                if n_ia_books % 25 == 0:
                    conn.commit()
                    avg = bytes_raw_total / max(n_ia_books, 1)
                    print(f"  IA texts: {n_ia_books} books, {n_ia_pass:,} pages, raw {bytes_raw_total/1e6:.1f} MB, gz {bytes_gz_total/1e6:.1f} MB, avg {avg/1e3:.0f} KB/book ({time.time()-t0:.0f}s)", flush=True)
                if bytes_gz_total >= args.max_bytes:
                    stop.set()
        conn.commit()
        print(f"IA texts done: {n_ia_books} books, {n_ia_pass:,} pages, raw {bytes_raw_total/1e6:.1f} MB, gz {bytes_gz_total/1e6:.1f} MB in {time.time()-t0:.0f}s", flush=True)

    # Stats
    tf_stats = conn.execute(
        "SELECT COUNT(*) c, SUM(bytes_gz) gz, SUM(bytes_raw) raw, SUM(pages) pages FROM text_files WHERE status='ok'"
    ).fetchone()
    p_stats = conn.execute("SELECT COUNT(*) c FROM passages").fetchone()
    stats = {
        "at": now_iso(),
        "sibling_books_this_run": n_sib_books, "sibling_passages_this_run": n_sib_pass,
        "ia_books_this_run": n_ia_books, "ia_passages_this_run": n_ia_pass,
        "ia_bytes_raw_this_run": bytes_raw_total, "ia_bytes_gz_this_run": bytes_gz_total,
        "avg_bytes_per_ia_book_raw": round(bytes_raw_total / max(n_ia_books, 1)),
        "text_files_ok": tf_stats["c"], "text_bytes_gz": tf_stats["gz"] or 0, "text_bytes_raw": tf_stats["raw"] or 0,
        "text_pages": tf_stats["pages"] or 0, "passages": p_stats["c"],
    }
    save_json(CATALOG / "text_stats.json", stats)
    print("text stats:", json.dumps(stats))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
