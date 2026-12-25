"""Folding, gazetteer matching and person-name validation for lineage extraction.

All title matching runs on a length-preserving folded copy of the original
string (diacritics folded to ASCII, lowercased, punctuation -> spaces except
apostrophe, comma, semicolon, colon and ampersand), so regex spans map 1:1
back to the original title and every edge carries the exact evidence quote.
"""
from __future__ import annotations

import re
import unicodedata

from gazetteers import PERSON_GAZETTEER, WORK_GAZETTEER

_FOLD = {
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ḹ": "l",
    "ṅ": "n", "ñ": "n", "ṭ": "t", "ḍ": "d", "ṇ": "n", "ś": "s", "ṣ": "s",
    "ṃ": "m", "ṁ": "m", "ḥ": "h",
    "Ā": "a", "Ī": "i", "Ū": "u", "Ṛ": "r", "Ṝ": "r", "Ḷ": "l", "Ṅ": "n",
    "Ñ": "n", "Ṭ": "t", "Ḍ": "d", "Ṇ": "n", "Ś": "s", "Ṣ": "s", "Ṃ": "m",
    "Ṁ": "m", "Ḥ": "h",
    "’": "'", "‘": "'", "`": "'", "´": "'",
    "–": " ", "—": " ", "‐": " ", "‑": " ", "‒": " ", "―": " ",
}


_ASCII_TABLE = {}
for _i in range(128):
    _c = chr(_i)
    if _c in "'&,;:":
        _ASCII_TABLE[_i] = _c
    elif "A" <= _c <= "Z":
        _ASCII_TABLE[_i] = _c.lower()
    elif ("a" <= _c <= "z") or ("0" <= _c <= "9"):
        _ASCII_TABLE[_i] = _c
    else:
        _ASCII_TABLE[_i] = " "


def fold(s: str) -> str:
    """Length-preserving fold: diacritics -> ASCII, lowercase, punctuation -> space.

    Input should be NFC-normalized by the caller (extract_title does this) so that
    combining marks do not shift spans.
    """
    if not s:
        return ""
    if s.isascii():
        return s.translate(_ASCII_TABLE)
    out = []
    buf = []
    for ch in s:
        if ch.isascii():
            buf.append(ch)
            continue
        if buf:
            out.append("".join(buf).translate(_ASCII_TABLE))
            buf = []
        if ch in _FOLD:
            out.append(_FOLD[ch])
            continue
        if "\u0900" <= ch <= "\u097f":
            out.append(ch)
            continue
        base = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        if len(base) == 1 and "a" <= base.lower() <= "z":
            out.append(base.lower())
            continue
        out.append(" ")
    if buf:
        out.append("".join(buf).translate(_ASCII_TABLE))
    return "".join(out)


_SLUG_MAP = str.maketrans({
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l", "ṅ": "n",
    "ñ": "n", "ṭ": "t", "ḍ": "d", "ṇ": "n", "ś": "s", "ṣ": "s", "ṃ": "m",
    "ṁ": "m", "ḥ": "h", "Ā": "a", "Ī": "i", "Ū": "u", "Ṛ": "r", "Ṝ": "r",
    "Ḷ": "l", "Ṅ": "n", "Ñ": "n", "Ṭ": "t", "Ḍ": "d", "Ṇ": "n", "Ś": "s",
    "Ṣ": "s", "Ṃ": "m", "Ṁ": "m", "Ḥ": "h",
})


