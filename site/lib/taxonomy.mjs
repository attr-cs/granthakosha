// Taxonomy from the Granthakosha master plan.
// Top-level categories and their subcategories. Labels are display-only;
// ids are the normalized slugs stored in the catalog.

export const CATEGORIES = [
  {
    id: "veda",
    label: "Veda",
    sa: "वेद",
    blurb: "The four Vedas — Rigveda, Yajurveda, Samaveda and Atharvaveda — with their Samhita, Brahmana, Aranyaka and Upanishad layers.",
    subs: [
      { id: "rigveda", label: "Rigveda", sa: "ऋग्वेद" },
      { id: "yajurveda", label: "Yajurveda", sa: "यजुर्वेद" },
      { id: "samaveda", label: "Samaveda", sa: "सामवेद" },
      { id: "atharvaveda", label: "Atharvaveda", sa: "अथर्ववेद" },
      { id: "samhita", label: "Samhita", sa: "संहिता" },
      { id: "brahmana", label: "Brahmana", sa: "ब्राह्मण" },
      { id: "aranyaka", label: "Aranyaka", sa: "आरण्यक" },
      { id: "upanishad", label: "Upanishad", sa: "उपनिषद्" },
    ],
  },
  {
    id: "vedanga",
    label: "Vedanga",
    sa: "वेदाङ्ग",
    blurb: "The six auxiliary disciplines of Vedic study: phonetics, ritual, grammar, etymology, metre and astronomy.",
    subs: [
      { id: "shiksha", label: "Shiksha", sa: "शिक्षा" },
      { id: "kalpa", label: "Kalpa", sa: "कल्प" },
      { id: "vyakarana", label: "Vyakarana", sa: "व्याकरण" },
      { id: "nirukta", label: "Nirukta", sa: "निरुक्त" },
      { id: "chandas", label: "Chandas", sa: "छन्दस्" },
      { id: "jyotisha", label: "Jyotisha", sa: "ज्योतिष" },
    ],
  },
  {
    id: "upanishad",
    label: "Upanishad",
    sa: "उपनिषद्",
    blurb: "Philosophical texts concluding the Veda (Vedanta), including the principal Upanishads.",
    subs: [],
  },
  {
    id: "itihasa",
    label: "Itihasa",
    sa: "इतिहास",
    blurb: "The epics — Ramayana, Mahabharata and Harivamsha.",
    subs: [
      { id: "ramayana", label: "Ramayana", sa: "रामायण" },
      { id: "mahabharata", label: "Mahabharata", sa: "महाभारत" },
      { id: "harivamsha", label: "Harivamsha", sa: "हरिवंश" },
    ],
  },
  {
    id: "purana",
    label: "Purana",
    sa: "पुराण",
    blurb: "Mahapuranas, Upapuranas and Sthala Puranas — cosmology, genealogy, myth and devotion.",
    subs: [
      { id: "mahapurana", label: "Mahapurana", sa: "महापुराण" },
      { id: "upapurana", label: "Upapurana", sa: "उपपुराण" },
      { id: "sthala", label: "Sthala Purana", sa: "स्थलपुराण" },
    ],
  },
  {
    id: "smriti",
    label: "Smriti",
    sa: "स्मृति",
    blurb: "Dharmashastra, Grihya and Shrauta texts — law, custom, domestic and solemn ritual.",
    subs: [
      { id: "dharmashastra", label: "Dharmashastra", sa: "धर्मशास्त्र" },
      { id: "grihya", label: "Grihya", sa: "गृह्य" },
      { id: "shrauta", label: "Shrauta", sa: "श्रौत" },
    ],
  },
  {
    id: "darshana",
    label: "Darshana",
    sa: "दर्शन",
    blurb: "The six classical schools of Indian philosophy: Nyaya, Vaisheshika, Samkhya, Yoga, Mimamsa and Vedanta.",
    subs: [
      { id: "nyaya", label: "Nyaya", sa: "न्याय" },
      { id: "vaisheshika", label: "Vaisheshika", sa: "वैशेषिक" },
      { id: "samkhya", label: "Samkhya", sa: "सांख्य" },
      { id: "yoga", label: "Yoga", sa: "योग" },
      { id: "mimamsa", label: "Mimamsa", sa: "मीमांसा" },
      { id: "vedanta", label: "Vedanta", sa: "वेदान्त" },
    ],
  },
  {
    id: "tantra-agama",
    label: "Tantra & Agama",
    sa: "तन्त्र-आगम",
    blurb: "Shaiva, Shakta, Vaishnava, Kaula and Kashmir Shaiva scriptures and manuals.",
    subs: [
      { id: "shaiva", label: "Shaiva", sa: "शैव" },
      { id: "shakta", label: "Shakta", sa: "शाक्त" },
      { id: "vaishnava", label: "Vaishnava", sa: "वैष्णव" },
      { id: "kaula", label: "Kaula", sa: "कौल" },
      { id: "kashmir-shaivism", label: "Kashmir Shaivism", sa: "कश्मीर-शैव" },
    ],
  },
  {
    id: "stotra",
    label: "Stotra",
    sa: "स्तोत्र",
    blurb: "Hymns of praise and devotional poetry.",
    subs: [],
  },
  {
    id: "kavya",
    label: "Kavya",
    sa: "काव्य",
    blurb: "Classical Sanskrit poetry and drama.",
    subs: [],
  },
  {
    id: "bhashya",
    label: "Bhashya",
    sa: "भाष्य",
    blurb: "Commentaries and sub-commentaries on primary texts.",
    subs: [],
  },
  {
    id: "bhakti",
    label: "Bhakti",
    sa: "भक्ति",
    blurb: "Devotional literature across languages and traditions.",
    subs: [],
  },
  {
    id: "modern-study",
    label: "Modern Study",
    sa: "आधुनिक अध्ययन",
    blurb: "Modern scholarship, translations and studies.",
    subs: [],
  },
  {
    id: "other",
    label: "Other / Unclassified",
    sa: "अन्य",
    blurb: "Works not yet classified into a category.",
    subs: [],
  },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));

