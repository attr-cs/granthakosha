"""Cosmogony relations, part B: Manus, Manvantaras, Devas, Adityas, Vasus, Rudras, Maruts, Surya and Chandra families."""
from common import R

RELATIONS_B = []


def add(*rows):
    RELATIONS_B.extend(rows)


# ---------------------------------------------------------------- Manus and their children
add(
    R("agni", "svarocisha-manu", "father_of", "sb:8.1.19", "high"),
    R("svarocisha-manu", "dyumat", "father_of", "sb:8.1.19", "high"),
    R("svarocisha-manu", "sushena", "father_of", "sb:8.1.19", "high"),
    R("svarocisha-manu", "rocishmat", "father_of", "sb:8.1.19", "high"),
    R("uttama-manu", "pavana", "father_of", "sb:8.1.23", "high"),
    R("uttama-manu", "srinjaya", "father_of", "sb:8.1.23", "high"),
    R("uttama-manu", "yajnahotra", "father_of", "sb:8.1.23", "high"),
    R("tamasa-manu", "prithu-tamasa", "father_of", "sb:8.1.27", "high"),
    R("tamasa-manu", "khyati-tamasa", "father_of", "sb:8.1.27", "high"),
    R("tamasa-manu", "nara-tamasa", "father_of", "sb:8.1.27", "high"),
    R("tamasa-manu", "ketu-tamasa", "father_of", "sb:8.1.27", "high"),
    R("raivata-manu", "arjuna-raivata", "father_of", "sb:8.5.2", "high"),
    R("raivata-manu", "bali-raivata", "father_of", "sb:8.5.2", "high"),
    R("raivata-manu", "vindhya", "father_of", "sb:8.5.2", "high"),
    R("chakshu", "chakshusha-manu", "father_of", "sb:8.5.7", "high"),
    R("sarvateja", "chakshusha-manu", "father_of", "sb:4.13.15-16", "high"),
    R("akuti-sarvateja", "chakshusha-manu", "mother_of", "sb:4.13.15-16", "high"),
    R("vishvakarma", "chakshusha-manu", "father_of", "sb:6.6.15", "medium"),
    R("akriti", "chakshusha-manu", "mother_of", "sb:6.6.15", "medium"),
    R("chakshusha-manu", "nadvala", "spouse_of", "sb:4.13.15-16", "high"),
    R("chakshusha-manu", "vishvadevas", "father_of", "sb:6.6.15", "medium"),
    R("chakshusha-manu", "sadhyas", "father_of", "sb:6.6.15", "medium"),
)
CHAKSHUSHA_SONS = ["puru-chakshusha", "kutsa", "trita", "dyumna", "satyavan", "rita", "vrata", "agnistoma", "atiratra", "pradyumna-chakshusha", "shibi", "ulmuka"]
for s in CHAKSHUSHA_SONS:
    add(R("chakshusha-manu", s, "father_of", "sb:4.13.15-16", "high"), R("nadvala", s, "mother_of", "sb:4.13.15-16", "high"))