def slugify(s: str, maxlen: int = 90) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.translate(_SLUG_MAP).lower()
    s = re.sub(r"[^a-z0-9\u0900-\u097f]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:maxlen].strip("-") or "unknown"


def _alias_key(s: str) -> str:
    return slugify(fold(s))


PERSON_ALIASES: dict[str, str] = {}
for _k, _v in PERSON_GAZETTEER.items():
    PERSON_ALIASES[_alias_key(_k)] = _k
    PERSON_ALIASES[_alias_key(_v["display"])] = _k
    for _a in _v["aliases"]:
        PERSON_ALIASES[_alias_key(_a)] = _k


def _alias_regex(alias_folded: str) -> str:
    toks = alias_folded.split()
    return r"\s+".join(re.escape(t) for t in toks)


_WORK_EXACT: dict[str, tuple[str, int, str]] = {}
_WORK_STRONG_RE: re.Pattern | None = None
_WORK_WEAK_ENTRIES: list[tuple] = []
_WORK_WEAK_INDEX: dict[str, list[int]] = {}
_WORK_WEAK_DEV: list[int] = []


def _build_work_matchers() -> None:
    global _WORK_STRONG_RE
    strong_pats: list[tuple[int, str, str]] = []
    for key, entry in WORK_GAZETTEER.items():
        for kind in ("strong", "weak"):
            for a in entry.get(kind, []):
                af = re.sub(r"\s+", " ", fold(a)).strip()
                if not af:
                    continue
                pat = _alias_regex(af)
                is_dev = any("\u0900" <= ch <= "\u097f" for ch in af)
                _WORK_EXACT.setdefault(af, (key, len(af), kind))
                if kind == "strong":
                    if is_dev:
                        strong_pats.append((len(af), pat, af))
                    else:
                        strong_pats.append((len(af), pat + r"(?![a-z0-9])", af))
                else:
                    rx = re.compile(pat) if is_dev else re.compile(r"(?<![a-z0-9])" + pat + r"(?![a-z0-9])")
                    idx = len(_WORK_WEAK_ENTRIES)
                    _WORK_WEAK_ENTRIES.append((rx, key, len(af)))
                    if is_dev:
                        _WORK_WEAK_DEV.append(idx)
                    else:
                        _WORK_WEAK_INDEX.setdefault(af.split()[0], []).append(idx)
    strong_pats.sort(key=lambda x: -x[0])
    _WORK_STRONG_RE = re.compile("|".join(p for _alen, p, _af in strong_pats))


_build_work_matchers()

_LEAD_ARTICLES = re.compile(
    r"^(?:(?:the|a|an|sri|shri|srimat|srimad|sri\s+sri|the\s+sri|the\s+srimad|on\s+the|on)\s+)+"
)
_WEAK_FOLLOW = re.compile(
    r"^(?:\s|$|,|;|:|with|translated|translation|edited|editor|commentary|commentaries|bhashya|bhasya|"
    r"tika|teeka|tippani|vyakhya|vartika|dipika|vritti|panjika|manjari|prakasha|prabha|kaumudi|"
    r"chandrika|sahit|sahita|satik|savyakhya|sametani|sameta|part|pt|vol|volume|book|kanda|skandha|"
    r"parva|sarga|adhyaya|by|of|on|in|and|or|ke|ka|ki|krit|krta|virachita|rachita|sampadak|anuvad|"
    r"bhashantar|sanskrit|hindi|english|text|mula|mool)\b"
)


def _match_one(t: str, offset: int) -> tuple[str, str, int, int] | None:
    if not t:
        return None
    ex = _WORK_EXACT.get(t)
    if ex:
        key = ex[0]
        return key, WORK_GAZETTEER[key]["display"], offset, offset + len(t)
    pos = 0
    while True:
        m = _WORK_STRONG_RE.search(t, pos)
        if not m:
            break
        s, e = m.start(), m.end()
        g = m.group(0)
        if any("\u0900" <= ch <= "\u097f" for ch in g):
            key = _WORK_EXACT[g][0]
            return key, WORK_GAZETTEER[key]["display"], offset + s, offset + e
        before = t[s - 1] if s > 0 else ""
        if not (before and before.isascii() and before.isalnum()):
            key = _WORK_EXACT[g][0]
            return key, WORK_GAZETTEER[key]["display"], offset + s, offset + e
        pos = s + 1
    cand = set(_WORK_WEAK_DEV)
    first = t.split()[0] if t.split() else ""
    lst = _WORK_WEAK_INDEX.get(first)
    if lst:
        cand.update(lst)
    for idx in cand:
        rx, key, _alen = _WORK_WEAK_ENTRIES[idx]
        m = rx.match(t)
        if m:
            rest = t[m.end():]
            if _WEAK_FOLLOW.match(rest):
                return key, WORK_GAZETTEER[key]["display"], offset + m.start(), offset + m.end()
    return None


def match_work(text_folded: str) -> tuple[str, str, int, int] | None:
    """Find a known work in folded text. Returns (key, display, start, end) or None."""
    if not text_folded:
        return None
    t = re.sub(r"\s+", " ", text_folded).strip()
    lead = len(text_folded) - len(text_folded.lstrip())
    t2 = _LEAD_ARTICLES.sub("", t).strip()
    offset2 = lead + (len(t) - len(t2))
    r = _match_one(t, lead)
    if r:
        return r
    if t2 != t:
        return _match_one(t2, offset2)
    return None


HONORIFIC_PREFIX = re.compile(
    r"^(?:his\s+divine\s+grace|his\s+holiness|her\s+holiness|his\s+excellency|her\s+excellency|"
    r"his\s+majesty|her\s+majesty|the\s+late|the\s+revered|the\s+great|the\s+famous|the\s+celebrated|"
    r"the\s+learned|the\s+saintly|the\s+illustrious|the\s+venerable|the\s+renowned|the\s+noted|"
    r"the\s+eminent|the\s+distinguished|the\s+well\s+known|the\s+world\s+renowned|revered|saint|sant|"
    r"maharshi|maharsi|mahatma|lokmanya|lokamanya|pujya|paramahamsa|paramahansa|bhagavan|bhagwan|"
    r"sri\s+sri|sri\s+srimad|sri|shri|srimat|srimad|swamiji|swamini|swami|adi|jagadguru|"
    r"mahamahopadhyaya|mahamahopadhyay|pandit|pt|dr|prof|mr|mrs|ms|father|rev|reverend|sir|madam|"
    r"acharya|upadhyaya|vedantacharya|vidyavachaspati|mahodaya|honble|honorable|rishi|muni|vidwan|"
    r"vidushi|pandita|yogi|yogin|sadhu|sanyasi|sannyasi)\.?\s+"
)

PERSON_CUT = {
    "on", "upon", "by", "of", "and", "or", "with", "translated", "translation", "edited", "editor",
    "editors", "commentary", "commentaries", "bhashya", "bhasya", "tika", "teeka", "tippani",
    "vyakhya", "vartika", "dipika", "vritti", "panjika", "manjari", "prakasha", "prabha", "kaumudi",
    "chandrika", "viveka", "ratnavali", "kusumanjali", "vol", "volume", "part", "pt", "no", "number",
    "sanskrit", "hindi", "english", "bengali", "marathi", "gujarati", "tamil", "telugu", "kannada",
    "malayalam", "urdu", "text", "texts", "published", "printed", "reprinted", "for", "in", "to",
    "from", "at", "a", "an", "the", "being", "including", "containing", "introduction", "foreword",
    "preface", "notes", "index", "appendix", "series", "book", "books", "sahit", "sahita", "sametani",
    "sameta", "satik", "savyakhya", "anuvad", "bhashantar", "sampadak", "ke", "saath", "द्वारा",
    "सहित", "की", "का", "के", "में", "से", "और", "पर", "इत्यादि", "आदि",
    # work / genre words that end a person span
    "gita", "geeta", "veda", "vedas", "purana", "puranas", "puranam", "upanishad", "upanishads",
    "ramayana", "ramayan", "mahabharata", "mahabharat", "sutra", "sutras", "samhita", "sanhita",
    "stotra", "stotram", "stotras", "sahasranama", "sahasranamam", "smriti", "smrti", "tantra",
    "shastra", "shastras", "sastra", "shatakam", "satakam", "shataka", "sataka", "kavya",
    "nataka", "natakam", "ashtakam", "astakam", "kavacham", "kavach", "namavali", "chalisa",
    "suktam", "sukta", "karika", "karikas", "brahmana", "aranyaka", "kanda", "parva", "skandha",
    "sarga", "adhyaya", "chapter", "chapters", "canto", "cantos", "section", "sections",
    "granth", "grantha", "kosha", "kosh", "mahatmya", "rahasya", "siddhanta", "tattva",
    "bodhini", "subodhini", "deepika", "vichar", "sagar", "shloka", "shlokas", "sloka", "slokas",
    "mantra", "mantras", "verse", "verses", "stanza", "stanzas", "meaning", "meanings",
    # publishers / institutions / places that trail a person span
    "press", "publishers", "publisher", "depot", "company", "society", "sabha", "samiti", "trust",
    "mission", "math", "mutt", "ashram", "ashrama", "university", "college", "institute", "school",
    "department", "government", "ministry", "board", "committee", "council", "academy",
    "association", "church", "order", "publication", "publications", "edition", "editions",
    "reprint", "reprints", "sampurnanand", "vidyapeeth", "vidyapith", "sansthan", "sanstan",
    "pith", "peeth", "mandir", "temple", "gorakhpur", "ajmer", "jabalpur", "badami", "aligarh",
    "pardi", "ayodhya", "mathura", "vrindavan", "brindavan", "haridwar", "hardwar", "rishikesh",
    "dehradun", "patna", "bhopal", "indore", "nagpur", "hyderabad", "bangalore", "bengaluru",
    "mysore", "mysuru", "kochi", "cochin", "madurai", "kanchipuram", "sringeri", "shringeri",
    "dwarka", "dwaraka", "badrinath", "puri", "tirupati", "kashi", "kasi", "benares", "gaya",
    "surat", "ahmedabad", "baroda", "vadodara", "lucknow", "kanpur", "meerut", "agra", "gwalior",
    "udaipur", "jodhpur", "bikaner", "kota", "rewa", "satna", "chitrakoot", "nadiad", "rajkot",
    "pahlavi", "persian", "arabic", "latin", "greek", "tibetan", "chinese", "japanese", "german",
    "french", "italian", "spanish", "portuguese", "dutch", "russian", "turkish", "pali", "prakrit",
    "apabhramsa", "punjabi", "odia", "oriya", "assamese", "maithili", "bhojpuri", "rajasthani",
    # role / process words
    "chiefly", "mainly", "especially", "partly", "originally", "literally", "together", "along",
    "posted", "input", "members", "project", "projects", "foundation", "thailand", "digital",
    "buddhist", "canon", "conversion", "tei", "taught", "composed", "written", "authored",
    "penned", "based", "retold", "rendered", "abridged", "adapted", "annotated", "explained",
    "expounded", "elucidated", "interpreted", "presented", "introduced", "discussed", "described",
    "studied", "critically", "carefully", "newly", "thoroughly", "expanded", "selected",
    "collected", "arranged", "prepared", "illustrated", "drawn", "designed", "engraved",
    "lithographed", "issued", "sponsored", "financed", "assisted", "only", "epigraphia",
    "indica", "sukthankar", "empire", "ulrike", "stark", "webmaster", "admin", "internet",
    "archive", "online", "website", "site", "blog", "email", "mail", "gmail", "yahoo", "satyam",
    "rediff", "hotmail", "outlook", "http", "https", "www", "com", "org", "net", "html", "htm",
    "pdf", "php", "asp", "jsp", "cgi", "shtml", "index", "download", "downloads", "link", "links",
    "url", "ftp", "details", "view", "show", "file", "files", "doc", "docs", "document",
    "documents", "ebook", "ebooks", "read", "free", "full", "epub", "mobi", "djvu", "txt", "zip",
    "rar", "iso", "exe", "docx", "xls", "xlsx", "ppt", "pptx", "csv", "json", "xml", "yaml", "yml",
    "rst", "tex", "css", "png", "jpg", "jpeg", "gif", "svg", "mp3", "mp4", "avi", "mov", "wav",
    "flv", "mkv", "wmv", "webm", "ogg", "opus", "flac", "aac", "m4a", "3gp", "amr", "wma", "asx",
    "asf", "wm", "wpl", "wax", "wvx", "wmx",
    "ed", "eds", "tr", "trs", "comp", "comps", "trans", "transl", "rev", "reviser", "revisers",
    "edit", "edt", "bori", "shodh", "cologne", "colleagues", "colleague", "stuthi", "sthuthi",
    "called", "alias", "otherwise", "versus", "vs", "evam", "eva",
}

PERSON_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "on", "upon", "by", "with", "in", "to", "from", "for", "at",
    "as", "is", "are", "was", "were", "being", "this", "that", "these", "those", "his", "her",
    "their", "its", "our", "your", "my", "various", "several", "many", "different", "some", "all",
    "other", "others", "oriental", "scholars", "scholar", "editors", "editor", "translators",
    "translator", "authors", "author", "commentators", "commentator", "compiler", "compilers",
    "anonymous", "unknown", "text", "texts", "sanskrit", "hindi", "english", "bengali", "marathi",
    "gujarati", "tamil", "telugu", "kannada", "malayalam", "urdu", "pali", "prakrit", "original",
    "translation", "translated", "commentary", "commentaries", "bhashya", "bhasya", "tika", "teeka",
    "tippani", "vyakhya", "vartika", "dipika", "vritti", "panjika", "manjari", "prakasha", "prabha",
    "kaumudi", "chandrika", "viveka", "ratnavali", "kusumanjali", "anuvad", "bhashantar", "edition",
    "revised", "enlarged", "corrected", "improved", "updated", "edited", "compiled", "published",
    "printed", "reprinted", "introduction", "foreword", "preface", "notes", "index", "appendix",
    "volume", "vol", "part", "pt", "book", "books", "no", "number", "chapter", "section", "series",
    "press", "publishers", "publisher", "depot", "company", "society", "sabha", "samiti", "trust",
    "mission", "math", "mutt", "ashram", "ashrama", "university", "college", "institute", "school",
    "department", "government", "ministry", "board", "committee", "council", "academy", "association",
    "church", "order", "way", "means", "virtue", "reason", "hand", "heart", "mind", "name", "behalf",
    "courtesy", "permission", "authority", "arrangement", "kind", "request", "direction", "guidance",
    "inspiration", "grace", "blessings", "command", "majesty", "majesty's", "excellency", "highness",
    "lordship", "holiness", "reverend", "sri", "shri", "swami", "swamiji", "adi", "jagadguru",
    "pandit", "dr", "prof", "mr", "mrs", "ms", "father", "rev", "sir", "madam", "acharya", "ji",
    "maharaj", "mahodaya", "honble", "honorable", "saint", "sant", "maharshi", "mahatma", "lokmanya",
    "lokamanya", "pujya", "paramahamsa", "paramahansa", "bhagavan", "bhagwan", "srimat", "srimad",
    "rishi", "muni", "vidwan", "vidushi", "pandita", "yogi", "yogin", "sadhu", "sanyasi", "sannyasi",
    "mataji", "mother", "amma", "baba", "babaji", "thakur", "thakura", "sai", "sathya", "satya",
    "divine", "late", "revered", "great", "famous", "celebrated", "learned", "saintly", "illustrious",
    "venerable", "renowned", "noted", "eminent", "distinguished", "well", "known", "world", "holy",
    "sacred", "ancient", "modern", "new", "old", "complete", "full", "critical", "exhaustive",
    "elaborate", "brief", "short", "detailed", "simple", "easy", "latest", "special", "authentic",
    "standard", "classical", "word", "literal", "free", "running", "only", "also", "etc", "vide",
    "see", "cf", "ibid", "op", "cit", "loc", "page", "pages", "pp", "rs", "price", "delhi", "mumbai",
    "bombay", "calcutta", "kolkata", "madras", "chennai", "varanasi", "banaras", "prayag", "allahabad",
    "lucknow", "jaipur", "pune", "poona", "london", "oxford", "cambridge", "york", "leipzig", "paris",
    "berlin", "wiesbaden", "india", "indian", "bharat", "bharatiya", "hind", "hindu", "hinduism",
    "vedic", "sanskriti", "granth", "grantha", "pustak", "pustakam", "with", "note", "comment",
    "national", "international", "central", "state", "govt", "research", "vidyalaya",
    "vishwavidyalaya", "mahavidyalaya", "pathshala", "gurukul", "sansthan", "sanstan", "parishad",
    "mandal", "sangh", "bureau", "directorate", "division", "branch", "centre", "center",
    "foundation", "fund", "endowment", "scholarship", "fellowship", "prize", "award", "medal",
    "honour", "honor", "degree", "doctor", "phd", "dphil", "thesis", "dissertation", "article",
    "bishops", "bishop", "clergy", "church", "anglican", "divines", "sons", "son", "daughters",
    "daughter", "wife", "wives", "husband", "brother", "brothers", "sister", "sisters", "friends",
    "friend", "disciples", "disciple", "followers", "follower", "students", "student", "pupils",
    "pupil", "admirers", "devotees", "worshippers", "readers", "reader", "public", "people", "men",
    "women", "others", "fathers", "saints", "sages", "rishis", "munis", "acharyas", "pandits",
    "scholars", "professors", "teachers", "masters", "gurus", "poets", "kings", "princes",
    "emperors", "rajas", "maharajas", "nawabs", "sultans", "queen", "king", "emperor", "prince",
    "princess", "lord", "lady", "hon", "honourable", "traditional", "attribution", "attributed",
    "unattributed", "anonymous", "unknown", "various", "several", "many", "some", "all", "both",
    "few", "certain", "other", "others", "one", "ones", "none", "nobody", "nothing", "everyone",
    "everybody", "someone", "somebody", "anyone", "anybody", "compiler", "compilers", "publisher",
    "publishers", "printer", "printers", "bookseller", "booksellers", "writer", "writers", "poet",
    "scholar", "professor", "teacher", "master", "guru", "saint", "sage", "rishi", "muni",
    "acharya", "pandit", "swami", "swamis", "mahatma", "mahatmas", "yogi", "yogis", "sadhu",
    "sadhus", "sanyasi", "sanyasis", "devotee", "bhakta", "bhaktas", "queens", "princes",
    "princesses", "empress", "rajas", "maharaja", "maharajas", "nawab", "nawabs", "sultan",
    "sultans", "begum", "begums", "rani", "ranis", "lords", "ladies", "mister", "mistress", "miss",
    "right", "left", "present", "former", "then", "now", "here", "there", "where", "when", "while",
    "during", "after", "before", "since", "until", "till", "into", "onto", "over", "under", "above",
    "below", "between", "among", "amongst", "through", "throughout", "within", "without", "against",
    "towards", "toward", "across", "along", "around", "about", "besides", "beyond", "despite",
    "except", "inside", "outside", "regarding", "concerning", "respecting", "touching", "excluding",
    "following", "preceding", "according", "owing", "due", "thanks", "because", "although",
    "though", "unless", "whether", "either", "neither", "nor", "but", "yet", "still", "also", "too",
    "very", "much", "more", "most", "less", "least", "little", "fewer", "fewest", "any", "no",
    "nowhere", "never", "always", "often", "sometimes", "usually", "generally", "commonly",
    "rarely", "seldom", "once", "twice", "thrice", "again", "further", "furthermore", "moreover",
    "however", "therefore", "thus", "hence", "thence", "consequently", "accordingly", "otherwise",
    "instead", "meanwhile", "nevertheless", "nonetheless", "notwithstanding", "whereas", "whereby",
    "wherein", "whereupon", "wherever", "whenever", "whichever", "whoever", "whatever", "whomever",
    "why", "how", "what", "which", "who", "whom", "whose", "it", "its", "he", "him", "she", "hers",
    "they", "them", "theirs", "we", "us", "ours", "you", "yours", "i", "me", "mine", "oneself",
    "myself", "yourself", "himself", "herself", "itself", "ourselves", "yourselves", "themselves",
    "each", "every", "enough", "plenty", "lot", "lots", "deal", "amount", "amounts", "quantity",
    "quantities", "portion", "portions", "piece", "pieces", "bit", "bits", "divisions", "vols",
    "pts", "nos", "not", "available", "none", "nil", "null", "na", "n a", "jr", "sr", "ii", "iii",
    "iv", "vi", "vii", "viii", "ix", "xi", "xii", "ed", "tr", "comp", "eds", "trs", "comps",
    "joint", "assistant", "associate", "general", "chief", "managing", "honorary", "series",
    "chiefly", "mainly", "especially", "partly", "originally", "literally", "together", "along",
    "posted", "input", "members", "project", "projects", "foundation", "thailand", "digital",
    "buddhist", "canon", "conversion", "tei", "taught", "composed", "written", "authored",
    "penned", "based", "retold", "rendered", "abridged", "adapted", "annotated", "explained",
    "expounded", "elucidated", "interpreted", "presented", "introduced", "discussed", "described",
    "studied", "critically", "carefully", "newly", "thoroughly", "expanded", "selected",
    "collected", "arranged", "prepared", "illustrated", "drawn", "designed", "engraved",
    "lithographed", "issued", "sponsored", "financed", "assisted", "epigraphia", "indica",
    "sukthankar", "empire", "ulrike", "stark", "webmaster", "admin", "internet", "archive",
    "online", "website", "site", "blog", "email", "mail", "gmail", "yahoo", "satyam", "rediff",
    "hotmail", "outlook", "http", "https", "www", "com", "org", "net", "html", "htm", "pdf",
    "php", "asp", "jsp", "cgi", "shtml", "download", "downloads", "link", "links", "url", "ftp",
    "details", "view", "show", "file", "files", "doc", "docs", "document", "documents", "ebook",
    "ebooks", "read", "epub", "mobi", "djvu", "txt", "zip", "rar", "iso", "exe", "docx", "xls",
    "xlsx", "ppt", "pptx", "csv", "json", "xml", "yaml", "yml", "rst", "tex", "css", "png", "jpg",
    "jpeg", "gif", "svg", "mp3", "mp4", "avi", "mov", "wav", "flv", "mkv", "wmv", "webm", "ogg",
    "opus", "flac", "aac", "m4a", "3gp", "amr", "wma", "asx", "asf", "wm", "wpl", "wax", "wvx",
    "wmx", "gorakhpur", "ajmer", "jabalpur", "badami", "aligarh", "pardi", "ayodhya", "mathura",
    "vrindavan", "brindavan", "haridwar", "hardwar", "rishikesh", "dehradun", "patna", "bhopal",
    "indore", "nagpur", "hyderabad", "bangalore", "bengaluru", "mysore", "mysuru", "kochi",
    "cochin", "madurai", "kanchipuram", "sringeri", "shringeri", "dwarka", "dwaraka", "badrinath",
    "puri", "tirupati", "kashi", "kasi", "benares", "gaya", "surat", "ahmedabad", "baroda",
    "vadodara", "kanpur", "meerut", "agra", "gwalior", "udaipur", "jodhpur", "bikaner", "kota",
    "rewa", "satna", "chitrakoot", "nadiad", "rajkot", "pahlavi", "persian", "arabic", "latin",
    "greek", "tibetan", "chinese", "japanese", "german", "french", "italian", "spanish",
    "portuguese", "dutch", "russian", "turkish", "pali", "prakrit", "apabhramsa", "punjabi",
    "odia", "oriya", "assamese", "maithili", "bhojpuri", "rajasthani", "n.n", "n.n.", "nn",
    "n/a", "tba", "tbd", "sukthankar", "epigraphia", "indica", "empire", "ulrike", "stark",
    "dhammakaya", "sansknet", "tripitaka", "lanka", "thailand", "sri lanka", "digital", "input",
    "अज्ञातः", "अज्ञात", "अज्ञातम्", "अज्ञाता",
    "trans", "transl", "edt", "edit", "bori", "shodh", "cologne", "colleagues", "colleague",
    "officer", "gentleman", "lady", "ladies", "gentlemen", "member", "members", "native",
    "natives", "missionary", "missionaries", "chaplain", "clergyman", "clergymen", "priest",
    "priests", "brahmin", "brahmins", "brahman", "brahmans", "graduate", "graduates",
    "undergraduate", "undergraduates", "proprietor", "proprietors", "manager", "managers",
    "secretary", "secretaries", "president", "presidents", "chairman", "chairmen", "director",
    "directors", "superintendent", "superintendents", "collector", "collectors", "commissioner",
    "commissioners", "magistrate", "magistrates", "judge", "judges", "advocate", "advocates",
    "lawyer", "lawyers", "doctor", "doctors", "surgeon", "surgeons", "captain", "captains",
    "colonel", "colonels", "major", "majors", "lieutenant", "lieutenants", "admiral", "admirals",
    "commander", "commanders", "babu", "babus", "sriman", "srimati", "sri", "shri", "srimat",
    "srimad", "mad", "mrs", "miss", "ms", "mr", "dr", "prof", "rev", "hon", "honble", "honorable",
    "honourable", "pandit", "pandits", "vidwan", "vidwans", "acharyas", "swamis",
    "mahamahopadhyaya", "mahamahopadhyay", "mahodaya", "upadhyaya", "upadhyay",
    "comments", "remark", "remarks", "opinion", "views", "desk", "column", "letter", "page", "pages",
    "panel", "team", "office", "staff", "hindi", "हिन्दी", "हिंदी", "अंग्रेजी", "संस्कृत", "अनुवाद",
    "अनुवादक", "अनुवादित", "भाषान्तर", "भाषांतर", "सहित", "सहितम्", "टीका", "भाष्य", "व्याख्या",
    "टिप्पणी", "दीपिका", "गीता", "वेद", "वेदों", "उपनिषद", "उपनिषदों", "पुराण", "पुराणों", "रामायण",
    "महाभारत", "सूत्र", "संहिता", "ब्रह्म", "श्रीमद्", "श्रीमद", "श्री", "की", "का", "के", "में",
    "से", "और", "पर", "द्वारा", "सम्पादक", "संपादक", "संशोधक", "सम्पादित", "संपादित", "कृत", "रचित",
    "विरचित", "लिखित",
}

