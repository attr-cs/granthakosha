#!/usr/bin/env python3
"""OCR pilot runner: download one PDF at a time, validate it, OCR a page sample (or full
small book), write page-aligned text, record results, delete the PDF.

Resumable: items already in catalog/ocr/results.jsonl are skipped.
Logged: catalog/ocr/logs/pilot.log and stdout.

Outputs:
  catalog/ocr/text/<id>.txt.gz    pages joined by form feed (\\f), page-aligned to the PDF
  catalog/ocr/results.jsonl       one record per processed item (id, pages, ocr_pages, quality, notes, status)
  catalog/ocr/manifest.json       counts / bytes / disk usage

Usage:
  python pipeline/ocr/ocr_pdf.py --limit 20 --mix "1:12,2:4,3:2,4:2"
  python pipeline/ocr/ocr_pdf.py --only dli.ernet.382992
  python pipeline/ocr/ocr_pdf.py --status
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocr_common import (  # noqa: E402
    META_DIR, OCR_DIR, QUEUE_PATH, RESULTS_PATH, MANIFEST_PATH, ROOT, TESSDATA_DIR, TEXT_DIR, TMP_DIR,
    append_jsonl, dir_size, download_file, find_tesseract, gzip_read_text, gzip_write_json, gzip_write_text,
    http_get, human_bytes, ia_download_url, load_json, log, now_iso, read_jsonl, save_json, text_metrics,
)
from validate_pdf import validate_pdf  # noqa: E402

try:
    import pymupdf
except Exception:  # pragma: no cover
    pymupdf = None


def safe_name(ident: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", ident)[:120]


def parse_tsv(path: Path) -> tuple[str, list[float]]:
    if not path.exists():
        return "", []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rows = []
    for ln in lines[1:]:
        parts = ln.split("\t", 11)
        if len(parts) < 12:
            continue
        try:
            level = int(parts[0])
            conf = float(parts[10])
        except ValueError:
            continue
        text = parts[11].strip()
        if level == 5 and text:
            rows.append((int(parts[2]), int(parts[3]), int(parts[4]), conf, text))
    lines_out = []
    cur_key = None
    cur_words: list[str] = []
    for block, par, line, conf, text in rows:
        key = (block, par, line)
        if key != cur_key:
            if cur_words and cur_key is not None:
                lines_out.append((cur_key[0], cur_key[1], " ".join(cur_words)))
            cur_key = key
            cur_words = []
        cur_words.append(text)
    if cur_words and cur_key is not None:
        lines_out.append((cur_key[0], cur_key[1], " ".join(cur_words)))
    paras = []
    cur_par = None
    buf: list[str] = []
    for block, par, ltext in lines_out:
        pk = (block, par)
        if pk != cur_par:
            if buf:
                paras.append("\n".join(buf))
            cur_par = pk
            buf = []
        buf.append(ltext)
    if buf:
        paras.append("\n".join(buf))
    confs = [c for _, _, _, c, _ in rows if c >= 0]
    return "\n\n".join(paras), confs


def ocr_image(tess: str, img_path: Path, lang: str, psm: int, omp_threads: int, timeout: int = 300) -> dict:
    outbase = img_path.with_suffix("")
    env = dict(os.environ)
    env["OMP_THREAD_LIMIT"] = str(omp_threads)
    t0 = time.time()
    try:
        r = subprocess.run(
            [tess, str(img_path), str(outbase), "-l", lang, "--psm", str(psm), "tsv"],
            capture_output=True, text=True, timeout=timeout, env=env,
        )
        rc, err = r.returncode, (r.stderr or "")[-300:]
    except Exception as e:  # noqa: BLE001
        rc, err = -1, f"{type(e).__name__}: {e}"[:300]
    dt = round(time.time() - t0, 2)
    tsv = outbase.with_suffix(".tsv")
    text, confs = parse_tsv(tsv) if rc == 0 else ("", [])
    tsv.unlink(missing_ok=True)
    return {"text": text, "confs": confs, "seconds": dt, "rc": rc, "error": err if rc != 0 else None}


def pick_pages(n_pages: int, max_pages: int, full_max_pages: int) -> list[int]:
    if n_pages <= 0:
        return []
    if max_pages <= 0 or n_pages <= full_max_pages:
        return list(range(n_pages))
    if n_pages <= max_pages:
        return list(range(n_pages))
    idx = sorted(set(round(i * (n_pages - 1) / (max_pages - 1)) for i in range(max_pages)))
    extra = 1
    while len(idx) < max_pages and extra < n_pages:
        if extra not in idx:
            idx.append(extra)
            idx.sort()
        extra += 1
    return idx[:max_pages]


def pick_ocr_lang(langs: list[str]) -> str:
    if "san" in langs and "hin" in langs:
        return "san+hin+eng"
    if "san" in langs:
        return "san+eng"
    if "hin" in langs:
        return "hin+eng"
    return "eng"


def classify_ocr(mean_conf: float | None, chars_per_page: float, dev_ratio: float, ocr_lang: str, letter_ratio: float = 1.0) -> str:
    if chars_per_page < 20:
        return "empty"
    if mean_conf is None:
        if chars_per_page >= 150 and letter_ratio >= 0.5:
            return "good"
        return "fair" if chars_per_page >= 60 else "low"
    if mean_conf >= 75 and chars_per_page >= 150:
        return "good"
    if mean_conf >= 55 and chars_per_page >= 60:
        return "fair"
    return "low"


def fetch_baseline_djvu(item: dict, max_bytes: int = 500_000) -> dict | None:
    dj = item.get("djvu_txt") or {}
    name = dj.get("name")
    if not name:
        return None
    size = int(dj.get("size") or 0)
    if size > max_bytes:
        return None
    try:
        b = http_get(ia_download_url(item["id"], name), timeout=45, retries=1)
        return {"text": b.decode("utf-8", errors="replace"), "bytes": len(b)}
    except Exception:
        return None


def update_manifest() -> dict:
    results = list(read_jsonl(RESULTS_PATH))
    by_status: dict[str, int] = {}
    by_quality: dict[str, int] = {}
    by_reason: dict[str, int] = {}
    total_pages = 0
    total_ocr_pages = 0
    total_chars = 0
    total_seconds = 0.0
    for r in results:
        by_status[r.get("status", "?")] = by_status.get(r.get("status", "?"), 0) + 1
        by_quality[r.get("quality", "?")] = by_quality.get(r.get("quality", "?"), 0) + 1
        by_reason[r.get("reason", "?")] = by_reason.get(r.get("reason", "?"), 0) + 1
        total_pages += int(r.get("pages") or 0)
        total_ocr_pages += int(r.get("ocr_pages") or 0)
        total_chars += int(r.get("chars") or 0)
        total_seconds += float(r.get("seconds_total") or 0)
    manifest = {
        "updated_at": now_iso(),
        "processed": len(results),
        "by_status": by_status,
        "by_quality": by_quality,
        "by_reason": by_reason,
        "pages_in_processed_books": total_pages,
        "ocr_pages": total_ocr_pages,
        "chars": total_chars,
        "seconds_total": round(total_seconds, 1),
        "bytes": {
            "ocr_dir": dir_size(OCR_DIR),
            "text_dir": dir_size(TEXT_DIR),
            "meta_dir": dir_size(META_DIR),
            "tmp_dir": dir_size(TMP_DIR),
            "project_root": dir_size(ROOT),
        },
        "results_path": str(RESULTS_PATH.relative_to(ROOT)),
        "queue_path": str(QUEUE_PATH.relative_to(ROOT)),
    }
    save_json(MANIFEST_PATH, manifest)
    return manifest


def process_item(item: dict, args, tess: str) -> dict:
    ident = item["id"]
    sn = safe_name(ident)
    pdf_path = TMP_DIR / f"{sn}.pdf"
    pages_dir = TMP_DIR / f"{sn}_pages"
    t_start = time.time()
    rec: dict = {
        "id": ident,
        "source": "internet_archive",
        "source_item_id": ident,
        "source_url": item.get("source_url"),
        "download_url": item.get("download_url"),
        "title": item.get("title"),
        "language": item.get("language"),
        "languages": item.get("languages"),
        "reason": item.get("reason"),
        "priority": item.get("priority"),
        "hindu_score": item.get("hindu_score"),
        "pdf_name": item.get("pdf_name"),
        "pdf_format": item.get("pdf_format"),
        "pdf_size_expected": item.get("pdf_size"),
        "imagecount_expected": item.get("imagecount"),
        "djvu_txt": item.get("djvu_txt"),
        "processed_at": now_iso(),
        "status": "unknown",
        "quality": "none",
        "pages": None,
        "ocr_pages": 0,
        "ocr_page_list": [],
        "method": None,
        "ocr_lang": None,
        "dpi": args.dpi,
        "chars": 0,
        "chars_per_page": 0.0,
        "words": 0,
        "mean_conf": None,
        "devanagari_ratio": 0.0,
        "letter_ratio": 0.0,
        "notes": [],
        "validation": None,
        "text_path": None,
        "text_bytes_gz": None,
        "meta_path": f"catalog/ocr/meta/{ident}.json.gz" if (META_DIR / f"{ident}.json.gz").exists() else None,
    }
    notes: list[str] = rec["notes"]

    if item.get("restricted"):
        rec["status"] = "restricted"
        notes.append("Internet Archive item is access-restricted; not downloadable")
        rec["seconds_total"] = round(time.time() - t_start, 2)
        return rec
    if not item.get("download_url"):
        rec["status"] = "broken"
        notes.append("no PDF file listed in Internet Archive metadata")
        rec["seconds_total"] = round(time.time() - t_start, 2)
        return rec

    # 1. download (one at a time)
    dl = download_file(item["download_url"], pdf_path, timeout=90, retries=3, max_bytes=int(args.max_pdf_mb * 1024 * 1024))
    rec["seconds_download"] = dl["seconds"]
    rec["pdf_size"] = dl["bytes"]
    rec["sha256"] = dl["sha256"]
    if not dl["ok"]:
        rec["status"] = "download_failed"
        notes.append(f"download failed: {dl['error']}")
        rec["seconds_total"] = round(time.time() - t_start, 2)
        pdf_path.unlink(missing_ok=True)
        return rec
    if dl["error"]:
        notes.append(f"download: {dl['error']}")

    # 2. validate
    t_v = time.time()
    val = validate_pdf(pdf_path, expected_size=item.get("pdf_size") or None, expected_pages=item.get("imagecount") or None)
    rec["seconds_validate"] = round(time.time() - t_v, 2)
    rec["validation"] = {k: v for k, v in val.items() if k not in ("path", "checked_at")}
    rec["pages"] = val.get("pages")
    notes.extend(val.get("notes") or [])
    vstatus = val["status"]

    if vstatus in ("corrupt", "empty", "unreadable", "encrypted") or not val.get("pages"):
        rec["status"] = "broken" if vstatus in ("corrupt", "empty", "unreadable") else vstatus
        notes.append(f"validation status: {vstatus}; not OCR'd")
        rec["seconds_total"] = round(time.time() - t_start, 2)
        pdf_path.unlink(missing_ok=True)
        return rec

    # 3. text layer or OCR
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception as e:  # noqa: BLE001
        rec["status"] = "broken"
        notes.append(f"PyMuPDF open failed after validation: {type(e).__name__}: {e}"[:200])
        rec["seconds_total"] = round(time.time() - t_start, 2)
        pdf_path.unlink(missing_ok=True)
        return rec

    n_pages = doc.page_count
    rec["pages"] = n_pages
    langs = item.get("languages") or ([item["language"]] if item.get("language") else [])
    ocr_lang = pick_ocr_lang(langs)
    rec["ocr_lang"] = ocr_lang
    t_ocr = time.time()

    if val.get("has_text_layer"):
        # extract embedded text layer for every page (no OCR needed)
        rec["method"] = "text_layer"
        page_texts = []
        failed = []
        for i in range(n_pages):
            try:
                page_texts.append(doc[i].get_text("text").strip())
            except Exception as e:  # noqa: BLE001
                page_texts.append("")
                failed.append({"page": i, "error": f"{type(e).__name__}: {e}"[:120]})
        if failed:
            notes.append(f"text layer extraction failed on {len(failed)} pages")
        rec["ocr_page_list"] = list(range(n_pages))
        rec["ocr_pages"] = n_pages
        rec["mean_conf"] = None
    else:
        rec["method"] = "tesseract"
        pages = pick_pages(n_pages, args.max_pages, args.full_max_pages)
        rec["ocr_page_list"] = pages
        rec["ocr_pages"] = len(pages)
        pages_dir.mkdir(parents=True, exist_ok=True)
        page_texts = [""] * n_pages
        render_failed = []
        img_paths: dict[int, Path] = {}
        for i in pages:
            try:
                pix = doc[i].get_pixmap(dpi=args.dpi, colorspace=pymupdf.csGRAY)
                p = pages_dir / f"page_{i:05d}.png"
                pix.save(str(p))
                img_paths[i] = p
            except Exception as e:  # noqa: BLE001
                render_failed.append({"page": i, "error": f"{type(e).__name__}: {e}"[:160]})
        if render_failed:
            notes.append(f"render failed on {len(render_failed)} sampled pages: {[x['page'] for x in render_failed]}")
        all_confs: list[float] = []
        ocr_errors = []
        omp = max(1, args.omp_threads)
        with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = {ex.submit(ocr_image, tess, p, ocr_lang, args.psm, omp): i for i, p in img_paths.items()}
            for fut in cf.as_completed(futs):
                i = futs[fut]
                try:
                    r = fut.result()
                except Exception as e:  # noqa: BLE001
                    ocr_errors.append({"page": i, "error": f"{type(e).__name__}: {e}"[:160]})
                    continue
                if r["rc"] != 0:
                    ocr_errors.append({"page": i, "error": r["error"]})
                page_texts[i] = r["text"]
                all_confs.extend(r["confs"])
        if ocr_errors:
            notes.append(f"tesseract errors on {len(ocr_errors)} pages: {[x['page'] for x in ocr_errors][:6]}")
        rec["mean_conf"] = round(sum(all_confs) / len(all_confs), 1) if all_confs else None
        rec["ocr_pages"] = len([p for p in pages if p in img_paths and page_texts[p]])
        shutil.rmtree(pages_dir, ignore_errors=True)

    rec["seconds_ocr"] = round(time.time() - t_ocr, 2)
    doc.close()

    # 4. metrics + text output
    full_text = "\f".join(page_texts)
    met = text_metrics(full_text)
    sampled_text = "\n".join(page_texts[i] for i in rec["ocr_page_list"] if i < len(page_texts))
    smet = text_metrics(sampled_text)
    n_sampled = max(1, rec["ocr_pages"])
    rec["chars"] = met["chars"]
    rec["chars_per_page"] = round(smet["chars"] / n_sampled, 1)
    rec["words"] = met["words"]
    rec["devanagari_ratio"] = smet["devanagari_ratio"]
    rec["letter_ratio"] = smet["letter_ratio"]
    rec["avg_word_len"] = smet["avg_word_len"]
    rec["pages_per_min"] = round(rec["ocr_pages"] / (rec["seconds_ocr"] / 60.0), 1) if rec["seconds_ocr"] > 0 else None
    quality = classify_ocr(rec["mean_conf"], rec["chars_per_page"], rec["devanagari_ratio"], ocr_lang, rec["letter_ratio"])
    if ocr_lang.startswith(("san", "hin")) and rec["devanagari_ratio"] < 0.05 and rec["chars_per_page"] > 50:
        notes.append("language metadata says san/hin but text is Latin script (book is likely English)")
    rec["quality"] = quality

    # baseline comparison against existing _djvu.txt for low-OCR items
    if item.get("reason") == "low_ocr" and item.get("djvu_txt"):
        base = fetch_baseline_djvu(item)
        if base:
            bpages = base["text"].split("\f")
            page_aligned = len(bpages) > 1
            if page_aligned:
                bsampled = "\n".join(bpages[i] for i in rec["ocr_page_list"] if i < len(bpages))
                bmet = text_metrics(bsampled)
                b_cpp = round(bmet["chars"] / n_sampled, 1)
            else:
                bmet = text_metrics(base["text"])
                b_cpp = round(bmet["chars"] / max(1, n_pages), 1)
            rec["baseline_djvu"] = {
                "bytes": base["bytes"],
                "pages_in_txt": len(bpages),
                "page_aligned": page_aligned,
                "form_feeds": base["text"].count("\f"),
                "chars_per_page": b_cpp,
                "letter_ratio": bmet["letter_ratio"],
                "devanagari_ratio": bmet["devanagari_ratio"],
                "avg_word_len": bmet["avg_word_len"],
            }
            rec["vs_baseline"] = {
                "chars_ratio": round(rec["chars_per_page"] / max(1.0, b_cpp), 2),
                "letter_ratio_delta": round(rec["letter_ratio"] - bmet["letter_ratio"], 3),
                "devanagari_ratio_delta": round(rec["devanagari_ratio"] - bmet["devanagari_ratio"], 3),
            }

    # status: keep broken/truncated/partial flags from validation; otherwise quality-based
    if vstatus in ("truncated", "partial"):
        rec["status"] = vstatus
        notes.append(f"salvaged {rec['ocr_pages']} readable pages from a {vstatus} PDF")
    elif quality in ("good", "fair"):
        rec["status"] = "ok"
    elif quality == "low":
        rec["status"] = "low_quality"
    else:
        rec["status"] = "empty"

    text_path = TEXT_DIR / f"{ident}.txt.gz"
    rec["text_bytes_gz"] = gzip_write_text(text_path, full_text)
    rec["text_path"] = str(text_path.relative_to(ROOT)).replace("\\", "/")
    rec["seconds_total"] = round(time.time() - t_start, 2)
    pdf_path.unlink(missing_ok=True)
    return rec


def reclassify() -> dict:
    """Recompute quality/status/notes for existing results after a classifier change."""
    results = list(read_jsonl(RESULTS_PATH))
    out = []
    for r in results:
        notes = [n for n in (r.get("notes") or []) if not n.startswith("script_mismatch")]
        val = r.get("validation") or {}
        if val and val.get("status") == "ok" and (val.get("size") or 0) < 20_000 and (val.get("pages") or 0) <= 2:
            val["status"] = "partial"
            tn = f"tiny PDF ({val.get('size')} bytes, {val.get('pages')} page(s)): likely incomplete or empty scan"
            if tn not in notes:
                notes.append(tn)
            r["validation"] = val
        quality = classify_ocr(r.get("mean_conf"), r.get("chars_per_page") or 0, r.get("devanagari_ratio") or 0, r.get("ocr_lang") or "eng", r.get("letter_ratio") or 1.0)
        r["quality"] = quality
        if (r.get("ocr_lang") or "").startswith(("san", "hin")) and (r.get("devanagari_ratio") or 0) < 0.05 and (r.get("chars_per_page") or 0) > 50:
            ln = "language metadata says san/hin but text is Latin script (book is likely English)"
            if ln not in notes:
                notes.append(ln)
        vstatus = val.get("status")
        if r.get("reason") == "broken_candidate" and quality == "empty":
            r["status"] = "broken"
            bn = "broken candidate: PDF has no extractable text (tiny/empty scan)"
            if bn not in notes:
                notes.append(bn)
        elif vstatus in ("truncated", "partial"):
            r["status"] = vstatus
        elif quality in ("good", "fair"):
            r["status"] = "ok"
        elif quality == "low":
            r["status"] = "low_quality"
        else:
            r["status"] = "empty"
        b = r.get("baseline_djvu")
        if b and b.get("pages_in_txt") == 1 and (r.get("pages") or 0) > 1:
            n_sampled = max(1, r.get("ocr_pages") or 1)
            total_chars = (b.get("chars_per_page") or 0) * n_sampled
            b_cpp = round(total_chars / max(1, r["pages"]), 1)
            b["chars_per_page"] = b_cpp
            b["page_aligned"] = False
            b["form_feeds"] = 0
            r["vs_baseline"] = {
                "chars_ratio": round((r.get("chars_per_page") or 0) / max(1.0, b_cpp), 2),
                "letter_ratio_delta": round((r.get("letter_ratio") or 0) - (b.get("letter_ratio") or 0), 3),
                "devanagari_ratio_delta": round((r.get("devanagari_ratio") or 0) - (b.get("devanagari_ratio") or 0), 3),
            }
        r["notes"] = notes
        out.append(r)
    with RESULTS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    return update_manifest()


def print_status() -> None:
    results = list(read_jsonl(RESULTS_PATH))
    print(f"processed: {len(results)}")
    for r in results:
        print(f"  {r['id'][:44]:44s} {r.get('status','?'):12s} q={r.get('quality','?'):5s} pages={r.get('pages')} ocr={r.get('ocr_pages')} conf={r.get('mean_conf')} cpp={r.get('chars_per_page')} {r.get('seconds_total')}s")
    m = update_manifest()
    print(json.dumps(m, ensure_ascii=False, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--mix", default="", help='priority:count pairs, e.g. "1:12,2:4,3:2,4:2"')
    ap.add_argument("--only", default="", help="comma-separated ids to process (ignores queue order)")
    ap.add_argument("--max-pages", type=int, default=12, help="pages to OCR per book (0 = all)")
    ap.add_argument("--full-max-pages", type=int, default=24, help="books with <= this many pages are OCR'd fully")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--psm", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4, help="parallel tesseract processes per book")
    ap.add_argument("--omp-threads", type=int, default=4, help="OMP_THREAD_LIMIT per tesseract process")
    ap.add_argument("--max-pdf-mb", type=float, default=60.0)
    ap.add_argument("--keep-pdf", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reclassify", action="store_true", help="recompute quality/status for existing results")
    args = ap.parse_args()

    if args.status:
        print_status()
        return 0
    if args.reclassify:
        print(json.dumps(reclassify(), ensure_ascii=False, indent=1))
        return 0

    tess = find_tesseract()
    if not tess:
        print("tesseract not found; run: python pipeline/ocr/setup_tesseract.py", file=sys.stderr)
        return 1
    if not TESSDATA_DIR.exists():
        print(f"warning: tessdata dir not found at {TESSDATA_DIR}", file=sys.stderr)

    queue = list(read_jsonl(QUEUE_PATH))
    if not queue:
        print("queue is empty; run: python pipeline/ocr/build_queue.py", file=sys.stderr)
        return 1
    done = {r["id"] for r in read_jsonl(RESULTS_PATH)}
    by_id = {q["id"]: q for q in queue}

    selected: list[dict] = []
    if args.only:
        for i in [x.strip() for x in args.only.split(",") if x.strip()]:
            if i in by_id and i not in done:
                selected.append(by_id[i])
            elif i not in by_id:
                print(f"not in queue: {i}", file=sys.stderr)
    elif args.mix:
        for pair in args.mix.split(","):
            if ":" not in pair:
                continue
            p, c = pair.split(":", 1)
            p, c = int(p), int(c)
            pool = [q for q in queue if q.get("priority") == p and q["id"] not in done and q["id"] not in {s["id"] for s in selected}]
            pool = [q for q in pool if (q.get("pdf_size") or 0) <= args.max_pdf_mb * 1024 * 1024]
            selected.extend(pool[:c])
    else:
        for q in queue:
            if q["id"] in done:
                continue
            if (q.get("pdf_size") or 0) > args.max_pdf_mb * 1024 * 1024:
                continue
            selected.append(q)
            if len(selected) >= args.limit:
                break
    selected = selected[: args.limit] if not args.only else selected

    log(f"pilot start: {len(selected)} items selected (limit={args.limit}, mix={args.mix or '-'}, max_pages={args.max_pages}, dpi={args.dpi})", "pilot.log")
    for n, item in enumerate(selected, 1):
        log(f"[{n}/{len(selected)}] {item['id']} | {item.get('reason')} | {item.get('language')} | {human_bytes(item.get('pdf_size') or 0)} | {str(item.get('title'))[:70]}", "pilot.log")
        try:
            rec = process_item(item, args, tess)
        except Exception as e:  # noqa: BLE001
            import traceback
            rec = {
                "id": item["id"], "source": "internet_archive", "source_item_id": item["id"],
                "source_url": item.get("source_url"), "title": item.get("title"),
                "reason": item.get("reason"), "priority": item.get("priority"),
                "processed_at": now_iso(), "status": "ocr_failed", "quality": "none",
                "pages": None, "ocr_pages": 0, "notes": [f"{type(e).__name__}: {e}"[:300]],
                "traceback": traceback.format_exc()[-1200:],
            }
        append_jsonl(RESULTS_PATH, rec)
        log(
            f"  -> status={rec.get('status')} quality={rec.get('quality')} pages={rec.get('pages')} "
            f"ocr_pages={rec.get('ocr_pages')} conf={rec.get('mean_conf')} cpp={rec.get('chars_per_page')} "
            f"dev={rec.get('devanagari_ratio')} {rec.get('seconds_total')}s",
            "pilot.log",
        )
        if not args.keep_pdf:
            (TMP_DIR / f"{safe_name(item['id'])}.pdf").unlink(missing_ok=True)
        update_manifest()

    m = update_manifest()
    log(f"pilot done: processed={m['processed']} status={m['by_status']} quality={m['by_quality']} ocr_dir={human_bytes(m['bytes']['ocr_dir'])}", "pilot.log")
    print(json.dumps(m, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