add(
    R("vivasvan", "vaivasvata-manu", "father_of", "sb:6.6.40", "high"),
    R("samjna", "vaivasvata-manu", "mother_of", "sb:6.6.40", "high"),
    R("vaivasvata-manu", "shraddha-manu", "spouse_of", "sb:9.1.11-12", "high"),
    R("vaivasvata-manu", "ila-manu", "father_of", "sb:9.1.16", "high"),
    R("shraddha-manu", "ila-manu", "mother_of", "sb:9.1.16", "high"),
    R("ila-manu", "budha", "spouse_of", "sb:9.1.35", "high"),
    R("budha", "pururava", "father_of", "sb:9.1.35", "high"),
    R("ila-manu", "pururava", "mother_of", "sb:9.1.35", "high"),
    R("vivasvan", "savarni-manu", "father_of", "sb:6.6.41", "high"),
    R("chaya", "savarni-manu", "mother_of", "sb:6.6.41", "high"),
    R("savarni-manu", "nirmoka", "father_of", "sb:8.13.11", "high"),
    R("savarni-manu", "virajaska", "father_of", "sb:8.13.11", "high"),
    R("varuna", "daksha-savarni-manu", "father_of", "sb:8.13.18", "high"),
    R("daksha-savarni-manu", "bhutaketu", "father_of", "sb:8.13.18", "high"),
    R("daksha-savarni-manu", "diptaketu", "father_of", "sb:8.13.18", "high"),
    R("uplashloka", "brahma-savarni-manu", "father_of", "sb:8.13.21", "high"),
    R("brahma-savarni-manu", "bhurishena", "father_of", "sb:8.13.21", "high"),
    R("dharma-savarni-manu", "satyadharma", "father_of", "sb:8.13.24", "high"),
    R("rudra-savarni-manu", "devavan", "father_of", "sb:8.13.27", "high"),
    R("rudra-savarni-manu", "upadeva", "father_of", "sb:8.13.27", "high"),
    R("rudra-savarni-manu", "devashreshtha", "father_of", "sb:8.13.27", "high"),
    R("deva-savarni-manu", "citrasena-manu", "father_of", "sb:8.13.30", "high"),
    R("deva-savarni-manu", "vicitra", "father_of", "sb:8.13.30", "high"),
    R("indra-savarni-manu", "uru", "father_of", "sb:8.13.33", "high"),
    R("indra-savarni-manu", "gambhira", "father_of", "sb:8.13.33", "high"),
    R("indra-savarni-manu", "budha-manu", "father_of", "sb:8.13.33", "high"),
)
for s in ["ikshvaku", "nriga", "sharyati", "dishta", "dhrishta", "karushaka", "narishyanta", "prishadhra", "nabhaga", "kavi-manu"]:
    add(R("vaivasvata-manu", s, "father_of", "sb:9.1.11-12", "high"), R("shraddha-manu", s, "mother_of", "sb:9.1.11-12", "high"))

# ---------------------------------------------------------------- Manvantara Indras and manvantara avatars
add(
    R("yajna", "rocana", "father_of", "sb:8.1.20", "high"),
    R("dharma", "satyasena", "father_of", "sb:8.1.25", "high"),
    R("sunrita", "satyasena", "mother_of", "sb:8.1.25", "high"),
    R("vedashira", "vibhu", "father_of", "sb:8.1.21", "high"),
    R("tushita", "vibhu", "mother_of", "sb:8.1.21", "high"),
    R("harimedha", "hari-manvantara", "father_of", "sb:8.1.30", "high"),
    R("harini", "hari-manvantara", "mother_of", "sb:8.1.30", "high"),
    R("shubhra", "vaikuntha", "father_of", "sb:8.5.4", "high"),
    R("vikuntha", "vaikuntha", "mother_of", "sb:8.5.4", "high"),
    R("vairaja", "ajita", "father_of", "sb:8.5.9", "high"),
    R("devasambhuti", "ajita", "mother_of", "sb:8.5.9", "high"),
    R("devaguhya", "sarvabhauma", "father_of", "sb:8.13.17", "high"),
    R("sarasvati-manvantara", "sarvabhauma", "mother_of", "sb:8.13.17", "high"),
    R("ayushman", "rishabha-manvantara", "father_of", "sb:8.13.20", "high"),
    R("ambudhara", "rishabha-manvantara", "mother_of", "sb:8.13.20", "high"),
    R("vishvasrashta", "vishvaksena", "father_of", "sb:8.13.23", "high"),
    R("vishuchi", "vishvaksena", "mother_of", "sb:8.13.23", "high"),
    R("aryaka", "dharmasetu", "father_of", "sb:8.13.26", "high"),
    R("vaidhrita-devi", "dharmasetu", "mother_of", "sb:8.13.26", "high"),
    R("satyasaha", "svadhama", "father_of", "sb:8.13.29", "high"),
    R("sunrita", "svadhama", "mother_of", "sb:8.13.29", "high"),
    R("devahotra", "yogeshvara", "father_of", "sb:8.13.32", "high"),
    R("brihati", "yogeshvara", "mother_of", "sb:8.13.32", "high"),
    R("satrayana", "brihadbhanu", "father_of", "sb:8.13.35", "high"),
    R("vitana", "brihadbhanu", "mother_of", "sb:8.13.35", "high"),
)

