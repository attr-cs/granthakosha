"""Title pattern rules for Granthakosha lineage extraction.

extract_title(title) returns a findings dict:
  base_candidates : list of (start, raw, conf, rule) prefix candidates
  explicit_base   : (raw, conf, rule) from "commentary on X" / "translation of X"
  commentary      : bool, commentary_conf, commentary_evidence
  commentators    : list of person dicts
  translation     : bool, translation_conf, translation_evidence
  translators     : list of person dicts
  editors         : list of person dicts
  authors         : list of person dicts
  part_of         : list of {work, evidence, conf, rule}
  rules           : list of rule ids that fired
"""
from __future__ import annotations

import re
import unicodedata

from patterns import (
    CUT_WORDS, HONORIFIC_PREFIX, HONORIFIC_TOKENS, PERSON_ALIASES, PERSON_CUT, PERSON_GAZETTEER,
    PERSON_STOPWORDS, WORK_GAZETTEER, WORK_WORDS, clean_person, fold, match_work, normalize_person,
    slugify, split_persons, valid_person,
)

# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------

HON = (
    r"(?:(?:sri|shri|srimat|srimad|swami|swamiji|swamini|adi|jagadguru|mahamahopadhyaya|"
    r"mahamahopadhyay|pandit|pt|dr|prof|mr|mrs|ms|father|rev|reverend|acharya|upadhyaya|"
    r"vedantacharya|vidyavachaspati|mahodaya|honble|honorable|sir|madam|pujya|paramahamsa|"
    r"paramahansa|bhagavan|bhagwan|saint|sant|maharshi|mahatma|lokmanya|lokamanya|rishi|muni|"
    r"vidwan|vidushi|pandita|yogi|yogin|sadhu|sanyasi|sannyasi)\s+)*"
)
NAMEW = r"[a-z][a-z']*"
NAME = rf"{NAMEW}(?:\s+{NAMEW}){{0,4}}"
PERSONS = r"[a-z][a-z',&\s]{1,90}"

LANG = (
    r"(?:hindi|english|sanskrit|bengali|marathi|gujarati|tamil|telugu|kannada|malayalam|oriya|"
    r"odia|urdu|assamese|punjabi|kashmiri|french|german|latin|arabic|persian|pali|prakrit|"
    r"original|critical|exhaustive|elaborate|learned|brief|short|detailed|simple|easy|new|latest|"
    r"complete|full|special|authentic|standard|classical|ancient|word\s+for\s+word|literal|free|"
    r"running|sanskrit\s+and\s+hindi|hindi\s+and\s+sanskrit|english\s+and\s+sanskrit|"
    r"sanskrit\s+and\s+english|english\s+and\s+hindi|hindi\s+and\s+english)"
)
STRONG_COMM = r"(?:commentary|commentaries|bhashya|bhasya|tika|teeka|tippani|tippan|vyakhya|vyakhyana|vartika|varttika|vritti|panjika)"
WEAK_COMM = r"(?:dipika|deepika|prakasha|prabha|kaumudi|chandrika|manjari|viveka|vivecana|vichara|bodhini|subodhini|ratnavali|kusumanjali)"
ALL_COMM = rf"(?:{STRONG_COMM}|{WEAK_COMM})"
STRONG_SET = {"commentary", "commentaries", "bhashya", "bhasya", "tika", "teeka", "tippani", "tippan",
              "vyakhya", "vyakhyana", "vartika", "varttika", "vritti", "panjika"}

# ---------------------------------------------------------------------------
# Compiled regexes (all run on folded text)
# ---------------------------------------------------------------------------

R_WITH_COMM_OF = re.compile(
    rf"\bwith\s+(?:the\s+|a\s+|an\s+)?(?:{LANG}\s+)*(?:{ALL_COMM})\s+(?:of|by)\s+(?P<persons>{PERSONS})"
)
R_WITH_COMM = re.compile(
    rf"\bwith\s+(?:the\s+|a\s+|an\s+)?(?:{LANG}\s+)*(?:{ALL_COMM})\b"
)
R_COMM_OF = re.compile(
    rf"\b(?:{STRONG_COMM})\s+(?:of|by)\s+(?P<persons>{PERSONS})"
)
R_COMM_ON = re.compile(
    rf"\b(?:{STRONG_COMM})\s+(?:on|upon)\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,6}})"
)
R_PERSON_SUFFIX = re.compile(
    rf"\b(?P<person>{NAME})\s+(?P<suffix>{ALL_COMM})\b"
)
R_ON_WORK = re.compile(
    rf"\b(?:on|upon)\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,6}})"
)
R_SAVYAKHYA = re.compile(
    r"\b(?:savyakhya|savyakhyana|satika|sateeka|satippani|sabhashya|sabhasya|satik|sateek|savyakhy|"
    r"bhashantar\s+sahit|bhashantar|anuvad\s+sahit)\b"
)
R_SAHIT = re.compile(r"\b(?:sahit|sahita|sametani|sameta)\b")

# Devanagari
R_DEV_COMM = re.compile(r"(?P<person>[\u0900-\u097f]{2,})\s*(?:भाष्य|टीका|व्याख्या|वार्तिक|टिप्पणी|दीपिका)")
R_DEV_COMPOUND = re.compile(r"(?P<person>[\u0900-\u097f]{2,8})(?:भाष्य|टीका|व्याख्या|वार्तिक|टिप्पणी)")
R_DEV_SAHIT = re.compile(r"(?:भाष्य|टीका|व्याख्या|टिप्पणी)\s*सहित|व्याख्यासहित|भाष्यसहित|टीकासहित|सटीक|सव्याख्या|सटिप्पण")
R_DEV_TRANS = re.compile(r"(?:हिन्दी|हिंदी|अंग्रेजी|संस्कृत|भाषा)?\s*(?:अनुवाद|भाषान्तर|भाषांतर)")
R_DEV_TRANS_BY = re.compile(
    r"(?P<person>[\u0900-\u097f]{2,}(?:\s+[\u0900-\u097f]{2,}){0,3})\s*(?:द्वारा\s*(?:अनुवादित|अनुवादक|अनुवाद)|अनुवादक)"
)
R_DEV_EDITOR = re.compile(
    r"(?:सम्पादक|संपादक|संशोधक|सम्पादित|संपादित)\s*[:\-]?\s*(?P<person>[\u0900-\u097f]{2,}(?:\s+[\u0900-\u097f]{2,}){0,3})"
)
R_DEV_EDITED_BY = re.compile(
    r"(?P<person>[\u0900-\u097f]{2,}(?:\s+[\u0900-\u097f]{2,}){0,3})\s*द्वारा\s*(?:सम्पादित|संपादित|संशोधित)"
)
R_DEV_KRT = re.compile(
    r"(?P<person>[\u0900-\u097f]{2,}(?:\s+[\u0900-\u097f]{2,}){0,3})\s+"
    r"(?<![\u0900-\u097f])(?:कृत|विरचित|रचित)(?![\u0900-\u097f])"
)
R_DEV_KRT_BY = re.compile(
    r"(?P<person>[\u0900-\u097f]{2,}(?:\s+[\u0900-\u097f]{2,}){0,3})\s*द्वारा\s*(?:रचित|लिखित|विरचित)"
)

