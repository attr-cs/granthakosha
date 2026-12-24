#!/usr/bin/env python3
"""Harvest the GRETIL corpus (gretil.sub.uni-goettingen.de) into catalog/raw/gretil/.

What it does
------------
1. Fetches the GRETIL index page (gretil.html) and parses every catalogue entry:
   section path (Sanskrit > Veda > ...), title, contributors and links.
2. TEI corpus: downloads every TEI XML file listed in the index
   (gretil/corpustei/<id>.xml, 801 texts), parses the TEI header (title, author,
   editor, publisher, date, licence, source, keywords, legacy header) and
   serialises the <body> into clean UTF-8 plain text.
3. Legacy corpus: for index entries that have no TEI XML (Pali, Prakrit, Tamil,
   Old Javanese, secondary resources, a few Sanskrit texts), reads the legacy
   .htm files out of the cumulative zip archives (1_sanskr.zip ... 6_sres.zip),
   strips the GRETIL header/disclaimer block and converts the body to clean text.
4. Writes the Source raw contract:
     catalog/raw/gretil/items.jsonl
     catalog/raw/gretil/text/<id>.txt.gz
     catalog/raw/gretil/manifest.json
     catalog/raw/gretil/README.md

Resumable: downloads and per-item parse results are cached under
~/.capy/work/gk-sources/gretil/ (outside the project folder, so the project
disk budget only holds the final gzipped texts + metadata). Re-running skips
finished items; `--refresh` re-parses everything.

Usage
-----
    python pipeline/sources/gretil/harvest_gretil.py            # full harvest
    python pipeline/sources/gretil/harvest_gretil.py --status   # progress
    python pipeline/sources/gretil/harvest_gretil.py --write    # rebuild outputs from cache
    python pipeline/sources/gretil/harvest_gretil.py --limit 5  # smoke test
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import hashlib
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://gretil.sub.uni-goettingen.de/"
INDEX_URL = BASE + "gretil.html"
ZIP_NAMES = [
    "1_sanskr.zip", "2_pali.zip", "2_prakrt.zip", "3_nia.zip",
    "4_drav.zip", "5_oldjav.zip", "5_tib.zip", "6_sres.zip",
]
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "catalog" / "raw" / "gretil"
SCRATCH = Path.home() / ".capy" / "work" / "gk-sources" / "gretil"
UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; GRETIL harvest)"
NS = "{http://www.tei-c.org/ns/1.0}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# small helpers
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


def http_get(url: str, timeout: int = 90, retries: int = 4) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404, 410):
                raise
            if attempt < retries:
                time.sleep(2.0 * (2 ** attempt))
        except Exception as e:  # noqa: BLE001 - network errors
            last = e
            if attempt < retries:
                time.sleep(2.0 * (2 ** attempt))
    raise last  # type: ignore[misc]


def download_to(url: str, dest: Path, min_bytes: int = 1) -> bool:
    """Download url to dest unless dest already exists (resumable). Returns True if downloaded."""
    if dest.exists() and dest.stat().st_size >= min_bytes:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = http_get(url)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, dest)
    return True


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


# ---------------------------------------------------------------------------
# index page parser
# ---------------------------------------------------------------------------

class GretilIndexParser(HTMLParser):
    """Parse gretil.html into catalogue entries with section path, title and links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.headings: list[tuple[int, str]] = []
        self.stack: list[dict] = []
        self.entries: list[dict] = []
        self.in_a: dict | None = None
        self.in_h: list | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("h2", "h3", "h4", "h5", "h6"):
            self.in_h = [int(tag[1]), []]
        elif tag == "li":
            self.stack.append({
                "text": [], "links": [], "span": None,
                "section": " > ".join(t for _, t in self.headings),
            })
        elif tag == "a" and self.stack:
            self.in_a = {"href": a.get("href", ""), "text": []}
        elif tag == "span" and self.stack and a.get("id"):
            self.stack[-1]["span"] = a["id"]

    def handle_endtag(self, tag):
        if tag in ("h2", "h3", "h4", "h5", "h6") and self.in_h:
            lvl, parts = self.in_h
            txt = clean_ws("".join(parts))
            self.headings = [(l, t) for l, t in self.headings if l < lvl] + [(lvl, txt)]
            self.in_h = None
        elif tag == "li" and self.stack:
            li = self.stack.pop()
            li["text"] = clean_ws("".join(li["text"]))
            if self.stack:
                parent = self.stack[-1]
                if li["links"]:
                    parent["links"].extend(li["links"])
                if li["text"]:
                    parent.setdefault("sub_texts", []).append(li["text"])
            elif li["links"]:
                if not li["text"] and li.get("sub_texts"):
                    li["text"] = " | ".join(li["sub_texts"])
                self.entries.append(li)
        elif tag == "a" and self.in_a is not None:
            if self.stack and self.in_a["href"]:
                self.stack[-1]["links"].append({
                    "href": self.in_a["href"],
                    "label": clean_ws("".join(self.in_a["text"])),
                })
            self.in_a = None

    def handle_data(self, data):
        if self.in_h is not None:
            self.in_h[1].append(data)
        if self.in_a is not None:
            self.in_a["text"].append(data)
        elif self.stack:
            self.stack[-1]["text"].append(data)


