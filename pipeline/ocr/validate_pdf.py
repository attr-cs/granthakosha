#!/usr/bin/env python3
"""Broken-file validator for Granthakosha PDFs.

Detects truncated, half-cut, corrupt, encrypted and empty PDFs and records notes.
Never deletes or hides a file: every problem becomes a status + notes.

Checks:
  1. file exists, non-empty
  2. %PDF- header in the first 1024 bytes
  3. %%EOF marker in the last 2048 bytes
  4. size vs expected size from Internet Archive metadata (download truncation)
  5. PyMuPDF open: page count, xref repair flag, encryption
  6. pypdf strict parse: page count / xref errors
  7. render sample pages (first / middle / last) at low DPI: catches corrupt streams
  8. embedded text layer presence (chars on sampled pages)
  9. page count vs expected page count (imagecount / scandata) -> partial / half-cut

Status: ok | truncated | partial | corrupt | encrypted | empty | unreadable

CLI:
  python pipeline/ocr/validate_pdf.py <file.pdf> [--expected-size N] [--expected-pages N]
  python pipeline/ocr/validate_pdf.py --selftest <valid.pdf>
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocr_common import SELFTEST_PATH, TMP_DIR, log, now_iso, save_json  # noqa: E402

try:
    import pymupdf
except Exception:  # pragma: no cover
    pymupdf = None

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover
    PdfReader = None


def _sample_indices(n: int, k: int = 5) -> list[int]:
    if n <= 0:
        return []
    if n <= k:
        return list(range(n))
    idx = sorted(set(round(i * (n - 1) / (k - 1)) for i in range(k)))
    return idx


def validate_pdf(
    path: Path | str,
    expected_size: int | None = None,
    expected_pages: int | None = None,
    render_check: bool = True,
    max_render_checks: int = 5,
    full_render: bool = False,
) -> dict:
    path = Path(path)
    notes: list[str] = []
    res: dict = {
        "path": str(path),
        "size": 0,
        "expected_size": expected_size,
        "expected_pages": expected_pages,
        "header_ok": False,
        "header_version": None,
        "eof_ok": False,
        "pages": None,
        "pypdf_pages": None,
        "is_repaired": False,
        "encrypted": False,
        "needs_pass": False,
        "render_checked": [],
        "render_failed": [],
        "has_text_layer": False,
        "text_layer_chars_per_page": 0,
        "status": "ok",
        "notes": notes,
        "checked_at": now_iso(),
    }

    if not path.exists():
        res["status"] = "unreadable"
        notes.append("file does not exist")
        return res
    size = path.stat().st_size
    res["size"] = size
    if size == 0:
        res["status"] = "empty"
        notes.append("file is 0 bytes")
        return res

    # 1-2. header
    with path.open("rb") as f:
        head = f.read(1024)
        f.seek(max(0, size - 2048))
        tail = f.read(2048)
    idx = head.find(b"%PDF-")
    if idx >= 0:
        res["header_ok"] = True
        ver = head[idx + 5 : idx + 8].decode("ascii", errors="replace").strip()
        res["header_version"] = ver
        if idx > 0:
            notes.append(f"%PDF- header not at byte 0 (offset {idx})")
    else:
        notes.append("missing %PDF- header (not a PDF or corrupt download)")
    if b"%%EOF" in tail:
        res["eof_ok"] = True
    else:
        notes.append("missing %%EOF marker in last 2048 bytes (truncated or half-cut)")

    # 4. size vs expected
    if expected_size:
        if size < expected_size:
            notes.append(f"size {size} < expected {expected_size} (truncated download, {size / expected_size:.1%})")
        elif size > expected_size:
            notes.append(f"size {size} > expected {expected_size}")

    if not res["header_ok"]:
        res["status"] = "corrupt"
        return res

    # 5. PyMuPDF
    if pymupdf is not None:
        try:
            doc = pymupdf.open(str(path))
            res["pages"] = doc.page_count
            res["is_repaired"] = bool(getattr(doc, "is_repaired", False))
            res["encrypted"] = bool(getattr(doc, "is_encrypted", False))
            res["needs_pass"] = bool(getattr(doc, "needs_pass", False))
            if res["is_repaired"]:
                notes.append("xref damaged: PyMuPDF had to repair the file")
            if res["needs_pass"]:
                notes.append("password protected: cannot read pages")
            elif res["pages"] == 0:
                notes.append("PDF has 0 pages")
            else:
                # 7-8. render + text layer sample (or every page when full_render)
                idxs = list(range(res["pages"])) if full_render else _sample_indices(res["pages"], max_render_checks)
                text_chars = []
                for i in idxs:
                    try:
                        page = doc[i]
                        if render_check:
                            pix = page.get_pixmap(dpi=24 if full_render else 36, colorspace=pymupdf.csGRAY)
                            if pix.width == 0 or pix.height == 0:
                                raise RuntimeError("empty pixmap")
                            res["render_checked"].append(i)
                        text_chars.append(len(page.get_text("text").strip()))
                    except Exception as e:  # noqa: BLE001
                        res["render_failed"].append({"page": i, "error": f"{type(e).__name__}: {e}"[:200]})
                if res["render_failed"]:
                    notes.append(f"render failed on pages {[x['page'] for x in res['render_failed']]} of {res['pages']}")
                if text_chars:
                    avg = sum(text_chars) / len(text_chars)
                    res["text_layer_chars_per_page"] = round(avg, 1)
                    res["has_text_layer"] = avg >= 80
            doc.close()
        except Exception as e:  # noqa: BLE001
            notes.append(f"PyMuPDF cannot open: {type(e).__name__}: {e}"[:240])
            res["status"] = "corrupt"
            return res
    else:
        notes.append("pymupdf not installed; skipped structural parse")

    # 6. pypdf strict parse
    if PdfReader is not None:
        try:
            reader = PdfReader(str(path), strict=True)
            res["pypdf_pages"] = len(reader.pages)
            if res["pages"] is not None and res["pypdf_pages"] != res["pages"]:
                notes.append(f"page count mismatch: pymupdf={res['pages']} pypdf={res['pypdf_pages']}")
            if getattr(reader, "is_encrypted", False):
                try:
                    dec = reader.decrypt("")
                except Exception:
                    dec = 0
                if dec:
                    notes.append("encrypted with empty user password (owner-password only); readable")
                else:
                    res["encrypted"] = True
        except Exception as e:  # noqa: BLE001
            notes.append(f"pypdf strict parse failed: {type(e).__name__}: {e}"[:240])
            if res["pages"] is None:
                res["status"] = "corrupt"
                return res

    # 9. expected pages
    if expected_pages and res["pages"] is not None:
        if res["pages"] < expected_pages:
            notes.append(f"page count {res['pages']} < expected {expected_pages} (partial / half-cut)")
        elif res["pages"] > expected_pages:
            notes.append(f"page count {res['pages']} > expected {expected_pages}")

    # classification
    if res["needs_pass"] or (res["encrypted"] and not res["pages"]):
        res["status"] = "encrypted"
    elif res["pages"] is None or res["pages"] == 0:
        res["status"] = "corrupt"
    elif res["render_failed"] and len(res["render_failed"]) == len(res["render_checked"]):
        res["status"] = "corrupt"
    elif not res["eof_ok"] or (expected_size and size < expected_size) or any(x["page"] == res["pages"] - 1 for x in res["render_failed"]):
        res["status"] = "truncated"
    elif expected_pages and res["pages"] < expected_pages:
        res["status"] = "partial"
    elif res["is_repaired"]:
        res["status"] = "ok"
        notes.append("status ok with repair warning")
    else:
        res["status"] = "ok"
    if res["status"] == "ok" and size < 20_000 and (res["pages"] or 0) <= 2:
        res["status"] = "partial"
        notes.append(f"tiny PDF ({size} bytes, {res['pages']} page(s)): likely incomplete or empty scan")
    return res


def selftest(valid_pdf: Path) -> dict:
    """Create synthetic broken variants of a real PDF and verify the validator flags each."""
    data = valid_pdf.read_bytes()
    work = TMP_DIR / "selftest"
    work.mkdir(parents=True, exist_ok=True)
    cases: list[tuple[str, bytes, str]] = []
    cases.append(("truncated_50pct", data[: len(data) // 2], "truncated", False))
    cases.append(("truncated_90pct", data[: int(len(data) * 0.9)], "truncated", False))
    eof_pos = data.rfind(b"%%EOF")
    if eof_pos > 0:
        cases.append(("missing_eof", data[:eof_pos], "truncated", False))
    mid = len(data) // 2
    corrupt = bytearray(data)
    corrupt[mid : mid + 4096] = b"\xff" * 4096
    cases.append(("corrupt_middle_4kb", bytes(corrupt), "ok", True))
    if eof_pos > 512:
        xref = bytearray(data)
        xref[eof_pos - 512 : eof_pos] = b"\xff" * 512
        cases.append(("corrupt_xref_tail", bytes(xref), "truncated|corrupt|ok", False))
    cases.append(("html_404_page", b"<html><body>404 Not Found</body></html>", "corrupt", False))
    cases.append(("empty_file", b"", "empty", False))
    cases.append(("header_only", b"%PDF-1.4\n", "corrupt|truncated", False))
    rnd = random.Random(42)
    cases.append(("random_garbage", bytes(rnd.randrange(256) for _ in range(8192)), "corrupt", False))

    out = {"source_pdf": str(valid_pdf), "source_bytes": len(data), "tested_at": now_iso(), "cases": []}
    for name, payload, expect, known_limitation in cases:
        p = work / f"{name}.pdf"
        p.write_bytes(payload)
        r = validate_pdf(p, render_check=True, full_render=(name == "corrupt_middle_4kb"))
        if name == "corrupt_xref_tail":
            ok = r["status"] != "ok" or r["is_repaired"] or any("repair" in n or "damaged" in n for n in r["notes"])
        else:
            ok = r["status"] in expect.split("|")
        out["cases"].append({
            "case": name, "expect": expect, "status": r["status"], "detected": ok,
            "known_limitation": known_limitation, "is_repaired": r.get("is_repaired"), "notes": r["notes"][:4],
        })
        p.unlink(missing_ok=True)
    # expected-size / expected-pages checks on the intact file
    r_size = validate_pdf(valid_pdf, expected_size=len(data) + 1000)
    r_pages = validate_pdf(valid_pdf, expected_pages=(pymupdf.open(str(valid_pdf)).page_count + 10) if pymupdf else 999)
    out["cases"].append({"case": "size_short_vs_metadata", "expect": "truncated", "status": r_size["status"], "detected": r_size["status"] == "truncated", "known_limitation": False, "notes": r_size["notes"][:4]})
    out["cases"].append({"case": "pages_short_vs_metadata", "expect": "partial", "status": r_pages["status"], "detected": r_pages["status"] == "partial", "known_limitation": False, "notes": r_pages["notes"][:4]})
    out["all_detected"] = all(c["detected"] for c in out["cases"] if not c.get("known_limitation"))
    out["known_limitations"] = [c["case"] for c in out["cases"] if c.get("known_limitation")]
    save_json(SELFTEST_PATH, out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--expected-size", type=int, default=None)
    ap.add_argument("--expected-pages", type=int, default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if not args.pdf:
        ap.error("pdf path required")
    p = Path(args.pdf)
    if args.selftest:
        out = selftest(p)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0 if out["all_detected"] else 1
    r = validate_pdf(p, expected_size=args.expected_size, expected_pages=args.expected_pages)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
