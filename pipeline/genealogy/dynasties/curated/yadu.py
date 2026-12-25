"""Yadu Vamsha: Yadu -> Sahasrajit / Kroshta -> ... -> Satvata -> Vrishni / Andhaka ->
Shura -> Vasudeva -> Krishna, Balarama, Subhadra; Krishna's wives and sons; Pradyumna ->
Aniruddha -> Vajra -> ...; Kamsa, Ugrasena, Devaka, Akrura and the Vrishni heroes.

Primary source: Bhagavata Purana 9.23.20-9.24.67 and 10.52-10.61, 10.90 (verse-cited),
with Mahabharata 1.211-213 (Subhadra) and Vishnu Purana 4.15 (Yadava line variants).
"""
from model import B, F, M, SP, SIB, G, INC, DESC


def f(a, b, ref, conf="high"):
    F(a, b, f"Bhagavata {ref}", conf)


def m(a, b, ref, conf="high"):
    M(a, b, f"Bhagavata {ref}", conf)


def sp(a, b, ref, conf="high"):
    SP(a, b, f"Bhagavata {ref}", conf)


def K(id, name, sa, aliases=(), desc="", gender="m", type="king"):
    return B(id, name, sa, list(aliases), type, desc, gender)


BEINGS = [
    # --- Yadu's sons and the Sahasrajit / Haihaya line (9.23.20-29) --------
    K("sahasrajit", "Sahasrajit", "sahasrajit", ["Sahasrajit"], "Eldest son of Yadu; father of Śatajit (Bhagavata 9.23.20).", "m"),
    K("kroshta", "Kroshta", "kroṣṭā", ["Kroṣṭā", "Kroṣṭu"], "Son of Yadu; ancestor of the Kroshta line leading to Śaśabindu, Jyamagha and Vidarbha (Bhagavata 9.23.20, 9.23.30).", "m"),
    K("nala-yadu", "Nala", "nala", ["Nala"], "Son of Yadu (Bhagavata 9.23.20).", "m"),
    K("ripu", "Ripu", "ripu", ["Ripu"], "Son of Yadu (Bhagavata 9.23.20).", "m"),
    K("shatajit-yadu", "Shatajit", "śatajit", ["Śatajit"], "Son of Sahasrajit; father of Mahāhaya, Reṇuhaya and Haihaya (Bhagavata 9.23.20).", "m"),
    K("mahahaya", "Mahahaya", "mahāhaya", ["Mahāhaya"], "Son of Śatajit (Bhagavata 9.23.20).", "m"),
    K("renuhaya", "Renuhaya", "reṇuhaya", ["Reṇuhaya"], "Son of Śatajit (Bhagavata 9.23.20).", "m"),
    K("haihaya", "Haihaya", "haihaya", ["Haihaya"], "Son of Śatajit; ancestor of the Haihaya kings (Bhagavata 9.23.20).", "m"),
    K("dharma-haihaya", "Dharma", "yama", ["Dharma"], "Son of Haihaya; father of Netra (Bhagavata 9.23.22).", "m"),
    K("netra-haihaya", "Netra", "netra", ["Netra"], "Son of Dharma; father of Kunti (Bhagavata 9.23.22).", "m"),
    K("kunti-haihaya", "Kunti", "kunti", ["Kunti"], "Son of Netra; father of Sohañji (Bhagavata 9.23.22).", "m"),
    K("sohanji", "Sohanji", "sohañji", ["Sohañji"], "Son of Kunti; father of Mahiṣmān (Bhagavata 9.23.22).", "m"),
    K("mahishman", "Mahishman", "mahiṣmān", ["Mahiṣmān"], "Son of Sohañji; father of Bhadrasenaka (Bhagavata 9.23.22).", "m"),
    K("bhadrasenaka", "Bhadrasenaka", "bhadrasenaka", ["Bhadrasenaka", "Bhadrasena"], "Son of Mahiṣmān; father of Durmada and Dhanaka (Bhagavata 9.23.22-23).", "m"),
    K("durmada-haihaya", "Durmada", "durmada", ["Durmada"], "Son of Bhadrasenaka (Bhagavata 9.23.23).", "m"),
    K("dhanaka", "Dhanaka", "dhanaka", ["Dhanaka"], "Son of Bhadrasenaka; father of Kṛtavīrya, Kṛtāgni, Kṛtavarmā and Kṛtaujā (Bhagavata 9.23.23).", "m"),
    K("kritavirya", "Kritavirya", "kṛtavīrya", ["Kṛtavīrya"], "Son of Dhanaka; father of Kārtavīryārjuna (Bhagavata 9.23.23-24).", "m"),
    K("kritagni", "Kritagni", "kṛtāgni", ["Kṛtāgni"], "Son of Dhanaka (Bhagavata 9.23.23).", "m"),
    K("kritavarma-haihaya", "Kritavarma", "kṛtavarmā", ["Kṛtavarmā"], "Son of Dhanaka (Bhagavata 9.23.23).", "m"),
    K("kritauja", "Kritauja", "kṛtaujā", ["Kṛtaujā"], "Son of Dhanaka (Bhagavata 9.23.23).", "m"),
    K("jayadhvaja", "Jayadhvaja", "jayadhvaja", ["Jayadhvaja"], "Son of Kārtavīryārjuna; father of Tālajaṅgha (Bhagavata 9.23.27-28).", "m"),
    K("shurasena-haihaya", "Shurasena", "śūrasena", ["Śūrasena"], "Son of Kārtavīryārjuna (Bhagavata 9.23.27).", "m"),
    K("vrishabha-haihaya", "Vrishabha", "vṛṣabha", ["Vṛṣabha"], "Son of Kārtavīryārjuna (Bhagavata 9.23.27).", "m"),
    K("madhu-kartavirya", "Madhu", "madhu", ["Madhu"], "Son of Kārtavīryārjuna (Bhagavata 9.23.27).", "m"),
    K("urjita", "Urjita", "ūrjita", ["Ūrjita"], "Son of Kārtavīryārjuna (Bhagavata 9.23.27).", "m"),
    K("talajangha", "Talajangha", "tālajaṅgha", ["Tālajaṅgha"], "Son of Jayadhvaja; had a hundred sons (Bhagavata 9.23.28).", "m"),
    K("vitihotra-haihaya", "Vitihotra", "vītihotra", ["Vītihotra"], "Eldest son of Tālajaṅgha; father of Madhu (Bhagavata 9.23.29).", "m"),
    K("madhu-vitihotra", "Madhu", "madhu", ["Madhu"], "Son of Vītihotra; father of Vṛṣṇi (Bhagavata 9.23.29).", "m"),
    K("vrishni-haihaya", "Vrishni", "vṛṣṇi", ["Vṛṣṇi"], "Son of Madhu; eldest of Madhu's hundred sons; ancestor of the Vṛṣṇi dynasty (Bhagavata 9.23.29).", "m"),
    # --- Kroshta line to Vidarbha (9.23.30-38) ----------------------------
    K("vrijinivan", "Vrijinivan", "vṛjinavān", ["Vṛjinavān"], "Son of Kroṣṭā; father of Svāhita (Bhagavata 9.23.30).", "m"),
    K("svahita", "Svahita", "svāhita", ["Svāhita"], "Son of Vṛjinavān; father of Viṣadgu (Bhagavata 9.23.30).", "m"),
    K("vishadgu", "Vishadgu", "viṣadgu", ["Viṣadgu"], "Son of Svāhita; father of Citraratha (Bhagavata 9.23.30).", "m"),
    K("citraratha-yadu", "Citraratha", "citraratha", ["Citraratha"], "Son of Viṣadgu; father of Śaśabindu (Bhagavata 9.23.30).", "m"),
    K("shashabindu", "Shashabindu", "śaśabindu", ["Śaśabindu"], "Son of Citraratha; great mystic and emperor with ten thousand wives and countless sons (Bhagavata 9.23.30-33).", "m"),
    K("prithushravas", "Prithushravas", "pṛthuśravā", ["Pṛthuśravā"], "Foremost son of Śaśabindu; father of Dharma (Bhagavata 9.23.33).", "m"),
    K("dharma-yadu", "Dharma", "yama", ["Dharma"], "Son of Pṛthuśravā; father of Uśanā (Bhagavata 9.23.33).", "m"),
    K("ushana", "Ushana", "uśanā", ["Uśanā"], "Son of Dharma; performer of a hundred horse sacrifices; father of Rucaka (Bhagavata 9.23.33-34).", "m"),
    K("rucaka", "Rucaka", "rucaka", ["Rucaka"], "Son of Uśanā; father of Purujit, Rukma, Rukmeṣu, Pṛthu and Jyāmagha (Bhagavata 9.23.34).", "m"),
    K("purujit-yadu", "Purujit", "purujit", ["Purujit"], "Son of Rucaka (Bhagavata 9.23.34).", "m"),
    K("rukma", "Rukma", "rukma", ["Rukma"], "Son of Rucaka (Bhagavata 9.23.34).", "m"),
    K("rukmeshu", "Rukmeshu", "rukmeṣu", ["Rukmeṣu"], "Son of Rucaka (Bhagavata 9.23.34).", "m"),
    K("prithu-yadu", "Prithu", "pṛthu", ["Pṛthu"], "Son of Rucaka (Bhagavata 9.23.34).", "m"),
    K("jyamagha", "Jyamagha", "jyāmagha", ["Jyāmagha"], "Son of Rucaka; husband of Śaibyā; father of Vidarbha (Bhagavata 9.23.34-38).", "m"),
    K("shaibya", "Shaibya", "śaibyā", ["Śaibyā"], "Wife of Jyāmagha; mother of Vidarbha (Bhagavata 9.23.35-38).", "f", "human"),
    K("vidarbha", "Vidarbha", "vidarbha", ["Vidarbha"], "Son of Jyāmagha and Śaibyā; father of Kuśa, Kratha and Romapāda (Bhagavata 9.23.38, 9.24.1).", "m"),
    K("kusha-vidarbha", "Kusha", "kuśa", ["Kuśa"], "Son of Vidarbha (Bhagavata 9.24.1).", "m"),
    K("kratha", "Kratha", "kratha", ["Kratha"], "Son of Vidarbha; ancestor of the Kratha line leading to Sātvata (Bhagavata 9.24.1, 9.24.3).", "m"),
    K("romapada-vidarbha", "Romapada", "romapāda", ["Romapāda"], "Son of Vidarbha; father of Babhru (Bhagavata 9.24.1-2).", "m"),
    K("babhru-vidarbha", "Babhru", "babhru", ["Babhru"], "Son of Romapāda; father of Kṛti (Bhagavata 9.24.2).", "m"),
    K("kriti-vidarbha", "Kriti", "kṛti", ["Kṛti"], "Son of Babhru; father of Uśika (Bhagavata 9.24.2).", "m"),
    K("ushika", "Ushika", "uśika", ["Uśika"], "Son of Kṛti; father of Cedi (Bhagavata 9.24.2).", "m"),
    K("cedi", "Cedi", "cedi", ["Cedi"], "Son of Uśika; father of Caidya and the Cedi kings (Bhagavata 9.24.2).", "m"),
    K("caidya", "Caidya", "caidya", ["Caidya"], "Son of Cedi; king of the Cedi country (Bhagavata 9.24.2).", "m"),
    # --- Kratha line to Satvata (9.24.3-6) ---------------------------------
    K("kunti-yadu", "Kunti", "kunti", ["Kunti"], "Son of Kratha; father of Vṛṣṇi (Bhagavata 9.24.3).", "m"),
    K("vrishni-kratha", "Vrishni", "vṛṣṇi", ["Vṛṣṇi"], "Son of Kunti; father of Nirvṛti (Bhagavata 9.24.3).", "m"),
    K("nirvriti", "Nirvriti", "nirvṛti", ["Nirvṛti"], "Son of Vṛṣṇi; father of Daśārha (Bhagavata 9.24.3).", "m"),
    K("dasharha", "Dasharha", "daśārha", ["Daśārha"], "Son of Nirvṛti; father of Vyoma (Bhagavata 9.24.3).", "m"),
    K("vyoma", "Vyoma", "vyoma", ["Vyoma"], "Son of Daśārha; father of Jīmūta (Bhagavata 9.24.3).", "m"),
    K("jimuta", "Jimuta", "jīmūta", ["Jīmūta"], "Son of Vyoma; father of Vikṛti (Bhagavata 9.24.3).", "m"),
    K("vikriti", "Vikriti", "vikṛti", ["Vikṛti"], "Son of Jīmūta; father of Bhīmaratha (Bhagavata 9.24.3).", "m"),
    K("bhimaratha-yadu", "Bhimaratha", "bhīmaratha", ["Bhīmaratha"], "Son of Vikṛti; father of Navaratha (Bhagavata 9.24.3).", "m"),
    K("navaratha", "Navaratha", "navaratha", ["Navaratha"], "Son of Bhīmaratha; father of Daśaratha (Bhagavata 9.24.3).", "m"),
    K("dasharatha-yadu", "Dasharatha", "daśaratha", ["Daśaratha"], "Son of Navaratha; father of Śakuni (Bhagavata 9.24.3-5).", "m"),
    K("shakuni-yadu", "Shakuni", "śakuni", ["Śakuni"], "Son of Daśaratha; father of Karambhi (Bhagavata 9.24.5).", "m"),
    K("karambhi", "Karambhi", "karambhi", ["Karambhi"], "Son of Śakuni; father of Devarāta (Bhagavata 9.24.5).", "m"),
    K("devarata-yadu", "Devarata", "devarāta", ["Devarāta"], "Son of Karambhi; father of Devakṣatra (Bhagavata 9.24.5).", "m"),
    K("devakshatra", "Devakshatra", "devakṣatra", ["Devakṣatra"], "Son of Devarāta; father of Madhu (Bhagavata 9.24.5).", "m"),
    K("madhu-devakshatra", "Madhu", "madhu", ["Madhu"], "Son of Devakṣatra; father of Kuruvaśa (Bhagavata 9.24.5).", "m"),
    K("kuruvasha", "Kuruvasha", "kuruvaśa", ["Kuruvaśa"], "Son of Madhu; father of Anu (Bhagavata 9.24.5).", "m"),
    K("anu-yadu", "Anu", "anu", ["Anu"], "Son of Kuruvaśa; father of Puruhotra (Bhagavata 9.24.5-6).", "m"),
    K("puruhotra", "Puruhotra", "puruhotra", ["Puruhotra"], "Son of Anu; father of Āyu (Bhagavata 9.24.6).", "m"),
    K("ayu-yadu", "Ayu", "āyu", ["Āyu"], "Son of Puruhotra; father of Sātvata (Bhagavata 9.24.6).", "m"),
    K("satvata", "Satvata", "sātvata", ["Sātvata"], "Son of Āyu; father of Bhajamāna, Bhaji, Divya, Vṛṣṇi, Devāvṛdha, Andhaka and Mahābhoja (Bhagavata 9.24.6).", "m"),
    K("bhajamana", "Bhajamana", "bhajamāna", ["Bhajamāna"], "Son of Sātvata; father of Nimloci, Kiṅkaṇa, Dhṛṣṭi, Śatājit, Sahasrājit and Ayutājit (Bhagavata 9.24.6).", "m"),
    K("bhaji", "Bhaji", "bhaji", ["Bhaji"], "Son of Sātvata (Bhagavata 9.24.6).", "m"),
    K("divya", "Divya", "divya", ["Divya"], "Son of Sātvata (Bhagavata 9.24.6).", "m"),
    K("vrishni-satvata", "Vrishni", "vṛṣṇi", ["Vṛṣṇi"], "Son of Sātvata; father of Sumitra and Yudhājit (Bhagavata 9.24.6, 9.24.12).", "m"),
    K("devavridha", "Devavridha", "devāvṛdha", ["Devāvṛdha"], "Son of Sātvata; father of Babhru (Bhagavata 9.24.6, 9.24.9).", "m"),
    K("andhaka", "Andhaka", "andhaka", ["Andhaka"], "Son of Sātvata; father of Kukura, Bhajamāna, Śuci and Kambalabarhiṣa (Bhagavata 9.24.6, 9.24.19).", "m"),
    K("mahabhoja", "Mahabhoja", "mahābhoja", ["Mahābhoja"], "Son of Sātvata; ancestor of the Bhoja kings (Bhagavata 9.24.6, 9.24.10).", "m"),
    K("nimloci", "Nimloci", "nimloci", ["Nimloci"], "Son of Bhajamāna by one wife (Bhagavata 9.24.6).", "m"),
    K("kinkana", "Kinkana", "kiṅkaṇa", ["Kiṅkaṇa"], "Son of Bhajamāna by one wife (Bhagavata 9.24.6).", "m"),
    K("dhrishti-bhajamana", "Dhrishti", "dhṛṣṭi", ["Dhṛṣṭi"], "Son of Bhajamāna by one wife (Bhagavata 9.24.6).", "m"),
    K("shatajit-bhajamana", "Shatajit", "śatājit", ["Śatājit"], "Son of Bhajamāna by his other wife (Bhagavata 9.24.6).", "m"),
    K("sahasrajit-bhajamana", "Sahasrajit", "sahasrājit", ["Sahasrājit"], "Son of Bhajamāna by his other wife (Bhagavata 9.24.6).", "m"),
    K("ayutajit", "Ayutajit", "ayutājit", ["Ayutājit"], "Son of Bhajamāna by his other wife (Bhagavata 9.24.6).", "m"),
    K("babhru-satvata", "Babhru", "babhru", ["Babhru"], "Son of Devāvṛdha; praised as the best of human beings (Bhagavata 9.24.9-10).", "m"),
    # --- Vrishni (son of Satvata) line: Anamitra, Shini, Akrura (9.24.12-18) ---
    K("sumitra-vrishni", "Sumitra", "sumitra", ["Sumitra"], "Son of Vṛṣṇi (son of Sātvata) (Bhagavata 9.24.12).", "m"),
    K("yudhajit", "Yudhajit", "yudhājit", ["Yudhājit"], "Son of Vṛṣṇi; father of Śini and Anamitra (Bhagavata 9.24.12).", "m"),
    K("shini-vrishni", "Shini", "śini", ["Śini"], "Son of Yudhājit (Bhagavata 9.24.12).", "m"),
    K("anamitra", "Anamitra", "anamitra", ["Anamitra"], "Son of Yudhājit; father of Nighna, Śini and Vṛṣṇi (Bhagavata 9.24.12-14).", "m"),
    K("nighna", "Nighna", "nighna", ["Nighna"], "Son of Anamitra; father of Satrājita and Prasena (Bhagavata 9.24.12-13).", "m"),
    K("satrajit", "Satrajit", "satrājita", ["Satrājita", "Satrajit"], "Son of Nighna; father of Satyabhāmā; owner of the Syamantaka jewel (Bhagavata 9.24.13, 10.56.43-44).", "m"),
    K("prasena", "Prasena", "prasena", ["Prasena"], "Son of Nighna; brother of Satrājita (Bhagavata 9.24.13).", "m"),
    K("shini-anamitra", "Shini", "śini", ["Śini"], "Son of Anamitra; father of Satyaka (Bhagavata 9.24.13).", "m"),
    K("satyaka", "Satyaka", "satyaka", ["Satyaka", "Yuyudhāna's father"], "Son of Śini; father of Yuyudhāna (Bhagavata 9.24.13-14).", "m"),
    K("yuyudhana", "Yuyudhana", "yuyudhāna", ["Yuyudhāna", "Sātyaki"], "Son of Satyaka; Yādava hero also called Sātyaki (Bhagavata 9.24.14).", "m"),
    K("jaya-yadu", "Jaya", "jaya", ["Jaya"], "Son of Yuyudhāna; father of Kuṇi (Bhagavata 9.24.14).", "m"),
    K("kuni", "Kuni", "kuṇi", ["Kuṇi"], "Son of Jaya; father of Yugandhara (Bhagavata 9.24.14).", "m"),
    K("yugandhara", "Yugandhara", "yugandhara", ["Yugandhara"], "Son of Kuṇi (Bhagavata 9.24.14).", "m"),
    K("vrishni-anamitra", "Vrishni", "vṛṣṇi", ["Vṛṣṇi"], "Son of Anamitra; father of Śvaphalka and Citraratha (Bhagavata 9.24.14-15).", "m"),
    K("shvaphalka", "Shvaphalka", "śvaphalka", ["Śvaphalka"], "Son of Vṛṣṇi; husband of Gāndinī; father of Akrūra and twelve other sons (Bhagavata 9.24.15).", "m"),
    K("citraratha-vrishni", "Citraratha", "citraratha", ["Citraratha"], "Son of Vṛṣṇi; father of Pṛthu and Vidūratha (Bhagavata 9.24.15-16).", "m"),
    K("gandini", "Gandini", "gāndinī", ["Gāndinī"], "Wife of Śvaphalka; mother of Akrūra (Bhagavata 9.24.15).", "f", "human"),
    K("akrura", "Akrura", "akrūra", ["Akrūra"], "Son of Śvaphalka and Gāndinī; eldest of thirteen brothers; Yādava elder and devotee of Kṛṣṇa (Bhagavata 9.24.15-16).", "m"),
    K("asanga", "Asanga", "āsaṅga", ["Āsaṅga"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("saramaya", "Saramaya", "sārameya", ["Sārameya"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("mridura", "Mridura", "mṛdura", ["Mṛdura"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("mriduvit", "Mriduvit", "mṛduvit", ["Mṛduvit"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("giri", "Giri", "giri", ["Giri"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("dharmavriddha", "Dharmavriddha", "dharmavṛddha", ["Dharmavṛddha"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("sukarma", "Sukarma", "sukarmā", ["Sukarmā"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("kshetropeksha", "Kshetropeksha", "kṣetropekṣa", ["Kṣetropekṣa"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("arimardana", "Arimardana", "arimardana", ["Arimardana"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("shatrughna-akrura", "Shatrughna", "śatrughna", ["Śatrughna"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("gandhamada", "Gandhamada", "gandhamāda", ["Gandhamāda"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("pratibahu-akrura", "Pratibahu", "pratibāhu", ["Pratibāhu"], "Son of Śvaphalka (Bhagavata 9.24.16).", "m"),
    K("sucara", "Sucara", "sucārā", ["Sucārā"], "Sister of Akrūra and daughter of Śvaphalka (Bhagavata 9.24.16).", "f", "human"),
    K("devavan-akrura", "Devavan", "devavān", ["Devavān"], "Son of Akrūra (Bhagavata 9.24.16).", "m"),
    K("upadeva-akrura", "Upadeva", "upadeva", ["Upadeva"], "Son of Akrūra (Bhagavata 9.24.16).", "m"),
    K("prithu-vrishni", "Prithu", "pṛthu", ["Pṛthu"], "Son of Citraratha (Bhagavata 9.24.16).", "m"),
    K("viduratha-vrishni", "Viduratha", "vidūratha", ["Vidūratha"], "Son of Citraratha; father of Śūra (Bhagavata 9.24.16, 9.24.26).", "m"),
    # --- Andhaka line: Kukura -> ... -> Ahuka -> Devaka / Ugrasena (9.24.19-25) ---
    K("kukura", "Kukura", "kukura", ["Kukura"], "Son of Andhaka; father of Vahni (Bhagavata 9.24.19).", "m"),
    K("bhajamana-andhaka", "Bhajamana", "bhajamāna", ["Bhajamāna"], "Son of Andhaka (Bhagavata 9.24.19).", "m"),
    K("shuci-andhaka", "Shuci", "śuci", ["Śuci"], "Son of Andhaka (Bhagavata 9.24.19).", "m"),
    K("kambalabarhisha", "Kambalabarhisha", "kambalabarhiṣa", ["Kambalabarhiṣa"], "Son of Andhaka (Bhagavata 9.24.19).", "m"),
    K("vahni-andhaka", "Vahni", "vahni", ["Vahni"], "Son of Kukura; father of Vilomā (Bhagavata 9.24.19).", "m"),
    K("viloma", "Viloma", "vilomā", ["Vilomā"], "Son of Vahni; father of Kapotaromā (Bhagavata 9.24.19-20).", "m"),
    K("kapotaroma", "Kapotaroma", "kapotaromā", ["Kapotaromā"], "Son of Vilomā; father of Anu (Bhagavata 9.24.20).", "m"),
    K("anu-andhaka", "Anu", "anu", ["Anu"], "Son of Kapotaromā; friend of Tumburu; father of Andhaka (Bhagavata 9.24.20).", "m"),
    K("andhaka2", "Andhaka", "andhaka", ["Andhaka"], "Son of Anu; father of Dundubhi (Bhagavata 9.24.20).", "m"),
    K("dundubhi", "Dundubhi", "dundubhi", ["Dundubhi"], "Son of Andhaka; father of Avidyota (Bhagavata 9.24.20).", "m"),
    K("avidyota", "Avidyota", "avidyota", ["Avidyota"], "Son of Dundubhi; father of Punarvasu (Bhagavata 9.24.20).", "m"),
    K("punarvasu", "Punarvasu", "punarvasu", ["Punarvasu"], "Son of Avidyota; father of Āhuka and Āhukī (Bhagavata 9.24.20-21).", "m"),
    K("ahuka", "Ahuka", "āhuka", ["Āhuka"], "Son of Punarvasu; father of Devaka and Ugrasena (Bhagavata 9.24.21).", "m"),
    K("ahuki", "Ahuki", "āhukī", ["Āhukī"], "Daughter of Punarvasu; sister of Āhuka (Bhagavata 9.24.21).", "f", "human"),
    K("devaka", "Devaka", "devaka", ["Devaka"], "Son of Āhuka; father of Devavān, Upadeva, Sudeva, Devavardhana and seven daughters including Devakī (Bhagavata 9.24.21).", "m"),
    K("ugrasena", "Ugrasena", "ugrasena", ["Ugrasena"], "Son of Āhuka; king of Mathurā; father of Kaṁsa and nine other sons and five daughters (Bhagavata 9.24.21, 9.24.24-25).", "m"),
    K("devavan-devaka", "Devavan", "devavān", ["Devavān"], "Son of Devaka (Bhagavata 9.24.21).", "m"),
    K("upadeva-devaka", "Upadeva", "upadeva", ["Upadeva"], "Son of Devaka (Bhagavata 9.24.21).", "m"),
    K("sudeva-devaka", "Sudeva", "sudeva", ["Sudeva"], "Son of Devaka (Bhagavata 9.24.21).", "m"),
    K("devavardhana", "Devavardhana", "devavardhana", ["Devavardhana"], "Son of Devaka (Bhagavata 9.24.21).", "m"),
    K("shantideva", "Shantideva", "śāntidevā", ["Śāntidevā"], "Daughter of Devaka; wife of Vasudeva; mother of Praśama and Prasita (Bhagavata 9.24.21, 9.24.50).", "f", "human"),
    K("upadeva-devaki", "Upadeva", "upadevā", ["Upadevā"], "Daughter of Devaka; wife of Vasudeva; mother of Rājanya, Kalpa and Varṣa (Bhagavata 9.24.21, 9.24.51).", "f", "human"),
    K("shrideva", "Shrideva", "śrīdevā", ["Śrīdevā"], "Daughter of Devaka; wife of Vasudeva; mother of Vasu, Haṃsa and Suvaṁśa (Bhagavata 9.24.21, 9.24.51).", "f", "human"),
    K("devarakshita", "Devarakshita", "devarakṣitā", ["Devarakṣitā"], "Daughter of Devaka; wife of Vasudeva; mother of nine sons headed by Gadā (Bhagavata 9.24.21, 9.24.52).", "f", "human"),
    K("sahadeva-devaki", "Sahadeva", "sahadevā", ["Sahadevā"], "Daughter of Devaka; wife of Vasudeva; mother of eight sons headed by Śruta and Pravara (Bhagavata 9.24.21, 9.24.52-53).", "f", "human"),
    K("devaki", "Devaki", "devakī", ["Devakī"], "Daughter of Devaka; chief wife of Vasudeva; mother of Kṛṣṇa, Balarāma, Subhadrā and six other sons (Bhagavata 9.24.21, 9.24.45, 9.24.53-55).", "f", "human"),
    K("dhritadeva", "Dhritadeva", "dhṛtadevā", ["Dhṛtadevā"], "Eldest daughter of Devaka; wife of Vasudeva; mother of Vipṛṣṭha (Bhagavata 9.24.21, 9.24.50).", "f", "human"),
    K("kamsa", "Kamsa", "kaṃsa", ["Kaṃsa"], "Son of Ugrasena; tyrant king of Mathurā; killed by Kṛṣṇa (Bhagavata 9.24.24).", "m", "asura"),
    K("sunama", "Sunama", "sunāmā", ["Sunāmā"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("nyagrodha", "Nyagrodha", "nyagrodha", ["Nyagrodha"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("kanka-ugrasena", "Kanka", "kaṅka", ["Kaṅka"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("shanku-ugrasena", "Shanku", "śaṅku", ["Śaṅku"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("suhu", "Suhu", "suhū", ["Suhū"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("rashtrapala", "Rashtrapala", "rāṣṭrapāla", ["Rāṣṭrapāla"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("dhrishti-ugrasena", "Dhrishti", "dhṛṣṭi", ["Dhṛṣṭi"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("tushtiman", "Tushtiman", "tuṣṭimān", ["Tuṣṭimān"], "Son of Ugrasena (Bhagavata 9.24.24).", "m"),
    K("kamsa-daughter", "Kamsa (daughter of Ugrasena)", "kaṃsā", ["Kaṃsā"], "Daughter of Ugrasena; wife of Vasudeva's brother Devabhāga; mother of Citraketu and Bṛhadbala (Bhagavata 9.24.25, 9.24.40).", "f", "human"),
    K("kamsavati", "Kamsavati", "kaṃsavatī", ["Kaṃsavatī"], "Daughter of Ugrasena; wife of Devaśravā; mother of Suvīra and Iṣumān (Bhagavata 9.24.25, 9.24.41).", "f", "human"),
    K("kanka-daughter", "Kanka (daughter of Ugrasena)", "kaṅkā", ["Kaṅkā"], "Daughter of Ugrasena; wife of Kaṅka; mother of Baka, Satyajit and Purujit (Bhagavata 9.24.25, 9.24.41).", "f", "human"),
    K("shurabhu", "Shurabhu", "śūrabhū", ["Śūrabhū"], "Daughter of Ugrasena; wife of Śyāmaka; mother of Harikeśa and Hiraṇyākṣa (Bhagavata 9.24.25, 9.24.42).", "f", "human"),
    K("rashtrapalika", "Rashtrapalika", "rāṣṭrapālikā", ["Rāṣṭrapālikā"], "Daughter of Ugrasena; wife of Sṛñjaya; mother of Vṛṣa and Durmarṣaṇa (Bhagavata 9.24.25, 9.24.42).", "f", "human"),
    # --- Hrdika line and Shura's family (9.24.26-44) -----------------------
    K("shura-vrishni", "Shura", "śūra", ["Śūra"], "Son of Vidūratha; father of Bhajamāna (Bhagavata 9.24.26).", "m"),
    K("bhajamana-shura", "Bhajamana", "bhajamāna", ["Bhajamāna"], "Son of Śūra; father of Śini (Bhagavata 9.24.26).", "m"),
    K("shini-shura", "Shini", "śini", ["Śini"], "Son of Bhajamāna; father of Bhoja (Bhagavata 9.24.26).", "m"),
    K("bhoja", "Bhoja", "bhoja", ["Bhoja"], "Son of Śini; father of Hṛdika (Bhagavata 9.24.26).", "m"),
    K("hrdika", "Hrdika", "hṛdika", ["Hṛdika"], "Son of Bhoja; father of Devamīḍha, Śatadhanu and Kṛtavarmā (Bhagavata 9.24.26-27).", "m"),
    K("devamidha", "Devamidha", "devamīḍha", ["Devamīḍha"], "Son of Hṛdika; father of Śūra (Bhagavata 9.24.27).", "m"),
    K("shatadhanu", "Shatadhanu", "śatadhanu", ["Śatadhanu"], "Son of Hṛdika (Bhagavata 9.24.27).", "m"),
    K("kritavarma", "Kritavarma", "kṛtavarmā", ["Kṛtavarmā"], "Son of Hṛdika; Yādava general; father of a son who married Kṛṣṇa's daughter Cārumatī (Bhagavata 9.24.27, 10.61.24).", "m"),
    K("vasudeva", "Vasudeva", "vasudeva", ["Vasudeva", "Vāsudeva", "Ānakadundubhi"], "Son of Śūra and Māriṣā; husband of Devakī, Rohiṇī and others; father of Kṛṣṇa, Balarāma and Subhadrā (Bhagavata 9.24.28, 9.24.45-55).", "m"),
    K("devabhaga", "Devabhaga", "devabhāga", ["Devabhāga"], "Son of Śūra; husband of Kaṃsā; father of Citraketu and Bṛhadbala (Bhagavata 9.24.28, 9.24.40).", "m"),
    K("devashrava", "Devashrava", "devaśravā", ["Devaśravā"], "Son of Śūra; husband of Kaṃsavatī; father of Suvīra and Iṣumān (Bhagavata 9.24.28, 9.24.41).", "m"),
    K("anaka", "Anaka", "ānaka", ["Ānaka"], "Son of Śūra; husband of Karṇikā; father of Ṛtadhāmā and Jaya (Bhagavata 9.24.28, 9.24.44).", "m"),
    K("srinjaya-shura", "Srinjaya", "sṛñjaya", ["Sṛñjaya"], "Son of Śūra; husband of Rāṣṭrapālikā; father of Vṛṣa and Durmarṣaṇa (Bhagavata 9.24.28, 9.24.42).", "m"),
    K("shyamaka", "Shyamaka", "śyāmaka", ["Śyāmaka"], "Son of Śūra; husband of Śūrabhū; father of Harikeśa and Hiraṇyākṣa (Bhagavata 9.24.28, 9.24.42).", "m"),
    K("kanka-shura", "Kanka", "kaṅka", ["Kaṅka"], "Son of Śūra; husband of Kaṅkā; father of Baka, Satyajit and Purujit (Bhagavata 9.24.28, 9.24.41).", "m"),
    K("shamika", "Shamika", "śamīka", ["Śamīka"], "Son of Śūra; husband of Sudāmanī; father of Sumitra and Arjunapāla (Bhagavata 9.24.28, 9.24.44).", "m"),
    K("vatsaka", "Vatsaka", "vatsaka", ["Vatsaka"], "Son of Śūra; husband of Miśrakeśī; father of Vṛka (Bhagavata 9.24.28, 9.24.43).", "m"),
    K("vrika-shura", "Vrika", "vṛka", ["Vṛka"], "Son of Śūra (Bhagavata 9.24.28).", "m"),
    K("shrutadeva", "Shrutadeva", "śrutadevā", ["Śrutadevā"], "Daughter of Śūra; wife of Vṛddhaśarmā; mother of Dantavakra (Bhagavata 9.24.28, 9.24.37).", "f", "human"),
    K("shrutakirti-shura", "Shrutakirti", "śrutakīrti", ["Śrutakīrti"], "Daughter of Śūra; wife of Dhṛṣṭaketu of Kekaya; mother of Santardana and four other sons (Bhagavata 9.24.28, 9.24.38).", "f", "human"),
    K("shrutashrava", "Shrutashrava", "śrutaśravā", ["Śrutaśravā"], "Daughter of Śūra; wife of Damaghoṣa; mother of Śiśupāla (Bhagavata 9.24.28, 9.24.39-40).", "f", "human"),
    K("rajadhidevi", "Rajadhidevi", "rājādhidevī", ["Rājādhidevī"], "Daughter of Śūra; wife of Jayasena; mother of Vinda, Anuvinda and Mitravindā (Bhagavata 9.24.28, 9.24.39, 10.58.31).", "f", "human"),
    K("vriddhasharman", "Vriddhasharman", "vṛddhaśarmā", ["Vṛddhaśarmā"], "King of Karūṣa; husband of Śrutadevā; father of Dantavakra (Bhagavata 9.24.37).", "m"),
    K("dantavakra", "Dantavakra", "dantavakra", ["Dantavakra"], "Son of Vṛddhaśarmā and Śrutadevā; king of Karūṣa; killed by Kṛṣṇa (Bhagavata 9.24.37).", "m", "asura"),
    K("dhrishtaketu-kekaya", "Dhrishtaketu", "dhṛṣṭaketu", ["Dhṛṣṭaketu"], "King of Kekaya; husband of Śrutakīrti; father of Santardana (Bhagavata 9.24.38).", "m"),
    K("santardana", "Santardana", "santardana", ["Santardana"], "Son of Dhṛṣṭaketu and Śrutakīrti; eldest of five brothers (Bhagavata 9.24.38, 10.58.56).", "m"),
    K("jayasena-avanti", "Jayasena", "jayasena", ["Jayasena"], "King of Avantī; husband of Rājādhidevī; father of Vinda and Anuvinda (Bhagavata 9.24.39).", "m"),
    K("vinda", "Vinda", "vinda", ["Vinda"], "Son of Jayasena and Rājādhidevī; king of Avantī (Bhagavata 9.24.39).", "m"),
    K("anuvinda", "Anuvinda", "anuvinda", ["Anuvinda"], "Son of Jayasena and Rājādhidevī; king of Avantī (Bhagavata 9.24.39).", "m"),
    K("damaghosha", "Damaghosha", "damaghoṣa", ["Damaghoṣa"], "King of Cedi; husband of Śrutaśravā; father of Śiśupāla (Bhagavata 9.24.39-40).", "m"),
    K("shishupala", "Shishupala", "śiśupāla", ["Śiśupāla"], "Son of Damaghoṣa and Śrutaśravā; king of Cedi; killed by Kṛṣṇa (Bhagavata 9.24.40).", "m", "asura"),
    K("citraketu-yadu", "Citraketu", "citraketu", ["Citraketu"], "Son of Devabhāga and Kaṃsā (Bhagavata 9.24.40).", "m"),
    K("brihadbala-yadu", "Brihadbala", "bṛhadbala", ["Bṛhadbala"], "Son of Devabhāga and Kaṃsā (Bhagavata 9.24.40).", "m"),
    K("suvira-yadu", "Suvira", "suvīra", ["Suvīra"], "Son of Devaśravā and Kaṃsavatī (Bhagavata 9.24.41).", "m"),
    K("ishuman", "Ishuman", "iṣumān", ["Iṣumān"], "Son of Devaśravā and Kaṃsavatī (Bhagavata 9.24.41).", "m"),
    K("baka", "Baka", "baka", ["Baka"], "Son of Kaṅka and Kaṅkā (Bhagavata 9.24.41).", "m"),
    K("satyajit-yadu", "Satyajit", "satyajit", ["Satyajit"], "Son of Kaṅka and Kaṅkā (Bhagavata 9.24.41).", "m"),
    K("purujit-yadu2", "Purujit", "purujit", ["Purujit"], "Son of Kaṅka and Kaṅkā (Bhagavata 9.24.41).", "m"),
    K("vrisha-shura", "Vrisha", "vṛṣa", ["Vṛṣa"], "Son of Sṛñjaya and Rāṣṭrapālikā (Bhagavata 9.24.42).", "m"),
    K("durmarshana", "Durmarshana", "durmarṣaṇa", ["Durmarṣaṇa"], "Son of Sṛñjaya and Rāṣṭrapālikā (Bhagavata 9.24.42).", "m"),
    K("harikesha", "Harikesha", "harikeśa", ["Harikeśa"], "Son of Śyāmaka and Śūrabhū (Bhagavata 9.24.42).", "m"),
    K("hiranyaksha-yadu", "Hiranyaksha", "hiraṇyākṣa", ["Hiraṇyākṣa"], "Son of Śyāmaka and Śūrabhū (Bhagavata 9.24.42).", "m"),
    K("mishrakeshi", "Mishrakeshi", "miśrakeśī", ["Miśrakeśī"], "Apsaras wife of Vatsaka; mother of Vṛka (Bhagavata 9.24.43).", "f", "apsara"),
    K("vrika-vatsaka", "Vrika", "vṛka", ["Vṛka"], "Son of Vatsaka and Miśrakeśī; husband of Durvākṣī; father of Takṣa, Puṣkara and Śāla (Bhagavata 9.24.43).", "m"),
    K("durvakshi", "Durvakshi", "durvākṣī", ["Durvākṣī"], "Wife of Vṛka; mother of Takṣa, Puṣkara and Śāla (Bhagavata 9.24.43).", "f", "human"),
    K("taksha-yadu", "Taksha", "takṣa", ["Takṣa"], "Son of Vṛka and Durvākṣī (Bhagavata 9.24.43).", "m"),
    K("pushkara-yadu", "Pushkara", "puṣkara", ["Puṣkara"], "Son of Vṛka and Durvākṣī (Bhagavata 9.24.43).", "m"),
    K("shala-yadu", "Shala", "śāla", ["Śāla"], "Son of Vṛka and Durvākṣī (Bhagavata 9.24.43).", "m"),
    K("sudamani", "Sudamani", "sudāmanī", ["Sudāmanī"], "Wife of Śamīka; mother of Sumitra and Arjunapāla (Bhagavata 9.24.44).", "f", "human"),
    K("sumitra-yadu", "Sumitra", "sumitra", ["Sumitra"], "Son of Śamīka and Sudāmanī (Bhagavata 9.24.44).", "m"),
    K("arjunapala", "Arjunapala", "arjunapāla", ["Arjunapāla"], "Son of Śamīka and Sudāmanī (Bhagavata 9.24.44).", "m"),
    K("karnika", "Karnika", "karṇikā", ["Karṇikā"], "Wife of Ānaka; mother of Ṛtadhāmā and Jaya (Bhagavata 9.24.44).", "f", "human"),
    K("ritadhama", "Ritadhama", "ṛtadhāmā", ["Ṛtadhāmā"], "Son of Ānaka and Karṇikā (Bhagavata 9.24.44).", "m"),
    K("jaya-anaka", "Jaya", "jaya", ["Jaya"], "Son of Ānaka and Karṇikā (Bhagavata 9.24.44).", "m"),
    # --- Vasudeva's wives and sons (9.24.45-55) ----------------------------
    K("pauravi-vasudeva", "Pauravi", "pauravī", ["Pauravī"], "Wife of Vasudeva; mother of twelve sons including Bhūta, Subhadra, Bhadrabāhu, Durmada and Bhadra (Bhagavata 9.24.45, 9.24.47).", "f", "human"),
    K("rohini", "Rohini", "rohiṇī", ["Rohiṇī"], "Wife of Vasudeva; mother of Balarāma, Gada, Sāraṇa and other sons (Bhagavata 9.24.45-46).", "f", "human"),
    K("bhadra-vasudeva", "Bhadra", "bhadrā", ["Bhadrā", "Kauśalyā"], "Wife of Vasudeva; mother of Keśī (Bhagavata 9.24.45, 9.24.47).", "f", "human"),
    K("madira", "Madira", "madirā", ["Madirā"], "Wife of Vasudeva; mother of Nanda, Upananda, Kṛtaka and Śūra (Bhagavata 9.24.45, 9.24.47).", "f", "human"),
    K("rocana", "Rocana", "rocanā", ["Rocanā"], "Wife of Vasudeva; mother of Hasta and Hemāṅgada (Bhagavata 9.24.45, 9.24.49).", "f", "human"),
    K("ila-vasudeva", "Ila", "ilā", ["Ilā"], "Wife of Vasudeva; mother of Uruvalka and other sons (Bhagavata 9.24.45, 9.24.49).", "f", "human"),
    K("gada-rohini", "Gada", "gada", ["Gada"], "Son of Vasudeva and Rohiṇī; brother of Kṛṣṇa (Bhagavata 9.24.46).", "m"),
    K("sarana", "Sarana", "sāraṇa", ["Sāraṇa"], "Son of Vasudeva and Rohiṇī; brother of Kṛṣṇa (Bhagavata 9.24.46).", "m"),
    K("durmada-rohini", "Durmada", "durmada", ["Durmada"], "Son of Vasudeva and Rohiṇī (Bhagavata 9.24.46).", "m"),
    K("vipula", "Vipula", "vipula", ["Vipula"], "Son of Vasudeva and Rohiṇī (Bhagavata 9.24.46).", "m"),
    K("dhruva-rohini", "Dhruva", "dhruva", ["Dhruva"], "Son of Vasudeva and Rohiṇī (Bhagavata 9.24.46).", "m"),
    K("krita-rohini", "Krita", "kṛta", ["Kṛta"], "Son of Vasudeva and Rohiṇī (Bhagavata 9.24.46).", "m"),
    K("bhuta", "Bhuta", "bhūta", ["Bhūta"], "Son of Vasudeva and Pauravī (Bhagavata 9.24.47).", "m"),
    K("subhadra-vasudeva", "Subhadra", "subhadra", ["Subhadra"], "Son of Vasudeva and Pauravī (not to be confused with Kṛṣṇa's sister Subhadrā) (Bhagavata 9.24.47).", "m"),
    K("bhadrabahu", "Bhadrabahu", "bhadrabāhu", ["Bhadrabāhu"], "Son of Vasudeva and Pauravī (Bhagavata 9.24.47).", "m"),
    K("durmada-pauravi", "Durmada", "durmada", ["Durmada"], "Son of Vasudeva and Pauravī (Bhagavata 9.24.47).", "m"),
    K("bhadra-pauravi", "Bhadra", "bhadra", ["Bhadra"], "Son of Vasudeva and Pauravī (Bhagavata 9.24.47).", "m"),
    K("nanda", "Nanda", "nanda", ["Nanda"], "Son of Vasudeva and Madirā (Bhagavata 9.24.47).", "m"),
    K("upananda", "Upananda", "upananda", ["Upananda"], "Son of Vasudeva and Madirā (Bhagavata 9.24.47).", "m"),
    K("kritaka", "Kritaka", "kṛtaka", ["Kṛtaka"], "Son of Vasudeva and Madirā (Bhagavata 9.24.47).", "m"),
    K("shura-madira", "Shura", "śūra", ["Śūra"], "Son of Vasudeva and Madirā (Bhagavata 9.24.47).", "m"),
    K("keshi", "Keshi", "keśī", ["Keśī"], "Son of Vasudeva and Bhadrā (Bhagavata 9.24.47).", "m"),
    K("hasta", "Hasta", "hasta", ["Hasta"], "Son of Vasudeva and Rocanā (Bhagavata 9.24.49).", "m"),
    K("hemangada", "Hemangada", "hemāṅgada", ["Hemāṅgada"], "Son of Vasudeva and Rocanā (Bhagavata 9.24.49).", "m"),
    K("uruvalka", "Uruvalka", "uruvalka", ["Uruvalka"], "Son of Vasudeva and Ilā (Bhagavata 9.24.49).", "m"),
    K("viprishtha", "Viprishtha", "vipṛṣṭha", ["Vipṛṣṭha"], "Son of Vasudeva and Dhṛtadevā (Bhagavata 9.24.50).", "m"),
    K("prashama", "Prashama", "praśama", ["Praśama"], "Son of Vasudeva and Śāntidevā (Bhagavata 9.24.50).", "m"),
    K("prasita", "Prasita", "prasita", ["Prasita"], "Son of Vasudeva and Śāntidevā (Bhagavata 9.24.50).", "m"),
    K("rajanya", "Rajanya", "rājanya", ["Rājanya"], "Son of Vasudeva and Upadevā (Bhagavata 9.24.51).", "m"),
    K("kalpa", "Kalpa", "kalpa", ["Kalpa"], "Son of Vasudeva and Upadevā (Bhagavata 9.24.51).", "m"),
    K("varsha", "Varsha", "varṣa", ["Varṣa"], "Son of Vasudeva and Upadevā (Bhagavata 9.24.51).", "m"),
    K("vasu-shrideva", "Vasu", "vasu", ["Vasu"], "Son of Vasudeva and Śrīdevā (Bhagavata 9.24.51).", "m"),
    K("hamsa", "Hamsa", "haṃsa", ["Haṃsa"], "Son of Vasudeva and Śrīdevā (Bhagavata 9.24.51).", "m"),
    K("suvamsha", "Suvamsha", "suvaṃśa", ["Suvaṃśa"], "Son of Vasudeva and Śrīdevā (Bhagavata 9.24.51).", "m"),
    K("gada-devarakshita", "Gada", "gadā", ["Gadā"], "Son of Vasudeva and Devarakṣitā; eldest of nine sons (Bhagavata 9.24.52).", "m"),
    K("shruta-vasudeva", "Shruta", "śruta", ["Śruta"], "Son of Vasudeva and Sahadevā; eldest of eight sons (Bhagavata 9.24.52-53).", "m"),
    K("pravara", "Pravara", "pravara", ["Pravara"], "Son of Vasudeva and Sahadevā (Bhagavata 9.24.52-53).", "m"),
    K("kirtiman", "Kirtiman", "kīrtimān", ["Kīrtimān"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("sushena-devaki", "Sushena", "suṣeṇa", ["Suṣeṇa"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("bhadrasena", "Bhadrasena", "bhadrasena", ["Bhadrasena"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("riju", "Riju", "ṛju", ["Ṛju"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("sammardana", "Sammardana", "sammardana", ["Sammardana"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("bhadra-devaki", "Bhadra", "bhadra", ["Bhadra"], "Son of Vasudeva and Devakī (Bhagavata 9.24.53).", "m"),
    K("krishna", "Krishna", "kṛṣṇa", ["Kṛṣṇa", "Vāsudeva", "Govinda", "Gopāla", "Mādhava", "Keśava", "Janārdana", "Hari", "Mukunda", "Dvārakādhīśa", "Acyuta"],
      "Eighth son of Vasudeva and Devakī; Supreme Personality of Godhead; central figure of the Mahābhārata and Bhāgavata; husband of Rukmiṇī, Satyabhāmā, Jāmbavatī and others; father of Pradyumna, Sāmba and many sons.", "m", "avatar"),
    # --- Krishna's wives and their families (10.52-10.61) ------------------
    K("bhishmaka", "Bhishmaka", "bhīṣmaka", ["Bhīṣmaka"], "King of Vidarbha; father of Rukmiṇī and five sons (Bhagavata 10.52.21-22).", "m"),
    K("rukmi", "Rukmi", "rukmi", ["Rukmi"], "Son of Bhīṣmaka; brother of Rukmiṇī; father of Rukmavatī (Bhagavata 10.52.22, 10.61.18).", "m"),
    K("rukmaratha", "Rukmaratha", "rukmaratha", ["Rukmaratha"], "Son of Bhīṣmaka (Bhagavata 10.52.22).", "m"),
    K("rukmabahu", "Rukmabahu", "rukmabāhu", ["Rukmabāhu"], "Son of Bhīṣmaka (Bhagavata 10.52.22).", "m"),
    K("rukmakesha", "Rukmakesha", "rukmaśeṣa", ["Rukmaśeṣa", "Rukmakeśa"], "Son of Bhīṣmaka (Bhagavata 10.52.22).", "m"),
    K("rukmamali", "Rukmamali", "rukmamālī", ["Rukmamālī"], "Son of Bhīṣmaka (Bhagavata 10.52.22).", "m"),
    K("rukmini", "Rukmini", "rukmiṇī", ["Rukmiṇī"], "Daughter of Bhīṣmaka; chief queen of Kṛṣṇa; mother of Pradyumna and nine other sons and of Cārumatī (Bhagavata 10.52.21-22, 10.54.60, 10.61.8-9).", "f", "human"),
    K("jambavan", "Jambavan", "jāmbavān", ["Jāmbavān"], "King of the bears (ṛkṣas); father of Jāmbavatī (Bhagavata 10.56.32).", "m", "other"),
    K("jambavati", "Jambavati", "jāmbavatī", ["Jāmbavatī"], "Daughter of Jāmbavān; queen of Kṛṣṇa; mother of Sāmba and nine other sons (Bhagavata 10.56.32, 10.61.11-12).", "f", "human"),
    K("satyabhama", "Satyabhama", "satyabhāmā", ["Satyabhāmā"], "Daughter of Satrājita; queen of Kṛṣṇa; mother of Bhānu and nine other sons (Bhagavata 10.56.43-44, 10.61.10-11).", "f", "human"),
    K("kalindi", "Kalindi", "kālindī", ["Kālindī"], "Daughter of Savitā (the sun-god); river Yamunā personified; queen of Kṛṣṇa; mother of Śruta and nine other sons (Bhagavata 10.58.20-29, 10.61.14).", "f", "human"),
    K("mitravinda", "Mitravinda", "mitravindā", ["Mitravindā"], "Daughter of Rājādhidevī; queen of Kṛṣṇa; mother of Vṛka and nine other sons (Bhagavata 10.58.31, 10.61.16).", "f", "human"),
    K("nagnajit", "Nagnajit", "nagnajit", ["Nagnajit"], "King of Kosala; father of Satyā (Nāgnajitī) (Bhagavata 10.58.32).", "m"),
    K("satya-nagnajiti", "Satya (Nagnajiti)", "satyā", ["Satyā", "Nāgnajitī", "Nagnajiti"], "Daughter of Nagnajit of Kosala; queen of Kṛṣṇa; mother of Vīra and nine other sons (Bhagavata 10.58.32-47, 10.61.13).", "f", "human"),
    K("bhadra-krishna", "Bhadra", "bhadrā", ["Bhadrā"], "Daughter of Śrutakīrti (Kṛṣṇa's paternal aunt); queen of Kṛṣṇa; mother of Saṅgrāmajit and nine other sons (Bhagavata 10.58.56, 10.61.17).", "f", "human"),
    K("madra-king", "King of Madra", "madrādhipati", ["Madrādhipati"], "King of Madra; father of Lakṣmaṇā (Bhagavata 10.58.57).", "m"),
    K("lakshmana-madra", "Lakshmana", "lakṣmaṇā", ["Lakṣmaṇā", "Madrā"], "Daughter of the king of Madra; queen of Kṛṣṇa; mother of Praghoṣa and nine other sons (Bhagavata 10.58.57, 10.61.15).", "f", "human"),
    # --- Pradyumna, Aniruddha, Vajra and descendants (10.61, 10.90) --------
    K("pradyumna", "Pradyumna", "pradyumna", ["Pradyumna", "Pradyamna"], "Son of Kṛṣṇa and Rukmiṇī; husband of Rukmavatī; father of Aniruddha (Bhagavata 10.61.8-9, 10.61.18).", "m"),
    K("rukmavati", "Rukmavati", "rukmavatī", ["Rukmavatī"], "Daughter of Rukmi; wife of Pradyumna; mother of Aniruddha (Bhagavata 10.61.18).", "f", "human"),
    K("aniruddha", "Aniruddha", "aniruddha", ["Aniruddha"], "Son of Pradyumna and Rukmavatī; husband of Rocanā; father of Vajra (Bhagavata 10.61.18, 10.61.25, 10.90.36-37).", "m"),
    K("rocana-rukmi", "Rocana", "rocanā", ["Rocanā"], "Granddaughter of Rukmi; wife of Aniruddha; mother of Vajra (Bhagavata 10.61.25, 10.90.36-37).", "f", "human"),
    K("vajra", "Vajra", "vajra", ["Vajra"], "Son of Aniruddha and Rocanā; survived the Yādava destruction; installed at Mathurā by Arjuna (Bhagavata 10.90.37, 1.15.39).", "m"),
    K("pratibahu-vajra", "Pratibahu", "pratibāhu", ["Pratibāhu"], "Son of Vajra (Bhagavata 10.90.38).", "m"),
    K("subahu-vajra", "Subahu", "subāhu", ["Subāhu"], "Son of Pratibāhu (Bhagavata 10.90.38).", "m"),
    K("shantasena", "Shantasena", "śāntasena", ["Śāntasena"], "Son of Subāhu (Bhagavata 10.90.38).", "m"),
    K("shatasena", "Shatasena", "śatasena", ["Śatasena", "Chatasena"], "Son of Śāntasena (Bhagavata 10.90.38).", "m"),
    K("charumati", "Charumati", "cārumatī", ["Cārumatī"], "Daughter of Kṛṣṇa and Rukmiṇī; married the son of Kṛtavarmā (Bhagavata 10.61.24).", "f", "human"),
    K("kritavarma-son", "Kritavarma's son", "kṛtavarma-suta", ["Kṛtavarmā's son", "Kṛtavarma-suta"], "Son of Kṛtavarmā; husband of Cārumatī (Bhagavata 10.61.24).", "m"),
]

KRISHNA_SONS = [
    ("rukmini", "10.61.8-9", [
        ("krishna-carudesna", "Charudeshna", "cārudeṣṇa"),
        ("krishna-sudesna", "Sudeshna", "sudeṣṇa"),
        ("krishna-carudeha", "Charudeha", "cārudeha"),
        ("krishna-sucaru", "Sucharu", "sucāru"),
        ("krishna-carugupta", "Charugupta", "cārugupta"),
        ("krishna-bhadracaru", "Bhadracharu", "bhadracāru"),
        ("krishna-carucandra", "Charuchandra", "cārucandra"),
        ("krishna-vicaru", "Vicharu", "vicāru"),
        ("krishna-caru", "Charu", "cāru"),
    ]),
    ("satyabhama", "10.61.10-11", [
        ("krishna-bhanu", "Bhanu", "bhānu"),
        ("krishna-subhanu", "Subhanu", "subhānu"),
        ("krishna-svarbhanu", "Svarbhanu", "svarbhānu"),
        ("krishna-prabhanu", "Prabhanu", "prabhānu"),
        ("krishna-bhanuman", "Bhanumat", "bhānumān"),
        ("krishna-candrabhanu", "Chandrabhanu", "candrabhānu"),
        ("krishna-brhadbhanu", "Brihadbhanu", "bṛhadbhānu"),
        ("krishna-atibhanu", "Atibhanu", "atibhānu"),
        ("krishna-sribhanu", "Shribhanu", "śrībhānu"),
        ("krishna-pratibhanu", "Pratibhanu", "pratibhānu"),
    ]),
    ("jambavati", "10.61.11-12", [
        ("samba", "Samba", "sāmba"),
        ("krishna-sumitra", "Sumitra", "sumitra"),
        ("krishna-purujit", "Purujit", "purujit"),
        ("krishna-satajit", "Shatajit", "śatajit"),
        ("krishna-sahasrajit", "Sahasrajit", "sahasrajit"),
        ("krishna-vijaya", "Vijaya", "vijaya"),
        ("krishna-citraketu", "Chitraketu", "citraketu"),
        ("krishna-vasuman", "Vasumat", "vasumān"),
        ("krishna-dravida", "Dravida", "draviḍa"),
        ("krishna-kratu", "Kratu", "kratu"),
    ]),
    ("satya-nagnajiti", "10.61.13", [
        ("krishna-vira", "Vira", "vīra"),
        ("krishna-candra", "Chandra", "candra"),
        ("krishna-asvasena", "Ashvasena", "aśvasena"),
        ("krishna-citragu", "Chitragu", "citragu"),
        ("krishna-vegavan", "Vegavat", "vegavān"),
        ("krishna-vrsa", "Vrisha", "vṛṣa"),
        ("krishna-ama", "Ama", "āma"),
        ("krishna-sanku", "Shanku", "śaṅku"),
        ("krishna-vasu", "Vasu", "vasu"),
        ("krishna-sriman-kunti", "Shriman Kunti", "śrīmān kunti"),
    ]),
    ("kalindi", "10.61.14", [
        ("krishna-sruta", "Shruta", "śruta"),
        ("krishna-kavi", "Kavi", "kavi"),
        ("krishna-vrsa-kalindi", "Vrisha", "vṛṣa"),
        ("krishna-vira-kalindi", "Vira", "vīra"),
        ("krishna-subahu", "Subahu", "subāhu"),
        ("krishna-bhadra", "Bhadra", "bhadra"),
        ("krishna-santi", "Shanti", "śānti"),
        ("krishna-darsa", "Darsha", "darśa"),
        ("krishna-purnamasa", "Purnamasa", "pūrṇamāsa"),
        ("krishna-somaka", "Somaka", "somaka"),
    ]),
    ("lakshmana-madra", "10.61.15", [
        ("krishna-praghosa", "Praghosha", "praghoṣa"),
        ("krishna-gatravan", "Gatravan", "gātravān"),
        ("krishna-simha", "Simha", "siṃha"),
        ("krishna-bala", "Bala", "bala"),
        ("krishna-prabala", "Prabala", "prabala"),
        ("krishna-urdhvaga", "Urdhvaga", "ūrdhvaga"),
        ("krishna-mahasakti", "Mahashakti", "mahāśakti"),
        ("krishna-saha", "Saha", "saha"),
        ("krishna-oja", "Oja", "oja"),
        ("krishna-aparajita", "Aparajita", "aparājita"),
    ]),
    ("mitravinda", "10.61.16", [
        ("krishna-vrka", "Vrika", "vṛka"),
        ("krishna-harsa", "Harsha", "harṣa"),
        ("krishna-anila", "Anila", "anila"),
        ("krishna-grdhra", "Gridhra", "gṛdhra"),
        ("krishna-vardhana", "Vardhana", "vardhana"),
        ("krishna-unnada", "Unnada", "unnāda"),
        ("krishna-mahamsa", "Mahamsa", "mahāṃsa"),
        ("krishna-pavana", "Pavana", "pāvana"),
        ("krishna-vahni", "Vahni", "vahni"),
        ("krishna-ksudhi", "Kshudhi", "kṣudhi"),
    ]),
    ("bhadra-krishna", "10.61.17", [
        ("krishna-sangramajit", "Sangramajit", "saṅgrāmajit"),
        ("krishna-brhatsena", "Brihatsena", "bṛhatsena"),
        ("krishna-sura", "Shura", "śūra"),
        ("krishna-praharana", "Praharana", "praharaṇa"),
        ("krishna-arijit", "Arijit", "arijit"),
        ("krishna-jaya", "Jaya", "jaya"),
        ("krishna-subhadra", "Subhadra", "subhadra"),
        ("krishna-vama", "Vama", "vāma"),
        ("krishna-ayu", "Ayur", "āyu"),
        ("krishna-satyaka", "Satyaka", "satyaka"),
    ]),
    ("rohini", "10.61.18", [
        ("krishna-diptiman", "Diptiman", "dīptimān"),
        ("krishna-tamratapta", "Tamratapta", "tāmratapta"),
    ]),
    ("", "10.90.32-35", [
        ("krishna-madhu", "Madhu", "madhu"),
        ("krishna-aruna", "Aruna", "aruṇa"),
        ("krishna-puskara", "Pushkara", "puṣkara"),
        ("krishna-vedabahu", "Vedabahu", "vedabāhu"),
        ("krishna-srutadeva", "Shrutadeva", "śrutadeva"),
        ("krishna-sunandana", "Sunandana", "sunandana"),
        ("krishna-citrabahu", "Citrabahu", "citrabāhu"),
        ("krishna-virupa", "Virupa", "virūpa"),
        ("krishna-nyagrodha", "Nyagrodha", "nyagrodha"),
    ]),
]

_SON_ALIASES = {
    "krishna-satajit": ["Chatajit"],
    "krishna-vijaya": ["Viyaya"],
    "krishna-urdhvaga": ["Ūrdhaga"],
    "krishna-oja": ["Ojo"],
}

for _mom, _ref, _sons in KRISHNA_SONS:
    for _bid, _name, _sa in _sons:
        _desc = "Son of Kṛṣṇa" + (f" and {_mom}" if _mom else "") + f" (Bhagavata {_ref})."
        BEINGS.append(K(_bid, _name, _sa, [_sa] + _SON_ALIASES.get(_bid, []), _desc))
        if _ref.startswith("10.61."):
            F("krishna", _bid, f"Bhagavata 10.61.1; Bhagavata {_ref}")
        else:
            f("krishna", _bid, _ref)
        if _mom:
            m(_mom, _bid, _ref)


RELS = []

# ---------------------------------------------------------------------------
# 1. Yadu's sons; Sahasrajit / Haihaya line (Bhagavata 9.23.20-29)
# ---------------------------------------------------------------------------
for _c in ("sahasrajit", "kroshta", "nala-yadu", "ripu"):
    f("yadu", _c, "9.23.20")
f("sahasrajit", "shatajit-yadu", "9.23.20")
for _c in ("mahahaya", "renuhaya", "haihaya"):
    f("shatajit-yadu", _c, "9.23.20")
f("haihaya", "dharma-haihaya", "9.23.22")
f("dharma-haihaya", "netra-haihaya", "9.23.22")
f("netra-haihaya", "kunti-haihaya", "9.23.22")
f("kunti-haihaya", "sohanji", "9.23.22")
f("sohanji", "mahishman", "9.23.22")
f("mahishman", "bhadrasenaka", "9.23.22")
f("bhadrasenaka", "durmada-haihaya", "9.23.23")
f("bhadrasenaka", "dhanaka", "9.23.23")
for _c in ("kritavirya", "kritagni", "kritavarma-haihaya", "kritauja"):
    f("dhanaka", _c, "9.23.23")
f("kritavirya", "kartavirya-arjuna", "9.23.24")
for _c in ("jayadhvaja", "shurasena-haihaya", "vrishabha-haihaya", "madhu-kartavirya", "urjita"):
    f("kartavirya-arjuna", _c, "9.23.27")
f("jayadhvaja", "talajangha", "9.23.28")
f("talajangha", "vitihotra-haihaya", "9.23.29")
f("vitihotra-haihaya", "madhu-vitihotra", "9.23.29")
f("madhu-vitihotra", "vrishni-haihaya", "9.23.29")

# ---------------------------------------------------------------------------
# 2. Kroshta line to Vidarbha and Cedi (9.23.30-38, 9.24.1-2)
# ---------------------------------------------------------------------------
f("kroshta", "vrijinivan", "9.23.30")
f("vrijinivan", "svahita", "9.23.30")
f("svahita", "vishadgu", "9.23.30")
f("vishadgu", "citraratha-yadu", "9.23.30")
f("citraratha-yadu", "shashabindu", "9.23.30")
f("shashabindu", "prithushravas", "9.23.33")
f("prithushravas", "dharma-yadu", "9.23.33")
f("dharma-yadu", "ushana", "9.23.33")
f("ushana", "rucaka", "9.23.34")
for _c in ("purujit-yadu", "rukma", "rukmeshu", "prithu-yadu", "jyamagha"):
    f("rucaka", _c, "9.23.34")
sp("jyamagha", "shaibya", "9.23.35-37")
f("jyamagha", "vidarbha", "9.23.38")
m("shaibya", "vidarbha", "9.23.38")
for _c in ("kusha-vidarbha", "kratha", "romapada-vidarbha"):
    f("vidarbha", _c, "9.24.1")
f("romapada-vidarbha", "babhru-vidarbha", "9.24.2")
f("babhru-vidarbha", "kriti-vidarbha", "9.24.2")
f("kriti-vidarbha", "ushika", "9.24.2")
f("ushika", "cedi", "9.24.2")
f("cedi", "caidya", "9.24.2")

# ---------------------------------------------------------------------------
# 3. Kratha line to Satvata and Satvata's sons (9.24.3-9)
# ---------------------------------------------------------------------------
f("kratha", "kunti-yadu", "9.24.3")
f("kunti-yadu", "vrishni-kratha", "9.24.3")
f("vrishni-kratha", "nirvriti", "9.24.3")
f("nirvriti", "dasharha", "9.24.3")
f("dasharha", "vyoma", "9.24.3")
f("vyoma", "jimuta", "9.24.3")
f("jimuta", "vikriti", "9.24.3")
f("vikriti", "bhimaratha-yadu", "9.24.3")
f("bhimaratha-yadu", "navaratha", "9.24.3")
f("navaratha", "dasharatha-yadu", "9.24.3")
f("dasharatha-yadu", "shakuni-yadu", "9.24.5")
f("shakuni-yadu", "karambhi", "9.24.5")
f("karambhi", "devarata-yadu", "9.24.5")
f("devarata-yadu", "devakshatra", "9.24.5")
f("devakshatra", "madhu-devakshatra", "9.24.5")
f("madhu-devakshatra", "kuruvasha", "9.24.5")
f("kuruvasha", "anu-yadu", "9.24.5")
f("anu-yadu", "puruhotra", "9.24.6")
f("puruhotra", "ayu-yadu", "9.24.6")
f("ayu-yadu", "satvata", "9.24.6")
for _c in ("bhajamana", "bhaji", "divya", "vrishni-satvata", "devavridha", "andhaka", "mahabhoja"):
    f("satvata", _c, "9.24.6")
for _c in ("nimloci", "kinkana", "dhrishti-bhajamana", "shatajit-bhajamana", "sahasrajit-bhajamana", "ayutajit"):
    f("bhajamana", _c, "9.24.6")
f("devavridha", "babhru-satvata", "9.24.9")

# ---------------------------------------------------------------------------
# 4. Vrishni (son of Satvata) line: Anamitra, Shini, Akrura (9.24.12-16)
# ---------------------------------------------------------------------------
f("vrishni-satvata", "sumitra-vrishni", "9.24.12")
f("vrishni-satvata", "yudhajit", "9.24.12")
f("yudhajit", "shini-vrishni", "9.24.12")
f("yudhajit", "anamitra", "9.24.12")
f("anamitra", "nighna", "9.24.12")
f("nighna", "satrajit", "9.24.13")
f("nighna", "prasena", "9.24.13")
f("anamitra", "shini-anamitra", "9.24.13")
f("shini-anamitra", "satyaka", "9.24.13")
f("satyaka", "yuyudhana", "9.24.14")
f("yuyudhana", "jaya-yadu", "9.24.14")
f("jaya-yadu", "kuni", "9.24.14")
f("kuni", "yugandhara", "9.24.14")
f("anamitra", "vrishni-anamitra", "9.24.14")
f("vrishni-anamitra", "shvaphalka", "9.24.15")
f("vrishni-anamitra", "citraratha-vrishni", "9.24.15")
sp("shvaphalka", "gandini", "9.24.15")
f("shvaphalka", "akrura", "9.24.15")
m("gandini", "akrura", "9.24.15")
for _c in ("asanga", "saramaya", "mridura", "mriduvit", "giri", "dharmavriddha", "sukarma", "kshetropeksha", "arimardana", "shatrughna-akrura", "gandhamada", "pratibahu-akrura"):
    f("shvaphalka", _c, "9.24.16")
f("shvaphalka", "sucara", "9.24.16")
f("akrura", "devavan-akrura", "9.24.16")
f("akrura", "upadeva-akrura", "9.24.16")
f("citraratha-vrishni", "prithu-vrishni", "9.24.16")
f("citraratha-vrishni", "viduratha-vrishni", "9.24.16")

# ---------------------------------------------------------------------------
# 5. Andhaka line: Kukura -> ... -> Ahuka -> Devaka / Ugrasena (9.24.19-25)
# ---------------------------------------------------------------------------
for _c in ("kukura", "bhajamana-andhaka", "shuci-andhaka", "kambalabarhisha"):
    f("andhaka", _c, "9.24.19")
f("kukura", "vahni-andhaka", "9.24.19")
f("vahni-andhaka", "viloma", "9.24.19")
f("viloma", "kapotaroma", "9.24.20")
f("kapotaroma", "anu-andhaka", "9.24.20")
f("anu-andhaka", "andhaka2", "9.24.20")
f("andhaka2", "dundubhi", "9.24.20")
f("dundubhi", "avidyota", "9.24.20")
f("avidyota", "punarvasu", "9.24.20")
f("punarvasu", "ahuka", "9.24.21")
f("punarvasu", "ahuki", "9.24.21")
f("ahuka", "devaka", "9.24.21")
f("ahuka", "ugrasena", "9.24.21")
for _c in ("devavan-devaka", "upadeva-devaka", "sudeva-devaka", "devavardhana"):
    f("devaka", _c, "9.24.21")
for _c in ("shantideva", "upadeva-devaki", "shrideva", "devarakshita", "sahadeva-devaki", "devaki", "dhritadeva"):
    f("devaka", _c, "9.24.21")
    sp("vasudeva", _c, "9.24.21-22")
for _c in ("kamsa", "sunama", "nyagrodha", "kanka-ugrasena", "shanku-ugrasena", "suhu", "rashtrapala", "dhrishti-ugrasena", "tushtiman"):
    f("ugrasena", _c, "9.24.24")
for _c in ("kamsa-daughter", "kamsavati", "kanka-daughter", "shurabhu", "rashtrapalika"):
    f("ugrasena", _c, "9.24.25")

# ---------------------------------------------------------------------------
# 6. Hrdika line, Shura's family and the sisters' marriages (9.24.26-44)
# ---------------------------------------------------------------------------
f("citraratha-vrishni", "viduratha-vrishni", "9.24.26")
f("viduratha-vrishni", "shura-vrishni", "9.24.26")
f("shura-vrishni", "bhajamana-shura", "9.24.26")
f("bhajamana-shura", "shini-shura", "9.24.26")
f("shini-shura", "bhoja", "9.24.26")
f("bhoja", "hrdika", "9.24.26")
f("hrdika", "devamidha", "9.24.27")
f("hrdika", "shatadhanu", "9.24.27")
f("hrdika", "kritavarma", "9.24.27")
f("devamidha", "shura", "9.24.27")
sp("shura", "marisha", "9.24.27-28")
for _c in ("vasudeva", "devabhaga", "devashrava", "anaka", "srinjaya-shura", "shyamaka", "kanka-shura", "shamika", "vatsaka", "vrika-shura"):
    f("shura", _c, "9.24.28")
    m("marisha", _c, "9.24.28")
for _c in ("shrutadeva", "shrutakirti-shura", "shrutashrava", "rajadhidevi"):
    f("shura", _c, "9.24.28")
    m("marisha", _c, "9.24.28")
for _c in ("kunti", "shrutadeva", "shrutakirti-shura", "shrutashrava", "rajadhidevi"):
    SIB("vasudeva", _c, "Bhagavata 9.24.28-31")
sp("vriddhasharman", "shrutadeva", "9.24.37")
f("vriddhasharman", "dantavakra", "9.24.37")
m("shrutadeva", "dantavakra", "9.24.37")
sp("dhrishtaketu-kekaya", "shrutakirti-shura", "9.24.38")
f("dhrishtaketu-kekaya", "santardana", "9.24.38")
m("shrutakirti-shura", "santardana", "9.24.38")
sp("jayasena-avanti", "rajadhidevi", "9.24.39")
f("jayasena-avanti", "vinda", "9.24.39")
f("jayasena-avanti", "anuvinda", "9.24.39")
m("rajadhidevi", "vinda", "9.24.39")
m("rajadhidevi", "anuvinda", "9.24.39")
sp("damaghosha", "shrutashrava", "9.24.39")
f("damaghosha", "shishupala", "9.24.40")
m("shrutashrava", "shishupala", "9.24.40")
sp("devabhaga", "kamsa-daughter", "9.24.40")
f("devabhaga", "citraketu-yadu", "9.24.40")
f("devabhaga", "brihadbala-yadu", "9.24.40")
m("kamsa-daughter", "citraketu-yadu", "9.24.40")
m("kamsa-daughter", "brihadbala-yadu", "9.24.40")
sp("devashrava", "kamsavati", "9.24.41")
f("devashrava", "suvira-yadu", "9.24.41")
f("devashrava", "ishuman", "9.24.41")
m("kamsavati", "suvira-yadu", "9.24.41")
m("kamsavati", "ishuman", "9.24.41")
sp("kanka-shura", "kanka-daughter", "9.24.41")
for _c in ("baka", "satyajit-yadu", "purujit-yadu2"):
    f("kanka-shura", _c, "9.24.41")
    m("kanka-daughter", _c, "9.24.41")
sp("srinjaya-shura", "rashtrapalika", "9.24.42")
for _c in ("vrisha-shura", "durmarshana"):
    f("srinjaya-shura", _c, "9.24.42")
    m("rashtrapalika", _c, "9.24.42")
sp("shyamaka", "shurabhu", "9.24.42")
for _c in ("harikesha", "hiranyaksha-yadu"):
    f("shyamaka", _c, "9.24.42")
    m("shurabhu", _c, "9.24.42")
sp("vatsaka", "mishrakeshi", "9.24.43")
f("vatsaka", "vrika-vatsaka", "9.24.43")
m("mishrakeshi", "vrika-vatsaka", "9.24.43")
sp("vrika-vatsaka", "durvakshi", "9.24.43")
for _c in ("taksha-yadu", "pushkara-yadu", "shala-yadu"):
    f("vrika-vatsaka", _c, "9.24.43")
    m("durvakshi", _c, "9.24.43")
sp("shamika", "sudamani", "9.24.44")
for _c in ("sumitra-yadu", "arjunapala"):
    f("shamika", _c, "9.24.44")
    m("sudamani", _c, "9.24.44")
sp("anaka", "karnika", "9.24.44")
for _c in ("ritadhama", "jaya-anaka"):
    f("anaka", _c, "9.24.44")
    m("karnika", _c, "9.24.44")

# ---------------------------------------------------------------------------
# 7. Vasudeva's wives and sons (9.24.45-55)
# ---------------------------------------------------------------------------
for _c in ("pauravi-vasudeva", "rohini", "bhadra-vasudeva", "madira", "rocana", "ila-vasudeva"):
    sp("vasudeva", _c, "9.24.45")
for _c in ("balarama", "gada-rohini", "sarana", "durmada-rohini", "vipula", "dhruva-rohini", "krita-rohini"):
    f("vasudeva", _c, "9.24.46")
    m("rohini", _c, "9.24.46")
for _c in ("bhuta", "subhadra-vasudeva", "bhadrabahu", "durmada-pauravi", "bhadra-pauravi"):
    f("vasudeva", _c, "9.24.47")
    m("pauravi-vasudeva", _c, "9.24.47")
for _c in ("nanda", "upananda", "kritaka", "shura-madira"):
    f("vasudeva", _c, "9.24.47")
    m("madira", _c, "9.24.47")
f("vasudeva", "keshi", "9.24.47")
m("bhadra-vasudeva", "keshi", "9.24.47")
for _c in ("hasta", "hemangada"):
    f("vasudeva", _c, "9.24.49")
    m("rocana", _c, "9.24.49")
f("vasudeva", "uruvalka", "9.24.49")
m("ila-vasudeva", "uruvalka", "9.24.49")
f("vasudeva", "viprishtha", "9.24.50")
m("dhritadeva", "viprishtha", "9.24.50")
for _c in ("prashama", "prasita"):
    f("vasudeva", _c, "9.24.50")
    m("shantideva", _c, "9.24.50")
for _c in ("rajanya", "kalpa", "varsha"):
    f("vasudeva", _c, "9.24.51")
    m("upadeva-devaki", _c, "9.24.51")
for _c in ("vasu-shrideva", "hamsa", "suvamsha"):
    f("vasudeva", _c, "9.24.51")
    m("shrideva", _c, "9.24.51")
f("vasudeva", "gada-devarakshita", "9.24.52")
m("devarakshita", "gada-devarakshita", "9.24.52")
for _c in ("shruta-vasudeva", "pravara"):
    f("vasudeva", _c, "9.24.52")
    m("sahadeva-devaki", _c, "9.24.52")
for _c in ("kirtiman", "sushena-devaki", "bhadrasena", "riju", "sammardana", "bhadra-devaki", "balarama", "krishna"):
    f("vasudeva", _c, "9.24.53")
    m("devaki", _c, "9.24.53")
f("vasudeva", "subhadra", "9.24.53-55")
SIB("krishna", "subhadra", "Bhagavata 9.24.53-55")
SIB("balarama", "subhadra", "Bhagavata 9.24.53-55")
SIB("sarana", "subhadra", "Mahabharata 1.211.17")
INC("krishna", "vishnu", "Bhagavata 1.8.15")
INC("balarama", "vishnu", "Bhagavata 1.3.23; Bhagavata 1.8.15")

# ---------------------------------------------------------------------------
# 8. Krishna's wives and sons (10.52-10.61, 10.90)
# ---------------------------------------------------------------------------
for _c in ("rukmini", "rukmi", "rukmaratha", "rukmabahu", "rukmakesha", "rukmamali"):
    f("bhishmaka", _c, "10.52.21-22")
SIB("rukmini", "rukmi", "Bhagavata 10.52.22")
sp("krishna", "rukmini", "10.54.60")
f("jambavan", "jambavati", "10.56.32")
sp("krishna", "jambavati", "10.56.32")
f("satrajit", "satyabhama", "10.56.43-44")
sp("krishna", "satyabhama", "10.56.44")
f("vivasvan", "kalindi", "10.58.20")
sp("krishna", "kalindi", "10.58.29")
f("rajadhidevi", "mitravinda", "10.58.31")
sp("krishna", "mitravinda", "10.58.31")
SIB("vinda", "mitravinda", "Bhagavata 10.58.30-31")
SIB("anuvinda", "mitravinda", "Bhagavata 10.58.30-31")
f("nagnajit", "satya-nagnajiti", "10.58.32")
SP("krishna", "satya-nagnajiti", "Bhagavata 10.58.32; Bhagavata 10.58.47")
f("shrutakirti-shura", "bhadra-krishna", "10.58.56")
sp("krishna", "bhadra-krishna", "10.58.56")
SIB("santardana", "bhadra-krishna", "Bhagavata 10.58.56")
f("madra-king", "lakshmana-madra", "10.58.57")
sp("krishna", "lakshmana-madra", "10.58.57")
# Pradyumna -> Aniruddha -> Vajra
f("krishna", "pradyumna", "10.61.8-9")
m("rukmini", "pradyumna", "10.61.8-9")
f("rukmi", "rukmavati", "10.61.18")
sp("pradyumna", "rukmavati", "10.61.18")
f("pradyumna", "aniruddha", "10.61.18")
m("rukmavati", "aniruddha", "10.61.18")
f("rukmi", "rocana-rukmi", "10.61.25")
sp("aniruddha", "rocana-rukmi", "10.61.25")
f("aniruddha", "vajra", "10.90.36-37")
M("rocana-rukmi", "vajra", "Bhagavata 10.61.25; Bhagavata 10.90.36-37")
f("vajra", "pratibahu-vajra", "10.90.38")
f("pratibahu-vajra", "subahu-vajra", "10.90.38")
f("subahu-vajra", "shantasena", "10.90.38")
f("shantasena", "shatasena", "10.90.38")
f("krishna", "charumati", "10.61.24")
m("rukmini", "charumati", "10.61.24")
sp("charumati", "kritavarma-son", "10.61.24")
