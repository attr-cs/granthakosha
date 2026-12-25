"""Gurus, incarnations and descent relations.

Adds the avatāras listed in Bhagavata 1.3 and 2.7 (with incarnation_of edges to
Viṣṇu), the guru–disciple chains of the Ramayana, Mahabharata and Bhagavata, and
a few explicit descended_from edges for the major dynastic founders.
"""
from model import B, F, M, SP, SIB, G, INC, DESC


def K(id, name, sa, aliases=(), desc="", gender="m", type="other"):
    return B(id, name, sa, list(aliases), type, desc, gender)


BEINGS = [
    # --- Avatāras of Viṣṇu (Bhagavata 1.3, 2.7, 4.1) -----------------------
    K("matsya", "Matsya", "matsya", ["Matsya", "Mātsya"], "Fish incarnation of Viṣṇu who saved Vaivasvata Manu from the deluge (Bhagavata 1.3.15).", "m", "avatar"),
    K("kurma", "Kurma", "kūrma", ["Kūrma", "Kamaṭha"], "Tortoise incarnation of Viṣṇu who supported Mount Mandara during the churning of the ocean (Bhagavata 1.3.16).", "m", "avatar"),
    K("varaha", "Varaha", "varāha", ["Varāha", "Saukara"], "Boar incarnation of Viṣṇu who lifted the earth from the cosmic ocean (Bhagavata 1.3.7).", "m", "avatar"),
    K("narasimha", "Narasimha", "nārasiṃha", ["Nārasiṃha", "Nṛsiṁha"], "Man-lion incarnation of Viṣṇu who killed Hiraṇyakaśipu (Bhagavata 1.3.18).", "m", "avatar"),
    K("vamana", "Vamana", "vāmana", ["Vāmana"], "Dwarf brāhmaṇa incarnation of Viṣṇu who begged three steps from Bali (Bhagavata 1.3.19).", "m", "avatar"),
    K("hayagriva", "Hayagriva", "hayagrīva", ["Hayagrīva"], "Horse-headed incarnation of Viṣṇu who recovered the Vedas (Bhagavata 2.7.11).", "m", "avatar"),
    K("buddha", "Buddha", "buddha", ["Buddha"], "Incarnation of Viṣṇu born as the son of Añjanā in the Kali age (Bhagavata 1.3.24).", "m", "avatar"),
    K("kalki", "Kalki", "kalki", ["Kalki"], "Future incarnation of Viṣṇu born as the son of Viṣṇu Yaśā at the end of Kali-yuga (Bhagavata 1.3.25).", "m", "avatar"),
    K("kapila", "Kapila", "kapila", ["Kapila"], "Incarnation of Viṣṇu born to Kardama and Devahūti; founder of Sāṅkhya (Bhagavata 1.3.10, 2.7.3).", "m", "avatar"),
    K("dattatreya", "Dattatreya", "dattātreya", ["Dattātreya", "Datta"], "Partial incarnation of Viṣṇu born to Atri and Anasūyā (Bhagavata 4.1.15).", "m", "avatar"),
    K("rishabha", "Rishabha", "ṛṣabha", ["Ṛṣabha", "Ṛṣabhadeva"], "Incarnation of Viṣṇu born to Nābhi and Merudevī; showed the path of perfection (Bhagavata 1.3.13).", "m", "avatar"),
    K("prithu", "Prithu", "pṛthu", ["Pṛthu"], "Incarnation of Viṣṇu born from the body of Vena; cultivated the earth (Bhagavata 1.3.14).", "m", "avatar"),
    K("mohini", "Mohini", "mohinī", ["Mohinī"], "Enchanting female form of Viṣṇu who distributed nectar to the demigods (Bhagavata 1.3.17).", "f", "avatar"),
    K("yajna", "Yajna", "yajña", ["Yajña", "Suyajña"], "Incarnation of Viṣṇu born to Ruci and Ākūti; another name of Lord Viṣṇu (Bhagavata 4.1.4).", "m", "avatar"),
    K("durvasa", "Durvasa", "durvāsā", ["Durvāsā"], "Partial incarnation of Śiva born to Atri and Anasūyā; famous for his curses (Bhagavata 4.1.15).", "m", "rishi"),
    K("anasuya", "Anasuya", "anasūyā", ["Anasūyā"], "Wife of Atri; mother of Soma, Dattātreya and Durvāsā (Bhagavata 4.1.15).", "f", "human"),
    K("kardama", "Kardama", "kardama", ["Kardama", "Kardama Muni"], "Prajāpati; husband of Devahūti; father of Kapila (Bhagavata 2.7.3).", "m", "prajapati"),
    K("devahuti", "Devahuti", "devahūti", ["Devahūti"], "Daughter of Manu; wife of Kardama; mother of Kapila (Bhagavata 2.7.3).", "f", "human"),
    K("nabhi", "Nabhi", "nābhi", ["Nābhi"], "King; husband of Merudevī; father of Ṛṣabha (Bhagavata 1.3.13).", "m"),
    K("merudevi", "Merudevi", "merudevī", ["Merudevī"], "Wife of King Nābhi; mother of Ṛṣabha (Bhagavata 1.3.13).", "f", "human"),
    K("ruci", "Ruci", "ruci", ["Ruci"], "Prajāpati; husband of Ākūti; father of Yajña (Bhagavata 4.1.4).", "m", "prajapati"),
    K("akuti", "Akuti", "ākūti", ["Ākūti"], "Daughter of Svāyambhuva Manu; wife of Ruci; mother of Yajña (Bhagavata 4.1.4).", "f", "human"),
    # --- Gurus and narrators ----------------------------------------------
    K("valmiki", "Valmiki", "vālmīki", ["Vālmīki"], "Sage and author of the Rāmāyaṇa; teacher of Lava and Kuśa (Ramayana 1.1.1, 1.4.4-6).", "m", "rishi"),
    K("sandipani", "Sandipani", "sāndīpani", ["Sāndīpani"], "Sage of Kāśī who taught Kṛṣṇa, Balarāma and their companions (Bhagavata 10.45.31-33).", "m", "rishi"),
    K("uddhava", "Uddhava", "uddhava", ["Uddhava"], "Yādava minister and cousin of Kṛṣṇa; recipient of Kṛṣṇa's final instructions (Bhagavata 11.7-29).", "m", "human"),
    K("vaishampayana", "Vaishampayana", "vaiśaṃpāyana", ["Vaiśaṃpāyana"], "Disciple of Vyāsa who recited the Mahābhārata to Janamejaya (Mahabharata 1.1.18, 1.1.64).", "m", "rishi"),
]

