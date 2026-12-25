"""Surya Vamsha (solar dynasty): Brahma -> Marichi -> Kashyapa -> Vivasvan/Surya ->
Vaivasvata Manu -> Ikshvaku -> ... -> Raghu -> Aja -> Dasharatha -> Rama ... and the
Mithila (Janaka) line, plus the other lines of Manu's sons.

Primary sources: Bhagavata Purana 9.1-9.13 (verse-cited), Valmiki Ramayana 1.70-1.73,
2.110 (Ramayana recension, cited where it differs), Vishnu Purana 3.2 (Surya's family),
Matsya Purana 11-12 (Surya's family / variant list).
"""
from model import B, F, M, SP, SIB, G, INC, DESC


def f(a, b, ref, conf="high"):
    F(a, b, f"Bhagavata {ref}", conf)


def r(a, b, ref, conf="high"):
    F(a, b, f"Ramayana {ref}", conf)


def vp(a, b, ref, conf="high"):
    F(a, b, f"Vishnu Purana {ref}", conf)


def mt(a, b, ref, conf="high"):
    F(a, b, f"Matsya Purana {ref}", conf)


# ---------------------------------------------------------------------------
# Beings
# ---------------------------------------------------------------------------
BEINGS = [
    # --- primordial chain -------------------------------------------------
    B("brahma", "Brahma", "brahmā", ["Brahmā", "Prajāpati", "Svayambhū"], "deva",
      "Creator god; from his mind Marīci was born, and from Marīci the solar line descends.", "m",
      ["https://vedabase.cc/sb/9/1/10/", "https://valmikiramayan.net/baala/sarga70/balasans70.htm"]),
    B("marici", "Marichi", "marīci", ["Marīci"], "prajapati",
      "Mind-born son of Brahmā; father of Kaśyapa; one of the Prajāpatis.", "m"),
    B("kashyapa", "Kashyapa", "kaśyapa", ["Kaśyapa", "Kaśyapa Muni"], "prajapati",
      "Son of Marīci; husband of Aditi and father of Vivasvān (the Sun) and the Ādityas.", "m"),
    B("aditi", "Aditi", "aditi", ["Aditi"], "devi",
      "Daughter of Dakṣa, wife of Kaśyapa, mother of Vivasvān.", "f"),
    B("vivasvan", "Surya", "sūrya", ["Sūrya", "Vivasvān", "Vivasvan", "Vivasvat", "Āditya", "Bhāskara", "Ravi", "Mārtaṇḍa", "Savitā"], "deva",
      "Sun god, son of Kaśyapa and Aditi; father of Vaivasvata Manu, Yama, Yamī and (by Chāyā) of Śani, Tapatī and Sāvarṇi Manu.", "m"),
    B("samjna", "Samjna", "saṃjñā", ["Saṃjñā", "Sanjna", "Saṃjñā Devī"], "devi",
      "Daughter of Viśvakarman, wife of Sūrya, mother of Manu, Yama and Yamī; left her shadow (Chāyā) in her place and went to the forest as a mare.", "f"),
    B("chaya", "Chaya", "chāyā", ["Chāyā", "Chhaya", "Saṃjñā (shadow)"], "devi",
      "Shadow of Saṃjñā who served Sūrya in her place; mother of Śani, Sāvarṇi Manu and Tapatī (and Viṣṭi).", "f"),
    B("prabha", "Prabha", "prabhā", ["Prabhā"], "devi",
      "Wife of Vivasvān; mother of Prabhāta (Matsya Purana 11).", "f"),
    B("yama", "Yama", "yama", ["Yama", "Yamarāja", "Dharmarāja", "Dharma"], "deva",
      "Son of Sūrya and Saṃjñā; god of death and dharma, lord of the Pitṛs.", "m"),
    B("yamuna", "Yami", "yamī", ["Yamī", "Yamunā", "Yamuna"], "devi",
      "Daughter of Sūrya and Saṃjñā; became the river Yamunā.", "f"),
    B("savarni-manu", "Savarni Manu", "sāvarṇi manu", ["Sāvarṇi Manu", "Sāvarṇi"], "manu",
      "Son of Sūrya and Chāyā; the eighth Manu (Sāvarṇi).", "m"),
    B("shani", "Shani", "śani", ["Śani", "Śanaiścara", "Saturn"], "deva",
      "Son of Sūrya and Chāyā; the planet Saturn.", "m"),
    B("tapati", "Tapati", "tapatī", ["Tapatī"], "devi",
      "Daughter of Sūrya and Chāyā; married king Saṃvaraṇa and bore Kuru.", "f"),
    B("vishti", "Vishti", "viṣṭi", ["Viṣṭi"], "devi",
      "Daughter of Sūrya and Chāyā (Matsya Purana 11).", "f"),
    B("nasatya", "Nasatya", "nāsatyā", ["Nāsatyā", "Aśvinī-kumāra", "Ashvin"], "deva",
      "One of the twin Aśvins, sons of Sūrya (as a horse) and Saṃjñā (as a mare); heavenly physicians.", "m"),
    B("dasra", "Dasra", "dasrau", ["Dasra", "Aśvinī-kumāra", "Ashvin"], "deva",
      "One of the twin Aśvins, sons of Sūrya (as a horse) and Saṃjñā (as a mare); heavenly physicians.", "m"),
    B("revanta", "Revanta", "revanta", ["Revanta"], "deva",
      "Son of Sūrya and Saṃjñā (in mare form), born after the Aśvins (Vishnu Purana 3.2.7).", "m"),
    B("shraddha-manu", "Shraddha", "śraddhā", ["Śraddhā"], "devi",
      "Wife of Vaivasvata Manu; mother of his ten sons (and of Ilā in the sacrifice).", "f"),

    # --- Manu and his sons ------------------------------------------------
    B("vaivasvata-manu", "Vaivasvata Manu", "vaivasvata manu", ["Vaivasvata Manu", "Śrāddhadeva Manu", "Manu", "Satyavrata"], "manu",
      "Son of Vivasvān and Saṃjñā; the seventh (current) Manu; father of Ikṣvāku and nine other sons, and of Ilā.", "m"),
    B("ila-manu", "Ila", "ilā", ["Ilā", "Sudyumna", "Sudyuṃna"], "human",
      "Child of Manu, born female as Ilā and transformed into the male Sudyumna; bore Purūravā to Budha; as Sudyumna had sons Utkala, Gaya and Vimala.", "f"),
    B("ikshvaku", "Ikshvaku", "ikṣvāku", ["Ikṣvāku", "Ikshvāku"], "king",
      "Son of Vaivasvata Manu; first king of Ayodhyā and founder of the solar (Ikṣvāku) dynasty.", "m"),
    B("nriga", "Nriga", "nṛga", ["Nṛga"], "king",
      "Son of Vaivasvata Manu; ancestor of the Nṛga line.", "m"),
    B("sharyati", "Sharyati", "śaryāti", ["Śaryāti"], "king",
      "Son of Vaivasvata Manu; father of Sukanyā, Uttānabarhi, Ānarta and Bhūriṣeṇa.", "m"),
    B("dishta", "Dishta", "diṣṭa", ["Diṣṭa"], "king",
      "Son of Vaivasvata Manu; ancestor of the Diṣṭa line (Nābhāga → Bhalandana → ... → Triṇabindu).", "m"),
    B("dhrishta", "Dhrishta", "dhṛṣṭa", ["Dhṛṣṭa"], "king",
      "Son of Vaivasvata Manu; ancestor of the Dhārṣṭa kṣatriyas (Bhagavata 9.2.17).", "m"),
    B("karushaka", "Karushaka", "karūṣaka", ["Karūṣaka", "Karūṣa"], "king",
      "Son of Vaivasvata Manu; ancestor of the Kārūṣa kṣatriyas of the north (Bhagavata 9.2.16).", "m"),
    B("narishyanta", "Narishyanta", "nariṣyanta", ["Nariṣyanta"], "king",
      "Son of Vaivasvata Manu; ancestor of the Nariṣyanta line (Citrasena → ... → Agniveśya).", "m"),
    B("prishadhra", "Prishadhra", "pṛṣadhra", ["Pṛṣadhra"], "human",
      "Son of Vaivasvata Manu; cursed by Vasiṣṭha for killing a cow, he became an ascetic.", "m"),
    B("nabhaga", "Nabhaga", "nabhāga", ["Nābhāga (son of Manu)"], "king",
      "Son of Vaivasvata Manu; father of Ambarīṣa (distinct from Nābhāga son of Diṣṭa).", "m"),
    B("kavi", "Kavi", "kavi", ["Kavi"], "human",
      "Youngest son of Vaivasvata Manu; renounced the kingdom and went to the forest.", "m"),

    # --- Ikshvaku line (Bhagavata 9.6-9.12) --------------------------------
    B("vikukshi", "Vikukshi", "vikuksi", ["Vikuksi", "Śaśāda"], "king",
      "Son of Ikṣvāku; ate a rabbit meant for sacrifice and was exiled by his father, later became king.", "m"),
    B("nimi", "Nimi", "nimi", ["Nimi"], "king",
      "Son of Ikṣvāku; founder of the Mithilā (Videha) line; his body was churned and from it Janaka was born.", "m"),
    B("dandaka", "Dandaka", "daṇḍaka", ["Daṇḍaka", "Daṇḍakā"], "king",
      "One of the prominent sons of Ikṣvāku (Bhagavata 9.6.4).", "m"),
    B("puranjaya", "Puranjaya", "purañjaya", ["Purañjaya", "Kakutstha", "Indravāha"], "king",
      "Son of Vikukshi; also called Kakutstha and Indravāha; helped the gods defeat the demons.", "m"),
    B("anena", "Anena", "anenā", ["Anenā", "Anena"], "king",
      "Son of Purañjaya (Bhagavata 9.6.20).", "m"),
    B("prithu-anena", "Prithu", "pṛthu", ["Pṛthu (son of Anenā)"], "king",
      "Son of Anenā (Bhagavata 9.6.20); distinct from Pṛthu Vainya.", "m"),
    B("vishvagandhi", "Vishvagandhi", "viśvagandhi", ["Viśvagandhi"], "king",
      "Son of Pṛthu (son of Anenā) (Bhagavata 9.6.20).", "m"),
    B("chandra-ikshvaku", "Chandra", "candra", ["Candra (son of Viśvagandhi)"], "king",
      "Son of Viśvagandhi (Bhagavata 9.6.20); distinct from the moon-god Candra.", "m"),
    B("yuvanashva-chandra", "Yuvanashva", "yuvanāśva", ["Yuvanāśva (son of Candra)"], "king",
      "Son of Candra (son of Viśvagandhi) (Bhagavata 9.6.20).", "m"),
    B("shravasta", "Shravasta", "śrāvasta", ["Śrāvasta"], "king",
      "Son of Yuvanāśva; founded Śrāvastī (Bhagavata 9.6.21).", "m"),
    B("brihadashva", "Brihadashva", "bṛhadaśva", ["Bṛhadaśva"], "king",
      "Son of Śrāvasta (Bhagavata 9.6.21).", "m"),
    B("kuvalayashva", "Kuvalayashva", "kuvalayāśva", ["Kuvalayāśva", "Dhundhumāra"], "king",
      "Son of Bṛhadaśva; killed the demon Dhundhu and was hence called Dhundhumāra.", "m"),
    B("dridhashva", "Dridhashva", "dṛḍhāśva", ["Dṛḍhāśva"], "king",
      "One of the three sons of Kuvalayāśva who survived Dhundhu's fire (Bhagavata 9.6.23-24).", "m"),
    B("kapilashva", "Kapilashva", "kapilāśva", ["Kapilāśva"], "king",
      "One of the three surviving sons of Kuvalayāśva (Bhagavata 9.6.23-24).", "m"),
    B("bhadrashva", "Bhadrashva", "bhadrāśva", ["Bhadrāśva"], "king",
      "One of the three surviving sons of Kuvalayāśva (Bhagavata 9.6.23-24).", "m"),
    B("haryashva", "Haryashva", "haryaśva", ["Haryaśva"], "king",
      "Son of Dṛḍhāśva (Bhagavata 9.6.24).", "m"),
    B("nikumbha", "Nikumbha", "nikumbha", ["Nikumbha"], "king",
      "Son of Haryaśva (Bhagavata 9.6.24).", "m"),
    B("bahulashva", "Bahulashva", "bahulāśva", ["Bahulāśva"], "king",
      "Son of Nikumbha (Bhagavata 9.6.25).", "m"),
    B("krishashva", "Krishashva", "kṛśāśva", ["Kṛśāśva"], "king",
      "Son of Bahulāśva (Bhagavata 9.6.25).", "m"),
    B("senajit", "Senajit", "senajit", ["Senajit"], "king",
      "Son of Kṛśāśva (Bhagavata 9.6.25).", "m"),
    B("yuvanashva-senajit", "Yuvanashva", "yuvanāśva", ["Yuvanāśva (son of Senajit)"], "king",
      "Son of Senajit; childless, he drank the sacrificial water and gave birth to Māndhātṛ from his side.", "m"),
    B("mandhatri", "Mandhatri", "māndhātṛ", ["Māndhātṛ", "Māndhātā", "Trasaddasyu"], "king",
      "Son of Yuvanāśva; emperor of the earth; father of Purukutsa, Ambarīṣa and Mucukunda.", "m"),
    B("bindumati", "Bindumati", "bindumatī", ["Bindumatī"], "human",
      "Daughter of Śaśabindu, wife of Māndhātṛ and mother of Purukutsa, Ambarīṣa and Mucukunda (Bhagavata 9.6.38).", "f"),
    B("purukutsa", "Purukutsa", "purukutsa", ["Purukutsa"], "king",
      "Son of Māndhātṛ and Bindumatī; married Narmadā, a serpent princess (Bhagavata 9.6.38, 9.7.2).", "m"),
    B("ambarisha-mandhatri", "Ambarisha", "ambarīṣa", ["Ambarīṣa (son of Māndhātṛ)"], "king",
      "Son of Māndhātṛ; father of Yauvanāśva (Bhagavata 9.7.1).", "m"),
    B("mucukunda", "Mucukunda", "mucukunda", ["Mucukunda"], "king",
      "Son of Māndhātṛ; a great mystic yogī (Bhagavata 9.6.38).", "m"),
    B("trasaddasyu", "Trasaddasyu", "trasaddasyu", ["Trasaddasyu"], "king",
      "Son of Purukutsa (Bhagavata 9.7.4); distinct from Māndhātṛ who also bore the name.", "m"),
    B("anaranya", "Anaranya", "anaraṇya", ["Anaraṇya"], "king",
      "Son of Trasaddasyu (Bhagavata 9.7.4).", "m"),
    B("haryashva-anaranya", "Haryashva", "haryaśva", ["Haryaśva (son of Anaraṇya)"], "king",
      "Son of Anaraṇya (Bhagavata 9.7.4).", "m"),
    B("praruna", "Praruna", "prāruṇa", ["Prāruṇa"], "king",
      "Son of Haryaśva (Bhagavata 9.7.4).", "m"),
    B("tribandhana", "Tribandhana", "tribandhana", ["Tribandhana"], "king",
      "Son of Prāruṇa (Bhagavata 9.7.4).", "m"),
    B("trishanku", "Satyavrata", "trishanku", ["Satyavrata", "Triśaṅku"], "king",
      "Son of Tribandhana; celebrated as Triśaṅku; cursed by his father, he was raised to heaven bodily by Viśvāmitra.", "m"),
    B("harishchandra", "Harishchandra", "hariścandra", ["Hariścandra"], "king",
      "Son of Triśaṅku; famous for truthfulness; performed the sacrifice with Śunaḥśepha.", "m"),
    B("rohita", "Rohita", "rohita", ["Rohita"], "king",
      "Son of Hariścandra (Bhagavata 9.7.9-16).", "m"),
    B("harita", "Harita", "harita", ["Harita"], "king",
      "Son of Rohita (Bhagavata 9.8.1).", "m"),
    B("champa", "Champa", "campa", ["Campa"], "king",
      "Son of Harita; founded Campāpurī (Bhagavata 9.8.1).", "m"),
    B("sudeva", "Sudeva", "sudeva", ["Sudeva"], "king",
      "Son of Campa (Bhagavata 9.8.1).", "m"),
    B("vijaya", "Vijaya", "vijaya", ["Vijaya (son of Sudeva)"], "king",
      "Son of Sudeva (Bhagavata 9.8.1).", "m"),
    B("bharuka", "Bharuka", "bharuka", ["Bharuka"], "king",
      "Son of Vijaya (Bhagavata 9.8.2).", "m"),
    B("vrika", "Vrika", "vṛka", ["Vṛka (son of Bharuka)"], "king",
      "Son of Bharuka (Bhagavata 9.8.2).", "m"),
    B("bahuka", "Bahuka", "bāhuka", ["Bāhuka"], "king",
      "Son of Vṛka; lost his kingdom and died in the forest; his widow bore Sagara.", "m"),
    B("sagara", "Sagara", "sagara", ["Sagara"], "king",
      "Son of Bāhuka, born with poison given by his father's co-wife; emperor who dug the ocean; ancestor of Bhagīratha.", "m"),
    B("sumati-sagara", "Sumati", "sumati", ["Sumati (wife of Sagara)"], "human",
      "Wife of Sagara; mother of his sixty thousand sons (Bhagavata 9.8.8).", "f"),
    B("keshini", "Keshini", "keśinī", ["Keśinī"], "human",
      "Second wife of Sagara; mother of Asamañjasa (Bhagavata 9.8.14).", "f"),
    B("asamanjas", "Asamanjas", "asamañjasa", ["Asamañjasa", "Asamañjas"], "king",
      "Son of Sagara and Keśinī; exiled for his wicked deeds; father of Aṃśumān.", "m"),
    B("amshuman", "Amshuman", "aṃśumān", ["Aṃśumān"], "king",
      "Son of Asamañjasa; brought back the sacrificial horse from Kapila's hermitage.", "m"),
    B("dilipa", "Dilipa", "dilīpa", ["Dilīpa"], "king",
      "Son of Aṃśumān; father of Bhagīratha.", "m"),
    B("bhagiratha", "Bhagiratha", "bhagīratha", ["Bhagīratha", "Bhageeratha"], "king",
      "Son of Dilīpa; brought the Ganges down from heaven by his austerities.", "m"),
    B("shruta", "Shruta", "śruta", ["Śruta"], "king",
      "Son of Bhagīratha (Bhagavata 9.9.16).", "m"),
    B("nabha", "Nabha", "nābha", ["Nābha"], "king",
      "Son of Śruta (Bhagavata 9.9.16).", "m"),
    B("sindhudvipa", "Sindhudvipa", "sindhudvīpa", ["Sindhudvīpa"], "king",
      "Son of Nābha (Bhagavata 9.9.16).", "m"),
    B("ayutayu", "Ayutayu", "ayutāyu", ["Ayutāyu"], "king",
      "Son of Sindhudvīpa (Bhagavata 9.9.16).", "m"),
    B("rituparna", "Rituparna", "ṛtūparṇa", ["Ṛtūparṇa"], "king",
      "Son of Ayutāyu; friend of Nala (Bhagavata 9.9.16).", "m"),
    B("sarvakama", "Sarvakama", "sarvakāma", ["Sarvakāma"], "king",
      "Son of Ṛtūparṇa (Bhagavata 9.9.16-18).", "m"),
    B("sudasa", "Sudasa", "sudāsa", ["Sudāsa"], "king",
      "Son of Sarvakāma (Bhagavata 9.9.18).", "m"),
    B("saudasa", "Saudasa", "saudāsa", ["Saudāsa", "Mitrasaha", "Kalmāṣapāda", "Kalmashapada"], "king",
      "Son of Sudāsa; also called Mitrasaha and Kalmāṣapāda; cursed by Vasiṣṭha to become a man-eater.", "m"),
    B("madayanti", "Madayanti", "madayantī", ["Madayantī"], "human",
      "Wife of Saudāsa; mother of Aśmaka (fathered by Vasiṣṭha with the king's permission).", "f"),
    B("ashmaka", "Ashmaka", "aśmaka", ["Aśmaka"], "king",
      "Son of Madayantī, born after seven years and struck out by Vasiṣṭha with a stone; legally son of Saudāsa.", "m"),
    B("balika", "Balika", "bālika", ["Bālika", "Nārīkavaca"], "king",
      "Son of Aśmaka; called Nārīkavaca because women protected him from Paraśurāma.", "m"),
    B("dasharatha-aikshvaku", "Dasharatha", "daśaratha", ["Daśaratha (son of Bālika)"], "king",
      "Son of Bālika; ancestor of Rāma in the Ikṣvāku line (distinct from Rāma's father).", "m"),
    B("aidavidi", "Aidavidi", "aiḍaviḍi", ["Aiḍaviḍi"], "king",
      "Son of Daśaratha (son of Bālika) (Bhagavata 9.9.41).", "m"),
    B("vishvasaha", "Vishvasaha", "viśvasaha", ["Viśvasaha"], "king",
      "Son of Aiḍaviḍi (Bhagavata 9.9.41).", "m"),
    B("khatvanga", "Khatvanga", "khaṭvāṅga", ["Khaṭvāṅga"], "king",
      "Son of Viśvasaha; a great king who renounced everything after learning his lifespan was brief.", "m"),
    B("dirghabahu", "Dirghabahu", "dīrghabāhu", ["Dīrghabāhu"], "king",
      "Son of Khaṭvāṅga (Bhagavata 9.10.1).", "m"),
    B("raghu", "Raghu", "raghu", ["Raghu"], "king",
      "Son of Dīrghabāhu (Bhagavata 9.10.1); in the Ramayana recension son of Kakutstha (son of Bhagīratha) (Ramayana 1.70.39); ancestor of Rāma.", "m"),
    B("aja", "Aja", "aja", ["Aja"], "king",
      "Son of Raghu (Bhagavata 9.10.1); in the Ramayana recension son of Nābhāga (Ramayana 1.70.43); father of Daśaratha.", "m"),
    B("dasharatha", "Dasharatha", "daśaratha", ["Daśaratha", "Rāma's father"], "king",
      "Son of Aja; king of Ayodhyā; husband of Kausalyā, Kaikeyī and Sumitrā; father of Rāma, Bharata, Lakṣmaṇa, Śatrughna and Śāntā.", "m"),
    B("kausalya", "Kausalya", "kausalyā", ["Kausalyā"], "human",
      "Chief queen of Daśaratha; mother of Rāma (and of Śāntā per some traditions; not asserted here).", "f"),
    B("kaikeyi", "Kaikeyi", "kaikeyī", ["Kaikeyī"], "human",
      "Queen of Daśaratha, daughter of the king of Kekaya; mother of Bharata.", "f"),
    B("sumitra", "Sumitra", "sumitrā", ["Sumitrā"], "human",
      "Queen of Daśaratha; mother of Lakṣmaṇa and Śatrughna.", "f"),
    B("shanta", "Shanta", "śāntā", ["Śāntā"], "human",
      "Daughter of Daśaratha, given in adoption to Romapāda (king of Aṅga) and married to Ṛṣyaśṛṅga (Bhagavata 9.23.7).", "f"),
    B("rama", "Rama", "rāma", ["Rāma", "Rāmacandra", "Rāghava"], "avatar",
      "Son of Daśaratha and Kausalyā; seventh avatāra of Viṣṇu; king of Ayodhyā; husband of Sītā; father of Lava and Kuśa.", "m"),
    B("bharata", "Bharata", "bharata", ["Bharata (son of Daśaratha)"], "king",
      "Son of Daśaratha and Kaikeyī; ruled Ayodhyā as regent for Rāma; father of Takṣa and Puṣkala.", "m"),
    B("lakshmana", "Lakshmana", "lakṣmaṇa", ["Lakṣmaṇa"], "king",
      "Son of Daśaratha and Sumitrā; Rāma's constant companion; husband of Urmilā; father of Aṅgada and Citraketu.", "m"),
    B("shatrughna", "Shatrughna", "śatrughna", ["Śatrughna"], "king",
      "Son of Daśaratha and Sumitrā; twin brother of Lakṣmaṇa; husband of Śrutakīrti; father of Subāhu and Śrutasena.", "m"),
    B("sita", "Sita", "sītā", ["Sītā", "Sītādevī", "Vaidehī", "Janakī", "Māthilī"], "devi",
      "Daughter of king Janaka (Śīradhvaja) of Mithilā, found from the furrow; wife of Rāma; mother of Lava and Kuśa; regarded as an incarnation of Lakṣmī.", "f"),
    B("lava", "Lava", "lava", ["Lava"], "king",
      "Son of Rāma and Sītā; with his twin Kuśa he sang the Rāmāyaṇa as taught by Vālmīki.", "m"),
    B("kusha", "Kusha", "kuśa", ["Kuśa"], "king",
      "Son of Rāma and Sītā; twin of Lava; ancestor of the later Ikṣvāku kings (Bhagavata 9.12).", "m"),
    B("angada-lakshmana", "Angada", "aṅgada", ["Aṅgada (son of Lakṣmaṇa)"], "king",
      "Son of Lakṣmaṇa (Bhagavata 9.11.12).", "m"),
    B("citraketu-lakshmana", "Citraketu", "citraketu", ["Citraketu (son of Lakṣmaṇa)"], "king",
      "Son of Lakṣmaṇa (Bhagavata 9.11.12).", "m"),
    B("taksha", "Taksha", "takṣa", ["Takṣa"], "king",
      "Son of Bharata (Bhagavata 9.11.12).", "m"),
    B("pushkala", "Pushkala", "puṣkala", ["Puṣkala"], "king",
      "Son of Bharata (Bhagavata 9.11.12).", "m"),
    B("subahu-shatrughna", "Subahu", "subāhu", ["Subāhu (son of Śatrughna)"], "king",
      "Son of Śatrughna (Bhagavata 9.11.13).", "m"),
    B("shrutasena-shatrughna", "Shrutasena", "śrutasena", ["Śrutasena (son of Śatrughna)"], "king",
      "Son of Śatrughna (Bhagavata 9.11.13).", "m"),
    B("urmiila", "Urmila", "urmilā", ["Urmilā"], "human",
      "Daughter of Janaka, sister of Sītā; wife of Lakṣmaṇa (Ramayana 1.71.20-21, 1.73.30).", "f"),
    B("mandavi", "Mandavi", "māṇḍavī", ["Māṇḍavī", "Maandavi"], "human",
      "Daughter of Kuśadhvaja; wife of Bharata (Ramayana 1.72.11, 1.73.31-32).", "f"),
    B("shrutakirti", "Shrutakirti", "śrutakīrti", ["Śrutakīrti", "Shrutakiirti"], "human",
      "Daughter of Kuśadhvaja; wife of Śatrughna (Ramayana 1.72.11, 1.73.32-33).", "f"),

    # --- Kusha's line (Bhagavata 9.12) -------------------------------------
    B("atithi", "Atithi", "atithi", ["Atithi"], "king", "Son of Kuśa (Bhagavata 9.12.1).", "m"),
    B("nishadha", "Nishadha", "niṣadha", ["Niṣadha"], "king", "Son of Atithi (Bhagavata 9.12.1).", "m"),
    B("nabha-kusha", "Nabha", "nabha", ["Nabha (son of Niṣadha)"], "king", "Son of Niṣadha (Bhagavata 9.12.1).", "m"),
    B("pundarika", "Pundarika", "puṇḍarīka", ["Puṇḍarīka"], "king", "Son of Nabha (Bhagavata 9.12.1).", "m"),
    B("kshemadhanva", "Kshemadhanva", "kṣemadhanvā", ["Kṣemadhanvā"], "king", "Son of Puṇḍarīka (Bhagavata 9.12.1).", "m"),
    B("devanika", "Devanika", "devānīka", ["Devānīka"], "king", "Son of Kṣemadhanvā (Bhagavata 9.12.2).", "m"),
    B("aniha", "Aniha", "anīha", ["Anīha"], "king", "Son of Devānīka (Bhagavata 9.12.2).", "m"),
    B("pariyatra", "Pariyatra", "pāriyātra", ["Pāriyātra"], "king", "Son of Anīha (Bhagavata 9.12.2).", "m"),
    B("balasthala", "Balasthala", "balasthala", ["Balasthala"], "king", "Son of Pāriyātra (Bhagavata 9.12.2).", "m"),
    B("vajranabha", "Vajranabha", "vajranābha", ["Vajranābha"], "king", "Son of Balasthala, said to be born from the effulgence of the sun-god (Bhagavata 9.12.2).", "m"),
    B("sagana", "Sagana", "sagaṇa", ["Sagaṇa"], "king", "Son of Vajranābha (Bhagavata 9.12.3).", "m"),
    B("vidhriti", "Vidhriti", "vidhṛti", ["Vidhṛti"], "king", "Son of Sagaṇa (Bhagavata 9.12.3).", "m"),
    B("hiranyanabha", "Hiranyanabha", "hiraṇyanābha", ["Hiraṇyanābha"], "king", "Son of Vidhṛti; disciple of Jaimini and teacher of Yājñavalkya (Bhagavata 9.12.3).", "m"),
    B("pushpa-kusha", "Pushpa", "puṣpa", ["Puṣpa"], "king", "Son of Hiraṇyanābha (Bhagavata 9.12.5).", "m"),
    B("dhruvasandhi-kusha", "Dhruvasandhi", "dhruvasandhi", ["Dhruvasandhi (son of Puṣpa)"], "king", "Son of Puṣpa (Bhagavata 9.12.5).", "m"),
    B("sudarshana-kusha", "Sudarshana", "sudarśana", ["Sudarśana (son of Dhruvasandhi)"], "king", "Son of Dhruvasandhi (Bhagavata 9.12.5).", "m"),
    B("agnivarna-kusha", "Agnivarna", "agnivarṇa", ["Agnivarṇa (son of Sudarśana)", "Agnivarsna"], "king", "Son of Sudarśana (Bhagavata 9.12.5).", "m"),
    B("shighra", "Shighra", "śīghra", ["Śīghra"], "king", "Son of Agnivarṇa (Bhagavata 9.12.5).", "m"),
    B("maru-kusha", "Maru", "maru", ["Maru (son of Śīghra)"], "king", "Son of Śīghra; said to live in Kalāpa-grāma and revive the solar dynasty at the end of Kali-yuga (Bhagavata 9.12.6).", "m"),
    B("prasushruta", "Prasushruta", "prasuśruta", ["Prasuśruta"], "king", "Son of Maru (Bhagavata 9.12.7).", "m"),
    B("sandhi", "Sandhi", "sandhi", ["Sandhi"], "king", "Son of Prasuśruta (Bhagavata 9.12.7).", "m"),
    B("amarshana", "Amarshana", "amarṣaṇa", ["Amarṣaṇa"], "king", "Son of Sandhi (Bhagavata 9.12.7).", "m"),
    B("mahasvan", "Mahasvan", "mahasvān", ["Mahasvān"], "king", "Son of Amarṣaṇa (Bhagavata 9.12.7).", "m"),
    B("vishvabahu", "Vishvabahu", "viśvabāhu", ["Viśvabāhu"], "king", "Son of Mahasvān (Bhagavata 9.12.7).", "m"),
    B("prasenajit-kusha", "Prasenajit", "prasenajit", ["Prasenajit (son of Viśvabāhu)"], "king", "Son of Viśvabāhu (Bhagavata 9.12.8).", "m"),
    B("takshaka-kusha", "Takshaka", "takṣaka", ["Takṣaka (son of Prasenajit)"], "king", "Son of Prasenajit (Bhagavata 9.12.8).", "m"),
    B("brihadbala", "Brihadbala", "bṛhadbala", ["Bṛhadbala"], "king", "Son of Takṣaka; killed in battle by Abhimanyu's son Parīkṣit (Bhagavata 9.12.8).", "m"),
    B("brihadrana", "Brihadrana", "bṛhadraṇa", ["Bṛhadraṇa"], "king", "Son of Bṛhadbala (Bhagavata 9.12.9).", "m"),
    B("urukriya", "Urukriya", "ūrukriya", ["Ūrukriya"], "king", "Son of Bṛhadraṇa (Bhagavata 9.12.10).", "m"),
    B("vatsavriddha", "Vatsavriddha", "vatsavṛddha", ["Vatsavṛddha"], "king", "Son of Ūrukriya (Bhagavata 9.12.10).", "m"),
    B("prativyoma", "Prativyoma", "prativyoma", ["Prativyoma"], "king", "Son of Vatsavṛddha (Bhagavata 9.12.10).", "m"),
    B("bhanu-kusha", "Bhanu", "bhānu", ["Bhānu (son of Prativyoma)"], "king", "Son of Prativyoma (Bhagavata 9.12.10).", "m"),
    B("divaka", "Divaka", "divāka", ["Divāka"], "king", "Son of Bhānu (Bhagavata 9.12.10).", "m"),
    B("sahadeva-kusha", "Sahadeva", "sahadeva", ["Sahadeva (son of Divāka)"], "king", "Son of Divāka (Bhagavata 9.12.11).", "m"),
    B("brihadashva-kusha", "Brihadashva", "bṛhadaśva", ["Bṛhadaśva (son of Sahadeva)"], "king", "Son of Sahadeva (Bhagavata 9.12.11).", "m"),
    B("bhanuman-kusha", "Bhanuman", "bhānumān", ["Bhānumān (son of Bṛhadaśva)"], "king", "Son of Bṛhadaśva (Bhagavata 9.12.11).", "m"),
    B("pratikashva", "Pratikashva", "pratīkāśva", ["Pratīkāśva"], "king", "Son of Bhānumān (Bhagavata 9.12.11).", "m"),
    B("supratika", "Supratika", "supratīka", ["Supratīka"], "king", "Son of Pratīkāśva (Bhagavata 9.12.11).", "m"),
    B("marudeva", "Marudeva", "marudeva", ["Marudeva"], "king", "Son of Supratīka (Bhagavata 9.12.12).", "m"),
    B("sunakshatra", "Sunakshatra", "sunakṣatra", ["Sunakṣatra"], "king", "Son of Marudeva (Bhagavata 9.12.12).", "m"),
    B("pushkara-kusha", "Pushkara", "puṣkara", ["Puṣkara (son of Sunakṣatra)"], "king", "Son of Sunakṣatra (Bhagavata 9.12.12).", "m"),
    B("antariksha", "Antariksha", "antarikṣa", ["Antarikṣa"], "king", "Son of Puṣkara (Bhagavata 9.12.12).", "m"),
    B("sutapa-kusha", "Sutapa", "sutapā", ["Sutapā (son of Antarikṣa)"], "king", "Son of Antarikṣa (Bhagavata 9.12.12).", "m"),
    B("amitrajit", "Amitrajit", "amitrajit", ["Amitrajit"], "king", "Son of Sutapā (Bhagavata 9.12.12).", "m"),
    B("brihadraja", "Brihadraja", "bṛhadrāja", ["Bṛhadrāja"], "king", "Son of Amitrajit (Bhagavata 9.12.13).", "m"),
    B("barhi", "Barhi", "barhi", ["Barhi"], "king", "Son of Bṛhadrāja (Bhagavata 9.12.13).", "m"),
    B("kritanjaya", "Kritanjaya", "kṛtañjaya", ["Kṛtañjaya"], "king", "Son of Barhi (Bhagavata 9.12.13).", "m"),
    B("rananjaya", "Rananjaya", "raṇañjaya", ["Raṇañjaya"], "king", "Son of Kṛtañjaya (Bhagavata 9.12.13).", "m"),
    B("sanjaya-kusha", "Sanjaya", "sañjaya", ["Sañjaya (son of Raṇañjaya)"], "king", "Son of Raṇañjaya (Bhagavata 9.12.14).", "m"),
    B("shakya", "Shakya", "śākya", ["Śākya"], "king", "Son of Sañjaya (Bhagavata 9.12.14).", "m"),
    B("shuddhoda", "Shuddhoda", "śuddhoda", ["Śuddhoda"], "king", "Son of Śākya (Bhagavata 9.12.14).", "m"),
    B("langala", "Langala", "lāṅgala", ["Lāṅgala"], "king", "Son of Śuddhoda (Bhagavata 9.12.14).", "m"),
    B("prasenajit-kusha2", "Prasenajit", "prasenajit", ["Prasenajit (son of Lāṅgala)"], "king", "Son of Lāṅgala (Bhagavata 9.12.14).", "m"),
    B("kshudraka", "Kshudraka", "kṣudraka", ["Kṣudraka"], "king", "Son of Prasenajit (Bhagavata 9.12.14).", "m"),
    B("ranaka", "Ranaka", "raṇaka", ["Raṇaka"], "king", "Son of Kṣudraka (Bhagavata 9.12.15).", "m"),
    B("suratha-kusha", "Suratha", "suratha", ["Suratha (son of Raṇaka)"], "king", "Son of Raṇaka (Bhagavata 9.12.15).", "m"),
    B("sumitra-kusha", "Sumitra", "sumitra", ["Sumitra (last Ikṣvāku king)"], "king", "Son of Suratha; last king of the Ikṣvāku dynasty (Bhagavata 9.12.15-16).", "m"),

    # --- Mithila / Janaka line (Bhagavata 9.13 + Ramayana 1.71) ------------
    B("janaka-vaideha", "Janaka", "janaka", ["Janaka", "Vaideha", "Mithila", "Mithi (Ramayana 1.71.4)"], "king",
      "Son of Nimi, born from the churning of his father's body; first king called Janaka / Vaideha / Mithila.", "m"),
    B("mithi", "Mithi", "mithi", ["Mithi"], "king",
      "Son of Nimi and father of Janaka in the Ramayana recension (Ramayana 1.71.4); Bhagavata 9.13.12-13 has Nimi's son Janaka directly.", "m"),
    B("udavasu", "Udavasu", "udāvasu", ["Udāvasu"], "king", "Son of Janaka (Vaideha) (Bhagavata 9.13.14).", "m"),
    B("nandivardhana", "Nandivardhana", "nandivardhana", ["Nandivardhana"], "king", "Son of Udāvasu (Bhagavata 9.13.14).", "m"),
    B("suketu", "Suketu", "suketu", ["Suketu"], "king", "Son of Nandivardhana (Bhagavata 9.13.14).", "m"),
    B("devarata", "Devarata", "devarāta", ["Devarāta"], "king", "Son of Suketu (Bhagavata 9.13.14).", "m"),
    B("brihadratha-mithila", "Brihadratha", "bṛhadratha", ["Bṛhadratha (Mithilā)"], "king", "Son of Devarāta (Bhagavata 9.13.15).", "m"),
    B("mahavirya", "Mahavirya", "mahāvīrya", ["Mahāvīrya", "Mahāvīra (Ramayana 1.71.7)"], "king", "Son of Bṛhadratha (Bhagavata 9.13.15).", "m"),
    B("sudhriti", "Sudhriti", "sudhṛti", ["Sudhṛti"], "king", "Son of Mahāvīrya (Bhagavata 9.13.15).", "m"),
    B("dhrishtaketu-mithila", "Dhrishtaketu", "dhṛṣṭaketu", ["Dhṛṣṭaketu (Mithilā)"], "king", "Son of Sudhṛti (Bhagavata 9.13.15).", "m"),
    B("haryashva-mithila", "Haryashva", "haryaśva", ["Haryaśva (Mithilā)"], "king", "Son of Dhṛṣṭaketu (Bhagavata 9.13.15).", "m"),
    B("maru-mithila", "Maru", "maru", ["Maru (Mithilā)"], "king", "Son of Haryaśva (Bhagavata 9.13.15).", "m"),
    B("pratipaka", "Pratipaka", "pratīpaka", ["Pratīpaka", "Pratindhaka (Ramayana 1.71.9)"], "king", "Son of Maru (Bhagavata 9.13.16).", "m"),
    B("kritaratha", "Kritaratha", "kṛtaratha", ["Kṛtaratha", "Kīrtiratha (Ramayana 1.71.9)"], "king", "Son of Pratīpaka (Bhagavata 9.13.16).", "m"),
    B("devamidha-mithila", "Devamidha", "devamīḍha", ["Devamīḍha"], "king", "Son of Kṛtaratha (Bhagavata 9.13.16).", "m"),
    B("vishruta", "Vishruta", "viśruta", ["Viśruta", "Vibudha (Ramayana 1.71.10)"], "king", "Son of Devamīḍha (Bhagavata 9.13.16).", "m"),
    B("mahadhriti", "Mahadhriti", "mahādhṛti", ["Mahādhṛti", "Mahīdraka (Ramayana 1.71.10)"], "king", "Son of Viśruta (Bhagavata 9.13.16).", "m"),
    B("kritirata", "Kritirata", "kṛtirāta", ["Kṛtirāta", "Kīrtirāta (Ramayana 1.71.11)"], "king", "Son of Mahādhṛti (Bhagavata 9.13.17).", "m"),
    B("maharoma", "Maharoma", "mahāromā", ["Mahāromā"], "king", "Son of Kṛtirāta (Bhagavata 9.13.17).", "m"),
    B("svarnaroma", "Svarnaroma", "svarṇaromā", ["Svarṇaromā"], "king", "Son of Mahāromā (Bhagavata 9.13.17).", "m"),
    B("hrasvaroma", "Hrasvaroma", "hrasvaromā", ["Hrasvaromā"], "king", "Son of Svarṇaromā; father of Janaka (Śīradhvaja) and (Ramayana 1.71.13-14) of Kuśadhvaja.", "m"),
    B("shiradhvaja", "Shiradhvaja", "śīradhvaja", ["Śīradhvaja", "Janaka", "Seeradhvaja", "Sīradhvaja"], "king",
      "Son of Hrasvaromā; king of Mithilā who ploughed the field and found Sītā; father of Sītā (and of Kuśadhvaja per Bhagavata 9.13.19).", "m"),
    B("kushadhvaja", "Kushadhvaja", "kuśadhvaja", ["Kuśadhvaja", "Kushdhvaja"], "king",
      "Brother of Janaka (Ramayana 1.71.13-14) or son of Śīradhvaja (Bhagavata 9.13.19); king of Sāṃkāśya; father of Māṇḍavī and Śrutakīrti.", "m"),
    B("dharmadhvaja", "Dharmadhvaja", "dharmadhvaja", ["Dharmadhvaja"], "king", "Son of Kuśadhvaja (Bhagavata 9.13.19).", "m"),
    B("kritadhvaja", "Kritadhvaja", "kṛtadhvaja", ["Kṛtadhvaja"], "king", "Son of Dharmadhvaja (Bhagavata 9.13.19).", "m"),
    B("mitadhvaja", "Mitadhvaja", "mitadhvaja", ["Mitadhvaja"], "king", "Son of Dharmadhvaja (Bhagavata 9.13.19).", "m"),
    B("keshidhvaja", "Keshidhvaja", "keśidhvaja", ["Keśidhvaja"], "king", "Son of Kṛtadhvaja (Bhagavata 9.13.20).", "m"),
    B("khandikya", "Khandikya", "khāṇḍikya", ["Khāṇḍikya"], "king", "Son of Mitadhvaja (Bhagavata 9.13.20).", "m"),
    B("bhanuman-mithila", "Bhanuman", "bhānumān", ["Bhānumān (Mithilā)"], "king", "Son of Keśidhvaja (Bhagavata 9.13.21).", "m"),
    B("shatadyumna", "Shatadyumna", "śatadyumna", ["Śatadyumna"], "king", "Son of Bhānumān (Bhagavata 9.13.21).", "m"),
    B("shuci", "Shuci", "śuci", ["Śuci"], "king", "Son of Śatadyumna (Bhagavata 9.13.22).", "m"),
    B("sanadvaja", "Sanadvaja", "sanadvāja", ["Sanadvāja"], "king", "Son of Śuci (Bhagavata 9.13.22).", "m"),
    B("urjaketu", "Urjaketu", "ūrjaketu", ["Ūrjaketu"], "king", "Son of Sanadvāja (Bhagavata 9.13.22).", "m"),
    B("aja-mithila", "Aja", "aja", ["Aja (Mithilā)"], "king", "Son of Ūrjaketu (Bhagavata 9.13.22).", "m"),
    B("purujit-mithila", "Purujit", "purujit", ["Purujit (Mithilā)"], "king", "Son of Aja (Bhagavata 9.13.22).", "m"),
    B("arishtanemi", "Arishtanemi", "ariṣṭanemi", ["Ariṣṭanemi"], "king", "Son of Purujit (Bhagavata 9.13.23).", "m"),
    B("shrutayu-mithila", "Shrutayu", "śrutāyu", ["Śrutāyu (Mithilā)"], "king", "Son of Ariṣṭanemi (Bhagavata 9.13.23).", "m"),
    B("suparshvaka", "Suparshvaka", "supārśvaka", ["Supārśvaka"], "king", "Son of Śrutāyu (Bhagavata 9.13.23).", "m"),
    B("citraratha-mithila", "Citraratha", "citraratha", ["Citraratha (Mithilā)"], "king", "Son of Supārśvaka (Bhagavata 9.13.23).", "m"),
    B("kshemadhi", "Kshemadhi", "kṣemādhi", ["Kṣemādhi"], "king", "Son of Citraratha; king of Mithilā (Bhagavata 9.13.23).", "m"),
    B("samaratha", "Samaratha", "samaratha", ["Samaratha"], "king", "Son of Kṣemādhi (Bhagavata 9.13.24).", "m"),
    B("satyaratha", "Satyaratha", "satyaratha", ["Satyaratha"], "king", "Son of Samaratha (Bhagavata 9.13.24).", "m"),
    B("upaguru", "Upaguru", "upaguru", ["Upaguru"], "king", "Son of Satyaratha (Bhagavata 9.13.24).", "m"),
    B("upagupta", "Upagupta", "upagupta", ["Upagupta"], "king", "Son of Upaguru; a partial expansion of the fire-god (Bhagavata 9.13.24).", "m"),
    B("vasvananta", "Vasvananta", "vasvananta", ["Vasvananta"], "king", "Son of Upagupta (Bhagavata 9.13.25).", "m"),
    B("yuyudha", "Yuyudha", "yuyudha", ["Yuyudha"], "king", "Son of Vasvananta (Bhagavata 9.13.25).", "m"),
    B("subhashana", "Subhashana", "subhāṣaṇa", ["Subhāṣaṇa"], "king", "Son of Yuyudha (Bhagavata 9.13.25).", "m"),
    B("shruta-mithila", "Shruta", "śruta", ["Śruta (Mithilā)"], "king", "Son of Subhāṣaṇa (Bhagavata 9.13.25).", "m"),
    B("jaya-mithila", "Jaya", "jaya", ["Jaya (Mithilā)"], "king", "Son of Śruta (Bhagavata 9.13.25).", "m"),
    B("vijaya-mithila", "Vijaya", "vijaya", ["Vijaya (Mithilā)"], "king", "Son of Jaya (Bhagavata 9.13.25).", "m"),
    B("rita", "Rita", "ṛta", ["Ṛta"], "king", "Son of Vijaya (Bhagavata 9.13.25).", "m"),
    B("shunaka", "Shunaka", "śunaka", ["Śunaka"], "king", "Son of Ṛta (Bhagavata 9.13.26).", "m"),
    B("vitahavya", "Vitahavya", "vītahavya", ["Vītahavya"], "king", "Son of Śunaka (Bhagavata 9.13.26).", "m"),
    B("dhriti-mithila", "Dhriti", "dhṛti", ["Dhṛti (Mithilā)"], "king", "Son of Vītahavya (Bhagavata 9.13.26).", "m"),
    B("bahulashva-mithila", "Bahulashva", "bahulāśva", ["Bahulāśva (Mithilā)"], "king", "Son of Dhṛti (Bhagavata 9.13.26).", "m"),
    B("kriti-mithila", "Kriti", "kṛti", ["Kṛti (Mithilā)"], "king", "Son of Bahulāśva (Bhagavata 9.13.26).", "m"),
    B("mahavashi", "Mahavashi", "mahāvaśī", ["Mahāvaśī"], "king", "Son of Kṛti; last king of the Mithilā line listed in Bhagavata 9.13.26.", "m"),

    # --- Nriga line (Bhagavata 9.2.17-18) ----------------------------------
    B("sumati-nriga", "Sumati", "sumati", ["Sumati (son of Nṛga)"], "king", "Son of Nṛga (Bhagavata 9.2.17).", "m"),
    B("bhutajyoti", "Bhutajyoti", "bhūtajyoti", ["Bhūtajyoti"], "king", "Son of Sumati (Bhagavata 9.2.17).", "m"),
    B("vasu-nriga", "Vasu", "vasu", ["Vasu (son of Bhūtajyoti)"], "king", "Son of Bhūtajyoti (Bhagavata 9.2.17).", "m"),
    B("pratika", "Pratika", "pratīka", ["Pratīka"], "king", "Son of Vasu (Bhagavata 9.2.18).", "m"),
    B("oghavan", "Oghavan", "oghavān", ["Oghavān"], "king", "Son of Pratīka (Bhagavata 9.2.18).", "m"),
    B("oghavan-2", "Oghavan", "oghavān", ["Oghavān (son of Oghavān)"], "king", "Son of Oghavān; father of Oghavatī (Bhagavata 9.2.18).", "m"),
    B("oghavati", "Oghavati", "oghavatī", ["Oghavatī"], "human", "Daughter of Oghavān; married Sudarśana (Bhagavata 9.2.18).", "f"),

    # --- Sharyati line (Bhagavata 9.3) -------------------------------------
    B("sukanya", "Sukanya", "sukanyā", ["Sukanyā"], "human",
      "Daughter of Śaryāti; married the sage Cyavana and restored his youth.", "f"),
    B("chyavana", "Chyavana", "cyavana", ["Cyavana", "Cyavana Muni"], "rishi",
      "Son of Bhṛgu; husband of Sukanyā; helped by the Aśvins.", "m"),
    B("uttanabarhi", "Uttanabarhi", "uttānabarhi", ["Uttānabarhi"], "king", "Son of Śaryāti (Bhagavata 9.3.27).", "m"),
    B("anarta", "Anarta", "ānarta", ["Ānarta"], "king", "Son of Śaryāti; father of Revata (Bhagavata 9.3.27).", "m"),
    B("bhurishena", "Bhurishena", "bhūriṣeṇa", ["Bhūriṣeṇa"], "king", "Son of Śaryāti (Bhagavata 9.3.27).", "m"),
    B("revata", "Revata", "revata", ["Revata"], "king", "Son of Ānarta; built Kuśasthalī in the ocean; father of Kakudmī and Revatī (Bhagavata 9.3.28).", "m"),
    B("kakudmi", "Kakudmi", "kakudmī", ["Kakudmī", "Raivata"], "king", "Eldest son of Revata; took his daughter Revatī to Brahmā to seek a husband (Bhagavata 9.3.28-36).", "m"),
    B("revati", "Revati", "revatī", ["Revatī"], "human", "Daughter of Kakudmī; married Balarāma (Bhagavata 9.3.29-36; Vishnu Purana 4.15.20).", "f"),

    # --- Dishta line (Bhagavata 9.2.23-35) ---------------------------------
    B("nabhaga-dishta", "Nabhaga", "nabhāga", ["Nābhāga (son of Diṣṭa)"], "king", "Son of Diṣṭa; became a vaiśya by occupation (Bhagavata 9.2.23).", "m"),
    B("bhalandana", "Bhalandana", "bhalandana", ["Bhalandana"], "king", "Son of Nābhāga (son of Diṣṭa) (Bhagavata 9.2.23).", "m"),
    B("vatsapriti", "Vatsapriti", "vatsaprīti", ["Vatsaprīti"], "king", "Son of Bhalandana (Bhagavata 9.2.23).", "m"),
    B("pramshu", "Pramshu", "prāṃśu", ["Prāṃśu"], "king", "Son of Vatsaprīti (Bhagavata 9.2.23).", "m"),
    B("pramati", "Pramati", "pramati", ["Pramati"], "king", "Son of Prāṃśu (Bhagavata 9.2.24).", "m"),
    B("khanitra", "Khanitra", "khanitra", ["Khanitra"], "king", "Son of Pramati (Bhagavata 9.2.24).", "m"),
    B("cakshusha", "Cakshusha", "cākṣuṣa", ["Cākṣuṣa"], "king", "Son of Khanitra (Bhagavata 9.2.24).", "m"),
    B("vimshavati", "Vimshavati", "viviṃśati", ["Viviṃśati"], "king", "Son of Cākṣuṣa (Bhagavata 9.2.24).", "m"),
    B("rambha", "Rambha", "rambha", ["Rambha"], "king", "Son of Viviṃśati (Bhagavata 9.2.25).", "m"),
    B("khaninetra", "Khaninetra", "khanīnetra", ["Khanīnetra"], "king", "Son of Rambha (Bhagavata 9.2.25).", "m"),
    B("karandhama", "Karandhama", "karandhama", ["Karandhama"], "king", "Son of Khanīnetra (Bhagavata 9.2.25).", "m"),
    B("avikshit", "Avikshit", "avīkṣit", ["Avīkṣit"], "king", "Son of Karandhama (Bhagavata 9.2.26).", "m"),
    B("marutta", "Marutta", "marutta", ["Marutta"], "king", "Son of Avīkṣit; emperor whose sacrifice was performed by Saṃvarta (Bhagavata 9.2.26-28).", "m"),
    B("dama", "Dama", "dama", ["Dama"], "king", "Son of Marutta (Bhagavata 9.2.29).", "m"),
    B("rajyavardhana", "Rajyavardhana", "rājyavardhana", ["Rājyavardhana"], "king", "Son of Dama (Bhagavata 9.2.29).", "m"),
    B("sudhriti-dishta", "Sudhriti", "sudhṛti", ["Sudhṛti (son of Rājyavardhana)"], "king", "Son of Rājyavardhana (Bhagavata 9.2.29).", "m"),
    B("nara-dishta", "Nara", "nara", ["Nara (son of Sudhṛti)"], "king", "Son of Sudhṛti (Bhagavata 9.2.29).", "m"),
    B("kevala", "Kevala", "kevala", ["Kevala"], "king", "Son of Nara (Bhagavata 9.2.30).", "m"),
    B("dhundhuman", "Dhundhuman", "dhundhumān", ["Dhundhumān"], "king", "Son of Kevala (Bhagavata 9.2.30).", "m"),
    B("vegavan", "Vegavan", "vegavān", ["Vegavān"], "king", "Son of Dhundhumān (Bhagavata 9.2.30).", "m"),
    B("budha-dishta", "Budha", "budha", ["Budha (son of Vegavān)"], "king", "Son of Vegavān (Bhagavata 9.2.30).", "m"),
    B("trinabindu", "Trinabindu", "tṛṇabindu", ["Tṛṇabindu"], "king", "Son of Budha; king of the earth; married Alambuṣā; father of Ilavilā and Viśāla (Bhagavata 9.2.30-33).", "m"),
    B("alambusha", "Alambusha", "alambuṣā", ["Alambuṣā"], "apsara", "Apsaras who married Tṛṇabindu and bore Ilavilā (Bhagavata 9.2.31).", "f"),
    B("idavida", "Ilavila", "ilavilā", ["Ilavilā"], "human", "Daughter of Tṛṇabindu and Alambuṣā; mother of Kubera by Viśravas (Bhagavata 9.2.31-32).", "f"),
    B("vishravas", "Vishravas", "viśravas", ["Viśravas", "Viśravā"], "rishi", "Sage who begot Kubera in Ilavilā (Bhagavata 9.2.32).", "m"),
    B("kubera", "Kubera", "kubera", ["Kubera", "Kuvera", "Vaiśravaṇa"], "deva", "Son of Viśravas and Ilavilā; god of wealth (Bhagavata 9.2.32).", "m"),
    B("vishala", "Vishala", "viśāla", ["Viśāla"], "king", "Son of Tṛṇabindu; founded Vaiśālī (Bhagavata 9.2.33).", "m"),
    B("shunyabandhu", "Shunyabandhu", "śūnyabandhu", ["Śūnyabandhu"], "king", "Son of Tṛṇabindu (Bhagavata 9.2.33).", "m"),
    B("dhumraketu", "Dhumraketu", "dhūmraketu", ["Dhūmraketu"], "king", "Son of Tṛṇabindu (Bhagavata 9.2.33).", "m"),
    B("hemachandra", "Hemachandra", "hemacandra", ["Hemacandra"], "king", "Son of Viśāla (Bhagavata 9.2.34).", "m"),
    B("dhumraksha", "Dhumraksha", "dhūmrākṣa", ["Dhūmrākṣa"], "king", "Son of Hemacandra (Bhagavata 9.2.34).", "m"),
    B("samyama", "Samyama", "saṃyama", ["Saṃyama"], "king", "Son of Dhūmrākṣa; father of Devaja and Kṛśāśva (Bhagavata 9.2.34).", "m"),
    B("devaja", "Devaja", "devaja", ["Devaja"], "king", "Son of Saṃyama (Bhagavata 9.2.34).", "m"),
    B("krishashva-dishta", "Krishashva", "kṛśāśva", ["Kṛśāśva (son of Saṃyama)"], "king", "Son of Saṃyama; father of Somadatta (Bhagavata 9.2.34-35).", "m"),
    B("somadatta-dishta", "Somadatta", "somadatta", ["Somadatta (son of Kṛśāśva)"], "king", "Son of Kṛśāśva; performed aśvamedha sacrifices (Bhagavata 9.2.35).", "m"),

    # --- Narishyanta line (Bhagavata 9.2.19-21) ----------------------------
    B("citrasena-narishyanta", "Citrasena", "citrasena", ["Citrasena (son of Nariṣyanta)"], "king", "Son of Nariṣyanta (Bhagavata 9.2.19).", "m"),
    B("riksha-narishyanta", "Riksha", "ṛkṣa", ["Ṛkṣa (son of Citrasena)"], "king", "Son of Citrasena (Bhagavata 9.2.19).", "m"),
    B("midhvan", "Midhvan", "mīḍhvān", ["Mīḍhvān"], "king", "Son of Ṛkṣa (Bhagavata 9.2.19).", "m"),
    B("purna", "Purna", "pūrṇa", ["Pūrṇa"], "king", "Son of Mīḍhvān (Bhagavata 9.2.19).", "m"),
    B("indrasena", "Indrasena", "indrasena", ["Indrasena"], "king", "Son of Pūrṇa (Bhagavata 9.2.19).", "m"),
    B("vitihotra-narishyanta", "Vitihotra", "vītihotra", ["Vītihotra (son of Indrasena)"], "king", "Son of Indrasena (Bhagavata 9.2.20).", "m"),
    B("satyashrava", "Satyashrava", "satyaśravā", ["Satyaśravā"], "king", "Son of Vītihotra (Bhagavata 9.2.20).", "m"),
    B("urushrava", "Urushrava", "uruśravā", ["Uruśravā"], "king", "Son of Satyaśravā (Bhagavata 9.2.20).", "m"),
    B("devadatta", "Devadatta", "devadatta", ["Devadatta"], "king", "Son of Uruśravā (Bhagavata 9.2.20).", "m"),
    B("agniveshya", "Agniveshya", "agniveśya", ["Agniveśya", "Kānīna", "Jātūkarṇya"], "rishi", "Son of Devadatta; the fire-god himself, a celebrated sage (Bhagavata 9.2.21).", "m"),

    # --- Nabhaga (Manu's son) -> Ambarisha line (Bhagavata 9.4-9.6) --------
    B("ambarisha", "Ambarisha", "ambarīṣa", ["Ambarīṣa"], "king",
      "Son of Nābhāga (son of Manu); great devotee of Viṣṇu; father of Virūpa, Ketumān and Śambhu.", "m"),
    B("virupa", "Virupa", "virūpa", ["Virūpa"], "king", "Son of Ambarīṣa (Bhagavata 9.6.1).", "m"),
    B("ketuman", "Ketuman", "ketumān", ["Ketumān"], "king", "Son of Ambarīṣa (Bhagavata 9.6.1).", "m"),
    B("shambhu", "Shambhu", "śambhu", ["Śambhu"], "king", "Son of Ambarīṣa (Bhagavata 9.6.1).", "m"),
    B("prishadashva", "Prishadashva", "pṛṣadaśva", ["Pṛṣadaśva"], "king", "Son of Virūpa (Bhagavata 9.6.1).", "m"),
    B("rathitara", "Rathitara", "rathītara", ["Rathītara"], "king", "Son of Pṛṣadaśva; his sons were begotten by Aṅgirā (Bhagavata 9.6.1-3).", "m"),

    # --- Ramayana recension variant after Raghu (Ramayana 1.70.39-43, 2.110) ---
    B("pravriddha", "Pravriddha", "pravṛddha", ["Pravṛddha", "Kalmāṣapāda", "Saudāsa", "Purūṣādaka"], "king",
      "Son of Raghu in the Ramayana recension; also called Kalmāṣapāda, Saudāsa and Purūṣādaka (Ramayana 1.70.39-40, 2.110.28).", "m"),
    B("shankhana", "Shankhana", "śaṅkhaṇa", ["Śaṅkhaṇa", "Śaṅkhana", "Shankana"], "king",
      "Son of Kalmāṣapāda (Pravṛddha) in the Ramayana recension (Ramayana 1.70.39-40, 2.110.29).", "m"),
    B("sudarshana-raghu", "Sudarshana", "sudarśana", ["Sudarśana (son of Śaṅkhaṇa)"], "king",
      "Son of Śaṅkhaṇa in the Ramayana recension (Ramayana 1.70.40, 2.110.30).", "m"),
    B("agnivarna-raghu", "Agnivarna", "agnivarṇa", ["Agnivarṇa (son of Sudarśana)", "Agnivarsna"], "king",
      "Son of Sudarśana in the Ramayana recension (Ramayana 1.70.40, 2.110.30).", "m"),
    B("shighraga-raghu", "Shighraga", "śīghraga", ["Śīghraga", "Shiigraga", "Shiighraga"], "king",
      "Son of Agnivarṇa in the Ramayana recension (Ramayana 1.70.40-41, 2.110.30).", "m"),
    B("maru-raghu", "Maru", "maru", ["Maru (son of Śīghraga)"], "king",
      "Son of Śīghraga in the Ramayana recension (Ramayana 1.70.41, 2.110.31).", "m"),
    B("prashushruka", "Prashushruka", "praśuśruka", ["Praśuśruka", "Praśuśruva"], "king",
      "Son of Maru in the Ramayana recension (Ramayana 1.70.41, 2.110.31).", "m"),
    B("ambarisha-raghu", "Ambarisha", "ambarīṣa", ["Ambarīṣa (Ramayana recension)", "Ambariisha"], "king",
      "Son of Praśuśruka in the Ramayana recension (Ramayana 1.70.41, 2.110.31).", "m"),
    B("nahusha-raghu", "Nahusha", "nahuṣa", ["Nahuṣa (Ramayana recension)"], "king",
      "Son of Ambarīṣa in the Ramayana recension (Ramayana 1.70.42, 2.110.31).", "m"),
    B("yayati-raghu", "Yayati", "yayāti", ["Yayāti (Ramayana recension)", "Yayaati"], "king",
      "Son of Nahuṣa in the Ramayana recension (Ramayana 1.70.42, 2.110.31-33).", "m"),
    B("nabhaga-raghu", "Nabhaga", "nābhāga", ["Nābhāga (Ramayana recension)", "Naabhaaga"], "king",
      "Son of Yayāti in the Ramayana recension; father of Aja (Ramayana 1.70.42-43, 2.110.31-33).", "m"),
    B("kakutstha-bhagiratha", "Kakutstha", "kakutstha", ["Kakutstha (son of Bhagīratha)"], "king",
      "Son of Bhagīratha and father of Raghu in the Ramayana recension (Ramayana 1.70.39, 2.110.27).", "m"),
]

