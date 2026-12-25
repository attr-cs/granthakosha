"""Local scripture loaders for the dynasties genealogy build.

Reads the already-harvested raw texts under catalog/raw/ (no network) and
exposes verse-level lookup helpers used to verify every relation we ship.

Texts:
  - Valmiki Ramayana (valmikiramayan.net, 6 kandas, Sanskrit + English)
  - Mahabharata critical edition (GRETIL mbh_01_u .. mbh_18_u, Sanskrit)
  - Bhagavata Purana (GRETIL Sanskrit + vedabase.cc English translation)
  - Vishnu Purana (GRETIL Sanskrit; Wilson English on sacred-texts)
  - Harivamsha (GRETIL CE, chapter-level)
  - Matsya Purana (GRETIL, chapter-level)
  - Vamana / Brahmanda / Agni / Garuda / Kurma / Markandeya / Narada Puranas (GRETIL)
  - Sacred-Texts English books (Vishnu Purana, Mahabharata Ganguli, Ramayana Griffith)
"""
from __future__ import annotations

import gzip
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "catalog" / "raw"

KANDA_NUM = {"baala": 1, "ayodhya": 2, "aranya": 3, "kish": 4, "sundara": 5, "yuddha": 6}
KANDA_NAME = {
    "baala": "Bala Kanda",
    "ayodhya": "Ayodhya Kanda",
    "aranya": "Aranya Kanda",
    "kish": "Kishkindha Kanda",
    "sundara": "Sundara Kanda",
    "yuddha": "Yuddha Kanda",
}
PARVA_NAME = {
    1: "Adi Parva", 2: "Sabha Parva", 3: "Aranyaka Parva", 4: "Virata Parva",
    5: "Udyoga Parva", 6: "Bhishma Parva", 7: "Drona Parva", 8: "Karna Parva",
    9: "Shalya Parva", 10: "Sauptika Parva", 11: "Stri Parva", 12: "Shanti Parva",
    13: "Anushasana Parva", 14: "Ashvamedhika Parva", 15: "Ashramavasika Parva",
    16: "Mausala Parva", 17: "Mahaprasthanika Parva", 18: "Svargarohana Parva",
}

_DIACRITICS = str.maketrans({
    "ā": "a", "Ā": "a", "ī": "i", "Ī": "i", "ū": "u", "Ū": "u",
    "ṛ": "r", "Ṛ": "r", "ṝ": "r", "Ṝ": "r", "ḷ": "l", "Ḷ": "l",
    "ṃ": "m", "Ṃ": "m", "ṁ": "m", "ḥ": "h", "Ḥ": "h",
    "ṣ": "s", "Ṣ": "s", "ś": "s", "Ś": "s",
    "ṭ": "t", "Ṭ": "t", "ḍ": "d", "Ḍ": "d", "ṇ": "n", "Ṇ": "n",
    "ñ": "n", "Ñ": "n", "ṅ": "n", "Ṅ": "n",
    "ē": "e", "ō": "o", "ṝ": "r", "ṟ": "r", "ḻ": "l",
})


