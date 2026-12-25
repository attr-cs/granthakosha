"""Cosmogony relations, part A: Trimurti, Devi, avatars, Brahma's sons, Prajapatis, Daksha's daughters, Kasyapa's wives."""
from common import R

RELATIONS_A = []


def add(*rows):
    RELATIONS_A.extend(rows)


# ---------------------------------------------------------------- Trimurti & consorts
add(
    R("vishnu", "lakshmi", "spouse_of", "sb:4.1.4", "high"),
    R("brahma", "saraswati", "spouse_of", "vp:1.8|Brahma's consort Saraswati (cf. SB 3.12.28, where Vak is born from Brahma's body)", "medium"),
    R("brahma", "vak", "father_of", "sb:3.12.28", "high"),
    R("shiva", "sati", "spouse_of", "sb:4.1.65", "high"),
    R("shiva", "parvati", "spouse_of", "sb:4.7.59", "high"),
    R("shiva", "parvati", "spouse_of", "ram:1.35.21|Himavan gave his daughter Uma to Rudra", "high"),
    R("shiva", "ganga", "spouse_of", "wiki:Ganga_(goddess)|In tradition Ganga is both held in Shiva's locks and regarded as his consort (Shiva Purana, Mahabharata)", "medium"),
    R("rudra", "rudranis", "spouse_of", "sb:3.12.13", "high"),
    R("shiva", "virabhadra", "created_by", "sb:4.5.2", "high"),
    R("shiva", "virabhadra", "father_of", "sb:4.5.4|Because you are born from my body, you are the chief of all my associates", "high"),
    R("rudra", "ganas", "father_of", "sb:3.12.15", "medium"),
    R("parvati", "ganesha", "mother_of", "shiva:rudra-samhita-kumara-khanda.13-18|Parvati fashioned Ganesha from her own body and he became her son", "medium"),
    R("shiva", "ganesha", "father_of", "shiva:rudra-samhita-kumara-khanda.13-18|Shiva accepts Ganesha as his son and makes him chief of the ganas", "medium"),
    R("shiva", "kartikeya", "father_of", "ram:1.36.16-18|Shiva discharged his seed, which Agni received and from which Kumara was born", "high"),
    R("agni", "kartikeya", "father_of", "sb:6.6.14", "high"),
    R("krittika", "kartikeya", "mother_of", "sb:6.6.14", "high"),
    R("ganga", "kartikeya", "mother_of", "ram:1.37.12-17|Fire-god placed Shiva's seed in Ganga; Ganga ejected the embryo", "high"),
    R("krittika", "kartikeya", "mother_of", "ram:1.37.23-25|The Krittika stars suckled the boy and he was named Kartikeya", "high"),
    R("parvati", "kartikeya", "mother_of", "wiki:Kartikeya|Later tradition calls Kartikeya the son of Shiva and Parvati; Ramayana 1.36.6 states Shiva had no son in Uma", "low"),
    R("ganesha", "siddhi-ganesha", "spouse_of", "shiva:rudra-samhita-kumara-khanda.20|Vishvarupa Prajapati's daughter Siddhi was married to Ganesha", "medium"),
    R("ganesha", "buddhi", "spouse_of", "shiva:rudra-samhita-kumara-khanda.20|Vishvarupa Prajapati's daughter Buddhi was married to Ganesha", "medium"),
    R("vishvarupa-prajapati", "siddhi-ganesha", "father_of", "shiva:rudra-samhita-kumara-khanda.20|Vishvarupa Prajapati had two daughters, Siddhi and Buddhi", "medium"),
    R("vishvarupa-prajapati", "buddhi", "father_of", "shiva:rudra-samhita-kumara-khanda.20|Vishvarupa Prajapati had two daughters, Siddhi and Buddhi", "medium"),
    R("siddhi-ganesha", "kshema", "mother_of", "shiva:rudra-samhita-kumara-khanda.20|From Siddhi, Ganesha's wife, was born a son named Kshema", "medium"),
    R("buddhi", "labha", "mother_of", "shiva:rudra-samhita-kumara-khanda.20|From Buddhi was born a son named Labha", "medium"),
    R("ganesha", "kshema", "father_of", "shiva:rudra-samhita-kumara-khanda.20|From Siddhi, Ganesha's wife, was born a son named Kshema", "medium"),
    R("ganesha", "labha", "father_of", "shiva:rudra-samhita-kumara-khanda.20|From Buddhi was born a son named Labha", "medium"),
    R("shilada", "nandi", "father_of", "wiki:Nandi_(mythology)|The Shiva Purana makes Nandi the son of the sage Shilada", "medium"),
)