WORK_WORDS = {
    "veda", "vedas", "vedic", "vedanta", "vedang", "vedanga", "upanishad", "upanishads", "upanisad",
    "purana", "puranas", "puranam", "ramayana", "ramayan", "mahabharata", "mahabharat", "gita",
    "geeta", "bhagavad", "bhagavata", "bhagavatam", "sutra", "sutras", "samhita", "sanhita",
    "brahmana", "aranyaka", "bhashya", "bhasya", "tika", "teeka", "commentary", "commentaries",
    "translation", "stotra", "stotram", "sahasranama", "sahasranamam", "smriti", "smrti", "tantra",
    "nyaya", "mimamsa", "samkhya", "sankhya", "yoga", "shastra", "shastras", "sastra", "kanda",
    "kand", "parva", "parv", "skandha", "skandham", "sarga", "adhyaya", "adhyay", "chapter", "vol",
    "volume", "part", "pt", "book", "text", "granth", "grantha", "kosha", "kosh", "mahakavya",
    "kavya", "nataka", "natakam", "ashtakam", "astakam", "kavacham", "kavach", "namavali", "chalisa",
    "sukta", "suktam", "hymns", "hymn", "songs", "song", "psalms", "psalm", "bible", "gospel",
    "testament", "quran", "koran", "hadith", "torah", "talmud", "zend", "avesta", "dhammapada",
    "tripitaka", "shastram", "prakarana", "prakaranam", "stavana", "stavam", "mahatmya", "mahatmyam",
    "rahasya", "siddhanta", "tattva", "viveka", "vivecana", "vichara", "bodhini", "subodhini",
    "dipika", "deepika", "prabha", "prakasha", "kaumudi", "chandrika", "manjari", "ratnavali",
    "kusumanjali", "vritti", "tippani", "panjika", "vyakhya", "vartika", "prapathaka", "amsha",
    "amsa", "khand", "khanda", "canto", "section", "sutram", "karika", "karikas", "sutrani",
    "shlokas", "shloka", "sloka", "slokas", "mantra", "mantras", "stotras", "stuti", "stutis",
    "vandana", "namas", "namah", "puja", "paddhati", "vidhi", "vidhana", "kalpa", "grihya",
    "grihyasutra", "shrauta", "shrautasutra", "dharmashastra", "dharmasutra", "sulba", "shiksha",
    "nirukta", "chandas", "jyotisha", "vyakarana", "ashtadhyayi", "mahabhashya", "vakyapadiya",
    "siddhantakaumudi", "laghusiddhantakaumudi", "amarkosha", "amara", "abhidhana", "dictionary",
    "grammar", "index", "catalogue", "catalog", "journal", "periodical", "magazine", "review",
    "monthly", "quarterly", "weekly", "annual", "proceedings", "transactions", "bulletin", "memoirs",
    "papers", "letters", "poems", "poetry", "drama", "plays", "stories", "tales", "fables", "novel",
    "biography", "travels", "sketches", "sermons", "discourses", "lectures", "essays", "studies",
    "researches", "inquiries", "enquiries", "observations", "remarks", "reflections", "thoughts",
    "sayings", "aphorisms", "notes", "report", "reports", "account", "history", "life", "lives",
    "works", "collected", "selected", "selections", "extracts", "miscellany", "miscellaneous",
    "collection", "anthology", "reader", "primer", "manual", "handbook", "guide", "introduction",
    "outline", "outlines", "summary", "abstract", "synopsis", "digest", "compendium", "encyclopedia",
    "encyclopaedia", "glossary", "vocabulary", "phrase", "phrases", "sentences", "exercises",
    "lessons", "readers", "copy", "manuscript", "manuscripts", "mss", "ms", "palm", "leaf", "palmleaf",
    "paper", "scroll", "inscription", "inscriptions", "copper", "plate", "plates", "grant", "grants",
    "charter", "charters", "edict", "edicts", "decree", "decrees", "proclamation", "proclamations",
    "treaty", "treaties", "sanad", "sanads", "farman", "farmans", "nishan", "nishans", "orders",
    "circular", "circulars", "notification", "notifications", "rules", "regulations", "acts", "act",
    "bill", "bills", "law", "laws", "code", "codes", "statutes", "statute",
    "shatakam", "satakam", "shataka", "sataka", "vichar", "sagar", "sangraha", "stuthi", "sthuthi",
    "brahmasutra", "brahmasutras", "bhagavadgita", "yogasutra", "yogasutras", "vivekachudamani",
    "manusmriti", "ramcharitmanas", "gitasupersite", "vedabase", "gretil", "sanskritdocuments",
    "wikisource", "valmikiramayan", "vedicscriptures", "sacred-texts", "bhagavad-gita-org",
    "granthi", "pradipa", "udyota",
}