def link_kind(href: str) -> str:
    if re.match(r"gretil/corpustei/[^/]+\.xml$", href):
        return "tei_xml"
    if "corpustei/transformations/plaintext/" in href:
        return "tei_txt"
    if "corpustei/transformations/html/" in href:
        return "tei_html"
    if re.match(r"gretil/[1-6]_[^/]+/.+\.htm$", href):
        return "legacy"
    if href.endswith(".zip"):
        return "zip"
    if href.startswith("http"):
        return "ext"
    return "other"


def fetch_index() -> str:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    p = SCRATCH / "gretil.html"
    if not p.exists() or p.stat().st_size < 100_000:
        p.write_bytes(http_get(INDEX_URL, timeout=120))
    return p.read_text(encoding="utf-8", errors="replace")


def parse_index(html_text: str) -> list[dict]:
    p = GretilIndexParser()
    p.feed(html_text)
    return p.entries


# ---------------------------------------------------------------------------
# TEI parsing
# ---------------------------------------------------------------------------

BLOCK_TAGS = {
    "p", "head", "l", "lg", "ab", "div", "sp", "speaker", "stage", "item", "row",
    "cell", "table", "list", "body", "text", "figure", "docTitle", "docAuthor",
    "titlePage", "argument", "opener", "closer", "salute", "signed", "dateline",
    "epigraph", "trailer", "byline", "label", "seg", "note", "listBibl",
    "bibl", "postscript", "floatingText", "q",
}


def _loc(tag: str) -> str:
    return tag.split("}")[-1] if isinstance(tag, str) else ""


def element_text(el: ET.Element) -> str:
    """Serialise a TEI element subtree to plain text (verse lines preserved)."""
    out: list[str] = []

    def walk(e: ET.Element) -> None:
        tag = _loc(e.tag)
        if tag == "app":
            lem = e.find(NS + "lem")
            if lem is not None:
                walk(lem)
            else:
                for c in e:
                    if _loc(c.tag) in ("lem", "rdg"):
                        walk(c)
                        break
            if e.tail:
                out.append(e.tail)
            return
        if tag == "choice":
            reg = e.find(NS + "reg")
            orig = e.find(NS + "orig")
            pick = reg if reg is not None else (orig if orig is not None else None)
            if pick is not None:
                walk(pick)
            else:
                for c in e:
                    walk(c)
            if e.tail:
                out.append(e.tail)
            return
        if tag in ("lb", "pb"):
            out.append("\n")
            if e.tail:
                out.append(e.tail)
            return
        if tag == "space":
            out.append(" ")
            if e.tail:
                out.append(e.tail)
            return
        if tag in ("graphic", "figure", "media", "facsimile"):
            if e.tail:
                out.append(e.tail)
            return
        block = tag in BLOCK_TAGS
        if block:
            out.append("\n")
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
        if block:
            out.append("\n")
        if e.tail:
            out.append(e.tail)

    walk(el)
    return normalize_text("".join(out))


def _txt(el: ET.Element | None) -> str:
    if el is None:
        return ""
    return clean_ws("".join(el.itertext()))


def parse_tei(raw: bytes) -> dict:
    """Parse one GRETIL TEI XML file into header metadata + clean body text."""
    root = ET.fromstring(raw)
    hdr = root.find(NS + "teiHeader")
    meta: dict = {
        "title": None, "author": None, "editors": [], "resp": [], "publisher": None,
        "date": None, "licence_url": None, "licence_text": None, "availability": None,
        "notes": [], "bibl": [], "keywords": [], "changes": [], "lang_attr": None,
        "xml_id": root.get(XML_ID),
    }
    if hdr is not None:
        fd = hdr.find(NS + "fileDesc")
        if fd is not None:
            ts = fd.find(NS + "titleStmt")
            if ts is not None:
                meta["title"] = _txt(ts.find(NS + "title")) or None
                meta["author"] = _txt(ts.find(NS + "author")) or None
                for ed in ts.findall(NS + "editor"):
                    t = _txt(ed)
                    if t:
                        meta["editors"].append(t)
                for rs in ts.findall(NS + "respStmt"):
                    r = _txt(rs.find(NS + "resp"))
                    n = _txt(rs.find(NS + "name"))
                    if r or n:
                        meta["resp"].append({"resp": r, "name": n})
            ps = fd.find(NS + "publicationStmt")
            if ps is not None:
                meta["publisher"] = _txt(ps.find(NS + "publisher")) or None
                d = ps.find(NS + "date")
                if d is not None:
                    meta["date"] = d.get("when-iso") or d.get("when") or _txt(d) or None
                av = ps.find(NS + "availability")
                if av is not None:
                    lic = av.find(NS + "licence")
                    if lic is not None:
                        meta["licence_url"] = lic.get("target")
                        meta["licence_text"] = _txt(lic) or None
                    p = av.find(NS + "p")
                    if p is not None:
                        meta["availability"] = _txt(p) or None
            ns_ = fd.find(NS + "notesStmt")
            if ns_ is not None:
                for n in ns_.findall(NS + "note"):
                    meta["notes"].append({"type": n.get("type"), "text": element_text(n).strip()})
            sd = fd.find(NS + "sourceDesc")
            if sd is not None:
                for b in sd.iter(NS + "bibl"):
                    t = _txt(b)
                    if t:
                        meta["bibl"].append(t)
        pd = hdr.find(NS + "profileDesc")
        if pd is not None:
            for t in pd.iter(NS + "term"):
                tt = _txt(t)
                if tt:
                    meta["keywords"].append(tt)
        rd = hdr.find(NS + "revisionDesc")
        if rd is not None:
            for c in rd.iter(NS + "change"):
                meta["changes"].append({
                    "when": c.get("when-iso") or c.get("when"),
                    "who": c.get("who"),
                    "text": _txt(c),
                })
    text_el = root.find(NS + "text")
    lang_attr = text_el.get(XML_LANG) if text_el is not None else None
    meta["lang_attr"] = lang_attr
    body = text_el.find(NS + "body") if text_el is not None else None
    text = element_text(body) if body is not None else ""
    return {"meta": meta, "text": text}