# Translation
R_TRANS_BY = re.compile(
    rf"\btranslat(?:ed|ion)\b[^.;:]{{0,100}}?\bby\s+(?P<persons>{PERSONS})"
)
R_TRANS_WITH = re.compile(
    rf"\bwith\s+[a-z,\s]{{0,60}}?\btranslation\b(?:\s+by\s+{HON}(?P<persons>{PERSONS}))?"
)
R_TRANS_OF = re.compile(
    rf"\btranslation\s+of\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,5}})"
)
R_TRANS_FROM = re.compile(
    rf"\btranslated\s+from\s+(?:the\s+)?(?:original\s+)?(?:{LANG})\b"
)
R_TRANS_INTO = re.compile(
    rf"\btranslated\s+into\s+(?:the\s+)?(?:{LANG})\b"
)
R_ANUVAD_LATIN = re.compile(r"\b(?:anuvad|anuwad|bhashantar)\b")

# Editors / revisers
R_EDITED_TRANS_BY = re.compile(
    rf"\b(?:edited\s+and\s+translated|translated\s+and\s+edited|edited\s+and\s+revised|"
    rf"revised\s+and\s+edited|compiled\s+and\s+edited|edited\s+and\s+compiled)\s+by\s+(?P<persons>{PERSONS})"
)
R_EDITED_BY = re.compile(
    rf"\b(?:critically\s+|carefully\s+|newly\s+|thoroughly\s+|revised\s+and\s+)?edited\s+(?:by|with)\s+(?P<persons>{PERSONS})"
)
R_EDITOR = re.compile(
    rf"\b(?:chief\s+|general\s+|associate\s+|assistant\s+|joint\s+|managing\s+|honorary\s+)?editors?\s*[:\-]?\s*(?P<persons>{PERSONS})"
)
R_REVISED_BY = re.compile(
    rf"\brevised\s+(?:and\s+(?:enlarged|corrected|improved|updated|expanded)\s+)?by\s+(?P<persons>{PERSONS})"
)
R_COMPILED_BY = re.compile(
    rf"\b(?:compiled|collected|arranged|selected|prepared)\s+(?:and\s+(?:edited|translated|revised)\s+)?by\s+(?P<persons>{PERSONS})"
)

# Authors
R_WRITTEN_BY = re.compile(
    rf"\b(?:written|authored|composed|penned)\s+by\s+(?P<persons>{PERSONS})"
)
R_BY = re.compile(rf"\bby\s+(?P<persons>{PERSONS})")
R_OF_AUTHOR = re.compile(rf"\bof\s+(?P<person>{NAME})")
R_KRT = re.compile(
    rf"\b(?P<person>{NAME})\s+(?:krta|krita|virachita|virachit|rachita|racita|composed|authored)\b"
)