RELS = []

# ---------------------------------------------------------------------------
# Incarnations of Vishnu
# ---------------------------------------------------------------------------
INC("matsya", "vishnu", "Bhagavata 1.3.15")
INC("kurma", "vishnu", "Bhagavata 1.3.16")
INC("varaha", "vishnu", "Bhagavata 1.3.7")
INC("narasimha", "vishnu", "Bhagavata 1.3.18")
INC("vamana", "vishnu", "Bhagavata 1.3.19")
INC("hayagriva", "vishnu", "Bhagavata 2.7.11")
INC("buddha", "vishnu", "Bhagavata 1.3.24")
INC("kalki", "vishnu", "Bhagavata 1.3.25")
INC("kapila", "vishnu", "Bhagavata 1.3.10")
INC("dattatreya", "vishnu", "Bhagavata 4.1.15")
INC("rishabha", "vishnu", "Bhagavata 1.3.13; Bhagavata 5.5.35")
INC("prithu", "vishnu", "Bhagavata 4.13.20")
INC("mohini", "vishnu", "Bhagavata 1.3.17")
INC("yajna", "vishnu", "Bhagavata 4.1.4")
INC("durvasa", "shiva", "Bhagavata 4.1.15")
INC("rama", "vishnu", "Ramayana 1.3.10")
INC("vyasa", "vishnu", "Bhagavata 1.3.21; Bhagavata 9.22.21")