NAME_SUFFIXES = {
    "acharya", "acarya", "charya", "swami", "swamiji", "swamini", "shastri", "sastri", "shastry",
    "sastry", "mishra", "misra", "sharma", "sarma", "das", "dasa", "dasi", "devi", "prasad",
    "prasada", "lal", "kumar", "singh", "nath", "bhatt", "bhatta", "tirtha", "saraswati",
    "sarasvati", "bhagavatpada", "vidyabhushana", "vidyabhusana", "dikshita", "diksita", "goswami",
    "gosvami", "pandita", "upadhyaya", "upadhyay", "mahodaya", "joo", "kaul", "razdan", "rao",
    "reddy", "naidu", "iyer", "iyengar", "ayyar", "aiyar", "menon", "nair", "pillai", "kurup",
    "panicker", "thampi", "varma", "verma", "raja", "rani", "bai", "amma", "akka", "appa",
    "thakur", "thakura", "deva", "dev", "dutt", "dutta", "sen", "gupta", "banerjee", "banerji",
    "chatterjee", "chattopadhyay", "mukherjee", "mukhopadhyay", "bose", "basu", "ghosh", "roy",
    "ray", "sarkar", "chakraborty", "chakrabarti", "majumdar", "mazumdar", "bhattacharya",
    "bhattacharjee", "trivedi", "tiwari", "dwivedi", "dvivedi", "dubey", "pandey", "pathak", "jha",
    "choudhary", "chaudhary", "yadav", "agarwal", "agrawal", "goyal", "jain", "shah", "mehta",
    "patel", "desai", "modi", "vyas", "pandya", "joshi", "guru", "maharaj", "shankar", "sankar",
    "ananda", "anand", "nanda", "kishore", "chandra", "chand", "khan", "ali", "hussain", "ahmed",
    "ahmad", "mohammed", "muhammad", "ram", "kaur", "giri", "puri", "bharati", "aranya", "vana",
    "parvat", "ashrama", "suri", "bhat", "dixit", "kavi", "kaviraj", "raj", "raju", "babu",
    "sahib", "sing", "saini", "rathore", "chauhan", "solanki", "parmar", "pawar", "patil", "jadhav",
    "shinde", "more", "kulkarni", "deshpande", "bapat", "karve", "ranade", "gokhale", "tilak",
    "kelkar", "savarkar", "apte", "gadgil", "bhandarkar", "chitale", "phadke", "sathe", "limaye",
    "inamdar", "jagirdar", "deshmukh", "patwardhan", "ghate", "dandekar", "marathe", "bhave",
    "dhavale", "kale", "shukla", "chaubey", "chaturvedi",
}