# Part-of
R_PART_OF = re.compile(
    rf"\b(?:being\s+)?(?:a\s+)?part\s+(?:of|in)\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,6}})"
)
R_PART_N = re.compile(
    r"\b(?:part|pt|vol|volume|book|kanda|khand|khanda|skandha|skandham|parva|parvam|parv|sarga|"
    r"adhyaya|adhyay|amsha|amsa|prapathaka|chapter|canto)\s*[.\-]?\s*"
    r"(?:\d+|[ivxlcdm]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|first|second|"
    r"third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)\b"
)
R_SARGA_OF = re.compile(
    rf"\bsarga\s+(?:\d+|[ivxlcdm]+)\s+of\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,6}})"
)
R_CANTO_OF = re.compile(
    rf"\b(?:canto|book|volume|part|chapter|adhyaya|sarga|kanda|skandha|parva)\s+(?:\d+|[ivxlcdm]+)\s+"
    rf"of\s+(?:the\s+)?(?P<work>{NAME}(?:\s+{NAMEW}){{0,6}})"
)
R_RAM_KANDA = re.compile(
    r"\b(?:bala|bal|ayodhya|aranya|kishkindha|kiskindha|sundara|lanka|yuddha|uttara)\s*kand(?:a)?\b|"
    r"\b(?:bal|bala|ayodhya|aranya|kishkindha|kiskindha|sundara|lanka|yuddha|uttara)kand(?:a)?\b"
)
R_MBH_PARVA = re.compile(
    r"\b(?:adi|adhi|sabha|vana|aranya|virata|udyoga|udhyoga|bhishma|bheeshma|drona|karna|shalya|"
    r"salya|sauptika|sauptik|stri|shanti|santi|anushasana|anusasana|ashvamedhika|asvamedhika|"
    r"ashramavasika|asramavasika|mausala|mahaprasthanika|svargarohana|swargarohana)\s*parv(?:a|am)?\b|"
    r"\b(?:adi|adhi|sabha|vana|aranya|virata|udyoga|udhyoga|bhishma|bheeshma|drona|karna|shalya|"
    r"salya|sauptika|sauptik|stri|shanti|santi|anushasana|anusasana|ashvamedhika|asvamedhika|"
    r"ashramavasika|asramavasika|mausala|mahaprasthanika|svargarohana|swargarohana)parv(?:a|am)?\b"
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

WORK_CUT = {
    "by", "translated", "translation", "edited", "editor", "with", "vol", "volume", "part", "pt",
    "no", "number", "published", "printed", "for", "in", "to", "from", "at", "a", "an", "the",
    "being", "including", "containing", "introduction", "foreword", "preface", "notes", "index",
    "appendix", "series", "book", "books", "sahit", "sahita", "sampadak", "and", "or", "of", "on",
    "upon", "sanskrit", "hindi", "english", "text", "mula", "mool", "sarga", "adhyaya", "kanda",
    "skandha", "parva", "chapter", "section", "canto", "commentary", "bhashya", "tika", "vyakhya",
    "dipika", "vritti", "manjari", "prakasha", "prabha", "kaumudi", "chandrika", "ratnavali",
    "kusumanjali", "viveka", "anuvad", "bhashantar", "ke", "ka", "ki", "द्वारा", "सहित", "की",
    "का", "के", "में", "से", "और", "पर", "taught", "composed", "written", "authored", "penned",
    "as",
}

GENERIC_BASES = {
    "the", "a", "an", "text", "texts", "original", "this", "it", "commentary", "translation",
    "bhashya", "tika", "sanskrit", "hindi", "english", "holy", "scripture", "scriptures", "work",
    "works", "book", "books", "part", "vol", "volume", "series", "notes", "introduction", "preface",
    "foreword", "index", "appendix", "edition", "revised", "new", "complete", "critical", "study",
    "studies", "essay", "essays", "lectures", "addresses", "songs", "hymns", "prayers", "selections",
    "extracts", "holy scripture", "sacred scripture", "the text", "the work", "the book",
    "the original", "the same", "various", "miscellaneous", "collection", "collection of",
    "a collection", "an account", "account", "life", "history", "grammar", "dictionary",
    "catalogue", "catalog", "report", "reports", "journal", "periodical", "magazine", "review",
    "monthly", "quarterly", "weekly", "annual", "proceedings", "transactions", "bulletin",
    "memoirs", "papers", "letters", "poems", "poetry", "drama", "plays", "stories", "tales",
    "fables", "novel", "biography", "travels", "sketches", "sermons", "discourses", "researches",
    "inquiries", "enquiries", "observations", "remarks", "reflections", "thoughts", "sayings",
    "aphorisms", "aphorism", "institutes", "institutes of", "laws of", "hymns of", "songs of",
    "book of", "books of", "gospel", "bible", "testament", "quran", "koran", "torah", "talmud",
    "zend", "avesta", "dhammapada", "tripitaka", "vedic", "hindu", "hinduism", "india", "indian",
    "bharat", "bharatiya", "history of", "introduction to", "notes on", "studies in", "essays on",
    "lectures on", "a study of", "a history of", "an introduction to", "the study of",
    "the history of", "the religion of", "the philosophy of", "the literature of", "sacred books",
    "the sacred books", "the sacred books of", "miscellany", "anthology", "reader", "primer",
    "manual", "handbook", "guide", "outline", "outlines", "summary", "abstract", "synopsis",
    "digest", "compendium", "encyclopedia", "encyclopaedia", "glossary", "vocabulary", "phrase",
    "phrases", "sentences", "exercises", "lessons", "readers", "copy", "manuscript", "manuscripts",
    "mss", "ms", "palm", "leaf", "palmleaf", "paper", "scroll", "inscription", "inscriptions",
    "copper", "plate", "plates", "grant", "grants", "charter", "charters", "edict", "edicts",
    "decree", "decrees", "proclamation", "proclamations", "treaty", "treaties", "sanad", "sanads",
    "farman", "farmans", "nishan", "nishans", "order", "orders", "circular", "circulars",
    "notification", "notifications", "rules", "regulations", "acts", "act", "bill", "bills", "law",
    "laws", "code", "codes", "statutes", "statute", "collected", "selected", "extracts",
    "miscellaneous", "anthology", "reader", "primer", "manual", "handbook", "guide",
    "every mans library", "everymans library", "everyman s library", "bohn s library",
    "bohns library", "chandos classics", "temple classics", "wisdom of the east",
    "wisdom of the east series", "bibliotheca indica", "bibliotheca indica series",
    "indian antiquary", "epigraphia indica", "archaeological survey of india",
    "archaeological survey", "census of india", "gazetteer of india", "imperial gazetteer",
    "district gazetteer", "gazetteer", "sri", "shri", "srimat", "srimad", "jain canon",
    "buddhist canon", "pali canon", "hindu canon", "hindu scriptures", "vedic canon",
    "vedic literature", "holy canon", "canon", "நூல்",
}

COMMENTARY_WORDS = {
    "commentary", "commentaries", "bhashya", "bhasya", "tika", "teeka", "tippani", "tippan",
    "vyakhya", "vyakhyana", "vartika", "varttika", "vritti", "panjika", "translation", "translated",
    "anuvad", "bhashantar", "भाष्य", "टीका", "व्याख्या", "वार्तिक", "टिप्पणी", "अनुवाद", "भाषान्तर",
    "भाषांतर",
}

GENERIC_HEAD_WORDS = {
    "letters", "letter", "life", "lives", "history", "story", "stories", "account", "accounts",
    "narrative", "description", "sketch", "sketches", "memoir", "memoirs", "biography",
    "autobiography", "travels", "voyage", "voyages", "journal", "journals", "diary", "diaries",
    "notes", "note", "essay", "essays", "lecture", "lectures", "address", "addresses", "sermon",
    "sermons", "discourse", "discourses", "poem", "poems", "poetry", "song", "songs", "hymn",
    "hymns", "prayer", "prayers", "psalm", "psalms", "proverb", "proverbs", "tale", "tales",
    "fable", "fables", "novel", "novels", "drama", "dramas", "play", "plays", "comedy", "comedies",
    "tragedy", "tragedies", "selection", "selections", "extract", "extracts", "collection",
    "collections", "miscellany", "anthology", "compilation", "summary", "abstract", "synopsis",
    "digest", "analysis", "study", "studies", "review", "reviews", "report", "reports",
    "proceedings", "transactions", "bulletin", "paper", "papers", "article", "articles", "treatise",
    "treatises", "work", "works", "book", "books", "volume", "volumes", "text", "texts",
    "translation", "translations", "commentary", "commentaries", "edition", "editions", "version",
    "versions", "copy", "copies", "manuscript", "manuscripts", "catalogue", "catalog", "index",
    "glossary", "dictionary", "grammar", "primer", "reader", "manual", "handbook", "guide",
    "introduction", "preface", "foreword", "appendix", "supplement", "illustrations", "plates",
    "maps", "tables", "included", "selected", "collected", "complete", "critical", "original",
    "ancient", "modern", "sacred", "holy", "hindu", "vedic", "sanskrit", "english", "hindi",
    "india", "indian", "bharat", "bharatiya", "religion", "religions", "philosophy", "literature",
    "science", "sciences", "arts", "art", "culture", "civilization", "society", "people", "nation",
    "land", "world", "universe", "god", "gods", "goddess", "goddesses", "deity", "deities",
    "temple", "temples", "myth", "myths", "mythology", "legend", "legends", "tradition",
    "traditions", "scripture", "scriptures", "law", "laws", "custom", "customs", "manners", "rite",
    "rites", "ritual", "rituals", "ceremony", "ceremonies", "festival", "festivals", "worship",
    "devotion", "devotional", "bhakti", "yoga", "meditation", "thought", "thoughts", "wisdom",
    "knowledge", "teaching", "teachings", "doctrine", "doctrines", "system", "systems", "school",
    "schools", "sect", "sects", "path", "paths", "way", "ways", "name", "names", "glory",
    "glories", "praise", "praises", "verse", "verses", "stanza", "stanzas", "chapter", "chapters",
    "section", "sections", "part", "parts", "same", "above", "following", "preceding", "present",
    "presented", "given", "printed", "published", "reprinted", "edited", "translated", "compiled",
    "arranged", "prepared", "revised", "enlarged", "corrected", "improved", "updated", "new",
    "old", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth",
    "tenth", "eleventh", "twelfth", "vol", "vols", "pt", "pts", "no", "nos", "number", "numbers",
    "series", "edition", "editions", "reprint", "reprints", "reviews", "magazine", "periodical",
    "quarterly", "monthly", "weekly", "annual", "yearly", "journal", "journals", "news", "times",
    "gazette", "gazetteer", "directory", "almanac", "calendar", "panchang", "panchanga",
    "paintings", "painting", "drawings", "drawing", "photographs", "photograph", "photos", "photo",
    "portraits", "portrait", "illustrations", "illustration", "pictures", "picture", "images",
    "image", "figures", "figure", "designs", "design", "engravings", "engraving", "lithographs",
    "lithograph", "woodcuts", "woodcut", "miniatures", "miniature", "sculptures", "sculpture",
    "statues", "statue", "coins", "coin", "documents", "document", "records", "record", "surveys",
    "survey", "lists", "list", "indexes", "index", "indices", "glossaries", "glossary",
    "dictionaries", "dictionary", "grammars", "grammar", "primers", "primer", "readers", "reader",
    "manuals", "manual", "handbooks", "handbook", "guides", "guide", "introductions", "introduction",
    "prefaces", "preface", "forewords", "foreword", "appendices", "appendix", "supplements",
    "supplement", "tables", "table", "pages", "page", "leaves", "leaf", "folios", "folio",
    "columns", "column", "lines", "line", "stanzas", "stanza", "plays", "play", "dramas", "drama",
    "novels", "novel", "biographies", "biography", "histories", "history", "accounts", "account",
    "narratives", "narrative", "descriptions", "description", "memoirs", "memoir", "travels",
    "travel", "journals", "journal", "diaries", "diary", "sermons", "sermon", "discourses",
    "discourse", "lectures", "lecture", "addresses", "address", "speeches", "speech", "writings",
    "writing", "selections", "selection", "extracts", "extract", "collections", "collection",
    "anthologies", "anthology", "compilations", "compilation", "miscellanies", "miscellany",
    "summaries", "summary", "abstracts", "abstract", "synopses", "synopsis", "digests", "digest",
    "analyses", "analysis", "commentaries", "commentary", "translations", "translation", "editions",
    "edition", "versions", "version", "copies", "copy", "reprints", "reprint", "series", "sets",
    "set", "vols", "pts", "nos", "numbers", "number", "every mans library", "everymans library",
    "everyman s library", "bohn s library", "bohns library", "chandos classics", "temple classics",
    "wisdom of the east", "wisdom of the east series", "bibliotheca indica", "bibliotheca indica series",
    "indian antiquary", "epigraphia indica", "archaeological survey of india", "archaeological survey",
    "census of india", "gazetteer of india", "imperial gazetteer", "district gazetteer",
}

WORK_HINT_WORDS = {
    "gita", "geeta", "upanishad", "upanishads", "upanisad", "veda", "vedas", "purana", "puranas",
    "puranam", "ramayana", "ramayan", "mahabharata", "mahabharat", "sutra", "sutras", "bhashya",
    "stotra", "stotram", "stotras", "sahasranama", "sahasranamam", "smriti", "smrti", "tantra",
    "samhita", "sanhita", "brahmana", "aranyaka", "kavya", "nataka", "natakam", "ashtakam",
    "kavacham", "kavach", "namavali", "chalisa", "suktam", "sukta", "karika", "karikas", "gita",
    "रामायण", "महाभारत", "गीता", "वेद", "पुराण", "उपनिषद", "सूत्र", "संहिता", "स्तोत्र", "सहस्रनाम",
}

AUTHOR_KEYS = {
    "valmiki", "vyasa", "patanjali", "panini", "kalidasa", "tulsidas", "surdas", "mirabai", "kabir",
    "chaitanya", "manu", "yajnavalkya", "sandilya", "kapila", "ishvarakrishna", "shankara",
    "ramanuja", "madhva", "vallabha", "nimbarka", "madhusudana-saraswati", "baladeva-vidyabhushana",
    "sridhara", "abhinavagupta", "ksemaraja", "gaudapada", "sureshvara", "vidyaranya", "tilak",
    "vivekananda", "prabhupada", "dayananda-saraswati", "aurobindo", "ramananda", "srinatha",
    "narayana", "vacaspati-mishra", "patanjali",
}

_HON_CI = re.compile(HONORIFIC_PREFIX.pattern, re.IGNORECASE)


def _orig(orig: str, m: re.Match, group=0) -> str:
    s = orig[m.start(group):m.end(group)]
    return re.sub(r"\s+", " ", s).strip(" ,;:-–—()[]'\"")


_ROLE_LEAD_CI = re.compile(
    r"^(?:as\s+)?(?:input|edited|translated|compiled|revised|written|authored|composed|prepared|"
    r"selected|collected|arranged)\s+by\s+",
    re.IGNORECASE,
)


def split_persons_orig(raw: str) -> list[str]:
    """Split an original-case tail after 'by' / 'edited by' into person strings."""
    s = re.sub(r"\s+", " ", (raw or "").strip()).strip(" ,;:")
    if not s:
        return []
    s = _ROLE_LEAD_CI.sub("", s)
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


_EMAIL_URL_CI = re.compile(r"https?://\S+|www\.\S+|\S+@\S+|\b\S+\s+at\s+\S+\.\S+", re.IGNORECASE)


def clean_person_display(raw: str) -> str:
    s = raw or ""
    s = re.sub(r"(?i)conversion\b.*$", " ", s)
    s = _EMAIL_URL_CI.sub(" ", s)
    s = re.split(r"[(\[]", s)[0]
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s.strip()).strip(" ,;:'\"-()[]।॥")
    if not s:
        return ""
    s = re.sub(r"(?i)\b(dr|prof|pt|mr|mrs|ms)\.(?=[a-z])", r"\1. ", s)
    s = _ROLE_LEAD_CI.sub("", s).strip()
    for _ in range(6):
        m = _HON_CI.match(s + " ")
        if not m:
            break
        s = (s + " ")[m.end():].strip()
    s = _ROLE_LEAD_CI.sub("", s).strip()
    toks = s.split()
    out = []
    for t in toks:
        t = t.strip(",;:।॥@")
        if not t:
            continue
        if t.lower() in CUT_WORDS or t.lower().rstrip(".") in CUT_WORDS:
            break
        out.append(t)
    while out:
        t = out[-1]
        if t.lower().endswith("'s"):
            t = t[:-2]
            if t:
                out[-1] = t
            else:
                out.pop()
            continue
        if t.lower() in {"ji", "swamiji", "maharaj", "mahodaya", "s"} and len(out) > 1:
            out.pop()
            continue
        break
    return " ".join(out).strip(" ,;:'\"-()[]।॥")


