#!/usr/bin/env python3
"""Harvest Sanskrit Documents (sanskritdocuments.org) from the offline GitHub dump.

Source mirror : https://github.com/lalitaalaalitah/sanskrit-documents-dump
                (shallow clone of the sanskritdocuments.org site, snapshot 2024-01-12)
Live site     : https://sanskritdocuments.org/

One item per document page (HTML files carrying the site's `id="content"` body).
Text is the Devanagari document body (plain text, gzip). PDF links (Devanagari PDF +
supplementary scans/translations) are recorded in download_url / metadata.pdf_links;
PDFs themselves are never downloaded.

Output (Source raw contract):
  catalog/raw/sanskritdocuments/items.jsonl
  catalog/raw/sanskritdocuments/text/<id>.txt.gz
  catalog/raw/sanskritdocuments/state.json      (resume state)
  catalog/raw/sanskritdocuments/manifest.json
  catalog/raw/sanskritdocuments/README.md

Usage:
  python pipeline/sources/sanskritdocuments/harvest.py
  python pipeline/sources/sanskritdocuments/harvest.py --dump-dir C:/path/to/sanskritdocuments.org
  python pipeline/sources/sanskritdocuments/harvest.py --limit 20      # smoke test
  python pipeline/sources/sanskritdocuments/harvest.py --force         # rebuild from scratch
  python pipeline/sources/sanskritdocuments/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import html as htmlmod
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SOURCE = "sanskritdocuments"
BASE_URL = "https://sanskritdocuments.org"
DUMP_REPO = "https://github.com/lalitaalaalitah/sanskrit-documents-dump"
DEFAULT_DUMP_DIR = os.environ.get("SD_DUMP_DIR", r"C:\Users\dhruv\.capy\work\sd-dump\sanskritdocuments.org")
RAW_DIR = Path(__file__).resolve().parents[3] / "catalog" / "raw" / SOURCE
ITEMS_PATH = RAW_DIR / "items.jsonl"
TEXT_DIR = RAW_DIR / "text"
STATE_PATH = RAW_DIR / "state.json"
MANIFEST_PATH = RAW_DIR / "manifest.json"
README_PATH = RAW_DIR / "README.md"
LOG_PATH = Path(__file__).resolve().parent / "harvest.log"

# Top-level dump directories that hold documents. `hindi/` holds a few Hindi text
# pages (aarti/bhajan collections) in a different template; tool pages are skipped.
DOC_DIRS = ("doc_", "hindi")
HINDI_SKIP = {"dictionary.html", "hunspell.html", "index.html"}

LANG_MAP = {
    "sanskrit": "sa", "hindi": "hi", "english": "en", "marathi": "mr", "gujarati": "gu",
    "telugu": "te", "tamil": "ta", "bengali": "bn", "kannada": "kn", "malayalam": "ml",
    "odia": "or", "oriya": "or", "punjabi": "pa", "assamese": "as", "konkani": "kok",
    "nepali": "ne",
}

SITE_TERMS = (
    "This text is prepared by volunteers and is to be used for personal study and research. "
    "The file is not to be copied or reposted for promotion of any website or individuals or "
    "for commercial purpose without permission. Please help to maintain respect for volunteer spirit."
)
LICENSE = "volunteer-prepared e-text: free for personal study and research; no commercial reposting without permission (sanskritdocuments.org)"

DOCINFO_RE = re.compile(r'<pre[^>]*class="inf"[^>]*>(.*?)</pre>', re.S | re.I)
CONTENT_PRE_RE = re.compile(r'<pre[^>]*id="content"[^>]*>(.*?)</pre>', re.S | re.I)
CONTENT_DIV_RE = re.compile(r'<div[^>]*id="content"[^>]*>(.*?)</div>\s*<div[^>]*id="(?:menu|footer|extra)"', re.S | re.I)
TITLE_META_RE = re.compile(r'<title[^>]*itemprop="name"[^>]*>(.*?)</title>', re.S | re.I)
ALT_NAME_RE = re.compile(r'<meta[^>]*itemprop="alternateName"[^>]*content="([^"]*)"', re.S | re.I)
DESC_RE = re.compile(r'<meta[^>]*itemprop="description"[^>]*content="([^"]*)"', re.S | re.I)
KEYWORDS_RE = re.compile(r'<meta[^>]*name="keywords"[^>]*content="([^"]*)"', re.S | re.I)
BREADCRUMB_RE = re.compile(r'<div[^>]*id="breadcrumb"[^>]*>(.*?)</div>', re.S | re.I)
PDF_LINK_RE = re.compile(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', re.S | re.I)
H2_RE = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")
BR_RE = re.compile(r"<br\s*/?>", re.I)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def clean_inline(s: str) -> str:
    s = htmlmod.unescape(s or "")
    s = s.replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def html_to_text(fragment: str) -> str:
    s = BR_RE.sub("\n", fragment or "")
    s = re.sub(r"</(?:p|div|h[1-6]|tr|li)>", "\n", s, flags=re.I)
    s = TAG_RE.sub("", s)
    s = htmlmod.unescape(s)
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    lines = [ln.rstrip() for ln in s.split("\n")]
    out: list[str] = []
    blank = 0
    for ln in lines:
        if ln.strip():
            blank = 0
            out.append(ln)
        else:
            blank += 1
            if blank <= 2:
                out.append("")
    return "\n".join(out).strip()


def parse_docinfo(block: str) -> dict:
    info: dict[str, str] = {}
    for line in (block or "").splitlines():
        m = re.match(r"\s*%\s*([^:]+?)\s*:\s*(.*)\s*$", line)
        if m:
            info[m.group(1).strip()] = m.group(2).strip()
    return info


def norm_lang(raw: str | None) -> str | None:
    if not raw:
        return None
    codes = []
    for part in re.split(r"[,/]", raw):
        p = part.strip().lower()
        if not p:
            continue
        code = LANG_MAP.get(p, p if len(p) <= 3 else None)
        if code and code not in codes:
            codes.append(code)
    return ",".join(codes) if codes else None


def dump_git_info(dump_dir: Path) -> dict:
    info = {"repo": DUMP_REPO, "path": str(dump_dir)}
    try:
        r = subprocess.run(["git", "-C", str(dump_dir), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            info["commit"] = r.stdout.strip()
        r = subprocess.run(["git", "-C", str(dump_dir), "log", "-1", "--format=%cI"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            info["commit_date"] = r.stdout.strip()
    except Exception as e:  # noqa: BLE001
        info["git_error"] = str(e)
    return info


def discover_docs(dump_dir: Path) -> list[tuple[str, Path]]:
    """Return sorted (relpath, path) for every document HTML page in the dump."""
    found: list[tuple[str, Path]] = []
    for d in sorted(os.listdir(dump_dir)):
        if not os.path.isdir(dump_dir / d):
            continue
        if not any(d.startswith(p) for p in DOC_DIRS):
            continue
        for f in sorted(os.listdir(dump_dir / d)):
            if not f.lower().endswith((".html", ".htm")):
                continue
            if d == "hindi" and f.lower() in HINDI_SKIP:
                continue
            p = dump_dir / d / f
            try:
                s = p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if 'id="content"' not in s:
                continue
            found.append((f"{d}/{f}", p))
    return found


def parse_doc(relpath: str, path: Path, dump_info: dict) -> tuple[dict, str]:
    s = path.read_text(encoding="utf-8", errors="replace")
    rel_noext = relpath.rsplit(".", 1)[0]
    doc_id = rel_noext.replace("/", "__")
    source_url = f"{BASE_URL}/{relpath}"

    info = parse_docinfo(DOCINFO_RE.search(s).group(1)) if DOCINFO_RE.search(s) else {}

    # content
    m = CONTENT_PRE_RE.search(s)
    if m:
        content_html = m.group(1)
    else:
        m = CONTENT_DIV_RE.search(s)
        content_html = m.group(1) if m else ""
    text = html_to_text(content_html)

    # titles
    alt = ALT_NAME_RE.search(s)
    title_sa = clean_inline(alt.group(1)) if alt else None
    if not title_sa:
        h2 = H2_RE.search(content_html)
        if h2:
            title_sa = clean_inline(TAG_RE.sub("", h2.group(1))) or None
    title_meta = clean_inline(TITLE_META_RE.search(s).group(1)) if TITLE_META_RE.search(s) else None
    engtitle = info.get("engtitle") or None
    text_title = info.get("Text title") or None
    itxtitle = info.get("itxtitle") or None
    title = engtitle or text_title or title_meta or title_sa or rel_noext

    # breadcrumb category
    cat = None
    bm = BREADCRUMB_RE.search(s)
    if bm:
        cm = re.search(r'href="/sanskrit/([^/"]+)/?"[^>]*>(.*?)</a>', bm.group(1), re.S | re.I)
        if cm:
            cat = clean_inline(TAG_RE.sub("", cm.group(2))) or cm.group(1)

    # pdf links
    pdf_links = []
    for href, label in PDF_LINK_RE.findall(s):
        href = htmlmod.unescape(href).strip()
        if href.startswith("//"):
            url = "https:" + href
        elif href.startswith("http"):
            url = href
        elif href.startswith("/"):
            url = BASE_URL + href
        else:
            url = f"{BASE_URL}/{os.path.dirname(relpath)}/{href}"
        pdf_links.append({"url": url, "label": clean_inline(TAG_RE.sub("", label))})
    primary_pdf = None
    for pl in pdf_links:
        if "devanagari" in pl["label"].lower():
            primary_pdf = pl["url"]
            break
    if not primary_pdf and pdf_links:
        primary_pdf = pdf_links[0]["url"]

    desc = clean_inline(DESC_RE.search(s).group(1)) if DESC_RE.search(s) else None
    keywords = clean_inline(KEYWORDS_RE.search(s).group(1)) if KEYWORDS_RE.search(s) else None

    lang_raw = info.get("Language")
    language = norm_lang(lang_raw) or "sa"
    author = info.get("Author") or None
    translator = info.get("Translated by") or info.get("Translator") or None
    commentator = info.get("Commentator") or info.get("Commentary by") or None
    editor = info.get("Editor") or None

    quality = "ok"
    notes = None
    if len(text) < 20:
        quality = "empty"
        notes = f"content body extracted {len(text)} chars"
    elif len(text) < 100:
        quality = "partial"
        notes = f"short content body ({len(text)} chars)"

    text_bytes = text.encode("utf-8")
    item = {
        "source": SOURCE,
        "source_item_id": f"sd:{rel_noext}",
        "source_url": source_url,
        "download_url": primary_pdf or source_url,
        "text_path": f"text/{doc_id}.txt.gz",
        "title": title,
        "title_sa": title_sa,
        "title_translit": itxtitle,
        "title_en": engtitle,
        "author": author,
        "commentator": commentator,
        "translator": translator,
        "editor": editor,
        "publisher": "sanskritdocuments.org",
        "year": None,
        "language": language,
        "script": "Devanagari",
        "pages": None,
        "license": LICENSE,
        "rights": SITE_TERMS,
        "quality": quality,
        "quality_notes": notes,
        "metadata": {
            "raw": {
                "docinfo": info,
                "title_meta": title_meta,
                "alternate_name": title_sa,
                "description": desc,
                "keywords": keywords,
                "breadcrumb_category": cat,
                "pdf_links": pdf_links,
                "dump": dump_info,
                "dump_file": relpath,
            },
            "category": (info.get("Category") or cat or "").split(",")[0].strip() or None,
            "categories": [c.strip() for c in (info.get("Category") or "").split(",") if c.strip()],
            "subdeity": info.get("SubDeity"),
            "texttype": info.get("Texttype"),
            "subcategory": info.get("Subcategory"),
            "source_note": info.get("Source"),
            "permission": info.get("Acknowledge-Permission"),
            "transliterated_by": info.get("Transliterated by"),
            "proofread_by": info.get("Proofread by"),
            "latest_update": info.get("Latest update"),
            "description_comments": info.get("Description-comments") or info.get("Description/comments"),
            "indexextra": info.get("Indexextra"),
            "language_raw": lang_raw,
            "text_sha256": hashlib.sha256(text_bytes).hexdigest(),
            "text_chars": len(text),
            "text_bytes": len(text_bytes),
            "harvested_at": now_iso(),
        },
    }
    return item, text


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as gz:
            gz.write(text.encode("utf-8"))
    os.replace(tmp, path)


def load_state(state_path: Path) -> dict:
    if state_path.exists():
        try:
            return json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"processed": {}, "started_at": now_iso()}


def save_state(state: dict, state_path: Path) -> None:
    tmp = state_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, state_path)


def write_readme(readme_path: Path, count: int, bytes_total: int, text_bytes: int, dump_info: dict, by_lang: dict, by_cat: dict) -> None:
    top_cats = ", ".join(f"{k} ({v})" for k, v in list(by_cat.items())[:25])
    md = f"""# Sanskrit Documents — raw harvest