_ROLE_LEAD = re.compile(
    r"^(?:as\s+)?(?:input|edited|translated|compiled|revised|written|authored|composed|prepared|"
    r"selected|collected|arranged)\s+by\s+"
)
_EMAIL_URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+|\b\S+\s+at\s+\S+\.\S+", re.IGNORECASE)


def clean_person(raw: str) -> str:
    s = (raw or "").lower()
    s = re.sub(r"conversion\b.*$", " ", s)
    s = _EMAIL_URL.sub(" ", s)
    s = re.split(r"[(\[]", s)[0]
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s.strip())
    s = s.strip(" ,;:'\"-()[]।॥")
    if not s:
        return ""
    s = re.sub(r"\b(dr|prof|pt|mr|mrs|ms)\.(?=[a-z])", r"\1. ", s)
    s = _ROLE_LEAD.sub("", s).strip()
    for _ in range(6):
        m = HONORIFIC_PREFIX.match(s + " ")
        if not m:
            break
        s = (s + " ")[m.end():].strip()
    s = _ROLE_LEAD.sub("", s).strip()
    toks = s.split()
    out = []
    for t in toks:
        t = t.strip(",;:।॥@")
        if not t:
            continue
        if t in PERSON_CUT or t.rstrip(".") in PERSON_CUT:
            break
        out.append(t)
    while out:
        t = out[-1]
        if t.endswith("'s"):
            t = t[:-2]
            if t:
                out[-1] = t
            else:
                out.pop()
            continue
        if t in {"ji", "swamiji", "maharaj", "mahodaya", "s"} and len(out) > 1:
            out.pop()
            continue
        break
    return " ".join(out).strip(" ,;:'\"-()[]।॥")


