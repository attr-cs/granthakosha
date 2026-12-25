"""Normalization gazetteers for lineage extraction.

These lists are used only to (a) recognize well-known names in suffix patterns
like "Sankaracharya Bhashya" and (b) normalize spelling variants to one display
name / key.  Unknown names are kept exactly as extracted from the source title.
Canonical ids come from data/canon/{works,persons}.yaml when present.
"""

PERSON_GAZETTEER: dict[str, dict] = {
    "shankara": {"display": "Shankara", "commentator": True, "aliases": [
        "shankara", "sankara", "shankaracharya", "sankaracharya", "sankaracarya", "shankaracarya",
        "sankarakarya", "shankarakarya", "sankara acharya", "shankara acharya", "sri sankara",
        "sri shankara", "sankarabhagavatpada", "shankarabhagavatpada", "sankaracharyaji",
        "shankaracharyaji", "adi shankara", "adi sankara", "adi shankaracharya", "adi sankaracharya",
        "shankar", "sankar", "shankara bhagavatpada", "sankara bhagavatpada", "sri shankaracharya",
        "sri sankaracharya", "shri shankaracharya", "shri sankaracharya",
        "शंकर", "शंकराचार्य", "शांकर", "शांकराचार्य", "शाङ्कर", "शाङ्कराचार्य", "आदि शंकराचार्य",
        "आदिशंकराचार्य", "श्री शंकराचार्य", "श्रीशंकराचार्य",
    ]},
    "ramanuja": {"display": "Ramanuja", "commentator": True, "aliases": [
        "ramanuja", "ramanujacharya", "ramanujacarya", "ramanuja acharya", "sri ramanuja",
        "shri ramanuja", "bhagavad ramanuja", "bhagavad ramanujacharya", "bhagavath ramanuja",
        "bhagavath ramanujacharya", "emperumanar",
        "रामानुज", "रामानुजाचार्य", "श्रीरामानुज", "श्री रामानुज",
    ]},
    "madhva": {"display": "Madhva", "commentator": True, "aliases": [
        "madhva", "madhvacharya", "madhvacarya", "madhavacharya", "madhavacarya", "anandatirtha",
        "ananda tirtha", "purnaprajna", "purna prajna", "sri madhva", "sri madhvacharya",
        "madhva acharya", "माध्व", "माध्वाचार्य", "मध्वाचार्य", "मध्व", "आनन्दतीर्थ", "पूर्णप्रज्ञ",
    ]},
    "sayana": {"display": "Sayana", "commentator": True, "aliases": [
        "sayana", "sayanacharya", "sayanacarya", "sayana madhava", "sayanarya", "sayan",
        "सायण", "सायणाचार्य", "सायण माधव",
    ]},
    "sridhara": {"display": "Sridhara Swami", "commentator": True, "aliases": [
        "sridhara", "sridhara swami", "sridharaswami", "sridhara svami", "sridhar swami",
        "sridharasvami", "sridhara swamiji", "श्रीधर", "श्रीधर स्वामी", "श्रीधरस्वामी",
    ]},
    "abhinavagupta": {"display": "Abhinavagupta", "commentator": True, "aliases": [
        "abhinavagupta", "abhinava gupta", "abhinav gupta", "अभिनवगुप्त", "अभिनव गुप्त",
    ]},
    "vallabha": {"display": "Vallabha", "commentator": True, "aliases": [
        "vallabha", "vallabhacharya", "vallabhacarya", "vallabha acharya", "sri vallabha",
        "वल्लभ", "वल्लभाचार्य",
    ]},
    "nimbarka": {"display": "Nimbarka", "commentator": True, "aliases": [
        "nimbarka", "nimbarkacharya", "nimbarkacarya", "nimbaditya", "निम्बार्क", "निम्बार्काचार्य",
    ]},
    "vedanta-desika": {"display": "Vedanta Desika", "commentator": True, "aliases": [
        "vedanta desika", "vedantadesika", "vedanta deshika", "vedantadeshika", "vedanta desikan",
        "vedantadesikan", "venkatanatha", "venkata natha", "vedantadeshikacharya venkatanatha",
        "वेदान्तदेशिक", "वेदांत देशिक",
    ]},
    "madhusudana-saraswati": {"display": "Madhusudana Saraswati", "commentator": True, "aliases": [
        "madhusudana saraswati", "madhusudana sarasvati", "madhusudan saraswati", "madhusudana",
        "madhusudan", "मधुसूदन सरस्वती", "मधुसूदन",
    ]},
    "baladeva-vidyabhushana": {"display": "Baladeva Vidyabhushana", "commentator": True, "aliases": [
        "baladeva vidyabhushana", "baladeva vidyabhusana", "baladeva", "baladev",
        "बलदेव", "बलदेव विद्याभूषण",
    ]},
    "vijnanabhikshu": {"display": "Vijnanabhikshu", "commentator": True, "aliases": [
        "vijnanabhikshu", "vijnana bhikshu", "vijnanabhiksu", "vijnana bhiksu",
        "विज्ञानभिक्षु", "विज्ञान भिक्षु",
    ]},
    "medhatithi": {"display": "Medhatithi", "commentator": True, "aliases": [
        "medhatithi", "medhatithin", "मेधातिथि",
    ]},
    "dharmottara": {"display": "Dharmottara", "commentator": True, "aliases": [
        "dharmottara", "dharmottar", "धर्मोत्तर",
    ]},
    "mahidhara": {"display": "Mahidhara", "commentator": True, "aliases": [
        "mahidhara", "mahidhar", "महीधर",
    ]},
    "uvvata": {"display": "Uvvata", "commentator": True, "aliases": [
        "uvvata", "uvata", "ubbata", "uvvat", "उव्वट",
    ]},
    "kulluka": {"display": "Kulluka", "commentator": True, "aliases": [
        "kulluka", "kullukabhatta", "kulluka bhatta", "kulluk", "कुल्लूक", "कुल्लूकभट्ट",
    ]},
    "govindaraja": {"display": "Govindaraja", "commentator": True, "aliases": [
        "govindaraja", "govindaraj", "गोविन्दराज", "गोविंदराज",
    ]},
    "nilakantha": {"display": "Nilakantha", "commentator": True, "aliases": [
        "nilakantha", "nilkantha", "nilakanth", "neelakantha", "neelkanth", "neelakanth",
        "नीलकण्ठ", "नीलकंठ",
    ]},
    "appayya-dikshita": {"display": "Appayya Dikshita", "commentator": True, "aliases": [
        "appayya dikshita", "appayya diksita", "appaya dikshita", "appayya", "अप्पय्य दीक्षित",
    ]},
    "nagesha-bhatta": {"display": "Nagesha Bhatta", "commentator": True, "aliases": [
        "nagesha bhatta", "nagesa bhatta", "nageshabhatta", "नागेश भट्ट", "नागेशभट्ट",
    ]},
    "haradatta": {"display": "Haradatta", "commentator": True, "aliases": [
        "haradatta", "haradatt", "हरदत्त",
    ]},
    "mitra-mishra": {"display": "Mitra Mishra", "commentator": True, "aliases": [
        "mitra mishra", "mitramishra", "मित्र मिश्र",
    ]},
    "raghunatha": {"display": "Raghunatha", "commentator": True, "aliases": [
        "raghunatha", "raghunath", "रघुनाथ",
    ]},
    "gadadhara": {"display": "Gadadhara", "commentator": True, "aliases": [
        "gadadhara", "gadadhar", "गदाधर",
    ]},
    "jagannatha": {"display": "Jagannatha", "commentator": True, "aliases": [
        "jagannatha", "jagannath", "जगन्नाथ",
    ]},
    "visvanatha": {"display": "Visvanatha", "commentator": True, "aliases": [
        "visvanatha", "vishvanatha", "viswanatha", "विश्वनाथ",
    ]},
    "jiva-goswami": {"display": "Jiva Goswami", "commentator": True, "aliases": [
        "jiva goswami", "jivagoswami", "jiva gosvami", "जीव गोस्वामी",
    ]},
    "rupa-goswami": {"display": "Rupa Goswami", "commentator": True, "aliases": [
        "rupa goswami", "rupagoswami", "rupa gosvami", "रूप गोस्वामी",
    ]},
    "sanatana-goswami": {"display": "Sanatana Goswami", "commentator": True, "aliases": [
        "sanatana goswami", "sanatanagoswami", "sanatana gosvami", "सनातन गोस्वामी",
    ]},
    "srinatha": {"display": "Srinatha", "commentator": True, "aliases": [
        "srinatha", "srinath", "श्रीनाथ",
    ]},
    "ramananda": {"display": "Ramananda", "commentator": True, "aliases": [
        "ramananda", "ramanand", "रामानन्द", "रामानंद",
    ]},
    "kesava-kashmiri": {"display": "Kesava Kashmiri", "commentator": True, "aliases": [
        "kesava kashmiri", "kesavakashmiri", "kesava kasmiri", "केशव कश्मीरी",
    ]},
    "ksemaraja": {"display": "Ksemaraja", "commentator": True, "aliases": [
        "ksemaraja", "kshemaraja", "ksemaraj", "क्षेमराज",
    ]},
    "utpaladeva": {"display": "Utpaladeva", "commentator": True, "aliases": [
        "utpaladeva", "utpala deva", "उत्पलदेव",
    ]},
    "somananda": {"display": "Somananda", "commentator": True, "aliases": [
        "somananda", "सोमानन्द",
    ]},
    "bhatta-narayana": {"display": "Bhatta Narayana", "commentator": True, "aliases": [
        "bhatta narayana", "bhattanarayana", "भट्ट नारायण",
    ]},
    "bhattoji-dikshita": {"display": "Bhattoji Dikshita", "commentator": True, "aliases": [
        "bhattoji dikshita", "bhattoji diksita", "bhattojidikshita", "भट्टोजी दीक्षित",
    ]},
    "varadaraja": {"display": "Varadaraja", "commentator": True, "aliases": [
        "varadaraja", "varadaraj", "वरदराज",
    ]},
    "mahadeva": {"display": "Mahadeva", "commentator": True, "aliases": [
        "mahadeva", "mahadev", "महादेव",
    ]},
    "skandaswami": {"display": "Skandaswami", "commentator": True, "aliases": [
        "skandaswami", "skanda swami", "skandasvami", "स्कन्दस्वामी",
    ]},
    "narayana": {"display": "Narayana", "commentator": True, "aliases": [
        "narayana", "narayan", "नारायण",
    ]},
    "vacaspati-mishra": {"display": "Vacaspati Mishra", "commentator": True, "aliases": [
        "vacaspati mishra", "vachaspati mishra", "vacaspatimishra", "vachaspatimishra",
        "vachaspati misra", "वाचस्पति मिश्र",
    ]},
    "ishvarakrishna": {"display": "Ishvarakrishna", "commentator": True, "aliases": [
        "ishvarakrishna", "isvarakrishna", "iswara krishna", "ishwara krishna", "isvara krsna",
        "ईश्वरकृष्ण",
    ]},
    "kapila": {"display": "Kapila", "commentator": False, "aliases": ["kapila", "कपिल"]},
    "patanjali": {"display": "Patanjali", "commentator": True, "aliases": [
        "patanjali", "patanjal", "पतञ्जलि", "पतंजलि",
    ]},
    "panini": {"display": "Panini", "commentator": False, "aliases": ["panini", "पाणिनि"]},
    "valmiki": {"display": "Valmiki", "commentator": False, "aliases": [
        "valmiki", "valmik", "वाल्मीकि", "वाल्मीकी",
    ]},
    "vyasa": {"display": "Vyasa", "commentator": False, "aliases": [
        "vyasa", "vyas", "veda vyasa", "vedavyasa", "krishna dwaipayana", "krishna dvaipayana",
        "krishna dwaipayana vyasa", "krishna dvaipayana vyasa", "krisna dwaipayana vyasa",
        "dwaipayana", "dvaipayana", "व्यास", "वेदव्यास", "कृष्ण द्वैपायन", "कृष्णद्वैपायन",
    ]},
    "tulsidas": {"display": "Tulsidas", "commentator": False, "aliases": [
        "tulsidas", "tulsi das", "tulsi dasa", "tulasidas", "tulsi", "तुलसीदास", "तुलसी दास",
    ]},
    "surdas": {"display": "Surdas", "commentator": False, "aliases": [
        "surdas", "sur das", "soordas", "सूरदास",
    ]},
    "mirabai": {"display": "Mirabai", "commentator": False, "aliases": [
        "mirabai", "meera", "meerabai", "mira bai", "मीराबाई", "मीरा",
    ]},
    "kabir": {"display": "Kabir", "commentator": False, "aliases": ["kabir", "कबीर"]},
    "chaitanya": {"display": "Chaitanya", "commentator": False, "aliases": [
        "chaitanya", "caitanya", "chaitanya mahaprabhu", "चैतन्य", "चैतन्य महाप्रभु",
    ]},
    "raghunatha-dasa-goswami": {"display": "Raghunatha Dasa Goswami", "commentator": False, "aliases": [
        "raghunatha dasa goswami", "raghunathadasagosvami", "raghunathadasa goswami",
        "raghunatha dasa gosvami", "raghunathadasagoswami", "रघुनाथदासगोस्वामी",
    ]},
    "kalidasa": {"display": "Kalidasa", "commentator": False, "aliases": [
        "kalidasa", "kalidas", "कालिदास", "कालिदासः",
    ]},
    "manu": {"display": "Manu", "commentator": False, "aliases": ["manu", "मनु"]},
    "yajnavalkya": {"display": "Yajnavalkya", "commentator": False, "aliases": [
        "yajnavalkya", "yajnyavalkya", "याज्ञवल्क्य",
    ]},
    "sandilya": {"display": "Sandilya", "commentator": False, "aliases": [
        "sandilya", "shandilya", "साण्डिल्य", "शाण्डिल्य",
    ]},
    "tilak": {"display": "Bal Gangadhar Tilak", "commentator": False, "aliases": [
        "tilak", "bal gangadhar tilak", "balgangadhar tilak", "b g tilak", "bg tilak",
        "lokmanya tilak", "lokamanya tilak", "बाल गंगाधर तिलक", "तिलक", "लोकमान्य तिलक",
    ]},
    "vivekananda": {"display": "Swami Vivekananda", "commentator": False, "aliases": [
        "vivekananda", "swami vivekananda", "vivekanand", "विवेकानन्द", "विवेकानंद", "स्वामी विवेकानन्द",
    ]},
    "prabhupada": {"display": "A.C. Bhaktivedanta Swami Prabhupada", "commentator": False, "aliases": [
        "prabhupada", "a c bhaktivedanta swami prabhupada", "bhaktivedanta swami prabhupada",
        "bhaktivedanta", "bhaktivedanta swami", "a c bhaktivedanta", "प्रभुपाद",
    ]},
    "dayananda-saraswati": {"display": "Dayananda Saraswati", "commentator": False, "aliases": [
        "dayananda saraswati", "dayanand saraswati", "swami dayananda", "dayananda",
        "dayanand", "दयानन्द सरस्वती", "दयानंद सरस्वती",
    ]},
    "aurobindo": {"display": "Sri Aurobindo", "commentator": False, "aliases": [
        "aurobindo", "sri aurobindo", "aravinda", "अरविन्द", "श्री अरविन्द",
    ]},
    "ramana-maharshi": {"display": "Ramana Maharshi", "commentator": False, "aliases": [
        "ramana maharshi", "ramana maharsi", "ramana", "रमण महर्षि",
    ]},
    "sivananda": {"display": "Sivananda", "commentator": False, "aliases": [
        "sivananda", "swami sivananda", "सिवानन्द",
    ]},
    "chinmayananda": {"display": "Chinmayananda", "commentator": False, "aliases": [
        "chinmayananda", "swami chinmayananda", "चिन्मयानन्द",
    ]},
    "gandhi": {"display": "M.K. Gandhi", "commentator": False, "aliases": [
        "gandhi", "m k gandhi", "mahatma gandhi", "mohandas karamchand gandhi", "महात्मा गांधी", "गांधी",
    ]},
    "radhakrishnan": {"display": "S. Radhakrishnan", "commentator": False, "aliases": [
        "radhakrishnan", "s radhakrishnan", "sarvepalli radhakrishnan", "राधाकृष्णन",
    ]},
    "rajagopalachari": {"display": "C. Rajagopalachari", "commentator": False, "aliases": [
        "rajagopalachari", "c rajagopalachari", "rajaji", "राजगोपालाचारी",
    ]},
    "max-muller": {"display": "F. Max Muller", "commentator": False, "aliases": [
        "max muller", "f max muller", "friedrich max muller", "muller", "f muller", "मैक्स मूलर",
    ]},
    "griffith": {"display": "Ralph T.H. Griffith", "commentator": False, "aliases": [
        "griffith", "ralph t h griffith", "r t h griffith", "rth griffith",
    ]},
    "ganguli": {"display": "Kisari Mohan Ganguli", "commentator": False, "aliases": [
        "ganguli", "kisari mohan ganguli", "k m ganguli", "km ganguli", "kisari mohan gangooly",
    ]},
    "wilson": {"display": "H.H. Wilson", "commentator": False, "aliases": [
        "wilson", "h h wilson", "horace hayman wilson", "hh wilson",
    ]},
    "buhler": {"display": "George Buhler", "commentator": False, "aliases": [
        "buhler", "george buhler", "g buhler", "buehler",
    ]},
    "jolly": {"display": "Julius Jolly", "commentator": False, "aliases": [
        "jolly", "julius jolly", "j jolly",
    ]},
    "eggeling": {"display": "Julius Eggeling", "commentator": False, "aliases": [
        "eggeling", "julius eggeling", "j eggeling",
    ]},
    "cowell": {"display": "E.B. Cowell", "commentator": False, "aliases": [
        "cowell", "e b cowell", "eb cowell", "edward byles cowell",
    ]},
    "muir": {"display": "John Muir", "commentator": False, "aliases": ["muir", "john muir"]},
    "arnold": {"display": "Edwin Arnold", "commentator": False, "aliases": [
        "arnold", "edwin arnold", "e arnold", "sir edwin arnold",
    ]},
    "bloomfield": {"display": "Maurice Bloomfield", "commentator": False, "aliases": [
        "bloomfield", "maurice bloomfield", "m bloomfield",
    ]},
    "whitney": {"display": "William Dwight Whitney", "commentator": False, "aliases": [
        "whitney", "william dwight whitney", "w d whitney", "wd whitney",
    ]},
    "keith": {"display": "Arthur Berriedale Keith", "commentator": False, "aliases": [
        "keith", "arthur berriedale keith", "a b keith", "ab keith", "berriedale keith",
    ]},
    "oldenberg": {"display": "Hermann Oldenberg", "commentator": False, "aliases": [
        "oldenberg", "hermann oldenberg", "h oldenberg",
    ]},
    "deussen": {"display": "Paul Deussen", "commentator": False, "aliases": [
        "deussen", "paul deussen", "p deussen",
    ]},
    "winternitz": {"display": "Maurice Winternitz", "commentator": False, "aliases": [
        "winternitz", "maurice winternitz", "m winternitz",
    ]},
    "macdonell": {"display": "A.A. Macdonell", "commentator": False, "aliases": [
        "macdonell", "a a macdonell", "arthur anthony macdonell", "macdonnel",
    ]},
    "dutt": {"display": "Manmatha Nath Dutt", "commentator": False, "aliases": [
        "dutt", "manmatha nath dutt", "m n dutt", "mn dutt", "manmathanath dutt",
    ]},
    "telang": {"display": "K.T. Telang", "commentator": False, "aliases": [
        "telang", "k t telang", "kt telang", "kashinath trimbak telang",
    ]},
    "pargiter": {"display": "F. Eden Pargiter", "commentator": False, "aliases": [
        "pargiter", "f eden pargiter", "eden pargiter",
    ]},
    "wood": {"display": "Ernest Wood", "commentator": False, "aliases": [
        "ernest wood", "e wood",
    ]},
    "subrahmanyam": {"display": "S.V. Subrahmanyam", "commentator": False, "aliases": [
        "s v subrahmanyam", "sv subrahmanyam", "subrahmanyam",
    ]},
    "dasgupta": {"display": "Surendranath Dasgupta", "commentator": False, "aliases": [
        "dasgupta", "surendranath dasgupta", "s n dasgupta",
    ]},
    "belvalkar": {"display": "S.K. Belvalkar", "commentator": False, "aliases": [
        "belvalkar", "s k belvalkar", "shripad krishna belvalkar",
    ]},
    "ranade": {"display": "R.D. Ranade", "commentator": False, "aliases": [
        "ranade", "r d ranade", "ramchandra dattatraya ranade",
    ]},
    "monier-williams": {"display": "Monier Monier-Williams", "commentator": False, "aliases": [
        "monier williams", "monier-williams", "monier monier williams", "m monier williams",
        "sir monier monier williams",
    ]},
    "kane": {"display": "P.V. Kane", "commentator": False, "aliases": [
        "p v kane", "pv kane", "kane",
    ]},
    "olivelle": {"display": "Patrick Olivelle", "commentator": False, "aliases": [
        "olivelle", "patrick olivelle",
    ]},
    "doniger": {"display": "Wendy Doniger", "commentator": False, "aliases": [
        "doniger", "wendy doniger", "wendy doniger oflaherty",
    ]},
    "pollock": {"display": "Sheldon Pollock", "commentator": False, "aliases": [
        "pollock", "sheldon pollock",
    ]},
    "shulman": {"display": "David Shulman", "commentator": False, "aliases": [
        "shulman", "david shulman",
    ]},
    "goldman": {"display": "Robert Goldman", "commentator": False, "aliases": [
        "goldman", "robert goldman", "robert p goldman",
    ]},
    "van-buitenen": {"display": "J.A.B. van Buitenen", "commentator": False, "aliases": [
        "van buitanen", "van buitennen", "buitenen", "j a b van buitanen", "j a b van buitennen",
    ]},
    "zachner": {"display": "R.C. Zaehner", "commentator": False, "aliases": [
        "zaehner", "r c zaehner", "zachner",
    ]},
    "edgerton": {"display": "Franklin Edgerton", "commentator": False, "aliases": [
        "edgerton", "franklin edgerton", "f edgerton",
    ]},
    "hopkins": {"display": "E. Washburn Hopkins", "commentator": False, "aliases": [
        "hopkins", "e washburn hopkins", "washburn hopkins",
    ]},
    "geldner": {"display": "Karl Friedrich Geldner", "commentator": False, "aliases": [
        "geldner", "k f geldner", "karl friedrich geldner",
    ]},
    "besant": {"display": "Annie Besant", "commentator": False, "aliases": [
        "besant", "annie besant", "a besant",
    ]},
    "blavatsky": {"display": "H.P. Blavatsky", "commentator": False, "aliases": [
        "blavatsky", "h p blavatsky", "madame blavatsky",
    ]},
    "yogananda": {"display": "Paramahansa Yogananda", "commentator": False, "aliases": [
        "yogananda", "paramahansa yogananda", "paramahamsa yogananda",
    ]},
    "sai-baba": {"display": "Sathya Sai Baba", "commentator": False, "aliases": [
        "sathya sai baba", "satya sai baba", "sai baba", "सत्य साईं बाबा",
    ]},
    "ramakrishna": {"display": "Sri Ramakrishna", "commentator": False, "aliases": [
        "ramakrishna", "sri ramakrishna", "ramakrishna paramahamsa", "ramakrishna paramahansa",
        "रामकृष्ण", "श्रीरामकृष्ण",
    ]},
    "krishna-prem": {"display": "Sri Krishna Prem", "commentator": False, "aliases": [
        "krishna prem", "sri krishna prem",
    ]},
    "bhandarkar": {"display": "R.G. Bhandarkar", "commentator": False, "aliases": [
        "bhandarkar", "r g bhandarkar", "rg bhandarkar",
    ]},
    "altekar": {"display": "A.S. Altekar", "commentator": False, "aliases": [
        "altekar", "a s altekar",
    ]},
    "majumdar": {"display": "R.C. Majumdar", "commentator": False, "aliases": [
        "r c majumdar", "rc majumdar", "majumdar",
    ]},
    "munshi": {"display": "K.M. Munshi", "commentator": False, "aliases": [
        "k m munshi", "km munshi", "munshi",
    ]},
    "kaviraj": {"display": "Gopinath Kaviraj", "commentator": False, "aliases": [
        "gopinath kaviraj", "kaviraj",
    ]},
    "jha": {"display": "Ganganath Jha", "commentator": False, "aliases": [
        "ganganath jha", "ganganatha jha", "g jha",
    ]},
    "shukla": {"display": "Ramchandra Shukla", "commentator": False, "aliases": [
        "ramchandra shukla", "ram chandra shukla", "acharya ramchandra shukla",
    ]},
    "dwivedi": {"display": "Hazari Prasad Dwivedi", "commentator": False, "aliases": [
        "hazari prasad dwivedi", "hajari prasad dwivedi", "hazari prasad dvivedi",
    ]},
    "gambhirananda": {"display": "Swami Gambhirananda", "commentator": False, "aliases": [
        "gambhirananda", "gambirananda", "swami gambhirananda", "swami gambirananda",
    ]},
    "nikhilananda": {"display": "Swami Nikhilananda", "commentator": False, "aliases": [
        "nikhilananda", "swami nikhilananda",
    ]},
    "turiyananda": {"display": "Swami Turiyananda", "commentator": False, "aliases": [
        "turiyananda", "swami turiyananda",
    ]},
    "sarvapriyananda": {"display": "Swami Sarvapriyananda", "commentator": False, "aliases": [
        "sarvapriyananda", "swami sarvapriyananda",
    ]},
    "ramsukhdas": {"display": "Swami Ramsukhdas", "commentator": False, "aliases": [
        "ramsukhdas", "swami ramsukhdas", "रामसुखदास",
    ]},
    "vinoba": {"display": "Vinoba Bhave", "commentator": False, "aliases": [
        "vinoba", "vinoba bhave", "acharya vinoba bhave", "विनोबा भावे",
    ]},
    "krishnamurti": {"display": "J. Krishnamurti", "commentator": False, "aliases": [
        "krishnamurti", "j krishnamurti", "jiddu krishnamurti",
    ]},
    "nisargadatta": {"display": "Nisargadatta Maharaj", "commentator": False, "aliases": [
        "nisargadatta", "nisargadatta maharaj", "nissargadatta maharaj",
    ]},
    "anandamayi": {"display": "Anandamayi Ma", "commentator": False, "aliases": [
        "anandamayi", "anandamayi ma", "आनन्दमयी माँ",
    ]},
    "krishnananda": {"display": "Swami Krishnananda", "commentator": False, "aliases": [
        "krishnananda", "swami krishnananda",
    ]},
    "satchidananda": {"display": "Swami Satchidananda", "commentator": False, "aliases": [
        "satchidananda", "swami satchidananda",
    ]},
    "prabhavananda": {"display": "Swami Prabhavananda", "commentator": False, "aliases": [
        "prabhavananda", "swami prabhavananda",
    ]},
    "isherwood": {"display": "Christopher Isherwood", "commentator": False, "aliases": [
        "christopher isherwood", "isherwood",
    ]},
    "huxley": {"display": "Aldous Huxley", "commentator": False, "aliases": [
        "aldous huxley", "huxley",
    ]},
    "madhavananda": {"display": "Swami Madhavananda", "commentator": False, "aliases": [
        "madhavananda", "swami madhavananda",
    ]},
    "bhuteshananda": {"display": "Swami Bhuteshananda", "commentator": False, "aliases": [
        "bhuteshananda", "swami bhuteshananda",
    ]},
    "ranganathananda": {"display": "Swami Ranganathananda", "commentator": False, "aliases": [
        "ranganathananda", "swami ranganathananda",
    ]},
    "buddhananda": {"display": "Swami Buddhananda", "commentator": False, "aliases": [
        "buddhananda", "swami buddhananda",
    ]},
    "tattwananda": {"display": "Swami Tattwananda", "commentator": False, "aliases": [
        "tattwananda", "swami tattwananda",
    ]},
    "omkarananda": {"display": "Swami Omkarananda", "commentator": False, "aliases": [
        "omkarananda", "swami omkarananda",
    ]},
    "chidananda": {"display": "Swami Chidananda", "commentator": False, "aliases": [
        "chidananda", "swami chidananda",
    ]},
    "vidyaranya": {"display": "Vidyaranya", "commentator": True, "aliases": [
        "vidyaranya", "vidyaranaya", "madhavacharya vidyaranya", "sayana madhava", "विद्यारण्य",
        "vidyaranya muni", "vidyaranaya muni", "vidyaranya saraswati",
    ]},
    "sureshvara": {"display": "Sureshvara", "commentator": True, "aliases": [
        "sureshvara", "suresvara", "sureshvaracharya", "सुरेश्वर", "सुरेश्वराचार्य",
    ]},
    "padmapada": {"display": "Padmapada", "commentator": True, "aliases": [
        "padmapada", "padmapadacharya", "पद्मपाद", "पद्मपादाचार्य",
    ]},
    "totaka": {"display": "Totaka", "commentator": True, "aliases": ["totaka", "trotaka", "टोटक"]},
    "hastamalaka": {"display": "Hastamalaka", "commentator": True, "aliases": [
        "hastamalaka", "हस्तामलक",
    ]},
    "anandagiri": {"display": "Anandagiri", "commentator": True, "aliases": [
        "anandagiri", "anandgiri", "आनन्दगिरि",
    ]},
    "govinda-bhagavatpada": {"display": "Govinda Bhagavatpada", "commentator": False, "aliases": [
        "govinda bhagavatpada", "govindabhagavatpada", "गोविन्द भगवत्पाद",
    ]},
    "gaudapada": {"display": "Gaudapada", "commentator": True, "aliases": [
        "gaudapada", "gaurapada", "gaudapadacharya", "गौडपाद", "गौडपादाचार्य",
    ]},
    "sadananda": {"display": "Sadananda", "commentator": False, "aliases": [
        "sadananda", "sadananda yati", "sadananda saraswati",
    ]},
    "haribhadra": {"display": "Haribhadra", "commentator": True, "aliases": ["haribhadra"]},
    "hemachandra": {"display": "Hemachandra", "commentator": True, "aliases": [
        "hemachandra", "hemacandra", "hemchandra",
    ]},
    "bhoja": {"display": "Bhoja", "commentator": True, "aliases": ["bhoja", "bhojaraja", "भोज"]},
    "ksiraswamin": {"display": "Ksiraswamin", "commentator": True, "aliases": [
        "ksiraswamin", "ksira swamin", "kshiraswami",
    ]},
    "arunandi": {"display": "Arunandi", "commentator": True, "aliases": ["arunandi"]},
    "sarvajnatman": {"display": "Sarvajnatman", "commentator": True, "aliases": [
        "sarvajnatman", "sarvajnatma", "sarvajna atman",
    ]},
    "prakasatman": {"display": "Prakasatman", "commentator": True, "aliases": [
        "prakasatman", "prakasatma", "prakashatman",
    ]},
    "purohit-swami": {"display": "Purohit Swami", "commentator": False, "aliases": [
        "purohit swami", "shri purohit swami", "sri purohit swami", "purohit", "purohit swamiji",
    ]},
    "vishvanatha-chakravarti": {"display": "Vishvanatha Chakravarti", "commentator": True, "aliases": [
        "vishvanatha chakravarti", "vishvanathachakravartin", "vishwanatha chakravarti",
        "vishvanatha chakravartin", "vishwanath chakravarti", "vishvanath chakravarti",
    ]},
    "laxmanacharya": {"display": "Laxmanacharya", "commentator": True, "aliases": [
        "laxmanacharya", "lakshmanacharya", "lakshmana suri", "lakshman suri",
    ]},
    "vasudeva": {"display": "Vasudeva", "commentator": True, "aliases": ["vasudeva"]},
    "hariprasad-shastri": {"display": "Hariprasad Shastri", "commentator": False, "aliases": [
        "hariprasad shastri", "hari prasad shastri",
    ]},
    "khadga-nath-mishra": {"display": "Khadga Nath Mishra", "commentator": False, "aliases": [
        "khadga nath mishra", "khadganath mishra",
    ]},
    "vrajavallabha-dvivedi": {"display": "Vrajavallabha Dvivedi", "commentator": False, "aliases": [
        "vrajavallabha dvivedi", "vrajavallabh dvivedi",
    ]},
    "vatsyayana": {"display": "Vatsyayana", "commentator": True, "aliases": [
        "vatsyayana", "vatsyayan", "vatsyayana pakshilasvamin", "pakshilasvamin", "वात्स्यायन",
    ]},
    "uddyotakara": {"display": "Uddyotakara", "commentator": True, "aliases": [
        "uddyotakara", "udyotakara", "bharadvaja uddyotakara", "उद्द्योतकर",
    ]},
    "udayana": {"display": "Udayana", "commentator": True, "aliases": [
        "udayana", "udayanacharya", "udayanacarya", "nyayavachaspati", "nyayavacaspati", "उदयन",
        "उदयनाचार्य",
    ]},
    "prashastapada": {"display": "Prashastapada", "commentator": True, "aliases": [
        "prashastapada", "prasastapada", "prashastapada", "प्रशस्तपाद",
    ]},
    "kumarila-bhatta": {"display": "Kumarila Bhatta", "commentator": True, "aliases": [
        "kumarila bhatta", "kumarila", "kumārila", "kumarilabhatta", "bhatta kumarila", "कुमारिल भट्ट",
        "कुमारिलभट्ट",
    ]},
    "prabhakara": {"display": "Prabhakara", "commentator": True, "aliases": [
        "prabhakara", "prabhakara mishra", "prabhakar mishra", "प्रभाकर",
    ]},
    "jayatirtha": {"display": "Jayatirtha", "commentator": True, "aliases": [
        "jayatirtha", "jayatirth", "jayatritha", "jayatirta", "jayathirtha", "जयतीर्थ",
    ]},
    "srinivasa": {"display": "Srinivasa", "commentator": True, "aliases": [
        "srinivasa", "srinivasa acharya", "srinivasacharya", "श्रीनिवास", "श्रीनिवासाचार्य",
    ]},
    "bhaskara-vedanta": {"display": "Bhaskara", "commentator": True, "aliases": [
        "bhaskara vedanta", "bhaskara bhashyakara", "bhaskaracharya vedanta", "भास्कर", "भास्कराचार्य",
    ]},
    "amalananda": {"display": "Amalananda", "commentator": True, "aliases": [
        "amalananda", "amalananda saraswati", "अमलानन्द",
    ]},
    "sudarshana-suri": {"display": "Sudarshana Suri", "commentator": True, "aliases": [
        "sudarshana suri", "sudarsana suri", "sudarshanasuri", "सुदर्शन सूरि",
    ]},
    "jnaneshvara": {"display": "Jnaneshvara", "commentator": True, "aliases": [
        "jnaneshvara", "jnaneshwar", "dnyaneshwar", "jnanadeva", "ज्ञानेश्वर",
    ]},
    "bhaskararaya": {"display": "Bhaskararaya", "commentator": True, "aliases": [
        "bhaskararaya", "bhaskara raya", "भास्करराय",
    ]},
    "jayaratha": {"display": "Jayaratha", "commentator": True, "aliases": [
        "jayaratha", "जयरथ",
    ]},
    "vijnaneshvara": {"display": "Vijnaneshvara", "commentator": True, "aliases": [
        "vijnaneshvara", "vijnanesvara", "vijnaneshwar", "विज्ञानेश्वर",
    ]},
    "shabara": {"display": "Shabara", "commentator": True, "aliases": [
        "shabara", "sabara", "shabaraswamin", "sabarasvamin", "शबर", "शबरस्वामी",
    ]},
    "katyayana": {"display": "Katyayana", "commentator": True, "aliases": [
        "katyayana", "katyayan", "कात्यायन",
    ]},
}

