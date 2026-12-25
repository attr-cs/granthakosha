#!/usr/bin/env python3
"""Verify cosmogony citations against the local corpus and the web.

1. Bhagavata Purana citations (vedabase.cc/sb/X/Y/Z): the verse must exist in the
   local vedabase harvest, and at least one name token of either endpoint (or the
   custom quote) should appear in the verse translation / verse text. Mismatches
   are reported for manual review (they are not automatically wrong: group verses
   often name only the parent).
2. All source_urls in beings.jsonl and relations.jsonl are checked over HTTP
   (Wikipedia URLs via the MediaWiki API, others via HEAD/GET).

Usage:
  python pipeline/genealogy/cosmogony/verify_sources.py [--urls] [--sb]
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data" / "genealogy" / "cosmogony"
sys.path.insert(0, str(HERE))
import sources  # noqa: E402

FOLD = str.maketrans({"ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ṃ": "m", "ṁ": "m", "ḥ": "h", "ṣ": "s", "ś": "s", "ṭ": "t", "ḍ": "d", "ṇ": "n", "ñ": "n", "ṅ": "n", "ē": "e", "ō": "o"})
STOP = {"the", "and", "of", "son", "daughter", "wife", "lord", "king", "goddess", "god", "mother", "father", "brother", "sister", "great", "sage", "sages", "divine", "celestial", "serpent", "serpents", "demon", "demons", "naga", "nagas", "deva", "devas", "asura", "asuras", "rakshasa", "rakshasas", "yaksha", "yakshas", "kinnara", "kinnaras", "pitris", "human", "humans", "earth", "heaven", "world", "worlds", "with", "from", "that", "this", "his", "her", "their", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "twenty", "hundred", "thousand"}
GROUP_REFS = {"6.6.2", "6.6.23", "6.6.27", "6.6.29-31", "6.6.38-39", "6.6.5", "6.6.20", "4.1.41", "9.1.16", "1.3.11", "1.3.17", "1.3.20", "3.20.48"}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.translate(FOLD).lower()


def loose(s: str) -> str:
    for a, b in (("sh", "s"), ("ch", "c"), ("th", "t"), ("bh", "b"), ("dh", "d"), ("ph", "p"), ("kh", "k"), ("gh", "g"), ("jh", "j"), ("aa", "a"), ("ee", "i"), ("oo", "u")):
        s = s.replace(a, b)
    return s


def tokens(name: str) -> set[str]:
    out = set()
    for t in re.findall(r"[a-z]+", fold(name)):
        if len(t) >= 3 and t not in STOP:
            out.add(t)
            out.add(loose(t))
    return out


def load(path: Path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def check_sb():
    beings = {b["id"]: b for b in load(DATA / "beings.jsonl")}
    rels = load(DATA / "relations.jsonl")
    idx = sources.sb_index()
    problems = []
    checked = 0
    for r in rels:
        url = r.get("source_url") or ""
        m = re.search(r"vedabase\.cc/sb/(\d+)/(\d+)/([^/]+)/?", url)
        if not m:
            continue
        ref = f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
        checked += 1
        if ref not in idx:
            problems.append(("MISSING_VERSE", ref, r["from_id"], r["relation"], r["to_id"]))
            continue
        tr, _url, vt = idx[ref]
        hay = fold(tr) + " " + fold(vt)
        hay += " " + loose(hay)
        # custom quote?
        q = ""
        if ':"' in r["source"]:
            q = r["source"].split(':"', 1)[1]
        hay += " " + fold(q)
        a, b = beings.get(r["from_id"], {}), beings.get(r["to_id"], {})
        ta = tokens(a.get("name", "")) | tokens(" ".join(a.get("aliases", [])))
        tb = tokens(b.get("name", "")) | tokens(" ".join(b.get("aliases", [])))
        hit_a = any(t in hay for t in ta)
        hit_b = any(t in hay for t in tb)
        if not (hit_a or hit_b):
            kind = "GROUP_VERSE" if ref in GROUP_REFS else "NAME_NOT_IN_VERSE"
            problems.append((kind, ref, r["from_id"], r["relation"], r["to_id"], tr[:140]))
    # beings source urls
    for b in beings.values():
        for u in b.get("source_urls", []):
            m = re.search(r"vedabase\.cc/sb/(\d+)/(\d+)/([^/]+)/?", u)
            if m:
                ref = f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
                if ref not in idx:
                    problems.append(("BEING_MISSING_VERSE", ref, b["id"]))
    real = [p for p in problems if p[0] != "GROUP_VERSE"]
    group = [p for p in problems if p[0] == "GROUP_VERSE"]
    print(f"SB relations checked: {checked}; problems: {len(real)}; group-verse (accepted): {len(group)}")
    for p in real:
        print("  ", p)
    return real


def check_urls():
    from concurrent.futures import ThreadPoolExecutor

    beings = load(DATA / "beings.jsonl")
    rels = load(DATA / "relations.jsonl")
    urls = set()
    for b in beings:
        urls.update(b.get("source_urls", []))
    for r in rels:
        if r.get("source_url"):
            urls.add(r["source_url"])
    sb_urls = sorted(u for u in urls if "vedabase.cc/sb/" in u)
    wiki = sorted(u for u in urls if "en.wikipedia.org/wiki/" in u)
    other = sorted(u for u in urls if "en.wikipedia.org/wiki/" not in u and "vedabase.cc/sb/" not in u)
    bad = []
    # Wikipedia batch check via API
    titles = [urllib.parse.unquote(u.split("/wiki/", 1)[1]) for u in wiki]
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        q = urllib.parse.urlencode({"action": "query", "titles": "|".join(chunk), "format": "json", "redirects": "1"})
        req = urllib.request.Request("https://en.wikipedia.org/w/api.php?" + q, headers={"User-Agent": "Granthakosha-genealogy/1.0 (citation check)"})
        data = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except Exception as e:
                if "429" in str(e) and attempt < 3:
                    import time
                    time.sleep(5 * (attempt + 1))
                    continue
                bad.append(("WIKI_API_ERROR", str(e)))
                break
        if data is None:
            continue
        pages = data.get("query", {}).get("pages", {})
        for pid, page in pages.items():
            if pid == "-1" or "missing" in page:
                bad.append(("WIKI_MISSING", page.get("title")))
    print(f"Wikipedia URLs: {len(wiki)}; missing: {len([b for b in bad if b[0]=='WIKI_MISSING'])}")
    for b in bad:
        print("  ", b)
    print(f"Bhagavata URLs: {len(sb_urls)} (checked against the local vedabase corpus by --sb, not over HTTP)")

    def probe(u):
        last = ""
        for method in ("HEAD", "GET"):
            try:
                req = urllib.request.Request(u, method=method, headers={"User-Agent": "Mozilla/5.0 Granthakosha-citation-check"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if 200 <= resp.status < 400:
                        return (u, None)
            except Exception as e:
                last = str(e)
        return (u, last)

    other_bad = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for u, err in ex.map(probe, other):
            if err:
                other_bad.append((u, err))
    print(f"Other URLs: {len(other)}; unreachable: {len(other_bad)}")
    for u, e in other_bad:
        print("  ", u, "->", e)
    return bad, other_bad


if __name__ == "__main__":
    do_all = "--sb" not in sys.argv and "--urls" not in sys.argv
    if do_all or "--sb" in sys.argv:
        check_sb()
    if do_all or "--urls" in sys.argv:
        check_urls()