def normalize_person(raw: str) -> tuple[str, str, bool] | None:
    """Return (key, display, known) for a raw person string, or None if invalid."""
    cleaned = clean_person(raw)
    if not cleaned:
        return None
    key = slugify(cleaned)
    if key in PERSON_ALIASES:
        ck = PERSON_ALIASES[key]
        return ck, PERSON_GAZETTEER[ck]["display"], True
    toks = cleaned.split()
    for i in range(len(toks) - 1, 0, -1):
        k2 = slugify(" ".join(toks[:i]))
        if k2 in PERSON_ALIASES:
            ck = PERSON_ALIASES[k2]
            return ck, PERSON_GAZETTEER[ck]["display"], True
    return key, cleaned, False


def valid_person(raw: str, explicit: bool = False, commentator_only: bool = False) -> bool:
    cleaned = clean_person(raw)
    if not cleaned:
        return False
    toks = cleaned.split()
    if not toks or len(toks) > 6:
        return False
    if any(any(ch.isdigit() for ch in t) for t in toks):
        return False
    if all(len(t) == 1 for t in toks):
        return False
    if any(t in PERSON_STOPWORDS and not (t in HONORIFIC_TOKENS and len(toks) > 1) for t in toks):
        return False
    if any(t in WORK_WORDS for t in toks):
        return False
    key = slugify(cleaned)
    known = key in PERSON_ALIASES
    if known:
        ck = PERSON_ALIASES[key]
        if commentator_only and not PERSON_GAZETTEER[ck].get("commentator"):
            return False
        return True
    if commentator_only:
        return len(toks) >= 2 and toks[-1] in NAME_SUFFIXES
    if len(toks) == 1:
        return explicit and len(toks[0]) >= 3
    return True