WORK_GAZETTEER: dict[str, dict] = {
    "bhagavad-gita": {"display": "Bhagavad Gita", "strong": [
        "bhagavad gita", "bhagavadgita", "bhagwat gita", "bhagwad gita", "bhagwat geeta",
        "bhagavad geeta", "srimad bhagavad gita", "srimadbhagavadgita", "srimad bhagavadgita",
        "srimad bhagwat gita", "bhagavad gita mahatmya", "bhagavad gita mahatmyam",
    ], "weak": ["gita", "geeta", "गीता", "भगवद्गीता", "श्रीमद्भगवद्गीता", "श्रीमद्भगवद्गीता", "भगवत्गीता", "गीताजी"]},
    "brahma-sutras": {"display": "Brahma Sutras", "strong": [
        "brahma sutra", "brahmasutra", "brahma sutras", "brahmasutras", "vedanta sutra",
        "vedanta sutras", "vedantasutra", "vedantasutras", "shariraka sutra", "shariraka sutras",
        "sariraka sutra", "brahma mimamsa", "brahmamimamsa",
    ], "weak": ["ब्रह्मसूत्र", "ब्रह्म सूत्र", "वेदान्तसूत्र", "वेदांतसूत्र", "शारीरकसूत्र"]},
    "yoga-sutras": {"display": "Yoga Sutras", "strong": [
        "yoga sutra", "yoga sutras", "yogasutra", "yogasutras", "patanjala yoga sutra",
        "patanjali yoga sutra", "patanjala yogasutra", "patanjali yogasutra", "yoga darshana",
    ], "weak": ["योगसूत्र", "पातञ्जलयोगसूत्र", "पतंजलि योगसूत्र", "पातञ्जल योगसूत्र"]},
    "ramayana": {"display": "Ramayana", "strong": [
        "ramayana", "ramayan", "valmiki ramayana", "valmiki ramayan", "sri ramayana",
        "srimad ramayana", "ramayana of valmiki", "ramayan of valmiki", "valmikiya ramayana",
    ], "weak": ["रामायण", "वाल्मीकि रामायण", "श्रीरामायण", "रामायणम्", "रामायणम"]},
    "mahabharata": {"display": "Mahabharata", "strong": [
        "mahabharata", "mahabharat", "maha bharata", "maha bharat", "mahabharata of vyasa",
        "mahabharata of krishna dwaipayana vyasa", "mahabharata of krishna dvaipayana vyasa",
        "mahabharat of vyasa",
    ], "weak": ["महाभारत", "महाभारतम्", "महाभारतम"]},
    "harivamsha": {"display": "Harivamsha", "strong": [
        "harivamsha", "harivamsa", "harivamsh", "harivams", "harivamsha purana",
        "harivamsa purana", "harivamsha parva",
    ], "weak": ["हरिवंश", "हरिवंशपुराण", "हरिवंश पर्व"]},
    "bhagavata-purana": {"display": "Bhagavata Purana", "strong": [
        "bhagavata purana", "bhagavata puranam", "srimad bhagavata", "srimad bhagavatam",
        "srimadbhagavata", "srimadbhagavatam", "bhagavata mahapurana", "bhagavatam",
        "srimad bhagavata mahapurana", "srimad bhagavata purana", "bhagavata puran",
        "sreemad bhagabad", "shreemad bhagabad", "srimad bhagabad",
    ], "weak": ["श्रीमद्भागवत", "श्रीमद्भागवतम्", "भागवतपुराण", "श्रीमद्भागवतमहापुराण", "भागवत महापुराण", "श्रीमद्भागवत महापुराण", "भागवतपुराणम्", "श्रीमद्भागवतपुराण"]},
    "vishnu-purana": {"display": "Vishnu Purana", "strong": [
        "vishnu purana", "vishnupurana", "vishnu puranam", "vishnu puran", "vishnupuranam",
    ], "weak": ["विष्णुपुराण", "विष्णु पुराण", "विष्णुपुराणम्"]},
    "shiva-purana": {"display": "Shiva Purana", "strong": [
        "shiva purana", "sivapurana", "shivapurana", "shiva puranam", "shiv puran", "shiva puran",
        "siva purana",
    ], "weak": ["शिवपुराण", "शिव पुराण", "शिवपुराणम्"]},
    "devi-bhagavata-purana": {"display": "Devi Bhagavata Purana", "strong": [
        "devi bhagavata", "devi bhagavata purana", "devi bhagavatam", "srimad devi bhagavatam",
        "devibhagavata", "devi bhagavata mahapurana", "devi bhagawatam", "devi bhagabatam",
    ], "weak": ["देवीभागवत", "देवी भागवत", "श्रीमद्देवीभागवत", "देवीभागवतपुराण", "देवी भागवत पुराण"]},
    "markandeya-purana": {"display": "Markandeya Purana", "strong": [
        "markandeya purana", "markandeyapurana", "markandeya puranam", "markandeya puran",
    ], "weak": ["मार्कण्डेयपुराण", "मार्कण्डेय पुराण"]},
    "garuda-purana": {"display": "Garuda Purana", "strong": [
        "garuda purana", "garudapurana", "garuda puranam", "garuda puran",
    ], "weak": ["गरुडपुराण", "गरुड़ पुराण"]},
    "padma-purana": {"display": "Padma Purana", "strong": [
        "padma purana", "padmapurana", "padma puranam", "padma puran",
    ], "weak": ["पद्मपुराण", "पद्म पुराण"]},
    "skanda-purana": {"display": "Skanda Purana", "strong": [
        "skanda purana", "skandapurana", "skanda puranam", "skandapuranam", "skanda puran",
        "skand puran",
    ], "weak": ["स्कन्दपुराण", "स्कंदपुराण", "स्कन्द पुराण"]},
    "agni-purana": {"display": "Agni Purana", "strong": [
        "agni purana", "agnipurana", "agni puranam", "agni puran",
    ], "weak": ["अग्निपुराण", "अग्नि पुराण"]},
    "matsya-purana": {"display": "Matsya Purana", "strong": [
        "matsya purana", "matsyapurana", "matsya puranam", "matsya puran",
    ], "weak": ["मत्स्यपुराण", "मत्स्य पुराण"]},
    "kurma-purana": {"display": "Kurma Purana", "strong": [
        "kurma purana", "kurmapurana", "kurma puranam", "kurma puran",
    ], "weak": ["कूर्मपुराण", "कूर्म पुराण"]},
    "linga-purana": {"display": "Linga Purana", "strong": [
        "linga purana", "lingapurana", "linga puranam", "linga puran",
    ], "weak": ["लिङ्गपुराण", "लिंगपुराण", "लिंग पुराण"]},
    "varaha-purana": {"display": "Varaha Purana", "strong": [
        "varaha purana", "varahapurana", "varaha puranam", "varaha puran",
    ], "weak": ["वराहपुराण", "वराह पुराण"]},
    "vamana-purana": {"display": "Vamana Purana", "strong": [
        "vamana purana", "vamanapurana", "vamana puranam", "vamana puran",
    ], "weak": ["वामनपुराण", "वामन पुराण"]},
    "narada-purana": {"display": "Narada Purana", "strong": [
        "narada purana", "naradapurana", "narada puranam", "narada puran", "narad puran",
    ], "weak": ["नारदपुराण", "नारद पुराण"]},
    "brahmanda-purana": {"display": "Brahmanda Purana", "strong": [
        "brahmanda purana", "brahmandapurana", "brahmanda puranam", "brahmanda puran",
    ], "weak": ["ब्रह्माण्डपुराण", "ब्रह्माण्ड पुराण"]},
    "brahma-purana": {"display": "Brahma Purana", "strong": [
        "brahma purana", "brahmapurana", "brahma puranam", "brahma puran",
    ], "weak": ["ब्रह्मपुराण", "ब्रह्म पुराण"]},
    "brahma-vaivarta-purana": {"display": "Brahma Vaivarta Purana", "strong": [
        "brahma vaivarta purana", "brahmavaivarta purana", "brahma vaivartapurana",
        "brahmavaivartapurana", "brahma vaivarta puranam",
    ], "weak": ["ब्रह्मवैवर्तपुराण", "ब्रह्मवैवर्त पुराण"]},
    "bhavishya-purana": {"display": "Bhavishya Purana", "strong": [
        "bhavishya purana", "bhavishyapurana", "bhavishya puranam", "bhavishya puran",
    ], "weak": ["भविष्यपुराण", "भविष्य पुराण"]},
    "vayu-purana": {"display": "Vayu Purana", "strong": [
        "vayu purana", "vayupurana", "vayu puranam", "vayu puran",
    ], "weak": ["वायुपुराण", "वायु पुराण"]},
    "vishnu-sahasranama": {"display": "Vishnu Sahasranama", "strong": [
        "vishnu sahasranama", "vishnu sahasranamam", "vishnusahasranama", "vishnu sahasra nama",
        "vishnusahasranamam", "vishnu sahasranam", "vishnu sahasranama stotram",
    ], "weak": ["विष्णुसहस्रनाम", "विष्णु सहस्रनाम", "श्रीविष्णुसहस्रनाम", "विष्णुसहस्रनामम्"]},
    "lalita-sahasranama": {"display": "Lalita Sahasranama", "strong": [
        "lalita sahasranama", "lalitasahasranama", "lalita sahasranamam", "lalita sahasranam",
        "lalitha sahasranama", "lalitha sahasranamam",
    ], "weak": ["ललितासहस्रनाम", "ललिता सहस्रनाम", "ललितासहस्रनामम्"]},
    "saundarya-lahari": {"display": "Saundarya Lahari", "strong": [
        "saundarya lahiri", "saundarya lahri", "saundaryalahari", "saundarya lahari",
        "soundarya lahiri", "soundarya lahari",
    ], "weak": ["सौन्दर्यलहरी", "सौंदर्यलहरी"]},
    "isha-upanishad": {"display": "Isha Upanishad", "strong": [
        "isha upanishad", "ishopanishad", "isavasya upanishad", "isavasyopanishad",
        "isa upanishad", "isavasya", "ishavasya upanishad", "ishavasya", "isha upanisad",
        "isopanishad",
    ], "weak": ["ईशोपनिषद", "ईशावास्योपनिषद", "इशोपनिषद", "ईशावास्य", "ईशोपनिषद्", "ईशावास्योपनिषद्"]},
    "kena-upanishad": {"display": "Kena Upanishad", "strong": [
        "kena upanishad", "kenopanishad", "kena upanisad",
    ], "weak": ["केनोपनिषद", "केनोपनिषद्"]},
    "katha-upanishad": {"display": "Katha Upanishad", "strong": [
        "katha upanishad", "kathopanishad", "katha upanisad",
    ], "weak": ["कठोपनिषद", "कठोपनिषद्", "कठ उपनिषद"]},
    "prashna-upanishad": {"display": "Prashna Upanishad", "strong": [
        "prashna upanishad", "prashnopanishad", "prasna upanishad", "prashna upanisad",
    ], "weak": ["प्रश्नोपनिषद", "प्रश्नोपनिषद्"]},
    "mundaka-upanishad": {"display": "Mundaka Upanishad", "strong": [
        "mundaka upanishad", "mundakopanishad", "mundaka upanisad",
    ], "weak": ["मुण्डकोपनिषद", "मुण्डकोपनिषद्", "मुंडकोपनिषद"]},
    "mandukya-upanishad": {"display": "Mandukya Upanishad", "strong": [
        "mandukya upanishad", "mandukyopanishad", "mandukya upanisad",
    ], "weak": ["माण्डूक्योपनिषद", "माण्डूक्योपनिषद्", "मांडूक्योपनिषद"]},
    "taittiriya-upanishad": {"display": "Taittiriya Upanishad", "strong": [
        "taittiriya upanishad", "taittiriyopanishad", "taittiriya upanisad",
    ], "weak": ["तैत्तिरीयोपनिषद", "तैत्तिरीयोपनिषद्"]},
    "aitareya-upanishad": {"display": "Aitareya Upanishad", "strong": [
        "aitareya upanishad", "aitareyopanishad", "aitareya upanisad",
    ], "weak": ["ऐतरेयोपनिषद", "ऐतरेयोपनिषद्"]},
    "chandogya-upanishad": {"display": "Chandogya Upanishad", "strong": [
        "chandogya upanishad", "chhandogya upanishad", "chandogyopanishad", "chandogya upanisad",
        "chhandogyopanishad",
    ], "weak": ["छान्दोग्योपनिषद", "छांदोग्योपनिषद", "छान्दोग्योपनिषद्"]},
    "brihadaranyaka-upanishad": {"display": "Brihadaranyaka Upanishad", "strong": [
        "brihadaranyaka upanishad", "brhadaranyaka upanishad", "brihadaranyakopanishad",
        "brihadaranyaka upanisad", "brhadaranyakopanishad", "brihad aranyaka upanishad",
    ], "weak": ["बृहदारण्यकोपनिषद", "बृहदारण्यकोपनिषद्", "बृहदारण्यक उपनिषद"]},
    "shvetashvatara-upanishad": {"display": "Shvetashvatara Upanishad", "strong": [
        "shvetashvatara upanishad", "svetasvatara upanishad", "shvetasvatara upanishad",
        "shvetashvataropanishad", "svetasvataropanishad", "svedasvatara upanishad",
    ], "weak": ["श्वेताश्वतरोपनिषद", "श्वेताश्वतरोपनिषद्", "श्वेताश्वतर उपनिषद"]},
    "kaushitaki-upanishad": {"display": "Kaushitaki Upanishad", "strong": [
        "kaushitaki upanishad", "kausitaki upanishad", "kaushitakyupanishad",
        "kaushitaki upanisad", "kausitakibrahmana upanishad",
    ], "weak": ["कौषीतकि उपनिषद", "कौषीतक्युपनिषद"]},
    "maitrayani-upanishad": {"display": "Maitrayani Upanishad", "strong": [
        "maitrayani upanishad", "maitri upanishad", "maitrayaniya upanishad", "maitrayani upanisad",
    ], "weak": ["मैत्रायणी उपनिषद", "मैत्रेयी उपनिषद"]},
    "rigveda": {"display": "Rigveda", "strong": [
        "rigveda", "rig veda", "rgveda", "rg veda", "rigveda samhita", "rig veda samhita",
        "rigveda samitha", "rig veda samitha", "rigveda sanhita", "rig veda sanhita",
        "ऋग्वेद", "ऋग्वेदसंहिता", "ऋग्वेद संहिता", "ऋग्वेदः",
    ], "weak": []},
    "yajurveda": {"display": "Yajurveda", "strong": [
        "yajurveda", "yajur veda", "shukla yajurveda", "krishna yajurveda", "white yajurveda",
        "black yajurveda", "yajurveda samhita", "shukla yajur veda", "krishna yajur veda",
        "white yajur veda", "vajasaneyi samhita", "vajasaneyi sanhita",
        "यजुर्वेद", "शुक्लयजुर्वेद", "कृष्णयजुर्वेद", "यजुर्वेदसंहिता", "वाजसनेयिसंहिता",
    ], "weak": []},
    "samaveda": {"display": "Samaveda", "strong": [
        "samaveda", "sama veda", "samaveda samhita", "sama veda samhita", "सामवेद", "सामवेदसंहिता",
    ], "weak": []},
    "atharvaveda": {"display": "Atharvaveda", "strong": [
        "atharvaveda", "atharva veda", "atharvaveda samhita", "atharva veda samhita",
        "अथर्ववेद", "अथर्ववेदसंहिता",
    ], "weak": []},
    "manu-smriti": {"display": "Manu Smriti", "strong": [
        "manu smriti", "manusmriti", "manu smrti", "manusmrti", "manava dharma shastra",
        "manavadharmashastra", "manava dharma sastra", "laws of manu", "institutes of manu",
        "manu samhita", "manusamhita",
    ], "weak": ["मनुस्मृति", "मानवधर्मशास्त्र", "मनुस्मृतिः", "मनु संहिता"]},
    "yajnavalkya-smriti": {"display": "Yajnavalkya Smriti", "strong": [
        "yajnavalkya smriti", "yajnavalkyasmriti", "yajnavalkya smrti", "yajnavalkya samhita",
    ], "weak": ["याज्ञवल्क्यस्मृति", "याज्ञवल्क्य स्मृति"]},
    "narada-smriti": {"display": "Narada Smriti", "strong": [
        "narada smriti", "naradasmriti", "narada smrti",
    ], "weak": ["नारदस्मृति", "नारद स्मृति"]},
    "parashara-smriti": {"display": "Parashara Smriti", "strong": [
        "parashara smriti", "parasarasmriti", "parashara smrti", "parasara smriti",
    ], "weak": ["पराशरस्मृति", "पराशर स्मृति"]},
    "ramcharitmanas": {"display": "Ramcharitmanas", "strong": [
        "ramcharitmanas", "ramcharit manas", "ramcharitmanasa", "ramayan of tulsidas",
        "ramayana of tulsidas", "tulsi ramayana", "tulsidas ramayana", "ramayan of tulsi das",
        "ramayana of tulsi das",
    ], "weak": ["रामचरितमानस", "रामचरित मानस", "तुलसी रामायण", "रामचरितमानसम्"]},
    "satapatha-brahmana": {"display": "Satapatha Brahmana", "strong": [
        "satapatha brahmana", "shatapatha brahmana", "satapathabrahmana", "satapatha brahmanam",
        "shatapatha brahmanam",
    ], "weak": ["शतपथब्राह्मण", "शतपथ ब्राह्मण", "शतपथब्राह्मणम्"]},
    "aitareya-brahmana": {"display": "Aitareya Brahmana", "strong": [
        "aitareya brahmana", "aitareyabrahmana", "aitareya brahmanam",
    ], "weak": ["ऐतरेयब्राह्मण", "ऐतरेय ब्राह्मण"]},
    "taittiriya-samhita": {"display": "Taittiriya Samhita", "strong": [
        "taittiriya samhita", "taittiriyasamhita", "taittiriya sanhita",
    ], "weak": ["तैत्तिरीयसंहिता", "तैत्तिरीय संहिता"]},
    "nyaya-sutras": {"display": "Nyaya Sutras", "strong": [
        "nyaya sutra", "nyaya sutras", "nyayasutra", "nyayasutras", "nyaya darshana",
    ], "weak": ["न्यायसूत्र", "न्याय सूत्र"]},
    "vaisheshika-sutras": {"display": "Vaisheshika Sutras", "strong": [
        "vaisheshika sutra", "vaisesika sutra", "vaisheshikasutra", "vaisesikasutra",
        "vaisheshika sutras", "vaisesika sutras",
    ], "weak": ["वैशेषिकसूत्र", "वैशेषिक सूत्र"]},
    "samkhya-karika": {"display": "Samkhya Karika", "strong": [
        "samkhya karika", "sankhya karika", "samkhyakarika", "sankhyakarika", "samkhya karikas",
        "sankhya karikas",
    ], "weak": ["सांख्यकारिका", "साङ्ख्यकारिका", "सांख्य कारिका"]},
    "mimamsa-sutras": {"display": "Mimamsa Sutras", "strong": [
        "mimamsa sutra", "mimamsa sutras", "purva mimamsa sutra", "mimamsasutra",
        "purvamimamsa sutra",
    ], "weak": ["मीमांसासूत्र", "मीमांसा सूत्र", "पूर्वमीमांसासूत्र"]},
    "tantraloka": {"display": "Tantraloka", "strong": ["tantraloka", "tantralok", "तन्त्रालोक", "तंत्रालोक"], "weak": []},
    "hatha-yoga-pradipika": {"display": "Hatha Yoga Pradipika", "strong": [
        "hatha yoga pradipika", "hathayogapradipika", "hathayoga pradipika",
    ], "weak": ["हठयोगप्रदीपिका", "हठयोग प्रदीपिका"]},
    "yoga-vasishtha": {"display": "Yoga Vasishtha", "strong": [
        "yoga vasishtha", "yogavasishtha", "yoga vasishta", "yogavasistha", "yoga vasistha",
        "yoga vashishtha",
    ], "weak": ["योगवासिष्ठ", "योगवासिष्ठम्", "योग वासिष्ठ"]},
    "panchatantra": {"display": "Panchatantra", "strong": ["panchatantra", "पञ्चतन्त्र", "पंचतंत्र"], "weak": []},
    "hitopadesha": {"display": "Hitopadesha", "strong": ["hitopadesha", "hitopadesa", "हितोपदेश"], "weak": []},
    "meghaduta": {"display": "Meghaduta", "strong": ["meghaduta", "meghadoota", "meghadutam", "मेघदूत", "मेघदूतम्"], "weak": []},
    "raghuvamsha": {"display": "Raghuvamsha", "strong": ["raghuvamsha", "raghuvamsa", "रघुवंश", "रघुवंशम्"], "weak": []},
    "kumarasambhava": {"display": "Kumarasambhava", "strong": ["kumarasambhava", "kumarasambhavam", "कुमारसम्भव", "कुमारसंभव"], "weak": []},
    "abhijnana-shakuntala": {"display": "Abhijnana Shakuntala", "strong": [
        "abhijnana shakuntala", "abhijnanasakuntalam", "abhijnana sakuntala", "abhijnana shakuntalam",
        "अभिज्ञानशाकुन्तल", "अभिज्ञानशाकुन्तलम्",
    ], "weak": []},
    "shishupalavadha": {"display": "Shishupalavadha", "strong": ["shishupalavadha", "sisupalavadha", "शिशुपालवध", "शिशुपालवधम्"], "weak": []},
    "naishadha": {"display": "Naishadha", "strong": ["naishadha", "naishadhiya", "नैषध", "नैषधीय"], "weak": []},
    "kiratarjuniya": {"display": "Kiratarjuniya", "strong": ["kiratarjuniya", "kiratarjuniyam", "किरातार्जुनीय", "किरातार्जुनीयम्"], "weak": []},
    "bhattikavya": {"display": "Bhattikavya", "strong": ["bhattikavya", "भट्टिकाव्य", "भट्टिकाव्यम्"], "weak": []},
    "devi-mahatmya": {"display": "Devi Mahatmya", "strong": [
        "devi mahatmya", "devimahatmya", "durga saptashati", "durgasaptashati", "chandi path",
        "devi mahatmyam", "durga saptasati", "chandi saptashati",
    ], "weak": ["दुर्गासप्तशती", "देवीमाहात्म्य", "दुर्गा सप्तशती", "चण्डीपाठ"]},
    "rudram": {"display": "Rudram", "strong": ["sri rudram", "shri rudram", "rudram", "rudra prashna", "श्रीरुद्रम्"], "weak": []},
    "purusha-sukta": {"display": "Purusha Sukta", "strong": ["purusha sukta", "purushasukta", "पुरुषसूक्त", "पुरुषसूक्तम्"], "weak": []},
    "narayana-sukta": {"display": "Narayana Sukta", "strong": ["narayana sukta", "narayanasukta", "नारायणसूक्त"], "weak": []},
    "gita-govinda": {"display": "Gita Govinda", "strong": ["gita govinda", "gitagovinda", "गीतगोविन्द", "गीतगोविंद"], "weak": []},
    "gita-rahasya": {"display": "Gita Rahasya", "strong": ["gita rahasya", "gitarahasya", "गीतारहस्य"], "weak": []},
    "vedanta-sara": {"display": "Vedanta Sara", "strong": ["vedanta sara", "vedantasara", "वेदान्तसार", "वेदांतसार"], "weak": []},
    "vivekachudamani": {"display": "Vivekachudamani", "strong": ["vivekachudamani", "viveka chudamani", "विवेकचूडामणि"], "weak": []},
    "upadesha-sahasri": {"display": "Upadesha Sahasri", "strong": ["upadesha sahasri", "upadesasahasri", "उपदेशसाहस्री"], "weak": []},
    "panchadashi": {"display": "Panchadashi", "strong": ["panchadashi", "pancadasi", "पञ्चदशी", "पंचदशी"], "weak": []},
    "sarva-darshana-samgraha": {"display": "Sarva Darshana Samgraha", "strong": [
        "sarva darshana samgraha", "sarvadarshanasamgraha", "sarva darsana samgraha",
        "सर्वदर्शनसंग्रह", "सर्वदर्शनसंग्रहः",
    ], "weak": []},
    "tattva-kaumudi": {"display": "Tattva Kaumudi", "strong": ["tattva kaumudi", "tattvakaumudi", "तत्त्वकौमुदी"], "weak": []},
    "nyaya-kusumanjali": {"display": "Nyaya Kusumanjali", "strong": ["nyaya kusumanjali", "nyayakusumanjali", "न्यायकुसुमाञ्जलि"], "weak": []},
    "tarka-samgraha": {"display": "Tarka Samgraha", "strong": ["tarka samgraha", "tarkasamgraha", "तर्कसंग्रह", "तर्कसङ्ग्रह"], "weak": []},
    "vedanta-paribhasha": {"display": "Vedanta Paribhasha", "strong": ["vedanta paribhasha", "vedantaparibhasha", "वेदान्तपरिभाषा"], "weak": []},
    "shiva-sutras": {"display": "Shiva Sutras", "strong": ["shiva sutra", "shiva sutras", "shivasutra", "शिवसूत्र", "शिवसूत्राणि"], "weak": []},
    "spanda-karika": {"display": "Spanda Karika", "strong": ["spanda karika", "spandakarika", "स्पन्दकारिका", "स्पंदकारिका"], "weak": []},
    "pratyabhijna-hridaya": {"display": "Pratyabhijna Hridaya", "strong": ["pratyabhijna hridaya", "pratyabhijnahrdaya", "प्रत्यभिज्ञाहृदय"], "weak": []},
    "vijnana-bhairava-tantra": {"display": "Vijnana Bhairava Tantra", "strong": ["vijnana bhairava", "vijnanabhairava", "विज्ञानभैरव", "विज्ञानभैरवतन्त्र"], "weak": []},
    "kularnava-tantra": {"display": "Kularnava Tantra", "strong": ["kularnava tantra", "kularnavatantra", "कुलार्णवतन्त्र"], "weak": []},
    "mahanirvana-tantra": {"display": "Mahanirvana Tantra", "strong": ["mahanirvana tantra", "mahanirvanatantra", "महानिर्वाणतन्त्र"], "weak": []},
    "tantraraja-tantra": {"display": "Tantraraja Tantra", "strong": ["tantraraja tantra", "tantrarajatantra", "तन्त्रराजतन्त्र"], "weak": []},
    "shiva-tandava-stotra": {"display": "Shiva Tandava Stotra", "strong": ["shiva tandava stotra", "shivatandavastotra", "शिवताण्डवस्तोत्र"], "weak": []},
    "shiva-mahimna-stotra": {"display": "Shiva Mahimna Stotra", "strong": ["shiva mahimna stotra", "shivamahimnastotra", "शिवमहिम्नस्तोत्र"], "weak": []},
    "bhaja-govindam": {"display": "Bhaja Govindam", "strong": ["bhaja govindam", "bhajagovindam", "भजगोविन्दम्", "भज गोविन्दम्"], "weak": []},
    "atma-bodha": {"display": "Atma Bodha", "strong": ["atma bodha", "atmabodha", "आत्मबोध"], "weak": []},
    "aparokshanubhuti": {"display": "Aparokshanubhuti", "strong": ["aparokshanubhuti", "aparoksanubhuti", "अपरोक्षानुभूति"], "weak": []},
    "sacred-books-of-the-east": {"display": "Sacred Books of the East", "strong": [
        "sacred books of the east", "sacred books of the east series",
    ], "weak": []},
    "ashtanga-hridaya": {"display": "Ashtanga Hridaya", "strong": [
        "ashtanga hridaya", "ashtanga hridayam", "ashtangahrdaya", "ashtangahrdayam",
        "ashtanga hrdaya", "astanga hridaya", "astangahrdaya", "astangahrdayasamhita",
        "ashtangahrdayasamhita", "ashtanga hridaya samhita", "ashtangahridaya", "ashtanga hridaya samhita",
    ], "weak": ["अष्टाङ्गहृदय", "अष्टांगहृदय", "अष्टाङ्गहृदयम्"]},
    "sushruta-samhita": {"display": "Sushruta Samhita", "strong": [
        "sushruta samhita", "susruta samhita", "sushrutasamhita", "susrutasamhita", "sushruta samhita",
    ], "weak": ["सुश्रुतसंहिता", "सुश्रुत संहिता"]},
    "charaka-samhita": {"display": "Charaka Samhita", "strong": [
        "charaka samhita", "caraka samhita", "charakasamhita", "carakasamhita",
    ], "weak": ["चरकसंहिता", "चरक संहिता"]},
    "brihat-samhita": {"display": "Brihat Samhita", "strong": [
        "brihat samhita", "brhat samhita", "brihatsamhita", "brhatsamhita", "brihat samhita",
    ], "weak": ["बृहत्संहिता", "बृहत् संहिता"]},
    "abhidharmakosha": {"display": "Abhidharmakosha", "strong": [
        "abhidharmakosha", "abhidharmakosa", "abhidharmakosha", "abhidharmakosabhasya",
    ], "weak": ["अभिधर्मकोश", "अभिधर्मकोष"]},
    "vedas": {"display": "Vedas", "strong": [], "weak": ["veda", "vedas", "वेद", "वेदाः", "वेदें"]},
    "upanishads": {"display": "Upanishads", "strong": [], "weak": [
        "upanishad", "upanishads", "upanisad", "upanisads", "उपनिषद", "उपनिषद्", "उपनिषदें", "उपनिषदों",
    ]},
    "puranas": {"display": "Puranas", "strong": [], "weak": ["purana", "puranas", "पुराण", "पुराणें", "पुराणों"]},
}

