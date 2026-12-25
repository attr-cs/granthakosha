"""Data model + helpers for the dynasties genealogy build.

Curated modules under curated/ declare BEINGS (via B) and RELS (via F/M/SP/SIB/G/INC/DESC).
build.py imports them, computes generations + source URLs, validates and writes JSONL.
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# IAST -> Devanagari (for name_sa; no external dependencies)
# ---------------------------------------------------------------------------
_VOWELS = {
    "a": ("अ", ""), "ā": ("आ", "ा"), "i": ("इ", "ि"), "ī": ("ई", "ी"),
    "u": ("उ", "ु"), "ū": ("ऊ", "ू"), "ṛ": ("ऋ", "ृ"), "ṝ": ("ॠ", "ॄ"),
    "ḷ": ("ऌ", "ॢ"), "e": ("ए", "े"), "ai": ("ऐ", "ै"), "o": ("ओ", "ो"), "au": ("औ", "ौ"),
}
_CONSONANTS = {
    "k": "क", "kh": "ख", "g": "ग", "gh": "घ", "ṅ": "ङ",
    "c": "च", "ch": "छ", "j": "ज", "jh": "झ", "ñ": "ञ",
    "ṭ": "ट", "ṭh": "ठ", "ḍ": "ड", "ḍh": "ढ", "ṇ": "ण",
    "t": "त", "th": "थ", "d": "द", "dh": "ध", "n": "न",
    "p": "प", "ph": "फ", "b": "ब", "bh": "भ", "m": "म",
    "y": "य", "r": "र", "l": "ल", "v": "व",
    "ś": "श", "ṣ": "ष", "s": "स", "h": "ह", "ḻ": "ळ",
}
_VIRAMA = "्"
_KEYS_C = sorted(_CONSONANTS, key=len, reverse=True)
_KEYS_V = sorted(_VOWELS, key=len, reverse=True)


def iast_to_devanagari(text: str) -> str:
    if not text:
        return ""
    out: list[str] = []
    i = 0
    n = len(text)
    lower = text.lower()
    while i < n:
        ch = lower[i]
        if ch in " \t-–—/()[],.;:":
            out.append(ch)
            i += 1
            continue
        if ch == "'" or ch == "’":
            out.append("ऽ")
            i += 1
            continue
        if ch == "ṃ" or ch == "ṁ":
            out.append("ं")
            i += 1
            continue
        if ch == "ḥ":
            out.append("ः")
            i += 1
            continue
        if ch == "~" or ch == "m̐":
            out.append("ँ")
            i += 1
            continue
        cons = None
        for k in _KEYS_C:
            if lower.startswith(k, i):
                cons = k
                break
        if cons:
            out.append(_CONSONANTS[cons])
            i += len(cons)
            vow = None
            for v in _KEYS_V:
                if lower.startswith(v, i):
                    vow = v
                    break
            if vow:
                out.append(_VOWELS[vow][1])
                i += len(vow)
            elif i < n and lower[i] in ("ṃ", "ṁ"):
                out.append("ं")
                i += 1
            elif i < n and lower[i] == "ḥ":
                out.append("ः")
                i += 1
            else:
                out.append(_VIRAMA)
            continue
        vow = None
        for v in _KEYS_V:
            if lower.startswith(v, i):
                vow = v
                break
        if vow:
            out.append(_VOWELS[vow][0])
            i += len(vow)
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
BEINGS: dict[str, dict] = {}
BEING_ORDER: list[str] = []
RELS: list[dict] = []
_SEEN_REL: set[tuple[str, str, str]] = set()

VALID_TYPES = {
    "deva", "devi", "asura", "rakshasa", "yaksha", "kinnara", "naga", "gandharva",
    "apsara", "rishi", "prajapati", "manu", "king", "human", "avatar", "pitri", "other",
}
VALID_RELATIONS = {
    "father_of", "mother_of", "son_of", "daughter_of", "spouse_of", "sibling_of",
    "guru_of", "shishya_of", "incarnation_of", "descended_from", "created_by",
}


def B(id: str, name: str, sa: str = "", aliases=(), type: str = "human",
      description: str = "", gender: str = "m", urls=(), generation=None) -> dict:
    if id in BEINGS:
        raise ValueError(f"duplicate being id: {id}")
    if type not in VALID_TYPES:
        raise ValueError(f"bad type {type} for {id}")
    rec = {
        "id": id,
        "name": name,
        "name_sa": iast_to_devanagari(sa) if sa else "",
        "aliases": list(aliases),
        "type": type,
        "description": description,
        "generation": generation,
        "source_urls": list(urls),
        "_gender": gender,
        "_sa_iast": sa,
    }
    BEINGS[id] = rec
    BEING_ORDER.append(id)
    return rec


def _add(from_id: str, to_id: str, relation: str, source: str, confidence: str = "high") -> None:
    if relation not in VALID_RELATIONS:
        raise ValueError(f"bad relation {relation}")
    if from_id == to_id:
        raise ValueError(f"self loop: {from_id} {relation}")
    key = (from_id, to_id, relation)
    if key in _SEEN_REL:
        return
    _SEEN_REL.add(key)
    RELS.append({
        "from_id": from_id, "to_id": to_id, "relation": relation,
        "source": source, "confidence": confidence,
    })


def _gender(bid: str) -> str:
    if bid not in BEINGS:
        raise KeyError(f"unknown being: {bid}")
    return BEINGS[bid]["_gender"]


def _child_inverse(child: str) -> str:
    return "daughter_of" if _gender(child) == "f" else "son_of"


def F(father: str, child: str, source: str, confidence: str = "high") -> None:
    _add(father, child, "father_of", source, confidence)
    _add(child, father, _child_inverse(child), source, confidence)


def M(mother: str, child: str, source: str, confidence: str = "high") -> None:
    _add(mother, child, "mother_of", source, confidence)
    _add(child, mother, _child_inverse(child), source, confidence)


def SP(a: str, b: str, source: str, confidence: str = "high") -> None:
    _add(a, b, "spouse_of", source, confidence)


def SIB(a: str, b: str, source: str, confidence: str = "high") -> None:
    _add(a, b, "sibling_of", source, confidence)


def G(guru: str, shishya: str, source: str, confidence: str = "high") -> None:
    _add(guru, shishya, "guru_of", source, confidence)
    _add(shishya, guru, "shishya_of", source, confidence)


def INC(avatar: str, deity: str, source: str, confidence: str = "high") -> None:
    _add(avatar, deity, "incarnation_of", source, confidence)


def DESC(descendant: str, ancestor: str, source: str, confidence: str = "high") -> None:
    _add(descendant, ancestor, "descended_from", source, confidence)


def CREATED(created: str, creator: str, source: str, confidence: str = "high") -> None:
    _add(created, creator, "created_by", source, confidence)


# ---------------------------------------------------------------------------
# Citation -> verifiable URL
# ---------------------------------------------------------------------------
_RAMA_KANDA = {1: "baala", 2: "ayodhya", 3: "aranya", 4: "kish", 5: "sundara", 6: "yuddha"}
_PURANA_URLS = {
    "Vishnu Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_viSNupurANa.xml",
    "Matsya Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_matsyapurANa1-176.xml",
    "Vamana Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_vAmanapurANa1-69.xml",
    "Brahmanda Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_brahmANDapurANa.xml",
    "Agni Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_agnipurANa.xml",
    "Garuda Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_garuDapurANa.xml",
    "Kurma Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_kUrmapurANa.xml",
    "Markandeya Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_mArkaNDeyapurANa1-93.xml",
    "Narada Purana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_nAradapurANa.xml",
    "Harivamsha": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_harivaMza.xml",
    "Bhagavad Gita": "https://vedabase.cc/bg/",
}

_CITE_RE = re.compile(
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


def urls_for_source(source: str) -> list[str]:
    urls: list[str] = []
    for m in _CITE_RE.finditer(source or ""):
        g = m.groups()
        url = None
        if g[0]:
            kanda, sarga = int(g[1]), int(g[2])
            if kanda in _RAMA_KANDA:
                url = f"https://valmikiramayan.net/{_RAMA_KANDA[kanda]}/sarga{sarga}/{_RAMA_KANDA[kanda]}sans{sarga}.htm"
        elif g[4]:
            parva = int(g[5])
            url = f"https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/2_epic/mbh/mbh_{parva:02d}_u.htm"
        elif g[8]:
            sk, ch, vs = int(g[9]), int(g[10]), int(g[11])
            if sk < 10 or (sk == 10 and ch <= 13):
                url = f"https://vedabase.cc/sb/{sk}/{ch}/{vs}/"
            else:
                url = "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_bhAgavatapurANa.xml"
        elif g[12]:
            url = _PURANA_URLS["Vishnu Purana"]
        elif g[16]:
            url = _PURANA_URLS["Harivamsha"]
        elif g[18]:
            url = _PURANA_URLS["Matsya Purana"]
        elif g[20]:
            url = _PURANA_URLS["Vamana Purana"]
        elif g[22]:
            url = _PURANA_URLS["Brahmanda Purana"]
        elif g[25]:
            url = _PURANA_URLS["Agni Purana"]
        elif g[27]:
            url = _PURANA_URLS["Garuda Purana"]
        elif g[30]:
            url = _PURANA_URLS["Kurma Purana"]
        elif g[33]:
            url = _PURANA_URLS["Markandeya Purana"]
        elif g[35]:
            url = _PURANA_URLS["Narada Purana"]
        elif g[38]:
            url = _PURANA_URLS["Bhagavad Gita"]
        if url and url not in urls:
            urls.append(url)
    return urls