# ---------------------------------------------------------------------------
# Families of the avatāras
# ---------------------------------------------------------------------------
SP("shiva", "parvati", "Bhagavata 6.17.25")
SP("vishnu", "lakshmi", "Bhagavata 6.19.7")
SP("brahma", "saraswati", "Bhagavata 4.15.16")
F("daksha", "aditi", "Bhagavata 9.1.10")
SP("atri", "anasuya", "Bhagavata 4.1.15")
F("atri", "dattatreya", "Bhagavata 4.1.15")
M("anasuya", "dattatreya", "Bhagavata 4.1.15")
F("atri", "durvasa", "Bhagavata 4.1.15")
M("anasuya", "durvasa", "Bhagavata 4.1.15")
M("anasuya", "chandra", "Bhagavata 4.1.15")
SP("kardama", "devahuti", "Bhagavata 2.7.3")
F("kardama", "kapila", "Bhagavata 2.7.3")
M("devahuti", "kapila", "Bhagavata 2.7.3")
SP("nabhi", "merudevi", "Bhagavata 1.3.13")
F("nabhi", "rishabha", "Bhagavata 1.3.13")
M("merudevi", "rishabha", "Bhagavata 1.3.13")
SP("ruci", "akuti", "Bhagavata 4.1.4")
F("ruci", "yajna", "Bhagavata 4.1.4")
M("akuti", "yajna", "Bhagavata 4.1.4")

# ---------------------------------------------------------------------------
# Guru–disciple chains
# ---------------------------------------------------------------------------
G("narada", "valmiki", "Ramayana 1.1.1")
G("valmiki", "lava", "Ramayana 1.4.4-6")
G("valmiki", "kusha", "Ramayana 1.4.4-6")
G("vishvamitra", "rama", "Ramayana 1.22.4-7")
G("vishvamitra", "lakshmana", "Ramayana 1.22.4-7")
G("vasishtha", "rama", "Ramayana 1.22.1-2")
G("vasishtha", "lakshmana", "Ramayana 1.22.1-2")
G("vasishtha", "bhishma", "Mahabharata 1.94.19; Mahabharata 1.94.32")
G("drona", "arjuna", "Mahabharata 1.123.1")
for _s in ("yudhishthira", "bhima"):
    G("drona", _s, "Mahabharata 1.121.2; Mahabharata 1.90.69")
for _s in ("nakula", "sahadeva"):
    G("drona", _s, "Mahabharata 1.121.2; Mahabharata 1.90.72")
for _s in ("duryodhana", "dushasana", "vikarna", "chitrasena-kaurava"):
    G("drona", _s, "Mahabharata 1.121.2; Mahabharata 1.90.62")
for _s in ("arjuna", "yudhishthira", "bhima"):
    G("kripa", _s, "Mahabharata 1.120.21; Mahabharata 1.90.69")
for _s in ("nakula", "sahadeva"):
    G("kripa", _s, "Mahabharata 1.120.21; Mahabharata 1.90.72")
for _s in ("duryodhana", "dushasana", "vikarna", "chitrasena-kaurava"):
    G("kripa", _s, "Mahabharata 1.120.21; Mahabharata 1.90.62")
G("sandipani", "krishna", "Bhagavata 10.45.28; Bhagavata 10.45.31-33")
G("sandipani", "balarama", "Bhagavata 10.45.28; Bhagavata 10.45.31-33")
G("krishna", "uddhava", "Bhagavata 11.7.1-2; Bhagavata 11.29.1")
G("krishna", "arjuna", "Bhagavad Gita 2.7; Mahabharata 6.23.0; Mahabharata 6.24.2")
G("shuka", "parikshit", "Bhagavata 1.3.42")
G("vyasa", "shuka", "Bhagavata 9.22.21")
G("narada", "vyasa", "Bhagavata 1.4.32-33")
G("vyasa", "vaishampayana", "Mahabharata 1.1.64")
G("vaishampayana", "janamejaya", "Mahabharata 1.1.18")

# ---------------------------------------------------------------------------
# Descent from dynastic founders
# ---------------------------------------------------------------------------
DESC("rama", "ikshvaku", "Bhagavata 9.10.1-2; Bhagavata 9.6.4")
DESC("krishna", "yadu", "Bhagavata 9.23.20")
DESC("parashurama", "bhrigu", "Bhagavata 1.3.20; Bhagavata 9.15.14")
DESC("richika", "bhrigu", "Bhagavata 9.15.5")
DESC("jamadagni", "bhrigu", "Bhagavata 9.15.13")
DESC("shukra", "bhrigu", "Bhagavata 9.18.27")
DESC("parikshit", "puru", "Bhagavata 9.20.1")
DESC("parikshit", "bharata-daushyanti", "Bhagavata 9.20.1")