# ---------------------------------------------------------------- Avatars of Vishnu
AVATARS_HIGH = [
    "kumaras", "varaha", "narada", "nara", "narayana", "kapila", "dattatreya", "yajna",
    "rishabha", "prithu", "matsya", "kurma", "dhanvantari", "mohini", "narasimha", "vamana",
    "parashurama", "vyasa", "rama", "balarama", "krishna", "buddha", "kalki",
    "vaikuntha", "ajita", "hari-manvantara", "satyasena", "vibhu", "sarvabhauma",
    "rishabha-manvantara", "vishvaksena", "dharmasetu", "svadhama", "yogeshvara", "brihadbhanu",
]
AVATAR_VERSE = {
    "kumaras": "1.3.6", "varaha": "1.3.7", "narada": "1.3.8", "nara": "1.3.9", "narayana": "1.3.9",
    "kapila": "1.3.10", "dattatreya": "1.3.11", "yajna": "1.3.12", "rishabha": "1.3.13", "prithu": "1.3.14",
    "matsya": "1.3.15", "kurma": "1.3.16", "dhanvantari": "1.3.17", "mohini": "1.3.17", "narasimha": "1.3.18",
    "vamana": "1.3.19", "parashurama": "1.3.20", "vyasa": "1.3.21", "rama": "1.3.22", "balarama": "1.3.23",
    "krishna": "1.3.23", "buddha": "1.3.24", "kalki": "1.3.25",
    "vaikuntha": "8.5.4", "ajita": "8.5.9", "hari-manvantara": "8.1.30", "satyasena": "8.1.25", "vibhu": "8.1.21",
    "sarvabhauma": "8.13.17", "rishabha-manvantara": "8.13.20", "vishvaksena": "8.13.23", "dharmasetu": "8.13.26",
    "svadhama": "8.13.29", "yogeshvara": "8.13.32", "brihadbhanu": "8.13.35",
}
for a in AVATARS_HIGH:
    add(R(a, "vishnu", "incarnation_of", "sb:" + AVATAR_VERSE[a], "high"))
add(
    R("hayagriva", "vishnu", "incarnation_of", "sb:2.7.11", "high"),
    R("hamsa", "vishnu", "incarnation_of", "wiki:Vishnu|The swan incarnation of Vishnu", "medium"),
    R("balarama", "shesha", "incarnation_of", "sb:1.14.35-36|Balarama, the primeval Lord Ananta", "high"),
    R("shesha", "vishnu", "incarnation_of", "sb:5.25.1|Ananta is an expansion of Lord Vishnu", "high"),
    R("mohini", "vishnu", "incarnation_of", "sb:8.8.41-46", "high"),
    R("dhanvantari", "vishnu", "incarnation_of", "sb:8.8.34", "high"),
    R("vamana", "kirti", "spouse_of", "sb:6.18.8", "high"),
    R("vamana", "brihatsloka", "father_of", "sb:6.18.8", "high"),
    R("kirti", "brihatsloka", "mother_of", "sb:6.18.8", "high"),
    R("kapila", "kardama", "son_of", "sb:2.7.3", "high"),
    R("kapila", "devahuti", "son_of", "sb:2.7.3", "high"),
    R("nabhi", "rishabha", "father_of", "sb:1.3.13", "high"),
    R("merudevi", "rishabha", "mother_of", "sb:1.3.13", "high"),
    R("vena", "prithu", "father_of", "sb:4.15.21", "high"),
    R("yajna", "ruci", "son_of", "sb:4.1.4", "high"),
    R("yajna", "akuti", "son_of", "sb:4.1.4", "high"),
    R("yajna", "dakshina", "spouse_of", "sb:4.1.6", "high"),
    R("atri", "dattatreya", "father_of", "sb:4.1.15", "high"),
    R("anasuya", "dattatreya", "mother_of", "sb:4.1.15", "high"),
    R("atri", "durvasa", "father_of", "sb:4.1.15", "high"),
    R("anasuya", "durvasa", "mother_of", "sb:4.1.15", "high"),
    R("dharma", "nara", "father_of", "sb:4.1.49-52", "high"),
    R("murti", "nara", "mother_of", "sb:4.1.49-52", "high"),
    R("dharma", "narayana", "father_of", "sb:4.1.49-52", "high"),
    R("murti", "narayana", "mother_of", "sb:4.1.49-52", "high"),
    R("nara", "narayana", "sibling_of", "sb:4.1.49-52", "high"),
)

