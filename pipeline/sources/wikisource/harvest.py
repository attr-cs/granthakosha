#!/usr/bin/env python3
"""Harvest Wikisource (sa.wikisource.org, hi.wikisource.org) via the MediaWiki API.

One item per text (root page): main-namespace pages are grouped by their root title
(the part before the first `/`), so a book split into chapter subpages becomes one
item whose text concatenates the pages in reading order. Standalone pages are items
of their own.

Text: wikitext is fetched in batches of 50 titles (POST), cleaned to plain text.
Pages that transclude ProofreadPage scans (`<pages index="X.djvu" from=.. to=.. />`)
are resolved to their Page:-namespace wikitext (ns 104) and concatenated with
`[p. N]` markers; the page's own wikitext is kept as intro/notes.

Output (Source raw contract):
  catalog/raw/wikisource/items.jsonl
  catalog/raw/wikisource/text/<id>.txt.gz
  catalog/raw/wikisource/state.json
  catalog/raw/wikisource/manifest.json
  catalog/raw/wikisource/README.md

Cache (resumable, under pipeline/sources/wikisource/cache/):
  pages_<wiki>.json          all main-namespace non-redirect titles
  wikitext_<wiki>.jsonl.gz   fetched page records (title, pageid, revid, timestamp, content, categories)
  indexpages_<wiki>.json     Page:-namespace title lists per ProofreadPage index
  proofread_<wiki>.jsonl.gz  fetched Page:-namespace records

Usage:
  python pipeline/sources/wikisource/harvest.py                 # all phases, both wikis
  python pipeline/sources/wikisource/harvest.py --phase pages
  python pipeline/sources/wikisource/harvest.py --phase wikitext --wiki sa
  python pipeline/sources/wikisource/harvest.py --phase proofread
  python pipeline/sources/wikisource/harvest.py --phase build
  python pipeline/sources/wikisource/harvest.py --status
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import html as htmlmod
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import threading
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SOURCE = "wikisource"
WIKIS = ("sa", "hi")
UA = "Granthakosha/0.1 (https://github.com/granthakosha; open catalog of Hindu texts)"
HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE / "cache"
RAW_DIR = HERE.parents[2] / "catalog" / "raw" / SOURCE
LOG_PATH = HERE / "harvest.log"
BATCH = 50
LICENSE = "CC BY-SA 4.0"
RIGHTS = "Wikisource contributors; Creative Commons Attribution-Share Alike 4.0 (some pages carry PD/other license templates in metadata.license_templates)"

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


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


# ---------------------------------------------------------------------------
# MediaWiki API (POST, batched, retrying)
# ---------------------------------------------------------------------------

def api(wiki: str, params: dict, retries: int = 7, timeout: int = 90) -> dict:
    p = dict(params, format="json", formatversion="2")
    url = f"https://{wiki}.wikisource.org/w/api.php"
    data = urllib.parse.urlencode(p).encode("utf-8")
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url, data=data,
                headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded", "Accept-Encoding": "gzip"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                wait = int(e.headers.get("Retry-After") or 0) or min(60, 5 * (attempt + 1))
                log(f"  429 on {wiki}; sleeping {wait}s")
                time.sleep(wait)
            elif e.code in (500, 502, 503, 504):
                time.sleep(min(60, 3 * (attempt + 1)))
            else:
                raise
        except Exception as e:  # noqa: BLE001 - network errors
            last = e
            time.sleep(min(30, 2 * (attempt + 1)))
    raise RuntimeError(f"API failed for {wiki}: {last}")


def chunks(seq: list, n: int):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


# ---------------------------------------------------------------------------
# Phase 1: page list
# ---------------------------------------------------------------------------

def phase_pages(wiki: str) -> list[str]:
    path = CACHE_DIR / f"pages_{wiki}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    pages: list[str] = []
    cont = None
    t0 = time.time()
    reqs = 0
    while True:
        p = {"action": "query", "list": "allpages", "apnamespace": "0", "aplimit": "500", "apfilterredir": "nonredirects"}
        if cont:
            p["apcontinue"] = cont
        d = api(wiki, p)
        reqs += 1
        pages.extend(x["title"] for x in d.get("query", {}).get("allpages", []))
        if "continue" in d:
            cont = d["continue"]["apcontinue"]
            time.sleep(0.25)
        else:
            break
    path.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    log(f"{wiki}: listed {len(pages)} main-namespace pages in {reqs} requests ({time.time() - t0:.0f}s)")
    return pages


# ---------------------------------------------------------------------------
# Phase 2: wikitext + categories
# ---------------------------------------------------------------------------

def load_jsonl_gz(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    try:
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
    except Exception as e:  # noqa: BLE001
        log(f"warning: could not read {path}: {e}")
    return out


def append_jsonl_gz(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "at", encoding="utf-8", compresslevel=6) as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def phase_wikitext(wiki: str, pages: list[str], max_batches: int = 0, workers: int = 4) -> None:
    cache = CACHE_DIR / f"wikitext_{wiki}.jsonl.gz"
    done = {r["title"] for r in load_jsonl_gz(cache)}
    todo = [t for t in pages if t not in done]
    log(f"{wiki}: wikitext cache has {len(done)} pages; {len(todo)} to fetch")
    if not todo:
        return
    t0 = time.time()
    batches = list(chunks(todo, BATCH))
    if max_batches:
        batches = batches[:max_batches]
    lock = threading.Lock()
    counter = {"n": 0}

    def fetch_batch(batch):
        d = api(wiki, {
            "action": "query", "titles": "|".join(batch),
            "prop": "revisions|categories", "rvprop": "content|timestamp|ids", "rvslots": "main",
            "cllimit": "max", "redirects": "1",
        })
        q = d.get("query", {})
        alias = {}
        for n in q.get("normalized", []):
            alias[n["from"]] = n["to"]
        for r in q.get("redirects", []):
            alias[r["from"]] = r["to"]
        recs = []
        for p in q.get("pages", []):
            title = p.get("title")
            revs = p.get("revisions") or []
            rev = revs[0] if revs else {}
            content = ((rev.get("slots") or {}).get("main") or {}).get("content", "")
            recs.append({
                "title": title,
                "pageid": p.get("pageid"),
                "missing": "missing" in p,
                "revid": rev.get("revid"),
                "timestamp": rev.get("timestamp"),
                "content": content,
                "categories": [c["title"] for c in p.get("categories", [])],
            })
        returned = {r["title"] for r in recs}
        for t in batch:
            tt = alias.get(t, t)
            if tt not in returned:
                recs.append({"title": tt, "pageid": None, "missing": True, "revid": None, "timestamp": None, "content": "", "categories": []})
        with lock:
            append_jsonl_gz(cache, recs)
            counter["n"] += 1
            if counter["n"] % 10 == 0 or counter["n"] == len(batches):
                log(f"{wiki}: wikitext {counter['n']}/{len(batches)} batches in {time.time() - t0:.0f}s")
        time.sleep(0.1)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(fetch_batch, batches))


# ---------------------------------------------------------------------------
# Phase 3: ProofreadPage transclusions -> Page: namespace wikitext
# ---------------------------------------------------------------------------

PAGES_TAG_RE = re.compile(r"<pages\b([^>]*?)/?>", re.S | re.I)
ATTR_RE = re.compile(r'([a-zA-Z_]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s/>]+))')


def parse_pages_tags(content: str) -> list[dict]:
    tags = []
    for m in PAGES_TAG_RE.finditer(content or ""):
        attrs = {}
        for am in ATTR_RE.finditer(m.group(1)):
            attrs[am.group(1).lower()] = am.group(2) if am.group(2) is not None else (am.group(3) if am.group(3) is not None else am.group(4))
        if "index" in attrs:
            tags.append(attrs)
    return tags


def expand_range(spec: str) -> list[int]:
    out: list[int] = []
    for part in (spec or "").split(","):
        part = part.strip().translate(DEV_DIGITS)
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            try:
                a, b = int(a), int(b)
            except ValueError:
                continue
            if a <= b and b - a < 5000:
                out.extend(range(a, b + 1))
        else:
            try:
                out.append(int(part))
            except ValueError:
                continue
    return out


def tag_page_numbers(attrs: dict, index_pages: dict[str, dict[int, str]] | None = None) -> list[int]:
    """Numbers requested by a <pages> tag (from/to/include/exclude)."""
    nums: list[int] = []
    if "include" in attrs:
        nums = expand_range(attrs["include"])
    elif "from" in attrs and "to" in attrs:
        try:
            a = int(attrs["from"].translate(DEV_DIGITS))
            b = int(attrs["to"].translate(DEV_DIGITS))
        except ValueError:
            return []
        if a <= b and b - a < 5000:
            nums = list(range(a, b + 1))
    elif index_pages and attrs.get("index") in index_pages:
        nums = sorted(index_pages[attrs["index"]].keys())
    if "exclude" in attrs:
        ex = set(expand_range(attrs["exclude"]))
        nums = [n for n in nums if n not in ex]
    step = attrs.get("step")
    if step:
        try:
            st = int(step)
            if st > 1:
                nums = nums[::st]
        except ValueError:
            pass
    return nums


def page_num_from_title(title: str) -> int | None:
    tail = title.rsplit("/", 1)[-1].translate(DEV_DIGITS)
    try:
        return int(tail)
    except ValueError:
        return None


def page_namespace(wiki: str) -> str:
    """ProofreadPage 'Page' namespace id (104 on sa, 250 on hi)."""
    d = api(wiki, {"action": "query", "meta": "siteinfo", "siprop": "namespaces"})
    ns = d.get("query", {}).get("namespaces", {})
    items = ns.values() if isinstance(ns, dict) else ns
    for n in items:
        if str(n.get("canonical", "")).lower() == "page" or n.get("name") in ("पृष्ठ", "पृष्ठम्", "Page"):
            return str(n.get("id"))
    return "104"


def phase_proofread(wiki: str, pages: list[str], workers: int = 4) -> None:
    page_ns = page_namespace(wiki)
    log(f"{wiki}: Page namespace id = {page_ns}")
    wt = load_jsonl_gz(CACHE_DIR / f"wikitext_{wiki}.jsonl.gz")
    by_title = {r["title"]: r for r in wt}
    # collect <pages> tags
    index_needed: dict[str, set[int]] = {}
    tag_count = 0
    for r in wt:
        for attrs in parse_pages_tags(r.get("content", "")):
            tag_count += 1
            idx = attrs["index"]
            nums = tag_page_numbers(attrs)
            index_needed.setdefault(idx, set())
            if nums:
                index_needed[idx].update(nums)
    log(f"{wiki}: {tag_count} <pages> tags across {len(index_needed)} ProofreadPage indexes")
    if not index_needed:
        return

    # list Page: namespace titles per index (ns 104), cached
    idx_cache_path = CACHE_DIR / f"indexpages_{wiki}.json"
    idx_cache: dict[str, dict[str, str]] = {}
    if idx_cache_path.exists():
        try:
            idx_cache = json.loads(idx_cache_path.read_text(encoding="utf-8"))
        except Exception:
            idx_cache = {}
    changed = False
    for idx in sorted(index_needed):
        if idx in idx_cache:
            continue
        titles: list[str] = []
        cont = None
        prefix = idx + "/"
        while True:
            p = {"action": "query", "list": "allpages", "apnamespace": page_ns, "apprefix": prefix, "aplimit": "500"}
            if cont:
                p["apcontinue"] = cont
            d = api(wiki, p)
            titles.extend(x["title"] for x in d.get("query", {}).get("allpages", []))
            if "continue" in d:
                cont = d["continue"]["apcontinue"]
                time.sleep(0.1)
            else:
                break
        idx_cache[idx] = {t: t for t in titles}
        changed = True
        if len(idx_cache) % 25 == 0:
            idx_cache_path.write_text(json.dumps(idx_cache, ensure_ascii=False), encoding="utf-8")
            log(f"{wiki}: listed Page: titles for {len(idx_cache)}/{len(index_needed)} indexes")
        time.sleep(0.1)
    if changed:
        idx_cache_path.write_text(json.dumps(idx_cache, ensure_ascii=False), encoding="utf-8")

    # build number -> Page: title map per index
    num_map: dict[str, dict[int, str]] = {}
    for idx, tmap in idx_cache.items():
        nm: dict[int, str] = {}
        for t in tmap:
            n = page_num_from_title(t)
            if n is not None and n not in nm:
                nm[n] = t
        num_map[idx] = nm

    # collect needed Page: titles
    needed: set[str] = set()
    pt_prefix = "पृष्ठम्:" if wiki == "sa" else "पृष्ठ:"
    for r in wt:
        content = r.get("content", "")
        for attrs in parse_pages_tags(content):
            idx = attrs["index"]
            nm = num_map.get(idx, {})
            nums = tag_page_numbers(attrs, {idx: nm})
            for n in nums:
                t = nm.get(n)
                if t:
                    needed.add(t)
        for m in re.finditer(r"\{\{\s*(?:पृष्ठम्|पृष्ठ|Page)\s*:\s*([^}|]+?)\s*\}\}", content):
            t = m.group(1).strip()
            if not t:
                continue
            if not re.match(r"^(?:पृष्ठम्|पृष्ठ|Page)\s*:", t):
                t = pt_prefix + t
            needed.add(t)
    log(f"{wiki}: {len(needed)} Page: namespace pages referenced by transclusions")

    pr_cache = CACHE_DIR / f"proofread_{wiki}.jsonl.gz"
    done = {r["title"] for r in load_jsonl_gz(pr_cache)}
    todo = sorted(needed - done)
    log(f"{wiki}: proofread cache has {len(done)}; {len(todo)} to fetch")
    if not todo:
        return
    t0 = time.time()
    batches = list(chunks(todo, BATCH))
    lock = threading.Lock()
    counter = {"n": 0}

    def fetch_batch(batch):
        d = api(wiki, {
            "action": "query", "titles": "|".join(batch),
            "prop": "revisions", "rvprop": "content|timestamp|ids", "rvslots": "main",
        })
        q = d.get("query", {})
        recs = []
        for p in q.get("pages", []):
            revs = p.get("revisions") or []
            rev = revs[0] if revs else {}
            content = ((rev.get("slots") or {}).get("main") or {}).get("content", "")
            recs.append({
                "title": p.get("title"), "pageid": p.get("pageid"), "missing": "missing" in p,
                "revid": rev.get("revid"), "timestamp": rev.get("timestamp"), "content": content,
            })
        with lock:
            append_jsonl_gz(pr_cache, recs)
            counter["n"] += 1
            if counter["n"] % 10 == 0 or counter["n"] == len(batches):
                log(f"{wiki}: proofread {counter['n']}/{len(batches)} batches in {time.time() - t0:.0f}s")
        time.sleep(0.1)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(fetch_batch, batches))


# ---------------------------------------------------------------------------
# Wikitext -> plain text
# ---------------------------------------------------------------------------

REMOVE_TEMPLATES = {
    "rh", "running header", "runningheader", "nop", "dhr", "rule", "page break", "pagebreak",
    "header", "pd-1996", "pd-old", "pd-old-70", "pd-old-80", "pd-old-100", "pd-us", "pd-self",
    "authority control", "reflist", "smallrefs", "references", "multicol", "multicol-end",
    "multicol-end", "div col", "div col end", "columns", "columns-end", "gap", "clear",
    "pagequality", "defaultsort", "index", "***", "cquote", "block center", "blockcenter",
    "blockcenter-end", "block center end", "left", "right", "center", "c", "larger", "smaller",
    "xx-larger", "xxx-larger", "xxxx-larger", "x-larger", "xx-smaller", "xxx-smaller",
    "smaller block", "smaller-block", "outdent", "indent", "sc", "u", "underline", "nowrap",
    "lang", "unicode", "bold", "b", "i", "italic", "sup", "sub", "small", "big", "font",
    "gap", "hanging indent", "hanging-indent", "poem", "poem end", "verse", "verse end",
    "blockquote", "block quote", "quote", "quotation", "drop initial", "dropinitial",
    "drop-cap", "dropcap", "drop cap", "di", "di end", "di-end", "dhr", "hr",
}
# templates whose last positional argument is the visible text (same as default heuristic)
# templates that should be removed entirely even though they have args:
REMOVE_ALWAYS = {
    "rh", "running header", "runningheader", "nop", "dhr", "rule", "page break", "pagebreak",
    "header", "pd-1996", "pd-old", "pd-old-70", "pd-old-80", "pd-old-100", "pd-us", "pd-self",
    "authority control", "reflist", "smallrefs", "references", "multicol", "multicol-end",
    "div col", "div col end", "columns", "columns-end", "clear", "pagequality", "defaultsort",
    "index", "***", "gap", "blockcenter-end", "block center end",
    "poem end", "verse end", "di end", "di-end",
    "पुराणानि", "पुराण", "वेद", "उपनिषद्", "template",
}
# templates whose last positional arg is the visible text
KEEP_LAST = {
    "c", "center", "left", "right", "larger", "smaller", "xx-larger", "xxx-larger", "xxxx-larger",
    "x-larger", "xx-smaller", "xxx-smaller", "smaller block", "smaller-block", "outdent", "indent",
    "sc", "u", "underline", "nowrap", "lang", "unicode", "bold", "b", "i", "italic", "sup", "sub",
    "small", "big", "font", "poem", "verse", "blockquote", "block quote", "quote", "quotation",
    "di", "hanging indent", "hanging-indent", "drop initial", "dropinitial", "drop-cap", "dropcap",
    "drop cap", "gap", "cquote", "block center", "blockcenter",
}


def find_templates(s: str) -> list[tuple[int, int, str]]:
    """Return top-level {{...}} spans (start, end, inner) with nesting handled."""
    out = []
    i = 0
    n = len(s)
    while i < n - 1:
        if s[i] == "{" and s[i + 1] == "{":
            depth = 1
            j = i + 2
            while j < n - 1 and depth > 0:
                if s[j] == "{" and s[j + 1] == "{":
                    depth += 1
                    j += 2
                elif s[j] == "}" and s[j + 1] == "}":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth == 0:
                out.append((i, j, s[i + 2:j - 2]))
                i = j
                continue
        i += 1
    return out


def split_args(inner: str) -> list[str]:
    parts = []
    depth_b = 0
    depth_l = 0
    cur = []
    i = 0
    n = len(inner)
    while i < n:
        c = inner[i]
        if c == "{" and i + 1 < n and inner[i + 1] == "{":
            depth_b += 1
            cur.append("{{")
            i += 2
            continue
        if c == "}" and i + 1 < n and inner[i + 1] == "}":
            depth_b = max(0, depth_b - 1)
            cur.append("}}")
            i += 2
            continue
        if c == "[" and i + 1 < n and inner[i + 1] == "[":
            depth_l += 1
            cur.append("[[")
            i += 2
            continue
        if c == "]" and i + 1 < n and inner[i + 1] == "]":
            depth_l = max(0, depth_l - 1)
            cur.append("]]")
            i += 2
            continue
        if c == "|" and depth_b == 0 and depth_l == 0:
            parts.append("".join(cur))
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    parts.append("".join(cur))
    return parts


def clean_wikitext(s: str, depth: int = 0) -> str:
    if not s:
        return ""
    if depth > 6:
        return s
    # comments
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    # malformed opening tags that never close on their line (e.g. "<span style=... \n text")
    s = re.sub(r"<(?:span|div|p|font|center|big|small|poem|b|i|u|blockquote|sup|sub)\b[^>\n]*(?=\n|$)", "", s, flags=re.I)
    # noinclude blocks (page headers/footers) and self-closing tags
    s = re.sub(r"<noinclude\b[^>]*>.*?</noinclude>", "", s, flags=re.S | re.I)
    s = re.sub(r"<noinclude\b[^>]*/>", "", s, flags=re.I)
    s = re.sub(r"<includeonly\b[^>]*>|</includeonly>", "", s, flags=re.I)
    s = re.sub(r"<ref\b[^>]*>.*?</ref>", "", s, flags=re.S | re.I)
    s = re.sub(r"<ref\b[^>]*/>", "", s, flags=re.I)
    s = re.sub(r"<(?:references|gallery|inputbox|score|timeline|syntaxhighlight|source|templatestyles|categorytree|mapframe|imagemap|indicator|pagequality)\b[^>]*>.*?</(?:references|gallery|inputbox|score|timeline|syntaxhighlight|source|templatestyles|categorytree|mapframe|imagemap|indicator|pagequality)>", "", s, flags=re.S | re.I)
    s = re.sub(r"<(?:references|pagequality|templatestyles|indicator)\b[^>]*/>", "", s, flags=re.I)
    # templates (top-level, recursive)
    for start, end, inner in reversed(find_templates(s)):
        parts = split_args(inner)
        name = parts[0].strip().lower()
        name = re.sub(r"\s+", " ", name)
        if name in REMOVE_ALWAYS:
            rep = ""
        elif name in KEEP_LAST or name in REMOVE_TEMPLATES:
            pos = [p for p in parts[1:] if "=" not in p.split("]]")[0][:40]]
            rep = clean_wikitext(pos[-1], depth + 1) if pos else ""
        else:
            # unknown template: keep last positional arg if any, else drop
            pos = [p for p in parts[1:] if "=" not in p.split("]]")[0][:40]]
            rep = clean_wikitext(pos[-1], depth + 1) if pos else ""
        s = s[:start] + rep + s[end:]
    # files / categories
    s = re.sub(r"\[\[\s*(?:File|Image|चित्र|फ़ाइल|फाइल|संचिका|दस्तावेज़)\s*:[^\]]*\]\]", "", s, flags=re.I)
    s = re.sub(r"\[\[\s*(?:Category|वर्गः|वर्ग|श्रेणी)\s*:[^\]]*\]\]", "", s, flags=re.I)
    # wiki links
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]*)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    # external links
    s = re.sub(r"\[(?:https?:|ftp:)?//[^\s\]]+\s+([^\]]*)\]", r"\1", s)
    s = re.sub(r"\[(?:https?:|ftp:)?//[^\s\]]+\]", "", s)
    # bold / italic
    s = s.replace("'''", "").replace("''", "")
    # headings
    s = re.sub(r"^\s*=+\s*(.*?)\s*=+\s*$", r"\1", s, flags=re.M)
    # tables
    s = re.sub(r"^\s*\{\|.*$", "", s, flags=re.M)
    s = re.sub(r"^\s*\|\}.*$", "", s, flags=re.M)
    s = re.sub(r"^\s*\|[-+].*$", "", s, flags=re.M)
    s = re.sub(r"^\s*[|!]\s*", "", s, flags=re.M)
    s = re.sub(r"^\s*[|!]\s*", "", s, flags=re.M)
    # list markers
    s = re.sub(r"^\s*[*#;:]+\s*", "", s, flags=re.M)
    # html tags
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:p|div|li|tr|h[1-6])>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = htmlmod.unescape(s)
    s = s.replace("\xa0", " ").replace("\u200b", "").replace("\u200d", "")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n[ \t]+", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def parse_header_template(content: str) -> dict:
    """Extract named params from the first {{header ...}} template."""
    for start, end, inner in find_templates(content or ""):
        parts = split_args(inner)
        if parts and parts[0].strip().lower() in ("header", "शीर्षक", "शिर्षक"):
            out = {}
            for p in parts[1:]:
                if "=" in p:
                    k, _, v = p.partition("=")
                    k = k.strip().lower()
                    v = v.strip()
                    if v:
                        out[k] = v
            return out
    return {}


def clean_param(v: str | None) -> str | None:
    if not v:
        return None
    v = re.sub(r"\[\[([^\]|]+)\|([^\]]*)\]\]", r"\2", v)
    v = re.sub(r"\[\[([^\]]+)\]\]", r"\1", v)
    v = re.sub(r"\{\{[^}]*\}\}", "", v)
    v = re.sub(r"<[^>]+>", "", v)
    v = htmlmod.unescape(v).strip(" \t\n|")
    return v or None


def natural_key(s: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def devanagari_ratio(s: str) -> float:
    if not s:
        return 0.0
    dev = sum(1 for c in s if "\u0900" <= c <= "\u097f")
    lat = sum(1 for c in s if ("a" <= c <= "z") or ("A" <= c <= "Z"))
    tot = dev + lat
    return dev / tot if tot else 0.0


# ---------------------------------------------------------------------------
# Phase 4: build items
# ---------------------------------------------------------------------------

def dedupe_items_jsonl(path: Path) -> int:
    """Keep one line per source_item_id (last wins), preserving first-seen order."""
    if not path.exists():
        return 0
    seen = {}
    order = []
    for line in path.open(encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            it = json.loads(line)
        except Exception:
            continue
        sid = it.get("source_item_id")
        if sid not in seen:
            order.append(sid)
        seen[sid] = it
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for sid in order:
            f.write(json.dumps(seen[sid], ensure_ascii=False, separators=(",", ":")) + "\n")
    try:
        os.replace(tmp, path)
    except PermissionError:
        with path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(tmp.read_text(encoding="utf-8"))
        try:
            tmp.unlink()
        except Exception:
            pass
    return len(order)


def load_num_map(wiki: str) -> dict:
    idx_cache_path = CACHE_DIR / f"indexpages_{wiki}.json"
    idx_cache = json.loads(idx_cache_path.read_text(encoding="utf-8")) if idx_cache_path.exists() else {}
    num_map: dict[str, dict[int, str]] = {}
    for idx, tmap in idx_cache.items():
        nm = {}
        for t in tmap:
            n = page_num_from_title(t)
            if n is not None and n not in nm:
                nm[n] = t
        num_map[idx] = nm
    return num_map


def expand_page_templates(content: str, pr: dict) -> tuple[str, int]:
    """Resolve {{पृष्ठम्:Title}} / {{पृष्ठ:Title}} / {{Page:Title}} transclusions to Page: wikitext."""
    count = 0

    def repl(m):
        nonlocal count
        t = m.group(1).strip()
        pt = pr.get(t)
        if not pt:
            for pfx in ("पृष्ठम्:", "पृष्ठ:", "Page:"):
                pt = pr.get(pfx + t)
                if pt:
                    break
        if not pt:
            return ""
        n = page_num_from_title(t)
        count += 1
        return f"\n[p. {n if n is not None else '?'}]\n{pt}\n"

    out = re.sub(r"\{\{\s*(?:पृष्ठम्|पृष्ठ|Page)\s*:\s*([^}|]+?)\s*\}\}", repl, content)
    return out, count


def build_root_item(wiki: str, root: str, members: list[str], by_title: dict, pr: dict, num_map: dict, text_dir: Path) -> dict:
    sid = f"ws:{wiki}:{root}"
    root_rec = by_title.get(root)
    root_cover: dict[str, set[int]] = {}
    if root_rec:
        for attrs in parse_pages_tags(root_rec.get("content", "")):
            idx = attrs["index"]
            nums = tag_page_numbers(attrs, {idx: num_map.get(idx, {})})
            root_cover.setdefault(idx, set()).update(nums)
    parts: list[str] = []
    page_meta = []
    cats: set[str] = set()
    license_templates: set[str] = set()
    for t in members:
        rec = by_title.get(t)
        if not rec:
            continue
        content = rec.get("content", "")
        for c in rec.get("categories", []):
            cats.add(re.sub(r"^(?:वर्गः|वर्ग|श्रेणी|Category)\s*:\s*", "", c))
        for tm in re.findall(r"\{\{\s*(PD[- ][^}|]*|CC[- ][^}|]*|GFDL[^}|]*)\}\}", content, flags=re.I):
            license_templates.add(tm.strip())
        tags = parse_pages_tags(content)
        content, n_pt = expand_page_templates(content, pr)
        own_text = clean_wikitext(content)
        page_parts = []
        if own_text:
            page_parts.append(own_text)
        for attrs in tags:
            idx = attrs["index"]
            nm = num_map.get(idx, {})
            nums = tag_page_numbers(attrs, {idx: nm})
            covered = root_cover.get(idx, set())
            if t != root and covered and set(nums) <= covered:
                continue
            for n in nums:
                pt = nm.get(n)
                if not pt:
                    continue
                ptext_raw = pr.get(pt)
                if not ptext_raw:
                    continue
                ptext = clean_wikitext(ptext_raw)
                if ptext:
                    page_parts.append(f"[p. {n}]\n{ptext}")
        if page_parts:
            parts.append(f"===== {t} =====\n\n" + "\n\n".join(page_parts))
        page_meta.append({
            "title": t, "pageid": rec.get("pageid"), "revid": rec.get("revid"),
            "timestamp": rec.get("timestamp"), "chars": len(own_text),
            "transclusion": bool(tags) or n_pt > 0,
        })
    text = "\n\n".join(parts).strip()
    if not text and root_rec:
        text = clean_wikitext(root_rec.get("content", ""))
    if not text:
        quality = "empty"
        notes = "no text extracted (empty page or unresolved transclusion)"
    elif len(text) < 80:
        quality = "partial"
        notes = f"very short text ({len(text)} chars)"
    else:
        quality = "ok"
        notes = None
    header = parse_header_template(root_rec.get("content", "")) if root_rec else {}
    if not header:
        for t in members[:5]:
            rec = by_title.get(t)
            if rec:
                h = parse_header_template(rec.get("content", ""))
                if h:
                    header = h
                    break
    title = clean_param(header.get("title")) or root
    title = re.sub(r"\{\{\s*PAGENAME\s*\}\}", root, title, flags=re.I)
    if title.strip() in ("", "PAGENAME"):
        title = root
    author = clean_param(header.get("author")) or clean_param(header.get("author1"))
    translator = clean_param(header.get("translator"))
    editor = clean_param(header.get("editor"))
    publisher = clean_param(header.get("publisher"))
    year_raw = clean_param(header.get("year")) or clean_param(header.get("date"))
    ym = re.search(r"(1[0-9]{3}|20[0-2][0-9])", year_raw or "")
    year = ym.group(1) if ym else None
    notes_hdr = clean_param(header.get("notes"))
    source_hdr = clean_param(header.get("source"))
    dr = devanagari_ratio(text)
    if dr >= 0.15:
        language = wiki
        script = "Devanagari"
    else:
        language = "en"
        script = "Latn"
    text_bytes = text.encode("utf-8")
    fname = f"{wiki}__{hashlib.sha1(root.encode('utf-8')).hexdigest()[:16]}.txt.gz"
    tmp = text_dir / (fname + ".tmp")
    with open(tmp, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as gz:
            gz.write(text_bytes)
    os.replace(tmp, text_dir / fname)
    is_dev = dr >= 0.15
    return {
        "source": SOURCE,
        "source_item_id": sid,
        "source_url": f"https://{wiki}.wikisource.org/wiki/{urllib.parse.quote(root.replace(' ', '_'))}",
        "download_url": f"https://{wiki}.wikisource.org/wiki/{urllib.parse.quote(root.replace(' ', '_'))}",
        "text_path": f"text/{fname}",
        "title": title,
        "title_sa": root if is_dev else None,
        "author": author,
        "commentator": None,
        "translator": translator,
        "editor": editor,
        "publisher": publisher,
        "year": year,
        "language": language,
        "script": script,
        "pages": None,
        "license": LICENSE,
        "rights": RIGHTS,
        "quality": quality,
        "quality_notes": notes,
        "metadata": {
            "raw": {
                "wiki": wiki,
                "root": root,
                "header_template": header,
                "notes": notes_hdr,
                "source_note": source_hdr,
                "categories": sorted(cats),
                "license_templates": sorted(license_templates),
                "wiki_pages": len(members),
                "pages": page_meta,
                "text_sha256": hashlib.sha256(text_bytes).hexdigest(),
                "text_chars": len(text),
                "text_bytes": len(text_bytes),
                "devanagari_ratio": round(dr, 3),
                "harvested_at": now_iso(),
            },
        },
    }


def _shard_worker(args):
    wiki, shard_idx, roots, text_dir_str, cache_dir_str = args
    cache_dir = Path(cache_dir_str)
    text_dir = Path(text_dir_str)
    wt = load_jsonl_gz(cache_dir / f"shard_{wiki}_{shard_idx}.jsonl.gz")
    by_title = {r["title"]: r for r in wt}
    pr = {r["title"]: r.get("content", "") for r in load_jsonl_gz(cache_dir / f"proofread_{wiki}.jsonl.gz")}
    num_map = load_num_map(wiki)
    out = []
    for root, members in roots:
        try:
            item = build_root_item(wiki, root, members, by_title, pr, num_map, text_dir)
            out.append(item)
        except Exception as e:  # noqa: BLE001
            log(f"{wiki}: ERROR building {root}: {e}")
    return out


def build_wiki(wiki: str, pages: list[str], items_f, text_dir: Path, state: dict, workers: int = 1) -> dict:
    groups: dict[str, list[str]] = {}
    for t in pages:
        root = t.split("/", 1)[0]
        groups.setdefault(root, []).append(t)
    stats = {"items": 0, "text_bytes": 0, "quality": Counter(), "languages": Counter()}
    processed = state.setdefault("processed", {})
    roots = [r for r in sorted(groups) if not (f"ws:{wiki}:{r}" in processed and (text_dir / processed[f"ws:{wiki}:{r}"]["file"]).exists())]
    log(f"{wiki}: {len(roots)} roots to build ({len(groups) - len(roots)} already done), workers={workers}")

    def record(item: dict) -> None:
        items_f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
        items_f.flush()
        raw = item["metadata"]["raw"]
        processed[item["source_item_id"]] = {
            "file": item["text_path"].split("/", 1)[-1], "sha256": raw["text_sha256"],
            "chars": raw["text_chars"], "quality": item["quality"],
        }
        stats["items"] += 1
        stats["text_bytes"] += int(raw["text_bytes"])
        stats["languages"][item["language"]] += 1
        stats["quality"][item["quality"]] += 1
        if stats["items"] % 200 == 0:
            log(f"{wiki}: built {stats['items']} items so far")

    if workers <= 1 or len(roots) < 300:
        wt = load_jsonl_gz(CACHE_DIR / f"wikitext_{wiki}.jsonl.gz")
        by_title = {r["title"]: r for r in wt}
        pr = {r["title"]: r.get("content", "") for r in load_jsonl_gz(CACHE_DIR / f"proofread_{wiki}.jsonl.gz")}
        num_map = load_num_map(wiki)
        for root in roots:
            try:
                item = build_root_item(wiki, root, sorted(groups[root], key=natural_key), by_title, pr, num_map, text_dir)
            except Exception as e:  # noqa: BLE001
                log(f"{wiki}: ERROR building {root}: {e}")
                continue
            record(item)
        return stats

    shards = [set() for _ in range(workers)]
    for root in roots:
        shards[int(hashlib.sha1(root.encode("utf-8")).hexdigest()[:8], 16) % workers].add(root)
    shard_paths = [CACHE_DIR / f"shard_{wiki}_{i}.jsonl.gz" for i in range(workers)]
    if not all(p.exists() for p in shard_paths):
        log(f"{wiki}: writing {workers} cache shards...")
        tmp_handles = [gzip.open(p.with_suffix(".gz.tmp"), "wt", encoding="utf-8", compresslevel=3) for p in shard_paths]
        with gzip.open(CACHE_DIR / f"wikitext_{wiki}.jsonl.gz", "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                root = str(rec.get("title", "")).split("/", 1)[0]
                idx = int(hashlib.sha1(root.encode("utf-8")).hexdigest()[:8], 16) % workers
                tmp_handles[idx].write(line + "\n")
        for h in tmp_handles:
            h.close()
        for i, p in enumerate(shard_paths):
            os.replace(p.with_suffix(".gz.tmp"), p)
        log(f"{wiki}: shards written")
    tasks = []
    for i in range(workers):
        rlist = [(r, sorted(groups[r], key=natural_key)) for r in roots if r in shards[i]]
        tasks.append((wiki, i, rlist, str(text_dir), str(CACHE_DIR)))
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    with ctx.Pool(processes=workers) as pool:
        for items in pool.imap_unordered(_shard_worker, tasks):
            for item in items:
                record(item)
    return stats


def write_readme(count: int, dir_bytes: int, text_bytes: int, by_wiki: dict, by_lang: dict, by_quality: dict) -> None:
    md = f"""# Wikisource — raw harvest