def person_display(raw_orig: str) -> tuple[str, str, bool] | None:
    cleaned = clean_person_display(raw_orig)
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


def trim_work(raw_folded: str) -> str:
    toks = re.sub(r"\s+", " ", raw_folded or "").strip(" ,;:").split()
    out = []
    for t in toks:
        tt = t.strip(",;:")
        if tt in WORK_CUT:
            break
        out.append(tt)
    return " ".join(out).strip(" ,;:")


def is_generic_base(s: str) -> bool:
    t = re.sub(r"\s+", " ", s or "").strip().lower()
    if not t or len(t) < 3:
        return True
    if t in GENERIC_BASES:
        return True
    toks = t.split()
    if len(toks) == 1 and (toks[0] in WORK_WORDS or toks[0] in GENERIC_HEAD_WORDS):
        return True
    if toks[0] in GENERIC_HEAD_WORDS:
        return True
    if all(tok in GENERIC_BASES or tok in {"of", "the", "a", "an", "and", "or", "in", "on", "to", "for", "with", "by", "from", "at", "as", "is", "its", "their", "his", "her"} for tok in toks):
        return True
    return False


def clean_base(raw: str) -> str:
    s = re.sub(r"\s+", " ", (raw or "").strip())
    s = s.strip(" ,;:-–—()[]\"'.")
    s = re.sub(r"\s*\([^)]*$", "", s).strip(" ,;:-–—()[]\"'.")
    s = re.sub(r"^[^\x00-\x7f\u0900-\u097f]+\s*[-–—:]*\s*", "", s)
    s = re.sub(r"^(?:[A-Za-z]\.\s*){1,6}", "", s)
    while re.match(r"^(?:[A-Z]{2,6}\s+)?\d+(?:\.\d+)?\s+", s):
        s = re.sub(r"^(?:[A-Z]{2,6}\s+)?\d+(?:\.\d+)?\s+", "", s, count=1)
    s = re.sub(r"^(?:(?:the|a|an|sri|shri|srimat|srimad|on\s+the|on)(?:\s+|$))+", "", s, flags=re.IGNORECASE)
    changed = True
    while changed:
        changed = False
        for w in ("with", "along with", "alongwith", "and", "or", "of", "on", "upon", "in", "for",
                  "to", "from", "by", "sahita", "sahit", "sametani", "sameta", "satik", "savyakhya",
                  "ke saath", "सहित", "सहितम्", "सहितः", "सटीक", "सव्याख्या", "सह", "sanskrit",
                  "hindi", "english", "text", "mula", "mool", "only", "also", "original", "part",
                  "vol", "volume", "pt"):
            if s.lower().endswith(" " + w):
                s = s[: -(len(w) + 1)].strip(" ,;:-–—()[]\"'.")
                changed = True
    s = s.strip(" ,;:-–—()[]\"'.")
    if not s or len(s) < 3:
        return ""
    if not re.search(r"[a-zA-Z\u0900-\u097f]", s):
        return ""
    if re.fullmatch(r"[ivxlcdm]+", s.lower()):
        return ""
    if re.fullmatch(r"(?:[A-Z]{2,6}\s+)?\d+(?:\.\d+)?", s):
        return ""
    mw = match_work(fold(s))
    if mw:
        return mw[1]
    if any(tok in COMMENTARY_WORDS for tok in re.findall(r"[a-z]+|[\u0900-\u097f]+", s.lower())):
        return ""
    if is_generic_base(s):
        return ""
    if len(s) > 100:
        return ""
    return s