# Devanagari and spelling variants collected from the catalog (wikisource, sanskrit-data).
_EXTRA_PERSON_ALIASES = {
    "vyasa": ["वेदव्यासः", "व्यासः", "वेदव्यास", "व्यास"],
    "shankara": ["शङ्कराचार्यः", "शंकराचार्यः", "शङ्कराचार्य", "शंकराचार्य", "शङ्करः", "शंकरः"],
    "valmiki": ["वाल्मीकिः", "वाल्मीकि", "वाल्मीकः"],
    "patanjali": ["पतञ्जलिः", "पतञ्जलि", "पतंजलि"],
    "manu": ["मनुः", "मनु"],
    "tulsidas": ["तुलसीदासः", "तुलसीदास"],
    "ramanuja": ["रामानुजः", "रामानुजाचार्यः"],
    "madhva": ["मध्वाचार्यः", "माध्वाचार्यः", "आनन्दतीर्थः"],
    "sridhara": ["श्रीधरः", "श्रीधरस्वामी"],
    "sayana": ["सायणः", "सायणाचार्यः"],
    "medhatithi": ["मेधातिथिः"],
    "vachaspati-mishra": ["वाचस्पतिमिश्रः"],
    "abhinavagupta": ["अभिनवगुप्तः"],
    "vallabha": ["वल्लभाचार्यः", "वल्लभः"],
    "nimbarka": ["निम्बार्कः"],
    "gaudapada": ["गौडपादः"],
    "anandagiri": ["आनन्दगिरिः"],
    "jayatirtha": ["जयतीर्थः"],
    "vidyaranya": ["विद्यारण्यः"],
    "madhusudana-saraswati": ["मधुसूदनसरस्वती", "मधुसूदनसरस्वतीः"],
    "vijnanabhikshu": ["विज्ञानभिक्षुः"],
    "baladeva-vidyabhushana": ["बलदेवविद्याभूषणः"],
    "kshemaraja": ["क्षेमराजः"],
    "bhavabhuti": ["भवभूतिः"],
}
for _k, _als in _EXTRA_PERSON_ALIASES.items():
    if _k in PERSON_GAZETTEER:
        for _a in _als:
            if _a not in PERSON_GAZETTEER[_k]["aliases"]:
                PERSON_GAZETTEER[_k]["aliases"].append(_a)

# "Baladeva" alone is ambiguous (e.g. "Baladeva Prasad Mishra"); require the full name.
PERSON_GAZETTEER["baladeva-vidyabhushana"]["aliases"] = [
    a for a in PERSON_GAZETTEER["baladeva-vidyabhushana"]["aliases"]
    if a not in ("baladeva", "baladev")
]