# ---------------------------------------------------------------------------
# Relations
# ---------------------------------------------------------------------------
RELS = []

# Primordial chain: Brahma -> Marichi -> Kashyapa -> Vivasvan -> Manu
f("brahma", "marici", "9.1.10")
r("brahma", "marici", "1.70.19-20")
f("marici", "kashyapa", "9.1.10")
r("marici", "kashyapa", "1.70.20")
f("kashyapa", "vivasvan", "9.1.10")
r("kashyapa", "vivasvan", "1.70.20")
M("aditi", "vivasvan", "Bhagavata 9.1.10")
SP("kashyapa", "aditi", "Bhagavata 9.1.10")
f("vivasvan", "vaivasvata-manu", "9.1.11")
M("samjna", "vaivasvata-manu", "Bhagavata 9.1.11")
SP("vivasvan", "samjna", "Bhagavata 9.1.11; Vishnu Purana 3.2.2")
F("vivasvan", "yama", "Vishnu Purana 3.2.2")
M("samjna", "yama", "Vishnu Purana 3.2.2")
F("vivasvan", "yamuna", "Vishnu Purana 3.2.2")
M("samjna", "yamuna", "Vishnu Purana 3.2.2")
SP("vivasvan", "chaya", "Vishnu Purana 3.2.3-4; Matsya Purana 11")
F("vivasvan", "savarni-manu", "Vishnu Purana 3.2.4")
M("chaya", "savarni-manu", "Vishnu Purana 3.2.4")
F("vivasvan", "shani", "Vishnu Purana 3.2.4")
M("chaya", "shani", "Vishnu Purana 3.2.4")
F("vivasvan", "tapati", "Vishnu Purana 3.2.4")
M("chaya", "tapati", "Vishnu Purana 3.2.4")
F("vivasvan", "vishti", "Matsya Purana 11")
M("chaya", "vishti", "Matsya Purana 11")
SP("vivasvan", "prabha", "Matsya Purana 11")
F("vivasvan", "nasatya", "Vishnu Purana 3.2.7; Matsya Purana 11")
M("samjna", "nasatya", "Vishnu Purana 3.2.7; Matsya Purana 11")
F("vivasvan", "dasra", "Vishnu Purana 3.2.7; Matsya Purana 11")
M("samjna", "dasra", "Vishnu Purana 3.2.7; Matsya Purana 11")
F("vivasvan", "revanta", "Vishnu Purana 3.2.7; Matsya Purana 11")
M("samjna", "revanta", "Vishnu Purana 3.2.7; Matsya Purana 11")
SIB("nasatya", "dasra", "Vishnu Purana 3.2.7; Matsya Purana 11")
SP("vaivasvata-manu", "shraddha-manu", "Bhagavata 9.1.11-12")