# ---------------------------------------------------------------- Brahma's sons and the Prajapatis
add(
    R("brahma", "kumaras", "father_of", "sb:3.12.4", "high"),
    R("brahma", "sanaka", "father_of", "sb:3.12.4", "high"),
    R("brahma", "sanandana", "father_of", "sb:3.12.4", "high"),
    R("brahma", "sanatana", "father_of", "sb:3.12.4", "high"),
    R("brahma", "sanatkumara", "father_of", "sb:3.12.4", "high"),
    R("brahma", "rudra", "father_of", "sb:3.12.10", "high"),
    R("brahma", "marici", "father_of", "sb:3.12.22", "high"),
    R("brahma", "atri", "father_of", "sb:3.12.22", "high"),
    R("brahma", "angira", "father_of", "sb:3.12.22", "high"),
    R("brahma", "pulastya", "father_of", "sb:3.12.22", "high"),
    R("brahma", "pulaha", "father_of", "sb:3.12.22", "high"),
    R("brahma", "kratu", "father_of", "sb:3.12.22", "high"),
    R("brahma", "bhrigu", "father_of", "sb:3.12.22", "high"),
    R("brahma", "vasishtha", "father_of", "sb:3.12.22", "high"),
    R("brahma", "daksha", "father_of", "sb:3.12.22", "high"),
    R("brahma", "narada", "father_of", "sb:3.12.22", "high"),
    R("brahma", "kardama", "father_of", "sb:3.12.27", "high"),
    R("brahma", "dharma", "father_of", "sb:3.12.25", "high"),
    R("brahma", "adharma", "father_of", "sb:3.12.25", "high"),
    R("brahma", "svayambhuva-manu", "father_of", "sb:3.12.54", "high"),
    R("brahma", "shatarupa", "father_of", "sb:3.12.54", "high"),
    R("svayambhuva-manu", "shatarupa", "spouse_of", "sb:3.12.54", "high"),
    R("svayambhuva-manu", "priyavrata", "father_of", "sb:3.12.56", "high"),
    R("svayambhuva-manu", "uttanapada", "father_of", "sb:3.12.56", "high"),
    R("svayambhuva-manu", "akuti", "father_of", "sb:3.12.56", "high"),
    R("svayambhuva-manu", "devahuti", "father_of", "sb:3.12.56", "high"),
    R("svayambhuva-manu", "prasuti", "father_of", "sb:3.12.56", "high"),
    R("shatarupa", "priyavrata", "mother_of", "sb:3.12.56", "high"),
    R("shatarupa", "uttanapada", "mother_of", "sb:3.12.56", "high"),
    R("shatarupa", "akuti", "mother_of", "sb:3.12.56", "high"),
    R("shatarupa", "devahuti", "mother_of", "sb:3.12.56", "high"),
    R("shatarupa", "prasuti", "mother_of", "sb:3.12.56", "high"),
    R("priyavrata", "uttama-manu", "father_of", "sb:5.1.28", "high"),
    R("priyavrata", "tamasa-manu", "father_of", "sb:5.1.28", "high"),
    R("priyavrata", "raivata-manu", "father_of", "sb:5.1.28", "high"),
    R("uttanapada", "dhruva", "father_of", "sb:4.8.8", "high"),
    R("akuti", "ruci", "spouse_of", "sb:3.12.57", "high"),
    R("ruci", "yajna", "father_of", "sb:4.1.4", "high"),
    R("ruci", "dakshina", "father_of", "sb:4.1.5", "high"),
    R("akuti", "yajna", "mother_of", "sb:4.1.4", "high"),
    R("akuti", "dakshina", "mother_of", "sb:4.1.5", "high"),
    R("devahuti", "kardama", "spouse_of", "sb:3.12.57", "high"),
    R("kardama", "kapila", "father_of", "sb:3.24.19", "high"),
    R("devahuti", "kapila", "mother_of", "sb:2.7.3", "high"),
)

# Yajna and Dakshina's twelve sons (SB 4.1.7)
YAJNA_SONS = ["tosha", "pratosha", "santosha", "bhadra", "shanti-yajna", "idaspati", "idhma", "kavi-yajna", "vibhu-yajna", "svahna", "sudeva", "rocana-yajna"]
for s in YAJNA_SONS:
    add(R("yajna", s, "father_of", "sb:4.1.7", "high"), R("dakshina", s, "mother_of", "sb:4.1.7", "high"))

