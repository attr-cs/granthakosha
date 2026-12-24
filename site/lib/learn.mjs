// Editorial content for the Learn page.
// This is guidance written for Granthakosha, not catalog metadata. Work
// references are resolved against the catalog at build time; anything not
// yet catalogued is shown as plain text with a search link.

export const GLOSSARY = [
  { term: "Veda", sa: "वेद", def: "“Knowledge.” The four foundational scriptures — Rigveda, Yajurveda, Samaveda and Atharvaveda — each transmitted in layers: Samhita, Brahmana, Aranyaka and Upanishad." },
  { term: "Samhita", sa: "संहिता", def: "The core collection of hymns or formulas of a Veda (for example, the Rigveda Samhita)." },
  { term: "Brahmana", sa: "ब्राह्मण", def: "Prose texts attached to a Veda explaining ritual, its meaning and its performance." },
  { term: "Aranyaka", sa: "आरण्यक", def: "“Forest text.” Later Vedic texts treating ritual symbolically and contemplatively; they lead into the Upanishads." },
  { term: "Upanishad", sa: "उपनिषद्", def: "Philosophical texts concluding the Veda (Vedanta), teaching about Brahman, Atman and liberation. Ten are traditionally grouped as principal." },
  { term: "Vedanga", sa: "वेदाङ्ग", def: "The six auxiliary disciplines of Vedic study: shiksha (phonetics), kalpa (ritual), vyakarana (grammar), nirukta (etymology), chandas (metre) and jyotisha (astronomy)." },
  { term: "Itihasa", sa: "इतिहास", def: "“Thus it happened.” The epics — the Ramayana, the Mahabharata and the Harivamsha." },
  { term: "Purana", sa: "पुराण", def: "“Ancient [account].” A large genre of texts on cosmology, genealogy, myth, pilgrimage and devotion; traditionally eighteen Mahapuranas are counted, with Upapuranas and Sthala Puranas besides." },
  { term: "Smriti", sa: "स्मृति", def: "“Remembered.” Texts of law, custom and ritual — Dharmashastra, Grihya and Shrauta — as distinct from Shruti, the Veda." },
  { term: "Darshana", sa: "दर्शन", def: "A philosophical school or system. Six are classically enumerated: Nyaya, Vaisheshika, Samkhya, Yoga, Mimamsa and Vedanta." },
  { term: "Tantra / Agama", sa: "तन्त्र / आगम", def: "Scriptures and manuals of Shaiva, Shakta, Vaishnava and related traditions, often centred on ritual, mantra, yoga and temple worship." },
  { term: "Stotra", sa: "स्तोत्र", def: "A hymn of praise addressed to a deity." },
  { term: "Kavya", sa: "काव्य", def: "Classical poetry and drama, including mahakavya (epic poetry) and nataka (drama)." },
  { term: "Bhashya", sa: "भाष्य", def: "A commentary that explains a root text word by word or sutra by sutra. Sub-commentaries include tika, vartika and tippani." },
  { term: "Vedanta", sa: "वेदान्त", def: "“End of the Veda.” The philosophical traditions grounded in the Upanishads, Bhagavad Gita and Brahma Sutras, including Advaita, Vishishtadvaita and Dvaita." },
  { term: "Prasthanatrayi", sa: "प्रस्थानत्रयी", def: "The “threefold foundation” of Vedanta: the Upanishads, the Bhagavad Gita and the Brahma Sutras." },
  { term: "Guru–shishya", sa: "गुरु–शिष्य", def: "The teacher–student relationship through which texts and interpretations are transmitted." },
  { term: "Devanagari", sa: "देवनागरी", def: "The script in which most Sanskrit texts are written today." },
  { term: "IAST", sa: "—", def: "International Alphabet of Sanskrit Transliteration — the Latin-script scheme with diacritics (ā, ī, ṛ, ś, ṣ, ṃ) used for Sanskrit titles on this site." },
  { term: "Provenance", sa: "—", def: "The recorded origin of an item: source archive, source URL, publisher, year, file hash and size, license and quality notes." },
];