# Manu's children
for son, ref in [
    ("ikshvaku", "9.1.12"), ("nriga", "9.1.12"), ("sharyati", "9.1.12"), ("dishta", "9.1.12"),
    ("dhrishta", "9.1.12"), ("karushaka", "9.1.12"), ("narishyanta", "9.1.12"),
    ("prishadhra", "9.1.12"), ("nabhaga", "9.1.12"), ("kavi", "9.1.12"),
]:
    f("vaivasvata-manu", son, ref)
    M("shraddha-manu", son, f"Bhagavata {ref}")
f("vaivasvata-manu", "ila-manu", "9.1.16")
M("shraddha-manu", "ila-manu", "Bhagavata 9.1.14-16")
SP("budha", "ila-manu", "Bhagavata 9.1.34-35")
f("budha", "pururava", "9.1.35; 9.14.15")
M("ila-manu", "pururava", "Bhagavata 9.1.35; 9.14.15")
f("ila-manu", "utkala", "9.1.41")
f("ila-manu", "gaya", "9.1.41")
f("ila-manu", "vimala", "9.1.41")

# Ikshvaku line (Bhagavata 9.6-9.12)
f("ikshvaku", "vikukshi", "9.6.4, 9.6.11")
f("ikshvaku", "nimi", "9.6.4")
f("ikshvaku", "dandaka", "9.6.4")
f("vikukshi", "puranjaya", "9.6.11-12")
f("puranjaya", "anena", "9.6.20")
f("anena", "prithu-anena", "9.6.20")
f("prithu-anena", "vishvagandhi", "9.6.20")
f("vishvagandhi", "chandra-ikshvaku", "9.6.20")
f("chandra-ikshvaku", "yuvanashva-chandra", "9.6.20")
f("yuvanashva-chandra", "shravasta", "9.6.21")
f("shravasta", "brihadashva", "9.6.21")
f("brihadashva", "kuvalayashva", "9.6.21")
f("kuvalayashva", "dridhashva", "9.6.23-24")
f("kuvalayashva", "kapilashva", "9.6.23-24")
f("kuvalayashva", "bhadrashva", "9.6.23-24")
f("dridhashva", "haryashva", "9.6.24")
f("haryashva", "nikumbha", "9.6.24")
f("nikumbha", "bahulashva", "9.6.25")
f("bahulashva", "krishashva", "9.6.25")
f("krishashva", "senajit", "9.6.25")
f("senajit", "yuvanashva-senajit", "9.6.25")
f("yuvanashva-senajit", "mandhatri", "9.6.30-33")
SP("mandhatri", "bindumati", "Bhagavata 9.6.38")
f("mandhatri", "purukutsa", "9.6.38")
M("bindumati", "purukutsa", "Bhagavata 9.6.38")
f("mandhatri", "ambarisha-mandhatri", "9.6.38")
M("bindumati", "ambarisha-mandhatri", "Bhagavata 9.6.38")
f("mandhatri", "mucukunda", "9.6.38")
M("bindumati", "mucukunda", "Bhagavata 9.6.38")
f("purukutsa", "trasaddasyu", "9.7.4")
f("trasaddasyu", "anaranya", "9.7.4")
f("anaranya", "haryashva-anaranya", "9.7.4")
f("haryashva-anaranya", "praruna", "9.7.4")
f("praruna", "tribandhana", "9.7.4")
f("tribandhana", "trishanku", "9.7.5")
f("trishanku", "harishchandra", "9.7.7")
f("harishchandra", "rohita", "9.7.9-16")
f("rohita", "harita", "9.8.1")
f("harita", "champa", "9.8.1")
f("champa", "sudeva", "9.8.1")
f("sudeva", "vijaya", "9.8.1")
f("vijaya", "bharuka", "9.8.2")
f("bharuka", "vrika", "9.8.2")
f("vrika", "bahuka", "9.8.2")
f("bahuka", "sagara", "9.8.3-4")
SP("sagara", "sumati-sagara", "Bhagavata 9.8.8")
SP("sagara", "keshini", "Bhagavata 9.8.14")
M("keshini", "asamanjas", "Bhagavata 9.8.14")
f("sagara", "asamanjas", "9.8.14")
f("asamanjas", "amshuman", "9.8.14")
f("amshuman", "dilipa", "9.9.2")
f("dilipa", "bhagiratha", "9.9.2")
f("bhagiratha", "shruta", "9.9.16")
f("shruta", "nabha", "9.9.16")
f("nabha", "sindhudvipa", "9.9.16")
f("sindhudvipa", "ayutayu", "9.9.16")
f("ayutayu", "rituparna", "9.9.16")
f("rituparna", "sarvakama", "9.9.16-18")
f("sarvakama", "sudasa", "9.9.18")
f("sudasa", "saudasa", "9.9.18")
SP("saudasa", "madayanti", "Bhagavata 9.9.38")
f("vasishtha", "ashmaka", "9.9.38")
M("madayanti", "ashmaka", "Bhagavata 9.9.39")
f("saudasa", "ashmaka", "9.9.38-39")
f("ashmaka", "balika", "9.9.40")
f("balika", "dasharatha-aikshvaku", "9.9.41")
f("dasharatha-aikshvaku", "aidavidi", "9.9.41")
f("aidavidi", "vishvasaha", "9.9.41")
f("vishvasaha", "khatvanga", "9.9.41")
f("khatvanga", "dirghabahu", "9.10.1")
f("dirghabahu", "raghu", "9.10.1")
f("raghu", "aja", "9.10.1")
f("aja", "dasharatha", "9.10.1")
r("aja", "dasharatha", "1.70.43")