# ---------------------------------------------------------------- Indra, Agni, Vayu, Varuna, Mitra, Aryama, Tvashta, Savita, Bhaga, Dhata, Vidhata
add(
    R("indra", "shachi", "spouse_of", "sb:6.18.7", "high"),
    R("puloman", "shachi", "father_of", "sb:6.18.7|Paulomī, the wife of Indra", "high"),
    R("indra", "jayanta", "father_of", "sb:6.18.7", "high"),
    R("indra", "rishabha-indra", "father_of", "sb:6.18.7", "high"),
    R("indra", "midhusha", "father_of", "sb:6.18.7", "high"),
    R("shachi", "jayanta", "mother_of", "sb:6.18.7", "high"),
    R("shachi", "rishabha-indra", "mother_of", "sb:6.18.7", "high"),
    R("shachi", "midhusha", "mother_of", "sb:6.18.7", "high"),
    R("agni", "krittika", "spouse_of", "sb:6.6.14", "high"),
    R("varuna", "charshani", "spouse_of", "sb:6.18.3-4", "high"),
    R("varuna", "bhrigu", "father_of", "sb:6.18.3-4|Bhṛgu, the son of Brahmā, took birth again in her womb", "medium"),
    R("charshani", "bhrigu", "mother_of", "sb:6.18.3-4|Bhṛgu, the son of Brahmā, took birth again in her womb", "medium"),
    R("varuna", "valmiki", "father_of", "sb:6.18.5", "high"),
    R("varuna", "agastya", "father_of", "sb:6.18.5", "medium"),
    R("mitra", "agastya", "father_of", "sb:6.18.5", "medium"),
    R("varuna", "vasishtha", "father_of", "sb:6.18.5", "medium"),
    R("mitra", "vasishtha", "father_of", "sb:6.18.5", "medium"),
    R("mitra", "revati-mitra", "spouse_of", "sb:6.18.6", "high"),
    R("mitra", "utsarga", "father_of", "sb:6.18.6", "high"),
    R("mitra", "arishta-mitra", "father_of", "sb:6.18.6", "high"),
    R("mitra", "pippala", "father_of", "sb:6.18.6", "high"),
    R("revati-mitra", "utsarga", "mother_of", "sb:6.18.6", "high"),
    R("revati-mitra", "arishta-mitra", "mother_of", "sb:6.18.6", "high"),
    R("revati-mitra", "pippala", "mother_of", "sb:6.18.6", "high"),
    R("aryama", "matrika", "spouse_of", "sb:6.6.42", "high"),
    R("matrika", "humans", "mother_of", "sb:6.6.42", "medium"),
    R("humans", "brahma", "created_by", "sb:6.6.42|Among them Lord Brahma created the human species", "medium"),
    R("tvashta", "racana", "spouse_of", "sb:6.6.44", "high"),
    R("tvashta", "sannivesha", "father_of", "sb:6.6.44", "high"),
    R("tvashta", "vishvarupa", "father_of", "sb:6.6.44", "high"),
    R("racana", "sannivesha", "mother_of", "sb:6.6.44", "high"),
    R("racana", "vishvarupa", "mother_of", "sb:6.6.44", "high"),
    R("tvashta", "vritra", "father_of", "sb:6.9.18", "high"),
    R("savita", "prishni", "spouse_of", "sb:6.18.1", "high"),
    R("bhaga", "siddhi", "spouse_of", "sb:6.18.2", "high"),
    R("dhata", "kuhu", "spouse_of", "sb:6.18.3-4", "high"),
    R("dhata", "sinivali", "spouse_of", "sb:6.18.3-4", "high"),
    R("dhata", "raka", "spouse_of", "sb:6.18.3-4", "high"),
    R("dhata", "anumati", "spouse_of", "sb:6.18.3-4", "high"),
    R("dhata", "sayam", "father_of", "sb:6.18.3-4", "high"),
    R("dhata", "darsha", "father_of", "sb:6.18.3-4", "high"),
    R("dhata", "pratah", "father_of", "sb:6.18.3-4", "high"),
    R("dhata", "purnamasa", "father_of", "sb:6.18.3-4", "high"),
    R("kuhu", "sayam", "mother_of", "sb:6.18.3-4", "high"),
    R("sinivali", "darsha", "mother_of", "sb:6.18.3-4", "high"),
    R("raka", "pratah", "mother_of", "sb:6.18.3-4", "high"),
    R("anumati", "purnamasa", "mother_of", "sb:6.18.3-4", "high"),
    R("vidhata", "kriya-vidhata", "spouse_of", "sb:6.18.3-4", "high"),
    R("vidhata", "purishyas", "father_of", "sb:6.18.3-4", "high"),
    R("kriya-vidhata", "purishyas", "mother_of", "sb:6.18.3-4", "high"),
)
for child in ["savitri", "vyahriti", "trayi", "agnihotra", "pashu", "soma-savita", "chaturmasya", "mahayajnas"]:
    add(R("savita", child, "father_of", "sb:6.18.1", "high"), R("prishni", child, "mother_of", "sb:6.18.1", "high"))
