#!/usr/bin/env python3
"""Harvest the SARIT corpus (github.com/sarit/SARIT-corpus) into catalog/raw/sarit/.

What it does
------------
1. Clones (or updates) https://github.com/sarit/SARIT-corpus into scratch
   (~/.capy/work/gk-sources/sarit) — shallow clone, outside the project folder.
2. For every TEI XML text at the repo root (84 files; the header template and
   the collection file saritcorpus.xml are not texts):
     - parses the TEI header (title, author, editors, respStmt, publisher,
       availability status, licence, notes, source bibl, keywords, revisions)
     - serialises <body> into clean UTF-8 plain text (verse lines preserved,
       editorial <note> apparatus omitted and counted)
     - writes catalog/raw/sarit/text/<id>.txt.gz
3. Writes the Source raw contract:
     catalog/raw/sarit/items.jsonl
     catalog/raw/sarit/manifest.json
     catalog/raw/sarit/README.md

Resumable: the clone is reused; per-item parse results are cached in
~/.capy/work/gk-sources/sarit_cache.json. `--refresh` re-parses everything.

Usage
-----
    python pipeline/sources/sarit/harvest_sarit.py
    python pipeline/sources/sarit/harvest_sarit.py --status
    python pipeline/sources/sarit/harvest_sarit.py --write
    python pipeline/sources/sarit/harvest_sarit.py --refresh
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPO_URL = "https://github.com/sarit/SARIT-corpus.git"
BRANCH = "master"
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "catalog" / "raw" / "sarit"
SCRATCH = Path.home() / ".capy" / "work" / "gk-sources"
CLONE = SCRATCH / "sarit"
CACHE_PATH = SCRATCH / "sarit_cache.json"
UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; SARIT harvest)"
NS = "{http://www.tei-c.org/ns/1.0}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
SKIP_FILES = {"00-sarit-tei-header-template.xml", "saritcorpus.xml"}

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")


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
            if blank <= 2:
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


# ---------------------------------------------------------------------------
# TEI serialisation
# ---------------------------------------------------------------------------

BLOCK_TAGS = {
    "p", "head", "l", "lg", "ab", "div", "sp", "speaker", "stage", "item", "row",
    "cell", "table", "list", "body", "text", "figure", "docTitle", "docAuthor",
    "titlePage", "argument", "opener", "closer", "salute", "signed", "dateline",
    "epigraph", "trailer", "byline", "seg", "listBibl", "bibl", "postscript",
    "floatingText",
}
SKIP_TAGS = {"note", "graphic", "figure", "media", "facsimile", "anchor", "egXML"}


def _loc(tag: str) -> str:
    return tag.split("}")[-1] if isinstance(tag, str) else ""


def element_text(el: ET.Element, skip_notes: bool = True) -> tuple[str, int]:
    """Serialise a TEI element subtree to plain text. Returns (text, notes_omitted)."""
    out: list[str] = []
    notes = [0]

    def walk(e: ET.Element) -> None:
        tag = _loc(e.tag)
        if tag == "note" and skip_notes:
            notes[0] += 1
            if e.tail:
                out.append(e.tail)
            return
        if tag in SKIP_TAGS:
            if e.tail:
                out.append(e.tail)
            return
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
        if tag in ("space", "caesura"):
            out.append(" ")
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
    return normalize_text("".join(out)), notes[0]


def _txt(el: ET.Element | None) -> str:
    if el is None:
        return ""
    return clean_ws("".join(el.itertext()))


def _person_name(rs: ET.Element) -> str:
    for tag in ("persName", "orgName", "name"):
        el = rs.find(NS + tag)
        if el is not None and _txt(el):
            return _txt(el)
    return ""


def parse_tei(raw: bytes) -> dict:
    root = ET.fromstring(raw)
    hdr = root.find(NS + "teiHeader")
    meta: dict = {
        "titles": [], "title_main": None, "author": None, "editors": [], "funders": [],
        "principals": [], "resp": [], "authority": None, "publisher": None,
        "pub_place": None, "availability_status": None, "availability_text": None,
        "licence_urls": [], "licence_text": None, "idno": [], "dates": [],
        "notes": [], "bibl": [], "keywords": [], "lang_usage": [], "changes": [],
        "xml_id": root.get(XML_ID),
    }
    if hdr is not None:
        fd = hdr.find(NS + "fileDesc")
        if fd is not None:
            ts = fd.find(NS + "titleStmt")
            if ts is not None:
                for t in ts.findall(NS + "title"):
                    tt = _txt(t)
                    if tt:
                        meta["titles"].append({"type": t.get("type"), "text": tt})
                        if meta["title_main"] is None or t.get("type") == "main":
                            meta["title_main"] = tt
                meta["author"] = _txt(ts.find(NS + "author")) or None
                for ed in ts.findall(NS + "editor"):
                    t = _txt(ed)
                    if t:
                        meta["editors"].append(t)
                for f in ts.findall(NS + "funder"):
                    t = _txt(f)
                    if t:
                        meta["funders"].append(t)
                for p in ts.findall(NS + "principal"):
                    t = _txt(p)
                    if t:
                        meta["principals"].append(t)
                for rs in ts.findall(NS + "respStmt"):
                    r = _txt(rs.find(NS + "resp"))
                    n = _person_name(rs)
                    if r or n:
                        meta["resp"].append({"resp": r, "name": n})
            ps = fd.find(NS + "publicationStmt")
            if ps is not None:
                meta["authority"] = _txt(ps.find(NS + "authority")) or None
                meta["publisher"] = _txt(ps.find(NS + "publisher")) or None
                meta["pub_place"] = _txt(ps.find(NS + "pubPlace")) or None
                for idn in ps.findall(NS + "idno"):
                    t = _txt(idn)
                    if t:
                        meta["idno"].append(t)
                for d in ps.findall(NS + "date"):
                    t = d.get("when-iso") or d.get("when") or _txt(d)
                    if t:
                        meta["dates"].append(t)
                av = ps.find(NS + "availability")
                if av is not None:
                    meta["availability_status"] = av.get("status")
                    paras = [_txt(p) for p in av.findall(NS + "p")]
                    meta["availability_text"] = clean_ws(" ".join(p for p in paras if p)) or None
                    for r in av.iter(NS + "ref"):
                        if r.get("type") == "licence" and r.get("target"):
                            meta["licence_urls"].append(r.get("target"))
                    for l in av.iter(NS + "licence"):
                        if l.get("target"):
                            meta["licence_urls"].append(l.get("target"))
                        if _txt(l):
                            meta["licence_text"] = _txt(l)
            ns_ = fd.find(NS + "notesStmt")
            if ns_ is not None:
                for n in ns_.findall(NS + "note"):
                    t = _txt(n)
                    if t:
                        meta["notes"].append(t)
            sd = fd.find(NS + "sourceDesc")
            if sd is not None:
                for b in sd.iter(NS + "bibl"):
                    t = _txt(b)
                    if t:
                        meta["bibl"].append(t[:1500])
        pd = hdr.find(NS + "profileDesc")
        if pd is not None:
            for t in pd.iter(NS + "term"):
                tt = _txt(t)
                if tt:
                    meta["keywords"].append(tt)
            for lu in pd.iter(NS + "language"):
                t = _txt(lu)
                if t:
                    meta["lang_usage"].append(t)
        rd = hdr.find(NS + "revisionDesc")
        if rd is not None:
            for c in rd.iter(NS + "change"):
                meta["changes"].append({
                    "when": c.get("when-iso") or c.get("when"),
                    "who": c.get("who"),
                    "text": _txt(c)[:500],
                })
    text_el = root.find(NS + "text")
    lang_attr = text_el.get(XML_LANG) if text_el is not None else None
    body = text_el.find(NS + "body") if text_el is not None else None
    if body is not None:
        text, notes_omitted = element_text(body, skip_notes=True)
    else:
        text, notes_omitted = "", 0
    return {"meta": meta, "text": text, "lang_attr": lang_attr, "notes_omitted": notes_omitted}


LANG_MAP = {"san": "sa", "sa": "sa", "pi": "pi", "pli": "pi", "pra": "pra", "hi": "hi", "braj": "braj", "en": "en", "bo": "bo", "ta": "ta"}


def split_lang(lang_attr: str | None) -> tuple[str | None, str | None]:
    if not lang_attr:
        return None, None
    parts = lang_attr.replace("_", "-").split("-")
    lang = LANG_MAP.get(parts[0].lower(), parts[0].lower() or None)
    script = parts[1] if len(parts) > 1 and parts[1] else None
    if script:
        script = script[0].upper() + script[1:].lower() if len(script) == 4 else script
    return lang, script


def infer_script(text: str) -> str:
    deva = len(re.findall(r"[\u0900-\u097f]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return "Deva" if deva > lat else "Latn"


def license_short(urls: list[str], text: str | None, status: str | None) -> str | None:
    blob = " ".join(urls) + " " + (text or "")
    low = blob.lower()
    if "by-sa" in low:
        m = re.search(r"(\d\.\d)", low)
        return f"CC BY-SA {m.group(1)}" if m else "CC BY-SA"
    if "by-nc-sa" in low:
        m = re.search(r"(\d\.\d)", low)
        return f"CC BY-NC-SA {m.group(1)}" if m else "CC BY-NC-SA"
    if "by-nc" in low:
        return "CC BY-NC"
    if "creativecommons.org/licenses/by/" in low:
        return "CC BY"
    if "opensource.org/licenses/mit" in low or "mit licence" in low or "mit license" in low:
        return "MIT"
    if "public domain" in low:
        return "Public Domain"
    if urls:
        return urls[0]
    if status == "restricted":
        return "Restricted — see rights (SARIT availability)"
    return None


def extract_commentator(title: str) -> str | None:
    for pat in (
        r"(?i)with (.+?)'s commentary",
        r"(?i)with (?:the )?commentar(?:y|ies) (?:of|by) (.+)",
        r"(?i)^(.+?)'s commentary",
    ):
        m = re.search(pat, title)
        if m:
            c = m.group(1).strip().rstrip(".")
            if c and len(c) < 80:
                return c
    return None


def build_item(fname: str, raw: bytes, parsed: dict) -> dict:
    stem = fname[:-4]
    meta = parsed["meta"]
    text = parsed["text"]
    title = meta.get("title_main") or stem
    lang, script = split_lang(parsed["lang_attr"])
    if not script:
        script = infer_script(text)
    if not lang:
        lang = None
    year = None
    for d in meta.get("dates", []):
        m = re.search(r"((?:19|20)\d{2})", str(d))
        if m:
            year = m.group(1)
            break
    if not year:
        for idn in meta.get("idno", []):
            m = re.match(r"^((?:19|20)\d{2})-\d{2}-\d{2}$", idn)
            if m:
                year = m.group(1)
                break
    lic = license_short(meta.get("licence_urls", []), meta.get("licence_text") or meta.get("availability_text"), meta.get("availability_status"))
    rights = meta.get("availability_text")
    if rights and len(rights) > 2000:
        rights = rights[:1997].rstrip() + "..."
    return {
        "source": "sarit",
        "source_item_id": f"sarit:{stem}",
        "source_url": f"https://github.com/sarit/SARIT-corpus/blob/{BRANCH}/{fname}",
        "download_url": f"https://raw.githubusercontent.com/sarit/SARIT-corpus/{BRANCH}/{fname}",
        "text_path": f"text/{stem}.txt.gz",
        "title": title,
        "title_sa": None,
        "author": meta.get("author"),
        "commentator": extract_commentator(title),
        "translator": None,
        "editor": "; ".join(meta.get("editors", [])) or None,
        "publisher": meta.get("publisher"),
        "year": year,
        "language": lang,
        "script": script,
        "pages": None,
        "license": lic,
        "rights": rights,
        "metadata": {
            "id": stem,
            "repo_file": fname,
            "source_sha256": sha256(raw),
            "source_bytes": len(raw),
            "text_chars": len(text),
            "text_lines": text.count("\n"),
            "notes_omitted": parsed["notes_omitted"],
            "quality": "ok" if len(text) > 50 else "empty",
            "tei": meta,
        },
    }


# ---------------------------------------------------------------------------
# repo + harvest
# ---------------------------------------------------------------------------

def ensure_clone() -> str:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    if not (CLONE / ".git").exists():
        if CLONE.exists():
            import shutil
            shutil.rmtree(CLONE)
        print(f"[clone] {REPO_URL} -> {CLONE}", flush=True)
        subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO_URL, str(CLONE)], check=True)
    else:
        try:
            subprocess.run(["git", "-C", str(CLONE), "fetch", "--depth", "1", "origin", BRANCH], check=True, timeout=180)
            subprocess.run(["git", "-C", str(CLONE), "reset", "--hard", f"origin/{BRANCH}"], check=True, timeout=60)
        except Exception as e:  # noqa: BLE001
            print(f"[clone] WARN update failed, using existing checkout: {e}", flush=True)
    try:
        return subprocess.run(["git", "-C", str(CLONE), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def harvest(refresh: bool = False) -> dict[str, dict]:
    commit = ensure_clone()
    cache: dict[str, dict] = {} if refresh else (load_json(CACHE_PATH, default={}) or {})
    files = sorted(p.name for p in CLONE.glob("*.xml") if p.name not in SKIP_FILES)
    print(f"[sarit] {len(files)} TEI texts in repo (commit {commit[:10]}), {len(cache)} cached", flush=True)
    errors = 0
    for i, fname in enumerate(files, 1):
        stem = fname[:-4]
        if stem in cache and (OUT / cache[stem]["text_path"]).exists():
            continue
        try:
            raw = (CLONE / fname).read_bytes()
            parsed = parse_tei(raw)
            gzip_write(OUT / "text" / f"{stem}.txt.gz", parsed["text"])
            cache[stem] = build_item(fname, raw, parsed)
        except Exception as e:  # noqa: BLE001
            errors += 1
            print(f"[sarit] ERROR {fname}: {type(e).__name__}: {e}", flush=True)
        if i % 20 == 0 or i == len(files):
            save_json(CACHE_PATH, cache)
            print(f"[sarit] {i}/{len(files)} processed, {errors} errors", flush=True)
    save_json(CACHE_PATH, cache)
    return cache


def write_outputs(cache: dict[str, dict], commit: str) -> None:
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
    langs: dict[str, int] = {}
    scripts: dict[str, int] = {}
    licences: dict[str, int] = {}
    for it in items:
        langs[it.get("language") or "unknown"] = langs.get(it.get("language") or "unknown", 0) + 1
        scripts[it.get("script") or "unknown"] = scripts.get(it.get("script") or "unknown", 0) + 1
        licences[it.get("license") or "unknown"] = licences.get(it.get("license") or "unknown", 0) + 1
    manifest = {
        "source": "sarit",
        "name": "SARIT — Search and Retrieval of Indic Texts corpus",
        "base_url": "https://github.com/sarit/SARIT-corpus",
        "generated_at": now_iso(),
        "repo_commit": commit,
        "count": len(items),
        "text_files": len(text_files),
        "text_bytes_gz": text_bytes,
        "text_chars": raw_chars,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "scripts": scripts,
        "licenses": dict(sorted(licences.items(), key=lambda kv: -kv[1])),
        "skipped_files": sorted(SKIP_FILES),
        "notes": (
            "One item per TEI XML text at the root of sarit/SARIT-corpus. Header metadata comes "
            "from the TEI teiHeader; body text is serialised from <body> into UTF-8 plain text "
            "(verse lines preserved; editorial <note> apparatus omitted and counted in "
            "metadata.notes_omitted; the raw XML is at source_url). 00-sarit-tei-header-template.xml "
            "and saritcorpus.xml (collection metadata, empty body) are not texts and are skipped. "
            "Rights: SARIT files are mostly marked availability status=restricted with per-file "
            "licence/rights text (many CC BY-SA 3.0/4.0, some MIT, some all rights reserved); "
            "see per-item license and rights."
        ),
    }
    save_json(OUT / "manifest.json", manifest)
    print(f"[write] {len(items)} items, {len(text_files)} text files, {text_bytes/1e6:.1f} MB gz, {raw_chars/1e6:.1f} M chars", flush=True)


README = """# SARIT — Search and Retrieval of Indic Texts corpus