LANG_NAMES = {
    "sa": "Sanskrit", "pi": "Pali", "pra": "Prakrit", "ta": "Tamil", "te": "Telugu",
    "kn": "Kannada", "ml": "Malayalam", "hi": "Hindi", "mr": "Marathi", "bo": "Tibetan",
    "jv": "Old Javanese", "en": "English", "de": "German", "fr": "French",
}


def split_lang(lang_attr: str | None, fallback: str | None = None) -> tuple[str | None, str | None]:
    if not lang_attr:
        return fallback, ("Latn" if fallback else None)
    parts = lang_attr.replace("_", "-").split("-")
    lang = parts[0].lower() or fallback
    script = parts[1] if len(parts) > 1 and parts[1] else ("Latn" if lang else None)
    if script:
        script = script[0].upper() + script[1:].lower() if len(script) == 4 else script
    return lang, script


def license_short(url: str | None, text: str | None) -> str | None:
    blob = f"{url or ''} {text or ''}".lower()
    if "by-nc-sa" in blob:
        m = re.search(r"(\d\.\d)", blob)
        return f"CC BY-NC-SA {m.group(1)}" if m else "CC BY-NC-SA"
    if "by-nc-nd" in blob:
        m = re.search(r"(\d\.\d)", blob)
        return f"CC BY-NC-ND {m.group(1)}" if m else "CC BY-NC-ND"
    if "by-sa" in blob:
        m = re.search(r"(\d\.\d)", blob)
        return f"CC BY-SA {m.group(1)}" if m else "CC BY-SA"
    if "creativecommons.org/licenses/by/" in blob:
        return "CC BY"
    if "public domain" in blob:
        return "Public Domain"
    return url or text


# ---------------------------------------------------------------------------
# legacy .htm parsing
# ---------------------------------------------------------------------------

def strip_html_fragment(s: str) -> str:
    s = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", "", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|tr|li|h[1-6]|table|pre)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)


def parse_legacy(raw: bytes) -> dict:
    """Parse a legacy GRETIL .htm file: header block + body text."""
    s = raw.decode("utf-8", errors="replace")
    parts = re.split(r"(?i)<hr[^>]*>", s)
    header_html = parts[0] if len(parts) > 1 else ""
    body_html = parts[-1] if len(parts) > 1 else s
    header = normalize_text(strip_html_fragment(header_html))
    body = normalize_text(strip_html_fragment(body_html))
    hlines = [ln.strip() for ln in header.split("\n") if ln.strip()]
    legacy_title = hlines[0] if hlines else None
    year = None
    m = re.search(r"GRETIL-Version vom\s+(\d{1,2})\.(\d{1,2})\.(\d{4})", header)
    if m:
        year = m.group(3)
    else:
        m = re.search(r"(?:GRETIL[- ]Version|version)\D{0,12}((?:19|20)\d{2})", header, re.I)
        if m:
            year = m.group(1)
    input_by = [ln for ln in hlines if re.match(r"(?i)^(input|contribution|proofread|entered|typed)", ln)]
    sources = [ln for ln in hlines if re.match(r"(?i)^(based on|source|edition|from)\b", ln)]
    return {
        "header": header, "body": body, "legacy_title": legacy_title,
        "year": year, "input_by": input_by, "sources": sources,
    }


# ---------------------------------------------------------------------------
# item builders
# ---------------------------------------------------------------------------

PAREN_RE = re.compile(r"\s*\((?:input|contributed|entered|typed|proofread|data entry)[^)]*\)\s*$", re.I)
AUTHOR_STOP = {"see", "cf", "cf.", "with", "and", "or", "the", "a", "an", "vol", "vol.", "part", "adhy", "adhy.", "chapter", "book", "app", "app.", "appendix", "index", "cumulative", "combined", "extract", "prototype", "old", "new", "rev", "rev.", "ed", "ed.", "eds", "eds.", "tr", "tr.", "trans", "trans.", "comm", "comm.", "text", "texts", "note", "notes", "from", "for", "in", "on", "of", "to", "by"}