# Dasharatha's family
SP("dasharatha", "kausalya", "Ramayana 1.18.12; Bhagavata 9.10.45-47")
SP("dasharatha", "kaikeyi", "Ramayana 1.18.13; Bhagavata 9.10.45-47")
SP("dasharatha", "sumitra", "Ramayana 1.18.11-14; Bhagavata 9.10.45-47")
f("dasharatha", "rama", "9.10.2")
M("kausalya", "rama", "Ramayana 1.18.12, 1.18.21-22")
f("dasharatha", "bharata", "9.10.2")
M("kaikeyi", "bharata", "Ramayana 1.18.13, 1.18.21-22")
f("dasharatha", "lakshmana", "9.10.2")
M("sumitra", "lakshmana", "Ramayana 1.18.14, 1.18.21-22")
f("dasharatha", "shatrughna", "9.10.2")
M("sumitra", "shatrughna", "Ramayana 1.18.14, 1.18.21-22")
f("dasharatha", "shanta", "9.23.7")
SIB("rama", "bharata", "Ramayana 1.18.12-14")
SIB("rama", "lakshmana", "Ramayana 1.18.12-14")
SIB("rama", "shatrughna", "Ramayana 1.18.12-14")
SIB("bharata", "lakshmana", "Ramayana 1.18.12-14")
SIB("bharata", "shatrughna", "Ramayana 1.18.12-14")
SIB("lakshmana", "shatrughna", "Ramayana 1.18.14")
SP("rama", "sita", "Ramayana 1.73.25-27; Bhagavata 9.10.35")
f("rama", "lava", "9.11.11")
M("sita", "lava", "Bhagavata 9.11.11")
f("rama", "kusha", "9.11.11")
M("sita", "kusha", "Bhagavata 9.11.11")
SIB("lava", "kusha", "Bhagavata 9.11.11")
SP("lakshmana", "urmiila", "Ramayana 1.71.20-21, 1.73.30")
SP("bharata", "mandavi", "Ramayana 1.72.11, 1.73.31-32")
SP("shatrughna", "shrutakirti", "Ramayana 1.72.11, 1.73.32-33")
f("lakshmana", "angada-lakshmana", "9.11.12")
f("lakshmana", "citraketu-lakshmana", "9.11.12")
f("bharata", "taksha", "9.11.12")
f("bharata", "pushkala", "9.11.12")
f("shatrughna", "subahu-shatrughna", "9.11.13")
f("shatrughna", "shrutasena-shatrughna", "9.11.13")

