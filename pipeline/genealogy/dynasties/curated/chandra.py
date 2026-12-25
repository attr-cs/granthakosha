"""Chandra Vamsha (lunar dynasty): Brahma -> Atri -> Soma (Candra) -> Budha -> Pururavas ->
Ayus -> Nahusha -> Yayati -> Puru -> ... -> Kuru -> Shantanu -> Pandavas/Kauravas ->
Parikshit -> Janamejaya -> ... -> Kshemaka; plus the lines of Yayati's sons Anu, Druhyu,
Turvasu and the Kashi, Magadha and Panchala lines.

Primary source: Bhagavata Purana 9.14-9.23 (verse-cited), with Mahabharata (Critical Edition)
1.90, 1.94-1.108, 1.120-1.123, 1.155-1.157, 1.211-213, 5.190-193, 14.65 for the epic
narratives (Draupadi, Shikhandin, Subhadra, Parikshit).
"""
from model import B, F, M, SP, SIB, G, INC, DESC


def f(a, b, ref, conf="high"):
    F(a, b, f"Bhagavata {ref}", conf)


def m(a, b, ref, conf="high"):
    M(a, b, f"Bhagavata {ref}", conf)


def sp(a, b, ref, conf="high"):
    SP(a, b, f"Bhagavata {ref}", conf)


def mbh(a, b, ref, conf="high"):
    F(a, b, f"Mahabharata {ref}", conf)


def mbhm(a, b, ref, conf="high"):
    M(a, b, f"Mahabharata {ref}", conf)


def mbhsp(a, b, ref, conf="high"):
    SP(a, b, f"Mahabharata {ref}", conf)


def K(id, name, sa, aliases=(), desc="", gender="m", type="king"):
    return B(id, name, sa, list(aliases), type, desc, gender)