def split_index_title(text: str) -> tuple[str, str | None, str | None]:
    """Return (title, author_guess, contributors) from an index entry text."""
    contributors = None
    m = PAREN_RE.search(text)
    if m:
        contributors = m.group(0).strip()[1:-1]
        text = text[: m.start()].strip()
    author = None
    title = text
    if ": " in text:
        prefix, rest = text.split(": ", 1)
        words = prefix.split()
        if (
            0 < len(words) <= 6 and len(prefix) <= 70 and rest.strip()
            and not re.search(r"[\[\]{}]", prefix)
            and prefix.lower().strip(" .,") not in AUTHOR_STOP
            and not re.match(r"(?i)^(adhy|chapter|book|part|vol|app|see|cf|with|and|the)\b", prefix)
            and not re.match(r"^\d", prefix)
        ):
            author = prefix.strip()
            title = rest.strip()
    return title, author, contributors


def extract_commentator(title: str) -> str | None:
    m = re.search(r"(?i)with (?:the )?commentar(?:y|ies) (?:of|by) (.+)", title)
    if m:
        c = m.group(1).strip().rstrip(".")
        c = re.sub(r"(?i)\s+etc\.?$", "", c).strip()
        return c or None
    return None


def section_language(section: str) -> str | None:
    top = section.split(" > ")[0]
    if top == "Sanskrit":
        return "sa"
    if top == "Pali":
        return "pi"
    if top == "Prakrit":
        return "pra"
    if top == "Dravidian Languages":
        sub = section.split(" > ")[1] if " > " in section else ""
        return {"Tamil": "ta", "Telugu": "te", "Kannada": "kn", "Malayalam": "ml"}.get(sub, "ta")
    if top == "Old Javanese":
        return "jv"
    if top == "New Indo-Aryan Languages":
        sub = section.split(" > ")[1] if " > " in section else ""
        return {"Hindi": "hi", "Marathi": "mr", "Gujarati": "gu", "Bengali": "bn", "Urdu": "ur", "Panjabi": "pa", "Punjabi": "pa", "Oriya": "or", "Assamese": "as"}.get(sub, "hi")
    if top == "Tibetan":
        return "bo"
    if top == "Secondary Resources":
        return "sa"
    return None


def build_tei_item(entry: dict, xml_href: str, raw: bytes, text: str, parsed: dict) -> dict:
    fname = xml_href.split("/")[-1]
    item_id = fname[:-4]
    meta = parsed["meta"]
    idx_title, idx_author, contributors = split_index_title(entry["text"])
    title = meta.get("title") or idx_title or item_id
    author = meta.get("author") or idx_author
    commentator = extract_commentator(title) or extract_commentator(idx_title)
    editors = meta.get("editors") or []
    editor = "; ".join(editors) if editors else None
    if not editor:
        ed_names = [r["name"] for r in meta.get("resp", []) if r.get("name") and re.search(r"(?i)edit|proofread|data entry", r.get("resp", ""))]
        editor = "; ".join(dict.fromkeys(ed_names)) if ed_names else None
    lang, script = split_lang(meta.get("lang_attr"), section_language(entry["section"]))
    year = None
    if meta.get("date"):
        m = re.search(r"((?:19|20)\d{2})", str(meta["date"]))
        if m:
            year = m.group(1)
    lic = license_short(meta.get("licence_url"), meta.get("licence_text"))
    return {
        "source": "gretil",
        "source_item_id": f"gretil:{item_id}",
        "source_url": BASE + xml_href,
        "download_url": BASE + xml_href,
        "text_path": f"text/{item_id}.txt.gz",
        "title": title,
        "title_sa": None,
        "author": author,
        "commentator": commentator,
        "translator": None,
        "editor": editor,
        "publisher": meta.get("publisher"),
        "year": year,
        "language": lang,
        "script": script,
        "pages": None,
        "license": lic,
        "rights": meta.get("availability"),
        "metadata": {
            "id": item_id,
            "corpus": "tei",
            "source_file": xml_href,
            "source_sha256": sha256(raw),
            "source_bytes": len(raw),
            "index_title": entry["text"],
            "index_section": entry["section"],
            "index_span": entry.get("span"),
            "contributors": contributors,
            "language_name": LANG_NAMES.get(lang or "", None),
            "text_chars": len(text),
            "text_lines": text.count("\n"),
            "quality": "ok" if len(text) > 50 else "empty",
            "tei": meta,
        },
    }