# Kusha's line (Bhagavata 9.12)
kusha_chain = [
    ("kusha", "atithi", "9.12.1"), ("atithi", "nishadha", "9.12.1"), ("nishadha", "nabha-kusha", "9.12.1"),
    ("nabha-kusha", "pundarika", "9.12.1"), ("pundarika", "kshemadhanva", "9.12.1"),
    ("kshemadhanva", "devanika", "9.12.2"), ("devanika", "aniha", "9.12.2"),
    ("aniha", "pariyatra", "9.12.2"), ("pariyatra", "balasthala", "9.12.2"),
    ("balasthala", "vajranabha", "9.12.2"), ("vajranabha", "sagana", "9.12.3"),
    ("sagana", "vidhriti", "9.12.3"), ("vidhriti", "hiranyanabha", "9.12.3"),
    ("hiranyanabha", "pushpa-kusha", "9.12.5"), ("pushpa-kusha", "dhruvasandhi-kusha", "9.12.5"),
    ("dhruvasandhi-kusha", "sudarshana-kusha", "9.12.5"), ("sudarshana-kusha", "agnivarna-kusha", "9.12.5"),
    ("agnivarna-kusha", "shighra", "9.12.5"), ("shighra", "maru-kusha", "9.12.5"),
    ("maru-kusha", "prasushruta", "9.12.7"), ("prasushruta", "sandhi", "9.12.7"),
    ("sandhi", "amarshana", "9.12.7"), ("amarshana", "mahasvan", "9.12.7"),
    ("mahasvan", "vishvabahu", "9.12.7"), ("vishvabahu", "prasenajit-kusha", "9.12.8"),
    ("prasenajit-kusha", "takshaka-kusha", "9.12.8"), ("takshaka-kusha", "brihadbala", "9.12.8"),
    ("brihadbala", "brihadrana", "9.12.9"), ("brihadrana", "urukriya", "9.12.10"),
    ("urukriya", "vatsavriddha", "9.12.10"), ("vatsavriddha", "prativyoma", "9.12.10"),
    ("prativyoma", "bhanu-kusha", "9.12.10"), ("bhanu-kusha", "divaka", "9.12.10"),
    ("divaka", "sahadeva-kusha", "9.12.11"), ("sahadeva-kusha", "brihadashva-kusha", "9.12.11"),
    ("brihadashva-kusha", "bhanuman-kusha", "9.12.11"), ("bhanuman-kusha", "pratikashva", "9.12.11"),
    ("pratikashva", "supratika", "9.12.11"), ("supratika", "marudeva", "9.12.12"),
    ("marudeva", "sunakshatra", "9.12.12"), ("sunakshatra", "pushkara-kusha", "9.12.12"),
    ("pushkara-kusha", "antariksha", "9.12.12"), ("antariksha", "sutapa-kusha", "9.12.12"),
    ("sutapa-kusha", "amitrajit", "9.12.12"), ("amitrajit", "brihadraja", "9.12.13"),
    ("brihadraja", "barhi", "9.12.13"), ("barhi", "kritanjaya", "9.12.13"),
    ("kritanjaya", "rananjaya", "9.12.13"), ("rananjaya", "sanjaya-kusha", "9.12.14"),
    ("sanjaya-kusha", "shakya", "9.12.14"), ("shakya", "shuddhoda", "9.12.14"),
    ("shuddhoda", "langala", "9.12.14"), ("langala", "prasenajit-kusha2", "9.12.14"),
    ("prasenajit-kusha2", "kshudraka", "9.12.14"), ("kshudraka", "ranaka", "9.12.15"),
    ("ranaka", "suratha-kusha", "9.12.15"), ("suratha-kusha", "sumitra-kusha", "9.12.15-16"),
]
for a, b, ref in kusha_chain:
    f(a, b, ref)