export const PATHS = [
  {
    id: "first-steps",
    title: "First steps: the Bhagavad Gita",
    level: "Beginner",
    intro:
      "The Bhagavad Gita is a 700-verse dialogue between Krishna and Arjuna set in the Bhishma Parva of the Mahabharata. It is short, widely translated and commented upon across the schools of Vedanta — a good first text for learning how the catalog works.",
    steps: [
      {
        title: "See where the text sits",
        text: "The Gita is part of the Mahabharata, not a standalone scripture. Open both work pages and check the “Part of” and “Parts” links.",
        works: [
          { id: "bhagavad-gita", label: "Bhagavad Gita" },
          { id: "mahabharata", label: "Mahabharata" },
        ],
      },
      {
        title: "Read a translation",
        text: "On the Gita's work page, open the editions table. Each edition records its translator or author, publisher, year, language and quality flag, with a read or download link where the source provides one.",
        works: [{ id: "bhagavad-gita", label: "Bhagavad Gita — editions" }],
      },
      {
        title: "Read it with a classical commentary",
        text: "Commentaries (bhashya) show how different schools read the same verses. Look for Shankara (Advaita), Ramanuja (Vishishtadvaita) and Madhva (Dvaita); each commentary is catalogued as its own work linked to the Gita.",
        works: [
          { id: "gita-bhashya-shankara", label: "Shankara's Bhagavad Gita Bhashya" },
          { id: "gita-bhashya-ramanuja", label: "Ramanuja's Bhagavad Gita Bhashya" },
          { id: "gita-bhashya-madhva", label: "Madhva's Bhagavad Gita Bhashya" },
        ],
      },
      {
        title: "Search inside the text",
        text: "Try a verse location such as 2.47 (the verse on action and its fruits) or a word such as dharma. Results show the work, edition, location, snippet and a deep link to the source page when one is recorded.",
        search: { q: "2.47", work: "bhagavad-gita", label: "Search 2.47 in the Bhagavad Gita" },
      },
      {
        title: "Follow a topic",
        text: "Topics connect ideas across works. Search a topic such as dharma or karma to get its topic page plus the works, editions and passages where it appears, ranked, with citations; every work page also lists its topics.",
        search: { q: "dharma", type: "topics", label: "Search topic: dharma" },
      },
      {
        title: "Trace its lineage",
        text: "The lineage explorer connects works and persons through commentary, translation, authorship and guru–shishya links, with the evidence recorded for each edge.",
        lineage: true,
      },
    ],
  },
  {
    id: "upanishads",
    title: "The Upanishads: the end of the Veda",
    level: "Beginner",
    intro:
      "The Upanishads are the philosophical texts that conclude the Veda. Ten are traditionally grouped as the principal Upanishads (dashopanishad); the catalog also lists many others.",
    steps: [
      {
        title: "Start with the ten principal Upanishads",
        text: "Isha, Kena, Katha, Prashna, Mundaka, Mandukya, Aitareya, Taittiriya, Chandogya and Brihadaranyaka. Open each work page to see its editions and full-text availability.",
        works: [
          { id: "isha-upanishad", label: "Isha Upanishad" },
          { id: "kena-upanishad", label: "Kena Upanishad" },
          { id: "katha-upanishad", label: "Katha Upanishad" },
          { id: "prashna-upanishad", label: "Prashna Upanishad" },
          { id: "mundaka-upanishad", label: "Mundaka Upanishad" },
          { id: "mandukya-upanishad", label: "Mandukya Upanishad" },
          { id: "aitareya-upanishad", label: "Aitareya Upanishad" },
          { id: "taittiriya-upanishad", label: "Taittiriya Upanishad" },
          { id: "chandogya-upanishad", label: "Chandogya Upanishad" },
          { id: "brihadaranyaka-upanishad", label: "Brihadaranyaka Upanishad" },
        ],
      },
      {
        title: "Read a short one first",
        text: "The Isha Upanishad is only eighteen verses and exists in many translations and commentaries. The Mandukya is shorter still — twelve verses — and has attracted famous commentaries, including Gaudapada's Mandukya Karika.",
        works: [
          { id: "isha-upanishad", label: "Isha Upanishad" },
          { id: "mandukya-upanishad", label: "Mandukya Upanishad" },
          { id: "mandukya-karika", label: "Gaudapada's Mandukya Karika" },
        ],
      },
      {
        title: "Read with Shankara's commentaries",
        text: "Adi Shankara wrote commentaries on the principal Upanishads. Search the catalog for “upanishad bhashya” to find them as they are catalogued.",
        search: { q: "upanishad bhashya", label: "Search: upanishad bhashya" },
      },
    ],
  },
  {
    id: "vedas",
    title: "The Vedas and their four layers",
    level: "Beginner",
    intro:
      "Each Veda is transmitted in layers: Samhita (hymns and formulas), Brahmana (ritual explanation), Aranyaka (symbolic and contemplative teaching) and Upanishad (philosophical teaching).",
    steps: [
      {
        title: "The four Vedas",
        text: "Rigveda (hymns), Yajurveda (sacrificial formulas), Samaveda (chants) and Atharvaveda (hymns, charms and speculative texts).",
        works: [
          { id: "rigveda", label: "Rigveda" },
          { id: "yajurveda", label: "Yajurveda" },
          { id: "samaveda", label: "Samaveda" },
          { id: "atharvaveda", label: "Atharvaveda" },
        ],
      },
      {
        title: "Browse by layer",
        text: "The Veda category in Browse uses subcategories for each Veda and for each layer. Open the category page to see what is catalogued under Samhita, Brahmana, Aranyaka and Upanishad.",
        browse: "veda",
      },
      {
        title: "Begin with the Rigveda",
        text: "The Rigveda is the oldest of the four and the most widely translated. Its first hymn (1.1.1) is addressed to Agni. Try searching for a hymn number or a deity's name.",
        works: [{ id: "rigveda", label: "Rigveda" }],
        search: { q: "agnim īḷe", label: "Search: agnim īḷe" },
      },
    ],
  },
  {
    id: "yoga-samkhya",
    title: "Yoga and Samkhya",
    level: "Intermediate",
    intro:
      "Two closely related classical darshanas. The Yoga Sutras of Patanjali present a practical discipline; the Samkhyakarika of Ishvarakrishna sets out the Samkhya metaphysics that the Yoga tradition presupposes.",
    steps: [
      {
        title: "Read the Yoga Sutras",
        text: "The Yoga Sutras are short aphorisms (sutras) in four chapters. The second sutra defines yoga as the stilling of the fluctuations of the mind (yogaś citta-vṛtti-nirodhaḥ).",
        works: [{ id: "yoga-sutras", label: "Yoga Sutras of Patanjali" }],
        search: { q: "yogaś citta", label: "Search: yogaś citta" },
      },
      {
        title: "Read the classical commentary",
        text: "The Yoga Bhashya, traditionally attributed to Vyasa, is the foundational commentary on the Yoga Sutras.",
        works: [{ id: "yoga-bhashya", label: "Yoga Bhashya" }],
      },
      {
        title: "Compare with Samkhya",
        text: "The Samkhyakarika is the root text of classical Samkhya. Reading it beside the Yoga Sutras makes the shared vocabulary — purusha, prakriti, the three gunas — easier to follow.",
        works: [{ id: "samkhyakarika", label: "Samkhyakarika" }],
      },
      {
        title: "See it in the Gita",
        text: "The Bhagavad Gita treats yoga in several senses, including the yoga of action (karma yoga), devotion (bhakti yoga) and meditation.",
        works: [{ id: "bhagavad-gita", label: "Bhagavad Gita" }],
      },
    ],
  },
  {
    id: "vedanta",
    title: "Vedanta and the Brahma Sutras",
    level: "Intermediate",
    intro:
      "Vedanta commentaries traditionally rest on the prasthanatrayi — the Upanishads, the Bhagavad Gita and the Brahma Sutras. The Brahma Sutras of Badarayana compress the teaching of the Upanishads into aphorisms, and the major schools each wrote a commentary on them.",
    steps: [
      {
        title: "Read the root text",
        text: "The Brahma Sutras (Vedanta Sutras) are arranged in four chapters. Open the work page to see editions and any full-text passages.",
        works: [{ id: "brahma-sutras", label: "Brahma Sutras" }],
      },
      {
        title: "Compare the great commentaries",
        text: "Shankara's Brahmasutrabhashya (Advaita), Ramanuja's Sri Bhashya (Vishishtadvaita) and Madhva's Brahmasutrabhashya (Dvaita) read the same sutras in different ways. Each is catalogued as a commentary on the Brahma Sutras.",
        works: [
          { id: "brahma-sutra-bhashya-shankara", label: "Shankara's Brahmasutrabhashya" },
          { id: "sri-bhashya-ramanuja", label: "Ramanuja's Sri Bhashya" },
          { id: "brahma-sutra-bhashya-madhva", label: "Madhva's Brahmasutrabhashya" },
        ],
      },
      {
        title: "Follow the lineage",
        text: "Use the lineage explorer to see the commentary edges around the Brahma Sutras and the guru–shishya links among the commentators.",
        lineage: true,
      },
    ],
  },
  {
    id: "itihasa",
    title: "The epics: Ramayana and Mahabharata",
    level: "Beginner",
    intro:
      "The two great epics are the main narrative vehicles of Hindu tradition. The Mahabharata is traditionally attributed to Vyasa and contains the Bhagavad Gita; the Ramayana is traditionally attributed to Valmiki.",
    steps: [
      {
        title: "The Ramayana",
        text: "Open the Ramayana work page to see its editions, translations and any lineage links to commentaries and retellings.",
        works: [{ id: "ramayana", label: "Ramayana" }],
      },
      {
        title: "The Mahabharata",
        text: "The longest epic in the world, in eighteen books (parvans). The Bhagavad Gita sits in the Bhishma Parva.",
        works: [
          { id: "mahabharata", label: "Mahabharata" },
          { id: "bhagavad-gita", label: "Bhagavad Gita" },
          { id: "harivamsha", label: "Harivamsha" },
        ],
      },
      {
        title: "A hymn inside the epic",
        text: "The Vishnu Sahasranama, a hymn of a thousand names of Vishnu, is set within the Mahabharata (Anushasana Parva).",
        works: [{ id: "vishnu-sahasranama", label: "Vishnu Sahasranama" }],
      },
    ],
  },
  {
    id: "puranas",
    title: "The Puranas",
    level: "Beginner",
    intro:
      "The Puranas are encyclopaedic texts of cosmology, genealogy, myth, pilgrimage and devotion. Eighteen Mahapuranas are traditionally counted, with Upapuranas and local Sthala Puranas besides.",
    steps: [
      {
        title: "Start with the Bhagavata",
        text: "The Bhagavata Purana is among the most influential Puranas, especially in Vaishnava devotion. Open its work page for editions and lineage.",
        works: [{ id: "bhagavata-purana", label: "Bhagavata Purana" }],
      },
      {
        title: "Other major Puranas",
        text: "The Vishnu Purana and Shiva Purana are good next stops; the Devi Mahatmya (Durga Saptashati) comes from the Markandeya Purana.",
        works: [
          { id: "vishnu-purana", label: "Vishnu Purana" },
          { id: "shiva-purana", label: "Shiva Purana" },
          { id: "markandeya-purana", label: "Markandeya Purana" },
          { id: "devi-mahatmya", label: "Devi Mahatmya" },
        ],
      },
      {
        title: "Browse the Purana category",
        text: "Use Browse to see what is catalogued under Mahapurana, Upapurana and Sthala Purana.",
        browse: "purana",
      },
    ],
  },
];

export const QUALITY_FLAGS = [
  { flag: "ok", kind: "good", def: "Passed the catalog's validation checks." },
  { flag: "broken", kind: "bad", def: "Failed validation — for example a corrupt or unreadable file." },
  { flag: "truncated", kind: "bad", def: "The file or text appears cut short." },
  { flag: "partial", kind: "warn", def: "Only part of the item is present (for example, some volumes or pages)." },
  { flag: "low_ocr", kind: "warn", def: "The OCR text is of poor quality." },
  { flag: "unverified", kind: "neutral", def: "Not yet validated against the source." },
  { flag: "unknown", kind: "neutral", def: "No quality assessment recorded." },
];