def build_legacy_item(entry: dict, href: str, raw: bytes, parsed: dict, multi: bool, label: str) -> dict:
    path = href[len("gretil/"):] if href.startswith("gretil/") else href
    stem = Path(path).stem
    idx_title, idx_author, contributors = split_index_title(entry["text"])
    base = clean_ws(parsed.get("legacy_title") or "")
    base = re.sub(r"^%\s*", "", base).strip().rstrip(",;.").strip()
    if not base or len(base) > 140:
        base = idx_title or stem
    title = base
    lab = clean_ws(label or "")
    if lab and lab.lower() not in ("", stem.lower(), "download") and lab.lower() not in title.lower():
        if re.search(r"(?i)\.(htm|html|txt|xml|zip)$", lab):
            lab = ""
        elif len(lab) <= 90 and not re.match(r"(?i)^(text in original|plain text|unaccented|accented|analytic|html|txt)", lab):
            title = f"{title} — {lab}"
        elif re.match(r"(?i)^(unaccented|accented|analytic|plain)", lab):
            title = f"{title} — {lab}"
    author = idx_author
    commentator = extract_commentator(title)
    lang = section_language(entry["section"])
    script = "Latn"
    return {
        "source": "gretil",
        "source_item_id": f"gretil:{stem}",
        "source_url": BASE + href,
        "download_url": BASE + href,
        "text_path": f"text/{stem}.txt.gz",
        "title": title,
        "title_sa": None,
        "author": author,
        "commentator": commentator,
        "translator": None,
        "editor": "; ".join(parsed.get("input_by") or []) or None,
        "publisher": "Göttingen Register of Electronic Texts in Indian Languages (GRETIL), SUB Göttingen",
        "year": parsed.get("year"),
        "language": lang,
        "script": script,
        "pages": None,
        "license": "GRETIL reference copy — copyright and terms of usage as for source file (see rights)",
        "rights": "This GRETIL text file is for reference purposes only. Copyright and terms of usage as for source file.",
        "metadata": {
            "id": stem,
            "corpus": "legacy",
            "source_file": href,
            "source_sha256": sha256(raw),
            "source_bytes": len(raw),
            "index_title": entry["text"],
            "index_section": entry["section"],
            "index_span": entry.get("span"),
            "contributors": contributors,
            "language_name": LANG_NAMES.get(lang or "", None),
            "text_chars": len(parsed["body"]),
            "text_lines": parsed["body"].count("\n"),
            "quality": "ok" if len(parsed["body"]) > 50 else "empty",
            "legacy": {
                "header": parsed["header"],
                "legacy_title": parsed["legacy_title"],
                "input_by": parsed["input_by"],
                "sources": parsed["sources"],
            },
        },
    }


# ---------------------------------------------------------------------------
# harvest stages
# ---------------------------------------------------------------------------

def collect_plan(entries: list[dict]) -> dict:
    """Split index entries into TEI files, legacy files and skipped entries."""
    tei: dict[str, dict] = {}       # xml href -> entry
    legacy: dict[str, dict] = {}    # legacy href -> {entry, label, multi}
    skipped: list[dict] = []
    for e in entries:
        links = e["links"]
        kinds = {link_kind(l["href"]) for l in links}
        xmls = [l["href"] for l in links if link_kind(l["href"]) == "tei_xml"]
        legs = [l for l in links if link_kind(l["href"]) == "legacy"]
        for h in xmls:
            tei.setdefault(h, e)
        if not xmls and legs:
            # unique legacy hrefs in order, with labels
            seen: dict[str, str] = {}
            for l in legs:
                if l["href"] not in seen or (not seen[l["href"]] and l["label"]):
                    seen[l["href"]] = l["label"]
            multi = len(seen) > 1
            for h, lab in seen.items():
                legacy.setdefault(h, {"entry": e, "label": lab, "multi": multi})
        if not xmls and not legs:
            if kinds & {"ext", "other", "zip", "tei_html"}:
                skipped.append({
                    "section": e["section"], "title": e["text"],
                    "links": [l["href"] for l in links][:6],
                    "reason": "no GRETIL text file (external link, anchor, index or archive only)",
                })
    return {"tei": tei, "legacy": legacy, "skipped": skipped}


def ensure_zips(required: set[str] | None = None) -> dict[str, zipfile.ZipFile]:
    """Open the cumulative zip archives that are already present and valid in scratch.

    Archives are downloaded separately (resumable curl, see README); a missing or
    partial archive is skipped with a warning so the harvest can proceed with the
    archives that are available and pick up the rest on a later run.
    """
    zdir = SCRATCH / "zips"
    zdir.mkdir(parents=True, exist_ok=True)
    zips: dict[str, zipfile.ZipFile] = {}
    for name in ZIP_NAMES:
        if required is not None and name not in required:
            continue
        dest = zdir / name
        if not dest.exists() or not zipfile.is_zipfile(dest):
            print(f"[zips] WARN {name} not available yet (skipped)", flush=True)
            continue
        try:
            zips[name] = zipfile.ZipFile(dest)
        except Exception as e:  # noqa: BLE001
            print(f"[zips] WARN cannot open {name}: {e}", flush=True)
    return zips


def build_zip_map(zips: dict[str, zipfile.ZipFile]) -> tuple[dict[str, tuple[str, str]], dict[str, tuple[str, str]]]:
    m: dict[str, tuple[str, str]] = {}
    by_base: dict[str, tuple[str, str]] = {}
    for zname, zf in zips.items():
        for n in zf.namelist():
            if n.endswith("/"):
                continue
            m.setdefault(n, (zname, n))
            base = n.split("/")[-1]
            by_base[base] = (zname, n) if base not in by_base else ("__dup__", "")
    return m, by_base