**Source:** [sanskritdocuments.org](https://sanskritdocuments.org/) — volunteer-run collection of
Sanskrit stotras, upanishads, veda excerpts, kavya, shastra and other texts in Devanagari
(plus transliteration and other scripts on the live site).

**How harvested:** from the offline GitHub mirror
[`lalitaalaalitah/sanskrit-documents-dump`]({DUMP_REPO}) (shallow clone, commit
`{dump_info.get('commit', 'unknown')}`, commit date `{dump_info.get('commit_date', 'unknown')}`),
which mirrors the site as of January 2024. Every HTML page carrying the site's `id="content"`
body under `doc_*` (and the Hindi text pages under `hindi/`) is one item. The document body
(Devanagari) is extracted to plain text and gzipped; the site's `docinfo` block, breadcrumb
category, keywords and all PDF links are kept in `metadata.raw`. PDFs are **not** downloaded —
`download_url` points at the Devanagari PDF on sanskritdocuments.org (or the first PDF link).

**Count:** {count:,} documents · **text (gzip):** {text_bytes / 1e6:.1f} MB · **total dir:** {bytes_total / 1e6:.1f} MB

**Languages (ISO):** {", ".join(f"{k}: {v}" for k, v in by_lang.items())}

**Top categories (site `Category` field, first value):** {top_cats}

**License / rights:** volunteer-prepared e-texts. The site states: *"{SITE_TERMS}"*
Each item carries this in `rights`; `license` is a short summary. Some documents add an
`Acknowledge-Permission` note (kept in `metadata.permission`).

**Item fields:** `source` = `sanskritdocuments`, `source_item_id` = `sd:<path-without-extension>`,
`source_url` = live HTML page, `download_url` = Devanagari PDF (or first PDF / HTML page),
`text_path` = `text/<id>.txt.gz` (plain Devanagari text), `title` = English/ITRANS title
(`engtitle`), `title_sa` = Devanagari title, `title_translit` = site `itxtitle` (ITRANS),
`author` = site `Author`, `translator` = `Translated by`, `language` = ISO code(s),
`script` = `Devanagari`, `metadata.raw` = docinfo + PDF links + dump provenance.

**Run:**
```
python pipeline/sources/sanskritdocuments/harvest.py --dump-dir <path-to-sanskritdocuments.org>
```
Resumable (`state.json`); `--force` rebuilds; `--status` prints counts. Log: `harvest.log`.

**Gaps:** snapshot is the 2024-01-12 dump, not the live 2026 site (newer additions are not
included). PDFs are linked, not stored. A handful of documents have no PDF link or an empty
body (flagged `quality`). Some `Author` values are ITRANS handles rather than normalised names.
"""
    readme_path.write_text(md, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump-dir", default=DEFAULT_DUMP_DIR)
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parents[3] / "catalog" / "raw" / SOURCE))
    ap.add_argument("--limit", type=int, default=0, help="process at most N new docs (smoke test)")
    ap.add_argument("--force", action="store_true", help="ignore state and rebuild")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    raw_dir = Path(args.out_dir)
    items_path = raw_dir / "items.jsonl"
    text_dir = raw_dir / "text"
    state_path = raw_dir / "state.json"
    manifest_path = raw_dir / "manifest.json"
    readme_path = raw_dir / "README.md"

    dump_dir = Path(args.dump_dir)
    if not dump_dir.is_dir():
        log(f"ERROR: dump dir not found: {dump_dir}")
        return 2

    raw_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)

    if args.status:
        st = load_state(state_path)
        n_items = sum(1 for _ in items_path.open(encoding="utf-8")) if items_path.exists() else 0
        n_text = len(list(text_dir.glob("*.txt.gz")))
        log(f"status: state processed={len(st.get('processed', {}))} items.jsonl={n_items} text files={n_text}")
        return 0

    if args.force:
        for p in (items_path, state_path, manifest_path):
            if p.exists():
                p.unlink()
        for p in text_dir.glob("*.txt.gz"):
            p.unlink()

    state = load_state(state_path)
    processed: dict = state.setdefault("processed", {})
    dump_info = dump_git_info(dump_dir)
    state["dump"] = dump_info

    docs = discover_docs(dump_dir)
    log(f"discovered {len(docs)} document pages in {dump_dir} (commit {dump_info.get('commit', '?')[:12]})")

    # deterministic, collision-free text ids
    used_ids: dict[str, str] = {}
    plan: list[tuple[str, Path, str]] = []
    for relpath, path in docs:
        rel_noext = relpath.rsplit(".", 1)[0]
        doc_id = rel_noext.replace("/", "__")
        if doc_id.lower() in used_ids and used_ids[doc_id.lower()] != rel_noext:
            doc_id = doc_id + "__" + hashlib.sha1(rel_noext.encode()).hexdigest()[:8]
        used_ids[doc_id.lower()] = rel_noext
        plan.append((relpath, path, doc_id))

    t0 = time.time()
    done = 0
    errors = 0
    new = 0
    with items_path.open("a", encoding="utf-8", newline="\n") as items_f:
        for relpath, path, doc_id in plan:
            sid = f"sd:{relpath.rsplit('.', 1)[0]}"
            if sid in processed and (text_dir / f"{doc_id}.txt.gz").exists():
                continue
            if args.limit and new >= args.limit:
                break
            try:
                item, text = parse_doc(relpath, path, dump_info)
                item["text_path"] = f"text/{doc_id}.txt.gz"
                write_text(text_dir / f"{doc_id}.txt.gz", text)
                items_f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
                items_f.flush()
                processed[sid] = {
                    "text_path": item["text_path"],
                    "sha256": item["metadata"]["text_sha256"],
                    "chars": item["metadata"]["text_chars"],
                    "quality": item["quality"],
                }
                new += 1
                done += 1
                if new % 100 == 0:
                    save_state(state, state_path)
                    log(f"processed {new} new docs ({len(processed)}/{len(plan)} total) in {time.time() - t0:.0f}s")
            except Exception as e:  # noqa: BLE001
                errors += 1
                log(f"ERROR {relpath}: {e}")
    save_state(state, state_path)

    # manifest + README from the full items.jsonl
    count = 0
    text_bytes = 0
    by_lang: Counter = Counter()
    by_cat: Counter = Counter()
    qualities: Counter = Counter()
    if items_path.exists():
        for line in items_path.open(encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                it = json.loads(line)
            except Exception:
                continue
            count += 1
            text_bytes += int((it.get("metadata") or {}).get("text_bytes") or 0)
            for l in str(it.get("language") or "unknown").split(","):
                by_lang[l] += 1
            by_cat[str((it.get("metadata") or {}).get("category") or "unknown")] += 1
            qualities[str(it.get("quality") or "unknown")] += 1
    dir_bytes = sum(p.stat().st_size for p in raw_dir.rglob("*") if p.is_file())
    manifest = {
        "source": SOURCE,
        "generated_at": now_iso(),
        "count": count,
        "bytes": dir_bytes,
        "text_bytes_uncompressed": text_bytes,
        "notes": "Sanskrit Documents (sanskritdocuments.org) from GitHub dump lalitaalaalitah/sanskrit-documents-dump; one item per document HTML page; Devanagari body text gzipped; PDF links recorded, PDFs not downloaded.",
        "dump": dump_info,
        "languages": dict(by_lang.most_common()),
        "categories": dict(by_cat.most_common()),
        "quality": dict(qualities),
        "errors_this_run": errors,
        "harvested_this_run": new,
    }
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, manifest_path)
    write_readme(readme_path, count, dir_bytes, text_bytes, dump_info, dict(by_lang.most_common()), dict(by_cat.most_common()))
    log(f"done: {count} items, {text_bytes / 1e6:.1f} MB text (uncompressed), {dir_bytes / 1e6:.1f} MB dir, {errors} errors, {new} new in {time.time() - t0:.0f}s")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
