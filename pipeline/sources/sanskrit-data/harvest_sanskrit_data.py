#!/usr/bin/env python3
"""Harvest e-text repositories of the sanskrit GitHub org into catalog/raw/sanskrit-data/.

Repositories handled (shallow clones under ~/.capy/work/gk-sources/sanskrit-data/):
  ebhAratI-sampat     2173 markdown books with YAML/TOML frontmatter (title, author,
                      publisher, year, pages, editor, source_url) — the restored dump
                      of sanskrit/raw_etexts. One item per book.
  raw_etexts_english  English translations / studies / OCR texts (txt, md, html).
                      One item per file.
  ashtadhyayi         Ashtadhyayi of Panini per-sutra collections (vAsu-summary,
                      padachcheda, topic, adhikara, full_sutra, anuvritti, satishabodha,
                      archive) + data tables. One item per collection.
  data                Versioned Sanskrit linguistic data (monier-williams,
                      sanskrit-heritage-site, learnsanskrit.org, ashtadhyayi.com CSVs).
                      One item per CSV dataset.
  texts               TEI text (meghaduta). One item per text.
  raw_etexts          Umbrella repo of submodules; its own catalogs/*.csv and mixed/
                      files are harvested as collection items.
  people              Markdown writings (i_narasimhaachaarya). One collection item.

Output (Source raw contract):
  catalog/raw/sanskrit-data/items.jsonl
  catalog/raw/sanskrit-data/text/<id>.txt.gz
  catalog/raw/sanskrit-data/manifest.json
  catalog/raw/sanskrit-data/README.md

Resumable: clones are reused; per-item parse results cached in
~/.capy/work/gk-sources/sanskrit_data_cache.json. `--refresh` re-parses.

Usage
-----
    python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py
    python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --repos data,texts
    python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --status
    python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --write
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "catalog" / "raw" / "sanskrit-data"
SCRATCH = Path.home() / ".capy" / "work" / "gk-sources" / "sanskrit-data"
CACHE_PATH = Path.home() / ".capy" / "work" / "gk-sources" / "sanskrit_data_cache.json"
UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; sanskrit org harvest)"
NS = "{http://www.tei-c.org/ns/1.0}"

REPOS = {
    "ebharati": ("sanskrit/ebhAratI-sampat", "master"),
    "raw_etexts_english": ("sanskrit/raw_etexts_english", "master"),
    "ashtadhyayi": ("sanskrit/ashtadhyayi", "master"),
    "data": ("sanskrit/data", "main"),
    "texts": ("sanskrit/texts", "master"),
    "raw_etexts": ("sanskrit/raw_etexts", "master"),
    "people": ("sanskrit/people", "master"),
}
REPO_ORDER = ["ebharati", "raw_etexts_english", "ashtadhyayi", "data", "texts", "raw_etexts", "people"]

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def clean_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def normalize_text(s: str) -> str:
    s = (s or "").replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    out: list[str] = []
    blank = 0
    for ln in lines:
        if ln == "":
            blank += 1
            if blank <= 1:
                out.append("")
        else:
            blank = 0
            out.append(ln)
    return "\n".join(out).strip() + "\n"


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def gzip_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=9) as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)


def decode_bytes(raw: bytes) -> str:
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        s = raw.decode("utf-8", errors="replace")
        if s.count("\ufffd") > max(20, len(s) * 0.02):
            s = raw.decode("cp1252", errors="replace")
    return s.replace("\r\n", "\n").replace("\r", "\n")


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style|head|noscript)[^>]*>.*?</\1>", "", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|tr|li|h[1-6]|table|pre|blockquote)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)


def infer_script(text: str) -> str:
    deva = len(re.findall(r"[\u0900-\u097f]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return "Deva" if deva > lat else "Latn"


def infer_language(text: str, default: str | None = None) -> str | None:
    deva = len(re.findall(r"[\u0900-\u097f]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    if deva > lat and deva > 20:
        return "sa"
    if lat > 20:
        return "en"
    return default


def make_id(repo: str, key: str, used: set[str]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")
    base = f"{repo}__{slug}"[:88].strip("-")
    if not slug or len(f"{repo}__{slug}") > 88 or base in used:
        h = hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]
        base = f"{base[:80].strip('-')}-{h}"
    used.add(base)
    return base


def git_commit(repo_dir: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def ensure_clone(repo: str) -> Path | None:
    slug, branch = REPOS[repo]
    dest = SCRATCH / repo
    if (dest / ".git").exists():
        return dest
    if dest.exists() and any(dest.iterdir()):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://github.com/{slug}.git"
    print(f"[clone] {url} -> {dest}", flush=True)
    try:
        subprocess.run(["git", "clone", "--depth", "1", "--branch", branch, url, str(dest)], check=True, timeout=1800)
    except Exception as e:  # noqa: BLE001
        print(f"[clone] WARN {repo}: {e}", flush=True)
        return dest if dest.exists() else None
    return dest


def base_item(repo: str, item_id: str, key: str, title: str, text: str, raw_bytes: int, sha: str, extra_meta: dict | None = None) -> dict:
    slug, branch = REPOS[repo]
    meta = {
        "id": item_id,
        "repo": f"sanskrit/{slug.split('/')[1]}",
        "repo_path": key,
        "source_sha256": sha,
        "source_bytes": raw_bytes,
        "text_chars": len(text),
        "text_lines": text.count("\n"),
        "quality": "ok" if len(text) > 50 else "empty",
    }
    if extra_meta:
        meta.update(extra_meta)
    return {
        "source": "sanskrit-data",
        "source_item_id": f"sanskrit-data:{item_id}",
        "source_url": f"https://github.com/{slug}/blob/{branch}/{key}",
        "download_url": f"https://raw.githubusercontent.com/{slug}/{branch}/{key}",
        "text_path": f"text/{item_id}.txt.gz",
        "title": title,
        "title_sa": None,
        "author": None,
        "commentator": None,
        "translator": None,
        "editor": None,
        "publisher": None,
        "year": None,
        "language": None,
        "script": None,
        "pages": None,
        "license": None,
        "rights": None,
        "metadata": meta,
        "_text": text,
    }


# ---------------------------------------------------------------------------
# per-repo harvesters
# ---------------------------------------------------------------------------

def harvest_raw_etexts_english(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    skip_names = {"README.md", ".gitignore", ".gitmodules"}
    for p in sorted(repo_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(repo_dir).as_posix()
        parts = rel.split("/")
        if parts[0] in (".git", ".github") or p.name in skip_names:
            continue
        ext = p.suffix.lower()
        if ext not in (".txt", ".md", ".html", ".htm"):
            continue
        raw = p.read_bytes()
        s = decode_bytes(raw)
        if ext in (".html", ".htm"):
            s = strip_html(s)
        text = normalize_text(s)
        stem = p.name
        for suf in (".pdf.txt", "_djvu.txt", "_ocr.txt", "_proofreading_.txt", ".txt", ".md", ".html", ".htm"):
            if stem.lower().endswith(suf):
                stem = stem[: -len(suf)]
                break
        title = clean_ws(re.sub(r"[_]+", " ", stem))
        author = parts[1] if len(parts) >= 3 and parts[1].lower() not in ("raw", "misc", "books", "texts") else None
        item_id = make_id("raw_etexts_english", rel, used)
        it = base_item("raw_etexts_english", item_id, rel, title, text, len(raw), sha256(raw), {
            "category": parts[0],
            "original_filename": p.name,
            "format": ext.lstrip("."),
        })
        it["author"] = author
        it["language"] = infer_language(text)
        it["script"] = infer_script(text)
        it["rights"] = "sanskrit/raw_etexts_english (GitHub) — no licence stated in repository"
        items.append(it)
    return items


def harvest_ashtadhyayi(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    skip_dirs = {".git", ".github", "ashtadhyayi_com_transforms"}
    dirs = sorted([d for d in repo_dir.iterdir() if d.is_dir() and d.name not in skip_dirs], key=lambda d: d.name)
    for d in dirs:
        files = sorted([p for p in d.rglob("*") if p.is_file()], key=lambda p: p.as_posix())
        if not files:
            continue
        chunks = []
        total_bytes = 0
        for p in files:
            raw = p.read_bytes()
            total_bytes += len(raw)
            rel = p.relative_to(repo_dir).as_posix()
            chunks.append(f"### {rel}\n{normalize_text(decode_bytes(raw))}")
        text = normalize_text("\n".join(chunks))
        item_id = make_id("ashtadhyayi", d.name, used)
        title = f"Aṣṭādhyāyī of Pāṇini — {d.name} collection"
        it = base_item("ashtadhyayi", item_id, d.name, title, text, total_bytes, sha256(text.encode("utf-8")), {
            "collection": d.name,
            "file_count": len(files),
            "sample_files": [p.relative_to(repo_dir).as_posix() for p in files[:10]],
        })
        it["language"] = "sa"
        it["script"] = infer_script(text)
        it["rights"] = "sanskrit/ashtadhyayi (GitHub) — no licence stated in repository"
        items.append(it)
    return items


def harvest_data(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    for d in sorted([x for x in repo_dir.iterdir() if x.is_dir() and x.name not in (".git", ".github", "bin", "all-data")], key=lambda x: x.name):
        lic = None
        lic_file = d / "LICENSE"
        if lic_file.exists():
            lic_text = decode_bytes(lic_file.read_bytes())
            low = lic_text.lower()
            if "public domain" in low:
                lic = "Public Domain (CC0 1.0)" if "zero" in low else "Public Domain"
            elif "lesser general public license" in low:
                lic = "LGPL-LR (Lesser General Public License For Linguistic Resources)"
            elif "availability" in low:
                lic = "Monier-Williams — see LICENSE (availability in MWHeader.xml)"
            else:
                first = lic_text.strip().split("\n")[0].strip()
                lic = first[:200] if first else None
        for p in sorted(d.glob("*.csv")):
            raw = p.read_bytes()
            text = normalize_text(decode_bytes(raw))
            item_id = make_id("data", f"{d.name}-{p.stem}", used)
            title = f"Sanskrit linguistic data — {d.name}/{p.name}"
            it = base_item("data", item_id, p.relative_to(repo_dir).as_posix(), title, text, len(raw), sha256(raw), {
                "dataset": d.name,
                "rows": max(0, text.count("\n") - 1),
                "format": "csv",
            })
            it["language"] = "sa"
            it["script"] = "Latn"
            it["license"] = lic
            it["rights"] = "See LICENSE in the dataset folder of sanskrit/data"
            items.append(it)
    return items


def tei_text(el: ET.Element) -> str:
    out: list[str] = []

    def walk(e: ET.Element) -> None:
        tag = e.tag.split("}")[-1]
        if tag in ("lb", "pb"):
            out.append("\n")
        elif tag in ("l", "p", "head", "lg", "div", "ab", "trailer", "sp", "speaker"):
            out.append("\n")
            if e.text:
                out.append(e.text)
            for c in e:
                walk(c)
            out.append("\n")
        else:
            if e.text:
                out.append(e.text)
            for c in e:
                walk(c)
        if e.tail:
            out.append(e.tail)

    walk(el)
    return normalize_text("".join(out))


def harvest_texts(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    for p in sorted(repo_dir.rglob("*.xml")):
        if ".git" in p.parts:
            continue
        rel = p.relative_to(repo_dir).as_posix()
        raw = p.read_bytes()
        try:
            root = ET.fromstring(raw)
        except Exception:  # noqa: BLE001
            continue
        ns = root.tag.split("}")[0] + "}" if root.tag.startswith("{") else ""
        hdr = root.find(ns + "teiHeader")
        title = author = None
        if hdr is not None:
            ts = hdr.find(ns + "fileDesc/" + ns + "titleStmt")
            if ts is not None:
                t_el = ts.find(ns + "title")
                a_el = ts.find(ns + "author")
                title = clean_ws("".join(t_el.itertext())) if t_el is not None else None
                author = clean_ws("".join(a_el.itertext())) if a_el is not None else None
        body = root.find(ns + "text/" + ns + "body")
        text = tei_text(body) if body is not None else ""
        key = rel.rsplit("/", 1)[0] if "/" in rel else p.stem
        item_id = make_id("texts", key, used)
        it = base_item("texts", item_id, rel, title or key, text, len(raw), sha256(raw), {"format": "tei-xml"})
        it["author"] = author
        it["language"] = "sa"
        it["script"] = "Latn"
        it["rights"] = "sanskrit/texts (GitHub) — no licence stated in repository"
        items.append(it)
    return items


def harvest_raw_etexts(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    # catalogs
    cat_dir = repo_dir / "catalogs"
    if cat_dir.exists():
        files = sorted([p for p in cat_dir.glob("*.csv")])
        if files:
            chunks = []
            total = 0
            for p in files:
                raw = p.read_bytes()
                total += len(raw)
                chunks.append(f"### {p.name}\n{normalize_text(decode_bytes(raw))}")
            text = normalize_text("\n".join(chunks))
            item_id = make_id("raw_etexts", "catalogs", used)
            it = base_item("raw_etexts", item_id, "catalogs", "sanskrit/raw_etexts catalogs (PanditProject colophons, manuscripts, persons, works)", text, total, sha256(text.encode("utf-8")), {
                "file_count": len(files), "files": [p.name for p in files],
            })
            it["language"] = "en"
            it["script"] = "Latn"
            it["rights"] = "sanskrit/raw_etexts (GitHub) — no licence stated in repository"
            items.append(it)
    # mixed non-submodule files
    mixed = repo_dir / "mixed"
    if mixed.exists():
        files = sorted([p for p in mixed.iterdir() if p.is_file()])
        if files:
            chunks = []
            total = 0
            for p in files:
                raw = p.read_bytes()
                total += len(raw)
                chunks.append(f"### {p.name}\n{normalize_text(decode_bytes(raw))}")
            text = normalize_text("\n".join(chunks))
            item_id = make_id("raw_etexts", "mixed", used)
            it = base_item("raw_etexts", item_id, "mixed", "sanskrit/raw_etexts mixed files", text, total, sha256(text.encode("utf-8")), {
                "file_count": len(files), "files": [p.name for p in files],
            })
            it["language"] = infer_language(text)
            it["script"] = infer_script(text)
            it["rights"] = "sanskrit/raw_etexts (GitHub) — no licence stated in repository"
            items.append(it)
    return items


def harvest_people(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    d = repo_dir / "i_narasimhaachaarya"
    if not d.exists():
        return items
    files = sorted([p for p in d.rglob("*.md") if p.is_file()], key=lambda p: p.as_posix())
    chunks = []
    total = 0
    for p in files:
        raw = p.read_bytes()
        total += len(raw)
        chunks.append(f"### {p.relative_to(repo_dir).as_posix()}\n{normalize_text(decode_bytes(raw))}")
    text = normalize_text("\n".join(chunks))
    item_id = make_id("people", "narasimhaachaarya", used)
    it = base_item("people", item_id, "i_narasimhaachaarya", "Narasiṃhācārya writings (sanskrit/people)", text, total, sha256(text.encode("utf-8")), {
        "file_count": len(files), "files": [p.relative_to(repo_dir).as_posix() for p in files[:20]],
    })
    it["author"] = "Narasiṃhācārya"
    it["language"] = infer_language(text, "sa")
    it["script"] = infer_script(text)
    it["rights"] = "sanskrit/people (GitHub) — no licence stated in repository"
    items.append(it)
    return items


LANG_SA_MAP = {
    "संस्कृतम्": "sa", "संस्कृत": "sa", "sanskrit": "sa", "sa": "sa",
    "हिन्दी": "hi", "हिंदी": "hi", "hindi": "hi",
    "मराठी": "mr", "marathi": "mr", "मराठि": "mr",
    "बंगला": "bn", "बाङ्गला": "bn", "bengali": "bn",
    "तेलुगु": "te", "telugu": "te", "तमिल": "ta", "tamil": "ta",
    "कन्नड़": "kn", "kannada": "kn", "मलयालम": "ml", "malayalam": "ml",
    "गुजराती": "gu", "gujarati": "gu", "उड़िया": "or", "odia": "or", "oriya": "or",
    "असमिया": "as", "assamese": "as", "पालि": "pi", "pali": "pi",
    "प्राकृत": "pra", "prakrit": "pra", "अपभ्रंश": "pra", "apabhramsa": "pra",
    "english": "en", "अंग्रेज़ी": "en", "अंग्रेजी": "en", "urdu": "ur", "उर्दू": "ur",
}


def parse_frontmatter(s: str) -> tuple[dict, str]:
    if not s.startswith("+++"):
        return {}, s
    m = re.match(r"^\+\+\+\s*\n(.*?)\n\+\+\+\s*\n?", s, re.S)
    if not m:
        return {}, s
    fm_text = m.group(1)
    body = s[m.end():]
    fm: dict = {}
    for line in fm_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        mm = re.match(r'^([^=]+?)\s*=\s*(.*)$', line)
        if not mm:
            continue
        k = mm.group(1).strip().strip('"').strip("'")
        v = mm.group(2).strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        fm[k] = v
    return fm, body


def harvest_ebharati(repo_dir: Path, used: set[str]) -> list[dict]:
    items = []
    files = sorted([p for p in repo_dir.rglob("*.md") if p.is_file() and ".git" not in p.parts], key=lambda p: p.as_posix())
    for p in files:
        rel = p.relative_to(repo_dir).as_posix()
        raw = p.read_bytes()
        s = decode_bytes(raw)
        fm, body = parse_frontmatter(s)
        if p.name == "_index.md" and not body.strip():
            continue
        text = normalize_text(body)
        if len(text) < 30:
            continue
        serial = fm.get("serial no.") or fm.get("serial no") or fm.get("serial")
        key = serial if serial else rel[:-3]
        item_id = make_id("ebharati", key, used)
        title = fm.get("title") or p.stem
        title_sa = title if re.search(r"[\u0900-\u097f]", title) else None
        lang_raw = (fm.get("language") or "").strip()
        lang = LANG_SA_MAP.get(lang_raw.lower(), LANG_SA_MAP.get(lang_raw))
        pages = None
        pm = re.search(r"\d+", fm.get("pages", "") or "")
        if pm:
            pages = int(pm.group(0))
        year = fm.get("publish year") or fm.get("year")
        ym = re.search(r"((?:18|19|20)\d{2})", str(year or ""))
        year = ym.group(1) if ym else None
        editors = [x for x in (fm.get("editor"), fm.get("second editor")) if x]
        src_url = fm.get("source_url") or None
        it = base_item("ebharati", item_id, rel, title, text, len(raw), sha256(raw), {
            "frontmatter": fm,
            "domain": fm.get("domain"),
            "sub_domain": fm.get("sub-domain"),
            "serial_no": serial,
            "printer": fm.get("printer"),
            "books_contributor": fm.get("books contributor"),
            "format": "markdown",
        })
        it["title_sa"] = title_sa
        it["author"] = fm.get("author") or None
        it["editor"] = "; ".join(editors) if editors else None
        it["publisher"] = fm.get("publisher") or None
        it["year"] = year
        it["pages"] = pages
        it["language"] = lang or ("sa" if infer_script(text) == "Deva" else None)
        it["script"] = infer_script(text)
        it["rights"] = "ebharatisampat.in digital library text; publisher rights apply — see source_url"
        if src_url:
            it["source_url"] = src_url
        items.append(it)
    return items


def _http_range(url: str, start: int, end: int, retries: int = 4) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (2 ** attempt))
    raise last  # type: ignore[misc]


def harvest_ebharati_meta(used: set[str], workers: int = 8) -> list[dict]:
    """Metadata-only harvest of sanskrit/ebhAratI-sampat (2173 markdown books).

    The full repo is ~1.1 GB; when the network budget does not allow cloning it,
    this fetches only the first 4-8 KB of every markdown file (HTTP Range) to read
    the frontmatter (title, author, publisher, year, pages, language, editor,
    serial no., source_url). Items carry metadata but no text file.
    """
    import concurrent.futures
    tree_path = SCRATCH.parent / "ebharati_tree.json"
    if not tree_path.exists():
        raw = _http_range("https://api.github.com/repos/sanskrit/ebhAratI-sampat/git/trees/master?recursive=1", 0, 50_000_000)
        tree_path.write_bytes(raw)
    tree = json.loads(tree_path.read_text(encoding="utf-8"))
    blobs = [x for x in tree["tree"] if x["type"] == "blob" and x["path"].endswith(".md")
             and not x["path"].endswith("/_index.md") and x["path"] != "urls.md"]
    print(f"[ebharati-meta] {len(blobs)} markdown books in tree", flush=True)

    def work(b):
        path = b["path"]
        url = "https://raw.githubusercontent.com/sanskrit/ebhAratI-sampat/master/" + urllib.parse.quote(path)
        try:
            head = _http_range(url, 0, 4095)
            text = head.decode("utf-8", errors="replace")
            if text.startswith("+++") and text.count("+++") < 2:
                more = _http_range(url, 4096, 12287)
                text += more.decode("utf-8", errors="replace")
            fm, body = parse_frontmatter(text)
            return path, b.get("size", 0), fm, None
        except Exception as e:  # noqa: BLE001
            return path, b.get("size", 0), None, f"{type(e).__name__}: {e}"

    items = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for path, size, fm, err in ex.map(work, blobs):
            if err or fm is None:
                errors += 1
                print(f"[ebharati-meta] ERROR {path}: {err}", flush=True)
                continue
            rel = path
            serial = fm.get("serial no.") or fm.get("serial no") or fm.get("serial")
            key = serial if serial else rel[:-3]
            item_id = make_id("ebharati", key, used)
            title = fm.get("title") or Path(path).stem
            title_sa = title if re.search(r"[\u0900-\u097f]", title) else None
            lang_raw = (fm.get("language") or "").strip()
            lang = LANG_SA_MAP.get(lang_raw.lower(), LANG_SA_MAP.get(lang_raw))
            pages = None
            pm = re.search(r"\d+", fm.get("pages", "") or "")
            if pm:
                pages = int(pm.group(0))
            year = fm.get("publish year") or fm.get("year")
            ym = re.search(r"((?:18|19|20)\d{2})", str(year or ""))
            year = ym.group(1) if ym else None
            editors = [x for x in (fm.get("editor"), fm.get("second editor")) if x]
            src_url = fm.get("source_url") or None
            slug, branch = REPOS["ebharati"]
            it = {
                "source": "sanskrit-data",
                "source_item_id": f"sanskrit-data:{item_id}",
                "source_url": src_url or f"https://github.com/{slug}/blob/{branch}/{urllib.parse.quote(path)}",
                "download_url": f"https://raw.githubusercontent.com/{slug}/{branch}/{urllib.parse.quote(path)}",
                "title": title,
                "title_sa": title_sa,
                "author": fm.get("author") or None,
                "commentator": None,
                "translator": None,
                "editor": "; ".join(editors) if editors else None,
                "publisher": fm.get("publisher") or None,
                "year": year,
                "language": lang,
                "script": "Deva" if title_sa else None,
                "pages": pages,
                "license": None,
                "rights": "ebharatisampat.in digital library text; publisher rights apply — see source_url",
                "metadata": {
                    "id": item_id,
                    "repo": "sanskrit/ebhAratI-sampat",
                    "repo_path": rel,
                    "repo_commit": "master",
                    "source_bytes": size,
                    "text_chars": 0,
                    "text_lines": 0,
                    "quality": "metadata_only",
                    "notes": "frontmatter metadata only (HTTP Range of first KB); full markdown text not downloaded — see download_url",
                    "frontmatter": fm,
                    "domain": fm.get("domain"),
                    "sub_domain": fm.get("sub-domain"),
                    "serial_no": serial,
                    "printer": fm.get("printer"),
                    "books_contributor": fm.get("books contributor"),
                    "format": "markdown",
                },
            }
            items.append(it)
    print(f"[ebharati-meta] {len(items)} items, {errors} errors", flush=True)
    return items


HARVESTERS = {
    "ebharati": harvest_ebharati,
    "raw_etexts_english": harvest_raw_etexts_english,
    "ashtadhyayi": harvest_ashtadhyayi,
    "data": harvest_data,
    "texts": harvest_texts,
    "raw_etexts": harvest_raw_etexts,
    "people": harvest_people,
}


def harvest(repos: list[str], refresh: bool) -> dict[str, dict]:
    cache: dict[str, dict] = load_json(CACHE_PATH, default={}) or {}
    used: set[str] = set()
    for repo in REPO_ORDER:
        if repo not in repos:
            # keep ids of cached items from other repos reserved
            for k, v in cache.items():
                if v.get("metadata", {}).get("repo", "").endswith("/" + REPOS[repo][0].split("/")[1]):
                    used.add(k)
    for repo in repos:
        if repo == "ebharati" and not (SCRATCH / "ebharati" / ".git").exists():
            t0 = time.time()
            items = harvest_ebharati_meta(used)
            cache.update({it["metadata"]["id"]: it for it in items})
            save_json(CACHE_PATH, cache)
            print(f"[ebharati] metadata-only: {len(items)} items in {time.time() - t0:.1f}s", flush=True)
            continue
        repo_dir = ensure_clone(repo)
        if repo_dir is None or not repo_dir.exists():
            print(f"[{repo}] SKIP: clone not available", flush=True)
            continue
        # drop cached items of this repo when refreshing
        if refresh:
            for k in [k for k, v in cache.items() if v.get("metadata", {}).get("repo", "").endswith("/" + REPOS[repo][0].split("/")[1])]:
                cache.pop(k, None)
        t0 = time.time()
        try:
            items = HARVESTERS[repo](repo_dir, used)
        except Exception as e:  # noqa: BLE001
            print(f"[{repo}] ERROR: {type(e).__name__}: {e}", flush=True)
            continue
        commit = git_commit(repo_dir)
        for it in items:
            text = it.pop("_text", "")
            it["metadata"]["repo_commit"] = commit
            gzip_write(OUT / it["text_path"], text)
        cache.update({it["metadata"]["id"]: it for it in items})
        save_json(CACHE_PATH, cache)
        print(f"[{repo}] {len(items)} items in {time.time() - t0:.1f}s (commit {commit[:10]})", flush=True)
    return cache


def write_outputs(cache: dict[str, dict]) -> None:
    items = sorted(cache.values(), key=lambda x: x["source_item_id"])
    OUT.mkdir(parents=True, exist_ok=True)
    items_path = OUT / "items.jsonl"
    tmp = items_path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(tmp, items_path)
    text_files = sorted((OUT / "text").glob("*.txt.gz"))
    text_bytes = sum(p.stat().st_size for p in text_files)
    raw_chars = sum(it["metadata"].get("text_chars", 0) for it in items)
    by_repo: dict[str, int] = {}
    langs: dict[str, int] = {}
    for it in items:
        r = it["metadata"].get("repo", "unknown")
        by_repo[r] = by_repo.get(r, 0) + 1
        k = it.get("language") or "unknown"
        langs[k] = langs.get(k, 0) + 1
    manifest = {
        "source": "sanskrit-data",
        "name": "sanskrit GitHub org e-text repositories",
        "base_url": "https://github.com/orgs/sanskrit/repositories",
        "generated_at": now_iso(),
        "count": len(items),
        "by_repo": dict(sorted(by_repo.items(), key=lambda kv: -kv[1])),
        "text_files": len(text_files),
        "text_bytes_gz": text_bytes,
        "text_chars": raw_chars,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "notes": (
            "Harvested from the sanskrit GitHub org: ebhAratI-sampat (1236 markdown books, "
            "metadata-only from frontmatter via HTTP Range — full text not downloaded; the restored "
            "dump of sanskrit/raw_etexts), raw_etexts_english "
            "(English translations/studies/OCR texts), ashtadhyayi (Ashtadhyayi per-sutra "
            "collections), data (Sanskrit linguistic CSV datasets), texts (Meghaduta TEI), "
            "raw_etexts (umbrella repo: catalogs + mixed files; its submodules are other repos), "
            "people (Narasimha Acharya writings). Not harvested: raw_etexts submodules (huge "
            "third-party repos), samskrtam.ru (528 MB backup, only 3.9 MB of tiny OCR fragments), "
            "telugu-texts (PDF only), mattUru-shrauta-book (LaTeX/EPS/PNG sources), tts-corpus "
            "(speech), sanskrit-ocr-r0 (OCR project), code-only repos (sanskrit, sanscript, "
            "vyakarana, chandas, learnsanskrit.org, padmini, sanskrit.github.io, groups, projects, "
            "deva-chitrANi, gotra-haplogroup, ashtadhyayi_com_transforms, whatisindia_inscriptions_dump)."
        ),
    }
    save_json(OUT / "manifest.json", manifest)
    print(f"[write] {len(items)} items, {len(text_files)} text files, {text_bytes/1e6:.1f} MB gz, {raw_chars/1e6:.1f} M chars", flush=True)


README = """# sanskrit GitHub org — e-text repositories