def harvest_tei(plan: dict, workers: int, limit: int = 0, refresh: bool = False) -> dict[str, dict]:
    cache_path = SCRATCH / "items_tei.json"
    cache: dict[str, dict] = {} if refresh else (load_json(cache_path, default={}) or {})
    tdir = SCRATCH / "tei"
    tdir.mkdir(parents=True, exist_ok=True)
    todo = []
    for href in plan["tei"]:
        fname = href.split("/")[-1]
        item_id = fname[:-4]
        if item_id in cache and (OUT / cache[item_id]["text_path"]).exists():
            continue
        todo.append((href, fname, item_id))
    if limit:
        todo = todo[:limit]
    print(f"[tei] {len(plan['tei'])} texts in index, {len(cache)} cached, {len(todo)} to fetch", flush=True)

    zip_lock = threading.Lock()
    zip_state: dict = {}

    def zip_lookup(item_id: str):
        with zip_lock:
            if "zf" not in zip_state:
                z = ensure_zips({"1_sanskr.zip"}).get("1_sanskr.zip")
                zip_state["zf"] = z
                zip_state["names"] = z.namelist() if z is not None else []
            zf = zip_state["zf"]
            if zf is None:
                return None, None
            cands = [n for n in zip_state["names"] if n.startswith("1_sanskr/tei/") and n.endswith(".xml")
                     and (n.split("/")[-1] == item_id + ".xml" or n.split("/")[-1].startswith(item_id + ","))]
            if not cands:
                return None, None
            return cands[0], zf.read(cands[0])

    def work(job):
        href, fname, item_id = job
        dest = tdir / fname
        try:
            src_note = None
            if not dest.exists() or dest.stat().st_size == 0:
                try:
                    data = http_get(BASE + href)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
                    zname, zdata = zip_lookup(item_id)
                    if zdata is None:
                        raise
                    data = zdata
                    src_note = zname
                tmp = dest.with_suffix(".part")
                tmp.write_bytes(data)
                os.replace(tmp, dest)
            raw = dest.read_bytes()
            parsed = parse_tei(raw)
            text = parsed["text"]
            gzip_write(OUT / "text" / f"{item_id}.txt.gz", text)
            item = build_tei_item(plan["tei"][href], href, raw, text, parsed)
            if src_note:
                item["metadata"]["zip_fallback"] = src_note
                item["metadata"]["notes"] = f"site URL returned 404; text taken from cumulative archive {src_note}"
            return item_id, item, None
        except Exception as e:  # noqa: BLE001
            return item_id, None, f"{type(e).__name__}: {e}"

    done = 0
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for item_id, item, err in ex.map(work, todo):
            done += 1
            if err:
                errors += 1
                print(f"[tei] ERROR {item_id}: {err}", flush=True)
            else:
                cache[item_id] = item
            if done % 50 == 0 or done == len(todo):
                save_json(cache_path, cache)
                print(f"[tei] {done}/{len(todo)} done, {errors} errors", flush=True)
    save_json(cache_path, cache)
    return cache


def harvest_legacy(plan: dict, limit: int = 0, refresh: bool = False) -> dict[str, dict]:
    cache_path = SCRATCH / "items_legacy.json"
    cache: dict[str, dict] = {} if refresh else (load_json(cache_path, default={}) or {})
    todo = []
    for href in plan["legacy"]:
        stem = Path(href).stem
        if stem in cache and (OUT / cache[stem]["text_path"]).exists():
            continue
        todo.append(href)
    if limit:
        todo = todo[:limit]
    print(f"[legacy] {len(plan['legacy'])} files in index, {len(cache)} cached, {len(todo)} to fetch", flush=True)
    if not todo:
        return cache
    zips = ensure_zips()
    zmap, by_base = build_zip_map(zips)
    errors = 0
    pending = []
    for i, href in enumerate(todo, 1):
        stem = Path(href).stem
        info = plan["legacy"][href]
        path = href[len("gretil/"):] if href.startswith("gretil/") else href
        try:
            raw = None
            hit = zmap.get(path)
            if hit is None and path.startswith("5_var/oldjav/"):
                hit = zmap.get("5_oldjav/" + path.split("/")[-1])
            if hit is None:
                hit = by_base.get(path.split("/")[-1])
                if hit and hit[0] == "__dup__":
                    hit = None
            if hit is not None:
                zname, n = hit
                raw = zips[zname].read(n)
            else:
                # if the archive for this prefix is present but lacks the file (added after the
                # archive snapshot), fetch the single file from the site; otherwise leave it
                # pending for a later run instead of hammering the slow site.
                prefix = path.split("/")[0]
                zip_name = {"1_sanskr": "1_sanskr.zip", "2_pali": "2_pali.zip", "2_prakrt": "2_prakrt.zip",
                            "3_nia": "3_nia.zip", "4_drav": "4_drav.zip", "5_oldjav": "5_oldjav.zip",
                            "5_var": "5_oldjav.zip", "5_tib": "5_tib.zip", "6_sres": "6_sres.zip"}.get(prefix)
                if zip_name and zip_name in zips:
                    try:
                        raw = http_get(BASE + href, timeout=60, retries=2)
                    except Exception:  # noqa: BLE001
                        pending.append(href)
                        continue
                else:
                    pending.append(href)
                    continue
            parsed = parse_legacy(raw)
            gzip_write(OUT / "text" / f"{stem}.txt.gz", parsed["body"])
            item = build_legacy_item(info["entry"], href, raw, parsed, info["multi"], info["label"])
            cache[stem] = item
        except Exception as e:  # noqa: BLE001
            errors += 1
            print(f"[legacy] ERROR {stem}: {type(e).__name__}: {e}", flush=True)
        if i % 40 == 0 or i == len(todo):
            save_json(cache_path, cache)
            print(f"[legacy] {i}/{len(todo)} done, {errors} errors, {len(pending)} pending (archive missing)", flush=True)
    save_json(cache_path, cache)
    if pending:
        print(f"[legacy] {len(pending)} files pending because their zip archive is not available yet", flush=True)
    return cache