def loose(s: str) -> str:
    """Lowercase ASCII-folded text for diacritic-insensitive matching."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.translate(_DIACRITICS)
    return s.lower()


def _read_gz(path: Path) -> str:
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        return fh.read()


# --------------------------------------------------------------------------
# Valmiki Ramayana
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def ramayana() -> list[dict]:
    out = []
    with open(RAW / "valmikiramayan" / "sargas.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            kanda = o["kanda"]
            sarga = o["sarga"]
            for v in o["verses"]:
                nums = v.get("numbers") or []
                if not nums:
                    continue
                out.append({
                    "kanda": kanda,
                    "kanda_num": KANDA_NUM.get(kanda, 0),
                    "sarga": sarga,
                    "verse": nums[0],
                    "numbers": nums,
                    "sa": v.get("sanskrit") or "",
                    "en": v.get("translation") or "",
                    "url": o.get("source_url") or "",
                    "loose_sa": loose(v.get("sanskrit") or ""),
                    "loose_en": loose(v.get("translation") or ""),
                })
    return out


def rama_ref(r: dict) -> str:
    return f"Ramayana {r['kanda_num']}.{r['sarga']}.{r['verse']}"


def search_ramayana(pattern: str, kanda: str | None = None, sarga: int | None = None,
                    field: str = "both", limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for r in ramayana():
        if kanda and r["kanda"] != kanda:
            continue
        if sarga and r["sarga"] != sarga:
            continue
        hay = r["loose_sa"] if field == "sa" else r["loose_en"] if field == "en" else r["loose_sa"] + " " + r["loose_en"]
        if pat.search(hay):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


# --------------------------------------------------------------------------
# Mahabharata (GRETIL critical edition)
# --------------------------------------------------------------------------
_MBH_LINE = re.compile(r"^(\d\d),(\d{3})\.(\d{3})([a-d]?)(\*[\d_]+)?\s?(.*)$")


@lru_cache(maxsize=1)
def mahabharata() -> list[dict]:
    verses: dict[tuple[int, int, int], dict] = {}
    for parva in range(1, 19):
        p = RAW / "gretil" / "text" / f"mbh_{parva:02d}_u.txt.gz"
        if not p.exists():
            continue
        for line in _read_gz(p).splitlines():
            m = _MBH_LINE.match(line)
            if not m:
                continue
            pv, ch, vs = int(m.group(1)), int(m.group(2)), int(m.group(3))
            star = bool(m.group(5))
            key = (pv, ch, vs)
            rec = verses.setdefault(key, {"parva": pv, "chapter": ch, "verse": vs, "parts": [], "star": star})
            if m.group(6):
                rec["parts"].append(m.group(6).strip())
    out = []
    for key in sorted(verses):
        rec = verses[key]
        text = " ".join(rec["parts"])
        out.append({
            "parva": rec["parva"], "chapter": rec["chapter"], "verse": rec["verse"],
            "text": text, "loose": loose(text), "star": rec["star"],
        })
    return out


def mbh_ref(r: dict) -> str:
    return f"Mahabharata {r['parva']}.{r['chapter']}.{r['verse']}"


def search_mbh(pattern: str, parva: int | None = None, chapter: int | None = None,
               limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for r in mahabharata():
        if parva and r["parva"] != parva:
            continue
        if chapter and r["chapter"] != chapter:
            continue
        if pat.search(r["loose"]):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


def mbh_chapter(parva: int, chapter: int) -> list[dict]:
    return [r for r in mahabharata() if r["parva"] == parva and r["chapter"] == chapter]


# --------------------------------------------------------------------------
# Bhagavata Purana (GRETIL Sanskrit + vedabase English)
# --------------------------------------------------------------------------
_BHP_MARK = re.compile(r"BhP_(\d+)\.(\d+)\.(\d+)(/\d+)?\*?\s*(?://)?")


@lru_cache(maxsize=1)
def bhagavata() -> dict[str, dict]:
    text = _read_gz(RAW / "gretil" / "text" / "sa_bhAgavatapurANa.txt.gz")
    out: dict[str, dict] = {}
    matches = list(_BHP_MARK.finditer(text))
    pending_ref = None
    pending_start = None
    last_end = 0
    for m in matches:
        sk, ch, vs = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ref = f"{sk}.{ch}.{vs}"
        if m.group(4):
            pending_ref = ref
            pending_start = m.end()
            last_end = m.end()
            continue
        start = pending_start if pending_ref == ref else last_end
        body = text[start:m.start()]
        body = re.sub(r"\s+", " ", body).strip()
        out[ref] = {"ref": ref, "skandha": sk, "chapter": ch, "verse": vs, "sa": body, "en": ""}
        pending_ref = None
        last_end = m.end()
    # vedabase translations
    vp = RAW / "vedabase" / "items.jsonl"
    if vp.exists():
        with open(vp, encoding="utf-8") as fh:
            for line in fh:
                if '"vedabase:sb/' not in line:
                    continue
                o = json.loads(line)
                rec = o["metadata"]["raw"]["record"]
                ref = rec.get("ref", "")
                if not ref.startswith("sb/"):
                    continue
                parts = ref.split("/")[1:]
                if len(parts) != 3:
                    continue
                a, b, c = parts
                en = (rec.get("translation") or "").replace("**", "").strip()
                if "-" in c:
                    lo, hi = c.split("-", 1)
                    try:
                        for n in range(int(lo), int(hi) + 1):
                            k = f"{int(a)}.{int(b)}.{n}"
                            if k in out:
                                out[k]["en"] = en
                    except ValueError:
                        pass
                else:
                    try:
                        k = f"{int(a)}.{int(b)}.{int(c)}"
                    except ValueError:
                        continue
                    if k in out:
                        out[k]["en"] = en
    for rec in out.values():
        rec["loose_sa"] = loose(rec["sa"])
        rec["loose_en"] = loose(rec["en"])
    return out


def search_bhagavata(pattern: str, skandha: int | None = None, chapter: int | None = None,
                     field: str = "both", limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for ref in sorted(bhagavata(), key=lambda r: tuple(int(x) for x in r.split("."))):
        r = bhagavata()[ref]
        if skandha and r["skandha"] != skandha:
            continue
        if chapter and r["chapter"] != chapter:
            continue
        hay = r["loose_sa"] if field == "sa" else r["loose_en"] if field == "en" else r["loose_sa"] + " " + r["loose_en"]
        if pat.search(hay):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


def bhp_chapter(skandha: int, chapter: int) -> list[dict]:
    return [r for ref, r in bhagavata().items()
            if r["skandha"] == skandha and r["chapter"] == chapter]


# --------------------------------------------------------------------------
# Generic marker-based Puranas (GRETIL): Vishnu, Vamana, Brahmanda, Agni,
# Garuda, Kurma, Markandeya, Narada
# --------------------------------------------------------------------------
_PURANA_SPECS = {
    "vishnu": ("sa_viSNupurANa", r"ViP_(\d+),(\d+)\.(\d+)"),
    "vamana": ("sa_vAmanapurANa1-69", r"VamP_(\d+)\.(\d+)"),
    "brahmanda": ("sa_brahmANDapurANa", r"BndP_(\d+),(\d+)\.(\d+)"),
    "agni": ("sa_agnipurANa", r"AP_(\d+)\.(\d+)"),
    "garuda": ("sa_garuDapurANa", r"GarP_(\d+),(\d+)\.(\d+)"),
    "kurma": ("sa_kUrmapurANa", r"rmP_(\d+),(\d+)\.(\d+)"),
    "markandeya": ("sa_mArkaNDeyapurANa1-93", r"MarkP_(\d+)\.(\d+)"),
    "narada": ("sa_nAradapurANa", r"NarP_(\d+),(\d+)\.(\d+)"),
}


@lru_cache(maxsize=None)
def purana(name: str) -> list[dict]:
    fname, pat = _PURANA_SPECS[name]
    text = _read_gz(RAW / "gretil" / "text" / f"{fname}.txt.gz")
    rx = re.compile(pat)
    matches = list(rx.finditer(text))
    out = []
    last_end = 0
    for m in matches:
        groups = tuple(int(g) for g in m.groups())
        body = re.sub(r"\s+", " ", text[last_end:m.start()]).strip()
        last_end = m.end()
        if not body:
            continue
        rec = {"groups": groups, "text": body, "loose": loose(body)}
        if name == "vishnu":
            rec.update({"book": groups[0], "chapter": groups[1], "verse": groups[2]})
        elif name in ("vamana", "agni", "markandeya"):
            rec.update({"chapter": groups[0], "verse": groups[1]})
        else:
            rec.update({"section": groups[0], "chapter": groups[1], "verse": groups[2]})
        out.append(rec)
    return out


def purana_ref(name: str, r: dict) -> str:
    label = {
        "vishnu": "Vishnu Purana", "vamana": "Vamana Purana", "brahmanda": "Brahmanda Purana",
        "agni": "Agni Purana", "garuda": "Garuda Purana", "kurma": "Kurma Purana",
        "markandeya": "Markandeya Purana", "narada": "Narada Purana",
    }[name]
    if name == "vishnu":
        return f"{label} {r['book']}.{r['chapter']}.{r['verse']}"
    if name in ("vamana", "agni", "markandeya"):
        return f"{label} {r['chapter']}.{r['verse']}"
    return f"{label} {r['section']}.{r['chapter']}.{r['verse']}"


def search_purana(name: str, pattern: str, chapter: int | None = None,
                  limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for r in purana(name):
        if chapter is not None and r.get("chapter") != chapter:
            continue
        if pat.search(r["loose"]):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


# --------------------------------------------------------------------------
# Chapter-only texts: Harivamsha (CE), Matsya Purana, Linga, Brahma Purana
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def harivamsha() -> list[dict]:
    text = _read_gz(RAW / "gretil" / "text" / "sa_harivaMza.txt.gz")
    parts = re.split(r"h: HV \(CE\)[^\n]*?(?:chapter|adhyāya) (\d+)[^\n]*:h", text)
    out = []
    for i in range(1, len(parts) - 1, 2):
        ch = int(parts[i])
        body = parts[i + 1]
        # drop critical-apparatus notes (k: ... :k) and star passages
        body = re.sub(r"k:.*?:k", " ", body, flags=re.S)
        body = re.sub(r"\s+", " ", body).strip()
        out.append({"chapter": ch, "text": body, "loose": loose(body)})
    return out


def search_harivamsha(pattern: str, chapter: int | None = None, limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for r in harivamsha():
        if chapter is not None and r["chapter"] != chapter:
            continue
        if pat.search(r["loose"]):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


@lru_cache(maxsize=1)
def matsya() -> list[dict]:
    text = _read_gz(RAW / "gretil" / "text" / "sa_matsyapurANa1-176.txt.gz")
    parts = re.split(r"Matsya-Purāṇa (\d+)\s*\n", text)
    out = []
    for i in range(1, len(parts) - 1, 2):
        ch = int(parts[i])
        body = re.sub(r"\s+", " ", parts[i + 1]).strip()
        out.append({"chapter": ch, "text": body, "loose": loose(body)})
    return out


def search_matsya(pattern: str, chapter: int | None = None, limit: int = 40) -> list[dict]:
    pat = re.compile(loose(pattern))
    hits = []
    for r in matsya():
        if chapter is not None and r["chapter"] != chapter:
            continue
        if pat.search(r["loose"]):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


# --------------------------------------------------------------------------
# Sacred-Texts English books
# --------------------------------------------------------------------------
@lru_cache(maxsize=None)
def sacred(key: str) -> str:
    return _read_gz(RAW / "sacred-texts" / "text" / f"{key}.txt.gz")


def search_sacred(key: str, pattern: str, window: int = 300, limit: int = 20) -> list[str]:
    text = sacred(key)
    pat = re.compile(loose(pattern))
    out = []
    for m in pat.finditer(loose(text)):
        out.append(text[max(0, m.start() - window): m.end() + window].replace("\n", " "))
        if len(out) >= limit:
            break
    return out


if __name__ == "__main__":
    print("ramayana verses:", len(ramayana()))
    print("mahabharata verses:", len(mahabharata()))
    print("bhagavata verses:", len(bhagavata()))
    for n in _PURANA_SPECS:
        print(n, "verses:", len(purana(n)))
    print("harivamsha chapters:", len(harivamsha()))
    print("matsya chapters:", len(matsya()))
