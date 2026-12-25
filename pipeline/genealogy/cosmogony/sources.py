"""Citation resolver for the cosmogony genealogy.

Turns compact citation keys used in the data modules into a human-readable
`source` string plus a verifiable `source_url`.

Key syntax:
  sb:6.6.1              Bhagavata Purana verse (auto-quote from local vedabase corpus)
  sb:6.6.1|quote        Bhagavata Purana verse with a custom quote
  vp:1.10               Vishnu Purana book.chapter (Wilson trans., sacred-texts.com)
  ram:1.35.14-16        Valmiki Ramayana kanda.sarga.verse (valmikiramayan.net)
  mb:9.44               Mahabharata parva.chapter (Ganguli trans.)
  markandeya:85.1       Markandeya Purana (GRETIL; Devi Mahatmya = ch. 81-93)
  vamana:18.42-60       Vamana Purana (GRETIL)
  matsya:... / brahmanda:... / garuda:... / agni:... / kurma:... / narada:...
  shiva:... / linga:... / skanda:... / padma:... / brahmavaivarta:... / devi:...
  harivamsha:...
  wiki:Title            Wikipedia article
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VEDABASE = ROOT / "catalog" / "raw" / "vedabase" / "items.jsonl"

KANDA = {1: "Bala Kanda", 2: "Ayodhya Kanda", 3: "Aranya Kanda", 4: "Kishkindha Kanda", 5: "Sundara Kanda", 6: "Yuddha Kanda"}
PARVA = {
    1: "Adi Parva", 2: "Sabha Parva", 3: "Aranya Parva", 4: "Virata Parva", 5: "Udyoga Parva",
    6: "Bhishma Parva", 7: "Drona Parva", 8: "Karna Parva", 9: "Shalya Parva", 10: "Sauptika Parva",
    11: "Stri Parva", 12: "Shanti Parva", 13: "Anushasana Parva", 14: "Ashvamedhika Parva",
    15: "Ashramavasika Parva", 16: "Mausala Parva", 17: "Mahaprasthana Parva", 18: "Svargarohana Parva",
}

PURANA_NAMES = {
    "matsya": "Matsya Purana",
    "brahmanda": "Brahmanda Purana",
    "garuda": "Garuda Purana",
    "agni": "Agni Purana",
    "kurma": "Kurma Purana",
    "narada": "Narada Purana",
    "linga": "Linga Purana",
    "skanda": "Skanda Purana",
    "padma": "Padma Purana",
    "brahmavaivarta": "Brahmavaivarta Purana",
    "devi": "Devi Bhagavata Purana",
    "brahma": "Brahma Purana",
    "varaha": "Varaha Purana",
    "vayu": "Vayu Purana",
    "harivamsha": "Harivamsha",
    "markandeya": "Markandeya Purana",
    "vamana": "Vamana Purana",
    "shiva": "Shiva Purana",
}

PURANA_URLS = {
    "markandeya": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_mArkaNDeyapurANa1-93.xml",
    "vamana": "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_vAmanapurANa1-69.xml",
    "shiva": "https://www.wisdomlib.org/hinduism/book/shiva-purana-english",
    "linga": "https://www.wisdomlib.org/hinduism/book/linga-purana",
    "skanda": "https://www.wisdomlib.org/hinduism/book/the-skanda-purana",
    "padma": "https://www.wisdomlib.org/hinduism/book/the-padma-purana",
    "brahmavaivarta": "https://www.wisdomlib.org/hinduism/book/brahmavaivarta-purana",
    "devi": "https://www.wisdomlib.org/hinduism/book/devi-bhagavata-purana",
    "matsya": "https://www.wisdomlib.org/hinduism/book/matsya-purana",
    "brahmanda": "https://www.wisdomlib.org/hinduism/book/the-brahmanda-purana",
    "garuda": "https://www.wisdomlib.org/hinduism/book/the-garuda-purana",
    "agni": "https://www.wisdomlib.org/hinduism/book/agni-purana",
    "kurma": "https://www.wisdomlib.org/hinduism/book/kurma-purana",
    "narada": "https://www.wisdomlib.org/hinduism/book/narada-purana",
    "harivamsha": "https://www.wisdomlib.org/hinduism/book/harivamsha-purana",
    "brahma": "https://www.wisdomlib.org/hinduism/book/brahma-purana",
    "varaha": "https://www.wisdomlib.org/hinduism/book/varaha-purana",
    "vayu": "https://www.wisdomlib.org/hinduism/book/vayu-purana",
}


@lru_cache(maxsize=1)
def sb_index() -> dict:
    """ref ('6.6.1') -> (translation, url) from the local vedabase harvest."""
    idx: dict = {}
    if not VEDABASE.exists():
        return idx
    with open(VEDABASE, encoding="utf-8") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except Exception:
                continue
            sid = o.get("source_item_id", "")
            if not sid.startswith("vedabase:sb/"):
                continue
            parts = sid.split("/")
            if len(parts) != 4:
                continue
            rec = o.get("metadata", {}).get("raw", {}).get("record", {})
            tr = re.sub(r"\*\*", "", (rec.get("translation") or "").replace("\n", " "))
            tr = re.sub(r"\s+", " ", tr).strip()
            vt = re.sub(r"\s+", " ", (rec.get("verse_text") or "").replace(chr(10), " ")).strip()
            idx[f"{parts[1]}.{parts[2]}.{parts[3]}"] = (tr, o.get("source_url") or f"https://vedabase.cc/sb/{parts[1]}/{parts[2]}/{parts[3]}/", vt)
    return idx


def _clip(text: str, n: int = 230) -> str:
    text = text.strip()
    if len(text) <= n:
        return text
    cut = text[:n]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(",;:") + "…"


def resolve(key: str) -> tuple[str, str | None]:
    """Return (source_string, source_url) for a citation key."""
    key = key.strip()
    quote = None
    if "|" in key:
        key, quote = key.split("|", 1)
        quote = quote.strip()
    kind, _, rest = key.partition(":")
    kind = kind.lower()

    if kind == "sb":
        tr, url, _vt = sb_index().get(rest, ("", f"https://vedabase.cc/sb/{rest.replace('.', '/')}/", ""))
        q = quote or _clip(tr)
        src = f"Bhagavata Purana {rest} (vedabase.cc/sb/{rest.replace('.', '/')})"
        if q:
            src += f': "{q}"'
        return src, url

    if kind == "vp":
        src = f"Vishnu Purana {rest} (Wilson trans., wisdomlib.org)"
        if quote:
            src += f': "{quote}"'
        return src, "https://www.wisdomlib.org/hinduism/book/vishnu-purana-wilson"

    if kind == "ram":
        nums = rest.split(".")
        kanda = int(nums[0]) if nums and nums[0].isdigit() else 1
        sarga = nums[1] if len(nums) > 1 else ""
        src = f"Valmiki Ramayana {KANDA.get(kanda, 'Kanda ' + str(kanda))} {sarga}"
        if len(nums) > 2:
            src += f".{nums[2]}"
        src += " (valmikiramayan.net)"
        if quote:
            src += f': "{quote}"'
        url = f"https://valmikiramayan.net/{ {1:'baala',2:'ayodhya',3:'aranya',4:'kish',5:'sundara',6:'yuddha'}.get(kanda,'baala') }/sarga{sarga}/"
        return src, url

    if kind == "mb":
        nums = rest.split(".")
        parva = int(nums[0]) if nums and nums[0].isdigit() else 1
        src = f"Mahabharata {PARVA.get(parva, 'Parva ' + str(parva))} {'.'.join(nums[1:])} (Ganguli trans.)"
        if quote:
            src += f': "{quote}"'
        return src, "https://sacred-texts.com/hin/maha/index.htm"

    if kind in PURANA_NAMES:
        name = PURANA_NAMES[kind]
        src = f"{name} {rest}" + (" (GRETIL)" if kind in ("markandeya", "vamana") else "")
        if quote:
            src += f': "{quote}"'
        return src, PURANA_URLS.get(kind)

    if kind == "wiki":
        title = rest.replace("_", " ")
        return f"Wikipedia: {title}", f"https://en.wikipedia.org/wiki/{rest}"

    # generic fallback: treat the whole key as a text citation
    src = key
    if quote:
        src += f': "{quote}"'
    return src, None


def sb_url(ref: str) -> str:
    return f"https://vedabase.cc/sb/{ref.replace('.', '/')}/"


def wiki_url(title: str) -> str:
    return f"https://en.wikipedia.org/wiki/{title}"