# Mithila line (Bhagavata 9.13)
f("nimi", "janaka-vaideha", "9.13.12-13")
r("nimi", "mithi", "1.71.4")
r("mithi", "janaka-vaideha", "1.71.4")
mithila_chain = [
    ("janaka-vaideha", "udavasu", "9.13.14"), ("udavasu", "nandivardhana", "9.13.14"),
    ("nandivardhana", "suketu", "9.13.14"), ("suketu", "devarata", "9.13.14"),
    ("devarata", "brihadratha-mithila", "9.13.15"), ("brihadratha-mithila", "mahavirya", "9.13.15"),
    ("mahavirya", "sudhriti", "9.13.15"), ("sudhriti", "dhrishtaketu-mithila", "9.13.15"),
    ("dhrishtaketu-mithila", "haryashva-mithila", "9.13.15"), ("haryashva-mithila", "maru-mithila", "9.13.15"),
    ("maru-mithila", "pratipaka", "9.13.16"), ("pratipaka", "kritaratha", "9.13.16"),
    ("kritaratha", "devamidha-mithila", "9.13.16"), ("devamidha-mithila", "vishruta", "9.13.16"),
    ("vishruta", "mahadhriti", "9.13.16"), ("mahadhriti", "kritirata", "9.13.17"),
    ("kritirata", "maharoma", "9.13.17"), ("maharoma", "svarnaroma", "9.13.17"),
    ("svarnaroma", "hrasvaroma", "9.13.17"), ("hrasvaroma", "shiradhvaja", "9.13.18"),
    ("shiradhvaja", "sita", "9.13.18"), ("shiradhvaja", "kushadhvaja", "9.13.19"),
    ("kushadhvaja", "dharmadhvaja", "9.13.19"), ("dharmadhvaja", "kritadhvaja", "9.13.19"),
    ("dharmadhvaja", "mitadhvaja", "9.13.19"), ("kritadhvaja", "keshidhvaja", "9.13.20"),
    ("mitadhvaja", "khandikya", "9.13.20"), ("keshidhvaja", "bhanuman-mithila", "9.13.21"),
    ("bhanuman-mithila", "shatadyumna", "9.13.21"), ("shatadyumna", "shuci", "9.13.22"),
    ("shuci", "sanadvaja", "9.13.22"), ("sanadvaja", "urjaketu", "9.13.22"),
    ("urjaketu", "aja-mithila", "9.13.22"), ("aja-mithila", "purujit-mithila", "9.13.22"),
    ("purujit-mithila", "arishtanemi", "9.13.23"), ("arishtanemi", "shrutayu-mithila", "9.13.23"),
    ("shrutayu-mithila", "suparshvaka", "9.13.23"), ("suparshvaka", "citraratha-mithila", "9.13.23"),
    ("citraratha-mithila", "kshemadhi", "9.13.23"), ("kshemadhi", "samaratha", "9.13.24"),
    ("samaratha", "satyaratha", "9.13.24"), ("satyaratha", "upaguru", "9.13.24"),
    ("upaguru", "upagupta", "9.13.24"), ("upagupta", "vasvananta", "9.13.25"),
    ("vasvananta", "yuyudha", "9.13.25"), ("yuyudha", "subhashana", "9.13.25"),
    ("subhashana", "shruta-mithila", "9.13.25"), ("shruta-mithila", "jaya-mithila", "9.13.25"),
    ("jaya-mithila", "vijaya-mithila", "9.13.25"), ("vijaya-mithila", "rita", "9.13.25"),
    ("rita", "shunaka", "9.13.26"), ("shunaka", "vitahavya", "9.13.26"),
    ("vitahavya", "dhriti-mithila", "9.13.26"), ("dhriti-mithila", "bahulashva-mithila", "9.13.26"),
    ("bahulashva-mithila", "kriti-mithila", "9.13.26"), ("kriti-mithila", "mahavashi", "9.13.26"),
]
for a, b, ref in mithila_chain:
    f(a, b, ref)