for child in ["mahima", "vibhu-bhaga", "prabhu", "ashi"]:
    add(R("bhaga", child, "father_of", "sb:6.18.2", "high"), R("siddhi", child, "mother_of", "sb:6.18.2", "high"))

# ---------------------------------------------------------------- Vivasvan, Samjna, Chaya, Yama, Ashvins, Revanta
add(
    R("vivasvan", "samjna", "spouse_of", "sb:6.6.40", "high"),
    R("vivasvan", "chaya", "spouse_of", "sb:6.6.41", "high"),
    R("vivasvan", "vadava", "spouse_of", "sb:8.13.9", "high"),
    R("vivasvan", "yama", "father_of", "sb:6.6.40", "high"),
    R("samjna", "yama", "mother_of", "sb:6.6.40", "high"),
    R("vivasvan", "yamuna", "father_of", "sb:6.6.40", "high"),
    R("samjna", "yamuna", "mother_of", "sb:6.6.40", "high"),
    R("yama", "yamuna", "sibling_of", "sb:6.6.40|the twins Yamaraja and the River Yamuna", "high"),
    R("vivasvan", "shani", "father_of", "sb:6.6.41", "high"),
    R("chaya", "shani", "mother_of", "sb:6.6.41", "high"),
    R("vivasvan", "tapati", "father_of", "sb:6.6.41", "high"),
    R("chaya", "tapati", "mother_of", "sb:6.6.41", "high"),
    R("tapati", "samvarana", "spouse_of", "sb:6.6.41", "high"),
    R("vivasvan", "ashvins", "father_of", "sb:6.6.40", "high"),
    R("vadava", "ashvins", "mother_of", "sb:8.13.10", "high"),
    R("vivasvan", "nasatya", "father_of", "sb:6.6.40", "medium"),
    R("vivasvan", "dasra", "father_of", "sb:6.6.40", "medium"),
    R("vadava", "nasatya", "mother_of", "sb:8.13.10", "medium"),
    R("vadava", "dasra", "mother_of", "sb:8.13.10", "medium"),
    R("nasatya", "dasra", "sibling_of", "sb:6.6.40", "high"),
    R("vivasvan", "revanta", "father_of", "vp:3.2|Vivasvan as a horse begot the two Ashvins and Revanta", "medium"),
    R("samjna", "revanta", "mother_of", "vp:3.2|Vivasvan as a horse rejoined his wife and begot the two Ashvins and Revanta", "medium"),
    R("vishvakarma", "samjna", "father_of", "sb:8.13.8", "high"),
    R("vishvakarma", "chaya", "father_of", "sb:8.13.8", "high"),
    R("samjna", "chaya", "sibling_of", "sb:8.13.8|the two daughters of Vishvakarma, named Samjna and Chaya", "high"),
    R("vishvakarma", "akriti", "spouse_of", "sb:6.6.15", "high"),
    R("vastu-vasu", "vishvakarma", "father_of", "sb:6.6.15", "high"),
    R("angirasi", "vishvakarma", "mother_of", "sb:6.6.15", "high"),
)