Source: <https://github.com/orgs/sanskrit/repositories>.
The `sanskrit` GitHub org maintains raw e-text dumps, linguistic data and
commentary collections. This harvest covers the text-bearing repositories that
fit the project disk budget.

## What was harvested

| Repo | Items | What |
|---|---|---|
| `sanskrit/ebhAratI-sampat` | {n_ebharati} | Markdown books (restored dump of `sanskrit/raw_etexts`) with frontmatter: title, author, publisher, publish year, pages, language, editor, printer, serial no., source_url (ebharatisampat.in). One item per book. **Metadata-only** (frontmatter read via HTTP Range; full markdown text not downloaded — see `download_url`). |
| `sanskrit/raw_etexts_english` | {n_raw_etexts_english} | English translations / studies / OCR texts (txt, md, html). One item per file. |
| `sanskrit/ashtadhyayi` | {n_ashtadhyayi} | Aṣṭādhyāyī of Pāṇini per-sūtra collections (vAsu-summary, padachcheda, topic, adhikara, full_sutra, anuvritti, satishabodha, archive) + data tables. One item per collection. |
| `sanskrit/data` | {n_data} | Sanskrit linguistic CSV datasets (monier-williams, sanskrit-heritage-site, learnsanskrit.org, ashtadhyayi.com). One item per CSV. |
| `sanskrit/texts` | {n_texts} | TEI text (Meghadūta). One item per text. |
| `sanskrit/raw_etexts` | {n_raw_etexts} | Umbrella repo of submodules; its own catalogs/*.csv and mixed/ files as collection items. |
| `sanskrit/people` | {n_people} | Narasiṃhācārya markdown writings as one collection item. |

Not harvested (see `manifest.json` notes): `raw_etexts` submodules (huge
third-party repos), `samskrtam.ru` (528 MB backup with only 3.9 MB of tiny OCR
fragments), `telugu-texts` (PDF only), `mattUru-shrauta-book` (LaTeX/EPS/PNG
sources), `tts-corpus` (speech), `sanskrit-ocr-r0` (OCR project), and code-only
repos.

## Output (Source raw contract)

```
catalog/raw/sanskrit-data/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts by repo, bytes, languages, notes
  README.md
```

Item fields: `source="sanskrit-data"`, `source_item_id="sanskrit-data:<id>"`
(id = `<repo>__<slug>`), `source_url` (GitHub blob URL, or the ebharatisampat.in
URL for ebhAratI-sampat books), `download_url` (raw.githubusercontent URL),
`text_path="text/<id>.txt.gz"`, `title`, `title_sa` (Devanagari title when the
source title is Devanagari), `author`, `editor`, `publisher`, `year`, `pages`,
`language` (ISO 639 code when known: `sa`, `hi`, `en`, …), `script` (`Deva` /
`Latn`), `license`, `rights`, and `metadata` (repo, repo_path, repo_commit,
source sha256/bytes, text chars/lines, frontmatter for ebhAratI-sampat,
collection/file counts, quality).

Notes:
- Items **without** `text_path` are metadata-only: `sanskrit/ebhAratI-sampat`
  books carry full frontmatter metadata (title, author, publisher, year, pages,
  editor, serial no., ebharatisampat.in source_url) but no text file, because the
  repository is ~1.1 GB and the shared network budget did not allow cloning it.
  `download_url` points to the raw markdown file; re-run with a clone in
  `~/.capy/work/gk-sources/sanskrit-data/ebharati/` to add full texts.
- ebhAratI-sampat frontmatter is kept verbatim in `metadata.frontmatter`
  (Devanagari title/author/publisher/editor, domain, sub-domain, serial no.,
  printer, books contributor, source_url).
- `license`: `sanskrit/data` CSVs carry the dataset LICENSE (public domain /
  CC0 for learnsanskrit.org, LGPL-LR for sanskrit-heritage-site, Monier-Williams
  availability); other repos state no licence — `rights` says so.
- ashtadhyayi collection text concatenates every per-sūtra file with a
  `### <path>` header so the full collection is searchable as one item.

## How to run

```bash
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py                  # all repos
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --repos data,texts
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --status
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --write
python pipeline/sources/sanskrit-data/harvest_sanskrit_data.py --refresh
```

Shallow clones live in `~/.capy/work/gk-sources/sanskrit-data/<repo>/` (outside
the project folder); parse cache in `~/.capy/work/gk-sources/sanskrit_data_cache.json`.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest sanskrit GitHub org repos into catalog/raw/sanskrit-data/")
    ap.add_argument("--repos", default=",".join(REPO_ORDER), help="comma-separated repo keys")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "text").mkdir(parents=True, exist_ok=True)
    if args.status:
        cache = load_json(CACHE_PATH, default={}) or {}
        print(f"sanskrit-data cached: {len(cache)}")
        return 0
    t0 = time.time()
    if args.write:
        cache = load_json(CACHE_PATH, default={}) or {}
    else:
        repos = [r.strip() for r in args.repos.split(",") if r.strip() in REPOS]
        cache = harvest(repos, args.refresh)
    write_outputs(cache)
    counts = {r: 0 for r in REPO_ORDER}
    for it in cache.values():
        repo = it.get("metadata", {}).get("repo", "")
        for r in REPO_ORDER:
            if repo.endswith("/" + REPOS[r][0].split("/")[1]):
                counts[r] += 1
    txt = README.format(
        n_ebharati=counts["ebharati"], n_raw_etexts_english=counts["raw_etexts_english"],
        n_ashtadhyayi=counts["ashtadhyayi"], n_data=counts["data"], n_texts=counts["texts"],
        n_raw_etexts=counts["raw_etexts"], n_people=counts["people"],
    )
    (OUT / "README.md").write_text(txt, encoding="utf-8")
    print(f"[done] {time.time() - t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