Source: <https://github.com/sarit/SARIT-corpus> (git clone, branch `master`).
SARIT publishes TEI XML editions of Sanskrit and Indic texts (philosophy, grammar,
Ayurveda, dharmaśāstra, kāvya, Purāṇa, Tantra, …) in Latin transliteration and
Devanagari.

## What was harvested

- Every TEI XML text at the repository root ({count} texts; `00-sarit-tei-header-template.xml`
  and `saritcorpus.xml` — collection metadata with an empty body — are not texts).
- TEI header parsed into item fields + `metadata.tei` (titles, author, editors,
  funders, respStmt, publisher, availability status/text, licence URLs, notes,
  source bibl, keywords, revision changes).
- `<body>` serialised to clean UTF-8 plain text: verse lines (`<l>`) preserved,
  `<lb/>`/`<pb/>` become line breaks, `<app>`/`<choice>` resolved to lemma/regularised
  form, editorial `<note>` apparatus omitted (counted in `metadata.notes_omitted`;
  the raw XML is at `source_url`).

## Output (Source raw contract)

```
catalog/raw/sarit/
  items.jsonl          # one JSON object per line
  text/<id>.txt.gz     # clean UTF-8 plain text, gzip
  manifest.json        # counts, bytes, languages, scripts, licences, repo commit
  README.md
```

