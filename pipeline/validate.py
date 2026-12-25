#!/usr/bin/env python3
"""Validate catalog items and text files; assign quality flags + notes (never drop).

Quality flags (master plan): ok | broken | truncated | partial | low_ocr | unverified | unknown
- metadata-only items stay `unverified` with a note (never silently promoted).
- fetched texts are checked: gzip integrity, length, OCR character quality, page coverage.
- retries file reads with backoff (transient locks / partial writes).
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CATALOG, RAW, ROOT, get_db, now_iso, save_json  # noqa: E402

ALPHA_RE = re.compile(r"[A-Za-z0-9\u0900-\u097f\u0b80-\u0d7f\u0c00-\u0c7f\u0d00-\u0d7f\u0980-\u09ff\u0a00-\u0a7f\u0a80-\u0aff\u0b00-\u0b7f\u0e00-\u0e7f]")


def read_gz_with_retry(path: Path, retries: int = 3) -> bytes | None:
    for attempt in range(retries):
        try:
            with gzip.open(path, "rb") as f:
                return f.read()
        except FileNotFoundError:
            return None
        except Exception:
            time.sleep(0.5 * (2**attempt))
    return None


def check_text(data: bytes, expected_pages: int | None, source: str) -> tuple[str, str]:
    """Return (quality, notes) for a fetched text."""
    notes = []
    if data is None:
        return "broken", "text file unreadable or corrupt gzip"
    n = len(data)
    if n < 500:
        return "broken", f"OCR text empty or too short ({n} bytes)"
    try:
        text = data.decode("utf-8", errors="replace")
    except Exception:
        text = data.decode("latin-1", errors="replace")
    pages = text.split("\f")
    npages = len(pages)
    sample = text[:200000]
    non_space = [c for c in sample if not c.isspace()]
    alpha = sum(1 for c in non_space if ALPHA_RE.match(c))
    alpha_ratio = alpha / max(len(non_space), 1)
    repl_ratio = sample.count("\ufffd") / max(len(sample), 1)
    quality = "ok"
    if alpha_ratio < 0.55 or repl_ratio > 0.05:
        quality = "low_ocr"
        notes.append(f"low OCR quality (alpha ratio {alpha_ratio:.2f}, replacement ratio {repl_ratio:.3f})")
    if source == "internet_archive":
        if expected_pages and expected_pages >= 10 and npages < expected_pages * 0.5:
            if quality == "ok":
                quality = "partial"
            notes.append(f"text covers {npages} pages vs {expected_pages} in metadata")
        if npages == 1 and (expected_pages or 0) > 5:
            if quality == "ok":
                quality = "partial"
            notes.append("no page breaks (form feeds) in OCR text")
        last = pages[-1].strip() if pages else ""
        if npages > 5 and 0 < len(last) < 80:
            if quality == "ok":
                quality = "truncated"
            notes.append(f"last page very short ({len(last)} chars) — possible truncation")
    return quality, "; ".join(notes)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=20000)
    ap.add_argument("--only-unknown", action="store_true", help="only validate editions still at quality='unknown'")
    args = ap.parse_args()
    t0 = time.time()
    conn = get_db()

    # Load text_files
    tf = {}
    for r in conn.execute("SELECT edition_id, path, bytes_gz, bytes_raw, pages, status, notes FROM text_files"):
        tf[r["edition_id"]] = dict(r)

    quality_counts = Counter()
    updates = []
    n = 0
    where = "WHERE e.quality = 'unknown'" if args.only_unknown else ""
    cur = conn.execute(
        f"""SELECT e.id, e.title, e.source, e.pages, e.year, e.file_size, e.metadata_json, e.quality,
                  n.text_path, n.language_guess
           FROM editions e LEFT JOIN norm_meta n ON n.edition_id = e.id {where}"""
    )
    for r in cur:
        eid = r["id"]
        src = r["source"] or "unknown"
        expected_pages = r["pages"]
        notes = []
        q = "unverified"
        t = tf.get(eid)
        if t:
            if t["status"] == "ok":
                p = Path(t["path"]) if t["path"] else None
                if p and not p.is_absolute():
                    p = CATALOG / p
                data = read_gz_with_retry(p) if p and p.exists() else None
                if data is None and t["bytes_raw"]:
                    # file missing but we recorded stats earlier
                    q = "unverified"
                    notes.append("text file missing on disk")
                else:
                    q, note = check_text(data, expected_pages, src)
                    if note:
                        notes.append(note)
            elif t["status"] == "error":
                q = "broken"
                notes.append(f"text fetch failed: {t['notes'] or 'unknown error'}")
            else:
                q = "unverified"
                notes.append(t["notes"] or "text status unknown")
        else:
            # metadata-only checks
            title = (r["title"] or "").strip()
            if not title:
                q = "broken"
                notes.append("missing title")
            elif src == "internet_archive":
                try:
                    raw = json.loads(r["metadata_json"] or "{}")
                except Exception:
                    raw = {}
                mt = raw.get("mediatype")
                if mt and mt != "texts":
                    notes.append(f"mediatype={mt}")
                if not r["file_size"]:
                    notes.append("no item_size in metadata")
                if r["year"]:
                    try:
                        y = int(r["year"])
                        if y < 1000 or y > 2026:
                            notes.append(f"implausible year {y}")
                    except Exception:
                        pass
                notes.append("metadata only; text not fetched")
            else:
                tp = r["text_path"]
                if tp:
                    p = RAW / src / tp
                    if not p.exists():
                        q = "broken"
                        notes.append(f"text_path missing: {tp}")
                    else:
                        try:
                            data = gzip.open(p, "rb").read() if str(p).endswith(".gz") else p.read_bytes()
                            if len(data) < 100:
                                q = "broken"
                                notes.append(f"text too short ({len(data)} bytes)")
                            else:
                                q = "ok"
                        except Exception as e:  # noqa: BLE001
                            q = "broken"
                            notes.append(f"text unreadable: {e}")
                else:
                    notes.append("metadata only; no text file")
        note_s = "; ".join(notes)[:500] if notes else None
        quality_counts[q] += 1
        updates.append((q, note_s, eid))
        n += 1
        if len(updates) >= args.batch:
            conn.executemany("UPDATE editions SET quality=?, quality_notes=? WHERE id=?", updates)
            conn.commit()
            updates = []
            print(f"  validated {n:,} in {time.time()-t0:.0f}s", flush=True)
    if updates:
        conn.executemany("UPDATE editions SET quality=?, quality_notes=? WHERE id=?", updates)
        conn.commit()

    stats = {"at": now_iso(), "total": n, "quality": dict(quality_counts)}
    save_json(CATALOG / "validate_stats.json", stats)
    print("validate:", json.dumps(stats))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