# ---------------------------------------------------------------------------
# Strict person-quality filter
# ---------------------------------------------------------------------------
# Junk patterns are matched on the folded (ASCII, lowercase) name so that
# diacritics do not break word boundaries (e.g. "Dīpaṃkaraśrījñāna" must not
# match "na", "Someśvara" must not match "some").
JUNK_PERSON_RE = re.compile(
    r"(?<![a-z0-9])(?:"
    r"library|libraries|vidyapith|vidyapeeth|press|publisher|publishers|publishing|publication|publications|"
    r"digital|archive|archives|internet|online|website|web|www|http|https|email|mail|gmail|yahoo|satyam|rediff|hotmail|outlook|"
    r"not\s+available|not\s+known|unknown|anonymous|anon|traditional|traditionally|attribution|attributed|unattributed|"
    r"various|several|many|some|both|few|certain|other|others|everyone|everybody|someone|somebody|anyone|anybody|"
    r"editor|editors|compiler|compilers|collection|collections|society|societies|institute|institutes|institution|"
    r"university|universities|college|department|govt|government|ministry|academy|association|trust|mission|"
    r"math|mutt|ashram|ashrama|temple|mandir|sabha|samiti|parishad|sansthan|sanstan|vidyalaya|pathshala|gurukul|"
    r"bureau|directorate|division|centre|center|foundation|fund|endowment|"
    r"vol|vols|volume|volumes|no|nos|number|series|edition|editions|reprint|reprints|book|books|text|texts|pdf|"
    r"cdac|noida|delhi|mumbai|bombay|calcutta|kolkata|madras|chennai|varanasi|banaras|prayag|allahabad|lucknow|jaipur|pune|poona|"
    r"london|oxford|cambridge|leipzig|paris|berlin|wiesbaden|india|indian|bharat|bharatiya|hindu|hindustan|vedic|sanskrit|"
    r"scholars?|oriental|translator|translators|author|authors|commentator|commentators|collected|selected|works|complete|"
    r"critical|revised|enlarged|corrected|improved|updated|expanded|reprinted|published|printed|posted|input|members|"
    r"project|projects|thailand|buddhist|canon|conversion|tei|taught|composed|written|authored|penned|based|retold|"
    r"rendered|abridged|adapted|annotated|explained|expounded|elucidated|interpreted|presented|introduced|discussed|"
    r"described|studied|critically|carefully|newly|thoroughly|arranged|prepared|illustrated|drawn|designed|engraved|"
    r"lithographed|issued|sponsored|financed|assisted|epigraphia|indica|sukthankar|empire|ulrike|stark|webmaster|admin|"
    r"cologne|colleagues?|shodh|bori|n\.n|n/a|tba|tbd|none|null|nil|na|itraditional|iunknown|called|known\s+as|alias|"
    r"otherwise|versus|vs|see|vide|cf|ibid|gujarat|maharashtra|bengal|punjab|rajasthan|uttar|madhya|kerala|karnataka|"
    r"tamil|telugu|andhra|odisha|assam|bihar|haridwar|hardwar|rishikesh|dehradun|patna|bhopal|indore|nagpur|hyderabad|"
    r"bangalore|bengaluru|mysore|mysuru|kochi|cochin|madurai|kanchipuram|sringeri|shringeri|dwarka|dwaraka|badrinath|puri|"
    r"tirupati|kashi|kasi|benares|gaya|surat|ahmedabad|baroda|vadodara|kanpur|meerut|agra|gwalior|udaipur|jodhpur|bikaner|"
    r"kota|rewa|satna|chitrakoot|nadiad|rajkot|gorakhpur|ajmer|jabalpur|badami|aligarh|pardi|ayodhya|mathura|vrindavan|brindavan|ttd|granthi|pradipa|udyota"
    r")(?![a-z0-9])",
    re.IGNORECASE,
)
_JUNK_DEV_SUBSTR = (
    "पुस्तकालय", "विद्यापीठ", "विश्वविद्यालय", "प्रकाशन", "मुद्रणालय", "मुद्रण", "संपादक", "सम्पादक",
    "अनुवादक", "लेखक", "प्रकाशक", "समिति", "ट्रस्ट", "विभाग", "संस्थान", "संग्रहालय",
)
_JUNK_DEV_TOKENS = {
    "विविधाः", "विविध", "अज्ञातः", "अज्ञात", "अज्ञातम्", "अज्ञाता", "अनाम", "अनामक", "पारंपरिक", "परंपरागत",
    "संग्रह", "संपादक", "सम्पादक", "अनुवादक", "लेखक", "प्रकाशक", "पुस्तकालय", "विद्यापीठ", "संस्थान", "समिति",
    "सभा", "ट्रस्ट", "विश्वविद्यालय", "विभाग", "सरकार", "भारत", "भारतीय", "हिन्दू", "हिंदू", "वैदिक", "संस्कृत",
    "संस्कृतम्", "टीका", "भाष्य", "अनुवाद", "संपादन", "सम्पादन", "प्रकाशन", "मुद्रण", "अध्याय", "सर्ग", "श्लोक",
    "मंत्र", "स्तोत्र", "स्तोत्रम्", "पुराण", "वेद", "उपनिषद", "गीता", "रामायण", "महाभारत", "सूत्र", "संहिता",
    "स्मृति", "तंत्र", "शास्त्र", "काव्य", "नाटक", "कथा", "कविता", "लेख", "पुस्तक", "ग्रंथ", "ग्रन्थ", "साहित्य",
    "इतिहास", "संस्कृति", "धर्म", "दर्शन", "ज्ञान", "विज्ञान", "कला", "संगीत", "नृत्य", "चित्र", "मूर्ति", "वास्तु",
    "ज्योतिष", "गणित", "व्याकरण", "निरुक्त", "छंद", "शिक्षा", "कल्प", "गृह्य", "श्रौत", "धर्मशास्त्र", "धर्मसूत्र",
    "शुल्ब", "आयुर्वेद", "योग", "सांख्य", "न्याय", "मीमांसा", "वेदांत", "अद्वैत", "द्वैत", "शैव", "वैष्णव", "शाक्त",
    "बौद्ध", "जैन", "सिख", "अंग्रेजी", "हिंदी", "हिन्दी", "मराठी", "गुजराती", "बंगाली", "तमिल", "तेलुगु", "कन्नड़",
    "मलयालम", "उर्दू", "पाली", "प्राकृत", "पंजाबी", "ओड़िया", "असमिया", "मैथिली", "भोजपुरी", "राजस्थानी",
}
_JUNK_SINGLE = {"anon", "unknown", "traditional", "various", "anonymous", "none", "nil", "null", "na"}