# Ramayana 1.71 variants for the Mithila line
r("hrasvaroma", "kushadhvaja", "1.71.13-14")
r("hrasvaroma", "shiradhvaja", "1.71.13-14")
r("shiradhvaja", "urmiila", "1.71.1-21")
r("kushadhvaja", "mandavi", "1.72.5-11")
r("kushadhvaja", "shrutakirti", "1.72.5-11")

# Nriga line
for a, b, ref in [
    ("nriga", "sumati-nriga", "9.2.17"), ("sumati-nriga", "bhutajyoti", "9.2.17"),
    ("bhutajyoti", "vasu-nriga", "9.2.17"), ("vasu-nriga", "pratika", "9.2.18"),
    ("pratika", "oghavan", "9.2.18"), ("oghavan", "oghavan-2", "9.2.18"),
    ("oghavan-2", "oghavati", "9.2.18"),
]:
    f(a, b, ref)

# Sharyati line
f("sharyati", "sukanya", "9.3.2")
f("sharyati", "uttanabarhi", "9.3.27")
f("sharyati", "anarta", "9.3.27")
f("sharyati", "bhurishena", "9.3.27")
SP("chyavana", "sukanya", "Bhagavata 9.3.9")
f("anarta", "revata", "9.3.27")
f("revata", "kakudmi", "9.3.28")
f("kakudmi", "revati", "9.3.29")
SP("balarama", "revati", "Bhagavata 9.3.29-36; Vishnu Purana 4.15.20")