BEINGS = [
    # --- Chandra's birth, Budha, Pururavas (9.14) --------------------------
    K("devayani", "Devayani", "devayānī", ["Devayānī"], "Daughter of Śukrācārya; wife of Yayāti; mother of Yadu and Turvasu.", "f"),
    K("sharmishtha", "Sharmishtha", "śarmiṣṭhā", ["Śarmiṣṭhā"], "Daughter of Vṛṣaparvan; wife of Yayāti; mother of Druhyu, Anu and Pūru.", "f"),
    K("vrishaparva", "Vrishaparvan", "vṛṣaparvan", ["Vṛṣaparvan"], "Asura king; father of Śarmiṣṭhā.", "m", "asura"),
    K("yayati", "Yayati", "yayāti", ["Yayāti", "Yayaati"], "Son of Nahuṣa; emperor who divided the earth among his five sons Yadu, Turvasu, Druhyu, Anu and Pūru.", "m"),
    K("yadu", "Yadu", "yadu", ["Yadu"], "Eldest son of Yayāti and Devayānī; ancestor of the Yādavas (Kṛṣṇa's line).", "m"),
    K("turvasu", "Turvasu", "turvasu", ["Turvasu"], "Son of Yayāti and Devayānī; ancestor of the Turvasu line.", "m"),
    K("druhyu", "Druhyu", "druhyu", ["Druhyu"], "Son of Yayāti and Śarmiṣṭhā; ancestor of the Druhyu line.", "m"),
    K("anu", "Anu", "anu", ["Anu"], "Son of Yayāti and Śarmiṣṭhā; ancestor of the Anu line (Uśīnara, Śibi, Aṅga).", "m"),
    K("puru", "Puru", "pūru", ["Pūru"], "Youngest son of Yayāti and Śarmiṣṭhā; ancestor of the Pūru/Kuru line (the Pāṇḍavas and Kauravas).", "m"),
    K("nahusha", "Nahusha", "nahuṣa", ["Nahuṣa"], "Son of Āyu; father of Yayāti and five other sons; became Indra for a time.", "m"),
    K("yati", "Yati", "yati", ["Yati"], "Eldest son of Nahuṣa; took to asceticism.", "m"),
    K("samyati", "Samyati", "saṃyāti", ["Saṃyāti"], "Son of Nahuṣa.", "m"),
    K("ayati", "Ayati", "āyati", ["Āyati"], "Son of Nahuṣa.", "m"),
    K("viyati", "Viyati", "viyati", ["Viyati"], "Son of Nahuṣa.", "m"),
    K("kriti-nahusha", "Kriti", "kṛti", ["Kṛti"], "Son of Nahuṣa.", "m"),
    K("ayus", "Ayus", "āyu", ["Āyu", "Āyus"], "Son of Purūravā and Urvaśī; father of Nahuṣa, Kṣatravṛddha, Rajī, Rābha and Anenā.", "m"),
    K("shrutayu-aila", "Shrutayu", "śrutāyu", ["Śrutāyu"], "Son of Purūravā and Urvaśī; father of Vasumān.", "m"),
    K("satyayu", "Satyayu", "satyāyu", ["Satyāyu"], "Son of Purūravā and Urvaśī; father of Śrutañjaya.", "m"),
    K("raya", "Raya", "raya", ["Raya"], "Son of Purūravā and Urvaśī; father of Eka.", "m"),
    K("vijaya-aila", "Vijaya", "vijaya", ["Vijaya"], "Son of Purūravā and Urvaśī; father of Bhīma.", "m"),
    K("jaya-aila", "Jaya", "jaya", ["Jaya"], "Son of Purūravā and Urvaśī; father of Amita.", "m"),
    K("vasuman", "Vasuman", "vasumān", ["Vasumān"], "Son of Śrutāyu (Bhagavata 9.15.2).", "m"),
    K("shrutanjaya", "Shrutanjaya", "śrutañjaya", ["Śrutañjaya"], "Son of Satyāyu (Bhagavata 9.15.2).", "m"),
    K("eka", "Eka", "eka", ["Eka"], "Son of Raya (Bhagavata 9.15.2).", "m"),
    K("amita", "Amita", "amita", ["Amita"], "Son of Jaya (Bhagavata 9.15.2).", "m"),
    K("bhima-aila", "Bhima", "bhīma", ["Bhīma"], "Son of Vijaya; father of Kāñcana (Bhagavata 9.15.2).", "m"),
    K("kancana", "Kancana", "kāñcana", ["Kāñcana"], "Son of Bhīma; father of Hotraka (Bhagavata 9.15.2).", "m"),
    K("hotraka", "Hotraka", "hotraka", ["Hotraka"], "Son of Kāñcana; father of Jahnu (Bhagavata 9.15.2).", "m"),
    K("jahnu-aila", "Jahnu", "jahnu", ["Jahnu"], "Son of Hotraka; drank the Ganges in one sip; father of Pūru (Bhagavata 9.15.2-4).", "m"),
    K("puru-aila", "Puru", "puru", ["Puru"], "Son of Jahnu; father of Balāka (Bhagavata 9.15.4).", "m"),
    K("balaka", "Balaka", "balāka", ["Balāka"], "Son of Puru; father of Ajaka (Bhagavata 9.15.4).", "m"),
    K("ajaka", "Ajaka", "ajaka", ["Ajaka"], "Son of Balāka; father of Kuśa (Bhagavata 9.15.4).", "m"),
    K("kusha-aila", "Kusha", "kuśa", ["Kuśa"], "Son of Ajaka; father of Kuśāmbu, Tanaya, Vasu and Kuśanābha (Bhagavata 9.15.4).", "m"),
    K("kushambu", "Kushambu", "kuśāmbu", ["Kuśāmbu"], "Son of Kuśa; father of Gādhi (Bhagavata 9.15.4).", "m"),
    K("tanaya", "Tanaya", "tanaya", ["Tanaya"], "Son of Kuśa (Bhagavata 9.15.4).", "m"),
    K("vasu-kusha", "Vasu", "vasu", ["Vasu"], "Son of Kuśa (Bhagavata 9.15.4).", "m"),
    K("kushanabha", "Kushanabha", "kuśanābha", ["Kuśanābha"], "Son of Kuśa (Bhagavata 9.15.4).", "m"),
    K("gadhi", "Gadhi", "gādhi", ["Gādhi"], "King of Kānyakubja; son of Kuśāmbu; father of Satyavatī and Viśvāmitra.", "m"),
    K("richika", "Ricika", "ṛcīka", ["Ṛcīka"], "Brahmin sage; husband of Satyavatī (Gādhi's daughter) and father of Jamadagni.", "m", "rishi"),
    K("satyavati-kaushiki", "Satyavati (Kaushiki)", "satyavatī", ["Satyavatī", "Kauśikī"], "Daughter of Gādhi; wife of Ṛcīka; mother of Jamadagni; became the river Kauśikī.", "f"),
    K("vishvamitra", "Vishvamitra", "viśvāmitra", ["Viśvāmitra", "Kauśika"], "Son of Gādhi; became a brahmarṣi; father of Śakuntalā and of 101 sons headed by Madhucchandā.", "m", "rishi"),
    K("madhucchandas", "Madhucchanda", "madhucchandā", ["Madhucchandā"], "Middle son of Viśvāmitra; accepted Śunaḥśepa as eldest brother (Bhagavata 9.16.29-35).", "m", "rishi"),
    K("shunahshepa", "Shunahshepa", "śunaḥśepa", ["Śunaḥśepa", "Devarāta"], "Son of Ajīgarta of the Bhṛgu line; adopted by Viśvāmitra as Devarāta (Bhagavata 9.16.30-36).", "m", "rishi"),
    K("menaka", "Menaka", "menakā", ["Menakā"], "Celestial nymph (apsaras); mother of Śakuntalā by Viśvāmitra.", "f", "apsara"),
    K("shakuntala", "Shakuntala", "śakuntalā", ["Śakuntalā"], "Daughter of Viśvāmitra and Menakā, raised by Kaṇva; wife of Duṣmanta; mother of Bharata.", "f", "human"),
    K("dushmanta", "Dushmanta", "duṣmanta", ["Duṣmanta"], "Son of Rebhi; king of the Pūru line; husband of Śakuntalā; father of Bharata.", "m"),
    K("bharata-daushyanti", "Bharata", "bharata", ["Bharata", "Bharata Cakravartī"], "Son of Duṣmanta and Śakuntalā; emperor after whom Bhārata is named; adopted Bharadvāja as Vitatha.", "m"),
    K("bharadvaja", "Vitatha", "bharadvaja", ["Vitatha", "Bharadvāja", "Bharadvāja (son of Bṛhaspati)"], "Son of Bṛhaspati and Mamatā, delivered by the Maruts and adopted by Bharata as Vitatha; father of Manyu.", "m", "rishi"),
    K("mamata", "Mamata", "mamatā", ["Mamatā"], "Wife of Utathya; mother of Bharadvāja (Vitatha) by Bṛhaspati.", "f", "human"),
    K("utathya", "Utathya", "utathya", ["Utathya"], "Sage; husband of Mamatā.", "m", "rishi"),
    K("manyu", "Manyu", "manyu", ["Manyu"], "Son of Vitatha; father of Bṛhatkṣatra, Jaya, Mahāvīrya, Nara and Garga (Bhagavata 9.21.1).", "m"),
    K("brihatkshatra", "Brihatkshatra", "bṛhatkṣatra", ["Bṛhatkṣatra"], "Son of Manyu; father of Hastī (Bhagavata 9.21.1, 9.21.19).", "m"),
    K("jaya-vitatha", "Jaya", "jaya", ["Jaya"], "Son of Manyu (Bhagavata 9.21.1).", "m"),
    K("mahavirya-vitatha", "Mahavirya", "mahāvīrya", ["Mahāvīrya"], "Son of Manyu; father of Duritakṣaya (Bhagavata 9.21.1, 9.21.19).", "m"),
    K("nara-vitatha", "Nara", "nara", ["Nara"], "Son of Manyu; father of Saṅkṛti (Bhagavata 9.21.1).", "m"),
    K("garga", "Garga", "garga", ["Garga"], "Son of Manyu; father of Śini (Bhagavata 9.21.1, 9.21.19).", "m"),
    K("sankriti", "Sankriti", "saṅkṛti", ["Saṅkṛti"], "Son of Nara; father of Guru and Rantideva (Bhagavata 9.21.1-2).", "m"),
    K("guru-sankriti", "Guru", "guru", ["Guru"], "Son of Saṅkṛti (Bhagavata 9.21.2).", "m"),
    K("rantideva", "Rantideva", "rantideva", ["Rantideva"], "Son of Saṅkṛti; famous for his charity and compassion (Bhagavata 9.21.2-18).", "m"),
    K("shini-garga", "Shini", "śini", ["Śini"], "Son of Garga; father of Gārgya (Bhagavata 9.21.19).", "m"),
    K("gargya", "Gargya", "gārgya", ["Gārgya"], "Son of Śini; his descendants became brahmins (Bhagavata 9.21.19).", "m"),
    K("duritakshaya", "Duritakshaya", "duritakṣaya", ["Duritakṣaya"], "Son of Mahāvīrya; father of Trayyāruṇi, Kavi and Puṣkarāruṇi (Bhagavata 9.21.19).", "m"),
    K("trayyaruni", "Trayyaruni", "trayyāruṇi", ["Trayyāruṇi"], "Son of Duritakṣaya; became a brahmin (Bhagavata 9.21.19).", "m", "rishi"),
    K("kavi-duritakshaya", "Kavi", "kavi", ["Kavi"], "Son of Duritakṣaya; became a brahmin (Bhagavata 9.21.19).", "m", "rishi"),
    K("pushkararuni", "Pushkararuni", "puṣkarāruṇi", ["Puṣkarāruṇi"], "Son of Duritakṣaya; became a brahmin (Bhagavata 9.21.19).", "m", "rishi"),
    K("hasti", "Hasti", "hastī", ["Hastī"], "Son of Bṛhatkṣatra; founded Hastināpura (Bhagavata 9.21.19-21).", "m"),
    K("ajamidha", "Ajamidha", "ajamīḍha", ["Ajamīḍha"], "Son of Hastī; father of Ajamīḍha-line kings (Bṛhadiṣu, Ṛkṣa, Nīla) and of Dvimīḍha and Purumīḍha.", "m"),
    K("dvimidha", "Dvimidha", "dvimīḍha", ["Dvimīḍha"], "Son of Hastī; ancestor of the Dvimīḍha line (Bhagavata 9.21.21, 9.21.27-30).", "m"),
    K("purumidha", "Purumidha", "purumīḍha", ["Purumīḍha"], "Son of Hastī; died sonless (Bhagavata 9.21.21, 9.21.30).", "m"),
    K("brihadishu", "Brihadishu", "bṛhadiṣu", ["Bṛhadiṣu"], "Son of Ajamīḍha; ancestor of the Bṛhadiṣu line (Bhagavata 9.21.22-26).", "m"),
    K("brihaddhanu", "Brihaddhanu", "bṛhaddhanu", ["Bṛhaddhanu"], "Son of Bṛhadiṣu (Bhagavata 9.21.22).", "m"),
    K("brihatkaya", "Brihatkaya", "bṛhatkāya", ["Bṛhatkāya"], "Son of Bṛhaddhanu (Bhagavata 9.21.22).", "m"),
    K("jayadratha-ajamidha", "Jayadratha", "jayadratha", ["Jayadratha"], "Son of Bṛhatkāya; father of Viśada (Bhagavata 9.21.22-23).", "m"),
    K("vishada", "Vishada", "viśada", ["Viśada"], "Son of Jayadratha; father of Syenajit (Bhagavata 9.21.23).", "m"),
    K("syenajit", "Syenajit", "syenajit", ["Syenajit"], "Son of Viśada; father of Rucirāśva, Dṛḍhahanu, Kāśya and Vatsa (Bhagavata 9.21.23).", "m"),
    K("ruciraashva", "Ruciraashva", "rucirāśva", ["Rucirāśva"], "Son of Syenajit; father of Pāra (Bhagavata 9.21.23-24).", "m"),
    K("dridhahanu", "Dridhahanu", "dṛḍhahanu", ["Dṛḍhahanu"], "Son of Syenajit (Bhagavata 9.21.23).", "m"),
    K("kashya-ajamidha", "Kashya", "kāśya", ["Kāśya"], "Son of Syenajit (Bhagavata 9.21.23).", "m"),
    K("vatsa-syenajit", "Vatsa", "vatsa", ["Vatsa"], "Son of Syenajit (Bhagavata 9.21.23).", "m"),
    K("para", "Para", "pāra", ["Pāra"], "Son of Rucirāśva; father of Pṛthusena and Nīpa (Bhagavata 9.21.24).", "m"),
    K("prithusena", "Prithusena", "pṛthusena", ["Pṛthusena"], "Son of Pāra (Bhagavata 9.21.24).", "m"),
    K("nipa-ajamidha", "Nipa", "nīpa", ["Nīpa"], "Son of Pāra; had a hundred sons; father of Brahmadatta by Kṛtvī (Bhagavata 9.21.24-25).", "m"),
    K("brahmadatta", "Brahmadatta", "brahmadatta", ["Brahmadatta"], "Son of Nīpa and Kṛtvī; great yogi; father of Viṣvaksena by Sarasvatī (Bhagavata 9.21.25).", "m"),
    K("kritvi", "Kritvi", "kṛtvī", ["Kṛtvī"], "Daughter of Śuka; wife of Nīpa; mother of Brahmadatta (Bhagavata 9.21.25).", "f", "human"),
    K("sarasvati-brahmadatta", "Sarasvati", "sarasvatī", ["Sarasvatī"], "Wife of Brahmadatta; mother of Viṣvaksena (Bhagavata 9.21.25).", "f", "human"),
    K("vishvaksena", "Vishvaksena", "viṣvaksena", ["Viṣvaksena"], "Son of Brahmadatta and Sarasvatī; compiled a yoga system; father of Udaksena (Bhagavata 9.21.25-26).", "m"),
    K("udaksena", "Udaksena", "udaksena", ["Udaksena"], "Son of Viṣvaksena; father of Bhallāṭa (Bhagavata 9.21.26).", "m"),
    K("bhallata", "Bhallata", "bhallāṭa", ["Bhallāṭa"], "Son of Udaksena (Bhagavata 9.21.26).", "m"),
    K("yavinara-dvimidha", "Yavinara", "yavīnara", ["Yavīnara"], "Son of Dvimīḍha; father of Kṛtimān (Bhagavata 9.21.27).", "m"),
    K("kritiman", "Kritiman", "kṛtimān", ["Kṛtimān"], "Son of Yavīnara; father of Satyadhṛti (Bhagavata 9.21.27).", "m"),
    K("satyadhriti-dvimidha", "Satyadhriti", "satyadhṛti", ["Satyadhṛti"], "Son of Kṛtimān; father of Dṛḍhanemi (Bhagavata 9.21.27).", "m"),
    K("dridhanemi", "Dridhanemi", "dṛḍhanemi", ["Dṛḍhanemi"], "Son of Satyadhṛti; father of Supārśva (Bhagavata 9.21.27).", "m"),
    K("suparshva", "Suparshva", "supārśva", ["Supārśva"], "Son of Dṛḍhanemi; father of Sumati (Bhagavata 9.21.27-28).", "m"),
    K("sumati-dvimidha", "Sumati", "sumati", ["Sumati"], "Son of Supārśva; father of Sannatimān (Bhagavata 9.21.28).", "m"),
    K("sannatiman", "Sannatiman", "sannatimān", ["Sannatimān"], "Son of Sumati; father of Kṛtī (Bhagavata 9.21.28).", "m"),
    K("kriti-dvimidha", "Kriti", "kṛtī", ["Kṛtī"], "Son of Sannatimān; achieved mystic power from Brahmā; father of Nīpa (Bhagavata 9.21.28).", "m", "rishi"),
    K("nipa-dvimidha", "Nipa", "nīpa", ["Nīpa"], "Son of Kṛtī; father of Udgrāyudha (Bhagavata 9.21.28).", "m"),
    K("udgrayudha", "Udgrayudha", "udgrāyudha", ["Udgrāyudha"], "Son of Nīpa; father of Kṣemya (Bhagavata 9.21.28).", "m"),
    K("kshemya", "Kshemya", "kṣemya", ["Kṣemya"], "Son of Udgrāyudha; father of Suvīra (Bhagavata 9.21.28).", "m"),
    K("suvira", "Suvira", "suvīra", ["Suvīra"], "Son of Kṣemya; father of Ripuñjaya (Bhagavata 9.21.28).", "m"),
    K("ripunjaya-dvimidha", "Ripunjaya", "ripuñjaya", ["Ripuñjaya"], "Son of Suvīra; father of Bahuratha (Bhagavata 9.21.28-30).", "m"),
    K("bahuratha", "Bahuratha", "bahuratha", ["Bahuratha"], "Son of Ripuñjaya (Bhagavata 9.21.30).", "m"),
    K("nalini", "Nalini", "nalinī", ["Nalinī"], "Wife of Ajamīḍha; mother of Nīla (Bhagavata 9.21.30).", "f", "human"),
    K("nila", "Nila", "nīla", ["Nīla"], "Son of Ajamīḍha and Nalinī; father of Śānti (Bhagavata 9.21.30).", "m"),
    K("shanti", "Shanti", "śānti", ["Śānti"], "Son of Nīla; father of Suśānti (Bhagavata 9.21.30-31).", "m"),
    K("sushanti", "Sushanti", "suśānti", ["Suśānti"], "Son of Śānti; father of Puruja (Bhagavata 9.21.31).", "m"),
    K("puruja", "Puruja", "puruja", ["Puruja"], "Son of Suśānti; father of Arka (Bhagavata 9.21.31).", "m"),
    K("arka", "Arka", "arka", ["Arka"], "Son of Puruja; father of Bharmyāśva (Bhagavata 9.21.31).", "m"),
    K("bharmyashva", "Bharmyashva", "bharmyāśva", ["Bharmyāśva"], "Son of Arka; father of Mudgala, Yavīnara, Bṛhadviśva, Kāmpilla and Sañjaya (the Pañcālas).", "m"),
    K("mudgala", "Mudgala", "mudgala", ["Mudgala"], "Son of Bharmyāśva; father of Divodāsa and Ahalyā; ancestor of the Maudgalya brahmins.", "m", "rishi"),
    K("yavinara-bharmyashva", "Yavinara", "yavīnara", ["Yavīnara"], "Son of Bharmyāśva; one of the Pañcālas (Bhagavata 9.21.31).", "m"),
    K("brihadivishva", "Brihadivishva", "bṛhadviśva", ["Bṛhadviśva"], "Son of Bharmyāśva; one of the Pañcālas (Bhagavata 9.21.31).", "m"),
    K("kampilla", "Kampilla", "kāmpilla", ["Kāmpilla"], "Son of Bharmyāśva; one of the Pañcālas (Bhagavata 9.21.31).", "m"),
    K("sanjaya-bharmyashva", "Sanjaya", "sañjaya", ["Sañjaya"], "Son of Bharmyāśva; one of the Pañcālas (Bhagavata 9.21.31).", "m"),
    K("divodasa-panchala", "Divodasa", "divodāsa", ["Divodāsa"], "Son of Mudgala; father of Mitrāyu (Bhagavata 9.21.34, 9.22.1).", "m"),
    K("ahalya", "Ahalya", "ahalyā", ["Ahalyā"], "Daughter of Mudgala; wife of Gautama; mother of Śatānanda (Bhagavata 9.21.34).", "f", "human"),
    K("gautama", "Gautama", "gautama", ["Gautama", "Gautama Muni"], "Sage; husband of Ahalyā; father of Śatānanda (Bhagavata 9.21.34).", "m", "rishi"),
    K("shata-ananda", "Shatananda", "śatānanda", ["Śatānanda"], "Son of Gautama and Ahalyā; father of Satyadhṛti (Bhagavata 9.21.34-35).", "m", "rishi"),
    K("satyadhriti-mudgala", "Satyadhriti", "satyadhṛti", ["Satyadhṛti"], "Son of Śatānanda; expert archer; father of Śaradvān (Bhagavata 9.21.35).", "m", "rishi"),
    K("sharadvana", "Sharadvana", "śaradvān", ["Śaradvān"], "Son of Satyadhṛti; father of Kṛpa and Kṛpī (Bhagavata 9.21.35-36).", "m", "rishi"),
    K("kripa", "Kripa", "kṛpa", ["Kṛpa", "Kṛpācārya"], "Son of Śaradvān; found and raised by Śāntanu; teacher of the Kauravas and Pāṇḍavas.", "m", "rishi"),
    K("kripi", "Kripi", "kṛpī", ["Kṛpī"], "Daughter of Śaradvān; twin sister of Kṛpa; wife of Droṇa; mother of Aśvatthāmā.", "f", "human"),
    K("drona", "Drona", "droṇa", ["Droṇa", "Droṇācārya", "Bhāradvāja"], "Son of Bharadvāja (born from a pot); husband of Kṛpī; father of Aśvatthāmā; teacher of the Kauravas and Pāṇḍavas.", "m", "rishi"),
    K("ashvatthama", "Ashvatthama", "aśvatthāmā", ["Aśvatthāmā"], "Son of Droṇa and Kṛpī; warrior and brahmin.", "m", "human"),
    K("mitrayu", "Mitrayu", "mitrāyu", ["Mitrāyu"], "Son of Divodāsa; father of Cyavana, Sudāsa, Sahadeva and Somaka (Bhagavata 9.22.1).", "m"),
    K("cyavana-divodasa", "Cyavana", "cyavana", ["Cyavana"], "Son of Mitrāyu (Bhagavata 9.22.1).", "m"),
    K("sudasa-panchala", "Sudasa", "sudāsa", ["Sudāsa"], "Son of Mitrāyu (Bhagavata 9.22.1).", "m"),
    K("sahadeva-divodasa", "Sahadeva", "sahadeva", ["Sahadeva"], "Son of Mitrāyu (Bhagavata 9.22.1).", "m"),
    K("somaka", "Somaka", "somaka", ["Somaka"], "Son of Mitrāyu; father of Jantu and of a hundred sons headed by Pṛṣata (Bhagavata 9.22.1-2).", "m"),
    K("jantu", "Jantu", "jantu", ["Jantu"], "Son of Somaka (Bhagavata 9.22.1).", "m"),
    K("prishata", "Prishata", "pṛṣata", ["Pṛṣata"], "Youngest of Somaka's hundred sons; father of Drupada (Bhagavata 9.22.2).", "m"),
    K("drupada", "Drupada", "drupada", ["Drupada", "Yajñasena"], "Son of Pṛṣata; king of Pañcāla; father of Draupadī, Dhṛṣṭadyumna and Śikhaṇḍin.", "m"),
    K("prishati", "Prishati", "pṛṣatī", ["Pṛṣatī"], "Wife of Drupada; mother of Draupadī and Dhṛṣṭadyumna (Mahabharata 1.155.47-50).", "f", "human"),
    K("draupadi", "Draupadi", "draupadī", ["Draupadī", "Kṛṣṇā", "Pāñcālī"], "Daughter of Drupada; wife of the five Pāṇḍavas; mother of their five sons.", "f", "human"),
    K("dhrishtadyumna", "Dhrishtadyumna", "dhṛṣṭadyumna", ["Dhṛṣṭadyumna"], "Son of Drupada; commander of the Pāṇḍava army; father of Dhṛṣṭaketu (Bhagavata 9.22.3).", "m"),
    K("dhrishtaketu-panchala", "Dhrishtaketu", "dhṛṣṭaketu", ["Dhṛṣṭaketu"], "Son of Dhṛṣṭadyumna (Bhagavata 9.22.3).", "m"),
    K("shikhandin", "Shikhandin", "śikhaṇḍin", ["Śikhaṇḍin", "Śikhaṇḍinī"], "Child of Drupada born as a daughter (Śikhaṇḍinī) and transformed into a man; fought Bhīṣma (Mahabharata 5.190-193).", "m", "human"),
    K("riksha-ajamidha", "Riksha", "ṛkṣa", ["Ṛkṣa"], "Son of Ajamīḍha; father of Saṃvaraṇa (Bhagavata 9.22.4).", "m"),
    K("samvarana", "Samvarana", "saṃvaraṇa", ["Saṃvaraṇa"], "Son of Ṛkṣa; husband of Tapatī; father of Kuru (Bhagavata 9.22.4-5).", "m"),
    K("kuru", "Kuru", "kuru", ["Kuru"], "Son of Saṃvaraṇa and Tapatī; king of Kurukṣetra; father of Parīkṣi, Sudhanu, Jahnu and Niṣadha.", "m"),
    K("parikshit-kuru", "Parikshit", "parīkṣi", ["Parīkṣi"], "Son of Kuru; died sonless (Bhagavata 9.22.4, 9.22.9).", "m"),
    K("sudhanu", "Sudhanu", "sudhanu", ["Sudhanu"], "Son of Kuru; father of Suhotra (Bhagavata 9.22.4-5).", "m"),
    K("jahnu-kuru", "Jahnu", "jahnu", ["Jahnu"], "Son of Kuru; father of Suratha (Bhagavata 9.22.4, 9.22.9).", "m"),
    K("nishadha-kuru", "Nishadha", "niṣadha", ["Niṣadha"], "Son of Kuru (Bhagavata 9.22.4).", "m"),
    K("suhotra-kuru", "Suhotra", "suhotra", ["Suhotra"], "Son of Sudhanu; father of Cyavana (Bhagavata 9.22.4-5).", "m"),
    K("chyavana-kuru", "Cyavana", "cyavana", ["Cyavana"], "Son of Suhotra; father of Kṛtī (Bhagavata 9.22.4-5).", "m"),
    K("kriti-kuru", "Kriti", "kṛtī", ["Kṛtī"], "Son of Cyavana; father of Uparicara Vasu (Bhagavata 9.22.5-6).", "m"),
    K("uparicara-vasu", "Uparicara Vasu", "uparicara vasu", ["Uparicara Vasu", "Vasu"], "Son of Kṛtī; king of Cedi; father of Bṛhadratha, Kuśāmba, Matsya, Pratyagra and Cedipa.", "m"),
    K("brihadratha-vasu", "Brihadratha", "bṛhadratha", ["Bṛhadratha"], "Son of Uparicara Vasu; king of Magadha; father of Jarāsandha.", "m"),
    K("kushamba-vasu", "Kushamba", "kuśāmba", ["Kuśāmba"], "Son of Uparicara Vasu; ruler of Cedi (Bhagavata 9.22.6).", "m"),
    K("matsya-vasu", "Matsya", "matsya", ["Matsya"], "Son of Uparicara Vasu; ruler of Cedi (Bhagavata 9.22.6).", "m"),
    K("pratyagra-vasu", "Pratyagra", "pratyagra", ["Pratyagra"], "Son of Uparicara Vasu; ruler of Cedi (Bhagavata 9.22.6).", "m"),
    K("cedipa-vasu", "Cedipa", "cedipa", ["Cedipa"], "Son of Uparicara Vasu; ruler of Cedi (Bhagavata 9.22.6).", "m"),
    K("kushagra", "Kushagra", "kuśāgra", ["Kuśāgra"], "Son of Bṛhadratha; father of Ṛṣabha (Bhagavata 9.22.7).", "m"),
    K("rishabha-kushagra", "Rishabha", "ṛṣabha", ["Ṛṣabha"], "Son of Kuśāgra; father of Satyahita (Bhagavata 9.22.7).", "m"),
    K("satyahita", "Satyahita", "satyahita", ["Satyahita"], "Son of Ṛṣabha; father of Puṣpavān (Bhagavata 9.22.7).", "m"),
    K("pushpavan", "Pushpavan", "puṣpavān", ["Puṣpavān"], "Son of Satyahita; father of Jahu (Bhagavata 9.22.7).", "m"),
    K("jahu", "Jahu", "jahu", ["Jahu"], "Son of Puṣpavān (Bhagavata 9.22.7).", "m"),
    K("jarasandha", "Jarasandha", "jarāsandha", ["Jarāsandha"], "Son of Bṛhadratha by another wife, joined by the demoness Jarā; king of Magadha; father of Sahadeva.", "m"),
    K("sahadeva-magadha", "Sahadeva", "sahadeva", ["Sahadeva"], "Son of Jarāsandha; ancestor of the future Magadha line (Bhagavata 9.22.9, 9.22.46).", "m"),
    K("somapi", "Somapi", "somāpi", ["Somāpi"], "Son of Sahadeva; father of Śrutaśravā (Bhagavata 9.22.9).", "m"),
    K("shrutashrava-somapi", "Shrutashrava", "śrutaśravā", ["Śrutaśravā"], "Son of Somāpi (Bhagavata 9.22.9).", "m"),
    K("suratha-kuru", "Suratha", "suratha", ["Suratha"], "Son of Jahnu (son of Kuru); father of Vidūratha (Bhagavata 9.22.9-10).", "m"),
    K("viduratha-kuru", "Viduratha", "vidūratha", ["Vidūratha"], "Son of Suratha; father of Sārvabhauma (Bhagavata 9.22.10).", "m"),
    K("sarvabhauma", "Sarvabhauma", "sārvabhauma", ["Sārvabhauma"], "Son of Vidūratha; father of Jayasena (Bhagavata 9.22.10).", "m"),
    K("jayasena-kuru", "Jayasena", "jayasena", ["Jayasena"], "Son of Sārvabhauma; father of Rādhika (Bhagavata 9.22.10).", "m"),
    K("radhika", "Radhika", "rādhika", ["Rādhika"], "Son of Jayasena; father of Ayutāyu (Bhagavata 9.22.10).", "m"),
    K("ayutayu-kuru", "Ayutayu", "ayutāyu", ["Ayutāyu"], "Son of Rādhika; father of Akrodhana (Bhagavata 9.22.10-11).", "m"),
    K("akrodhana", "Akrodhana", "akrodhana", ["Akrodhana"], "Son of Ayutāyu; father of Devātithi (Bhagavata 9.22.11).", "m"),
    K("devatithi", "Devatithi", "devātithi", ["Devātithi"], "Son of Akrodhana; father of Ṛkṣa (Bhagavata 9.22.11).", "m"),
    K("riksha-kuru", "Riksha", "ṛkṣa", ["Ṛkṣa"], "Son of Devātithi; father of Dilīpa (Bhagavata 9.22.11).", "m"),
    K("dilipa-kuru", "Dilipa", "dilīpa", ["Dilīpa"], "Son of Ṛkṣa; father of Pratīpa (Bhagavata 9.22.11).", "m"),
    K("pratipa", "Pratipa", "pratīpa", ["Pratīpa"], "Son of Dilīpa; father of Devāpi, Śāntanu and Bāhlīka (Bhagavata 9.22.11-12).", "m"),
    K("devapi", "Devapi", "devāpi", ["Devāpi"], "Eldest son of Pratīpa; retired to the forest; will restore the Soma dynasty in the next Satya-yuga.", "m"),
    K("shantanu", "Shantanu", "śāntanu", ["Śāntanu", "Mahābhiṣa"], "Son of Pratīpa; king of Hastināpura; husband of Gaṅgā and Satyavatī; father of Bhīṣma, Citrāṅgada and Vicitravīrya.", "m"),
    K("bahlika", "Bahlika", "bāhlīka", ["Bāhlīka"], "Son of Pratīpa; father of Somadatta (Bhagavata 9.22.12, 9.22.18).", "m"),
    K("somadatta-kuru", "Somadatta", "somadatta", ["Somadatta"], "Son of Bāhlīka; father of Bhūri, Bhūriśravā and Śala (Bhagavata 9.22.18).", "m"),
    K("bhuri", "Bhuri", "bhūri", ["Bhūri"], "Son of Somadatta (Bhagavata 9.22.18).", "m"),
    K("bhurishrava", "Bhurishrava", "bhūriśravā", ["Bhūriśravā"], "Son of Somadatta (Bhagavata 9.22.18).", "m"),
    K("shala", "Shala", "śala", ["Śala"], "Son of Somadatta (Bhagavata 9.22.18).", "m"),
    K("bhishma", "Bhishma", "bhīṣma", ["Bhīṣma", "Devavrata"], "Son of Śāntanu and Gaṅgā; took a vow of celibacy; grandsire of the Kurus.", "m"),
    K("chitrangada", "Chitrangada", "citrāṅgada", ["Citrāṅgada"], "Son of Śāntanu and Satyavatī; killed by a Gandharva of the same name.", "m"),
    K("vichitravirya", "Vichitravirya", "vicitravīrya", ["Vicitravīrya"], "Son of Śāntanu and Satyavatī; husband of Ambikā and Ambālikā; died childless.", "m"),
    K("ambika", "Ambika", "ambikā", ["Ambikā"], "Daughter of the king of Kāśī; wife of Vicitravīrya; mother of Dhṛtarāṣṭra by Vyāsa.", "f", "human"),
    K("ambalika", "Ambalika", "ambālikā", ["Ambālikā"], "Daughter of the king of Kāśī; wife of Vicitravīrya; mother of Pāṇḍu by Vyāsa.", "f", "human"),
    K("kashiraja", "King of Kashi", "kāśīrāja", ["Kāśīrāja"], "King of Kāśī; father of Ambikā and Ambālikā (Bhagavata 9.22.21-22).", "m"),
    K("dasi-vichitravirya", "Vichitravirya's maidservant", "dāsī", ["Dāsī", "Vicitravīrya's maidservant", "Maidservant"], "Maidservant of Vicitravīrya; mother of Vidura by Vyāsa (Bhagavata 9.22.25).", "f", "human"),
    K("dhritarashtra", "Dhritarashtra", "dhṛtarāṣṭra", ["Dhṛtarāṣṭra"], "Son of Vyāsa and Ambikā; blind king of Hastināpura; husband of Gāndhārī; father of the hundred Kauravas.", "m"),
    K("gandhari", "Gandhari", "gāndhārī", ["Gāndhārī"], "Daughter of Subala, king of Gāndhāra; wife of Dhṛtarāṣṭra; mother of the hundred Kauravas and Duḥśalā.", "f", "human"),
    K("subala", "Subala", "subala", ["Subala"], "King of Gāndhāra; father of Gāndhārī and Śakuni (Mahabharata 1.103.9-14).", "m"),
    K("shakuni", "Shakuni", "śakuni", ["Śakuni"], "Son of Subala; brother of Gāndhārī; maternal uncle of Duryodhana.", "m"),
    K("pandu", "Pandu", "pāṇḍu", ["Pāṇḍu"], "Son of Vyāsa and Ambālikā; king of Hastināpura; husband of Kuntī and Mādrī; father of the five Pāṇḍavas.", "m"),
    K("kunti", "Kunti", "kuntī", ["Kuntī", "Pṛthā", "Pritha"], "Daughter of Śūra; adopted by Kuntibhoja; wife of Pāṇḍu; mother of Karṇa, Yudhiṣṭhira, Bhīma and Arjuna.", "f", "human"),
    K("madri", "Madri", "mādrī", ["Mādrī"], "Sister of the king of Madra; second wife of Pāṇḍu; mother of Nakula and Sahadeva.", "f", "human"),
    K("vidura", "Vidura", "vidura", ["Vidura"], "Son of Vyāsa and Vicitravīrya's maidservant; half-brother of Dhṛtarāṣṭra and Pāṇḍu; counselor of the Kurus.", "m"),
    K("shura", "Shura", "śūra", ["Śūra", "Śūrasena"], "Yādava king; father of Vasudeva and Kuntī (Pṛthā) (Bhagavata 9.24.27-31).", "m"),
    K("marisha", "Marisha", "māriṣā", ["Māriṣā"], "Wife of Śūra; mother of Vasudeva, his brothers and sisters including Kuntī (Bhagavata 9.24.27-31).", "f", "human"),
    K("kuntibhoja", "Kuntibhoja", "kuntibhoja", ["Kuntibhoja"], "King of Kunti; adoptive father of Kuntī (Mahabharata 1.104.2-3).", "m"),
    K("vayu", "Vayu", "vāyu", ["Vāyu", "Vāyudeva", "Māruta", "Anila"], "Wind god; father of Bhīma by Kuntī (Bhagavata 9.22.27).", "m", "deva"),
    K("indra", "Indra", "indra", ["Indra", "Śakra", "Śatakratu"], "King of the gods; father of Arjuna by Kuntī (Bhagavata 9.22.27).", "m", "deva"),
    K("karna", "Karna", "karṇa", ["Karṇa", "Vasushena", "Vaikartana"], "Son of Sūrya and Kuntī before her marriage; raised by Adhiratha and Rādhā; ally of the Kauravas; father of Vṛṣasena.", "m"),
    K("adhiratha", "Adhiratha", "adhiratha", ["Adhiratha"], "Charioteer of the Kurus; adoptive father of Karṇa (Bhagavata 9.23.13; Mahabharata 1.104.14).", "m", "human"),
    K("radha", "Radha", "rādhā", ["Rādhā"], "Wife of Adhiratha; adoptive mother of Karṇa (Mahabharata 1.104.14).", "f", "human"),
    K("vrishasena", "Vrishasena", "vṛṣasena", ["Vṛṣasena"], "Only son of Karṇa (Bhagavata 9.23.14).", "m"),
    K("yudhishthira", "Yudhishthira", "yudhiṣṭhira", ["Yudhiṣṭhira", "Dharmarāja", "Ajātaśatru"], "Eldest Pāṇḍava; son of Kuntī by Dharma (Yama) and legal son of Pāṇḍu; king of Indraprastha and Hastināpura.", "m"),
    K("bhima", "Bhima", "bhīma", ["Bhīma", "Vṛkodara", "Bhimasena"], "Second Pāṇḍava; son of Kuntī by Vāyu; father of Ghaṭotkaca, Sarvagata and Śrutasena.", "m"),
    K("arjuna", "Arjuna", "arjuna", ["Arjuna", "Pārtha", "Dhanañjaya", "Phalguna"], "Third Pāṇḍava; son of Kuntī by Indra; husband of Draupadī, Subhadrā, Ulūpī and Citrāṅgadā; father of Abhimanyu, Irāvān and Babhruvāhana.", "m"),
    K("nakula", "Nakula", "nakula", ["Nakula"], "Fourth Pāṇḍava; son of Mādrī by the Aśvins; father of Śatānīka and Naramitra.", "m"),
    K("sahadeva", "Sahadeva", "sahadeva", ["Sahadeva"], "Fifth Pāṇḍava; son of Mādrī by the Aśvins; father of Śrutakarmā and Suhotra.", "m"),
    K("subhadra", "Subhadra", "subhadrā", ["Subhadrā"], "Daughter of Vasudeva and Rohiṇī; sister of Kṛṣṇa and Balarāma; wife of Arjuna; mother of Abhimanyu.", "f", "human"),
    K("pauravi", "Pauravi", "pauravī", ["Pauravī"], "Wife of Yudhiṣṭhira; mother of Devaka (Bhagavata 9.22.30).", "f", "human"),
    K("devaka-pandava", "Devaka", "devaka", ["Devaka"], "Son of Yudhiṣṭhira and Pauravī (Bhagavata 9.22.30).", "m"),
    K("hidimba", "Hidimba", "hiḍimbā", ["Hiḍimbā", "Hiḍimbī"], "Rākṣasī wife of Bhīma; mother of Ghaṭotkaca (Bhagavata 9.22.30).", "f", "rakshasa"),
    K("ghatotkacha", "Ghatotkacha", "ghaṭotkaca", ["Ghaṭotkaca"], "Son of Bhīma and Hiḍimbā; rākṣasa warrior of the Pāṇḍavas.", "m", "rakshasa"),
    K("kali-bhima", "Kali", "kālī", ["Kālī"], "Wife of Bhīma; mother of Sarvagata (Bhagavata 9.22.30).", "f", "human"),
    K("sarvagata", "Sarvagata", "sarvagata", ["Sarvagata"], "Son of Bhīma and Kālī (Bhagavata 9.22.30).", "m"),
    K("vijaya-sahadeva", "Vijaya", "vijayā", ["Vijayā"], "Daughter of the king of the mountains; wife of Sahadeva; mother of Suhotra (Bhagavata 9.22.30).", "f", "human"),
    K("suhotra-sahadeva", "Suhotra", "suhotra", ["Suhotra"], "Son of Sahadeva and Vijayā (Bhagavata 9.22.30).", "m"),
    K("karenumati", "Karenumati", "kareṇumatī", ["Kareṇumatī"], "Wife of Nakula; mother of Naramitra (Bhagavata 9.22.32).", "f", "human"),
    K("naramitra", "Naramitra", "naramitra", ["Naramitra"], "Son of Nakula and Kareṇumatī (Bhagavata 9.22.32).", "m"),
    K("ulupi", "Ulupi", "ulūpī", ["Ulūpī"], "Nāga princess; wife of Arjuna; mother of Irāvān (Bhagavata 9.22.32).", "f", "naga"),
    K("iravan", "Iravan", "irāvān", ["Irāvān"], "Son of Arjuna and Ulūpī (Bhagavata 9.22.32).", "m"),
    K("citrangada-manipura", "Citrangada of Manipura", "citrāṅgadā", ["Citrāṅgadā"], "Princess of Maṇipura; wife of Arjuna; mother of Babhruvāhana (Bhagavata 9.22.32; Mahabharata 1.90.85).", "f", "human"),
    K("babhruvahana", "Babhruvahana", "babhruvāhana", ["Babhruvāhana"], "Son of Arjuna and Citrāṅgadā; adopted by the king of Maṇipura (Bhagavata 9.22.32).", "m"),
    K("prativindhya", "Prativindhya", "prativindhya", ["Prativindhya"], "Son of Yudhiṣṭhira and Draupadī (Bhagavata 9.22.29).", "m"),
    K("srutasena-pandava", "Shrutasena", "śrutasena", ["Śrutasena"], "Son of Bhīma and Draupadī (Bhagavata 9.22.29).", "m"),
    K("shrutakirti-pandava", "Shrutakirti", "śrutakīrti", ["Śrutakīrti"], "Son of Arjuna and Draupadī (Bhagavata 9.22.29).", "m"),
    K("shatanika-nakula", "Shatanika", "śatānīka", ["Śatānīka"], "Son of Nakula and Draupadī (Bhagavata 9.22.29).", "m"),
    K("shrutakarma", "Shrutakarma", "śrutakarmā", ["Śrutakarmā"], "Son of Sahadeva and Draupadī (Bhagavata 9.22.29-30).", "m"),
    K("abhimanyu", "Abhimanyu", "abhimanyu", ["Abhimanyu"], "Son of Arjuna and Subhadrā; husband of Uttarā; father of Parīkṣit.", "m"),
    K("uttara", "Uttara", "uttarā", ["Uttarā"], "Daughter of Virāṭa; wife of Abhimanyu; mother of Parīkṣit (Bhagavata 9.22.33).", "f", "human"),
    K("virata", "Virata", "virāṭa", ["Virāṭa", "Virāḍrāja"], "King of Matsya; father of Uttarā (Bhagavata 9.22.33).", "m"),
    K("parikshit", "Parikshit", "parīkṣit", ["Parīkṣit"], "Son of Abhimanyu and Uttarā; revived by Kṛṣṇa; king of Hastināpura; father of Janamejaya.", "m"),
    K("janamejaya", "Janamejaya", "janamejaya", ["Janamejaya"], "Son of Parīkṣit; performed the snake sacrifice; father of Śatānīka.", "m"),
    K("shrutasena-parikshit", "Shrutasena", "śrutasena", ["Śrutasena"], "Son of Parīkṣit (Bhagavata 9.22.35).", "m"),
    K("bhimasena-parikshit", "Bhimasena", "bhīmasena", ["Bhīmasena"], "Son of Parīkṣit (Bhagavata 9.22.35).", "m"),
    K("ugrasena-parikshit", "Ugrasena", "ugrasena", ["Ugrasena"], "Son of Parīkṣit (Bhagavata 9.22.35).", "m"),
    K("madravati", "Madravati", "mādravatī", ["Mādravatī"], "Wife of Parīkṣit; mother of Janamejaya (Mahabharata 1.90.93).", "f", "human"),
    K("vapushtama", "Vapushtama", "vapuṣṭamā", ["Vapuṣṭamā"], "Wife of Janamejaya; mother of Śatānīka and Śaṅku (Mahabharata 1.90.94).", "f", "human"),
    K("shatanika-janamejaya", "Shatanika", "śatānīka", ["Śatānīka"], "Son of Janamejaya; father of Sahasrānīka (Bhagavata 9.22.38-39).", "m"),
    K("shanku", "Shanku", "śaṅku", ["Śaṅku"], "Son of Janamejaya and Vapuṣṭamā (Mahabharata 1.90.94).", "m"),
    K("ashvamedhadatta", "Ashvamedhadatta", "aśvamedhadatta", ["Aśvamedhadatta", "Śvamedhadatta"], "Son of Śatānīka and Vaidehī (Mahabharata 1.90.95).", "m"),
    K("vaidehi", "Vaidehi", "vaidehī", ["Vaidehī"], "Wife of Śatānīka; mother of Aśvamedhadatta (Mahabharata 1.90.95).", "f", "human"),
    K("sahasranika", "Sahasranika", "sahasrānīka", ["Sahasrānīka"], "Son of Śatānīka; father of Aśvamedhaja (Bhagavata 9.22.39).", "m"),
    K("ashvamedhaja", "Ashvamedhaja", "aśvamedhaja", ["Aśvamedhaja"], "Son of Sahasrānīka; father of Asīmakṛṣṇa (Bhagavata 9.22.39).", "m"),
    K("asimakrishna", "Asimakrishna", "asīmakṛṣṇa", ["Asīmakṛṣṇa"], "Son of Aśvamedhaja; father of Nemicakra (Bhagavata 9.22.39).", "m"),
    K("nemicakra", "Nemicakra", "nemicakra", ["Nemicakra"], "Son of Asīmakṛṣṇa; moved to Kauśāmbī after Hastināpura was flooded (Bhagavata 9.22.40).", "m"),
    K("citraratha-kuru", "Citraratha", "citraratha", ["Citraratha"], "Son of Nemicakra; father of Śuciratha (Bhagavata 9.22.40).", "m"),
    K("shuciratha", "Shuciratha", "śuciratha", ["Śuciratha"], "Son of Citraratha; father of Vṛṣṭimān (Bhagavata 9.22.40-41).", "m"),
    K("vrishtiman", "Vrishtiman", "vṛṣṭimān", ["Vṛṣṭimān"], "Son of Śuciratha; father of Suṣeṇa (Bhagavata 9.22.41).", "m"),
    K("sushena-kuru", "Sushena", "suṣeṇa", ["Suṣeṇa"], "Son of Vṛṣṭimān; father of Sunītha (Bhagavata 9.22.41).", "m"),
    K("sunitha-kuru", "Sunitha", "sunītha", ["Sunītha"], "Son of Suṣeṇa; father of Nṛcakṣu (Bhagavata 9.22.41).", "m"),
    K("nricakshu", "Nricakshu", "nṛcakṣu", ["Nṛcakṣu"], "Son of Sunītha; father of Sukhīnala (Bhagavata 9.22.41).", "m"),
    K("sukhinala", "Sukhinala", "sukhīnala", ["Sukhīnala"], "Son of Nṛcakṣu; father of Pariplava (Bhagavata 9.22.41-42).", "m"),
    K("pariplava", "Pariplava", "pariplava", ["Pariplava"], "Son of Sukhīnala; father of Sunaya (Bhagavata 9.22.42).", "m"),
    K("sunaya", "Sunaya", "sunaya", ["Sunaya"], "Son of Pariplava; father of Medhāvī (Bhagavata 9.22.42).", "m"),
    K("medhavi", "Medhavi", "medhāvī", ["Medhāvī"], "Son of Sunaya; father of Nṛpañjaya (Bhagavata 9.22.42).", "m"),
    K("nripanjaya", "Nripanjaya", "nṛpañjaya", ["Nṛpañjaya"], "Son of Medhāvī; father of Dūrva (Bhagavata 9.22.42).", "m"),
    K("durva", "Durva", "dūrva", ["Dūrva"], "Son of Nṛpañjaya; father of Timi (Bhagavata 9.22.42).", "m"),
    K("timi", "Timi", "timi", ["Timi"], "Son of Dūrva; father of Bṛhadratha (Bhagavata 9.22.42-43).", "m"),
    K("brihadratha-kuru", "Brihadratha", "bṛhadratha", ["Bṛhadratha"], "Son of Timi; father of Sudāsa (Bhagavata 9.22.43).", "m"),
    K("sudasa-kuru", "Sudasa", "sudāsa", ["Sudāsa"], "Son of Bṛhadratha; father of Śatānīka (Bhagavata 9.22.43).", "m"),
    K("shatanika-sudasa", "Shatanika", "śatānīka", ["Śatānīka"], "Son of Sudāsa; father of Durdamana (Bhagavata 9.22.43).", "m"),
    K("durdamana", "Durdamana", "durdamana", ["Durdamana"], "Son of Śatānīka; father of Mahīnara (Bhagavata 9.22.43).", "m"),
    K("mahinara", "Mahinara", "mahīnara", ["Mahīnara"], "Son of Durdamana; father of Daṇḍapāṇi (Bhagavata 9.22.43-44).", "m"),
    K("dandapani", "Dandapani", "daṇḍapāṇi", ["Daṇḍapāṇi"], "Son of Mahīnara; father of Nimi (Bhagavata 9.22.44).", "m"),
    K("nimi-kuru", "Nimi", "nimi", ["Nimi"], "Son of Daṇḍapāṇi; father of Kṣemaka (Bhagavata 9.22.44).", "m"),
    K("kshemaka", "Kshemaka", "kṣemaka", ["Kṣemaka"], "Son of Nimi; last king of the lunar dynasty in Kali-yuga (Bhagavata 9.22.44).", "m"),
    K("marjari", "Marjari", "mārjāri", ["Mārjāri"], "Son of Sahadeva (son of Jarāsandha); father of Śrutaśravā (Bhagavata 9.22.46).", "m"),
    K("shrutashrava-marjari", "Shrutashrava", "śrutaśravā", ["Śrutaśravā"], "Son of Mārjāri; father of Yutāyu (Bhagavata 9.22.46).", "m"),
    K("yutayu", "Yutayu", "yutāyu", ["Yutāyu"], "Son of Śrutaśravā; father of Niramitra (Bhagavata 9.22.46).", "m"),
    K("niramitra-magadha", "Niramitra", "niramitra", ["Niramitra"], "Son of Yutāyu; father of Sunakṣatra (Bhagavata 9.22.46).", "m"),
    K("sunakshatra-magadha", "Sunakshatra", "sunakṣatra", ["Sunakṣatra"], "Son of Niramitra; father of Bṛhatsena (Bhagavata 9.22.46).", "m"),
    K("brihatsena", "Brihatsena", "bṛhatsena", ["Bṛhatsena"], "Son of Sunakṣatra; father of Karmajit (Bhagavata 9.22.46).", "m"),
    K("karmajit", "Karmajit", "karmajit", ["Karmajit"], "Son of Bṛhatsena; father of Sutañjaya (Bhagavata 9.22.46).", "m"),
    K("sutanjaya", "Sutanjaya", "sutañjaya", ["Sutañjaya"], "Son of Karmajit; father of Vipra (Bhagavata 9.22.46).", "m"),
    K("vipra", "Vipra", "vipra", ["Vipra"], "Son of Sutañjaya; father of Śuci (Bhagavata 9.22.46).", "m"),
    K("shuci-magadha", "Shuci", "śuci", ["Śuci"], "Son of Vipra; father of Kṣema (Bhagavata 9.22.46).", "m"),
    K("kshema-magadha", "Kshemya", "kṣema", ["Kṣema"], "Son of Śuci; father of Suvrata (Bhagavata 9.22.46).", "m"),
    K("suvrata", "Suvrata", "suvrata", ["Suvrata"], "Son of Kṣema; father of Dharmasūtra (Bhagavata 9.22.46).", "m"),
    K("dharmasutra", "Dharmasutra", "dharmasūtra", ["Dharmasūtra"], "Son of Suvrata; father of Sama (Bhagavata 9.22.46).", "m"),
    K("sama-magadha", "Sama", "sama", ["Sama"], "Son of Dharmasūtra; father of Dyumatsena (Bhagavata 9.22.46).", "m"),
    K("dyumatsena", "Dyumatsena", "dyumatsena", ["Dyumatsena"], "Son of Sama; father of Sumati (Bhagavata 9.22.46).", "m"),
    K("sumati-magadha", "Sumati", "sumati", ["Sumati"], "Son of Dyumatsena; father of Subala (Bhagavata 9.22.46).", "m"),
    K("subala-magadha", "Subala", "subala", ["Subala"], "Son of Sumati; father of Sunītha (Bhagavata 9.22.46, 9.22.49).", "m"),
    K("sunitha-magadha", "Sunitha", "sunītha", ["Sunītha"], "Son of Subala; father of Satyajit (Bhagavata 9.22.49).", "m"),
    K("satyajit", "Satyajit", "satyajit", ["Satyajit"], "Son of Sunītha; father of Viśvajit (Bhagavata 9.22.49).", "m"),
    K("vishvajit", "Vishvajit", "viśvajit", ["Viśvajit"], "Son of Satyajit; father of Ripuñjaya (Bhagavata 9.22.49).", "m"),
    K("ripunjaya-magadha", "Ripunjaya", "ripuñjaya", ["Ripuñjaya"], "Son of Viśvajit; last of the Bṛhadratha Magadha line (Bhagavata 9.22.49).", "m"),
    # --- Anu line (9.23.1-13) ---------------------------------------------
    K("sabhanara", "Sabhanara", "sabhānara", ["Sabhānara"], "Son of Anu; father of Kālanara (Bhagavata 9.23.1).", "m"),
    K("cakshu-anu", "Cakshu", "cakṣu", ["Cakṣu"], "Son of Anu (Bhagavata 9.23.1).", "m"),
    K("pareshnu", "Pareshnu", "pareṣṇu", ["Pareṣṇu"], "Son of Anu (Bhagavata 9.23.1).", "m"),
    K("kalanara", "Kalanara", "kālanara", ["Kālanara"], "Son of Sabhānara; father of Sṛñjaya (Bhagavata 9.23.1).", "m"),
    K("srinjaya-anu", "Srinjaya", "sṛñjaya", ["Sṛñjaya"], "Son of Kālanara; father of Janamejaya (Bhagavata 9.23.1-2).", "m"),
    K("janamejaya-anu", "Janamejaya", "janamejaya", ["Janamejaya"], "Son of Sṛñjaya; father of Mahāśāla (Bhagavata 9.23.2).", "m"),
    K("mahashala", "Mahashala", "mahāśāla", ["Mahāśāla"], "Son of Janamejaya; father of Mahāmanā (Bhagavata 9.23.2).", "m"),
    K("mahamana", "Mahamana", "mahāmanā", ["Mahāmanā"], "Son of Mahāśāla; father of Uśīnara and Titikṣu (Bhagavata 9.23.2).", "m"),
    K("ushinara", "Ushinara", "uśīnara", ["Uśīnara"], "Son of Mahāmanā; father of Śibi, Vara, Kṛmi and Dakṣa (Bhagavata 9.23.2-3).", "m"),
    K("titikshu", "Titikshu", "titikṣu", ["Titikṣu"], "Son of Mahāmanā; father of Ruṣadratha (Bhagavata 9.23.2-3).", "m"),
    K("shibi", "Shibi", "śibi", ["Śibi"], "Son of Uśīnara; father of Vṛṣādarbha, Sudhīra, Madra and Kekaya (Bhagavata 9.23.3).", "m"),
    K("vara-ushinara", "Vara", "vara", ["Vara"], "Son of Uśīnara (Bhagavata 9.23.3).", "m"),
    K("krimi", "Krimi", "kṛmi", ["Kṛmi"], "Son of Uśīnara (Bhagavata 9.23.3).", "m"),
    K("daksha-ushinara", "Daksha", "dakṣa", ["Dakṣa"], "Son of Uśīnara (Bhagavata 9.23.3).", "m"),
    K("vrishadarbha", "Vrishadarbha", "vṛṣādarbha", ["Vṛṣādarbha"], "Son of Śibi (Bhagavata 9.23.3).", "m"),
    K("sudhira", "Sudhira", "sudhīra", ["Sudhīra"], "Son of Śibi (Bhagavata 9.23.3).", "m"),
    K("madra-shibi", "Madra", "madra", ["Madra"], "Son of Śibi; ancestor of the Madra kings (Bhagavata 9.23.3).", "m"),
    K("kekaya-shibi", "Kekaya", "kekaya", ["Kekaya"], "Son of Śibi; ancestor of the Kekaya kings (Bhagavata 9.23.3).", "m"),
    K("rushadratha", "Rushadratha", "ruṣadratha", ["Ruṣadratha"], "Son of Titikṣu; father of Homa (Bhagavata 9.23.3).", "m"),
    K("homa", "Homa", "homa", ["Homa"], "Son of Ruṣadratha; father of Sutapā (Bhagavata 9.23.3).", "m"),
    K("sutapa", "Sutapa", "sutapā", ["Sutapā"], "Son of Homa; father of Bali (Bhagavata 9.23.3).", "m"),
    K("bali-anu", "Bali", "bali", ["Bali"], "Son of Sutapā; emperor whose wife bore Aṅga, Vaṅga, Kaliṅga, Suhma, Puṇḍra and Oḍra by Dīrghatama (Bhagavata 9.23.3-5).", "m"),
    K("dirghatama-rigvedic", "Dirghatama", "dīrghatama", ["Dīrghatama"], "Sage whose semen fathered Aṅga, Vaṅga, Kaliṅga, Suhma, Puṇḍra and Oḍra in the wife of Bali (Bhagavata 9.23.5).", "m", "rishi"),
    K("bali-wife", "Wife of Bali", "bali-patnī", ["Bali's wife"], "Wife of King Bali; mother of Aṅga, Vaṅga, Kaliṅga, Suhma, Puṇḍra and Oḍra by Dīrghatama (Bhagavata 9.23.5).", "f", "human"),
    K("anga", "Anga", "aṅga", ["Aṅga"], "Son of Dīrghatama and Bali's wife; king of Aṅga; father of Khalapāna (Bhagavata 9.23.5-6).", "m"),
    K("vanga", "Vanga", "vaṅga", ["Vaṅga"], "Son of Dīrghatama and Bali's wife; king of Vaṅga (Bhagavata 9.23.5-6).", "m"),
    K("kalinga", "Kalinga", "kaliṅga", ["Kaliṅga"], "Son of Dīrghatama and Bali's wife; king of Kaliṅga (Bhagavata 9.23.5-6).", "m"),
    K("suhma", "Suhma", "suhma", ["Suhma"], "Son of Dīrghatama and Bali's wife; king of Suhma (Bhagavata 9.23.5-6).", "m"),
    K("pundra", "Pundra", "puṇḍra", ["Puṇḍra"], "Son of Dīrghatama and Bali's wife; king of Puṇḍra (Bhagavata 9.23.5-6).", "m"),
    K("odra", "Odra", "oḍra", ["Oḍra"], "Son of Dīrghatama and Bali's wife; king of Oḍra (Bhagavata 9.23.5-6).", "m"),
    K("khalapana", "Khalapana", "khalapāna", ["Khalapāna"], "Son of Aṅga; father of Diviratha (Bhagavata 9.23.6).", "m"),
    K("diviratha", "Diviratha", "diviratha", ["Diviratha"], "Son of Khalapāna; father of Dharmaratha (Bhagavata 9.23.6-7).", "m"),
    K("dharmaratha", "Dharmaratha", "dharmaratha", ["Dharmaratha"], "Son of Diviratha; father of Citraratha (Romapāda) (Bhagavata 9.23.7).", "m"),
    K("citraratha-romapada", "Citraratha (Romapada)", "citraratha", ["Citraratha", "Romapāda", "Romapada"], "Son of Dharmaratha; king of Aṅga; adopted Śāntā; father of Caturaṅga (Bhagavata 9.23.7).", "m"),
    K("rishyashringa", "Rishyashringa", "ṛṣyaśṛṅga", ["Ṛṣyaśṛṅga"], "Son of Vibhāṇḍaka; sage who brought rain to Aṅga and performed the putrakāmeṣṭi for Daśaratha; husband of Śāntā.", "m", "rishi"),
    K("caturanga", "Caturanga", "caturaṅga", ["Caturaṅga"], "Son of Romapāda by the mercy of Ṛṣyaśṛṅga; father of Pṛthulākṣa (Bhagavata 9.23.7).", "m"),
    K("prithulaksha", "Prithulaksha", "pṛthulākṣa", ["Pṛthulākṣa"], "Son of Caturaṅga; father of Bṛhadratha, Bṛhatkarmā and Bṛhadbhānu (Bhagavata 9.23.7, 9.23.11).", "m"),
    K("brihadratha-anga", "Brihadratha", "bṛhadratha", ["Bṛhadratha"], "Son of Pṛthulākṣa; father of Bṛhanmanā (Bhagavata 9.23.11).", "m"),
    K("brihatkarma", "Brihatkarma", "bṛhatkarmā", ["Bṛhatkarmā"], "Son of Pṛthulākṣa (Bhagavata 9.23.11).", "m"),
    K("brihadbhanu", "Brihadbhanu", "bṛhadbhānu", ["Bṛhadbhānu"], "Son of Pṛthulākṣa (Bhagavata 9.23.11).", "m"),
    K("brihanmana", "Brihanmana", "bṛhanmanā", ["Bṛhanmanā"], "Son of Bṛhadratha; father of Jayadratha (Bhagavata 9.23.11).", "m"),
    K("jayadratha-anga", "Jayadratha", "jayadratha", ["Jayadratha"], "Son of Bṛhanmanā; husband of Sambhūti; father of Vijaya (Bhagavata 9.23.11-12).", "m"),
    K("sambhuti", "Sambhuti", "sambhūti", ["Sambhūti"], "Wife of Jayadratha; mother of Vijaya (Bhagavata 9.23.12).", "f", "human"),
    K("vijaya-anga", "Vijaya", "vijaya", ["Vijaya"], "Son of Jayadratha and Sambhūti; father of Dhṛti (Bhagavata 9.23.12).", "m"),
    K("dhriti-anga", "Dhriti", "dhṛti", ["Dhṛti"], "Son of Vijaya; father of Dhṛtavrata (Bhagavata 9.23.12).", "m"),
    K("dhritavrata", "Dhritavrata", "dhṛtavrata", ["Dhṛtavrata"], "Son of Dhṛti; father of Satkarmā (Bhagavata 9.23.12).", "m"),
    K("satkarma", "Satkarma", "satkarmā", ["Satkarmā"], "Son of Dhṛtavrata; father of Adhiratha (Bhagavata 9.23.12).", "m"),
    # --- Druhyu line (9.23.14-16) -----------------------------------------
    K("babhru-druhyu", "Babhru", "babhru", ["Babhru"], "Son of Druhyu; father of Setu (Bhagavata 9.23.14).", "m"),
    K("setu", "Setu", "setu", ["Setu"], "Son of Babhru; father of Ārabdha (Bhagavata 9.23.14-15).", "m"),
    K("arabdha", "Arabdha", "ārabdha", ["Ārabdha"], "Son of Setu; father of Gāndhāra (Bhagavata 9.23.15).", "m"),
    K("gandhara", "Gandhara", "gāndhāra", ["Gāndhāra"], "Son of Ārabdha; father of Dharma (Bhagavata 9.23.15).", "m"),
    K("dharma-druhyu", "Dharma", "yama", ["Dharma"], "Son of Gāndhāra; father of Dhṛta (Bhagavata 9.23.15).", "m"),
    K("dhrita", "Dhrita", "dhṛta", ["Dhṛta"], "Son of Dharma; father of Durmada (Bhagavata 9.23.15).", "m"),
    K("durmada-druhyu", "Durmada", "durmada", ["Durmada"], "Son of Dhṛta; father of Pracetā (Bhagavata 9.23.15).", "m"),
    K("praceta", "Praceta", "pracetā", ["Pracetā"], "Son of Durmada; father of a hundred Pracetās (Bhagavata 9.23.15-16).", "m"),
    # --- Turvasu line (9.23.16-18) ----------------------------------------
    K("vahni", "Vahni", "vahni", ["Vahni"], "Son of Turvasu; father of Bharga (Bhagavata 9.23.16).", "m"),
    K("bharga-turvasu", "Bharga", "bharga", ["Bharga"], "Son of Vahni; father of Bhānumān (Bhagavata 9.23.16).", "m"),
    K("bhanuman-turvasu", "Bhanuman", "bhānumān", ["Bhānumān"], "Son of Bharga; father of Tribhānu (Bhagavata 9.23.16-17).", "m"),
    K("tribhanu", "Tribhanu", "tribhānu", ["Tribhānu"], "Son of Bhānumān; father of Karandhama (Bhagavata 9.23.17).", "m"),
    K("karandhama-turvasu", "Karandhama", "karandhama", ["Karandhama"], "Son of Tribhānu; father of Maruta (Bhagavata 9.23.17).", "m"),
    K("maruta", "Maruta", "maruta", ["Maruta"], "Son of Karandhama; adopted Duṣmanta as his son (Bhagavata 9.23.17-18).", "m"),
]


