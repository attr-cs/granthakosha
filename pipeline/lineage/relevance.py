"""Conservative relevance check: does an item belong to the Hindu / Vedic corpus?

Used to keep lineage edges for non-Hindu books out of the Granthakosha graph.
Applied to general libraries (Internet Archive, Wikisource); dedicated Hindu/Vedic
corpora (GRETIL, SARIT, Sanskrit Documents, Gita Supersite, Valmiki Ramayana,
Vedic Scriptures, Vedabase, Bhagavad-Gita.org, Mahabharata, Sacred-texts, etc.)
bypass this check.
"""
from __future__ import annotations

import re

from patterns import fold

# Multi-word / distinctive terms (word-boundary matched on folded text).
_EN_TERMS = [
    "hindu", "hinduism", "hindoo", "hindus", "hindoos", "sanatan", "sanatana", "sanatani",
    "veda", "vedas", "vedic", "vedanta", "vedang", "vedanga", "vedas",
    "upanishad", "upanishads", "upanisad", "upanisads",
    "purana", "puranas", "puranam", "upapurana", "upapuranas", "sthala purana",
    "ramayana", "ramayan", "ramcharitmanas", "ramcharit manas", "tulsidas", "tulsi das",
    "mahabharata", "mahabharat", "harivamsha", "harivamsa", "harivamsh",
    "bhagavad gita", "bhagavadgita", "bhagavad-geeta", "bhagwat gita", "bhagwad gita",
    "bhagavad", "bhagavata", "bhagavatam", "gita", "geeta",
    "brahma sutra", "brahmasutra", "brahma sutras", "yoga sutra", "yoga sutras", "yogasutra",
    "nyaya", "mimamsa", "samkhya", "sankhya", "vaisheshika", "vaisesika", "darshana", "darsana",
    "shankara", "sankara", "shankaracharya", "sankaracharya", "adi shankara",
    "ramanuja", "ramanujacharya", "madhva", "madhvacharya", "madhavacharya",
    "sayana", "sayanacharya", "sridhara", "abhinavagupta", "vallabha", "vallabhacharya",
    "nimbarka", "vedanta desika", "madhusudana", "baladeva", "vijnanabhikshu",
    "medhatithi", "kulluka", "govindaraja", "nilakantha", "appayya", "nagesha",
    "manu smriti", "manusmriti", "manava dharma shastra", "yajnavalkya", "narada smriti",
    "parashara smriti", "grihya sutra", "grihya sutras", "shrauta sutra", "shrauta sutras",
    "dharmashastra", "dharmasutra", "kalpa sutra", "sulba sutra", "shiksha", "nirukta",
    "chandas", "jyotisha", "jyotish", "vyakarana", "panini", "ashtadhyayi", "mahabhashya",
    "patanjali", "kalidasa", "raghuvamsha", "kumarasambhava", "meghaduta", "shakuntala",
    "abhijnana", "kavya", "mahakavya", "nataka", "natakam", "bharavi", "magha",
    "shishupalavadha", "naishadha", "kiratarjuniya", "bhattikavya", "surdas", "mirabai",
    "kabir", "chaitanya", "bhakti", "bhajan", "bhajans", "kirtan", "kirtana",
    "stotra", "stotras", "stotram", "stuti", "sahasranama", "sahasranamam", "sahasranam",
    "ashtottara", "astottara", "namavali", "ashtakam", "astakam", "kavach", "kavacha",
    "kavacham", "chalisa", "aarti", "arati", "suprabhatam", "pancharatna",
    "devi mahatmya", "durga saptashati", "durgasaptashati", "chandi path", "lalita sahasranama",
    "vishnu sahasranama", "purusha sukta", "narayana sukta", "rudram", "sri rudram",
    "gayatri", "sandhya", "sandhyavandana", "yajna", "yajnas", "yaga", "homa", "havan",
    "puja", "pujas", "pooja", "vrata", "vrat", "vratas", "samskara", "samskaras",
    "shraddha", "sraddha", "pinda", "tarpana", "mantra", "mantras", "japa", "mudra",
    "yantra", "yantras", "chakra", "chakras", "kundalini", "nadi", "moksha", "mukti",
    "karma", "karmas", "dharma", "dharm", "adharma", "samsara", "maya", "atman", "atma",
    "brahman", "paramatman", "ishvara", "isvara", "bhagavan", "bhagwan", "deva", "devas",
    "devi", "devis", "asura", "asuras", "rakshasa", "rakshasas", "naga", "nagas",
    "gandharva", "apsara", "pitr", "pitrs", "pitri", "devaloka", "svarga", "naraka",
    "kailash", "kailasa", "meru", "ganga", "ganges", "yamuna", "sarasvati", "saraswati",
    "godavari", "narmada", "kaveri", "cauvery", "himalaya", "himalayas", "sindhu", "prayag",
    "haridwar", "hardwar", "rishikesh", "badrinath", "kedarnath", "amarnath", "somnath",
    "puri", "konark", "khajuraho", "ajanta", "ellora", "elephanta", "mahabalipuram",
    "sanskrit", "samskrit", "sanskriti", "devanagari", "devanagri", "iast",
    "bharat", "bharatiya", "indology", "indological", "indian philosophy", "indian religion",
    "indian literature", "indian epic", "indian epics", "hindu philosophy", "hindu religion",
    "hindu literature", "hindu scriptures", "hindu mythology", "hindu epics", "hindu law",
    "hindu customs", "hindu rites", "hindu rituals", "hindu festivals", "hindu calendar",
    "panchang", "panchanga", "tithi", "nakshatra", "rashi", "rasi", "horoscope", "kundali",
    "janam", "muhurta", "muhurt", "parihar", "graha", "navagraha", "surya", "chandra",
    "mangal", "budh", "brihaspati", "shukra", "shani", "rahu", "ketu",
    "rishi", "rishis", "muni", "munis", "sadhu", "sanyasi", "sannyasi", "yogi", "yogis",
    "guru", "gurus", "ashram", "ashrama", "temple", "temples", "mandir", "tirtha", "tirthas",
    "kashi", "varanasi", "banaras", "ayodhya", "mathura", "vrindavan", "dwaraka", "dwarka",
    "jagannath", "tirupati", "madurai", "kanchipuram", "sringeri", "ramanand", "nimbarka",
    "basava", "basavanna", "lingayat", "virashaiva", "aryan", "aryans", "indus", "harappa",
    "mohenjo", "shloka", "sloka", "shlokas", "slokas", "sukta", "suktam", "suktam",
    "namas", "namah", "shanti", "puranic", "upanishadic", "smarta", "smartism", "shrauta",
    "grihastha", "sannyasa", "vanaprastha", "brahmacharya", "siddhanta", "tattva",
    "prakarana", "alankara", "vakyapadiya", "siddhantakaumudi", "amarkosha", "kosha",
    "smriti", "smrti", "shastra", "shastras", "sastra", "agama", "agamas", "tantra",
    "tantras", "tantric", "shaiva", "saiva", "shaivism", "saivism", "vaishnava", "vaisnava",
    "vaishnavism", "vaisnavism", "shakta", "sakta", "shaktism", "pancharatra", "vaikhanasa",
    "kashmir shaivism", "pratyabhijna", "spanda", "tantraloka", "kularnava", "mahanirvana",
    "vijnana bhairava", "hatha yoga", "yoga vasishtha", "yoga vasistha", "panchatantra",
    "hitopadesha", "bhaja govindam", "vivekachudamani", "atma bodha", "aparokshanubhuti",
    "vedanta sara", "panchadashi", "sarva darshana samgraha", "tarka samgraha",
    "vedanta paribhasha", "shiva sutra", "shiva sutras", "devi bhagavata", "vishnu purana",
    "shiva purana", "skanda purana", "padma purana", "garuda purana", "markandeya purana",
    "agni purana", "matsya purana", "kurma purana", "linga purana", "varaha purana",
    "vamana purana", "narada purana", "brahmanda purana", "brahma purana", "brahma vaivarta",
    "bhavishya purana", "vayu purana", "satapatha brahmana", "shatapatha brahmana",
    "aitareya brahmana", "taittiriya samhita", "vajasaneyi samhita", "rigveda", "rig veda",
    "yajurveda", "yajur veda", "samaveda", "sama veda", "atharvaveda", "atharva veda",
    "shukla yajurveda", "krishna yajurveda", "white yajurveda", "black yajurveda",
    "sacred books of the east", "gita rahasya", "gita govinda", "saundarya lahiri",
    "saundarya lahari", "shiva tandava", "shiva mahimna", "vishnu sahasranama",
    "bhagavata purana", "bhagavata", "srimad bhagavata", "srimad bhagavatam",
]