def resolve_base(raw: str) -> tuple[str, str, str] | None:
    """Return (display, key, raw_clean) for a base work candidate, or None."""
    cleaned = clean_base(raw)
    if not cleaned:
        return None
    mw = match_work(fold(cleaned))
    if mw:
        return mw[1], mw[0], cleaned
    return cleaned, slugify(cleaned), cleaned


def new_findings() -> dict:
    return {
        "base_candidates": [],
        "explicit_base": None,
        "commentary": False,
        "commentary_conf": None,
        "commentary_evidence": None,
        "commentators": [],
        "translation": False,
        "translation_conf": None,
        "translation_evidence": None,
        "translators": [],
        "editors": [],
        "authors": [],
        "part_of": [],
        "rules": [],
    }


def _conf_rank(c: str | None) -> int:
    return {"high": 3, "medium": 2, "low": 1}.get(c or "", 0)


def _add_rule(F: dict, rule: str) -> None:
    if rule not in F["rules"]:
        F["rules"].append(rule)


def _set_commentary(F: dict, conf: str, ev: str, rule: str) -> None:
    _add_rule(F, rule)
    if not F["commentary"] or _conf_rank(conf) > _conf_rank(F["commentary_conf"]):
        F["commentary"] = True
        F["commentary_conf"] = conf
        F["commentary_evidence"] = ev


def _set_translation(F: dict, conf: str, ev: str, rule: str) -> None:
    _add_rule(F, rule)
    if not F["translation"] or _conf_rank(conf) > _conf_rank(F["translation_conf"]):
        F["translation"] = True
        F["translation_conf"] = conf
        F["translation_evidence"] = ev


def _add_person(F: dict, bucket: str, raw_orig: str, ev: str, conf: str, rule: str,
                explicit: bool = True, commentator_only: bool = False) -> None:
    if not raw_orig:
        return
    if not valid_person(raw_orig, explicit=explicit, commentator_only=commentator_only):
        return
    pd = person_display(raw_orig)
    if not pd:
        return
    key, name, known = pd
    for p in F[bucket]:
        if p["key"] == key:
            if _conf_rank(conf) > _conf_rank(p["conf"]):
                p["conf"] = conf
                p["evidence"] = ev
            return
    F[bucket].append({"key": key, "name": name, "known": known, "evidence": ev, "conf": conf, "rule": rule})


def _add_base(F: dict, start: int, raw: str, conf: str, rule: str) -> None:
    raw = (raw or "").strip(" ,;:-–—()[]\"'.")
    if raw:
        F["base_candidates"].append((start, raw, conf, rule))


def _add_part_of(F: dict, work_raw: str, ev: str, conf: str, rule: str) -> None:
    work = trim_work(work_raw)
    if not work:
        return
    rb = resolve_base(work)
    if not rb:
        return
    display, key, raw_clean = rb
    for p in F["part_of"]:
        if p["key"] == key:
            if _conf_rank(conf) > _conf_rank(p["conf"]):
                p["conf"] = conf
                p["evidence"] = ev
            return
    F["part_of"].append({"key": key, "name": display, "raw": raw_clean, "evidence": ev, "conf": conf, "rule": rule})