# Kardama and Devahuti's nine daughters (SB 3.24.22-24)
KARDAMA_DAUGHTERS = ["kala", "anasuya", "shraddha", "havirbhu", "gati", "kriya", "khyati", "urja", "shanti"]
for d in KARDAMA_DAUGHTERS:
    ref = "sb:3.24.24" if d == "shanti" else "sb:3.24.22-23"
    add(R("kardama", d, "father_of", ref, "high"), R("devahuti", d, "mother_of", ref, "high"))

add(
    R("kala", "marici", "spouse_of", "sb:4.1.13", "high"),
    R("marici", "kasyapa", "father_of", "sb:4.1.13", "high"),
    R("marici", "purnima", "father_of", "sb:4.1.13", "high"),
    R("kala", "kasyapa", "mother_of", "sb:4.1.13", "high"),
    R("kala", "purnima", "mother_of", "sb:4.1.13", "high"),
    R("purnima", "viraja", "mother_of", "sb:4.1.14", "high"),
    R("purnima", "vishvaga", "mother_of", "sb:4.1.14", "high"),
    R("purnima", "devakulya", "mother_of", "sb:4.1.14", "high"),
    R("anasuya", "atri", "spouse_of", "sb:4.1.15", "high"),
    R("atri", "chandra", "father_of", "sb:4.1.15", "high"),
    R("anasuya", "chandra", "mother_of", "sb:4.1.15", "high"),
    R("shraddha", "angira", "spouse_of", "sb:4.1.34", "high"),
    R("angira", "sinivali", "father_of", "sb:4.1.34", "high"),
    R("angira", "kuhu", "father_of", "sb:4.1.34", "high"),
    R("angira", "raka", "father_of", "sb:4.1.34", "high"),
    R("angira", "anumati", "father_of", "sb:4.1.34", "high"),
    R("shraddha", "sinivali", "mother_of", "sb:4.1.34", "high"),
    R("shraddha", "kuhu", "mother_of", "sb:4.1.34", "high"),
    R("shraddha", "raka", "mother_of", "sb:4.1.34", "high"),
    R("shraddha", "anumati", "mother_of", "sb:4.1.34", "high"),
    R("angira", "utathya", "father_of", "sb:4.1.35", "high"),
    R("angira", "brihaspati", "father_of", "sb:4.1.35", "high"),
    R("shraddha", "utathya", "mother_of", "sb:4.1.35", "high"),
    R("shraddha", "brihaspati", "mother_of", "sb:4.1.35", "high"),
    R("havirbhu", "pulastya", "spouse_of", "sb:4.1.36", "high"),
    R("pulastya", "agastya", "father_of", "sb:4.1.36", "high"),
    R("pulastya", "vishravas", "father_of", "sb:4.1.36", "high"),
    R("havirbhu", "agastya", "mother_of", "sb:4.1.36", "high"),
    R("havirbhu", "vishravas", "mother_of", "sb:4.1.36", "high"),
    R("gati", "pulaha", "spouse_of", "sb:4.1.38", "high"),
    R("pulaha", "karmashreshtha", "father_of", "sb:4.1.38", "high"),
    R("pulaha", "variyan", "father_of", "sb:4.1.38", "high"),
    R("pulaha", "sahishnu", "father_of", "sb:4.1.38", "high"),
    R("gati", "karmashreshtha", "mother_of", "sb:4.1.38", "high"),
    R("gati", "variyan", "mother_of", "sb:4.1.38", "high"),
    R("gati", "sahishnu", "mother_of", "sb:4.1.38", "high"),
    R("kriya", "kratu", "spouse_of", "sb:4.1.39", "high"),
    R("kratu", "valakhilyas", "father_of", "sb:4.1.39", "high"),
    R("kriya", "valakhilyas", "mother_of", "sb:4.1.39", "high"),
    R("urja", "vasishtha", "spouse_of", "sb:4.1.40", "high"),
    R("citti", "atharva", "spouse_of", "sb:4.1.42", "high"),
    R("atharva", "ashvashira", "father_of", "sb:4.1.42", "high"),
    R("citti", "ashvashira", "mother_of", "sb:4.1.42", "high"),
    R("shanti", "atharva", "spouse_of", "sb:3.24.24", "medium"),
    R("khyati", "bhrigu", "spouse_of", "sb:4.1.43", "high"),
    R("bhrigu", "dhata", "father_of", "sb:4.1.43", "high"),
    R("bhrigu", "vidhata", "father_of", "sb:4.1.43", "high"),
    R("bhrigu", "lakshmi", "father_of", "sb:4.1.43|Bhrigu begot one daughter named Shri, devoted to the Supreme Personality of Godhead", "medium"),
    R("khyati", "dhata", "mother_of", "sb:4.1.43", "high"),
    R("khyati", "vidhata", "mother_of", "sb:4.1.43", "high"),
    R("khyati", "lakshmi", "mother_of", "sb:4.1.43|Bhrigu begot one daughter named Shri, devoted to the Supreme Personality of Godhead", "medium"),
    R("meru", "ayati", "father_of", "sb:4.1.44", "high"),
    R("meru", "niyati", "father_of", "sb:4.1.44", "high"),
    R("ayati", "dhata", "spouse_of", "sb:4.1.44", "high"),
    R("niyati", "vidhata", "spouse_of", "sb:4.1.44", "high"),
    R("dhata", "mrikanda", "father_of", "sb:4.1.44", "high"),
    R("ayati", "mrikanda", "mother_of", "sb:4.1.44", "high"),
    R("vidhata", "prana", "father_of", "sb:4.1.44", "high"),
    R("niyati", "prana", "mother_of", "sb:4.1.44", "high"),
    R("mrikanda", "markandeya", "father_of", "sb:4.1.45", "high"),
    R("prana", "vedashira", "father_of", "sb:4.1.45", "high"),
    R("vedashira", "shukra", "father_of", "sb:4.1.45", "high"),
)