# Dishta line
for a, b, ref in [
    ("dishta", "nabhaga-dishta", "9.2.23"), ("nabhaga-dishta", "bhalandana", "9.2.23"),
    ("bhalandana", "vatsapriti", "9.2.23"), ("vatsapriti", "pramshu", "9.2.23"),
    ("pramshu", "pramati", "9.2.24"), ("pramati", "khanitra", "9.2.24"),
    ("khanitra", "cakshusha", "9.2.24"), ("cakshusha", "vimshavati", "9.2.24"),
    ("vimshavati", "rambha", "9.2.25"), ("rambha", "khaninetra", "9.2.25"),
    ("khaninetra", "karandhama", "9.2.25"), ("karandhama", "avikshit", "9.2.26"),
    ("avikshit", "marutta", "9.2.26"), ("marutta", "dama", "9.2.29"),
    ("dama", "rajyavardhana", "9.2.29"), ("rajyavardhana", "sudhriti-dishta", "9.2.29"),
    ("sudhriti-dishta", "nara-dishta", "9.2.29"), ("nara-dishta", "kevala", "9.2.30"),
    ("kevala", "dhundhuman", "9.2.30"), ("dhundhuman", "vegavan", "9.2.30"),
    ("vegavan", "budha-dishta", "9.2.30"), ("budha-dishta", "trinabindu", "9.2.30"),
    ("trinabindu", "vishala", "9.2.33"), ("trinabindu", "shunyabandhu", "9.2.33"),
    ("trinabindu", "dhumraketu", "9.2.33"), ("trinabindu", "idavida", "9.2.31"),
    ("vishala", "hemachandra", "9.2.34"), ("hemachandra", "dhumraksha", "9.2.34"),
    ("dhumraksha", "samyama", "9.2.34"), ("samyama", "devaja", "9.2.34"),
    ("samyama", "krishashva-dishta", "9.2.34"), ("krishashva-dishta", "somadatta-dishta", "9.2.35"),
]:
    f(a, b, ref)
SP("trinabindu", "alambusha", "Bhagavata 9.2.31")
M("alambusha", "idavida", "Bhagavata 9.2.31")
SP("vishravas", "idavida", "Bhagavata 9.2.32")
f("vishravas", "kubera", "9.2.32")
M("idavida", "kubera", "Bhagavata 9.2.32")

# Narishyanta line
for a, b, ref in [
    ("narishyanta", "citrasena-narishyanta", "9.2.19"), ("citrasena-narishyanta", "riksha-narishyanta", "9.2.19"),
    ("riksha-narishyanta", "midhvan", "9.2.19"), ("midhvan", "purna", "9.2.19"),
    ("purna", "indrasena", "9.2.19"), ("indrasena", "vitihotra-narishyanta", "9.2.20"),
    ("vitihotra-narishyanta", "satyashrava", "9.2.20"), ("satyashrava", "urushrava", "9.2.20"),
    ("urushrava", "devadatta", "9.2.20"), ("devadatta", "agniveshya", "9.2.21"),
]:
    f(a, b, ref)

# Nabhaga (Manu's son) -> Ambarisha line
f("nabhaga", "ambarisha", "9.4.13")
f("ambarisha", "virupa", "9.6.1")
f("ambarisha", "ketuman", "9.6.1")
f("ambarisha", "shambhu", "9.6.1")
f("virupa", "prishadashva", "9.6.1")
f("prishadashva", "rathitara", "9.6.1")

# Ramayana recension variant after Raghu (Ramayana 1.70.39-43, 2.110.27-33)
r("raghu", "pravriddha", "1.70.39")
r("pravriddha", "shankhana", "1.70.39")
r("shankhana", "sudarshana-raghu", "1.70.40")
r("sudarshana-raghu", "agnivarna-raghu", "1.70.40")
r("agnivarna-raghu", "shighraga-raghu", "1.70.40-41")
r("shighraga-raghu", "maru-raghu", "1.70.40-41")
r("maru-raghu", "prashushruka", "1.70.40-41")
r("prashushruka", "ambarisha-raghu", "1.70.40-41")
r("ambarisha-raghu", "nahusha-raghu", "1.70.42")
r("nahusha-raghu", "yayati-raghu", "1.70.42")
r("yayati-raghu", "nabhaga-raghu", "1.70.42")
r("nabhaga-raghu", "aja", "1.70.43")
r("bhagiratha", "kakutstha-bhagiratha", "1.70.39")
r("kakutstha-bhagiratha", "raghu", "1.70.39")