Item fields: `source="sarit"`, `source_item_id="sarit:<id>"` (id = XML filename
stem), `source_url` = GitHub blob URL, `download_url` = raw.githubusercontent URL,
`text_path="text/<id>.txt.gz"`, `title`, `author`, `commentator` (only when the
title names a commentary), `editor`, `publisher`, `year` (publication date year),
`language` (ISO 639: `sa`, `hi`, `braj`, …; `null` when the TEI `<text>` has no
`xml:lang`), `script` (`Latn` / `Deva`), `license`, `rights`, and `metadata`
with the full raw TEI header, repo file, sha256, bytes, text chars/lines,
`notes_omitted`, `quality`.

Notes:
- `title_sa` is `null` (the TEI title is kept as-is in `title`; Devanagari titles
  are not separately provided by SARIT).
- `license`: normalised short name when a licence URL/text is present
  (`CC BY-SA 3.0/4.0`, `MIT`, …); otherwise `Restricted — see rights (SARIT availability)`.
  `rights` holds the SARIT availability text. Many SARIT files are marked
  `availability status="restricted"` — respect the per-item rights.
- `year` is the SARIT publication date year (from `publicationStmt/date` or
  `idno` date); source edition dates are in `metadata.tei.bibl` / `dates`.

## How to run

```bash
python pipeline/sources/sarit/harvest_sarit.py            # clone/update + parse + write
python pipeline/sources/sarit/harvest_sarit.py --status   # cache status
python pipeline/sources/sarit/harvest_sarit.py --write    # rebuild outputs from cache
python pipeline/sources/sarit/harvest_sarit.py --refresh  # re-parse all texts
```

