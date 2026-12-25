"""Verify every relation's citation against the local raw texts.

For each relation, parse the citations in `source`, fetch the cited verse(s)
from catalog/raw, and check whether the names of both endpoints appear in the
cited text (exact verse, +/-1 verse window, or the chapter).

Usage: python pipeline/genealogy/dynasties/verify.py [--show-missing] [--show-window]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sources as S  # noqa: E402
from sources import loose  # noqa: E402

ROOT = HERE.parents[2]
DATA = ROOT / "data" / "genealogy" / "dynasties"

CITE_RE = re.compile(
    r"(Ramayana\s+(\d)\.(\d+)\.(\d+))|"
    r"(Mahabharata\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Bhagavata\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Vishnu Purana\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Harivamsha\s+(\d+))|"
    r"(Matsya Purana\s+(\d+))|"
    r"(Vamana Purana\s+(\d+)\.(\d+))|"
    r"(Brahmanda Purana\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Agni Purana\s+(\d+)\.(\d+))|"
    r"(Garuda Purana\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Kurma Purana\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Markandeya Purana\s+(\d+)\.(\d+))|"
    r"(Narada Purana\s+(\d+)\.(\d+)\.(\d+))|"
    r"(Bhagavad Gita\s+(\d+)\.(\d+))"
)


def load_gita() -> dict[tuple[int, int], str]:
    out = {}
    p = S.RAW / "vedabase" / "items.jsonl"
    if not p.exists():
        return out
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if '"vedabase:bg/' not in line:
                continue
            o = json.loads(line)
            rec = o["metadata"]["raw"]["record"]
            ref = rec.get("ref", "")
            parts = ref.split("/")
            if len(parts) == 3 and parts[0] == "bg":
                try:
                    out[(int(parts[1]), int(parts[2]))] = (rec.get("translation") or "") + " " + (rec.get("verse_text") or "")
                except ValueError:
                    pass
    return out


_GITA = None


def gita() -> dict[tuple[int, int], str]:
    global _GITA
    if _GITA is None:
        _GITA = load_gita()
    return _GITA


def _range_end(cite: re.Match) -> int | None:
    tail = cite.string[cite.end():cite.end() + 8]
    m = re.match(r"-(\d+)", tail)
    return int(m.group(1)) if m else None


def get_verses(cite: re.Match) -> list[str]:
    """Return the text(s) of the cited verse(s); empty list if not found."""
    g = cite.groups()
    hi = _range_end(cite)
    if g[0]:
        kanda = {1: "baala", 2: "ayodhya", 3: "aranya", 4: "kish", 5: "sundara", 6: "yuddha"}.get(int(g[1]))
        sarga, verse = int(g[2]), int(g[3])
        end = hi if hi and hi >= verse else verse
        return [r["sa"] + " " + r["en"] for r in S.ramayana() if r["kanda"] == kanda and r["sarga"] == sarga and verse <= r["verse"] <= end]
    if g[4]:
        pv, ch, vs = int(g[5]), int(g[6]), int(g[7])
        end = hi if hi and hi >= vs else vs
        return [r["text"] for r in S.mahabharata() if r["parva"] == pv and r["chapter"] == ch and vs <= r["verse"] <= end]
    if g[8]:
        sk, ch, vs = int(g[9]), int(g[10]), int(g[11])
        end = hi if hi and hi >= vs else vs
        out = []
        for r in S.bhp_chapter(sk, ch):
            if vs <= r["verse"] <= end:
                out.append(r["sa"] + " " + r["en"])
        return out
    if g[12]:
        bk, ch, vs = int(g[13]), int(g[14]), int(g[15])
        end = hi if hi and hi >= vs else vs
        return [r["text"] for r in S.purana("vishnu") if r["book"] == bk and r["chapter"] == ch and vs <= r["verse"] <= end]
    if g[16]:
        ch = int(g[17])
        return [r["text"] for r in S.harivamsha() if r["chapter"] == ch]
    if g[18]:
        ch = int(g[19])
        return [r["text"] for r in S.matsya() if r["chapter"] == ch]
    if g[20]:
        ch, vs = int(g[21]), int(g[22])
        return [r["text"] for r in S.purana("vamana") if r["chapter"] == ch and r["verse"] == vs]
    if g[23]:
        sec, ch, vs = int(g[24]), int(g[25]), int(g[26])
        return [r["text"] for r in S.purana("brahmanda") if r["section"] == sec and r["chapter"] == ch and r["verse"] == vs]
    if g[27]:
        ch, vs = int(g[28]), int(g[29])
        return [r["text"] for r in S.purana("agni") if r["chapter"] == ch and r["verse"] == vs]
    if g[30]:
        sec, ch, vs = int(g[31]), int(g[32]), int(g[33])
        return [r["text"] for r in S.purana("garuda") if r["section"] == sec and r["chapter"] == ch and r["verse"] == vs]
    if g[34]:
        sec, ch, vs = int(g[35]), int(g[36]), int(g[37])
        return [r["text"] for r in S.purana("kurma") if r["section"] == sec and r["chapter"] == ch and r["verse"] == vs]
    if g[38]:
        ch, vs = int(g[39]), int(g[40])
        return [r["text"] for r in S.purana("markandeya") if r["chapter"] == ch and r["verse"] == vs]
    if g[41]:
        sec, ch, vs = int(g[42]), int(g[43]), int(g[44])
        return [r["text"] for r in S.purana("narada") if r["section"] == sec and r["chapter"] == ch and r["verse"] == vs]
    if g[45]:
        ch, vs = int(g[46]), int(g[47])
        t = gita().get((ch, vs))
        return [t] if t else []
    return []


def get_window(cite: re.Match) -> list[str]:
    """Cited verse plus the previous and next verse in the same chapter."""
    g = cite.groups()
    out = list(get_verses(cite))
    if g[0]:
        kanda = {1: "baala", 2: "ayodhya", 3: "aranya", 4: "kish", 5: "sundara", 6: "yuddha"}.get(int(g[1]))
        sarga, verse = int(g[2]), int(g[3])
        for r in S.ramayana():
            if r["kanda"] == kanda and r["sarga"] == sarga and abs(r["verse"] - verse) <= 1:
                out.append(r["sa"] + " " + r["en"])
    elif g[4]:
        pv, ch, vs = int(g[5]), int(g[6]), int(g[7])
        for r in S.mahabharata():
            if r["parva"] == pv and r["chapter"] == ch and abs(r["verse"] - vs) <= 1:
                out.append(r["text"])
    elif g[8]:
        sk, ch, vs = int(g[9]), int(g[10]), int(g[11])
        for r in S.bhp_chapter(sk, ch):
            if abs(r["verse"] - vs) <= 1:
                out.append(r["sa"] + " " + r["en"])
    return out


def get_chapter(cite: re.Match) -> list[str]:
    g = cite.groups()
    if g[0]:
        kanda = {1: "baala", 2: "ayodhya", 3: "aranya", 4: "kish", 5: "sundara", 6: "yuddha"}.get(int(g[1]))
        sarga = int(g[2])
        return [r["sa"] + " " + r["en"] for r in S.ramayana() if r["kanda"] == kanda and r["sarga"] == sarga]
    if g[4]:
        pv, ch = int(g[5]), int(g[6])
        return [r["text"] for r in S.mahabharata() if r["parva"] == pv and r["chapter"] == ch]
    if g[8]:
        sk, ch = int(g[9]), int(g[10])
        return [r["sa"] + " " + r["en"] for r in S.bhp_chapter(sk, ch)]
    if g[12]:
        bk, ch = int(g[13]), int(g[14])
        return [r["text"] for r in S.purana("vishnu") if r["book"] == bk and r["chapter"] == ch]
    return []


def name_tokens(being: dict) -> list[str]:
    cands = [being["name"], being.get("_sa_iast") or ""] + list(being.get("aliases") or [])
    out = []
    for c in cands:
        c = loose(c)
        c = re.sub(r"\(.*?\)", " ", c)
        c = c.strip()
        if len(c) >= 3:
            out.append(c)
    return out


def mentions(text_loose: str, tokens: list[str]) -> bool:
    if any(t in text_loose for t in tokens):
        return True
    words = text_loose.split()
    for t in tokens:
        if len(t) < 4:
            continue
        if t[0] in "aeiou" and t[1:] in text_loose:
            return True
        stems = [t[:-1]]
        if t[0] in "aeiou" and len(t) >= 5:
            stems.append(t[1:-1])
        for stem in stems:
            if len(stem) < 3:
                continue
            if len(stem) >= 6 and stem in text_loose:
                return True
            for w in words:
                if w.startswith(stem) and (len(stem) >= 5 or len(w) <= len(t) + 2):
                    return True
            for m in re.finditer(re.escape(stem), text_loose):
                j = m.end()
                if j < len(text_loose) and text_loose[j] in "aeiou":
                    return True
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show-missing", action="store_true")
    ap.add_argument("--show-window", action="store_true")
    ap.add_argument("--show-chapter", action="store_true")
    ap.add_argument("--limit", type=int, default=200)
    a = ap.parse_args()

    beings = {}
    with open(DATA / "beings.jsonl", encoding="utf-8") as fh:
        for line in fh:
            b = json.loads(line)
            beings[b["id"]] = b
    rels = []
    with open(DATA / "relations.jsonl", encoding="utf-8") as fh:
        for line in fh:
            rels.append(json.loads(line))

    stats = Counter()
    problems = []
    for rel in rels:
        cites = list(CITE_RE.finditer(rel["source"]))
        if not cites:
            stats["no_citation"] += 1
            problems.append(("no_citation", rel, "no parseable citation"))
            continue
        fb = beings[rel["from_id"]]
        tb = beings[rel["to_id"]]
        ft, tt = name_tokens(fb), name_tokens(tb)
        best = "missing"
        detail = ""
        combined = loose(" ".join(" ".join(get_verses(c)) for c in cites))
        if combined and mentions(combined, ft) and mentions(combined, tt):
            stats["exact"] += 1
            continue
        for cite in cites:
            vs = get_verses(cite)
            if not vs:
                detail = f"verse not found: {cite.group(0)}"
                continue
            txt = loose(" ".join(vs))
            fm, tm = mentions(txt, ft), mentions(txt, tt)
            if fm and tm:
                best = "exact"
                break
            if fm or tm:
                best = max(best, "partial", key=["missing", "partial", "window", "chapter", "exact"].index)
                detail = f"one name in {cite.group(0)}"
        if best != "exact":
            for cite in cites:
                txt = loose(" ".join(get_window(cite)))
                if mentions(txt, ft) and mentions(txt, tt):
                    best = "window"
                    detail = f"window {cite.group(0)}"
                    break
        if best not in ("exact", "window"):
            for cite in cites:
                txt = loose(" ".join(get_chapter(cite)))
                if mentions(txt, ft) and mentions(txt, tt):
                    best = "chapter"
                    detail = f"chapter {cite.group(0)}"
                    break
        stats[best] += 1
        if best in ("missing", "partial", "chapter", "no_citation"):
            problems.append((best, rel, detail))

    print("relations:", len(rels))
    for k in ("exact", "window", "chapter", "partial", "missing", "no_citation"):
        print(f"  {k}: {stats[k]}")

    def show(kinds, limit):
        n = 0
        for kind, rel, detail in problems:
            if kind in kinds:
                print(f"[{kind}] {rel['from_id']} -{rel['relation']}-> {rel['to_id']} | {rel['source']} | {detail}")
                n += 1
                if n >= limit:
                    break

    if a.show_missing:
        show({"missing", "partial", "no_citation"}, a.limit)
    if a.show_chapter:
        show({"chapter"}, a.limit)
    if a.show_window:
        show({"window"}, a.limit)


if __name__ == "__main__":
    main()
