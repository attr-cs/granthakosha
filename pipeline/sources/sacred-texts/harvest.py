#!/usr/bin/env python3
"""Harvest Sacred-Texts Hinduism (archive.sacred-texts.com/hin) — English translations + Sanskrit texts.

The live https://sacred-texts.com/hin/index.htm now redirects to a redesigned site; the
original static archive is served at https://archive.sacred-texts.com/hin/index.htm and is
what this harvester reads (canonical URLs are recorded in metadata).

One item per book:
  * books that offer the site's own full-text archive (`*.txt.gz` or `*txt.zip`) are taken
    from that archive (plain text with `[p. N]` page markers);
  * other books are crawled page by page inside the book's directory (HTML -> plain text,
    pages concatenated with `===== [<page>] <url> =====` markers);
  * section index pages (Upanishads, Satapatha Brahmana, Nivedita, Tagore, Bain) are
    expanded to their sub-books; the Mahabharata (Ganguli) uses `maha/mahatxt.zip`.

Output (Source raw contract):
  catalog/raw/sacred-texts/items.jsonl
  catalog/raw/sacred-texts/text/<id>.txt.gz
  catalog/raw/sacred-texts/state.json
  catalog/raw/sacred-texts/manifest.json
  catalog/raw/sacred-texts/README.md

Cache (resumable, pipeline/sources/sacred-texts/cache/):
  index.html, roots/<key>.html, books/<key>.<ext>, html/<key>/<page>.html, books.json

Usage:
  python pipeline/sources/sacred-texts/harvest.py                 # discover + fetch + build
  python pipeline/sources/sacred-texts/harvest.py --phase discover
  python pipeline/sources/sacred-texts/harvest.py --phase fetch --workers 8
  python pipeline/sources/sacred-texts/harvest.py --phase build
  python pipeline/sources/sacred-texts/harvest.py --status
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
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SOURCE = "sacred-texts"
BASE = "https://archive.sacred-texts.com"
HIN_URL = BASE + "/hin/index.htm"
CANONICAL_BASE = "https://sacred-texts.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
RAW_DIR = HERE.parents[2] / "catalog" / "raw" / SOURCE
LOG_PATH = HERE / "harvest.log"
LICENSE = "Public domain (US) / Creative Commons per sacred-texts.com copyrights page"
RIGHTS = (
    "Most texts are public domain in the US (published <=1922, or 1923-1964 without renewal); "
    "some are Creative Commons or used with permission. See https://sacred-texts.com/cnote.htm "
    "and the per-item metadata.copyright."
)
SANSKRIT_BOOKS = {"rvsan", "mbs", "rys", "bgs"}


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


def fetch(url: str, timeout: int = 45, retries: int = 4) -> bytes:
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (404, 410):
                raise
            time.sleep(2 * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"fetch failed {url}: {last}")


def fetch_cached(url: str, path: Path, timeout: int = 45) -> bytes:
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes()
    data = fetch(url, timeout=timeout)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return data


def clean_inline(s: str) -> str:
    s = htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def natural_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def key_from_href(href: str) -> str:
    """rigveda/index.htm -> rigveda; sbr/sbe12/index.htm -> sbr__sbe12; ../goth/vav/index.htm -> goth__vav; manu.htm -> manu."""
    h = href.strip()
    if h.startswith("../goth/vav"):
        h = "goth/vav" + h[len("../goth/vav"):]
    h = re.sub(r"^\.\./", "", h)
    h = re.sub(r"^\./", "", h)
    h = re.sub(r"^hin/", "", h)
    h = re.sub(r"/?index\.html?$", "", h)
    h = re.sub(r"\.html?$", "", h)
    h = h.strip("/").replace("/", "__")
    h = re.sub(r"[^A-Za-z0-9_.-]+", "_", h)
    return h or "index"


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def parse_main_index(html: str) -> list[dict]:
    """Parse the Hinduism index into book entries with section, title, author, year, description."""
    entries = []
    heads = []
    for m in re.finditer(r"<h([1-4])[^>]*>(.*?)</h\1>", html, flags=re.S | re.I):
        t = clean_inline(m.group(2))
        if t:
            heads.append((m.start(), t))
    starts = [m.start() for m in re.finditer(r'<span\s+class="c_t"\s*>', html, flags=re.I)]
    for i, st in enumerate(starts):
        en = starts[i + 1] if i + 1 < len(starts) else min(len(html), st + 4000)
        block = html[st:en]
        am = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, flags=re.S | re.I)
        if not am:
            continue
        href = htmlmod.unescape(am.group(1)).strip()
        title = clean_inline(am.group(2))
        if not href or href.startswith(("#", "http", "mailto", "javascript")):
            continue
        if href.startswith("../") and not href.startswith("../goth/vav/"):
            continue
        if href.endswith((".txt", ".jpg", ".gif", ".png", ".zip")):
            continue
        author = None
        year = None
        desc = None
        ca = re.search(r'<span\s+class="c_a"\s*>(.*?)</span>', block, flags=re.S | re.I)
        if ca:
            author = clean_inline(ca.group(1)) or None
        cd = re.search(r'<span\s+class="c_d"\s*>(.*?)</span>', block, flags=re.S | re.I)
        if cd:
            year = clean_inline(cd.group(1)) or None
        cb = re.search(r'<span\s+class="c_b"\s*>(.*?)</span>', block, flags=re.S | re.I)
        if cb:
            desc = clean_inline(cb.group(1)) or None
        if not year:
            ym = re.search(r"\[(\d{4}(?:-\d{2,4})?)\]", clean_inline(block[:1500]))
            if ym:
                year = ym.group(1)
        section = None
        for pos, t in heads:
            if pos < st:
                section = t
            else:
                break
        entries.append({
            "href": href,
            "url": urllib.parse.urljoin(HIN_URL, href),
            "title": title,
            "author": author,
            "year": year,
            "description": desc,
            "section": section,
        })
    # fallback: book links not wrapped in <span class="c_t"> (e.g. bain/index.htm, etc/index.htm)
    have = {e["href"] for e in entries}
    for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', html, flags=re.S | re.I):
        href = htmlmod.unescape(m.group(1)).strip()
        if href in have or href.startswith(("#", "http", "mailto", "javascript", "../")):
            continue
        if not (href.endswith(".htm") or href.endswith(".html") or href.endswith("/")):
            continue
        if href.endswith((".txt", ".jpg", ".gif", ".png", ".zip")):
            continue
        title = clean_inline(m.group(2))
        if not title:
            continue
        section = None
        for pos, t in heads:
            if pos < m.start():
                section = t
            else:
                break
        entries.append({"href": href, "url": urllib.parse.urljoin(HIN_URL, href), "title": title,
                        "author": None, "year": None, "description": None, "section": section})
        have.add(href)
    seen = set()
    out = []
    for e in entries:
        if e["url"] in seen:
            continue
        seen.add(e["url"])
        out.append(e)
    return out


def parse_root_page(html: str, url: str) -> dict:
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.S | re.I)
    h2 = re.search(r"<h2[^>]*>(.*?)</h2>", html, flags=re.S | re.I)
    h3 = re.search(r"<h3[^>]*>(.*?)</h3>", html, flags=re.S | re.I)
    h4 = re.search(r"<h4[^>]*>(.*?)</h4>", html, flags=re.S | re.I)
    title_tag = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.S | re.I)
    meta_desc = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html, flags=re.I)
    meta_copy = re.search(r'<meta[^>]+name="copyright"[^>]+content="([^"]*)"', html, flags=re.I)
    meta_keywords = re.search(r'<meta[^>]+name="keywords"[^>]+content="([^"]*)"', html, flags=re.I)
    canonical = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"', html, flags=re.I)
    zips = []
    for m in re.finditer(r'<a[^>]+href="([^"]+\.(?:txt\.gz|zip))"[^>]*>(.*?)</a>', html, flags=re.S | re.I):
        zips.append({"url": urllib.parse.urljoin(url, htmlmod.unescape(m.group(1))), "label": clean_inline(m.group(2))})
    links = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"', html, flags=re.I):
        h = htmlmod.unescape(m.group(1)).strip()
        if not h or h.startswith(("#", "javascript:", "mailto:")):
            continue
        links.append(urllib.parse.urljoin(url, h))
    desc = None
    pm = re.search(r"</table>\s*</center>\s*<hr[^>]*>(.*?)<p[^>]*>(.*?)</p>", html, flags=re.S | re.I)
    if pm:
        desc = clean_inline(pm.group(2)) or None
    if not desc and meta_desc:
        desc = clean_inline(meta_desc.group(1)) or None
    return {
        "h1": clean_inline(h1.group(1)) if h1 else None,
        "h2": clean_inline(h2.group(1)) if h2 else None,
        "h3": clean_inline(h3.group(1)) if h3 else None,
        "h4": clean_inline(h4.group(1)) if h4 else None,
        "title_tag": clean_inline(title_tag.group(1)) if title_tag else None,
        "meta_description": clean_inline(meta_desc.group(1)) if meta_desc else None,
        "meta_copyright": clean_inline(meta_copy.group(1)) if meta_copy else None,
        "meta_keywords": clean_inline(meta_keywords.group(1)) if meta_keywords else None,
        "canonical": canonical.group(1) if canonical else None,
        "zips": zips,
        "links": links,
        "description": desc,
    }


def is_html_url(u: str) -> bool:
    p = urllib.parse.urlparse(u).path.lower()
    return p.endswith((".htm", ".html", "/")) or "." not in os.path.basename(p)


def discover(workers: int = 8) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    roots_dir = CACHE / "roots"
    roots_dir.mkdir(exist_ok=True)
    index_html = fetch_cached(HIN_URL, CACHE / "index.html").decode("utf-8", errors="replace")
    entries = parse_main_index(index_html)
    log(f"main index: {len(entries)} book entries")

    def get_root(e):
        key = key_from_href(e["href"])
        path = roots_dir / f"{key}.html"
        try:
            data = fetch_cached(e["url"], path)
            return key, parse_root_page(data.decode("utf-8", errors="replace"), e["url"])
        except Exception as ex:  # noqa: BLE001
            log(f"root fetch failed {e['url']}: {ex}")
            return key, None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        root_meta = dict(ex.map(get_root, entries))

    books: dict[str, dict] = {}
    for e in entries:
        key = key_from_href(e["href"])
        rm = root_meta.get(key) or {}
        books[key] = {
            "key": key, "href": e["href"], "root_url": e["url"], "entry": e,
            "root_meta": rm, "is_section_index": False, "zip_url": None, "crawl_prefix": None,
        }

    def add_book(href: str, parent: dict | None = None, section: str | None = None):
        url = urllib.parse.urljoin(HIN_URL, href)
        key = key_from_href(href)
        if key in books:
            return key
        path = roots_dir / f"{key}.html"
        try:
            data = fetch_cached(url, path)
            rm = parse_root_page(data.decode("utf-8", errors="replace"), url)
        except Exception as ex:  # noqa: BLE001
            log(f"sub-book fetch failed {url}: {ex}")
            return None
        books[key] = {
            "key": key, "href": href, "root_url": url,
            "entry": {"href": href, "url": url, "title": rm.get("h1") or key, "author": None, "year": None,
                      "description": rm.get("description"), "section": section or (parent or {}).get("entry", {}).get("section")},
            "root_meta": rm, "is_section_index": False, "zip_url": None, "crawl_prefix": None,
        }
        return key

    for key in list(books.keys()):
        b = books[key]
        rm = b["root_meta"] or {}
        zips = rm.get("zips") or []
        if zips:
            b["zip_url"] = zips[0]["url"]
        root_dir = b["root_url"].rsplit("/", 1)[0] + "/"
        sub_books = []
        single_pages = []
        for u in rm.get("links", []):
            if not u.startswith(BASE):
                continue
            p = urllib.parse.urlparse(u).path
            if not is_html_url(u):
                continue
            if u == b["root_url"]:
                continue
            if p.endswith("/index.htm") or p.endswith("/index.html"):
                if u.startswith(root_dir) and u != root_dir + "index.htm":
                    sub_books.append(u)
                elif re.search(r"/hin/m\d+/index\.htm$", p):
                    sub_books.append(u)
            elif u.startswith(root_dir) and p.endswith((".htm", ".html")):
                single_pages.append(u)
        b["sub_books"] = sorted(set(sub_books))
        b["single_pages"] = sorted(set(single_pages))
        is_dir_index = b["root_url"].rstrip("/").endswith(("/index.htm", "/index.html")) or b["root_url"].endswith("/")
        if not zips and is_dir_index and (b["sub_books"] or key in ("upan", "niv", "tagore", "sbr", "bain", "maha")):
            b["is_section_index"] = True

    for key in list(books.keys()):
        b = books[key]
        if not b["is_section_index"]:
            continue
        if key == "maha":
            continue
        if key == "bain":
            for u in b["sub_books"]:
                p = urllib.parse.urlparse(u).path
                href = p[len("/hin/"):] if p.startswith("/hin/") else p.lstrip("/")
                add_book(href, parent=b)
            continue
        if key == "tagore":
            for u in b["single_pages"]:
                name = os.path.basename(urllib.parse.urlparse(u).path)
                if name in ("postoffc.htm",):
                    add_book("tagore/" + name, parent=b)
            continue
        for u in b["sub_books"]:
            p = urllib.parse.urlparse(u).path
            if p.startswith("/hin/"):
                add_book(p[len("/hin/"):], parent=b)
            elif p.startswith("/goth/"):
                add_book("../" + p[1:], parent=b)

    for key in list(books.keys()):
        b = books[key]
        if b["is_section_index"] and not b["zip_url"]:
            del books[key]
    if "maha" in books and books["maha"].get("zip_url"):
        for k in [k for k in books if re.fullmatch(r"m\d\d", k)]:
            del books[k]

    for key, b in books.items():
        if b["zip_url"]:
            continue
        root = b["root_url"]
        p = urllib.parse.urlparse(root).path
        if p.endswith("/index.htm") or p.endswith("/index.html") or p.endswith("/"):
            b["crawl_prefix"] = root.rsplit("/", 1)[0] + "/"
        else:
            base_noext = p.rsplit(".", 1)[0]
            cand = BASE + base_noext + "/"
            if any(u.startswith(cand) for u in b["root_meta"].get("links", [])):
                b["crawl_prefix"] = cand
            else:
                b["crawl_prefix"] = None

    all_roots = {b["root_url"] for b in books.values()}
    for key, b in books.items():
        b["exclude_urls"] = sorted(all_roots - {b["root_url"]})

    data = {"generated_at": now_iso(), "books": books}
    tmp = CACHE / "books.json.tmp"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, CACHE / "books.json")
    n_zip = sum(1 for b in books.values() if b["zip_url"])
    n_crawl = sum(1 for b in books.values() if not b["zip_url"] and b["crawl_prefix"])
    n_single = sum(1 for b in books.values() if not b["zip_url"] and not b["crawl_prefix"])
    log(f"discovered {len(books)} books: {n_zip} with full-text archive, {n_crawl} to crawl, {n_single} single-page")
    return data


# ---------------------------------------------------------------------------
# Fetch (archives + HTML crawl)
# ---------------------------------------------------------------------------

def fetch_archives(books: dict, workers: int = 4) -> None:
    books_dir = CACHE / "books"
    books_dir.mkdir(parents=True, exist_ok=True)
    todo = []
    for key, b in books.items():
        if not b["zip_url"]:
            continue
        ext = ".txt.gz" if b["zip_url"].lower().endswith(".txt.gz") else ".zip"
        dest = books_dir / f"{key}{ext}"
        if dest.exists() and dest.stat().st_size > 0:
            continue
        todo.append((b["zip_url"], dest))
    log(f"archives: {len(todo)} to download ({sum(1 for b in books.values() if b['zip_url'])} total)")

    def dl(item):
        url, dest = item
        try:
            data = fetch(url, timeout=300, retries=3)
            tmp = dest.with_suffix(dest.suffix + ".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, dest)
            log(f"  archive {dest.name}: {len(data) / 1e6:.2f} MB")
            return True
        except Exception as e:  # noqa: BLE001
            log(f"  archive FAILED {url}: {e}")
            return False

    if todo:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(dl, todo))


def crawl_book(key: str, b: dict, workers: int = 8) -> list[str]:
    prefix = b["crawl_prefix"]
    root = b["root_url"]
    if not prefix:
        path = CACHE / "html" / key / "index.html"
        try:
            fetch_cached(root, path)
            return [root]
        except Exception as e:  # noqa: BLE001
            log(f"  single page FAILED {root}: {e}")
            return []
    out_dir = CACHE / "html" / key
    out_dir.mkdir(parents=True, exist_ok=True)
    exclude = set(b.get("exclude_urls") or [])
    prefix_path = urllib.parse.urlparse(prefix).path

    def page_path(u: str) -> Path:
        rel = urllib.parse.urlparse(u).path[len(prefix_path):]
        rel = rel.replace("/", "__") or "index.html"
        if not rel.lower().endswith((".htm", ".html")):
            rel += ".html"
        return out_dir / rel

    def allowed(u: str) -> bool:
        if not u.startswith(prefix):
            return False
        if u in exclude:
            return False
        if not is_html_url(u):
            return False
        name = os.path.basename(urllib.parse.urlparse(u).path).lower()
        if name in ("pageidx.htm", "pageidx.html"):
            return False
        return True

    seen: set[str] = {root}
    queue: deque[str] = deque([root])
    pages: list[str] = []
    cond = threading.Condition()
    active = {"n": 0}
    t0 = time.time()

    def worker():
        while True:
            with cond:
                while not queue and active["n"] > 0:
                    cond.wait(timeout=0.5)
                if not queue and active["n"] == 0:
                    return
                u = queue.popleft()
                active["n"] += 1
            try:
                path = page_path(u)
                try:
                    data = fetch_cached(u, path)
                except Exception as e:  # noqa: BLE001
                    log(f"  crawl FAILED {u}: {e}")
                    continue
                with cond:
                    pages.append(u)
                    if len(pages) % 100 == 0:
                        log(f"    {key}: {len(pages)} pages crawled ({time.time() - t0:.0f}s)")
                try:
                    html = data.decode("utf-8", errors="replace")
                except Exception:
                    continue
                new_urls = []
                for m in re.finditer(r'<a[^>]+href="([^"]+)"', html, flags=re.I):
                    h = htmlmod.unescape(m.group(1)).strip()
                    if not h or h.startswith(("#", "javascript:", "mailto:")):
                        continue
                    nu = urllib.parse.urljoin(u, h).split("#", 1)[0]
                    if allowed(nu):
                        new_urls.append(nu)
                if new_urls:
                    with cond:
                        added = False
                        for nu in new_urls:
                            if nu not in seen:
                                seen.add(nu)
                                queue.append(nu)
                                added = True
                        if added:
                            cond.notify_all()
            finally:
                with cond:
                    active["n"] -= 1
                    if not queue and active["n"] == 0:
                        cond.notify_all()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    pages = sorted(set(pages), key=natural_key)
    log(f"  crawled {key}: {len(pages)} pages in {time.time() - t0:.0f}s")
    return pages


def fetch_html(books: dict, workers: int = 8, only: str = "") -> None:
    todo = []
    for key, b in books.items():
        if b["zip_url"]:
            continue
        if only and key != only:
            continue
        todo.append((key, b))
    todo.sort(key=lambda kb: len((kb[1].get("root_meta") or {}).get("links") or []))
    log(f"crawl: {len(todo)} books to crawl")
    t0 = time.time()
    for i, (key, b) in enumerate(todo, 1):
        pages = crawl_book(key, b, workers=workers)
        b["html_pages"] = pages
        if i % 5 == 0 or i == len(todo):
            log(f"crawl progress {i}/{len(todo)} books in {time.time() - t0:.0f}s")
    tmp = CACHE / "books.json.tmp"
    tmp.write_text(json.dumps({"generated_at": now_iso(), "books": books}, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, CACHE / "books.json")


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def html_to_text(html: str) -> tuple[str, str | None]:
    """Extract main content text from a sacred-texts HTML page. Returns (text, citation)."""
    s = html
    s = re.sub(r"<script\b[^>]*>.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<style\b[^>]*>.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<noscript\b[^>]*>.*?</noscript>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<iframe\b[^>]*>.*?</iframe>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<map\b[^>]*>.*?</map>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<area\b[^>]*>", " ", s, flags=re.I)
    bi = s.lower().find("<body")
    if bi >= 0:
        s = s[bi:]
    ni = s.lower().find("<nav")
    if ni >= 0:
        s = s[:ni]
    hi = s.lower().find("<hr")
    if 0 <= hi < 3000:
        s = s[hi:]
    s = re.sub(r"<p>\s*<hr[^>]*>\s*<center>.*?</center>\s*$", "", s, flags=re.S | re.I)
    s = re.sub(r"<center>\s*<a[^>]+href=[^>]*>\s*(?:Next|Previous|Index)[^<]*</a>.*?</center>\s*$", "", s, flags=re.S | re.I)
    citation = None
    cm = re.search(r'<font[^>]*color="GREEN"[^>]*>(.*?)</font>', s, flags=re.S | re.I)
    if cm:
        citation = clean_inline(cm.group(1))
        s = s[:cm.start()] + s[cm.end():]
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:p|div|tr|li|h[1-6]|blockquote|pre)>", "\n", s, flags=re.I)
    s = re.sub(r"<hr[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = htmlmod.unescape(s)
    s = s.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.strip() for ln in s.split("\n")]
    out: list[str] = []
    blank = 0
    for ln in lines:
        if ln:
            blank = 0
            out.append(ln)
        else:
            blank += 1
            if blank <= 1:
                out.append("")
    return "\n".join(out).strip(), citation


def clean_plain_text(t: str) -> str:
    t = t.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    lines = [ln.rstrip() for ln in t.split("\n")]
    out: list[str] = []
    blank = 0
    for ln in lines:
        if ln.strip():
            blank = 0
            out.append(ln)
        else:
            blank += 1
            if blank <= 1:
                out.append("")
    return "\n".join(out).strip()


def devanagari_ratio(s: str) -> float:
    if not s:
        return 0.0
    dev = sum(1 for c in s if "\u0900" <= c <= "\u097f")
    lat = sum(1 for c in s if ("a" <= c <= "z") or ("A" <= c <= "Z"))
    tot = dev + lat
    return dev / tot if tot else 0.0


def parse_people(author_raw: str | None, title: str) -> tuple[str | None, str | None]:
    if not author_raw:
        return None, None
    a = clean_inline(author_raw)
    low = a.lower()
    if "translator" in low or low.startswith("tr.") or "translated by" in low or low.startswith("tr "):
        name = re.sub(r"(?i)^(?:translated\s+by|tr\.?\s+by|tr\.?)\s*", "", a)
        name = re.sub(r"(?i),?\s*translator\s*$", "", name).strip(" ,")
        return None, name or None
    if low.startswith("by "):
        return a[3:].strip() or None, None
    return a, None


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


def build(books: dict) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    text_dir = RAW_DIR / "text"
    text_dir.mkdir(parents=True, exist_ok=True)
    items_path = RAW_DIR / "items.jsonl"
    state_path = RAW_DIR / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"processed": {}}
    processed = state.setdefault("processed", {})

    t0 = time.time()
    with items_path.open("a", encoding="utf-8", newline="\n") as items_f:
        for key in sorted(books.keys()):
            b = books[key]
            sid = f"st:{key}"
            fname = f"{key}.txt.gz"
            if sid in processed and (text_dir / fname).exists():
                continue
            entry = b.get("entry") or {}
            rm = b.get("root_meta") or {}
            parts: list[str] = []
            page_meta = []
            source_kind = None
            zip_url = b.get("zip_url")
            if zip_url:
                ext = ".txt.gz" if zip_url.lower().endswith(".txt.gz") else ".zip"
                zpath = CACHE / "books" / f"{key}{ext}"
                if not zpath.exists():
                    log(f"  missing archive for {key}: {zpath}")
                    continue
                if ext == ".txt.gz":
                    raw = gzip.open(zpath, "rt", encoding="utf-8", errors="replace").read()
                    text = clean_plain_text(raw)
                    source_kind = "txt.gz"
                    page_meta.append({"archive": zip_url, "file": zpath.name, "chars": len(text)})
                else:
                    zf = zipfile.ZipFile(zpath)
                    names = sorted([n for n in zf.namelist() if not n.endswith("/") and not n.startswith("__MACOSX")], key=natural_key)
                    for n in names:
                        data = zf.read(n)
                        if n.lower().endswith((".htm", ".html")):
                            t, _ = html_to_text(data.decode("utf-8", errors="replace"))
                        else:
                            t = clean_plain_text(data.decode("utf-8", errors="replace"))
                        if t:
                            parts.append(f"===== {n} =====\n\n{t}")
                            page_meta.append({"archive": zip_url, "file": n, "chars": len(t)})
                    text = "\n\n".join(parts).strip()
                    source_kind = "zip"
            else:
                pages = b.get("html_pages")
                if pages is None:
                    out_dir = CACHE / "html" / key
                    pages = []
                    if out_dir.exists():
                        prefix = b.get("crawl_prefix") or b["root_url"]
                        for p in sorted(out_dir.glob("*.html"), key=lambda x: natural_key(x.name)):
                            rel = p.name.replace("__", "/")
                            pages.append(prefix + rel)
                    if not pages:
                        pages = [b["root_url"]]
                for u in pages:
                    rel = urllib.parse.urlparse(u).path
                    if b.get("crawl_prefix") and u.startswith(b["crawl_prefix"]):
                        rel = rel[len(urllib.parse.urlparse(b["crawl_prefix"]).path):]
                    else:
                        rel = os.path.basename(rel)
                    rel = rel.replace("/", "__") or "index.html"
                    if not rel.lower().endswith((".htm", ".html")):
                        rel += ".html"
                    p = CACHE / "html" / key / rel
                    if not p.exists():
                        alt = CACHE / "html" / key / "index.html"
                        if alt.exists():
                            p = alt
                        else:
                            continue
                    t, cit = html_to_text(p.read_text(encoding="utf-8", errors="replace"))
                    if t:
                        parts.append(f"===== [{rel}] {u} =====\n\n{t}")
                    page_meta.append({"page": rel, "url": u, "chars": len(t), "citation": cit})
                text = "\n\n".join(parts).strip()
                source_kind = "html"

            if not text:
                quality = "empty"
                notes = "no text extracted"
            elif len(text) < 200:
                quality = "partial"
                notes = f"very short text ({len(text)} chars)"
            else:
                quality = "ok"
                notes = None

            title = entry.get("title") or rm.get("h1") or key
            author_raw = entry.get("author") or rm.get("h2") or rm.get("h3")
            author, translator = parse_people(author_raw, title)
            year = None
            for cand in (rm.get("h4"), entry.get("year")):
                if cand and re.search(r"(1[0-9]{3}|20[0-2][0-9])", str(cand)):
                    year = str(cand)
                    break
            if not year:
                year = entry.get("year") or rm.get("h4")
            if year:
                ym = re.search(r"(1[0-9]{3}|20[0-2][0-9])", year)
                year = ym.group(1) if ym else year.strip("[] ")
            desc = entry.get("description") or rm.get("description") or rm.get("meta_description")

            dr = devanagari_ratio(text)
            if key in SANSKRIT_BOOKS or dr >= 0.15:
                language = "sa"
                script = "Devanagari+Latn" if (dr < 0.85 and re.search(r"[A-Za-z]{4,}", text[:5000])) else "Devanagari"
            else:
                language = "en"
                script = "Latn"

            text_bytes = text.encode("utf-8")
            tmp = text_dir / (fname + ".tmp")
            with open(tmp, "wb") as rawf:
                with gzip.GzipFile(filename="", mode="wb", fileobj=rawf, compresslevel=9, mtime=0) as gz:
                    gz.write(text_bytes)
            os.replace(tmp, text_dir / fname)

            canonical = rm.get("canonical") or (CANONICAL_BASE + urllib.parse.urlparse(b["root_url"]).path)
            item = {
                "source": SOURCE,
                "source_item_id": sid,
                "source_url": b["root_url"],
                "download_url": zip_url or b["root_url"],
                "text_path": f"text/{fname}",
                "title": title,
                "title_sa": None,
                "author": author,
                "commentator": None,
                "translator": translator,
                "editor": None,
                "publisher": "sacred-texts.com (Internet Sacred Text Archive)",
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
                        "book_key": key,
                        "root_url": b["root_url"],
                        "canonical_url": canonical,
                        "source_kind": source_kind,
                        "archive_url": zip_url,
                        "section": entry.get("section"),
                        "index_entry": entry,
                        "root_meta": {k: v for k, v in rm.items() if k != "links"},
                        "description": desc,
                        "copyright": rm.get("meta_copyright"),
                        "keywords": rm.get("meta_keywords"),
                        "page_count": len(page_meta),
                        "pages": page_meta[:2000],
                        "text_sha256": hashlib.sha256(text_bytes).hexdigest(),
                        "text_chars": len(text),
                        "text_bytes": len(text_bytes),
                        "devanagari_ratio": round(dr, 3),
                        "harvested_at": now_iso(),
                    },
                },
            }
            items_f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
            items_f.flush()
            processed[sid] = {"file": fname, "sha256": item["metadata"]["raw"]["text_sha256"], "chars": len(text), "quality": quality}
            if len(processed) % 10 == 0:
                tmp_s = state_path.with_suffix(".json.tmp")
                tmp_s.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
                os.replace(tmp_s, state_path)
                log(f"built {len(processed)} items in {time.time() - t0:.0f}s")
    tmp_s = state_path.with_suffix(".json.tmp")
    tmp_s.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp_s, state_path)

    dedupe_items_jsonl(items_path)
    count = 0
    text_bytes = 0
    by_lang: Counter = Counter()
    by_section: Counter = Counter()
    by_kind: Counter = Counter()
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
        by_lang[str(it.get("language") or "?")] += 1
        by_section[str(raw.get("section") or "?")] += 1
        by_kind[str(raw.get("source_kind") or "?")] += 1
        by_quality[str(it.get("quality") or "?")] += 1
    dir_bytes = sum(p.stat().st_size for p in RAW_DIR.rglob("*") if p.is_file())
    manifest = {
        "source": SOURCE,
        "generated_at": now_iso(),
        "count": count,
        "bytes": dir_bytes,
        "text_bytes_uncompressed": text_bytes,
        "notes": "Sacred-Texts Hinduism (archive.sacred-texts.com/hin): one item per book; site full-text archives (.txt.gz/.zip) where available, otherwise HTML pages crawled and concatenated with page markers.",
        "languages": dict(by_lang),
        "sections": dict(by_section),
        "source_kind": dict(by_kind),
        "quality": dict(by_quality),
    }
    tmp_m = RAW_DIR / "manifest.json.tmp"
    tmp_m.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp_m, RAW_DIR / "manifest.json")
    write_readme(count, dir_bytes, text_bytes, dict(by_lang), dict(by_section), dict(by_kind), dict(by_quality))
    log(f"done: {count} items, {text_bytes / 1e6:.1f} MB text, {dir_bytes / 1e6:.1f} MB dir")


def write_readme(count: int, dir_bytes: int, text_bytes: int, by_lang: dict, by_section: dict, by_kind: dict, by_quality: dict) -> None:
    md = f"""# Sacred-Texts (Hinduism) — raw harvest

