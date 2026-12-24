"""Shared helpers for the Granthakosha pipeline (stdlib only)."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
RAW = CATALOG / "raw"
TEXT = CATALOG / "text"
EXPORT = CATALOG / "export"
CANON = ROOT / "data" / "canon"
DB_PATH = CATALOG / "granthakosha.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

UA = "Granthakosha/0.1 (open catalog of Hindu and Vedic texts; metadata + OCR text only)"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

for _d in (CATALOG, RAW, TEXT, EXPORT):
    _d.mkdir(parents=True, exist_ok=True)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def get_db(path: Path | str | None = None, init: bool = True) -> sqlite3.Connection:
    p = Path(path) if path else DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=120)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA cache_size=-200000")
    if init:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def http_get(
    url: str,
    timeout: int = 45,
    retries: int = 4,
    headers: dict | None = None,
    backoff: float = 2.0,
) -> bytes:
    """GET with exponential backoff. Raises the last error after retries."""
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404, 410):
                raise
            if attempt < retries:
                time.sleep(backoff * (2**attempt))
        except Exception as e:  # noqa: BLE001 - network errors
            last = e
            if attempt < retries:
                time.sleep(backoff * (2**attempt))
    raise last  # type: ignore[misc]


def http_json(url: str, timeout: int = 45, retries: int = 4, headers: dict | None = None):
    raw = http_get(url, timeout=timeout, retries=retries, headers=headers)
    return json.loads(raw.decode("utf-8", errors="replace"))


def append_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def read_jsonl(path: Path):
    if not path.exists():
        return
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="replace")).hexdigest()


def gzip_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(data)
    os.replace(tmp, path)


def gzip_read(path: Path) -> bytes:
    with gzip.open(path, "rb") as f:
        return f.read()


def log_harvest(
    conn: sqlite3.Connection,
    source: str,
    query: str,
    cursor: str | None,
    items: int,
    errors: int,
    started_at: str,
    finished_at: str | None = None,
) -> None:
    conn.execute(
        "INSERT INTO harvest_log(source, query, cursor, items, errors, started_at, finished_at) VALUES (?,?,?,?,?,?,?)",
        (source, query, cursor, items, errors, started_at, finished_at or now_iso()),
    )
    conn.commit()


def upsert_source(
    conn: sqlite3.Connection,
    sid: str,
    name: str,
    base_url: str,
    kind: str,
    license_: str = "unknown",
    notes: str = "",
    item_count: int | None = None,
    last_harvested_at: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO sources(id, name, base_url, kind, license, notes, last_harvested_at, item_count)
           VALUES (?,?,?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET
             name=excluded.name, base_url=excluded.base_url, kind=excluded.kind,
             license=excluded.license, notes=excluded.notes,
             last_harvested_at=COALESCE(excluded.last_harvested_at, sources.last_harvested_at),
             item_count=COALESCE(excluded.item_count, sources.item_count)""",
        (sid, name, base_url, kind, license_, notes, last_harvested_at, item_count),
    )


# ---------------------------------------------------------------------------
# Text normalization helpers
# ---------------------------------------------------------------------------

_DIACRITICS = {
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ḹ": "l",
    "ṅ": "n", "ñ": "n", "ṭ": "t", "ḍ": "d", "ṇ": "n", "ś": "s", "ṣ": "s",
    "ṃ": "m", "ṁ": "m", "ḥ": "h", "Ā": "a", "Ī": "i", "Ū": "u", "Ṛ": "r",
    "Ṝ": "r", "Ḷ": "l", "Ṅ": "n", "Ñ": "n", "Ṭ": "t", "Ḍ": "d", "Ṇ": "n",
    "Ś": "s", "Ṣ": "s", "Ṃ": "m", "Ṁ": "m", "Ḥ": "h",
    "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
}
_DIA_TABLE = str.maketrans(_DIACRITICS)


def strip_diacritics(s: str) -> str:
    return (s or "").translate(_DIA_TABLE)