# ---------------------------------------------------------------- Chandra, Tara, Budha, Kubera, Kamadeva
add(
    R("brihaspati", "tara", "spouse_of", "sb:9.14.4", "high"),
    R("chandra", "tara", "spouse_of", "sb:9.14.13|Tara replied: This is the son of Soma, the moon-god", "medium"),
    R("chandra", "budha", "father_of", "sb:9.14.13", "high"),
    R("tara", "budha", "mother_of", "sb:9.14.13", "high"),
    R("vishravas", "idavida", "spouse_of", "sb:4.1.37", "high"),
    R("vishravas", "kubera", "father_of", "sb:4.1.37", "high"),
    R("idavida", "kubera", "mother_of", "sb:4.1.37", "high"),
    R("kubera", "nalakuvara", "father_of", "sb:10.10.20-22", "high"),
    R("kubera", "manigriva", "father_of", "sb:10.10.20-22", "high"),
    R("nalakuvara", "manigriva", "sibling_of", "sb:10.10.20-22|Nalakuvara and Manigriva, the twin sons of Kubera", "high"),
    R("dharma", "kamadeva", "father_of", "vp:1.10|by Sraddha he had Kama (desire)", "medium"),
    R("shraddha-daksha", "kamadeva", "mother_of", "vp:1.10|by Sraddha he had Kama (desire)", "medium"),
    R("kamadeva", "rati", "spouse_of", "wiki:Rati|Rati is the consort of Kamadeva", "medium"),
)

# ---------------------------------------------------------------- Vasus: the eight sons of Dharma and Vasu (SB 6.6.10-16)
VASUS = ["drona-vasu", "prana-vasu", "dhruva-vasu", "arka-vasu", "agni-vasu", "dosha-vasu", "vastu-vasu", "vibhavasu-vasu"]
for v in VASUS:
    add(R("dharma", v, "father_of", "sb:6.6.10-11", "high"), R("vasu-daksha", v, "mother_of", "sb:6.6.10-11", "high"))
add(
    R("drona-vasu", "abhimati", "spouse_of", "sb:6.6.10-11", "high"),
    R("drona-vasu", "harsha", "father_of", "sb:6.6.10-11", "high"),
    R("drona-vasu", "shoka", "father_of", "sb:6.6.10-11", "high"),
    R("drona-vasu", "bhaya", "father_of", "sb:6.6.10-11", "high"),
    R("abhimati", "harsha", "mother_of", "sb:6.6.10-11", "high"),
    R("abhimati", "shoka", "mother_of", "sb:6.6.10-11", "high"),
    R("abhimati", "bhaya", "mother_of", "sb:6.6.10-11", "high"),
    R("prana-vasu", "urjasvati", "spouse_of", "sb:6.6.12", "high"),
    R("prana-vasu", "saha", "father_of", "sb:6.6.12", "high"),
    R("prana-vasu", "ayus", "father_of", "sb:6.6.12", "high"),
    R("prana-vasu", "purojava", "father_of", "sb:6.6.12", "high"),
    R("urjasvati", "saha", "mother_of", "sb:6.6.12", "high"),
    R("urjasvati", "ayus", "mother_of", "sb:6.6.12", "high"),
    R("urjasvati", "purojava", "mother_of", "sb:6.6.12", "high"),
    R("dhruva-vasu", "dharani-vasu", "spouse_of", "sb:6.6.12", "high"),
    R("arka-vasu", "vasana", "spouse_of", "sb:6.6.13", "high"),
    R("arka-vasu", "tarsha", "father_of", "sb:6.6.13", "high"),
    R("vasana", "tarsha", "mother_of", "sb:6.6.13", "high"),
    R("agni-vasu", "dhara", "spouse_of", "sb:6.6.13", "high"),
    R("agni-vasu", "dravinaka", "father_of", "sb:6.6.13", "high"),
    R("dhara", "dravinaka", "mother_of", "sb:6.6.13", "high"),
    R("dosha-vasu", "sharvari", "spouse_of", "sb:6.6.14", "high"),
    R("dosha-vasu", "shishumara", "father_of", "sb:6.6.14", "high"),
    R("sharvari", "shishumara", "mother_of", "sb:6.6.14", "high"),
    R("vibhavasu-vasu", "usha-vasu", "spouse_of", "sb:6.6.16", "high"),
    R("vibhavasu-vasu", "vyushta", "father_of", "sb:6.6.16", "high"),
    R("vibhavasu-vasu", "rocisha", "father_of", "sb:6.6.16", "high"),
    R("vibhavasu-vasu", "atapa", "father_of", "sb:6.6.16", "high"),
    R("usha-vasu", "vyushta", "mother_of", "sb:6.6.16", "high"),
    R("usha-vasu", "rocisha", "mother_of", "sb:6.6.16", "high"),
    R("usha-vasu", "atapa", "mother_of", "sb:6.6.16", "high"),
    R("atapa", "panchayama", "father_of", "sb:6.6.16", "high"),
)