def _find_on_work(f: str, start: int) -> str | None:
    m = R_ON_WORK.search(f, start, min(len(f), start + 140))
    if not m:
        return None
    w = trim_work(m.group("work"))
    return w or None


def _split_known_suffix(raw_person: str) -> tuple[str, str] | None:
    """For 'brahma sutra sankaracharya' return ('sankaracharya', 'brahma sutra ')."""
    toks = raw_person.split()
    for i in range(1, len(toks)):
        cand = " ".join(toks[i:])
        k = slugify(cand)
        if k in PERSON_ALIASES and PERSON_GAZETTEER[PERSON_ALIASES[k]].get("commentator"):
            return cand, " ".join(toks[:i]) + " "
    return None


_R_MORE_PERSON = re.compile(rf"^\s*(?:,|and|&)\s*{HON}(?P<person>{NAME})")


def _add_more_persons(F: dict, bucket: str, orig: str, f: str, pos: int, ev: str, conf: str,
                      rule: str, explicit: bool = True) -> None:
    for _ in range(3):
        m2 = _R_MORE_PERSON.match(f[pos:])
        if not m2:
            break
        raw2 = orig[pos + m2.start("person"):pos + m2.end("person")]
        if not valid_person(raw2, explicit=explicit):
            break
        _add_person(F, bucket, raw2, ev, conf, rule, explicit=explicit)
        pos += m2.end()


# ---------------------------------------------------------------------------
# Main title extractor
# ---------------------------------------------------------------------------