def slugify(s: str, maxlen: int = 80) -> str:
    s = strip_diacritics(unicodedata.normalize("NFKD", s or ""))
    s = s.lower()
    s = re.sub(r"[^a-z0-9\u0900-\u097f]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:maxlen].strip("-") or "unknown"


def norm_title(s: str) -> str:
    """Normalized title key for dedupe: lowercase, diacritics folded, punctuation stripped."""
    s = strip_diacritics(unicodedata.normalize("NFKC", s or ""))
    s = s.lower()
    s = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_text(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\x00", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def as_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, str):
                if x.strip():
                    out.append(x.strip())
            elif x is not None:
                out.append(str(x))
        return out
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    return [str(v)]


def first(v):
    if isinstance(v, list):
        return v[0] if v else None
    return v


def year_from(*vals) -> str | None:
    for v in vals:
        if v is None:
            continue
        if isinstance(v, list):
            v = first(v)
        m = re.search(r"(1[0-9]{3}|20[0-2][0-9])", str(v))
        if m:
            return m.group(1)
    return None


# ---------------------------------------------------------------------------
# Taxonomy + classification (master plan taxonomy)
# ---------------------------------------------------------------------------

CATEGORIES = [
    "veda", "vedanga", "upanishad", "itihasa", "purana", "smriti", "darshana",
    "tantra-agama", "stotra", "kavya", "bhashya", "bhakti", "modern-study",
    "other", "unclassified",
]

# Ordered keyword rules: (category, subcategory, [patterns]) — first match wins.
# Patterns are matched against a normalized (diacritic-free, lowercase) title +
# subject + description blob. Devanagari patterns are matched against raw text.
CATEGORY_RULES: list[tuple[str, str | None, list[str]]] = [
    ("veda", "rigveda", [r"\brig ?veda\b", r"\brg ?veda\b", r"\brgveda\b", r"\brik ?veda\b", r"ऋग्वेद"]),
    ("veda", "yajurveda", [r"\byajur ?veda\b", r"\byajurveda\b", r"\bshukla ?yajur", r"\bkrishna ?yajur", r"यजुर्वेद"]),
    ("veda", "samaveda", [r"\bsama ?veda\b", r"\bsamaveda\b", r"सामवेद"]),
    ("veda", "atharvaveda", [r"\batharva ?veda\b", r"\batharvaveda\b", r"अथर्ववेद"]),
    ("veda", "upanishad", [r"\baranyak", r"आरण्यक"]),
    ("veda", "brahmana", [r"\bbrahmana\b", r"\bbrahmanas\b", r"ब्राह्मण"]),
    ("veda", "samhita", [r"\bveda\b", r"\bvedas\b", r"\bvedic\b", r"\bsamhita\b", r"वेद"]),
    ("upanishad", None, [r"\bupanishad", r"\bupanisad", r"\bupanishads\b", r"उपनिषद"]),
    ("itihasa", "ramayana", [r"\bramayan", r"\bramayana\b", r"\bvalmiki\b", r"रामायण"]),
    ("itihasa", "mahabharata", [r"\bmahabharat", r"\bmahabharata\b", r"\bbharata\b.*\bwar\b", r"महाभारत"]),
    ("itihasa", "harivamsha", [r"\bharivamsh", r"\bharivams", r"हरिवंश"]),
    ("itihasa", None, [r"\bitihasa\b", r"\bramayana\b", r"\bmahabharata\b"]),
    ("purana", "mahapurana", [r"\bpurana\b", r"\bpuranas\b", r"\bpurana\b", r"\bbhagavata\b", r"\bskanda\b", r"\bpadma\b", r"\bmatsya\b", r"\bkurma\b", r"\blinga\b", r"\bmarkandeya\b", r"\bbhavishya\b", r"\bbrahmanda\b", r"\bbrahma ?vaivarta\b", r"\bvaraha\b", r"\bnarada\b", r"\bvamana\b", r"\bgaruda\b", r"\bvishnu ?purana\b", r"\bshiva ?purana\b", r"\bdevi ?bhagavata\b", r"पुराण"]),
    ("purana", "upapurana", [r"\bupapurana\b", r"\bupapuranas\b"]),
    ("purana", "sthala", [r"\bsthala ?purana\b", r"\bthalapurana\b"]),
    ("smriti", "dharmashastra", [r"\bmanusmriti\b", r"\bmanu ?smriti\b", r"\blaws of manu\b", r"\bdharma ?shastra", r"\bdharmasastra", r"\bsmriti\b", r"\byajnavalkya\b", r"\bnarada ?smriti\b", r"\bparashara\b", r"\bmimamsa\b.*\bdharma", r"\bgrihya\b", r"\bshulba\b", r"मनुस्मृति", r"धर्मशास्त्र"]),
    ("smriti", "grihya", [r"\bgrihya ?sutra", r"\bgrihyasutra", r"\bgrihya\b"]),
    ("smriti", "shrauta", [r"\bshrauta ?sutra", r"\bshrautasutra", r"\bshrauta\b"]),
    ("smriti", None, [r"\bsmriti\b", r"\bsmrti\b"]),
    ("vedanga", "vyakarana", [r"\bvyakarana\b", r"\bgrammar\b.*\bsanskrit\b", r"\bsanskrit grammar\b", r"\bashtadhyayi\b", r"\bpanini\b", r"\bsiddhanta ?kaumudi\b", r"\bmahabhashya\b", r"व्याकरण", r"अष्टाध्यायी"]),
    ("vedanga", "jyotisha", [r"\bjyotisha\b", r"\bjyotish\b", r"\bastrology\b", r"\bastronomy\b.*\bhindu\b", r"\bbrihat ?parashara\b", r"\bsurya ?siddhanta\b", r"ज्योतिष"]),
    ("vedanga", "shiksha", [r"\bshiksha\b", r"\bsiksa\b", r"\bpratishakhya\b", r"शिक्षा"]),
    ("vedanga", "kalpa", [r"\bkalpa ?sutra", r"\bkalpasutra", r"\bsulba ?sutra\b", r"\bshulba\b", r"कल्पसूत्र"]),
    ("vedanga", "nirukta", [r"\bnirukta\b", r"\byaska\b", r"निरुक्त"]),
    ("vedanga", "chandas", [r"\bchandas\b", r"\bchhandas\b", r"\bpingala\b", r"छन्दस्", r"छन्द"]),
    ("vedanga", None, [r"\bvedanga\b", r"\bvedangas\b", r"वेदाङ्ग"]),
    ("darshana", "vedanta", [r"\bvedanta\b", r"\bbrahma ?sutra", r"\bbrahmasutra\b", r"\bshariraka\b", r"\badhyatma\b", r"\badvaita\b", r"\bvishishtadvaita\b", r"\bdvaita\b", r"\bupadesha ?sahasri\b", r"\bpancadashi\b", r"\bvivekachudamani\b", r"\bvedantasara\b", r"\bbrahmasiddhi\b", r"वेदान्त", r"ब्रह्मसूत्र"]),
    ("darshana", "yoga", [r"\byoga ?sutra", r"\byogasutra", r"\byoga ?sutras\b", r"\bpatanjali\b.*\byoga", r"\bhatha ?yoga", r"\byoga ?darshana\b", r"योगसूत्र", r"पातञ्जल"]),
    ("darshana", "samkhya", [r"\bsamkhya\b", r"\bsankhya\b", r"\bsamkhyakarika\b", r"\bkapila\b.*\bsutra", r"सांख्य", r"साङ्ख्य"]),
    ("darshana", "nyaya", [r"\bnyaya\b", r"\bnyayasutra\b", r"\bnyaya ?sutra", r"\bnyayabhashya\b", r"\btarka\b", r"\bnavya ?nyaya\b", r"न्याय"]),
    ("darshana", "vaisheshika", [r"\bvaisheshika\b", r"\bvaisesika\b", r"\bvaisheshika ?sutra", r"वैशेषिक"]),
    ("darshana", "mimamsa", [r"\bmimamsa\b", r"\bmimamsa ?sutra", r"\bpurva ?mimamsa\b", r"\buttara ?mimamsa\b", r"\bshabara ?bhashya\b", r"मीमांसा"]),
    ("darshana", None, [r"\bdarshana\b", r"\bdarsana\b", r"\bphilosophy\b.*\bhindu\b", r"\bindian philosophy\b", r"\bsix systems\b", r"दर्शन"]),
    ("tantra-agama", "kashmir-shaivism", [r"\bkashmir ?shaivism\b", r"\btantraloka\b", r"\bpratyabhijna\b", r"\bspanda\b", r"\bshiva ?sutra", r"\babhinavagupta\b", r"\bkshemaraja\b", r"तन्त्रालोक", r"काश्मीर"]),
    ("tantra-agama", "shaiva", [r"\bshaiva\b", r"\bsaiva\b", r"\bshaiva ?agama", r"\bsaiva ?agama", r"\bagama\b", r"\bshiva ?purana\b", r"\blinga ?purana\b", r"\bskanda ?purana\b", r"\bmrtyunjaya\b", r"\brudram\b", r"शैव", r"आगम"]),
    ("tantra-agama", "shakta", [r"\bshakta\b", r"\bsakta\b", r"\bshakti ?tantra", r"\bdevi ?bhagavata\b", r"\bdevi ?mahatmya\b", r"\bchandi\b", r"\bkali\b.*\btantra", r"\btantra\b", r"\btantras\b", r"\btantrika\b", r"\byamala\b", r"\btantraraja\b", r"\bmahanirvana\b", r"\bkularnava\b", r"\bkaula\b", r"\bshakta\b", r"तन्त्र", r"शाक्त", r"देवी"]),
    ("tantra-agama", "vaishnava", [r"\bvaishnava\b", r"\bvaisnava\b", r"\bpancharatra\b", r"\bvaikhanasa\b", r"\bhayagriva\b", r"\bsatvata\b", r"वैष्णव", r"पाञ्चरात्र"]),
    ("tantra-agama", "kaula", [r"\bkaula\b", r"\bkula\b.*\btantra", r"\bkubjika\b", r"कौल"]),
    ("tantra-agama", None, [r"\bagama\b", r"\bagamas\b", r"\btantra\b", r"\btantric\b", r"\btantrism\b", r"तन्त्र"]),
    ("stotra", None, [r"\bstotra\b", r"\bstotras\b", r"\bstuti\b", r"\bsahasranama\b", r"\bsahasranam\b", r"\bashottara\b", r"\bshataka\b", r"\bchalisa\b", r"\baarti\b", r"\barati\b", r"\bbhajan\b", r"\bbhajans\b", r"\bkirtan\b", r"\bnamavali\b", r"\bpancharatna\b", r"\bsuprabhatam\b", r"\bharati\b", r"स्तोत्र", r"सहस्रनाम", r"अष्टोत्तर"]),
    ("kavya", None, [r"\bkavya\b", r"\bkavyam\b", r"\bnataka\b", r"\bnatakam\b", r"\bmahakavya\b", r"\bkalidasa\b", r"\braghuvamsha\b", r"\bkumarasambhava\b", r"\bmeghaduta\b", r"\bshakuntala\b", r"\babhijnana\b", r"\bbharavi\b", r"\bmagha\b", r"\bshishupalavadha\b", r"\bnaishadha\b", r"\bbhattikavya\b", r"\bkavya\b", r"काव्य", r"नाटक"]),
    ("bhashya", None, [r"\bbhashya\b", r"\bbhasya\b", r"\btika\b", r"\bteeka\b", r"\bvartika\b", r"\bvarttika\b", r"\bvyakhya\b", r"\bvyakhyana\b", r"\bcommentary\b", r"\bcommentaries\b", r"\bcommentator\b", r"\bwith commentary\b", r"\bsubcommentary\b", r"\bvivarana\b", r"\bdipika\b", r"\bprakasha\b", r"\bmanjari\b", r"\bchandrika\b", r"\bkaumudi\b", r"भाष्य", r"टीका", r"व्याख्या", r"वार्तिक"]),
    ("bhakti", None, [r"\bbhakti\b", r"\bdevotional\b", r"\bramcharitmanas\b", r"\bramcharit \b", r"\btulsidas\b", r"\bsurdas\b", r"\bmirabai\b", r"\bmeera\b", r"\bnamdev\b", r"\btukaram\b", r"\bjnaneshwar\b", r"\bchaitanya\b", r"\bbasavanna\b", r"\bakka mahadevi\b", r"\balvars?\b", r"\bnayanars?\b", r"\bharidas\b", r"\bkabir\b", r"\braidas\b", r"\bbhajan\b", r"\bkirtan\b", r"भक्ति", r"रामचरितमानस"]),
    ("modern-study", None, [r"\bmodern\b.*\bhindu", r"\bhinduism\b.*\bmodern\b", r"\bhistory of hinduism\b", r"\bintroduction to hinduism\b", r"\bencyclopedia of hinduism\b", r"\bhindutva\b", r"\bvedic studies\b", r"\bindology\b", r"\boriental\b.*\bvedic\b"]),
]

# Relevance keywords for deciding whether an IA item belongs to the Hindu/Vedic catalog
# (works are created for relevant items; the rest stay catalogued as unclassified editions).
HINDU_KEYWORDS = [
    "veda", "vedas", "vedic", "vedanta", "vedang", "upanishad", "upanisad", "purana", "puranas",
    "ramayan", "mahabharat", "harivamsh", "harivams", "gita", "geeta", "bhagavad", "bhagavata",
    "sanskrit", "samskrit", "sanskriti", "hindu", "hinduism", "hindoo", "sanatan", "sanatana",
    "dharma", "dharmashastra", "dharmasastra", "smriti", "smrti", "shastra", "shastras", "sastra",
    "tantra", "tantras", "tantric", "agama", "agamas", "shaiva", "saiva", "shaivism", "saivism",
    "vaishnav", "vaisnav", "vaishnavism", "vishnu", "shiva", "siva", "brahma", "brahman", "brahmin",
    "brahmana", "brahmanas", "aranyaka", "samhita", "rigveda", "yajurveda", "samaveda", "atharvaveda",
    "stotra", "stotras", "stuti", "sahasranama", "sahasranam", "ashtottara", "astottara", "namavali",
    "bhashya", "bhasya", "tika", "teeka", "vartika", "vyakhya", "commentary", "dipika", "prakasha",
    "nyaya", "vaisheshika", "vaisesika", "samkhya", "sankhya", "mimamsa", "yoga", "yogasutra", "yoga sutra",
    "patanjali", "panini", "vyakarana", "nirukta", "jyotisha", "jyotish", "shiksha", "kalpa", "kalpasutra",
    "grihya", "grihyasutra", "shrauta", "srauta", "dharmasutra", "manusmriti", "manu smriti", "yajnavalkya",
    "kavya", "kavyam", "nataka", "natakam", "mahakavya", "kalidasa", "raghuvamsha", "kumarasambhava",
    "meghaduta", "shakuntala", "abhijnana", "bharavi", "magha", "shishupalavadha", "naishadha",
    "bhakti", "bhajan", "bhajans", "kirtan", "kirtana", "ramcharitmanas", "ramcharit", "tulsidas", "surdas",
    "mirabai", "namdev", "tukaram", "jnaneshwar", "chaitanya", "kabir", "ravidas", "alvar", "nayanar",
    "krishna", "rama", "ganesha", "ganapati", "hanuman", "durga", "kali", "lakshmi", "laxmi", "saraswati",
    "sarasvati", "parvati", "radha", "sita", "indus", "indus valley", "harappa", "mohenjo", "aryan", "arya",
    "rishi", "rishis", "muni", "sadhu", "sanyasi", "sannyasi", "yogi", "yogis", "guru", "gurus", "ashram",
    "ashrama", "temple", "temples", "mandir", "mandira", "tirtha", "tirthas", "kashi", "varanasi", "banaras",
    "ayodhya", "mathura", "vrindavan", "vindavan", "dwaraka", "dwarka", "jagannath", "tirupati", "madurai",
    "kanchipuram", "sringeri", "shankaracharya", "sankaracharya", "madhvacharya", "madhva", "ramanuja",
    "ramanand", "nimbarka", "vallabha", "chaitanya", "basava", "basavanna", "lingayat", "virashaiva",
    "vrat", "vrata", "vrath", "puja", "pujas", "pooja", "yajna", "yajnas", "yaga", "homa", "havan", "havan",
    "samskara", "samskaras", "sanskara", "shraddha", "sraddha", "pinda", "tarpana", "sandhya", "sandhyavandana",
    "gayatri", "mantra", "mantras", "japa", "stotram", "shloka", "sloka", "shlokas", "slokas", "sukta", "suktam",
    "suktam", "ashtakam", "astakam", "kavach", "kavacha", "kavacham", "stotram", "namas", "namah", "om",
    "om namah", "shanti", "mantra", "mudra", "yantra", "yantras", "chakra", "chakras", "kundalini", "nadi",
    "vedic", "puranic", "upanishadic", "smarta", "smartism", "shrauta", "grihastha", "sannyasa", "vanaprastha",
    "brahmacharya", "grihastha", "moksha", "mukti", "karma", "karmas", "dharm", "adharma", "samsara", "maya",
    "atman", "atma", "brahman", "paramatman", "ishvara", "isvara", "bhagavan", "bhagwan", "deva", "devas",
    "devi", "devis", "asura", "asuras", "rakshasa", "rakshasas", "naga", "nagas", "gandharva", "apsara",
    "pitr", "pitrs", "pitri", "devaloka", "svarga", "naraka", "kailash", "kailasa", "meru", "ganga", "ganges",
    "yamuna", "sarasvati", "saraswati", "godavari", "narmada", "kaveri", "cauvery", "krishna river", "himalaya",
    "himalayas", "sindhu", "prayag", "haridwar", "hardwar", "rishikesh", "badrinath", "kedarnath", "amarnath",
    "somnath", "puri", "konark", "khajuraho", "ajanta", "ellora", "elephanta", "mahabalipuram",
    "sanskrit literature", "hindu literature", "hindu philosophy", "indian philosophy", "hindu religion",
    "hindu scriptures", "hindu mythology", "hindu epics", "hindu law", "hindu customs", "hindu rites",
    "hindu rituals", "hindu festivals", "hindu calendar", "panchang", "panchanga", "tithi", "nakshatra",
    "rashi", "rasi", "horoscope", "kundali", "janam", "muhurta", "muhurt", "shanti", "parihar", "graha",
    "navagraha", "surya", "chandra", "mangal", "budh", "brihaspati", "shukra", "shani", "rahu", "ketu",
    "devanagari", "devanagri", "iast", "transliteration", "translation", "commentary", "bhashya",
]
HINDU_KEYWORDS_SA = [
    "वेद", "उपनिषद", "पुराण", "रामायण", "महाभारत", "गीता", "भगवद्गीता", "संस्कृत", "हिन्दू", "हिंदू",
    "धर्म", "शास्त्र", "तन्त्र", "तंत्र", "आगम", "स्तोत्र", "स्तुति", "सहस्रनाम", "भाष्य", "टीका",
    "न्याय", "सांख्य", "मीमांसा", "योग", "व्याकरण", "ज्योतिष", "गृह्य", "श्रौत", "स्मृति", "मनुस्मृति",
    "काव्य", "नाटक", "भक्ति", "भजन", "कीर्तन", "रामचरितमानस", "कृष्ण", "राम", "गणेश", "गणपति", "हनुमान",
    "दुर्गा", "काली", "लक्ष्मी", "सरस्वती", "पार्वती", "राधा", "सीता", "ऋषि", "मुनि", "गुरु", "मन्दिर",
    "मंदिर", "तीर्थ", "काशी", "वाराणसी", "अयोध्या", "मथुरा", "वृन्दावन", "द्वारका", "जगन्नाथ", "तिरुपति",
    "पूजा", "यज्ञ", "यजन", "होम", "हवन", "संस्कार", "श्राद्ध", "सन्ध्या", "संध्या", "गायत्री", "मन्त्र", "मंत्र",
    "जप", "श्लोक", "सूक्त", "अष्टकम", "कवच", "शान्ति", "यंत्र", "चक्र", "कुण्डलिनी", "मोक्ष", "मुक्ति",
    "कर्म", "संसार", "माया", "आत्मन्", "आत्मा", "ब्रह्मन्", "ब्रह्म", "ईश्वर", "भगवान", "देव", "देवी",
    "असुर", "राक्षस", "नाग", "गन्धर्व", "अप्सरा", "पितृ", "स्वर्ग", "नरक", "कैलाश", "मेरु", "गङ्गा", "गंगा",
    "यमुना", "गोदावरी", "नर्मदा", "कावेरी", "हिमालय", "सिन्धु", "प्रयाग", "हरिद्वार", "ऋषिकेश", "बद्रीनाथ",
    "केदारनाथ", "सोमनाथ", "पुरी", "कोणार्क", "खजुराहो", "अजन्ता", "एलोरा", "महाबलिपुरम", "देवनागरी",
]