const CATEGORY_ALIASES = {
  veda: "veda",
  vedas: "veda",
  vedanga: "vedanga",
  vedangas: "vedanga",
  upanishad: "upanishad",
  upanishads: "upanishad",
  itihasa: "itihasa",
  itihasas: "itihasa",
  purana: "purana",
  puranas: "purana",
  smriti: "smriti",
  smritis: "smriti",
  darshana: "darshana",
  darshanas: "darshana",
  philosophy: "darshana",
  "tantra-agama": "tantra-agama",
  tantra: "tantra-agama",
  agama: "tantra-agama",
  agamas: "tantra-agama",
  "tantra-agamas": "tantra-agama",
  stotra: "stotra",
  stotras: "stotra",
  kavya: "kavya",
  bhashya: "bhashya",
  bhashyas: "bhashya",
  commentary: "bhashya",
  bhakti: "bhakti",
  "modern-study": "modern-study",
  modern: "modern-study",
  "modern-scholarship": "modern-study",
  study: "modern-study",
  other: "other",
  unclassified: "other",
  unknown: "other",
};

const SUB_ALIASES = {
  "rig-veda": "rigveda",
  "rg-veda": "rigveda",
  rgveda: "rigveda",
  "yajur-veda": "yajurveda",
  "sama-veda": "samaveda",
  "atharva-veda": "atharvaveda",
  "atharva-veda-samhita": "atharvaveda",
  "brahmana": "brahmana",
  "brahmanas": "brahmana",
  "aranyaka": "aranyaka",
  "aranyakas": "aranyaka",
  "upanishads": "upanishad",
  "mahabharata": "mahabharata",
  "ramayana": "ramayana",
  "harivamsa": "harivamsha",
  "harivamsha": "harivamsha",
  "maha-purana": "mahapurana",
  "upa-purana": "upapurana",
  "sthalapurana": "sthala",
  "dharma-shastra": "dharmashastra",
  "dharmasastra": "dharmashastra",
  "grhya": "grihya",
  "srauta": "shrauta",
  "vaisesika": "vaisheshika",
  "samkhya": "samkhya",
  "sankhya": "samkhya",
  "mimamsa": "mimamsa",
  "purva-mimamsa": "mimamsa",
  "uttara-mimamsa": "vedanta",
  "kashmir-shaiva": "kashmir-shaivism",
  "kashmira-shaivism": "kashmir-shaivism",
  "kashmir-shaiva": "kashmir-shaivism",
  "saiva": "shaiva",
  "sakta": "shakta",
  "vaisnava": "vaishnava",
  "jyotisa": "jyotisha",
  "siksa": "shiksha",
  "chanda": "chandas",
};