_SA_TERMS = [
    "वेद", "वेदों", "वेदः", "वेदम्", "वेदांग", "वेदाङ्ग", "उपनिषद", "उपनिषद्", "उपनिषदों",
    "पुराण", "पुराणों", "पुराणम्", "रामायण", "रामायणम्", "महाभारत", "महाभारतम्", "हरिवंश",
    "गीता", "गीताजी", "भगवद्गीता", "श्रीमद्भगवद्गीता", "भागवत", "श्रीमद्भागवत", "भागवतम्",
    "ब्रह्मसूत्र", "योगसूत्र", "न्याय", "मीमांसा", "सांख्य", "साङ्ख्य", "वैशेषिक", "वेदान्त",
    "वेदांत", "दर्शन", "शंकर", "शंकराचार्य", "शांकर", "शांकराचार्य", "रामानुज", "रामानुजाचार्य",
    "माध्व", "माध्वाचार्य", "मध्वाचार्य", "सायण", "सायणाचार्य", "श्रीधर", "अभिनवगुप्त", "वल्लभ",
    "निम्बार्क", "मधुसूदन", "बलदेव", "विज्ञानभिक्षु", "मेधातिथि", "कुल्लूक", "गोविन्दराज",
    "नीलकण्ठ", "अप्पय्य", "नागेश", "मनुस्मृति", "मानवधर्मशास्त्र", "याज्ञवल्क्य", "नारदस्मृति",
    "पराशरस्मृति", "गृह्यसूत्र", "श्रौतसूत्र", "धर्मशास्त्र", "धर्मसूत्र", "कल्पसूत्र", "शिक्षा",
    "निरुक्त", "छन्दस्", "छन्द", "ज्योतिष", "व्याकरण", "पाणिनि", "अष्टाध्यायी", "महाभाष्य",
    "पतञ्जलि", "कालिदास", "रघुवंश", "कुमारसम्भव", "मेघदूत", "शाकुन्तल", "अभिज्ञान", "काव्य",
    "नाटक", "माघ", "शिशुपालवध", "नैषध", "किरातार्जुनीय", "भट्टिकाव्य", "सूरदास", "मीराबाई",
    "कबीर", "चैतन्य", "भक्ति", "भजन", "कीर्तन", "स्तोत्र", "स्तोत्रम्", "स्तुति", "सहस्रनाम",
    "अष्टोत्तर", "नामावली", "अष्टकम", "कवच", "कवचम्", "चालीसा", "आरती", "सुप्रभातम",
    "दुर्गासप्तशती", "देवीमाहात्म्य", "चण्डीपाठ", "ललितासहस्रनाम", "विष्णुसहस्रनाम", "पुरुषसूक्त",
    "नारायणसूक्त", "रुद्रम्", "गायत्री", "सन्ध्या", "संध्या", "यज्ञ", "यजन", "होम", "हवन",
    "पूजा", "पूजन", "व्रत", "संस्कार", "श्राद्ध", "पिण्ड", "तर्पण", "मन्त्र", "मंत्र", "जप",
    "मुद्रा", "यंत्र", "चक्र", "कुण्डलिनी", "नाडी", "मोक्ष", "मुक्ति", "कर्म", "धर्म", "अधर्म",
    "संसार", "माया", "आत्मन्", "आत्मा", "ब्रह्मन्", "ब्रह्म", "परमात्मन्", "ईश्वर", "भगवान",
    "देव", "देवता", "देवी", "असुर", "राक्षस", "नाग", "गन्धर्व", "अप्सरा", "पितृ", "देवलोक",
    "स्वर्ग", "नरक", "कैलाश", "मेरु", "गङ्गा", "गंगा", "यमुना", "सरस्वती", "गोदावरी", "नर्मदा",
    "कावेरी", "हिमालय", "सिन्धु", "प्रयाग", "हरिद्वार", "ऋषिकेश", "बद्रीनाथ", "केदारनाथ",
    "सोमनाथ", "पुरी", "कोणार्क", "खजुराहो", "अजन्ता", "एलोरा", "महाबलिपुरम", "संस्कृत",
    "संस्कृतम्", "देवनागरी", "हिन्दू", "हिंदू", "सनातन", "भारत", "भारतीय", "ऋषि", "मुनि",
    "साधु", "संन्यासी", "योगी", "गुरु", "आश्रम", "मन्दिर", "मंदिर", "तीर्थ", "काशी", "वाराणसी",
    "अयोध्या", "मथुरा", "वृन्दावन", "द्वारका", "जगन्नाथ", "तिरुपति", "श्लोक", "सूक्त", "सूक्तम्",
    "नमः", "शान्ति", "पौराणिक", "वैदिक", "स्मृति", "शास्त्र", "आगम", "तन्त्र", "तंत्र", "शैव",
    "वैष्णव", "शाक्त", "पाञ्चरात्र", "सिद्धान्त", "तत्त्व", "प्रकरण", "अलंकार", "वाक्यपदीय",
    "सिद्धान्तकौमुदी", "अमरकोश", "कोश", "रामचरितमानस", "रामचरित", "तुलसीदास", "सूरदास",
    "मीराबाई", "कबीर", "चैतन्य", "रामानन्द", "निम्बार्क", "वल्लभ", "बसव", "लिङ्गायत", "वीरशैव",
    "आर्य", "सिन्धु", "हड़प्पा", "मोहनजोदड़ो", "भजन", "कीर्तन", "रामायणी", "गीतारहस्य",
    "गीतगोविन्द", "सौन्दर्यलहरी", "शिवताण्डव", "शिवमहिम्न", "भजगोविन्दम्", "विवेकचूडामणि",
    "आत्मबोध", "अपरोक्षानुभूति", "वेदान्तसार", "पञ्चदशी", "सर्वदर्शनसंग्रह", "तर्कसंग्रह",
    "वेदान्तपरिभाषा", "शिवसूत्र", "देवीभागवत", "विष्णुपुराण", "शिवपुराण", "स्कन्दपुराण",
    "पद्मपुराण", "गरुडपुराण", "मार्कण्डेयपुराण", "अग्निपुराण", "मत्स्यपुराण", "कूर्मपुराण",
    "लिङ्गपुराण", "वराहपुराण", "वामनपुराण", "नारदपुराण", "ब्रह्माण्डपुराण", "ब्रह्मपुराण",
    "ब्रह्मवैवर्तपुराण", "भविष्यपुराण", "वायुपुराण", "शतपथब्राह्मण", "ऐतरेयब्राह्मण",
    "तैत्तिरीयसंहिता", "वाजसनेयिसंहिता", "ऋग्वेद", "यजुर्वेद", "सामवेद", "अथर्ववेद",
    "शुक्लयजुर्वेद", "कृष्णयजुर्वेद", "शतपथ", "ऐतरेय", "कौषीतकि", "छान्दोग्य", "बृहदारण्यक",
    "तैत्तिरीय", "मुण्डक", "माण्डूक्य", "प्रश्न", "कठ", "केन", "ईश", "ईशावास्य", "श्वेताश्वतर",
    "मैत्रायणी", "जाबाल", "पैंगल", "गोपथ", "वज्रसूची", "महानारायण", "नृसिंहतापनी", "रामतापनी",
]

_FOLDED_EN = [fold(t) for t in _EN_TERMS]
_EN_SINGLE = {t for t in _FOLDED_EN if " " not in t}
_EN_MULTI = [(t, tuple(t.split())) for t in _FOLDED_EN if " " in t]
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SA_RE = re.compile("|".join(re.escape(t) for t in sorted(_SA_TERMS, key=len, reverse=True)))


_FILTERED_SOURCES = {"internet_archive", "wikisource"}


def is_relevant(source: str, title: str, description: str = "", subject: str = "") -> bool:
    if source and source not in _FILTERED_SOURCES:
        return True
    blob = " ".join([title or "", description or "", subject or ""])
    if not blob.strip():
        return False
    if _SA_RE.search(blob):
        return True
    folded = fold(blob)
    toks = set(_TOKEN_RE.findall(folded))
    if _EN_SINGLE.intersection(toks):
        return True
    for _term, parts in _EN_MULTI:
        if all(p in toks for p in parts):
            return True
    return False