def write_outputs(tei_cache: dict[str, dict], legacy_cache: dict[str, dict], plan: dict, entries: list[dict]) -> None:
    items = list(tei_cache.values()) + list(legacy_cache.values())
    items.sort(key=lambda x: x["source_item_id"])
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
    langs: dict[str, int] = {}
    for it in items:
        k = it.get("language") or "unknown"
        langs[k] = langs.get(k, 0) + 1
    qualities: dict[str, int] = {}
    for it in items:
        k = it["metadata"].get("quality", "unknown")
        qualities[k] = qualities.get(k, 0) + 1
    pending_legacy = [
        {"href": h, "section": plan["legacy"][h]["entry"]["section"],
         "title": plan["legacy"][h]["entry"]["text"][:160]}
        for h in sorted(plan["legacy"]) if Path(h).stem not in legacy_cache
    ]
    manifest = {
        "source": "gretil",
        "name": "GRETIL — Göttingen Register of Electronic Texts in Indian Languages",
        "base_url": BASE,
        "index_url": INDEX_URL,
        "generated_at": now_iso(),
        "count": len(items),
        "count_tei": len(tei_cache),
        "count_legacy": len(legacy_cache),
        "count_pending_legacy": len(pending_legacy),
        "pending_legacy": pending_legacy,
        "text_files": len(text_files),
        "text_bytes_gz": text_bytes,
        "text_chars": raw_chars,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "quality": qualities,
        "index_entries_with_links": len(entries),
        "skipped_entries": len(plan["skipped"]),
        "skipped": plan["skipped"],
        "notes": (
            "One item per GRETIL text. TEI corpus (gretil/corpustei/*.xml) is primary: header metadata "
            "comes from the TEI teiHeader, body text is serialised from <body> into UTF-8 plain text. "
            "Legacy .htm files from the cumulative zips are harvested only for index entries that have "
            "no TEI XML (Pali, Prakrit, Tamil, Old Javanese, secondary resources, a few Sanskrit texts). "
            "GRETIL texts are Latin-script transliterations (IAST/GRETIL encoding); no Devanagari. "
            "Licence: TEI files carry CC BY-NC-SA 4.0 (see per-item license/rights); legacy files are "
            "reference copies under the terms of their source file. Entries with only external links, "
            "anchors, archive links or HTML-only indexes are listed in skipped. Legacy files whose "
            "cumulative archive was not downloaded yet (6_sres.zip: dictionaries, encyclopaediae and "
            "concordance, 23 files) are listed in pending_legacy and picked up on the next run; "
            "pm013__u.htm is a dead link (404 on the site and absent from 4_drav.zip)."
        ),
    }
    save_json(OUT / "manifest.json", manifest)
    print(f"[write] {len(items)} items ({len(tei_cache)} tei + {len(legacy_cache)} legacy), "
          f"{len(text_files)} text files, {text_bytes/1e6:.1f} MB gz, {raw_chars/1e6:.1f} M chars", flush=True)