def extract_title(title: str) -> dict:
    orig = unicodedata.normalize("NFC", title or "")
    f = fold(orig)
    F = new_findings()
    if not f.strip():
        return F

    # ---- commentary: "with (the) commentary of/by <person>" ----
    for m in R_WITH_COMM_OF.finditer(f):
        ev = _orig(orig, m)
        _set_commentary(F, "high", ev, "with_commentary_of")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "commentators", p, ev, "high", "with_commentary_of", explicit=True)
        _add_base(F, m.start(), orig[:m.start()], "high", "with_commentary_of")
        w = _find_on_work(f, m.start())
        if w and not clean_base(orig[:m.start()]):
            F["explicit_base"] = (w, "high", "with_commentary_of")

    # ---- commentary: "with ... commentary" (no person) ----
    for m in R_WITH_COMM.finditer(f):
        ev = _orig(orig, m)
        _set_commentary(F, "high", ev, "with_commentary")
        _add_base(F, m.start(), orig[:m.start()], "high", "with_commentary")

    # ---- commentary: "commentary of/by <person>" ----
    for m in R_COMM_OF.finditer(f):
        ev = _orig(orig, m)
        _set_commentary(F, "high", ev, "commentary_of")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "commentators", p, ev, "high", "commentary_of", explicit=True)
        _add_base(F, m.start(), orig[:m.start()], "high", "commentary_of")
        w = _find_on_work(f, m.start())
        if w and not clean_base(orig[:m.start()]):
            F["explicit_base"] = (w, "high", "commentary_of")

    # ---- commentary: "commentary on <work>" ----
    for m in R_COMM_ON.finditer(f):
        ev = _orig(orig, m)
        _set_commentary(F, "high", ev, "commentary_on")
        w = trim_work(m.group("work"))
        if w:
            F["explicit_base"] = (w, "high", "commentary_on")

    # ---- commentary: "<person> bhashya/tika/..." ----
    for m in R_PERSON_SUFFIX.finditer(f):
        suffix = m.group("suffix")
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if " with " in raw_person.lower():
            continue
        if suffix in STRONG_SET:
            if valid_person(raw_person, explicit=False, commentator_only=True):
                _set_commentary(F, "high", ev, "person_suffix")
                _add_person(F, "commentators", raw_person, ev, "medium", "person_suffix",
                            explicit=False, commentator_only=True)
                _add_base(F, m.start(), orig[:m.start()], "high", "person_suffix")
                w = _find_on_work(f, m.start())
                if w and not clean_base(orig[:m.start()]):
                    F["explicit_base"] = (w, "medium", "person_suffix")
            else:
                split = _split_known_suffix(raw_person)
                if split:
                    person_part, prefix_part = split
                    _set_commentary(F, "high", ev, "person_suffix")
                    _add_person(F, "commentators", person_part, ev, "medium", "person_suffix",
                                explicit=False, commentator_only=True)
                    base_end = m.start("person") + len(prefix_part)
                    _add_base(F, m.start(), orig[:base_end], "high", "person_suffix")
                else:
                    # commentary work name without a person, e.g. "Brahma Sutra Bhashya"
                    _set_commentary(F, "high", ev, "person_suffix")
                    _add_base(F, m.start(), orig[:m.start()], "high", "person_suffix")
                    w = _find_on_work(f, m.start())
                    if w and not clean_base(orig[:m.start()]):
                        F["explicit_base"] = (w, "medium", "person_suffix")
        else:
            if " with " in raw_person.lower():
                continue
            pd = person_display(raw_person)
            if pd and pd[2] and valid_person(raw_person, explicit=False, commentator_only=True):
                _set_commentary(F, "medium", ev, "person_suffix_weak")
                _add_person(F, "commentators", raw_person, ev, "medium", "person_suffix_weak",
                            explicit=False, commentator_only=True)
                _add_base(F, m.start(), orig[:m.start()], "medium", "person_suffix_weak")

    # ---- special commentary works ----
    if re.search(r"\b(?:sri|shri)\s+bhashya\b|\bsribhashya\b|\bshri\s+bhashya\b", f):
        _set_commentary(F, "high", "Sri Bhashya", "special_sri_bhashya")
        _add_person(F, "commentators", "Ramanuja", "Sri Bhashya", "medium", "special_sri_bhashya", explicit=True)
        if not clean_base(orig[:R_WITH_COMM.search(f).start()] if R_WITH_COMM.search(f) else ""):
            F["explicit_base"] = ("Brahma Sutras", "medium", "special_sri_bhashya")
    if re.search(r"\bmaha\s*bhashya\b", f):
        _set_commentary(F, "high", "Mahabhashya", "special_mahabhashya")
        _add_person(F, "commentators", "Patanjali", "Mahabhashya", "medium", "special_mahabhashya", explicit=True)
        F["explicit_base"] = ("Ashtadhyayi", "medium", "special_mahabhashya")
    if re.search(r"\byoga\s*bhashya\b", f):
        _set_commentary(F, "high", "Yoga Bhashya", "special_yoga_bhashya")
        _add_person(F, "commentators", "Vyasa", "Yoga Bhashya", "medium", "special_yoga_bhashya", explicit=True)
        F["explicit_base"] = ("Yoga Sutras", "medium", "special_yoga_bhashya")
    if re.search(r"\bshariraka\s+bhashya\b|\bsariraka\s+bhashya\b", f):
        _set_commentary(F, "high", "Shariraka Bhashya", "special_shariraka_bhashya")
        _add_person(F, "commentators", "Shankara", "Shariraka Bhashya", "medium", "special_shariraka_bhashya", explicit=True)
        F["explicit_base"] = ("Brahma Sutras", "medium", "special_shariraka_bhashya")

    # ---- savyakhya / satika / bhashantar ----
    for m in R_SAVYAKHYA.finditer(f):
        ev = _orig(orig, m)
        if "bhashantar" in m.group(0):
            _set_translation(F, "medium", ev, "bhashantar")
        else:
            _set_commentary(F, "medium", ev, "savyakhya")
        _add_base(F, m.start(), orig[:m.start()], "medium", "savyakhya")

    # ---- bare sahit / sametani (only when prefix looks like a work) ----
    for m in R_SAHIT.finditer(f):
        prefix_f = f[:m.start()]
        prefix_clean = clean_base(orig[:m.start()])
        if not prefix_clean:
            continue
        toks = set(re.findall(r"[a-z]+|[\u0900-\u097f]+", prefix_f))
        if (toks & WORK_HINT_WORDS) or match_work(prefix_f):
            ev = _orig(orig, m)
            _set_commentary(F, "medium", ev, "sahit")
            _add_base(F, m.start(), orig[:m.start()], "medium", "sahit")

    # ---- Devanagari commentary ----
    for m in R_DEV_COMM.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=False, commentator_only=True):
            _set_commentary(F, "high", ev, "dev_commentary")
            _add_person(F, "commentators", raw_person, ev, "medium", "dev_commentary",
                        explicit=False, commentator_only=True)
            _add_base(F, m.start(), orig[:m.start()], "high", "dev_commentary")
        else:
            _set_commentary(F, "high", ev, "dev_commentary")
            _add_base(F, m.start(), orig[:m.start()], "high", "dev_commentary")
    for m in R_DEV_COMPOUND.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=False, commentator_only=True):
            _set_commentary(F, "high", ev, "dev_compound")
            _add_person(F, "commentators", raw_person, ev, "medium", "dev_compound",
                        explicit=False, commentator_only=True)
            _add_base(F, m.start(), orig[:m.start()], "high", "dev_compound")
    for m in R_DEV_SAHIT.finditer(f):
        ev = _orig(orig, m)
        _set_commentary(F, "medium", ev, "dev_sahit")
        _add_base(F, m.start(), orig[:m.start()], "medium", "dev_sahit")

    # ---- Devanagari translation ----
    for m in R_DEV_TRANS_BY.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _set_translation(F, "medium", ev, "dev_translation_by")
            _add_person(F, "translators", raw_person, ev, "medium", "dev_translation_by", explicit=True)
            _add_base(F, m.start(), orig[:m.start()], "medium", "dev_translation_by")
    for m in R_DEV_TRANS.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "medium", ev, "dev_translation")
        _add_base(F, m.start(), orig[:m.start()], "medium", "dev_translation")

    # ---- translation: translated/translation ... by <persons> ----
    for m in R_TRANS_BY.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "high", ev, "translated_by")
        _add_base(F, m.start(), orig[:m.start()], "high", "translated_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "translators", p, ev, "high", "translated_by", explicit=True)

    # ---- translation: with ... translation (by <persons>) ----
    for m in R_TRANS_WITH.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "high", ev, "with_translation")
        _add_base(F, m.start(), orig[:m.start()], "high", "with_translation")
        if m.group("persons"):
            for p in split_persons_orig(_orig(orig, m, "persons")):
                _add_person(F, "translators", p, ev, "high", "with_translation", explicit=True)

    # ---- translation: translation of <work> ----
    for m in R_TRANS_OF.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "high", ev, "translation_of")
        w = trim_work(m.group("work"))
        if w:
            F["explicit_base"] = (w, "high", "translation_of")

    # ---- translation: translated from/into <lang> ----
    for m in R_TRANS_FROM.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "medium", ev, "translated_from")
        _add_base(F, m.start(), orig[:m.start()], "medium", "translated_from")
    for m in R_TRANS_INTO.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "medium", ev, "translated_into")
        _add_base(F, m.start(), orig[:m.start()], "medium", "translated_into")
    for m in R_ANUVAD_LATIN.finditer(f):
        ev = _orig(orig, m)
        _set_translation(F, "medium", ev, "anuvad")
        _add_base(F, m.start(), orig[:m.start()], "medium", "anuvad")

    # ---- editors / revisers ----
    for m in R_EDITED_TRANS_BY.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "edited_translated_by")
        _add_base(F, m.start(), orig[:m.start()], "high", "edited_translated_by")
        if "translated" in m.group(0):
            _set_translation(F, "high", ev, "edited_translated_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "editors", p, ev, "high", "edited_translated_by", explicit=True)
            if "translated" in m.group(0):
                _add_person(F, "translators", p, ev, "high", "edited_translated_by", explicit=True)
    for m in R_EDITED_BY.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "edited_by")
        _add_base(F, m.start(), orig[:m.start()], "high", "edited_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "editors", p, ev, "high", "edited_by", explicit=True)
    for m in R_EDITOR.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "editor")
        _add_base(F, m.start(), orig[:m.start()], "high", "editor")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "editors", p, ev, "high", "editor", explicit=True)
    for m in R_REVISED_BY.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "revised_by")
        _add_base(F, m.start(), orig[:m.start()], "high", "revised_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "editors", p, ev, "high", "revised_by", explicit=True)
    for m in R_COMPILED_BY.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "compiled_by")
        _add_base(F, m.start(), orig[:m.start()], "medium", "compiled_by")
        if "translated" in m.group(0):
            _set_translation(F, "medium", ev, "compiled_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "editors", p, ev, "medium", "compiled_by", explicit=True)
            if "translated" in m.group(0):
                _add_person(F, "translators", p, ev, "medium", "compiled_by", explicit=True)
    for m in R_DEV_EDITOR.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _add_rule(F, "dev_editor")
            _add_base(F, m.start(), orig[:m.start()], "high", "dev_editor")
            _add_person(F, "editors", raw_person, ev, "high", "dev_editor", explicit=True)
    for m in R_DEV_EDITED_BY.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _add_rule(F, "dev_edited_by")
            _add_base(F, m.start(), orig[:m.start()], "high", "dev_edited_by")
            _add_person(F, "editors", raw_person, ev, "high", "dev_edited_by", explicit=True)

    # ---- authors ----
    for m in R_WRITTEN_BY.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "written_by")
        _add_base(F, m.start(), orig[:m.start()], "high", "written_by")
        for p in split_persons_orig(_orig(orig, m, "persons")):
            _add_person(F, "authors", p, ev, "high", "written_by", explicit=True)
    for m in R_KRT.finditer(f):
        raw_person = _orig(orig, m, "person")
        if "(" in raw_person:
            raw_person = raw_person.rsplit("(", 1)[1].strip()
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _add_rule(F, "krta")
            _add_base(F, m.start(), orig[:m.start()], "medium", "krta")
            _add_person(F, "authors", raw_person, ev, "medium", "krta", explicit=True)
    for m in R_DEV_KRT.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _add_rule(F, "dev_krta")
            _add_base(F, m.start(), orig[:m.start()], "medium", "dev_krta")
            _add_person(F, "authors", raw_person, ev, "medium", "dev_krta", explicit=True)
    for m in R_DEV_KRT_BY.finditer(f):
        raw_person = _orig(orig, m, "person")
        ev = _orig(orig, m)
        if valid_person(raw_person, explicit=True):
            _add_rule(F, "dev_krta_by")
            _add_base(F, m.start(), orig[:m.start()], "medium", "dev_krta_by")
            _add_person(F, "authors", raw_person, ev, "medium", "dev_krta_by", explicit=True)
    for m in R_OF_AUTHOR.finditer(f):
        raw_person = _orig(orig, m, "person")
        if not valid_person(raw_person, explicit=False):
            continue
        ctx = f[max(0, m.start() - 45):m.start()]
        if re.search(
            r"(?:commentar|bhashya|bhasya|tika|teeka|tippani|vyakhya|vartika|dipika|vritti|panjika|"
            r"translat|edited|editor|edition|recension|version|text|texts|work|works|book|books|"
            r"copy|manuscript|mss|summary|digest|essence|study|studies|notes|index|glossary|"
            r"dictionary|grammar|life|history|story|stories|legend|legends|myth|myths|tale|tales|"
            r"teaching|teachings|doctrine|doctrines|philosophy|system|school|path|ways|hymn|hymns|"
            r"song|songs|prayer|prayers|praise|praises|glory|glories|name|names|sahit|sahita|"
            r"savyakhya|satik|sampadak|anuvad|bhashantar)\w*\s*$",
            ctx,
        ):
            continue
        pd = person_display(raw_person)
        if not pd or not pd[2] or pd[0] not in AUTHOR_KEYS:
            continue
        ev = _orig(orig, m)
        _add_rule(F, "of_author")
        _add_base(F, m.start(), orig[:m.start()], "medium", "of_author")
        _add_person(F, "authors", raw_person, ev, "medium", "of_author", explicit=False)
    for m in R_BY.finditer(f):
        ctx = f[max(0, m.start() - 45):m.start()]
        if re.search(
            r"(?:translat|edit|comment|bhashya|tika|vyakhya|compil|revis|publish|print|reprint|"
            r"foreword|preface|introduction|illustrat|draw|design|engrav|lithograph|issu|sponsor|"
            r"financ|assist|abridg|retold|render|prepar|collect|arrang|select|anuvad|sampadit|"
            r"sampadak|sahit|sahita|savyakhya|satik|द्वारा|अनुवाद|सम्पाद|संपाद)\w*\s*$"
            r"|\b(?:ed|eds|tr|trs|trans|transl|comp|comps|rev|reviser)\.?\s*$",
            ctx,
        ):
            continue
        ev = _orig(orig, m)
        persons = split_persons_orig(_orig(orig, m, "persons"))
        valid = [p for p in persons if valid_person(p, explicit=True)]
        if not valid:
            continue
        base_raw = orig[:m.start()]
        if not clean_base(base_raw):
            continue
        _add_rule(F, "by_author")
        _add_base(F, m.start(), base_raw, "medium", "by_author")
        for p in valid:
            _add_person(F, "authors", p, ev, "medium", "by_author", explicit=True)

    # ---- part_of ----
    for m in R_PART_OF.finditer(f):
        ev = _orig(orig, m)
        w = trim_work(m.group("work"))
        if w:
            _add_rule(F, "part_of")
            _add_part_of(F, w, ev, "high", "part_of")
            _add_base(F, m.start(), orig[:m.start()], "high", "part_of")
    for m in R_SARGA_OF.finditer(f):
        ev = _orig(orig, m)
        w = trim_work(m.group("work"))
        if w:
            _add_rule(F, "sarga_of")
            _add_part_of(F, w, ev, "medium", "sarga_of")
    for m in R_CANTO_OF.finditer(f):
        ev = _orig(orig, m)
        w = trim_work(m.group("work"))
        if w:
            _add_rule(F, "canto_of")
            _add_part_of(F, w, ev, "medium", "canto_of")
    for m in R_PART_N.finditer(f):
        prefix = orig[:m.start()]
        rb = resolve_base(prefix)
        if not rb:
            continue
        ev = _orig(orig, m)
        _add_rule(F, "part_n")
        display, key, raw_clean = rb
        for p in F["part_of"]:
            if p["key"] == key:
                break
        else:
            F["part_of"].append({"key": key, "name": display, "raw": raw_clean, "evidence": ev,
                                 "conf": "medium", "rule": "part_n"})
        _add_base(F, m.start(), prefix, "medium", "part_n")
    for m in R_RAM_KANDA.finditer(f):
        ev = _orig(orig, m)
        whole = "Ramcharitmanas" if ("ramcharit" in f or "tulsidas" in f or "tulsi" in f) else "Ramayana"
        _add_rule(F, "ramayana_kanda")
        _add_part_of(F, whole, ev, "medium", "ramayana_kanda")
    for m in R_MBH_PARVA.finditer(f):
        ev = _orig(orig, m)
        _add_rule(F, "mahabharata_parva")
        _add_part_of(F, "Mahabharata", ev, "medium", "mahabharata_parva")

    return F


def pick_base(F: dict, title: str) -> tuple[str, str, str, str] | None:
    """Choose the base work: returns (display, key, raw_clean, rule) or None."""
    cands = []
    if F.get("explicit_base"):
        raw, conf, rule = F["explicit_base"]
        cands.append((-_conf_rank(conf), 0, 0, raw, rule))
    for start, raw, conf, rule in F["base_candidates"]:
        cands.append((-_conf_rank(conf), 1, start, raw, rule))
    for _negconf, _prio, _start, raw, rule in sorted(cands, key=lambda x: (x[0], x[1], x[2])):
        rb = resolve_base(raw)
        if rb:
            return rb[0], rb[1], rb[2], rule
    mw = match_work(fold(title or ""))
    if mw:
        return mw[1], mw[0], mw[1], "title_work_match"
    return None