**Source:** [sacred-texts.com/hin](https://sacred-texts.com/hin/index.htm) — the Internet Sacred
Text Archive's Hinduism section: English translations of the Vedas, Upanishads, Puranas,
Mahabharata, Ramayana, Bhagavad Gita, Smriti, Vedanta and later texts, plus Sanskrit texts
(Rig Veda, Mahabharata, Ramayana, Bhagavad Gita in Devanagari + romanization).
The live `sacred-texts.com/hin/` now redirects to a redesigned site; the original static
archive is served at `https://archive.sacred-texts.com/hin/index.htm`, which is what was
harvested (canonical URLs are recorded in `metadata.raw.canonical_url`).

**How harvested:** the Hinduism index is parsed into book entries (title, translator/author,
year, description, section). For each book:
- if the book offers the site's own full-text archive (`*.txt.gz` or `*txt.zip`), that archive
  is downloaded and used as the text (plain text with `[p. N]` page markers);
- otherwise the book's HTML pages are crawled inside its directory (BFS, relative links only)
  and converted to plain text, concatenated with `===== [<page>] <url> =====` markers;
- section index pages (Upanishads, Satapatha Brahmana, Nivedita, Tagore, Bain) are expanded
  to their sub-books; the Mahabharata (Ganguli) uses `maha/mahatxt.zip`.

**Count:** {count:,} books · **text (gzip):** {text_bytes / 1e6:.1f} MB uncompressed · **total dir:** {dir_bytes / 1e6:.1f} MB

**By language:** {", ".join(f"{k}: {v}" for k, v in by_lang.items())}
**By source kind:** {", ".join(f"{k}: {v}" for k, v in by_kind.items())}
**By section:** {", ".join(f"{k}: {v}" for k, v in list(by_section.items())[:20])}
**Quality:** {", ".join(f"{k}: {v}" for k, v in by_quality.items())}

**License / rights:** most texts are public domain in the US (published <=1922, or 1923-1964
without renewal); some are Creative Commons or used with permission. See
[sacred-texts.com/cnote.htm](https://sacred-texts.com/cnote.htm). The site's meta copyright
("Public Domain and Creative Commons") is kept per item in `metadata.raw.copyright`.

**Item fields:** `source` = `sacred-texts`, `source_item_id` = `st:<book-key>` (e.g. `st:rigveda`,
`st:sbe01`, `st:sbr__sbe12`, `st:gita__agsgita`), `source_url` = book index page on
archive.sacred-texts.com, `download_url` = full-text archive URL when present else the index page,
`text_path` = `text/<book-key>.txt.gz`, `title`, `author` / `translator` (parsed from the index
entry), `year`, `language` (`en` or `sa`), `script`, `metadata.raw` = index entry, root-page
metadata, page list, copyright, text hash.

**Run:**
```
python pipeline/sources/sacred-texts/harvest.py                  # discover + fetch + build (resumable)
python pipeline/sources/sacred-texts/harvest.py --phase fetch --workers 8
python pipeline/sources/sacred-texts/harvest.py --phase build
python pipeline/sources/sacred-texts/harvest.py --status
```
Cache lives in `pipeline/sources/sacred-texts/cache/`. Log: `harvest.log`.

**Gaps:** the archive site is slow (~2 pages/s); a few pages may time out and are retried on
re-run. Some books are single long HTML pages (e.g. `gita/agsgita.htm`, `tagore/gitnjali.htm`).
The `etc/` journal-articles collection is harvested as one book. `maha` uses the site's
`mahatxt.zip` (Ganguli translation, 18 parvas in one archive) rather than the 18 `m01..m18`
chapter directories, so the parvas are not separate items.
"""
    (RAW_DIR / "README.md").write_text(md, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", default="all", choices=["all", "discover", "fetch", "build"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default="", help="crawl only this book key (debug)")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if args.status:
        bj = CACHE / "books.json"
        if bj.exists():
            books = json.loads(bj.read_text(encoding="utf-8"))["books"]
            log(f"status: {len(books)} books; archives={len(list((CACHE / 'books').glob('*')))}; html dirs={len(list((CACHE / 'html').glob('*')))}")
        if (RAW_DIR / "items.jsonl").exists():
            log(f"items.jsonl lines={sum(1 for _ in (RAW_DIR / 'items.jsonl').open(encoding='utf-8'))}")
        return 0

    if args.phase in ("all", "discover") or not (CACHE / "books.json").exists():
        data = discover(workers=args.workers)
    else:
        data = json.loads((CACHE / "books.json").read_text(encoding="utf-8"))
    books = data["books"]

    if args.phase in ("all", "fetch"):
        fetch_archives(books, workers=min(4, args.workers))
        fetch_html(books, workers=args.workers, only=args.only)

    if args.phase in ("all", "build"):
        build(books)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