README = """# GRETIL — Göttingen Register of Electronic Texts in Indian Languages

Source: <https://gretil.sub.uni-goettingen.de/> (index: `gretil.html`).
GRETIL is a collection of machine-readable texts in Indian languages (Sanskrit, Pali,
Prakrit, Tamil, Old Javanese, New Indo-Aryan, Tibetan) in Latin-script transliteration
(IAST / GRETIL encoding), published by SUB Göttingen.

## What was harvested

| Corpus | Files | How |
|---|---|---|
| TEI XML (`gretil/corpustei/<id>.xml`) | {count_tei} | downloaded from the official site; TEI header parsed; `<body>` serialised to clean UTF-8 plain text |
| Legacy `.htm` (cumulative zips `1_sanskr.zip` … `6_sres.zip`) | {count_legacy} | only index entries with **no** TEI XML (Pali, Prakrit, Tamil, Old Javanese, secondary resources, a few Sanskrit texts); GRETIL header/disclaimer stripped, body converted to text |

One item per text. Index entries that only link to external sites (TITUS, etc.),
in-page anchors, archive files or HTML-only indexes are not items; they are listed
under `skipped` in `manifest.json` (nothing is silently dropped).

## Output (Source raw contract)

```
catalog/raw/gretil/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts, bytes, languages, skipped entries, notes
  README.md
```

Item fields: `source="gretil"`, `source_item_id="gretil:<id>"`, `source_url` /
`download_url` = the GRETIL file URL, `text_path="text/<id>.txt.gz"`, `title`,
`author`, `commentator`, `editor`, `publisher`, `year`, `language` (ISO 639 code,
e.g. `sa`, `pi`, `pra`, `ta`, `jv`, `hi`, `bo`), `script` (`Latn`), `license`,
`rights`, and `metadata` with the full raw TEI header (`metadata.tei`: title,
author, editors, respStmt, publisher, date, licence URL/text, availability,
source bibl, keywords, legacy header note, revision changes), the index entry
(`index_title`, `index_section`, `index_span`, `contributors`), source file
path/sha256/bytes, text char/line counts and `quality` (`ok` / `empty`).

Notes:
- `title_sa` is `null`: GRETIL has no Devanagari titles (transliteration only).
- `author` comes from the TEI `<author>` element; when empty it is taken from the
  index title pattern `Author: Title` (conservative split; raw index title is kept
  in `metadata.index_title`).
- `commentator` is filled only when the title says "with commentary of X".
- `year` is the TEI publication date year (2020 for the TEI conversion) or the
  legacy `[GRETIL-Version vom DD.MM.YYYY]` year.
- `license`: TEI files are CC BY-NC-SA 4.0 (per-item `license` + `rights` text);
  legacy files are reference copies under the terms of their source file.

## How to run

```bash
python pipeline/sources/gretil/harvest_gretil.py            # full harvest (resumable)
python pipeline/sources/gretil/harvest_gretil.py --status   # progress from cache
python pipeline/sources/gretil/harvest_gretil.py --write    # rebuild items.jsonl/manifest from cache
python pipeline/sources/gretil/harvest_gretil.py --limit 5  # smoke test
```

Scratch (index page, TEI XML cache, cumulative zips, parse caches) lives in
`~/.capy/work/gk-sources/gretil/` — outside the project folder, so the project
disk budget only holds the final gzipped texts and metadata. Re-running skips
finished items; `--refresh` re-parses everything.

Cumulative zip archives (`1_sanskr.zip` … `6_sres.zip`, ~410 MB) are downloaded
into `~/.capy/work/gk-sources/gretil/zips/` with resumable curl, e.g.:

```bash
cd ~/.capy/work/gk-sources/gretil/zips
curl -L -C - --retry 20 --retry-all-errors -O https://gretil.sub.uni-goettingen.de/gretil/6_sres.zip
```

The harvester opens whatever archives are present; legacy files whose archive is
still missing are listed under `pending_legacy` in `manifest.json` and picked up
on the next run. TEI files that 404 on the site (17 renamed files) fall back to
the copy inside `1_sanskr.zip` (`metadata.zip_fallback`).

## Licence / rights

GRETIL TEI files: Creative Commons Attribution-NonCommercial-ShareAlike 4.0
International (CC BY-NC-SA 4.0), per the TEI `<licence>` element. GRETIL states
that e-texts were provided in good faith that no copyright is infringed; legacy
files are reference copies under the terms of their source file. Keep `rights`
and `source_url` with every redistributed text.
"""


def write_readme(tei_cache: dict, legacy_cache: dict) -> None:
    txt = README.format(count_tei=len(tei_cache), count_legacy=len(legacy_cache))
    (OUT / "README.md").write_text(txt, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest GRETIL into catalog/raw/gretil/")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="limit new TEI/legacy items (smoke test)")
    ap.add_argument("--refresh", action="store_true", help="ignore parse caches")
    ap.add_argument("--status", action="store_true", help="print cache status and exit")
    ap.add_argument("--write", action="store_true", help="only rebuild outputs from cache")
    args = ap.parse_args()

    SCRATCH.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "text").mkdir(parents=True, exist_ok=True)

    if args.status:
        tei = load_json(SCRATCH / "items_tei.json", default={}) or {}
        leg = load_json(SCRATCH / "items_legacy.json", default={}) or {}
        print(f"tei cached: {len(tei)}, legacy cached: {len(leg)}")
        return 0

    t0 = time.time()
    entries = parse_index(fetch_index())
    plan = collect_plan(entries)
    print(f"[index] {len(entries)} entries with links -> {len(plan['tei'])} TEI files, "
          f"{len(plan['legacy'])} legacy files, {len(plan['skipped'])} skipped entries", flush=True)

    if args.write:
        tei_cache = load_json(SCRATCH / "items_tei.json", default={}) or {}
        legacy_cache = load_json(SCRATCH / "items_legacy.json", default={}) or {}
    else:
        tei_cache = harvest_tei(plan, args.workers, args.limit, args.refresh)
        legacy_cache = harvest_legacy(plan, args.limit, args.refresh)

    write_outputs(tei_cache, legacy_cache, plan, entries)
    write_readme(tei_cache, legacy_cache)
    print(f"[done] {time.time() - t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