The git clone lives in `~/.capy/work/gk-sources/sarit/` (outside the project
folder); parse cache in `~/.capy/work/gk-sources/sarit_cache.json`. Re-running
skips finished items.

## Licence / rights

Per-file: see `license` and `rights` on each item and the TEI `<availability>`
element in the raw XML. SARIT states no responsibility for unauthorised use that
infringes the rights of copyright owners.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest SARIT corpus into catalog/raw/sarit/")
    ap.add_argument("--refresh", action="store_true", help="ignore parse cache")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--write", action="store_true", help="only rebuild outputs from cache")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "text").mkdir(parents=True, exist_ok=True)
    if args.status:
        cache = load_json(CACHE_PATH, default={}) or {}
        print(f"sarit cached: {len(cache)}")
        return 0
    t0 = time.time()
    if args.write:
        cache = load_json(CACHE_PATH, default={}) or {}
        commit = "unknown"
        try:
            commit = subprocess.run(["git", "-C", str(CLONE), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        except Exception:  # noqa: BLE001
            pass
    else:
        commit = ensure_clone()
        cache = harvest(args.refresh)
    write_outputs(cache, commit)
    (OUT / "README.md").write_text(README.format(count=len(cache)), encoding="utf-8")
    print(f"[done] {time.time() - t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