VASISHTHA_SONS = ["citraketu", "suroci", "viraja-vasishtha", "mitra-vasishtha", "ulbana", "vasubhridyana", "dyuman"]
for s in VASISHTHA_SONS:
    add(R("vasishtha", s, "father_of", "sb:4.1.41", "high"), R("urja", s, "mother_of", "sb:4.1.41", "high"))

# ---------------------------------------------------------------- Daksha, Prasuti and the sixteen daughters (SB 4.1.48-65)
add(
    R("prasuti", "daksha", "spouse_of", "sb:3.12.57", "high"),
    R("daksha", "shraddha-daksha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "maitri", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "daya", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "shanti-daksha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "tushti", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "pushti", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "kriya-daksha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "unnati", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "buddhi-daksha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "medha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "titiksha", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "hri", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "murti", "father_of", "sb:4.1.49-52", "high"),
    R("daksha", "svaha", "father_of", "sb:4.1.48", "high"),
    R("daksha", "svadha", "father_of", "sb:4.1.63", "high"),
    R("daksha", "sati", "father_of", "sb:4.1.65", "high"),
)
for d in ["shraddha-daksha", "maitri", "daya", "shanti-daksha", "tushti", "pushti", "kriya-daksha", "unnati", "buddhi-daksha", "medha", "titiksha", "hri", "murti", "svaha", "svadha", "sati"]:
    add(R("prasuti", d, "mother_of", "sb:4.1.48", "high"))

DHARMA_WIVES_16 = ["shraddha-daksha", "maitri", "daya", "shanti-daksha", "tushti", "pushti", "kriya-daksha", "unnati", "buddhi-daksha", "medha", "titiksha", "hri", "murti"]
for w in DHARMA_WIVES_16:
    add(R("dharma", w, "spouse_of", "sb:4.1.49-52", "high"))

DHARMA_SONS = [
    ("shraddha-daksha", "shubha"), ("maitri", "prasada"), ("daya", "abhaya"), ("shanti-daksha", "sukha"),
    ("tushti", "muda"), ("pushti", "smaya"), ("kriya-daksha", "yoga"), ("unnati", "darpa"),
    ("buddhi-daksha", "artha"), ("medha", "smriti"), ("titiksha", "kshema-dharma"), ("hri", "prashraya"),
]
for mother, son in DHARMA_SONS:
    add(R("dharma", son, "father_of", "sb:4.1.49-52", "high"), R(mother, son, "mother_of", "sb:4.1.49-52", "high"))

add(
    R("agni", "svaha", "spouse_of", "sb:4.1.60", "high"),
    R("agni", "pavaka", "father_of", "sb:4.1.60", "high"),
    R("agni", "pavamana", "father_of", "sb:4.1.60", "high"),
    R("agni", "shuchi", "father_of", "sb:4.1.60", "high"),
    R("svaha", "pavaka", "mother_of", "sb:4.1.60", "high"),
    R("svaha", "pavamana", "mother_of", "sb:4.1.60", "high"),
    R("svaha", "shuchi", "mother_of", "sb:4.1.60", "high"),
    R("pitris", "svadha", "spouse_of", "sb:4.1.63", "high"),
    R("pitris", "vayuna", "father_of", "sb:4.1.64", "medium"),
    R("pitris", "dharini", "father_of", "sb:4.1.64", "medium"),
    R("svadha", "vayuna", "mother_of", "sb:4.1.64", "high"),
    R("svadha", "dharini", "mother_of", "sb:4.1.64", "high"),
    R("angira", "svadha", "spouse_of", "sb:6.6.19", "high"),
    R("angira", "sati-angira", "spouse_of", "sb:6.6.19", "high"),
    R("angira", "pitris", "father_of", "sb:6.6.19", "high"),
    R("svadha", "pitris", "mother_of", "sb:6.6.19", "high"),
)

# ---------------------------------------------------------------- Daksha's sixty daughters by Asikni (SB 6.6.1-2)
add(
    R("asikni", "daksha", "spouse_of", "sb:6.6.1", "high"),
    R("panchajana", "asikni", "father_of", "sb:6.4.51", "high"),
)

# Ten daughters given to Dharmaraja (SB 6.6.2, 6.6.4)
DHARMA_WIVES_60 = ["bhanu", "lamba", "kakud", "yami-daksha", "vishva", "sadhya", "marutvati", "vasu-daksha", "muhurta", "sankalpa"]
for w in DHARMA_WIVES_60:
    add(R("daksha", w, "father_of", "sb:6.6.4", "high"), R("asikni", w, "mother_of", "sb:6.6.1", "high"), R("dharma", w, "spouse_of", "sb:6.6.4", "high"))

add(
    R("bhanu", "deva-rishabha", "mother_of", "sb:6.6.5", "high"),
    R("dharma", "deva-rishabha", "father_of", "sb:6.6.5", "high"),
    R("deva-rishabha", "indrasena", "father_of", "sb:6.6.5", "high"),
    R("lamba", "vidyota", "mother_of", "sb:6.6.5", "high"),
    R("dharma", "vidyota", "father_of", "sb:6.6.5", "high"),
    R("kakud", "sankata", "mother_of", "sb:6.6.6", "high"),
    R("dharma", "sankata", "father_of", "sb:6.6.6", "high"),
    R("sankata", "kikata", "father_of", "sb:6.6.6", "high"),
    R("yami-daksha", "svarga", "mother_of", "sb:6.6.6", "high"),
    R("dharma", "svarga", "father_of", "sb:6.6.6", "high"),
    R("vishva", "vishvadevas", "mother_of", "sb:6.6.7", "high"),
    R("dharma", "vishvadevas", "father_of", "sb:6.6.7", "high"),
    R("sadhya", "sadhyas", "mother_of", "sb:6.6.7", "high"),
    R("dharma", "sadhyas", "father_of", "sb:6.6.7", "high"),
    R("sadhyas", "arthasiddhi", "father_of", "sb:6.6.7", "high"),
    R("marutvati", "marutvan", "mother_of", "sb:6.6.8", "high"),
    R("dharma", "marutvan", "father_of", "sb:6.6.8", "high"),
    R("marutvati", "jayanta-marutvati", "mother_of", "sb:6.6.8", "high"),
    R("dharma", "jayanta-marutvati", "father_of", "sb:6.6.8", "high"),
    R("muhurta", "mauhurtikas", "mother_of", "sb:6.6.9", "high"),
    R("dharma", "mauhurtikas", "father_of", "sb:6.6.9", "high"),
    R("vasu-daksha", "vasus", "mother_of", "sb:6.6.10-11", "high"),
    R("dharma", "vasus", "father_of", "sb:6.6.10-11", "high"),
)

# Thirteen daughters given to Kasyapa (SB 6.6.2, 6.6.24-26)
KASYAPA_WIVES_13 = ["aditi", "diti", "danu", "kashta", "arishta", "surasa", "ila", "muni", "krodhavasha", "tamra", "surabhi", "sarama", "timi"]
for w in KASYAPA_WIVES_13:
    add(R("daksha", w, "father_of", "sb:6.6.24-26", "high"), R("asikni", w, "mother_of", "sb:6.6.1", "high"), R("kasyapa", w, "spouse_of", "sb:6.6.24-26", "high"))

# Four more daughters given to Kasyapa (SB 6.6.2, 6.6.21-22)
KASYAPA_WIVES_4 = ["vinata", "kadru", "patangi", "yamini"]
for w in KASYAPA_WIVES_4:
    add(R("daksha", w, "father_of", "sb:6.6.21-22", "high"), R("asikni", w, "mother_of", "sb:6.6.1", "high"), R("kasyapa", w, "spouse_of", "sb:6.6.21-22", "high"))

# Twenty-seven nakshatras given to Soma (SB 6.6.2, 6.6.23)
NAKSHATRAS = [
    "ashvini", "bharani", "krittika", "rohini", "mrigashira", "ardra", "punarvasu", "pushya", "ashlesha",
    "magha", "purva-phalguni", "uttara-phalguni", "hasta", "chitra", "swati", "vishakha", "anuradha",
    "jyeshtha", "mula", "purva-ashadha", "uttara-ashadha", "shravana", "dhanishtha", "shatabhisha",
    "purva-bhadrapada", "uttara-bhadrapada", "revati",
]
for n in NAKSHATRAS:
    add(R("daksha", n, "father_of", "sb:6.6.2", "high"), R("asikni", n, "mother_of", "sb:6.6.1", "high"), R("chandra", n, "spouse_of", "sb:6.6.23", "high"))

# Two daughters given to Angira (SB 6.6.2, 6.6.19)
add(
    R("daksha", "svadha", "father_of", "sb:6.6.2", "medium"),
    R("asikni", "svadha", "mother_of", "sb:6.6.1", "medium"),
    R("daksha", "sati-angira", "father_of", "sb:6.6.2", "medium"),
    R("asikni", "sati-angira", "mother_of", "sb:6.6.1", "medium"),
)

# Two daughters given to Krishashva (SB 6.6.2, 6.6.20)
add(
    R("daksha", "arcis", "father_of", "sb:6.6.2", "high"),
    R("asikni", "arcis", "mother_of", "sb:6.6.1", "high"),
    R("daksha", "dhishana", "father_of", "sb:6.6.2", "high"),
    R("asikni", "dhishana", "mother_of", "sb:6.6.1", "high"),
    R("krishashva", "arcis", "spouse_of", "sb:6.6.20", "high"),
    R("krishashva", "dhishana", "spouse_of", "sb:6.6.20", "high"),
    R("krishashva", "dhumaketu", "father_of", "sb:6.6.20", "high"),
    R("arcis", "dhumaketu", "mother_of", "sb:6.6.20", "high"),
    R("krishashva", "vedashira-krishashva", "father_of", "sb:6.6.20", "high"),
    R("krishashva", "devala", "father_of", "sb:6.6.20", "high"),
    R("krishashva", "vayuna-krishashva", "father_of", "sb:6.6.20", "high"),
    R("krishashva", "manu-krishashva", "father_of", "sb:6.6.20", "high"),
    R("dhishana", "vedashira-krishashva", "mother_of", "sb:6.6.20", "high"),
    R("dhishana", "devala", "mother_of", "sb:6.6.20", "high"),
    R("dhishana", "vayuna-krishashva", "mother_of", "sb:6.6.20", "high"),
    R("dhishana", "manu-krishashva", "mother_of", "sb:6.6.20", "high"),
)

# Two daughters given to Bhuta (SB 6.6.2, 6.6.17-18)
add(
    R("daksha", "sarupa", "father_of", "sb:6.6.2", "medium"),
    R("asikni", "sarupa", "mother_of", "sb:6.6.1", "medium"),
    R("bhuta-prajapati", "sarupa", "spouse_of", "sb:6.6.17-18", "high"),
    R("bhuta-prajapati", "rudras", "father_of", "sb:6.6.17-18", "high"),
    R("sarupa", "rudras", "mother_of", "sb:6.6.17-18", "high"),
)

# Kasyapa's progeny by his wives (SB 6.6.21-39, 6.18)
ADITYAS = ["vivasvan", "aryama", "pusha", "tvashta", "savita", "bhaga", "dhata", "vidhata", "varuna", "mitra", "indra", "vamana"]
for a in ADITYAS:
    add(R("kasyapa", a, "father_of", "sb:6.6.38-39", "high"), R("aditi", a, "mother_of", "sb:6.6.38-39", "high"))

add(
    R("kasyapa", "hiranyakashipu", "father_of", "sb:6.18.11", "high"),
    R("diti", "hiranyakashipu", "mother_of", "sb:6.18.11", "high"),
    R("kasyapa", "hiranyaksha", "father_of", "sb:6.18.11", "high"),
    R("diti", "hiranyaksha", "mother_of", "sb:6.18.11", "high"),
    R("kasyapa", "simhika", "father_of", "sb:6.18.12-13", "high"),
    R("diti", "simhika", "mother_of", "sb:6.18.12-13", "high"),
    R("kasyapa", "maruts", "father_of", "sb:6.18.19", "medium"),
    R("diti", "maruts", "mother_of", "sb:6.18.19", "high"),
    R("kasyapa", "garuda", "father_of", "sb:6.6.21-22", "high"),
    R("vinata", "garuda", "mother_of", "sb:6.6.21-22", "high"),
    R("kasyapa", "aruna", "father_of", "sb:6.6.21-22", "high"),
    R("vinata", "aruna", "mother_of", "sb:6.6.21-22", "high"),
    R("kasyapa", "nagas", "father_of", "sb:6.6.21-22", "high"),
    R("kadru", "nagas", "mother_of", "sb:6.6.21-22", "high"),
    R("kasyapa", "gandharvas", "father_of", "sb:6.6.29-31", "high"),
    R("arishta", "gandharvas", "mother_of", "sb:6.6.29-31", "high"),
    R("kasyapa", "rakshasas", "father_of", "sb:6.6.28", "high"),
    R("surasa", "rakshasas", "mother_of", "sb:6.6.28", "high"),
    R("kasyapa", "apsaras", "father_of", "sb:6.6.27", "high"),
    R("muni", "apsaras", "mother_of", "sb:6.6.27", "high"),
)

DANU_SONS = ["dvimurdha", "shambara", "arishta-danava", "hayagriva-danava", "vibhavasu-danava", "ayomukha", "shankushira", "svarbhanu", "kapila-danava", "aruna-danava", "puloman", "vrishaparva", "ekacakra", "anutapana", "dhumrakesha", "virupaksha-danava", "vipracitti", "durjaya"]
for s in DANU_SONS:
    add(R("kasyapa", s, "father_of", "sb:6.6.29-31", "high"), R("danu", s, "mother_of", "sb:6.6.29-31", "high"))
add(
    R("kasyapa", "vaishvanara", "father_of", "sb:6.6.33-36", "high"),
    R("danu", "vaishvanara", "mother_of", "sb:6.6.33-36", "high"),
    R("vaishvanara", "upadanavi", "father_of", "sb:6.6.33-36", "high"),
    R("vaishvanara", "hayashira", "father_of", "sb:6.6.33-36", "high"),
    R("vaishvanara", "puloma-danavi", "father_of", "sb:6.6.33-36", "high"),
    R("vaishvanara", "kalaka", "father_of", "sb:6.6.33-36", "high"),
    R("kasyapa", "puloma-danavi", "spouse_of", "sb:6.6.33-36", "high"),
    R("kasyapa", "kalaka", "spouse_of", "sb:6.6.33-36", "high"),
    R("kasyapa", "paulomas", "father_of", "sb:6.6.33-36", "high"),
    R("puloma-danavi", "paulomas", "mother_of", "sb:6.6.33-36", "high"),
    R("kasyapa", "kalakeyas", "father_of", "sb:6.6.33-36", "high"),
    R("kalaka", "kalakeyas", "mother_of", "sb:6.6.33-36", "high"),
    R("paulomas", "nivatakavacha", "father_of", "sb:6.6.33-36", "medium"),
    R("kalakeyas", "nivatakavacha", "father_of", "sb:6.6.33-36", "medium"),
    R("svarbhanu", "suprabha", "father_of", "sb:6.6.32", "high"),
    R("vrishaparva", "sharmishtha", "father_of", "sb:6.6.32", "high"),
    R("namuci", "suprabha", "spouse_of", "sb:6.6.32", "high"),
    R("vipracitti", "simhika", "spouse_of", "sb:6.6.37", "high"),
    R("vipracitti", "rahu", "father_of", "sb:6.6.37", "high"),
    R("simhika", "rahu", "mother_of", "sb:6.6.37", "high"),
    R("vipracitti", "ketus", "father_of", "sb:6.6.37", "high"),
    R("simhika", "ketus", "mother_of", "sb:6.6.37", "high"),
)