# ---------------------------------------------------------------- Rudras, Maruts, classes, gurus
RUDRAS_11 = ["raivata-rudra", "aja-rudra", "bhava-rudra", "bhima-rudra", "vama-rudra", "ugra-rudra", "vrishakapi", "ajaikapat", "ahirbradhna", "bahurupa-rudra", "mahan-rudra"]
for r in RUDRAS_11:
    add(R("bhuta-prajapati", r, "father_of", "sb:6.6.17-18", "high"), R("sarupa", r, "mother_of", "sb:6.6.17-18", "high"))

add(
    R("indra", "maruts", "sibling_of", "sb:6.18.63|Dear Indra, we are the Maruts, your brothers", "high"),
    R("kasyapa", "adityas", "father_of", "sb:6.6.38-39", "high"),
    R("aditi", "adityas", "mother_of", "sb:6.6.38-39", "high"),
    R("devas", "brahma", "created_by", "sb:3.20.22", "high"),
    R("asuras", "brahma", "created_by", "sb:3.20.23", "high"),
    R("yakshas", "brahma", "created_by", "sb:3.20.19", "high"),
    R("rakshasas", "brahma", "created_by", "sb:3.20.19", "high"),
    R("gandharvas", "brahma", "created_by", "sb:3.20.38", "high"),
    R("apsaras", "brahma", "created_by", "sb:3.20.38", "high"),
    R("bhutas", "brahma", "created_by", "sb:3.20.40", "high"),
    R("pisachas", "brahma", "created_by", "sb:3.20.40", "high"),
    R("sadhyas", "brahma", "created_by", "sb:3.20.42", "high"),
    R("pitris", "brahma", "created_by", "sb:3.20.42", "high"),
    R("siddhas", "brahma", "created_by", "sb:3.20.44", "high"),
    R("vidyadharas", "brahma", "created_by", "sb:3.20.44", "high"),
    R("kimpurushas", "brahma", "created_by", "sb:3.20.45", "high"),
    R("kinnaras", "brahma", "created_by", "sb:3.20.45", "high"),
    R("nagas", "brahma", "created_by", "sb:3.20.48", "high"),
    R("brihaspati", "indra", "guru_of", "sb:6.7.9", "high"),
    R("brihaspati", "devas", "guru_of", "sb:9.14.5", "high"),
    R("shukra", "asuras", "guru_of", "sb:7.5.1", "high"),
    R("shukra", "hiranyakashipu", "guru_of", "sb:7.5.28", "high"),
    R("shukra", "bali", "guru_of", "sb:8.20.1", "high"),
    R("shukra", "shanda", "father_of", "sb:7.5.1", "high"),
    R("shukra", "amarka", "father_of", "sb:7.5.1", "high"),
    R("shanda", "prahlada", "guru_of", "sb:7.5.15", "high"),
    R("amarka", "prahlada", "guru_of", "sb:7.5.15", "high"),
    R("vayu", "hanuman", "father_of", "wiki:Hanuman|Vayu is the father of Hanuman by Anjana", "medium"),
    R("anjana", "hanuman", "mother_of", "wiki:Hanuman|Anjana, an apsara cursed to be born as a vanara, is the mother of Hanuman", "medium"),
)