**Source:** [sa.wikisource.org](https://sa.wikisource.org/) (Sanskrit) and
[hi.wikisource.org](https://hi.wikisource.org/) (Hindi) — the Wikimedia Wikisource
libraries of typed/transcribed texts.

**How harvested:** MediaWiki API (`https://<wiki>.wikisource.org/w/api.php`, POST, batched 50 titles).
All main-namespace non-redirect pages are listed (`list=allpages`), their wikitext,
categories, revision ids and timestamps are fetched (`prop=revisions|categories`), and
pages are grouped into **one item per text** by root title (the part before the first `/`):
a book split into chapter subpages becomes one item whose text concatenates the pages in
natural order with `===== <page title> =====` markers. Pages that transclude ProofreadPage
scans (`<pages index="X.djvu" from=.. to=.. />`) are resolved to their `Page:`-namespace
wikitext (sa: ns 104 `पृष्ठम्`, hi: ns 250 `पृष्ठ`) and concatenated with `[p. N]` markers;
`{{पृष्ठम्:Title}}` / `{{Page:Title}}` transclusions are resolved the same way. Wikitext is cleaned to plain text
(templates, links, tables, headings, `<noinclude>` blocks stripped; visible text kept).

**Count:** {count:,} texts · **text (gzip):** {text_bytes / 1e6:.1f} MB uncompressed · **total dir:** {dir_bytes / 1e6:.1f} MB

**By wiki:** {", ".join(f"{k}: {v}" for k, v in by_wiki.items())}
**By language (detected):** {", ".join(f"{k}: {v}" for k, v in by_lang.items())}
**Quality:** {", ".join(f"{k}: {v}" for k, v in by_quality.items())}

**License / rights:** Wikisource content is available under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) unless a page carries another
license template (PD-1996, PD-old, etc. — collected in `metadata.raw.license_templates`).
Attribution: Wikisource contributors; each item links to its source page.

**Item fields:** `source` = `wikisource`, `source_item_id` = `ws:<wiki>:<root title>`,
`source_url` = wiki page of the root text, `text_path` = `text/<wiki>__<sha1(root)[:16]>.txt.gz`,
`title` = header-template title or root title, `title_sa` = root title (Devanagari),
`author` / `translator` / `editor` / `publisher` / `year` from the page's `{{{{header}}}}`
template when present, `language` = `sa` / `hi` / `en` (detected from script ratio),
`script` = `Devanagari` / `Latn`, `metadata.raw` = header template, categories, per-page
revision metadata, license templates, text hash.

**Run:**
```
python pipeline/sources/wikisource/harvest.py                # all phases (resumable)
python pipeline/sources/wikisource/harvest.py --phase build  # rebuild items from cache
python pipeline/sources/wikisource/harvest.py --status
```
Cache lives in `pipeline/sources/wikisource/cache/` (gzipped JSONL). Log: `harvest.log`.

**Gaps:** Some root pages are index/disambiguation stubs (header + links only) and are
flagged `quality=partial` or `quality=empty`; a few `<pages>` transclusions point at indexes
whose `Page:` pages are missing or unnumbered. Some root pages are redirects (their subpages
are still grouped under the redirect title; `source_url` follows the redirect). Wikitext
cleaning is heuristic — tables and complex templates may lose some formatting.
hi.wikisource contains much general Hindi literature (not only Hindu texts); the data
thread's relevance filter decides scope.
"""
    (RAW_DIR / "README.md").write_text(md, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wiki", default="sa,hi", help="comma-separated wikis: sa,hi")
    ap.add_argument("--phase", default="all", choices=["all", "pages", "wikitext", "proofread", "build"])
    ap.add_argument("--max-batches", type=int, default=0, help="limit wikitext batches (smoke test)")
    ap.add_argument("--workers", type=int, default=4, help="parallel API requests")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    wikis = [w.strip() for w in args.wiki.split(",") if w.strip()]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    text_dir = RAW_DIR / "text"
    text_dir.mkdir(parents=True, exist_ok=True)
    items_path = RAW_DIR / "items.jsonl"
    state_path = RAW_DIR / "state.json"

    if args.status:
        for w in wikis:
            pages = phase_pages(w) if (CACHE_DIR / f"pages_{w}.json").exists() else []
            wt = load_jsonl_gz(CACHE_DIR / f"wikitext_{w}.jsonl.gz")
            pr = load_jsonl_gz(CACHE_DIR / f"proofread_{w}.jsonl.gz")
            log(f"status {w}: pages={len(pages)} wikitext={len(wt)} proofread={len(pr)}")
        if items_path.exists():
            log(f"items.jsonl lines={sum(1 for _ in items_path.open(encoding='utf-8'))} text files={len(list(text_dir.glob('*.txt.gz')))}")
        return 0

    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"processed": {}}

    if args.phase in ("all", "pages", "wikitext", "proofread"):
        for w in wikis:
            pages = phase_pages(w)
            if args.phase in ("all", "wikitext"):
                phase_wikitext(w, pages, max_batches=args.max_batches, workers=args.workers)
            if args.phase in ("all", "proofread"):
                phase_proofread(w, pages, workers=args.workers)

    if args.phase in ("all", "build"):
        t0 = time.time()
        with items_path.open("a", encoding="utf-8", newline="\n") as items_f:
            for w in wikis:
                pages = phase_pages(w)
                st = build_wiki(w, pages, items_f, text_dir, state, workers=args.workers)
                log(f"{w}: built {st['items']} items, {st['text_bytes'] / 1e6:.1f} MB text in {time.time() - t0:.0f}s")
                tmp = state_path.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
                os.replace(tmp, state_path)
    if args.phase in ("all", "build"):
        dedupe_items_jsonl(items_path)
        # manifest + README from items.jsonl
        count = 0
        text_bytes = 0
        by_wiki: Counter = Counter()
        by_lang: Counter = Counter()
        by_quality: Counter = Counter()
        for line in items_path.open(encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                it = json.loads(line)
            except Exception:
                continue
            count += 1
            raw = (it.get("metadata") or {}).get("raw") or {}
            text_bytes += int(raw.get("text_bytes") or 0)
            by_wiki[str(raw.get("wiki") or "?")] += 1
            by_lang[str(it.get("language") or "?")] += 1
            by_quality[str(it.get("quality") or "?")] += 1
        dir_bytes = sum(p.stat().st_size for p in RAW_DIR.rglob("*") if p.is_file())
        manifest = {
            "source": SOURCE,
            "generated_at": now_iso(),
            "count": count,
            "bytes": dir_bytes,
            "text_bytes_uncompressed": text_bytes,
            "notes": "Wikisource sa + hi via MediaWiki API; one item per root text; wikitext cleaned to plain text; ProofreadPage transclusions resolved to Page: namespace wikitext.",
            "by_wiki": dict(by_wiki),
            "languages": dict(by_lang),
            "quality": dict(by_quality),
        }
        tmp = RAW_DIR / "manifest.json.tmp"
        tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, RAW_DIR / "manifest.json")
        write_readme(count, dir_bytes, text_bytes, dict(by_wiki), dict(by_lang), dict(by_quality))
        log(f"done: {count} items, {text_bytes / 1e6:.1f} MB text, {dir_bytes / 1e6:.1f} MB dir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