BEINGS.extend([
    # --- Kshatravriddha / Kashi line (9.17.1-17) ---------------------------
    K("kshatravriddha", "Kshatravriddha", "kṣatravṛddha", ["Kṣatravṛddha"], "Son of Āyu; ancestor of the Kāśi kings (Bhagavata 9.17.1).", "m"),
    K("suhotra", "Suhotra", "suhotra", ["Suhotra"], "Son of Kṣatravṛddha; father of Kāśya, Kuśa and Gṛtsamada (Bhagavata 9.17.1).", "m"),
    K("kashya", "Kashya", "kāśya", ["Kāśya"], "Son of Suhotra; father of Kāśi (Bhagavata 9.17.1, 9.17.4).", "m"),
    K("kusha-kshatravriddha", "Kusha", "kuśa", ["Kuśa"], "Son of Suhotra; grandson of Kṣatravṛddha; father of Prati (Bhagavata 9.17.1, 9.17.16).", "m"),
    K("gritsamada", "Gritsamada", "gṛtsamada", ["Gṛtsamada"], "Son of Suhotra; father of Śunaka (Bhagavata 9.17.1).", "m", "rishi"),
    K("shunaka-gritsamada", "Shunaka", "śunaka", ["Śunaka"], "Son of Gṛtsamada; father of Śaunaka (Bhagavata 9.17.1).", "m", "rishi"),
    K("saunaka", "Shaunaka", "śaunaka", ["Śaunaka"], "Great sage, son of Śunaka, best of those conversant with the Ṛg Veda (Bhagavata 9.17.1).", "m", "rishi"),
    K("kashi", "Kashi", "kāśi", ["Kāśi"], "Son of Kāśya; father of Rāṣṭra (Bhagavata 9.17.4).", "m"),
    K("rashtra", "Rashtra", "rāṣṭra", ["Rāṣṭra"], "Son of Kāśi; father of Dīrghatama (Bhagavata 9.17.4).", "m"),
    K("dirghatama-kashi", "Dirghatama", "dīrghatama", ["Dīrghatama"], "Son of Rāṣṭra; father of Dhanvantari (Bhagavata 9.17.4).", "m"),
    K("dhanvantari", "Dhanvantari", "dhanvantari", ["Dhanvantari"], "Son of Dīrghatama; inaugurator of medical science; incarnation of Vāsudeva (Bhagavata 9.17.4).", "m", "avatar"),
    K("ketuman-kashi", "Ketuman", "ketumān", ["Ketumān"], "Son of Dhanvantari; father of Bhīmaratha (Bhagavata 9.17.5).", "m"),
    K("bhimaratha", "Bhimaratha", "bhīmaratha", ["Bhīmaratha"], "Son of Ketumān; father of Divodāsa (Bhagavata 9.17.5).", "m"),
    K("divodasa-kashi", "Divodasa", "divodāsa", ["Divodāsa"], "Son of Bhīmaratha; father of Dyumān (Bhagavata 9.17.5).", "m"),
    K("dyuman", "Dyuman", "dyumān", ["Dyumān", "Pratardana", "Śatrujit", "Vatsa", "Ṛtadhvaja", "Kuvalayāśva"], "Son of Divodāsa; also called Pratardana, Śatrujit, Vatsa, Ṛtadhvaja and Kuvalayāśva; father of Alarka (Bhagavata 9.17.5-6).", "m"),
    K("alarka", "Alarka", "alarka", ["Alarka"], "Son of Dyumān; reigned sixty-six thousand years; father of Santati (Bhagavata 9.17.7-8).", "m"),
    K("santati", "Santati", "santati", ["Santati"], "Son of Alarka; father of Sunītha (Bhagavata 9.17.8).", "m"),
    K("sunitha-kashi", "Sunitha", "sunītha", ["Sunītha"], "Son of Santati; father of Niketana (Bhagavata 9.17.8).", "m"),
    K("niketana", "Niketana", "niketana", ["Niketana"], "Son of Sunītha; father of Dharmaketu (Bhagavata 9.17.8).", "m"),
    K("dharmaketu", "Dharmaketu", "dharmaketu", ["Dharmaketu"], "Son of Niketana; father of Satyaketu (Bhagavata 9.17.8).", "m"),
    K("satyaketu", "Satyaketu", "satyaketu", ["Satyaketu"], "Son of Dharmaketu; father of Dhṛṣṭaketu (Bhagavata 9.17.8-9).", "m"),
    K("dhrishtaketu-kashi", "Dhrishtaketu", "dhṛṣṭaketu", ["Dhṛṣṭaketu"], "Son of Satyaketu; father of Sukumāra (Bhagavata 9.17.9).", "m"),
    K("sukumara", "Sukumara", "sukumāra", ["Sukumāra"], "Son of Dhṛṣṭaketu; emperor; father of Vītihotra (Bhagavata 9.17.9).", "m"),
    K("vitihotra-kashi", "Vitihotra", "vītihotra", ["Vītihotra"], "Son of Sukumāra; father of Bharga (Bhagavata 9.17.9).", "m"),
    K("bharga-kashi", "Bharga", "bharga", ["Bharga"], "Son of Vītihotra; father of Bhārgabhūmi (Bhagavata 9.17.9).", "m"),
    K("bhargabhumi", "Bhargabhumi", "bhārgabhūmi", ["Bhārgabhūmi"], "Son of Bharga; last of the Kāśi line listed in Bhagavata 9.17.9.", "m"),
    K("raji", "Raji", "rajī", ["Rajī"], "Son of Āyu; helped the gods defeat the demons; had five hundred sons (Bhagavata 9.17.1, 9.17.12-15).", "m"),
    K("rabha", "Rabha", "rābha", ["Rābha"], "Son of Āyu; father of Rabhasa (Bhagavata 9.17.1, 9.17.10).", "m"),
    K("rabhasa", "Rabhasa", "rabhasa", ["Rabhasa"], "Son of Rābha; father of Gambhīra (Bhagavata 9.17.10).", "m"),
    K("gambhira", "Gambhira", "gambhīra", ["Gambhīra"], "Son of Rabhasa; father of Akriya (Bhagavata 9.17.10).", "m"),
    K("akriya", "Akriya", "akriya", ["Akriya"], "Son of Gambhīra; father of Brahmavit (Bhagavata 9.17.10-11).", "m"),
    K("brahmavit", "Brahmavit", "brahmavit", ["Brahmavit"], "Son of Akriya (Bhagavata 9.17.11).", "m"),
    K("anena-ayus", "Anena", "anenā", ["Anenā"], "Son of Āyu; father of Śuddha (Bhagavata 9.17.1, 9.17.11).", "m"),
    K("shuddha", "Shuddha", "śuddha", ["Śuddha"], "Son of Anenā; father of Śuci (Bhagavata 9.17.11).", "m"),
    K("shuci-anena", "Shuci", "śuci", ["Śuci"], "Son of Śuddha; father of Dharmasārathi (Bhagavata 9.17.11).", "m"),
    K("dharmasarathi", "Dharmasarathi", "dharmasārathi", ["Dharmasārathi", "Citrakṛt"], "Son of Śuci; also called Citrakṛt; father of Śāntaraja (Bhagavata 9.17.11-12).", "m"),
    K("shantaraja", "Shantaraja", "śāntaraja", ["Śāntaraja"], "Son of Citrakṛt; self-realized and sonless (Bhagavata 9.17.12).", "m", "rishi"),
    K("prati", "Prati", "prati", ["Prati"], "Son of Kuśa (grandson of Kṣatravṛddha); father of Sañjaya (Bhagavata 9.17.16).", "m"),
    K("sanjaya-kshatravriddha", "Sanjaya", "sañjaya", ["Sañjaya"], "Son of Prati; father of Jaya (Bhagavata 9.17.16).", "m"),
    K("jaya-kshatravriddha", "Jaya", "jaya", ["Jaya"], "Son of Sañjaya; father of Kṛta (Bhagavata 9.17.16).", "m"),
    K("krita", "Krita", "kṛta", ["Kṛta"], "Son of Jaya; father of Haryabala (Bhagavata 9.17.16).", "m"),
    K("haryabala", "Haryabala", "haryabala", ["Haryabala"], "Son of Kṛta; father of Sahadeva (Bhagavata 9.17.16-17).", "m"),
    K("sahadeva-kshatravriddha", "Sahadeva", "sahadeva", ["Sahadeva"], "Son of Haryabala; father of Hīna (Bhagavata 9.17.17).", "m"),
    K("hina", "Hina", "hīna", ["Hīna"], "Son of Sahadeva; father of Jayasena (Bhagavata 9.17.17).", "m"),
    K("jayasena-kshatravriddha", "Jayasena", "jayasena", ["Jayasena"], "Son of Hīna; father of Saṅkṛti (Bhagavata 9.17.17).", "m"),
    K("sankriti-kshatravriddha", "Sankriti", "saṅkṛti", ["Saṅkṛti"], "Son of Jayasena; father of Jaya (Bhagavata 9.17.17).", "m"),
    K("jaya-sankriti", "Jaya", "jaya", ["Jaya"], "Son of Saṅkṛti; powerful fighter of the Kṣatravṛddha dynasty (Bhagavata 9.17.17).", "m"),

    # --- Puru line to Dushmanta (9.20.2-7) ---------------------------------
    K("janamejaya-puru", "Janamejaya", "janamejaya", ["Janamejaya"], "Son of Pūru; father of Prācinvān (Bhagavata 9.20.2).", "m"),
    K("prachinvat", "Prachinvat", "prācinvān", ["Prācinvān"], "Son of Janamejaya; father of Pravīra (Bhagavata 9.20.2).", "m"),
    K("pravira", "Pravira", "pravīra", ["Pravīra"], "Son of Prācinvān; father of Manasyu (Bhagavata 9.20.2).", "m"),
    K("manasyu", "Manasyu", "manasyu", ["Manasyu", "Manusyu"], "Son of Pravīra; father of Cārupada (Bhagavata 9.20.2).", "m"),
    K("charupada", "Charupada", "cārupada", ["Cārupada"], "Son of Manasyu; father of Sudyu (Bhagavata 9.20.2-3).", "m"),
    K("sudyu", "Sudyu", "sudyu", ["Sudyu"], "Son of Cārupada; father of Bahugava (Bhagavata 9.20.3).", "m"),
    K("bahugava", "Bahugava", "bahugava", ["Bahugava"], "Son of Sudyu; father of Saṃyāti (Bhagavata 9.20.3).", "m"),
    K("samyati-puru", "Samyati", "saṃyāti", ["Saṃyāti"], "Son of Bahugava; father of Ahaṃyāti (Bhagavata 9.20.3).", "m"),
    K("ahamyati", "Ahamyati", "ahaṃyāti", ["Ahaṃyāti"], "Son of Saṃyāti; father of Raudrāśva (Bhagavata 9.20.3).", "m"),
    K("raudrashva", "Raudrashva", "raudrāśva", ["Raudrāśva"], "Son of Ahaṃyāti; father of ten sons by the apsaras Ghṛtācī (Bhagavata 9.20.3-4).", "m"),
    K("ghritachi", "Ghritachi", "ghṛtācī", ["Ghṛtācī"], "Celestial nymph (apsaras); mother of Raudrāśva's ten sons (Bhagavata 9.20.4).", "f", "apsara"),
    K("riteyu", "Riteyu", "ṛteyu", ["Ṛteyu"], "Son of Raudrāśva and Ghṛtācī; father of Rantināva (Bhagavata 9.20.4, 9.20.6).", "m"),
    K("kaksheyu", "Kaksheyu", "kakṣeyu", ["Kakṣeyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("sthandileyu", "Sthandileyu", "sthaṇḍileyu", ["Sthaṇḍileyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("kriteyuka", "Kriteyuka", "kṛteyuka", ["Kṛteyuka"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("jaleyu", "Jaleyu", "jaleyu", ["Jaleyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("sannateyu", "Sannateyu", "sannateyu", ["Sannateyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("dharmeyu", "Dharmeyu", "dharmeyu", ["Dharmeyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("satyeyu", "Satyeyu", "satyeyu", ["Satyeyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("vrateyu", "Vrateyu", "vrateyu", ["Vrateyu"], "Son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("vaneyu", "Vaneyu", "vaneyu", ["Vaneyu"], "Youngest son of Raudrāśva and Ghṛtācī (Bhagavata 9.20.4).", "m"),
    K("rantinava", "Rantinava", "rantināva", ["Rantināva"], "Son of Ṛteyu; father of Sumati, Dhruva and Apratiratha (Bhagavata 9.20.6).", "m"),
    K("sumati-puru", "Sumati", "sumati", ["Sumati"], "Son of Rantināva; father of Rebhi (Bhagavata 9.20.6-7).", "m"),
    K("dhruva", "Dhruva", "dhruva", ["Dhruva"], "Son of Rantināva (Bhagavata 9.20.6).", "m"),
    K("apratiratha", "Apratiratha", "apratiratha", ["Apratiratha"], "Son of Rantināva; father of Kaṇva (Bhagavata 9.20.6).", "m"),
    K("kanva", "Kanva", "kaṇva", ["Kaṇva", "Kaṇva Muni"], "Son of Apratiratha; sage who raised Śakuntalā; father of Medhātithi (Bhagavata 9.20.6-7, 9.20.13).", "m", "rishi"),
    K("medhatithi", "Medhatithi", "medhātithi", ["Medhātithi"], "Son of Kaṇva; father of Praskanna and other brahmins (Bhagavata 9.20.7).", "m", "rishi"),
    K("rebhi", "Rebhi", "rebhi", ["Rebhi"], "Son of Sumati; father of Duṣmanta (Bhagavata 9.20.7).", "m"),

    # --- Kauravas and Sindhu (Mahabharata 1.90, 1.108) ---------------------
    K("dushala", "Dushala", "duḥśalā", ["Duḥśalā"], "Daughter of Dhṛtarāṣṭra and Gāndhārī; wife of Jayadratha of Sindhu (Bhagavata 9.22.26; Mahabharata 1.108.14-18).", "f", "human"),
    K("chitrasena-kaurava", "Chitrasena", "citrasena", ["Citrasena"], "Son of Dhṛtarāṣṭra and Gāndhārī; one of the four chief Kauravas (Mahabharata 1.90.62).", "m"),
    K("jayadratha-sindhu", "Jayadratha", "jayadratha", ["Jayadratha"], "King of Sindhu; husband of Duḥśalā (Mahabharata 1.108.18).", "m"),
])


# --- The hundred sons of Dhritarashtra and Gandhari (Mahabharata 1.108.2-14) ---
KAURAVA_SONS = [
    ("duryodhana", "duryodhana"),
    ("yuyutsu", "yuyutsu"),
    ("dushasana", "duḥśāsana"),
    ("kaurava-duhsaha", "duḥsaha"),
    ("kaurava-duhsala", "duḥśala"),
    ("kaurava-jalasamdha", "jalasaṃdha"),
    ("kaurava-sama", "sama"),
    ("kaurava-saha", "saha"),
    ("kaurava-vindanuvinda", "vindānuvinda"),
    ("kaurava-durdharsa", "durdharṣa"),
    ("kaurava-subahu", "subāhu"),
    ("kaurava-duspradharsana", "duṣpradharṣaṇa"),
    ("kaurava-durmarsana", "durmarṣaṇa"),
    ("kaurava-durmukha", "durmukha"),
    ("kaurava-duskarna", "duṣkarṇa"),
    ("kaurava-karna", "karṇa"),
    ("kaurava-vivimsati", "viviṃśati"),
    ("vikarna", "vikarṇa"),
    ("kaurava-sulocana", "sulocana"),
    ("kaurava-citropacitra", "citropacitra"),
    ("kaurava-citraksa", "citrākṣa"),
    ("kaurava-carucitra", "cārucitra"),
    ("kaurava-sarasana", "śarāsana"),
    ("kaurava-durmada", "durmada"),
    ("kaurava-duspragaha", "duṣpragāha"),
    ("kaurava-vivitsu", "vivitsu"),
    ("kaurava-vikata", "vikaṭa"),
    ("kaurava-urnanabha", "ūrṇanābha"),
    ("kaurava-sunabha", "sunābha"),
    ("kaurava-nandopananda", "nandopananda"),
    ("kaurava-senapati", "senāpati"),
    ("kaurava-susena", "suṣeṇa"),
    ("kaurava-kundodara", "kuṇḍodara"),
    ("kaurava-mahodara", "mahodara"),
    ("kaurava-citradhvaja", "citradhvaja"),
    ("kaurava-citraratha", "citraratha"),
    ("kaurava-citrabahu", "citrabāhu"),
    ("kaurava-amitrajit", "amitrajit"),
    ("kaurava-citrabana", "citrabāṇa"),
    ("kaurava-citravarma", "citravarmā"),
    ("kaurava-suvarma", "suvarmā"),
    ("kaurava-durvimocana", "durvimocana"),
    ("kaurava-ayobahu", "ayobāhu"),
    ("kaurava-mahabahu", "mahābāhu"),
    ("kaurava-citranga", "citrāṅga"),
    ("kaurava-citrakundala", "citrakuṇḍala"),
    ("kaurava-bhimavega", "bhīmavega"),
    ("kaurava-bhimabala", "bhīmabala"),
    ("kaurava-balaki", "balāki"),
    ("kaurava-balavardhana", "balavardhana"),
    ("kaurava-ugrayudha", "ugrāyudha"),
    ("kaurava-bhimakarma", "bhīmakarmā"),
    ("kaurava-kanakayu", "kanakāyu"),
    ("kaurava-drdhayudha", "dṛḍhāyudha"),
    ("kaurava-citrayudha", "citrāyudha"),
    ("kaurava-nisangi", "niṣaṅgi"),
    ("kaurava-pasi", "pāśi"),
    ("kaurava-vrndaraka", "vṛndāraka"),
    ("kaurava-drdhavarma", "dṛḍhavarmā"),
    ("kaurava-drdhaksatra", "dṛḍhakṣatra"),
    ("kaurava-somakirti", "somakīrti"),
    ("kaurava-anudara", "anūdara"),
    ("kaurava-drdhasamdha", "dṛḍhasaṃdha"),
    ("kaurava-jarasamdha", "jarāsaṃdha"),
    ("kaurava-satyasamdha", "satyasaṃdha"),
    ("kaurava-sadahsuvak", "sadaḥsuvāk"),
    ("kaurava-ugrasrava", "ugraśravā"),
    ("kaurava-asvasena", "aśvasena"),
    ("kaurava-senani", "senāni"),
    ("kaurava-dusparajaya", "duṣparājaya"),
    ("kaurava-aparajita", "aparājita"),
    ("kaurava-panditaka", "paṇḍitaka"),
    ("kaurava-visalaksa", "viśālākṣa"),
    ("kaurava-duravara", "durāvara"),
    ("kaurava-ajita", "ajita"),
    ("kaurava-jayanta", "jayanta"),
    ("kaurava-jayatsena", "jayatsena"),
    ("kaurava-durjaya", "durjaya"),
    ("kaurava-drdhahasta", "dṛḍhahasta"),
    ("kaurava-suhasta", "suhasta"),
    ("kaurava-vatavega", "vātavega"),
    ("kaurava-suvarcas", "suvarcas"),
    ("kaurava-adityaketu", "ādityaketu"),
    ("kaurava-bahvasi", "bahvāśi"),
    ("kaurava-nagadanta", "nāgadanta"),
    ("kaurava-ugrayayin", "ugrayāyin"),
    ("kaurava-kavaci", "kavaci"),
    ("kaurava-dandadhara", "daṇḍadhāra"),
    ("kaurava-dhanurgraha", "dhanurgraha"),
    ("kaurava-ugra", "ugra"),
    ("kaurava-bhimaratha", "bhīmaratha"),
    ("kaurava-vira", "vīra"),
    ("kaurava-virabahu", "vīrabāhu"),
    ("kaurava-alolupa", "alolupa"),
    ("kaurava-bhimavikranta", "bhīmavikrānta"),
    ("kaurava-abhaya", "abhaya"),
    ("kaurava-raudrakarma", "raudrakarmā"),
    ("kaurava-drdharatha", "dṛḍharatha"),
    ("kaurava-anadhrsya", "anādhṛṣya"),
    ("kaurava-kundabhedi", "kuṇḍabhedi"),
]

special = {
    "duryodhana": ("Duryodhana", "Eldest son of Dhṛtarāṣṭra and Gāndhārī; leader of the Kauravas."),
    "yuyutsu": ("Yuyutsu", "Son of Dhṛtarāṣṭra by a vaiśya woman; the one Kaurava who sided with the Pāṇḍavas."),
    "dushasana": ("Dushasana", "Son of Dhṛtarāṣṭra and Gāndhārī; second of the hundred Kauravas."),
    "vikarna": ("Vikarna", "Son of Dhṛtarāṣṭra and Gāndhārī; one of the four chief Kauravas."),
}

for _bid, _sa in KAURAVA_SONS:
    if _bid in special:
        _name, _desc = special[_bid]
    else:
        _name = _sa[0].upper() + _sa[1:]
        _desc = "Son of Dhṛtarāṣṭra and Gāndhārī (Mahabharata 1.108.2-14)."
    BEINGS.append(K(_bid, _name, _sa, [_sa], _desc))


RELS = []

# ---------------------------------------------------------------------------
# 1. Chandra's birth, Budha, Pururavas (Bhagavata 9.14)
# ---------------------------------------------------------------------------
f("brahma", "atri", "9.14.2")
f("atri", "chandra", "9.14.3")
sp("brihaspati", "tara", "9.14.4")
f("chandra", "budha", "9.14.13-14")
m("tara", "budha", "9.14.13")
sp("budha", "ila-manu", "9.14.15")
f("budha", "pururava", "9.14.15-16")
m("ila-manu", "pururava", "9.14.15-16")
sp("pururava", "urvashi", "9.14.21-22")
for _c in ("ayus", "shrutayu-aila", "satyayu", "raya", "vijaya-aila", "jaya-aila"):
    f("pururava", _c, "9.15.1")
    m("urvashi", _c, "9.15.1")

# ---------------------------------------------------------------------------
# 2. Lines of Pururavas's sons; Jahnu -> Gadhi -> Jamadagni (9.15.2-14)
# ---------------------------------------------------------------------------
f("shrutayu-aila", "vasuman", "9.15.2")
f("satyayu", "shrutanjaya", "9.15.2")
f("raya", "eka", "9.15.2")
f("jaya-aila", "amita", "9.15.2")
f("vijaya-aila", "bhima-aila", "9.15.2")
f("bhima-aila", "kancana", "9.15.2")
f("kancana", "hotraka", "9.15.2")
f("hotraka", "jahnu-aila", "9.15.2")
f("jahnu-aila", "puru-aila", "9.15.4")
f("puru-aila", "balaka", "9.15.4")
f("balaka", "ajaka", "9.15.4")
f("ajaka", "kusha-aila", "9.15.4")
for _c in ("kushambu", "tanaya", "vasu-kusha", "kushanabha"):
    f("kusha-aila", _c, "9.15.4")
f("kushambu", "gadhi", "9.15.4")
f("gadhi", "satyavati-kaushiki", "9.15.5")
sp("richika", "satyavati-kaushiki", "9.15.5-7")
f("richika", "jamadagni", "9.15.11-12")
m("satyavati-kaushiki", "jamadagni", "9.15.11-12")
sp("jamadagni", "renuka", "9.15.12")
f("jamadagni", "parashurama", "9.15.12-13")
m("renuka", "parashurama", "9.15.12-13")
INC("parashurama", "vishnu", "Bhagavata 9.15.14")

# ---------------------------------------------------------------------------
# 3. Vishvamitra line (9.16.28-37)
# ---------------------------------------------------------------------------
f("gadhi", "vishvamitra", "9.16.28")
f("vishvamitra", "madhucchandas", "9.16.29")
F("vishvamitra", "shunahshepa", "Bhagavata 9.16.30-36", "high")

# ---------------------------------------------------------------------------
# 4. Ayus's sons and the Kshatravriddha / Kashi line (9.17.1-17)
# ---------------------------------------------------------------------------
for _c in ("nahusha", "kshatravriddha", "raji", "rabha", "anena-ayus"):
    f("ayus", _c, "9.17.1")
f("kshatravriddha", "suhotra", "9.17.1")
for _c in ("kashya", "kusha-kshatravriddha", "gritsamada"):
    f("suhotra", _c, "9.17.1")
f("gritsamada", "shunaka-gritsamada", "9.17.1")
f("shunaka-gritsamada", "saunaka", "9.17.1")
f("kashya", "kashi", "9.17.4")
f("kashi", "rashtra", "9.17.4")
f("rashtra", "dirghatama-kashi", "9.17.4")
f("dirghatama-kashi", "dhanvantari", "9.17.4")
INC("dhanvantari", "vishnu", "Bhagavata 9.17.4")
f("dhanvantari", "ketuman-kashi", "9.17.5")
f("ketuman-kashi", "bhimaratha", "9.17.5")
f("bhimaratha", "divodasa-kashi", "9.17.5")
f("divodasa-kashi", "dyuman", "9.17.5")
f("dyuman", "alarka", "9.17.6-7")
f("alarka", "santati", "9.17.8")
f("santati", "sunitha-kashi", "9.17.8")
f("sunitha-kashi", "niketana", "9.17.8")
f("niketana", "dharmaketu", "9.17.8")
f("dharmaketu", "satyaketu", "9.17.8")
f("satyaketu", "dhrishtaketu-kashi", "9.17.9")
f("dhrishtaketu-kashi", "sukumara", "9.17.9")
f("sukumara", "vitihotra-kashi", "9.17.9")
f("vitihotra-kashi", "bharga-kashi", "9.17.9")
f("bharga-kashi", "bhargabhumi", "9.17.9")
# Rabha line
f("rabha", "rabhasa", "9.17.10")
f("rabhasa", "gambhira", "9.17.10")
f("gambhira", "akriya", "9.17.10")
f("akriya", "brahmavit", "9.17.11")
# Anena line
f("anena-ayus", "shuddha", "9.17.11")
f("shuddha", "shuci-anena", "9.17.11")
f("shuci-anena", "dharmasarathi", "9.17.11")
f("dharmasarathi", "shantaraja", "9.17.12")
# Kusha (grandson of Kshatravriddha) line
f("kusha-kshatravriddha", "prati", "9.17.16")
f("prati", "sanjaya-kshatravriddha", "9.17.16")
f("sanjaya-kshatravriddha", "jaya-kshatravriddha", "9.17.16")
f("jaya-kshatravriddha", "krita", "9.17.16")
f("krita", "haryabala", "9.17.16")
f("haryabala", "sahadeva-kshatravriddha", "9.17.17")
f("sahadeva-kshatravriddha", "hina", "9.17.17")
f("hina", "jayasena-kshatravriddha", "9.17.17")
f("jayasena-kshatravriddha", "sankriti-kshatravriddha", "9.17.17")
f("sankriti-kshatravriddha", "jaya-sankriti", "9.17.17")

# ---------------------------------------------------------------------------
# 5. Nahusha, Yayati and the five sons (9.18-9.19)
# ---------------------------------------------------------------------------
for _c in ("yati", "yayati", "samyati", "ayati", "viyati", "kriti-nahusha"):
    f("nahusha", _c, "9.18.1")
f("shukra", "devayani", "9.18.4")
f("vrishaparva", "sharmishtha", "9.18.6")
sp("yayati", "devayani", "9.18.4")
sp("yayati", "sharmishtha", "9.18.30-33")
for _c in ("yadu", "turvasu"):
    f("yayati", _c, "9.18.33")
    m("devayani", _c, "9.18.33")
for _c in ("druhyu", "anu", "puru"):
    f("yayati", _c, "9.18.33")
    m("sharmishtha", _c, "9.18.33")

# ---------------------------------------------------------------------------
# 6. Puru line to Bharata and the Panchala line (9.20-9.22.3)
# ---------------------------------------------------------------------------
f("puru", "janamejaya-puru", "9.20.2")
f("janamejaya-puru", "prachinvat", "9.20.2")
f("prachinvat", "pravira", "9.20.2")
f("pravira", "manasyu", "9.20.2")
f("manasyu", "charupada", "9.20.2")
f("charupada", "sudyu", "9.20.3")
f("sudyu", "bahugava", "9.20.3")
f("bahugava", "samyati-puru", "9.20.3")
f("samyati-puru", "ahamyati", "9.20.3")
f("ahamyati", "raudrashva", "9.20.3")
for _c in ("riteyu", "kaksheyu", "sthandileyu", "kriteyuka", "jaleyu", "sannateyu", "dharmeyu", "satyeyu", "vrateyu", "vaneyu"):
    f("raudrashva", _c, "9.20.4")
    m("ghritachi", _c, "9.20.4")
f("riteyu", "rantinava", "9.20.6")
for _c in ("sumati-puru", "dhruva", "apratiratha"):
    f("rantinava", _c, "9.20.6")
f("apratiratha", "kanva", "9.20.6")
f("kanva", "medhatithi", "9.20.7")
f("sumati-puru", "rebhi", "9.20.7")
f("rebhi", "dushmanta", "9.20.7")
f("vishvamitra", "shakuntala", "9.20.13")
m("menaka", "shakuntala", "9.20.13")
sp("dushmanta", "shakuntala", "9.20.16")
f("dushmanta", "bharata-daushyanti", "9.20.17-24")
m("shakuntala", "bharata-daushyanti", "9.20.17-24")
SP("utathya", "mamata", "Mahabharata 1.98.6-7")
f("brihaspati", "bharadvaja", "9.20.36-39")
m("mamata", "bharadvaja", "9.20.36-39")
F("bharata-daushyanti", "bharadvaja", "Bhagavata 9.20.34-39; Bhagavata 9.21.1", "medium")
f("bharadvaja", "manyu", "9.21.1")
for _c in ("brihatkshatra", "jaya-vitatha", "mahavirya-vitatha", "nara-vitatha", "garga"):
    f("manyu", _c, "9.21.1")
f("nara-vitatha", "sankriti", "9.21.1")
f("sankriti", "guru-sankriti", "9.21.2")
f("sankriti", "rantideva", "9.21.2")
f("garga", "shini-garga", "9.21.19")
f("shini-garga", "gargya", "9.21.19")
f("mahavirya-vitatha", "duritakshaya", "9.21.19")
for _c in ("trayyaruni", "kavi-duritakshaya", "pushkararuni"):
    f("duritakshaya", _c, "9.21.19")
f("brihatkshatra", "hasti", "9.21.19")
for _c in ("ajamidha", "dvimidha", "purumidha"):
    f("hasti", _c, "9.21.21")
# Ajamidha -> Brihadishu line
f("ajamidha", "brihadishu", "9.21.22")
f("brihadishu", "brihaddhanu", "9.21.22")
f("brihaddhanu", "brihatkaya", "9.21.22")
f("brihatkaya", "jayadratha-ajamidha", "9.21.22")
f("jayadratha-ajamidha", "vishada", "9.21.23")
f("vishada", "syenajit", "9.21.23")
for _c in ("ruciraashva", "dridhahanu", "kashya-ajamidha", "vatsa-syenajit"):
    f("syenajit", _c, "9.21.23")
f("ruciraashva", "para", "9.21.24")
f("para", "prithusena", "9.21.24")
f("para", "nipa-ajamidha", "9.21.24")
f("nipa-ajamidha", "brahmadatta", "9.21.25")
f("shuka", "kritvi", "9.21.25")
sp("brahmadatta", "kritvi", "9.21.25")
m("kritvi", "brahmadatta", "9.21.25")
sp("brahmadatta", "sarasvati-brahmadatta", "9.21.25")
f("brahmadatta", "vishvaksena", "9.21.25")
m("sarasvati-brahmadatta", "vishvaksena", "9.21.25")
f("vishvaksena", "udaksena", "9.21.26")
f("udaksena", "bhallata", "9.21.26")
# Dvimidha line
f("dvimidha", "yavinara-dvimidha", "9.21.27")
f("yavinara-dvimidha", "kritiman", "9.21.27")
f("kritiman", "satyadhriti-dvimidha", "9.21.27")
f("satyadhriti-dvimidha", "dridhanemi", "9.21.27")
f("dridhanemi", "suparshva", "9.21.27")
f("suparshva", "sumati-dvimidha", "9.21.28")
f("sumati-dvimidha", "sannatiman", "9.21.28")
f("sannatiman", "kriti-dvimidha", "9.21.28")
f("kriti-dvimidha", "nipa-dvimidha", "9.21.28")
f("nipa-dvimidha", "udgrayudha", "9.21.28")
f("udgrayudha", "kshemya", "9.21.28")
f("kshemya", "suvira", "9.21.28")
f("suvira", "ripunjaya-dvimidha", "9.21.28")
f("ripunjaya-dvimidha", "bahuratha", "9.21.30")
# Ajamidha + Nalini line
sp("ajamidha", "nalini", "9.21.30")
f("ajamidha", "nila", "9.21.30")
m("nalini", "nila", "9.21.30")
f("nila", "shanti", "9.21.30")
f("shanti", "sushanti", "9.21.31")
f("sushanti", "puruja", "9.21.31")
f("puruja", "arka", "9.21.31")
f("arka", "bharmyashva", "9.21.31")
for _c in ("mudgala", "yavinara-bharmyashva", "brihadivishva", "kampilla", "sanjaya-bharmyashva"):
    f("bharmyashva", _c, "9.21.31")
f("mudgala", "divodasa-panchala", "9.21.34")
f("mudgala", "ahalya", "9.21.34")
sp("ahalya", "gautama", "9.21.34")
f("gautama", "shata-ananda", "9.21.34")
m("ahalya", "shata-ananda", "9.21.34")
f("shata-ananda", "satyadhriti-mudgala", "9.21.35")
f("satyadhriti-mudgala", "sharadvana", "9.21.35")
f("sharadvana", "kripa", "9.21.35-36")
f("sharadvana", "kripi", "9.21.35-36")
sp("drona", "kripi", "9.21.36")
mbh("bharadvaja", "drona", "1.121.3-5")
mbhsp("drona", "kripi", "1.121.11")
mbh("drona", "ashvatthama", "1.121.12")
mbhm("kripi", "ashvatthama", "1.121.12")
# Panchala line
f("divodasa-panchala", "mitrayu", "9.22.1")
for _c in ("cyavana-divodasa", "sudasa-panchala", "sahadeva-divodasa", "somaka"):
    f("mitrayu", _c, "9.22.1")
f("somaka", "jantu", "9.22.1")
f("somaka", "prishata", "9.22.2")
f("prishata", "drupada", "9.22.2")
F("drupada", "draupadi", "Bhagavata 9.22.3; Mahabharata 1.155.40-50")
F("drupada", "dhrishtadyumna", "Bhagavata 9.22.3; Mahabharata 1.155.40-50")
f("dhrishtadyumna", "dhrishtaketu-panchala", "9.22.3")
mbhsp("drupada", "prishati", "1.155.47-50")
mbhm("prishati", "draupadi", "1.155.47-50")
mbhm("prishati", "dhrishtadyumna", "1.155.47-50")
mbh("drupada", "shikhandin", "5.191.8")

# ---------------------------------------------------------------------------
# 7. Kuru line: Samvarana -> Kuru -> ... -> Pratipa -> Shantanu (9.22.4-22)
# ---------------------------------------------------------------------------
f("ajamidha", "riksha-ajamidha", "9.22.4")
f("riksha-ajamidha", "samvarana", "9.22.4")
sp("samvarana", "tapati", "9.22.4-5")
f("samvarana", "kuru", "9.22.4-5")
m("tapati", "kuru", "9.22.4-5")
for _c in ("parikshit-kuru", "sudhanu", "jahnu-kuru", "nishadha-kuru"):
    f("kuru", _c, "9.22.4")
f("sudhanu", "suhotra-kuru", "9.22.4-5")
f("suhotra-kuru", "chyavana-kuru", "9.22.4-5")
f("chyavana-kuru", "kriti-kuru", "9.22.4-5")
f("kriti-kuru", "uparicara-vasu", "9.22.6")
for _c in ("brihadratha-vasu", "kushamba-vasu", "matsya-vasu", "pratyagra-vasu", "cedipa-vasu"):
    f("uparicara-vasu", _c, "9.22.6")
f("brihadratha-vasu", "kushagra", "9.22.7")
f("kushagra", "rishabha-kushagra", "9.22.7")
f("rishabha-kushagra", "satyahita", "9.22.7")
f("satyahita", "pushpavan", "9.22.7")
f("pushpavan", "jahu", "9.22.7")
f("brihadratha-vasu", "jarasandha", "9.22.8")
f("jarasandha", "sahadeva-magadha", "9.22.9")
f("sahadeva-magadha", "somapi", "9.22.9")
f("somapi", "shrutashrava-somapi", "9.22.9")
f("jahnu-kuru", "suratha-kuru", "9.22.9")
f("suratha-kuru", "viduratha-kuru", "9.22.10")
f("viduratha-kuru", "sarvabhauma", "9.22.10")
f("sarvabhauma", "jayasena-kuru", "9.22.10")
f("jayasena-kuru", "radhika", "9.22.10")
f("radhika", "ayutayu-kuru", "9.22.10")
f("ayutayu-kuru", "akrodhana", "9.22.11")
f("akrodhana", "devatithi", "9.22.11")
f("devatithi", "riksha-kuru", "9.22.11")
f("riksha-kuru", "dilipa-kuru", "9.22.11")
f("dilipa-kuru", "pratipa", "9.22.11")
for _c in ("devapi", "shantanu", "bahlika"):
    f("pratipa", _c, "9.22.12")
f("bahlika", "somadatta-kuru", "9.22.18")
for _c in ("bhuri", "bhurishrava", "shala"):
    f("somadatta-kuru", _c, "9.22.18")
sp("shantanu", "ganga", "9.22.18")
f("shantanu", "bhishma", "9.22.18")
m("ganga", "bhishma", "9.22.18")
sp("shantanu", "satyavati", "9.22.20-21")
f("shantanu", "chitrangada", "9.22.20")
m("satyavati", "chitrangada", "9.22.20")
f("shantanu", "vichitravirya", "9.22.21")
m("satyavati", "vichitravirya", "9.22.21")
f("parashara", "vyasa", "9.22.21")
m("satyavati", "vyasa", "9.22.21")
f("vyasa", "shuka", "9.22.21")
f("kashiraja", "ambika", "9.22.21-22")
f("kashiraja", "ambalika", "9.22.21-22")
SIB("ambika", "ambalika", "Bhagavata 9.22.21-22")
sp("vichitravirya", "ambika", "9.22.21-22")
sp("vichitravirya", "ambalika", "9.22.21-22")
f("vyasa", "dhritarashtra", "9.22.25")
m("ambika", "dhritarashtra", "9.22.25")
f("vyasa", "pandu", "9.22.25")
m("ambalika", "pandu", "9.22.25")
f("vyasa", "vidura", "9.22.25")
m("dasi-vichitravirya", "vidura", "9.22.25")

# ---------------------------------------------------------------------------
# 8. Dhritarashtra, Gandhari, the Kauravas; Pandu and the Pandavas
# ---------------------------------------------------------------------------
sp("dhritarashtra", "gandhari", "9.22.26")
F("subala", "gandhari", "Mahabharata 1.103.9-11")
SIB("gandhari", "shakuni", "Mahabharata 1.103.14")
f("dhritarashtra", "duryodhana", "9.22.26")
m("gandhari", "duryodhana", "9.22.26")
F("dhritarashtra", "dushasana", "Bhagavata 9.22.26; Mahabharata 1.108.2")
M("gandhari", "dushasana", "Bhagavata 9.22.26; Mahabharata 1.108.2")
F("dhritarashtra", "vikarna", "Bhagavata 9.22.26; Mahabharata 1.108.4")
M("gandhari", "vikarna", "Bhagavata 9.22.26; Mahabharata 1.108.4")
F("dhritarashtra", "chitrasena-kaurava", "Mahabharata 1.90.62")
M("gandhari", "chitrasena-kaurava", "Bhagavata 9.22.26; Mahabharata 1.90.62")
F("dhritarashtra", "yuyutsu", "Mahabharata 1.107.1; Mahabharata 1.108.2")
F("dhritarashtra", "dushala", "Bhagavata 9.22.26; Mahabharata 1.108.14")
M("gandhari", "dushala", "Bhagavata 9.22.26; Mahabharata 1.108.14")
F("dushala", "jayadratha-sindhu", "Mahabharata 1.108.18")
for _bid, _sa in KAURAVA_SONS:
    if _bid in ("duryodhana", "yuyutsu", "dushasana", "vikarna"):
        continue
    F("dhritarashtra", _bid, "Bhagavata 9.22.26; Mahabharata 1.108.2-14")
    M("gandhari", _bid, "Bhagavata 9.22.26; Mahabharata 1.108.2-14")
sp("pandu", "kunti", "9.22.27")
sp("pandu", "madri", "9.22.27")
f("pandu", "yudhishthira", "9.22.27")
m("kunti", "yudhishthira", "9.22.27")
f("pandu", "bhima", "9.22.27")
m("kunti", "bhima", "9.22.27")
f("pandu", "arjuna", "9.22.27")
m("kunti", "arjuna", "9.22.27")
f("pandu", "nakula", "9.22.27")
m("madri", "nakula", "9.22.27")
f("pandu", "sahadeva", "9.22.27")
m("madri", "sahadeva", "9.22.27")
# divine fathers of the Pandavas
F("yama", "yudhishthira", "Bhagavata 9.22.27")
F("vayu", "bhima", "Bhagavata 9.22.27")
F("indra", "arjuna", "Bhagavata 9.22.27")
F("nasatya", "nakula", "Bhagavata 9.22.27")
F("dasra", "sahadeva", "Bhagavata 9.22.27")
# Kunti's family and Karna
F("shura", "kunti", "Bhagavata 9.24.28-31; Mahabharata 1.104.1")
M("marisha", "kunti", "Bhagavata 9.24.28-31")
F("kuntibhoja", "kunti", "Mahabharata 1.104.2-3", "medium")
F("vivasvan", "karna", "Bhagavata 9.24.32-36; Mahabharata 1.104.8-11")
M("kunti", "karna", "Bhagavata 9.24.32-36; Mahabharata 1.104.8-11")
F("adhiratha", "karna", "Bhagavata 9.23.13; Mahabharata 1.104.14", "medium")
M("radha", "karna", "Mahabharata 1.104.11-14", "medium")
f("karna", "vrishasena", "9.23.14")
# Draupadi's marriages and the Pandava sons
for _p in ("yudhishthira", "bhima", "arjuna", "nakula", "sahadeva"):
    SP(_p, "draupadi", "Bhagavata 9.22.27-28")
f("yudhishthira", "prativindhya", "9.22.29")
m("draupadi", "prativindhya", "9.22.29")
f("bhima", "srutasena-pandava", "9.22.29")
m("draupadi", "srutasena-pandava", "9.22.29")
f("arjuna", "shrutakirti-pandava", "9.22.29")
m("draupadi", "shrutakirti-pandava", "9.22.29")
f("nakula", "shatanika-nakula", "9.22.29")
m("draupadi", "shatanika-nakula", "9.22.29")
f("sahadeva", "shrutakarma", "9.22.29-30")
m("draupadi", "shrutakarma", "9.22.29-30")
sp("yudhishthira", "pauravi", "9.22.30")
f("yudhishthira", "devaka-pandava", "9.22.30")
m("pauravi", "devaka-pandava", "9.22.30")
sp("bhima", "hidimba", "9.22.30")
f("bhima", "ghatotkacha", "9.22.30")
m("hidimba", "ghatotkacha", "9.22.30")
sp("bhima", "kali-bhima", "9.22.30")
f("bhima", "sarvagata", "9.22.30")
m("kali-bhima", "sarvagata", "9.22.30")
sp("sahadeva", "vijaya-sahadeva", "9.22.30")
f("sahadeva", "suhotra-sahadeva", "9.22.30")
m("vijaya-sahadeva", "suhotra-sahadeva", "9.22.30")
sp("nakula", "karenumati", "9.22.32")
f("nakula", "naramitra", "9.22.32")
m("karenumati", "naramitra", "9.22.32")
sp("arjuna", "ulupi", "9.22.32")
f("arjuna", "iravan", "9.22.32")
m("ulupi", "iravan", "9.22.32")
SP("arjuna", "citrangada-manipura", "Bhagavata 9.22.32; Mahabharata 1.90.85")
f("arjuna", "babhruvahana", "9.22.32")
M("citrangada-manipura", "babhruvahana", "Bhagavata 9.22.32; Mahabharata 1.90.85")
sp("arjuna", "subhadra", "9.22.33")
f("arjuna", "abhimanyu", "9.22.33")
m("subhadra", "abhimanyu", "9.22.33")
sp("abhimanyu", "uttara", "9.22.33")
f("virata", "uttara", "9.22.33")
f("abhimanyu", "parikshit", "9.22.33")
m("uttara", "parikshit", "9.22.33")

# ---------------------------------------------------------------------------
# 9. Parikshit -> Janamejaya -> ... -> Kshemaka; future Magadha line (9.22.35-49)
# ---------------------------------------------------------------------------
for _c in ("janamejaya", "shrutasena-parikshit", "bhimasena-parikshit", "ugrasena-parikshit"):
    f("parikshit", _c, "9.22.33-35")
mbhsp("parikshit", "madravati", "1.90.93")
mbhm("madravati", "janamejaya", "1.90.93")
mbhsp("janamejaya", "vapushtama", "1.90.94")
f("janamejaya", "shatanika-janamejaya", "9.22.38")
mbhm("vapushtama", "shatanika-janamejaya", "1.90.94")
mbh("janamejaya", "shanku", "1.90.94")
mbhsp("shatanika-janamejaya", "vaidehi", "1.90.95")
mbh("shatanika-janamejaya", "ashvamedhadatta", "1.90.95")
mbhm("vaidehi", "ashvamedhadatta", "1.90.95")
f("shatanika-janamejaya", "sahasranika", "9.22.39")
f("sahasranika", "ashvamedhaja", "9.22.39")
f("ashvamedhaja", "asimakrishna", "9.22.39")
f("asimakrishna", "nemicakra", "9.22.39")
f("nemicakra", "citraratha-kuru", "9.22.40")
f("citraratha-kuru", "shuciratha", "9.22.40")
f("shuciratha", "vrishtiman", "9.22.41")
f("vrishtiman", "sushena-kuru", "9.22.41")
f("sushena-kuru", "sunitha-kuru", "9.22.41")
f("sunitha-kuru", "nricakshu", "9.22.41")
f("nricakshu", "sukhinala", "9.22.41")
f("sukhinala", "pariplava", "9.22.42")
f("pariplava", "sunaya", "9.22.42")
f("sunaya", "medhavi", "9.22.42")
f("medhavi", "nripanjaya", "9.22.42")
f("nripanjaya", "durva", "9.22.42")
f("durva", "timi", "9.22.42")
f("timi", "brihadratha-kuru", "9.22.43")
f("brihadratha-kuru", "sudasa-kuru", "9.22.43")
f("sudasa-kuru", "shatanika-sudasa", "9.22.43")
f("shatanika-sudasa", "durdamana", "9.22.43")
f("durdamana", "mahinara", "9.22.43")
f("mahinara", "dandapani", "9.22.44")
f("dandapani", "nimi-kuru", "9.22.44")
f("nimi-kuru", "kshemaka", "9.22.44")
# future Magadha line
f("sahadeva-magadha", "marjari", "9.22.46")
f("marjari", "shrutashrava-marjari", "9.22.46")
f("shrutashrava-marjari", "yutayu", "9.22.46")
f("yutayu", "niramitra-magadha", "9.22.46")
f("niramitra-magadha", "sunakshatra-magadha", "9.22.46")
f("sunakshatra-magadha", "brihatsena", "9.22.46")
f("brihatsena", "karmajit", "9.22.46")
f("karmajit", "sutanjaya", "9.22.46")
f("sutanjaya", "vipra", "9.22.46")
f("vipra", "shuci-magadha", "9.22.46")
f("shuci-magadha", "kshema-magadha", "9.22.46")
f("kshema-magadha", "suvrata", "9.22.46")
f("suvrata", "dharmasutra", "9.22.46")
f("dharmasutra", "sama-magadha", "9.22.46")
f("sama-magadha", "dyumatsena", "9.22.46")
f("dyumatsena", "sumati-magadha", "9.22.46")
f("sumati-magadha", "subala-magadha", "9.22.46")
f("subala-magadha", "sunitha-magadha", "9.22.49")
f("sunitha-magadha", "satyajit", "9.22.49")
f("satyajit", "vishvajit", "9.22.49")
f("vishvajit", "ripunjaya-magadha", "9.22.49")

# ---------------------------------------------------------------------------
# 10. Anu line (9.23.1-13)
# ---------------------------------------------------------------------------
for _c in ("sabhanara", "cakshu-anu", "pareshnu"):
    f("anu", _c, "9.23.1")
f("sabhanara", "kalanara", "9.23.1")
f("kalanara", "srinjaya-anu", "9.23.1")
f("srinjaya-anu", "janamejaya-anu", "9.23.2")
f("janamejaya-anu", "mahashala", "9.23.2")
f("mahashala", "mahamana", "9.23.2")
f("mahamana", "ushinara", "9.23.2")
f("mahamana", "titikshu", "9.23.2")
for _c in ("shibi", "vara-ushinara", "krimi", "daksha-ushinara"):
    f("ushinara", _c, "9.23.3")
for _c in ("vrishadarbha", "sudhira", "madra-shibi", "kekaya-shibi"):
    f("shibi", _c, "9.23.3")
f("titikshu", "rushadratha", "9.23.3")
f("rushadratha", "homa", "9.23.3")
f("homa", "sutapa", "9.23.3")
f("sutapa", "bali-anu", "9.23.3")
for _c in ("anga", "vanga", "kalinga", "suhma", "pundra", "odra"):
    f("dirghatama-rigvedic", _c, "9.23.5")
    m("bali-wife", _c, "9.23.5")
f("anga", "khalapana", "9.23.6")
f("khalapana", "diviratha", "9.23.6")
f("diviratha", "dharmaratha", "9.23.7")
f("dharmaratha", "citraratha-romapada", "9.23.7")
F("citraratha-romapada", "shanta", "Bhagavata 9.23.7; Ramayana 1.11.3")
SP("shanta", "rishyashringa", "Bhagavata 9.23.7; Ramayana 1.9.13")
f("citraratha-romapada", "caturanga", "9.23.7")
f("caturanga", "prithulaksha", "9.23.7")
for _c in ("brihadratha-anga", "brihatkarma", "brihadbhanu"):
    f("prithulaksha", _c, "9.23.11")
f("brihadratha-anga", "brihanmana", "9.23.11")
f("brihanmana", "jayadratha-anga", "9.23.11")
sp("jayadratha-anga", "sambhuti", "9.23.12")
f("jayadratha-anga", "vijaya-anga", "9.23.12")
m("sambhuti", "vijaya-anga", "9.23.12")
f("vijaya-anga", "dhriti-anga", "9.23.12")
f("dhriti-anga", "dhritavrata", "9.23.12")
f("dhritavrata", "satkarma", "9.23.12")
f("satkarma", "adhiratha", "9.23.12")

# ---------------------------------------------------------------------------
# 11. Druhyu line (9.23.14-16)
# ---------------------------------------------------------------------------
f("druhyu", "babhru-druhyu", "9.23.14")
f("babhru-druhyu", "setu", "9.23.14")
f("setu", "arabdha", "9.23.15")
f("arabdha", "gandhara", "9.23.15")
f("gandhara", "dharma-druhyu", "9.23.15")
f("dharma-druhyu", "dhrita", "9.23.15")
f("dhrita", "durmada-druhyu", "9.23.15")
f("durmada-druhyu", "praceta", "9.23.15")

# ---------------------------------------------------------------------------
# 12. Turvasu line (9.23.16-18)
# ---------------------------------------------------------------------------
f("turvasu", "vahni", "9.23.16")
f("vahni", "bharga-turvasu", "9.23.16")
f("bharga-turvasu", "bhanuman-turvasu", "9.23.16")
f("bhanuman-turvasu", "tribhanu", "9.23.17")
f("tribhanu", "karandhama-turvasu", "9.23.17")
f("karandhama-turvasu", "maruta", "9.23.17")
F("maruta", "dushmanta", "Bhagavata 9.23.17-18", "medium")