export function slugify(value) {
  const s = String(value ?? "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return s;
}

export function normalizeCategory(value) {
  const slug = slugify(value);
  if (!slug) return "other";
  if (CATEGORY_BY_ID.has(slug)) return slug;
  return CATEGORY_ALIASES[slug] || "other";
}

export function normalizeSubcategory(value) {
  const slug = slugify(value);
  if (!slug) return null;
  return SUB_ALIASES[slug] || slug;
}

export function categoryLabel(id) {
  return CATEGORY_BY_ID.get(id)?.label || "Other / Unclassified";
}

export function subcategoryLabel(categoryId, subId) {
  if (!subId) return null;
  const cat = CATEGORY_BY_ID.get(categoryId);
  const found = cat?.subs.find((s) => s.id === subId);
  if (found) return found.label;
  return subId
    .split("-")
    .map((p) => (p ? p[0].toUpperCase() + p.slice(1) : p))
    .join(" ");
}

export function categoryOrder(id) {
  const i = CATEGORIES.findIndex((c) => c.id === id);
  return i === -1 ? CATEGORIES.length : i;
}

// Topic layer types (master plan: topics section).
export const TOPIC_TYPES = [
  { id: "concept", label: "Concepts", singular: "Concept", blurb: "Ideas and doctrinal terms — Dharma, Karma, Atman, Brahman…" },
  { id: "deity", label: "Deities", singular: "Deity", blurb: "Gods and divine figures — Shiva, Vishnu, Devi, Agni…" },
  { id: "person", label: "Persons", singular: "Person", blurb: "Historical and traditional figures — sages, teachers, authors…" },
  { id: "place", label: "Places", singular: "Place", blurb: "Sacred sites, regions, rivers and kingdoms." },
  { id: "text", label: "Texts", singular: "Text", blurb: "Texts and textual corpora as topics." },
  { id: "ritual", label: "Rituals", singular: "Ritual", blurb: "Sacrifices, rites and practices — Yajna, Puja, Sandhya…" },
  { id: "mantra", label: "Mantras", singular: "Mantra", blurb: "Sacred utterances and formulas — Om, Gayatri…" },
  { id: "herb", label: "Herbs & Substances", singular: "Herb / substance", blurb: "Plants and substances — Soma, Tulasi…" },
  { id: "festival", label: "Festivals", singular: "Festival", blurb: "Festivals and observances." },
  { id: "school", label: "Schools", singular: "School", blurb: "Philosophical and religious schools — Vedanta, Samkhya, Yoga…" },
  { id: "term", label: "Terms", singular: "Term", blurb: "Technical terms and other vocabulary." },
  { id: "other", label: "Other", singular: "Other", blurb: "Topics not yet classified into a type." },
];

export const TOPIC_TYPE_BY_ID = new Map(TOPIC_TYPES.map((t) => [t.id, t]));

export function normalizeTopicType(value) {
  const slug = slugify(value);
  if (!slug) return "other";
  if (TOPIC_TYPE_BY_ID.has(slug)) return slug;
  const aliases = {
    concepts: "concept",
    deities: "deity",
    god: "deity",
    gods: "deity",
    people: "person",
    persons: "person",
    places: "place",
    texts: "text",
    rituals: "ritual",
    mantras: "mantra",
    herbs: "herb",
    festivals: "festival",
    schools: "school",
    terms: "term",
  };
  return aliases[slug] || "other";
}

export function topicTypeLabel(id, singular = false) {
  const t = TOPIC_TYPE_BY_ID.get(id);
  if (!t) return singular ? "Other" : "Other";
  return singular ? t.singular : t.label;
}

export function topicTypeOrder(id) {
  const i = TOPIC_TYPES.findIndex((t) => t.id === id);
  return i === -1 ? TOPIC_TYPES.length : i;
}