def is_junk_person(name: str) -> bool:
    """True for IA creator/uploader/publisher strings and other non-person junk."""
    n = (name or "").strip()
    if not n or len(n) < 2:
        return True
    if "@" in n or "http" in n.lower() or "www." in n.lower():
        return True
    if JUNK_PERSON_RE.search(fold(n)):
        return True
    if any(s in n for s in _JUNK_DEV_SUBSTR):
        return True
    toks = n.split()
    if len(toks) > 6 or len(n) > 60:
        return True
    if any(ch.isdigit() for ch in n):
        return True
    for t in toks:
        tt = t.strip(".,;:()[]।॥'\"-")
        if tt in _JUNK_DEV_TOKENS:
            return True
        if len(toks) == 1 and (tt.lower() in PERSON_STOPWORDS or tt.lower() in _JUNK_SINGLE
                               or tt.lower() in NAME_SUFFIXES):
            return True
    return False


def classify_person(canon_id: str | None, key: str, known: bool,
                    work_id: str | None, work_key: str) -> str | None:
    """Return person_quality (canon | known | extracted) or None if the person is dropped.

    - canon: resolves to data/canon/persons.yaml
    - known: in the built-in PERSON_GAZETTEER (known commentators/authors/translators)
    - extracted: not canon/known, but has evidence tied to a canon or gazetteer work
    """
    if canon_id:
        return "canon"
    if known or key in PERSON_ALIASES:
        return "known"
    if work_id or (work_key and work_key in WORK_GAZETTEER):
        return "extracted"
    return None


HONORIFIC_TOKENS = {
    "sri", "shri", "srimat", "srimad", "swami", "swamiji", "swamini", "adi", "jagadguru",
    "mahamahopadhyaya", "mahamahopadhyay", "pandit", "pt", "dr", "prof", "mr", "mrs", "ms",
    "father", "rev", "reverend", "acharya", "upadhyaya", "vedantacharya", "vidyavachaspati",
    "mahodaya", "honble", "honorable", "sir", "madam", "pujya", "paramahamsa", "paramahansa",
    "bhagavan", "bhagwan", "saint", "sant", "maharshi", "mahatma", "lokmanya", "lokamanya",
    "rishi", "muni", "vidwan", "vidushi", "pandita", "yogi", "yogin", "sadhu", "sanyasi",
    "sannyasi",
}
CUT_WORDS = PERSON_CUT - HONORIFIC_TOKENS


def split_persons(raw_folded: str) -> list[str]:
    """Split a folded tail after 'by' / 'edited by' into candidate person strings."""
    s = re.sub(r"\s+", " ", raw_folded or "").strip(" ,;:")
    if not s:
        return []
    s = _ROLE_LEAD.sub("", s)
    toks = s.split()
    cut = []
    for t in toks:
        tt = re.sub(r"[^a-z\u0900-\u097f]", "", t.lower())
        if tt in CUT_WORDS and tt not in {"and", "or"}:
            break
        cut.append(t)
    s = " ".join(cut).strip(" ,;:")
    if not s:
        return []
    parts = re.split(r"\s*(?:,|;|&|\band\b)\s*", s, flags=re.IGNORECASE)
    return [p.strip(" ,;:") for p in parts if p.strip(" ,;:")]
