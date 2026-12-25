#!/usr/bin/env python3
"""Normalize + classify raw source items into the catalog `editions` table.

Reads:
  catalog/raw/ia/items.jsonl          (Internet Archive harvest, contract format)
  catalog/raw/<source>/items.jsonl    (sibling source threads, contract format)
Writes:
  editions, norm_meta, sources, harvest_log (summary)

Extraction: title normalization, author / commentator / translator / editor from
title patterns, edition type, category + subcategory per the master-plan taxonomy,
relevance flag (Hindu/Vedic in-scope), language/script/year/pages guesses.
Never fabricates: unknown fields stay NULL; raw metadata is preserved in metadata_json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CATEGORY_RULES, HINDU_KEYWORDS, HINDU_KEYWORDS_SA, RAW, as_list, clean_text, first, get_db,
    load_json, norm_title, now_iso, save_json, slugify, strip_diacritics, upsert_source, year_from,
)

LANG_MAP = {
    "san": "sa", "sanskrit": "sa", "hin": "hi", "hindi": "hi", "eng": "en", "english": "en",
    "ben": "bn", "bengali": "bn", "tam": "ta", "tamil": "ta", "tel": "te", "telugu": "te",
    "kan": "kn", "kannada": "kn", "mal": "ml", "malayalam": "ml", "mar": "mr", "marathi": "mr",
    "guj": "gu", "gujarati": "gu", "urd": "ur", "urdu": "ur", "pan": "pa", "punjabi": "pa",
    "ori": "or", "odia": "or", "asm": "as", "assamese": "as", "lat": "la", "latin": "la",
    "pli": "pi", "pali": "pi", "pra": "pra", "prakrit": "pra", "mai": "mai", "bho": "bho",
    "raj": "raj", "nep": "ne", "nepali": "ne", "sin": "si", "sinhala": "si", "tib": "bo",
    "tibetan": "bo", "chi": "zh", "ger": "de", "fre": "fr", "fra": "fr", "rus": "ru",
    "ara": "ar", "persian": "fa", "per": "fa", "fas": "fa", "telu": "te", "kann": "kn",
    "mara": "mr", "beng": "bn", "gujr": "gu", "taml": "ta", "maly": "ml", "oriya": "or",
}
SCRIPT_BY_LANG = {
    "hi": "Devanagari", "mr": "Devanagari", "ne": "Devanagari", "bn": "Bengali", "ta": "Tamil",
    "te": "Telugu", "kn": "Kannada", "ml": "Malayalam", "gu": "Gujarati", "pa": "Gurmukhi",
    "or": "Odia", "as": "Assamese", "ur": "Urdu", "fa": "Persian", "ar": "Arabic", "bo": "Tibetan",
    "si": "Sinhala",
}
DEVANAGARI_RE = re.compile(r"[\u0900-\u097f]")

SOURCE_DEFAULTS = {
    "internet_archive": {"type": "unknown", "language": None},
    "gretil": {"type": "original", "language": "sa"},
    "sarit": {"type": "original", "language": "sa"},
    "sanskrit-data": {"type": "original", "language": "sa"},
    "sanskritdocuments": {"type": "original", "language": "sa"},
    "sacred-texts": {"type": "translation", "language": "en"},
    "wikisource": {"type": "original", "language": "sa"},
    "gitasupersite": {"type": "original", "language": "sa"},
    "valmikiramayan": {"type": "original", "language": "sa"},
    "vedabase": {"type": "translation", "language": "en"},
    "vedicscriptures": {"type": "translation", "language": "en"},
    "mahabharata": {"type": "original", "language": "sa"},
    "bhagavad-gita-org": {"type": "translation", "language": "en"},
}

SOURCE_META = {
    "internet_archive": ("Internet Archive", "https://archive.org", "archive", "mixed (per item)"),
    "gretil": ("GRETIL (Göttingen Register of Electronic Texts in Indian Languages)", "https://gretil.sub.uni-goettingen.de/", "etext-corpus", "see source"),
    "sarit": ("SARIT (Search and Retrieval of Indic Texts)", "https://github.com/sarit/SARIT-corpus", "etext-corpus", "see source"),
    "sanskrit-data": ("sanskrit/data (GitHub)", "https://github.com/sanskrit/data", "etext-corpus", "see source"),
    "sanskritdocuments": ("Sanskrit Documents", "https://sanskritdocuments.org/", "etext-corpus", "see source"),
    "sacred-texts": ("Sacred Texts (Hinduism)", "https://sacred-texts.com/", "etext-corpus", "see source"),
    "wikisource": ("Wikisource (sa/hi)", "https://sa.wikisource.org/", "etext-corpus", "CC BY-SA"),
    "gitasupersite": ("Gita Supersite (IIT Kanpur)", "https://old.gitasupersite.in/", "etext-corpus", "see source"),
    "valmikiramayan": ("Valmiki Ramayana", "https://valmikiramayan.net/", "etext-corpus", "see source"),
    "vedabase": ("Vedabase", "https://vedabase.cc/", "etext-api", "see source"),
    "vedicscriptures": ("Vedic Scriptures (GitHub Pages)", "https://vedicscriptures.github.io/", "etext-api", "see source"),
    "mahabharata": ("Mahabharata online", "https://mahabharataonline.com/", "etext-corpus", "see source"),
    "bhagavad-gita-org": ("Bhagavad-Gita.org", "https://bhagavad-gita.org/", "etext-corpus", "see source"),
}

# ---------------------------------------------------------------------------
# Title pattern extraction
# ---------------------------------------------------------------------------

KNOWN_PERSONS = [
    (r"\b(adi )?shankaracharya\b|\bshankaracarya\b|\bsankaracharya\b|\bsri shankara\b|\bshankara\b", "Adi Shankara"),
    (r"\bramanujacharya\b|\bramanuja\b|\bsri ramanuja\b", "Ramanuja"),
    (r"\bmadhvacharya\b|\bmadhvacarya\b|\bmadhva\b|\banandatirtha\b|\banandatIrtha\b", "Madhvacharya"),
    (r"\babhinavagupta\b", "Abhinavagupta"),
    (r"\bkshemaraja\b|\bksemaraja\b", "Kshemaraja"),
    (r"\bsayanacharya\b|\bsayana\b|\bsayanacarya\b", "Sayana"),
    (r"\bsridhara ?swami\b|\bsridhara ?svami\b|\bsridhara\b", "Sridhara Swami"),
    (r"\bvallabhacharya\b|\bvallabhacarya\b|\bvallabha\b", "Vallabhacharya"),
    (r"\bmadhusudana ?saraswati\b|\bmadhusudana\b", "Madhusudana Saraswati"),
    (r"\bvedanta ?desika\b|\bvenkatanatha\b", "Vedanta Desika"),
    (r"\bnimbarka\b|\bnimbarkacharya\b", "Nimbarka"),
    (r"\bjayatirtha\b", "Jayatirtha"),
    (r"\bvyasatirtha\b", "Vyasatirtha"),
    (r"\braghunatha ?siromani\b", "Raghunatha Siromani"),
    (r"\bgangesa\b|\bgangesa\b|\bgangadhar\b", "Gangesha Upadhyaya"),
    (r"\bvachaspati ?misra\b|\bvacspati ?misra\b", "Vachaspati Mishra"),
    (r"\bpatanjali\b", "Patanjali"),
    (r"\bpanini\b", "Panini"),
    (r"\byaska\b", "Yaska"),
    (r"\bvalmiki\b", "Valmiki"),
    (r"\bvyasa\b|\bvedavyasa\b|\bveda ?vyasa\b", "Vyasa"),
    (r"\bkalidasa\b", "Kalidasa"),
    (r"\btulsidas\b|\btulsi ?das\b", "Tulsidas"),
    (r"\bsurdas\b|\bsur ?das\b", "Surdas"),
    (r"\bmirabai\b|\bmeera ?bai\b", "Mirabai"),
    (r"\bkabir\b|\b kabir\b", "Kabir"),
    (r"\bramananda\b", "Ramananda"),
    (r"\bchaitanya\b|\bcaitanya\b", "Chaitanya Mahaprabhu"),
    (r"\bbasavanna\b|\bbasava\b", "Basavanna"),
    (r"\btukaram\b", "Tukaram"),
    (r"\bnamdev\b|\bnamadeva\b", "Namdev"),
    (r"\bjnaneshwar\b|\bjnanesvara\b|\bgyaneshwar\b", "Jnaneshwar"),
    (r"\bsureshvaracharya\b|\bsuresvara\b|\bsureshvara\b", "Sureshvaracharya"),
    (r"\bvidyaranya\b|\bvidyaranya\b|\bmadhavacharya\b", "Vidyaranya"),
    (r"\bappayya ?dikshita\b|\bappaya ?diksita\b", "Appayya Dikshita"),
    (r"\bneelakantha\b|\bnilakantha\b|\bneelkanth\b", "Nilakantha"),
    (r"\bharadatta\b", "Haradatta"),
    (r"\bmedhatithi\b", "Medhatithi"),
    (r"\bmanu\b", "Manu"),
    (r"\byajnavalkya\b", "Yajnavalkya"),
    (r"\bnarada\b", "Narada"),
    (r"\bparashara\b|\bparasara\b", "Parashara"),
    (r"\bvasishtha\b|\bvasistha\b", "Vasishtha"),
    (r"\bgaudapada\b|\bgaudapada\b", "Gaudapada"),
    (r"\bramanuja\b", "Ramanuja"),
]


_PERSON_RX = re.compile(
    "|".join(f"(?P<p{i}>{pat})" for i, (pat, _) in enumerate(KNOWN_PERSONS))
)


def find_person(text: str) -> str | None:
    if not text:
        return None
    low = strip_diacritics(text).lower()
    m = _PERSON_RX.search(low)
    if not m:
        return None
    return KNOWN_PERSONS[int(m.lastgroup[1:])][1]


def clean_person_name(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip(" .,:;-–—()[]\"'")
    s = re.sub(r"^(?:the|sri|shri|srimad|srimat|maharshi|mahakavi|pandita|pandit)\s+", "", s, flags=re.I)
    s = re.sub(r"\s+(?:called|named|known as|alias|on|of|the|and others|etc\.?)$", "", s, flags=re.I)
    return s.strip(" .,:;-–—()[]\"'")


COMMENTARY_WORDS = re.compile(
    r"\b(commentary|commentaries|bhashya|bhasya|bhāṣya|tika|teeka|ṭīkā|vartika|varttika|vārtika|"
    r"vyakhya|vyākhyā|vivarana|dipika|dīpikā|prakasha|prakāśa|manjari|mañjarī|chandrika|kaumudi|"
    r"subcommentary|gloss|annotation|annotated)\b",
    re.I,
)
TRANSLATION_WORDS = re.compile(
    r"\b(translation|translated|translations|anuvada|anuvāda|tarjuma|render(?:ing)?|english rendering)\b", re.I
)
TRANSLIT_WORDS = re.compile(r"\b(transliteration|transliterated|roman(?:ized)?|iast|roman script)\b", re.I)
STUDY_WORDS = re.compile(r"\b(critical study|a study|study of|introduction|thesis|dissertation|research|essays?|monograph)\b", re.I)
COMPILATION_WORDS = re.compile(r"\b(compilation|compiled|collection|selections?|anthology|sangraha|saṃgraha|samgraha|nisarga)\b", re.I)
PERIODICAL_WORDS = re.compile(r"\b(journal|patrika|patrikā|magazine|bulletin|proceedings|gazette|newsletter|samachar|samācār)\b", re.I)

RE_COMM_WITH = re.compile(
    r"\b(?:with|along\s*with|together\s*with|including|accompanied\s+by)\s+(?:the\s+)?(?:[\w-]+\s+){0,3}?"
    r"(?:commentary|bhashya|bhasya|tika|teeka|vartika|vyakhya|dipika|prakasha|manjari|chandrika|gloss|subcommentary)"
    r"\s*(?:of|by|named|called)?\s*(?:sri\s+|shri\s+|adi\s+)?([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,4})",
    re.I,
)
RE_COMM_BY = re.compile(
    r"\b(?:commentary|bhashya|bhasya|tika|teeka|vartika|vyakhya|dipika|prakasha|manjari|chandrika|gloss)\s+"
    r"(?:of|by)\s+(?:sri\s+|shri\s+|adi\s+)?([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,4})",
    re.I,
)
RE_TRANS_BY = re.compile(
    r"\b(?:translated|translation|rendered|render(?:ing)?)\s+(?:in(?:to)?\s+\w+\s+)?by\s+"
    r"(?:dr\.?\s+|prof\.?\s+|swami\s+|sri\s+|shri\s+|pt\.?\s+|pandit\s+)?([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,4})",
    re.I,
)
RE_EDITED_BY = re.compile(
    r"\b(?:edited|editor|edited\s+and\s+translated|compiled|compiler)\s*(?:by|:)?\s+"
    r"(?:dr\.?\s+|prof\.?\s+|swami\s+|sri\s+|shri\s+|pt\.?\s+|pandit\s+)?([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,4})",
    re.I,
)
RE_BY = re.compile(
    r"\bby\s+(?:dr\.?\s+|prof\.?\s+|swami\s+|sri\s+|shri\s+|pt\.?\s+|pandit\s+|maharshi\s+|mahakavi\s+)?"
    r"([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,4})",
    re.I,
)


def extract_people(title: str) -> dict:
    """Extract commentator / translator / editor / author from title patterns."""
    t = title or ""
    out = {"commentator": None, "translator": None, "editor": None, "author": None}
    m = RE_COMM_WITH.search(t) or RE_COMM_BY.search(t)
    if m:
        raw = clean_person_name(m.group(1))
        out["commentator"] = find_person(raw) or (raw if len(raw) > 2 else None)
    m = RE_TRANS_BY.search(t)
    if m:
        raw = clean_person_name(m.group(1))
        out["translator"] = find_person(raw) or (raw if len(raw) > 2 else None)
    m = RE_EDITED_BY.search(t)
    if m:
        raw = clean_person_name(m.group(1))
        out["editor"] = find_person(raw) or (raw if len(raw) > 2 else None)
    if not out["commentator"] and not out["translator"] and not out["editor"]:
        m = RE_BY.search(t)
        if m:
            raw = clean_person_name(m.group(1))
            out["author"] = find_person(raw) or (raw if len(raw) > 2 else None)
    return out


def guess_type(title: str, source: str, raw: dict | None = None) -> str:
    t = title or ""
    low = strip_diacritics(t).lower()
    if COMMENTARY_WORDS.search(low) or COMMENTARY_WORDS.search(t):
        return "commentary"
    if TRANSLIT_WORDS.search(low):
        return "transliteration"
    if TRANSLATION_WORDS.search(low):
        return "translation"
    if PERIODICAL_WORDS.search(low):
        return "periodical"
    if STUDY_WORDS.search(low):
        return "study"
    if COMPILATION_WORDS.search(low):
        return "compilation"
    d = SOURCE_DEFAULTS.get(source, {})
    if d.get("type") and d["type"] != "unknown":
        return d["type"]
    return "unknown"


NOISE_PATTERNS = [
    r"\bwith\s+(?:the\s+)?(?:[\w-]+\s+){0,3}?(?:commentary|bhashya|bhasya|tika|teeka|vartika|vyakhya|dipika|prakasha|manjari|chandrika|gloss|subcommentary|translation|transliteration|english translation|hindi translation|sanskrit commentary|notes|introduction)\b.*$",
    r"\balong\s+with\b.*$",
    r"\btogether\s+with\b.*$",
    r"\bcontaining\b.*$",
    r"\bincluding\b.*$",
    r"\btranslated\s+(?:in(?:to)?\s+\w+\s+)?by\b.*$",
    r"\btranslation\s+(?:in(?:to)?\s+\w+\s+)?by\b.*$",
    r"\bedited\s+(?:and\s+translated\s+)?by\b.*$",
    r"\bcommentary\s+(?:of|by)\b.*$",
    r"\bwith\s+(?:english|hindi|sanskrit|tamil|telugu|bengali|marathi|gujarati|kannada|malayalam)\b.*$",
    r"\b(?:part|pt\.?|vol\.?|volume|book|kanda|kāṇḍa|skandha|canto|adhyaya|adhyāya|chapter|sarga|no\.?|number)\s*[-:]?\s*\d+[a-z]?\b.*$",
    r"\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th))\s+(?:edition|ed\.?|reprint|impression)\b.*$",
    r"\b(?:edition|ed\.|reprint|reprinted|published|publication|press|series|sahitya|academy|granthamala|granthavali|mala)\b.*$",
    r"\b(?:sanskrit|english|hindi)\s+(?:text|version|edition)\b.*$",
]
LEADING_NOISE = re.compile(
    r"^(?:the|a|an|sri|shri|srimad|srimat|sri mad|sri sri|paramahamsa|maharshi|mahakavi|pandita|pandit|dr\.?|prof\.?)\s+",
    re.I,
)


_NOISE_RX = re.compile("|".join(f"(?:{p})" for p in NOISE_PATTERNS), re.I)
_BRACKET_RX = re.compile(r"\([^)]*\)|\[[^\]]*\]")
_SPLIT_RX = re.compile(r"\s*[:;]\s*|\s+--\s+|\s+—\s+")
_NONALNUM_RX = re.compile(r"[^a-z0-9\u0900-\u097f]+")


def base_title(title: str) -> str:
    """Conservative base title for grouping editions into works."""
    t = clean_text(title or "")
    if not t:
        return ""
    t = _BRACKET_RX.sub(" ", t)
    t = _SPLIT_RX.split(t)[0]
    t = strip_diacritics(t).lower()
    t = _NOISE_RX.sub(" ", t)
    t = _NONALNUM_RX.sub(" ", t).strip()
    for _ in range(3):
        t2 = LEADING_NOISE.sub("", t).strip()
        if t2 == t:
            break
        t = t2
    toks = [w for w in t.split() if len(w) > 1 or w.isdigit()]
    return " ".join(toks)[:120].strip()


def compact_key(s: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f]", "", strip_diacritics(s or "").lower())


_CLASSIFY_RULES: list[tuple[str, str | None]] = [(cat, sub) for cat, sub, _ in CATEGORY_RULES]
_CLASSIFY_RX = re.compile(
    "|".join(f"(?P<r{i}>(?:{'|'.join(pats)}))" for i, (_, _, pats) in enumerate(CATEGORY_RULES))
)


def classify(text_blob: str, raw_blob: str) -> tuple[str, str | None]:
    low = strip_diacritics(text_blob or "").lower()
    m = _CLASSIFY_RX.search(low)
    if m:
        return _CLASSIFY_RULES[int(m.lastgroup[1:])]
    if raw_blob:
        m = _CLASSIFY_RX.search(raw_blob)
        if m:
            return _CLASSIFY_RULES[int(m.lastgroup[1:])]
    return "other", None


_KW_SINGLE = {k for k in HINDU_KEYWORDS if k.isascii() and " " not in k}
_KW_MULTI = [k for k in HINDU_KEYWORDS if k.isascii() and " " in k]
_KW_SA = sorted(set(HINDU_KEYWORDS_SA), key=len, reverse=True)
_TOKEN_RX = re.compile(r"[a-z0-9]+")


def _hits(text: str) -> int:
    if not text:
        return 0
    low = strip_diacritics(text).lower()
    toks = set(_TOKEN_RX.findall(low))
    n = len(toks & _KW_SINGLE)
    for kw in _KW_MULTI:
        if kw in low:
            n += 1
    for kw in _KW_SA:
        if kw in text:
            n += 1
    return n


def relevance_score(title: str, subject: str, description: str, languages: list[str], collections: list[str]) -> int:
    score = 3 * min(_hits(title), 4)
    score += 2 * min(_hits(subject), 4)
    score += min(_hits(description), 4)
    if "sa" in languages:
        score += 4
    if "hi" in languages:
        score += 1
    if "digitallibraryindia" in collections:
        score += 1
    return score


def parse_pages(desc: str, raw: dict) -> int | None:
    for v in (raw.get("imagecount"), raw.get("pages")):
        try:
            if v and int(v) > 0:
                return int(v)
        except Exception:
            pass
    if desc:
        m = re.search(r"(\d{1,5})\s*(?:pages|p\.|pp\.)", desc, re.I)
        if m:
            return int(m.group(1))
        m = re.match(r"^\s*(?:[ivxlcdm]+,\s*)?(\d{1,5})\s*(?:p|pages)?\b", desc, re.I)
        if m:
            return int(m.group(1))
    return None


def parse_place(publisher: str | None) -> str | None:
    if not publisher:
        return None
    p = publisher.strip()
    m = re.match(r"^([A-Z][A-Za-z.\s]{1,24}?)\s*[:;,]\s*\S", p)
    if m:
        cand = m.group(1).strip()
        if len(cand.split()) <= 3:
            return cand
    return None


def norm_languages(v) -> list[str]:
    out = []
    for x in as_list(v):
        for part in re.split(r"[,;/]", x):
            p = part.strip().lower()
            if not p:
                continue
            code = LANG_MAP.get(p, p if len(p) <= 3 else None)
            if code and code not in out:
                out.append(code)
    return out


def norm_ia_item(item: dict) -> dict:
    raw = (item.get("metadata") or {}).get("raw") or {}
    ident = item.get("source_item_id") or raw.get("identifier")
    title = clean_text(first(raw.get("title")) or item.get("title") or "")
    creator = first(raw.get("creator")) or item.get("author")
    if isinstance(creator, list):
        creator = "; ".join(str(x) for x in creator if x)
    creator = clean_text(str(creator)) if creator else None
    publisher = clean_text(str(first(raw.get("publisher")) or item.get("publisher") or "")) or None
    desc = " ".join(as_list(raw.get("description")))
    subject = " ".join(as_list(raw.get("subject")))
    langs = norm_languages(raw.get("language") or item.get("language"))
    colls = [c.lower() for c in as_list(raw.get("collection"))]
    year = year_from(raw.get("year"), raw.get("date"), item.get("year"))
    pages = parse_pages(desc, raw)
    people = extract_people(title)
    author = people["author"] or (find_person(creator) if creator else None) or creator
    commentator = people["commentator"]
    translator = people["translator"]
    editor = people["editor"]
    if not commentator and creator and re.search(r"\b(commentary|bhashya|bhasya|tika|teeka|vartika|vyakhya)\b", title, re.I):
        commentator = find_person(creator) or creator
    etype = guess_type(title, "internet_archive")
    if etype == "unknown" and commentator:
        etype = "commentary"
    rel = relevance_score(title, subject, desc[:600], langs, colls)
    cat, sub = classify(title + " " + subject, "") if rel >= 3 else ("unclassified", None)
    if rel >= 3 and cat == "other":
        cat = "other"
    script = "Devanagari" if DEVANAGARI_RE.search(title) else (SCRIPT_BY_LANG.get(langs[0]) if langs else None)
    return {
        "id": f"ia:{ident}",
        "work_id": None,
        "title": title or ident,
        "type": etype,
        "author_id": None,
        "editor": editor,
        "publisher": publisher,
        "place": parse_place(publisher),
        "year": year,
        "language": ",".join(langs) if langs else None,
        "script": script,
        "pages": pages,
        "source": "internet_archive",
        "source_item_id": ident,
        "source_url": item.get("source_url") or f"https://archive.org/details/{ident}",
        "download_url": item.get("download_url") or f"https://archive.org/download/{ident}",
        # Never guess the OCR filename: DLI items often use a different *_djvu.txt name.
        # fetch_text.py sets text_url only when the real file is confirmed via the metadata API.
        "text_url": None,
        "file_sha256": None,
        "file_size": raw.get("item_size") if isinstance(raw.get("item_size"), int) else None,
        "license": item.get("license") or first(raw.get("licenseurl")),
        "rights": item.get("rights") or first(raw.get("rights")),
        "quality": "unknown",
        "quality_notes": None,
        "duplicate_of": None,
        "harvested_at": (item.get("metadata") or {}).get("harvested_at") or now_iso(),
        "metadata_json": json.dumps(raw, ensure_ascii=False, separators=(",", ":")),
        "_rel": rel, "_cat": cat, "_sub": sub, "_base": base_title(title), "_author": author,
        "_commentator": commentator, "_translator": translator, "_editor": editor,
        "_title_sa": title if DEVANAGARI_RE.search(title) else None,
        "_title_translit": title if not DEVANAGARI_RE.search(title) else None,
        "_title_en": title if not DEVANAGARI_RE.search(title) else None,
        "_langs": langs, "_text_path": None,
    }


def norm_generic_item(item: dict, source: str) -> dict:
    sid = str(item.get("source_item_id") or "")
    eid = sid if ":" in sid else f"{source}:{sid}"
    title = clean_text(str(item.get("title") or sid))
    author = clean_text(str(item.get("author") or "")) or None
    commentator = clean_text(str(item.get("commentator") or "")) or None
    translator = clean_text(str(item.get("translator") or "")) or None
    editor = clean_text(str(item.get("editor") or "")) or None
    publisher = clean_text(str(item.get("publisher") or "")) or None
    year = year_from(item.get("year"))
    langs = norm_languages(item.get("language") or SOURCE_DEFAULTS.get(source, {}).get("language"))
    pages = item.get("pages")
    try:
        pages = int(pages) if pages not in (None, "") else None
    except Exception:
        pages = None
    people = extract_people(title)
    commentator = commentator or people["commentator"]
    translator = translator or people["translator"]
    editor = editor or people["editor"]
    author = author or people["author"]
    etype = guess_type(title, source)
    if etype == "unknown" and commentator:
        etype = "commentary"
    cat, sub = classify(title, "")
    script = item.get("script") or ("Devanagari" if DEVANAGARI_RE.search(title) else (SCRIPT_BY_LANG.get(langs[0]) if langs else None))
    return {
        "id": eid,
        "work_id": None,
        "title": title,
        "type": etype,
        "author_id": None,
        "editor": editor,
        "publisher": publisher,
        "place": parse_place(publisher),
        "year": year,
        "language": ",".join(langs) if langs else None,
        "script": script,
        "pages": pages,
        "source": source,
        "source_item_id": sid,
        "source_url": item.get("source_url"),
        "download_url": item.get("download_url"),
        "text_url": item.get("text_url") or item.get("source_url"),
        "file_sha256": None,
        "file_size": None,
        "license": item.get("license"),
        "rights": item.get("rights"),
        "quality": "unknown",
        "quality_notes": None,
        "duplicate_of": None,
        "harvested_at": now_iso(),
        "metadata_json": json.dumps(item.get("metadata") if item.get("metadata") is not None else item, ensure_ascii=False, separators=(",", ":")),
        "_rel": 10, "_cat": cat, "_sub": sub, "_base": base_title(title), "_author": author,
        "_commentator": commentator, "_translator": translator, "_editor": editor,
        "_title_sa": item.get("title_sa") or (title if DEVANAGARI_RE.search(title) else None),
        "_title_translit": item.get("title_translit") or (title if not DEVANAGARI_RE.search(title) else None),
        "_title_en": item.get("title_en") or (title if not DEVANAGARI_RE.search(title) else None),
        "_langs": langs, "_text_path": item.get("text_path"),
    }


def work_key_for(rec: dict) -> str:
    base = rec["_base"] or norm_title(rec["title"])
    etype = rec["type"]
    author = strip_diacritics(rec["_author"] or "").lower().strip()
    comm = strip_diacritics(rec["_commentator"] or "").lower().strip()
    trans = strip_diacritics(rec["_translator"] or "").lower().strip()
    if etype == "commentary":
        who = compact_key(comm or author or "unknown")
        return f"{compact_key(base)}|c|{who}"
    if etype == "translation":
        who = compact_key(trans or author or "unknown")
        lang = (rec["_langs"][0] if rec["_langs"] else "en")
        return f"{compact_key(base)}|t|{who}|{lang}"
    if etype == "transliteration":
        return f"{compact_key(base)}|r|{compact_key(author or 'unknown')}"
    who = compact_key(author or "")
    return f"{compact_key(base)}|{who}" if who else compact_key(base)


def upsert_edition(conn, rec: dict) -> None:
    conn.execute(
        """INSERT INTO editions(id, work_id, title, type, author_id, editor, publisher, place, year, language, script,
             pages, source, source_item_id, source_url, download_url, text_url, file_sha256, file_size, license, rights,
             quality, quality_notes, duplicate_of, harvested_at, metadata_json)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET
             title=excluded.title, type=excluded.type, editor=excluded.editor, publisher=excluded.publisher,
             place=excluded.place, year=excluded.year, language=excluded.language, script=excluded.script,
             pages=excluded.pages, source=excluded.source, source_item_id=excluded.source_item_id,
             source_url=excluded.source_url, download_url=excluded.download_url, text_url=excluded.text_url,
             file_size=excluded.file_size, license=excluded.license, rights=excluded.rights,
             harvested_at=excluded.harvested_at, metadata_json=excluded.metadata_json""",
        (
            rec["id"], rec["work_id"], rec["title"], rec["type"], rec["author_id"], rec["editor"], rec["publisher"],
            rec["place"], rec["year"], rec["language"], rec["script"], rec["pages"], rec["source"],
            rec["source_item_id"], rec["source_url"], rec["download_url"], rec["text_url"], rec["file_sha256"],
            rec["file_size"], rec["license"], rec["rights"], rec["quality"], rec["quality_notes"],
            rec["duplicate_of"], rec["harvested_at"], rec["metadata_json"],
        ),
    )
    conn.execute(
        """INSERT INTO norm_meta(edition_id, source, relevance, category, subcategory, type_guess, base_title,
             norm_title, norm_author, work_key, author_name, commentator, translator, editor_name, title_sa,
             title_translit, title_en, pages_guess, year_guess, language_guess, script_guess, text_path, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(edition_id) DO UPDATE SET
             source=excluded.source, relevance=excluded.relevance, category=excluded.category,
             subcategory=excluded.subcategory, type_guess=excluded.type_guess, base_title=excluded.base_title,
             norm_title=excluded.norm_title, norm_author=excluded.norm_author, work_key=excluded.work_key,
             author_name=excluded.author_name, commentator=excluded.commentator, translator=excluded.translator,
             editor_name=excluded.editor_name, title_sa=excluded.title_sa, title_translit=excluded.title_translit,
             title_en=excluded.title_en, pages_guess=excluded.pages_guess, year_guess=excluded.year_guess,
             language_guess=excluded.language_guess, script_guess=excluded.script_guess,
             text_path=COALESCE(excluded.text_path, norm_meta.text_path), updated_at=excluded.updated_at""",
        (
            rec["id"], rec["source"], rec["_rel"], rec["_cat"], rec["_sub"], rec["type"], rec["_base"],
            norm_title(rec["title"]), norm_title(rec["_author"] or ""), work_key_for(rec), rec["_author"],
            rec["_commentator"], rec["_translator"], rec["_editor"], rec["_title_sa"], rec["_title_translit"],
            rec["_title_en"], rec["pages"], rec["year"], ",".join(rec["_langs"]), rec["script"], rec["_text_path"],
            now_iso(),
        ),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated sources to ingest (default: all)")
    ap.add_argument("--batch", type=int, default=5000)
    ap.add_argument("--skip-existing", action="store_true", help="skip items whose edition id is already in the DB")
    args = ap.parse_args()
    only = set(x.strip() for x in args.only.split(",") if x.strip())

    conn = get_db()
    t0 = time.time()
    counts = {}
    total = 0
    existing: set[str] = set()
    if args.skip_existing:
        existing = {r[0] for r in conn.execute("SELECT id FROM editions")}
        print(f"skip-existing: {len(existing):,} editions already in DB", flush=True)

    def ingest_stream(source: str, path: Path, fn) -> int:
        n = 0
        batch = []
        for line in path.open("r", encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except Exception:
                continue
            if existing:
                sid = item.get("source_item_id")
                eid = f"ia:{sid}" if source == "internet_archive" else (str(sid) if sid and ":" in str(sid) else f"{source}:{sid}")
                if eid in existing:
                    continue
            try:
                rec = fn(item)
            except Exception as e:  # noqa: BLE001
                print(f"  normalize error in {source}: {e}")
                continue
            batch.append(rec)
            if len(batch) >= args.batch:
                for r in batch:
                    upsert_edition(conn, r)
                conn.commit()
                n += len(batch)
                batch = []
        for r in batch:
            upsert_edition(conn, r)
        conn.commit()
        n += len(batch)
        return n

    # IA harvest (prefer deduplicated raw if present)
    ia_path = RAW / "ia" / "items_dedup.jsonl"
    if not ia_path.exists():
        ia_path = RAW / "ia" / "items.jsonl"
    if ia_path.exists() and (not only or "internet_archive" in only):
        n = ingest_stream("internet_archive", ia_path, norm_ia_item)
        counts["internet_archive"] = n
        total += n
        print(f"internet_archive: {n:,} items in {time.time()-t0:.0f}s", flush=True)

    # Sibling raw dirs: catalog/raw/<source>/items.jsonl
    for d in sorted(RAW.iterdir()):
        if not d.is_dir() or d.name == "ia":
            continue
        p = d / "items.jsonl"
        if not p.exists():
            continue
        src = d.name
        if only and src not in only:
            continue
        n = ingest_stream(src, p, lambda it, s=src: norm_generic_item(it, s))
        counts[src] = n
        total += n
        print(f"{src}: {n:,} items in {time.time()-t0:.0f}s", flush=True)

    # Sources table
    for src, n in counts.items():
        meta = SOURCE_META.get(src, (src, "", "source", "see source"))
        upsert_source(conn, src, meta[0], meta[1], meta[2], license_=meta[3], item_count=n, last_harvested_at=now_iso())
    conn.commit()

    # Summary
    row = conn.execute("SELECT COUNT(*) c, SUM(CASE WHEN relevance >= 3 THEN 1 ELSE 0 END) rel FROM norm_meta").fetchone()
    print(f"normalize done: {total:,} items this run; catalog editions={row['c']:,}, relevant={row['rel'] or 0:,} in {time.time()-t0:.0f}s")
    save_json(RAW / "normalize_summary.json", {"at": now_iso(), "ingested": counts, "total_editions": row["c"], "relevant": row["rel"] or 0})
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
