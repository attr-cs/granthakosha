// Data loader for the Granthakosha site.
// Reads the catalog export contract (catalog/export/) or the bundled fixture
// (site/fixtures/) and normalizes it into the shapes the page renderer needs.
// Nothing here invents data: missing fields stay null and are rendered as "—".

import fs from "node:fs";
import path from "node:path";
import { normalizeCategory, normalizeSubcategory, normalizeTopicType, slugify } from "./taxonomy.mjs";

export function parseMaybeJson(v) {
  if (typeof v !== "string") return v;
  const s = v.trim();
  if (!s) return null;
  if ((s.startsWith("[") && s.endsWith("]")) || (s.startsWith("{") && s.endsWith("}"))) {
    try {
      return JSON.parse(s);
    } catch {
      return v;
    }
  }
  return v;
}

export function asArray(v) {
  const p = parseMaybeJson(v);
  if (Array.isArray(p)) return p;
  if (p && typeof p === "object") {
    for (const k of [
      "items",
      "edges",
      "data",
      "results",
      "records",
      "works",
      "editions",
      "persons",
      "versions",
      "passages",
      "lineage",
      "lineage_edges",
    ]) {
      if (Array.isArray(p[k])) return p[k];
    }
    const vals = Object.values(p);
    if (vals.length && vals.every((x) => x && typeof x === "object" && !Array.isArray(x))) return vals;
  }
  return [];
}

export function asStringArray(v) {
  const p = parseMaybeJson(v);
  if (Array.isArray(p)) {
    return p
      .map((x) => (typeof x === "string" ? x.trim() : x == null ? "" : typeof x === "object" ? JSON.stringify(x) : String(x).trim()))
      .filter(Boolean);
  }
  if (typeof p === "string" && p.trim()) return [p.trim()];
  if (typeof p === "number" || typeof p === "boolean") return [String(p)];
  return [];
}

export function toStr(v) {
  if (v == null) return null;
  if (typeof v === "string") {
    const s = v.trim();
    return s ? s : null;
  }
  if (typeof v === "number" || typeof v === "boolean") return String(v);
  if (Array.isArray(v)) {
    const parts = v.map((x) => toStr(x)).filter(Boolean);
    return parts.length ? parts.join(", ") : null;
  }
  if (typeof v === "object") {
    try {
      return JSON.stringify(v);
    } catch {
      return null;
    }
  }
  return null;
}

export function toNum(v) {
  if (v == null || v === "") return null;
  const n = typeof v === "number" ? v : Number(String(v).replace(/[^0-9.eE+-]/g, ""));
  return Number.isFinite(n) ? n : null;
}

export function shortHash(str) {
  let h = 0x811c9dc5;
  const s = String(str ?? "");
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(36);
}

function readJson(file, warnings) {
  try {
    if (!fs.existsSync(file)) return null;
    const text = fs.readFileSync(file, "utf8");
    if (!text.trim()) return null;
    return JSON.parse(text);
  } catch (err) {
    warnings.push(`Could not parse ${file}: ${err.message}`);
    return null;
  }
}

function readJsonl(file, warnings) {
  const out = [];
  try {
    const text = fs.readFileSync(file, "utf8");
    for (const line of text.split(/\r?\n/)) {
      const s = line.trim();
      if (!s) continue;
      try {
        out.push(JSON.parse(s));
      } catch {
        // skip malformed line; counted below
        warnings.push(`Skipped a malformed JSONL line in ${path.basename(file)}`);
      }
    }
  } catch (err) {
    warnings.push(`Could not read ${file}: ${err.message}`);
  }
  return out;
}

function normWork(raw, index) {
  const id = toStr(raw.id) || `work-${index + 1}`;
  const categoryRaw = toStr(raw.category);
  const subRaw = toStr(raw.subcategory);
  return {
    id,
    title_sa: toStr(raw.title_sa),
    title_translit: toStr(raw.title_translit),
    title_en: toStr(raw.title_en),
    aliases: asStringArray(raw.aliases),
    category: normalizeCategory(categoryRaw),
    category_raw: categoryRaw,
    subcategory: normalizeSubcategory(subRaw),
    subcategory_raw: subRaw,
    tradition: asStringArray(raw.tradition),
    language: toStr(raw.language),
    script: toStr(raw.script),
    period_traditional: toStr(raw.period_traditional),
    period_scholarly: toStr(raw.period_scholarly),
    author_id: toStr(raw.author_id),
    parent_work_id: toStr(raw.parent_work_id),
    part_of_work_id: toStr(raw.part_of_work_id),
    description: toStr(raw.description),
    status: (toStr(raw.status) || "unknown").toLowerCase(),
    created_at: toStr(raw.created_at),
    updated_at: toStr(raw.updated_at),
    raw,
  };
}

// Old exports guessed a djvu text URL as <archive-id>/<archive-id>_djvu.txt for
// DLI/Government of India scans, but the real files are named differently, so
// those links 404. Drop them and fall back to the archive.org details page.
export function isGuessedTextUrl(textUrl, edition = {}) {
  const u = toStr(textUrl);
  if (!u) return false;
  let parsed;
  try {
    parsed = new URL(u);
  } catch (e) {
    return false;
  }
  const m = parsed.pathname.match(/\/([^/]+)\/([^/]+)_djvu\.txt$/i);
  if (!m) return false;
  const folderId = decodeURIComponent(m[1]);
  const fileId = decodeURIComponent(m[2]);
  if (fileId !== folderId) {
    const srcId = (toStr(edition.source_url).match(/archive\.org\/details\/([^/?#]+)/i) || [])[1] || "";
    const itemId = toStr(edition.source_item_id) || toStr(edition.id).replace(/^ia:/, "");
    if (!srcId && !itemId) return false;
    if (fileId !== srcId && fileId !== itemId) return false;
  }
  return /^in\.(?:ernet\.dli|ernet|gov)/i.test(fileId);
}

function normEdition(raw, index) {
  const id =
    toStr(raw.id) ||
    `edition-${shortHash(`${toStr(raw.source) || ""}|${toStr(raw.title) || ""}|${toStr(raw.year) || ""}|${index}`)}`;
  return {
    id,
    work_id: toStr(raw.work_id),
    title: toStr(raw.title),
    type: (toStr(raw.type) || "unknown").toLowerCase(),
    author_id: toStr(raw.author_id),
    editor: toStr(raw.editor),
    publisher: toStr(raw.publisher),
    place: toStr(raw.place),
    year: toStr(raw.year),
    language: toStr(raw.language),
    script: toStr(raw.script),
    pages: toStr(raw.pages),
    source: toStr(raw.source),
    source_item_id: toStr(raw.source_item_id),
    source_url: toStr(raw.source_url),
    download_url: toStr(raw.download_url),
    text_url: toStr(raw.text_url),
    text_url_dropped: "",
    file_sha256: toStr(raw.file_sha256),
    file_size: toNum(raw.file_size),
    license: toStr(raw.license),
    rights: toStr(raw.rights),
    quality: (toStr(raw.quality) || "unknown").toLowerCase(),
    quality_notes: toStr(raw.quality_notes),
    duplicate_of: toStr(raw.duplicate_of),
    harvested_at: toStr(raw.harvested_at),
    metadata_json: parseMaybeJson(raw.metadata_json),
    raw,
  };
}

function normPerson(raw, index) {
  const id = toStr(raw.id) || `person-${index + 1}`;
  return {
    id,
    name: toStr(raw.name) || id,
    aliases: asStringArray(raw.aliases),
    roles: asStringArray(raw.roles),
    dates: toStr(raw.dates),
    tradition: toStr(raw.tradition),
    bio: toStr(raw.bio),
    guru_ids: asStringArray(raw.guru_ids),
    shishya_ids: asStringArray(raw.shishya_ids),
    source_url: toStr(raw.source_url),
    raw,
  };
}

const JUNK_PERSON_RE =
  /\b(library|libraries|vidyapith|vidyapeeth|press|not[- ]available|tradition|traditional|unknown|anonymous|various|digital[- ]library|archive|collection|uploader|uploaded|scanned|scanner|ocr|cdac|noida|publications?|publishers?|trust|society|institute|university|department|government|govt|ministry|editor|ed\.|translator|translation|compiler|compiled|commentary|commentator|author|authors?|n\/a|none|null|test|sample|vol\.?|volume|ttd|devasthanams?)\b/i;

const JUNK_WORK_RE =
  /\b(library|libraries|vidyapith|vidyapeeth|press|not[- ]available|unknown|anonymous|various|digital[- ]library|archive|collection|uploader|uploaded|scanned|scanner|ocr|cdac|noida|publications?|publishers?|trust|society|institute|university|department|government|govt|ministry|n\/a|none|null|test|sample)\b/i;

function junkShape(s) {
  if (!s) return true;
  if (s.length > 80) return true;
  if (/https?:\/\/|www\.|@|;/.test(s)) return true;
  if (/^[\d\s.,-]+$/.test(s)) return true;
  return false;
}

export function isJunkPersonName(name) {
  const s = String(name == null ? "" : name).trim();
  if (junkShape(s)) return true;
  return JUNK_PERSON_RE.test(s);
}

export function isJunkWorkName(name) {
  const s = String(name == null ? "" : name).trim();
  if (junkShape(s)) return true;
  return JUNK_WORK_RE.test(s);
}

export function isCanonEdge(e) {
  return /^le-/.test(toStr(e && e.id));
}

function normEdge(raw, index) {
  const from_type = (toStr(raw.from_type) || "").toLowerCase();
  const to_type = (toStr(raw.to_type) || "").toLowerCase();
  const from_id = toStr(raw.from_id);
  const to_id = toStr(raw.to_id);
  const relation = (toStr(raw.relation) || "related").toLowerCase();
  const id =
    toStr(raw.id) ||
    `${from_type}:${from_id || "?"}|${relation}|${to_type}:${to_id || "?"}|${shortHash(JSON.stringify(raw)) || index}`;
  return {
    id,
    from_type,
    from_id,
    to_type,
    to_id,
    relation,
    evidence_edition_id: toStr(raw.evidence_edition_id),
    evidence_quote: toStr(raw.evidence_quote),
    source_url: toStr(raw.source_url),
    confidence: (toStr(raw.confidence) || "unknown").toLowerCase(),
    raw,
  };
}

function normVersion(raw, index) {
  const work_id = toStr(raw.work_id);
  const seq = toNum(raw.seq);
  const event = (toStr(raw.event) || "unknown").toLowerCase();
  const date_label = toStr(raw.date_label);
  const id =
    toStr(raw.id) ||
    `${work_id || "work"}:v${seq ?? index + 1}:${event}:${shortHash(`${date_label || ""}|${toStr(raw.notes) || ""}`)}`;
  return {
    id,
    work_id,
    edition_id: toStr(raw.edition_id),
    seq: seq ?? index + 1,
    date_label,
    date_start: toStr(raw.date_start),
    date_end: toStr(raw.date_end),
    event,
    actor_id: toStr(raw.actor_id),
    notes: toStr(raw.notes),
    source_url: toStr(raw.source_url),
    raw,
  };
}

function normPassage(raw, index, fallbackWorkId) {
  const work_id = toStr(raw.work_id) || fallbackWorkId || null;
  const edition_id = toStr(raw.edition_id);
  const location = toStr(raw.location);
  const text = toStr(raw.text);
  const translation = toStr(raw.translation);
  const id =
    toStr(raw.id) ||
    `p-${shortHash(`${edition_id || ""}|${work_id || ""}|${location || ""}|${text || ""}|${index}`)}`;
  return {
    id,
    edition_id,
    work_id,
    location,
    text,
    lang: toStr(raw.lang),
    translation,
    translation_lang: toStr(raw.translation_lang),
    source_url: toStr(raw.source_url),
  };
}

function normTopic(raw, index) {
  const name = toStr(raw.name) || toStr(raw.name_en) || toStr(raw.name_sa) || toStr(raw.id) || `topic-${index + 1}`;
  const id = toStr(raw.id) || slugify(name) || `topic-${index + 1}`;
  const aliases = asStringArray(raw.aliases);
  if (toStr(raw.name_sa) && !aliases.includes(toStr(raw.name_sa))) aliases.push(toStr(raw.name_sa));
  return {
    id,
    name,
    name_sa: toStr(raw.name_sa),
    aliases,
    type: normalizeTopicType(raw.type),
    description: toStr(raw.description),
    parent_topic_id: toStr(raw.parent_topic_id),
    source_url: toStr(raw.source_url),
    status: (toStr(raw.status) || "unknown").toLowerCase(),
    mention_count: toNum(raw.mention_count ?? raw.mentions_count ?? raw.count),
    raw,
  };
}

function normTopicEdge(raw, index) {
  const from_topic_id = toStr(raw.from_topic_id) || toStr(raw.from);
  const to_topic_id = toStr(raw.to_topic_id) || toStr(raw.to);
  const relation = (toStr(raw.relation) || "related").toLowerCase();
  const id =
    toStr(raw.id) ||
    `te:${from_topic_id || "?"}|${relation}|${to_topic_id || "?"}|${shortHash(JSON.stringify(raw)) || index}`;
  return {
    id,
    from_topic_id,
    to_topic_id,
    relation,
    confidence: (toStr(raw.confidence) || "unknown").toLowerCase(),
    raw,
  };
}

function normTopicMention(raw, index) {
  const topic_id = toStr(raw.topic_id) || toStr(raw.topic);
  const passage_id = toStr(raw.passage_id);
  const edition_id = toStr(raw.edition_id);
  const work_id = toStr(raw.work_id);
  const count = toNum(raw.count ?? raw.mentions ?? raw.mention_count) ?? 1;
  const id =
    toStr(raw.id) ||
    `tm:${topic_id || "?"}|${passage_id || ""}|${edition_id || ""}|${work_id || ""}|${index}`;
  return {
    id,
    topic_id,
    passage_id,
    edition_id,
    work_id,
    count: count > 0 ? count : 1,
    method: toStr(raw.method) || "unknown",
    confidence: (toStr(raw.confidence) || "unknown").toLowerCase(),
  };
}

function normalizeWorkTopicEntries(raw) {
  const p = parseMaybeJson(raw);
  if (!p) return [];
  if (Array.isArray(p)) return p;
  if (typeof p === "string") return [p];
  if (typeof p === "object") {
    return Object.entries(p).map(([k, v]) => {
      if (typeof v === "number") return { topic_id: k, count: v };
      if (v && typeof v === "object") return { topic_id: k, ...v };
      return { topic_id: k, count: 1 };
    });
  }
  return [];
}

function mergeBy(items, keyFn) {
  const seen = new Set();
  const out = [];
  for (const item of items) {
    const k = keyFn(item);
    if (seen.has(k)) continue;
    seen.add(k);
    out.push(item);
  }
  return out;
}

function makeSlugMap(items, prefix) {
  const map = new Map();
  const used = new Set();
  for (const it of items) {
    const base = slugify(it.id) || prefix;
    let slug = base;
    let n = 2;
    while (used.has(slug)) slug = `${base}-${n++}`;
    used.add(slug);
    map.set(it.id, slug);
  }
  return map;
}

export function resolveDataDir(siteDir, explicitDir) {
  const candidates = [];
  if (explicitDir) candidates.push(path.resolve(explicitDir));
  if (process.env.GRANTHAKOSHA_DATA) candidates.push(path.resolve(process.env.GRANTHAKOSHA_DATA));
  candidates.push(path.resolve(siteDir, "..", "catalog", "export"));
  for (const dir of candidates) {
    if (!fs.existsSync(dir)) continue;
    const hasTop = ["works.json", "editions.json", "persons.json", "lineage.json", "versions.json"].some((f) =>
      fs.existsSync(path.join(dir, f))
    );
    const worksDir = path.join(dir, "works");
    const hasDetails = fs.existsSync(worksDir) && fs.readdirSync(worksDir).some((f) => f.endsWith(".json"));
    if (hasTop || hasDetails) return { dir, isFixture: false };
  }
  return { dir: path.resolve(siteDir, "fixtures"), isFixture: true };
}

export function loadData({ siteDir, dataDir }) {
  const warnings = [];
  const resolved = resolveDataDir(siteDir, dataDir);
  const dir = resolved.dir;
  const isFixture = resolved.isFixture;

  const topWorks = asArray(readJson(path.join(dir, "works.json"), warnings));
  const topEditions = asArray(readJson(path.join(dir, "editions.json"), warnings));
  const topPersons = asArray(readJson(path.join(dir, "persons.json"), warnings));
  const topLineage = asArray(readJson(path.join(dir, "lineage.json"), warnings));
  const topVersions = asArray(readJson(path.join(dir, "versions.json"), warnings));
  const statsJson = readJson(path.join(dir, "stats.json"), warnings) || {};

  const detailWorks = [];
  const detailEditions = [];
  const detailPersons = [];
  const detailLineage = [];
  const detailVersions = [];
  const detailPassages = [];
  const detailWorkTopics = [];

  const worksDir = path.join(dir, "works");
  if (fs.existsSync(worksDir)) {
    const files = fs
      .readdirSync(worksDir)
      .filter((f) => f.endsWith(".json"))
      .sort();
    for (const f of files) {
      const d = readJson(path.join(worksDir, f), warnings);
      if (!d || typeof d !== "object") continue;
      const w = d.work ?? (d.id && (d.title_sa || d.title_translit || d.title_en || d.category) ? d : null);
      const wid = w ? toStr(w.id) : null;
      if (w && wid) detailWorks.push(w);
      for (const e of asArray(d.editions)) detailEditions.push(e);
      for (const p of asArray(d.persons)) detailPersons.push(p);
      for (const v of asArray(d.versions)) detailVersions.push(v);
      for (const l of asArray(d.lineage ?? d.lineage_edges ?? d.edges)) detailLineage.push(l);
      const ps = asArray(d.passages ?? d.passages_index ?? d.passage_index);
      for (const p of ps) detailPassages.push({ raw: p, fallbackWorkId: wid });
      if (wid) {
        for (const entry of normalizeWorkTopicEntries(d.topics ?? d.topics_index)) {
          if (typeof entry === "string") {
            detailWorkTopics.push({ work_id: wid, topic_id: entry, count: 1 });
          } else if (entry && typeof entry === "object") {
            const tid = toStr(entry.topic_id) || toStr(entry.id) || toStr(entry.topic);
            if (!tid) continue;
            const count = toNum(entry.count ?? entry.mentions ?? entry.mention_count) ?? 1;
            detailWorkTopics.push({ work_id: wid, topic_id: tid, count: count > 0 ? count : 1 });
          }
        }
      }
    }
  }

  // Optional full-text passage files outside per-work details.
  const extraPassages = [];
  const passagesJson = readJson(path.join(dir, "passages.json"), warnings);
  if (passagesJson) for (const p of asArray(passagesJson)) extraPassages.push({ raw: p, fallbackWorkId: null });
  const passagesJsonl = path.join(dir, "passages.jsonl");
  if (fs.existsSync(passagesJsonl)) {
    for (const p of readJsonl(passagesJsonl, warnings)) extraPassages.push({ raw: p, fallbackWorkId: null });
  }
  const passagesDir = path.join(dir, "passages");
  if (fs.existsSync(passagesDir) && fs.statSync(passagesDir).isDirectory()) {
    for (const f of fs.readdirSync(passagesDir).sort()) {
      const fp = path.join(passagesDir, f);
      if (f.endsWith(".jsonl")) {
        for (const p of readJsonl(fp, warnings)) extraPassages.push({ raw: p, fallbackWorkId: null });
      } else if (f.endsWith(".json")) {
        const j = readJson(fp, warnings);
        if (j) for (const p of asArray(j)) extraPassages.push({ raw: p, fallbackWorkId: null });
      }
    }
  }

  const rawWorks = mergeBy([...topWorks, ...detailWorks], (w) => toStr(w.id) || JSON.stringify(w));
  const rawEditions = mergeBy([...topEditions, ...detailEditions], (e) => toStr(e.id) || JSON.stringify(e));
  const rawPersons = mergeBy([...topPersons, ...detailPersons], (p) => toStr(p.id) || JSON.stringify(p));
  const rawEdges = mergeBy([...topLineage, ...detailLineage], (e) => toStr(e.id) || JSON.stringify(e));
  const rawVersions = mergeBy([...topVersions, ...detailVersions], (v) => toStr(v.id) || JSON.stringify(v));

  const works = rawWorks.map(normWork);
  const editions = rawEditions.map(normEdition);
  const droppedTextUrls = [];
  for (const e of editions) {
    if (e.text_url && isGuessedTextUrl(e.text_url, e)) {
      droppedTextUrls.push({ edition_id: e.id, text_url: e.text_url, source_url: e.source_url });
      e.text_url_dropped = e.text_url;
      e.text_url = "";
    }
  }
  if (droppedTextUrls.length) {
    warnings.push(
      `Dropped ${droppedTextUrls.length} guessed text_url value(s) matching the old archive.org <id>/<id>_djvu.txt pattern for in.ernet.dli / in.gov items; source_url is used instead.`
    );
  }
  const persons = rawPersons.map(normPerson);
  const edges = rawEdges.map(normEdge);
  const versions = rawVersions.map(normVersion);
  const passages = mergeBy(
    [...detailPassages, ...extraPassages].map(({ raw, fallbackWorkId }, i) => normPassage(raw, i, fallbackWorkId)),
    (p) => p.id
  );

  const workById = new Map(works.map((w) => [w.id, w]));
  const personById = new Map(persons.map((p) => [p.id, p]));
  const editionById = new Map(editions.map((e) => [e.id, e]));

  // Lineage provenance: canon edges (le-...) are curated; extracted edges are
  // curated only when high-confidence between canonical works/persons. Junk
  // person names (libraries, uploaders, "Not Available", ...) are flagged so
  // the lineage explorer never shows them.
  const canonPersonIds = new Set();
  for (const e of edges) {
    if (isCanonEdge(e)) {
      if (e.from_type === "person") canonPersonIds.add(e.from_id);
      if (e.to_type === "person") canonPersonIds.add(e.to_id);
    }
  }
  const canonicalEndpoint = (type, id) =>
    type === "work" ? workById.get(id)?.status === "canonical" : type === "person" ? canonPersonIds.has(id) : false;
  const junkEndpoint = (type, id) => {
    if (!id || id === "null" || id === "unknown") return true;
    if (type === "person") return isJunkPersonName(personById.get(id)?.name || id);
    if (type === "work") {
      const w = workById.get(id);
      if (!w) return isJunkWorkName(id);
      return isJunkWorkName(workTitle(w)) || isJunkWorkName(id);
    }
    if (type === "translation") return isJunkWorkName(id);
    return false;
  };
  for (const e of edges) {
    e.origin = isCanonEdge(e) ? "canon" : "extracted";
    e.curated =
      e.origin === "canon" ||
      (e.confidence === "high" && canonicalEndpoint(e.from_type, e.from_id) && canonicalEndpoint(e.to_type, e.to_id));
    e.junk = junkEndpoint(e.from_type, e.from_id) || junkEndpoint(e.to_type, e.to_id);
  }

  // Fill passage work_id from its edition when the passage omitted it.
  for (const p of passages) {
    if (!p.work_id && p.edition_id) {
      const ed = editionById.get(p.edition_id);
      if (ed?.work_id) p.work_id = ed.work_id;
    }
  }

  const workSlugById = makeSlugMap(works, "work");
  const personSlugById = makeSlugMap(persons, "person");
  const editionSlugById = makeSlugMap(editions, "edition");

  const editionsByWork = new Map();
  for (const e of editions) {
    if (!e.work_id) continue;
    if (!editionsByWork.has(e.work_id)) editionsByWork.set(e.work_id, []);
    editionsByWork.get(e.work_id).push(e);
  }
  for (const list of editionsByWork.values()) {
    list.sort((a, b) => {
      const ya = parseInt(a.year, 10);
      const yb = parseInt(b.year, 10);
      if (Number.isFinite(ya) && Number.isFinite(yb) && ya !== yb) return ya - yb;
      if (Number.isFinite(ya) && !Number.isFinite(yb)) return -1;
      if (!Number.isFinite(ya) && Number.isFinite(yb)) return 1;
      return a.id.localeCompare(b.id);
    });
  }

  const versionsByWork = new Map();
  for (const v of versions) {
    if (!v.work_id) continue;
    if (!versionsByWork.has(v.work_id)) versionsByWork.set(v.work_id, []);
    versionsByWork.get(v.work_id).push(v);
  }
  for (const list of versionsByWork.values()) {
    list.sort((a, b) => a.seq - b.seq || a.id.localeCompare(b.id));
  }

  const passagesByWork = new Map();
  for (const p of passages) {
    if (!p.work_id) continue;
    if (!passagesByWork.has(p.work_id)) passagesByWork.set(p.work_id, []);
    passagesByWork.get(p.work_id).push(p);
  }

  const edgesByWork = new Map();
  const edgesByPerson = new Map();
  const edgesByEdition = new Map();
  const addTo = (map, key, edge) => {
    if (!key) return;
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(edge);
  };
  for (const e of edges) {
    if (e.from_type === "work") addTo(edgesByWork, e.from_id, e);
    if (e.to_type === "work") addTo(edgesByWork, e.to_id, e);
    if (e.from_type === "person") addTo(edgesByPerson, e.from_id, e);
    if (e.to_type === "person") addTo(edgesByPerson, e.to_id, e);
    if (e.evidence_edition_id) addTo(edgesByEdition, e.evidence_edition_id, e);
  }

  // ---- Topic layer (book-level subject tags) ----
  // Topics are subject tags on works, not passage mentions. Accepted shapes:
  //   topics.json { topics, topic_edges, work_topics } where work_topics is
  //     { work_id: { topic_id: count } }, { work_id: [{ topic_id, count }] }
  //     or [{ work_id, topic_id, count }]
  //   per-work detail files: topics: [{ topic_id, count }] (or string ids)
  //   legacy topic_mentions / topic.works / topic.passages arrays are rolled up
  //     to their work so older exports still produce book-level tags.
  const passageById = new Map(passages.map((p) => [p.id, p]));
  const editionByIdForTopics = new Map(editions.map((e) => [e.id, e]));
  const topicsJson = readJson(path.join(dir, "topics.json"), warnings);
  let rawTopics = [];
  const rawTopicEdges = [];
  const rawWorkTags = [];
  const rawEditionTags = [];
  const rawTopicMentions = [];
  const topicMentionCounts = {};
  const addWorkTag = (workId, topicId, count) => {
    const wid = toStr(workId);
    const tid = toStr(topicId);
    if (!wid || !tid) return;
    const c = toNum(count);
    rawWorkTags.push({ work_id: wid, topic_id: tid, count: c && c > 0 ? c : 1 });
  };
  const addWorkTagEntries = (workId, entries) => {
    for (const entry of normalizeWorkTopicEntries(entries)) {
      if (typeof entry === "string") addWorkTag(workId, entry, 1);
      else if (entry && typeof entry === "object") {
        const tid = toStr(entry.topic_id) || toStr(entry.id) || toStr(entry.topic);
        if (tid) addWorkTag(workId, tid, entry.count ?? entry.mentions ?? entry.mention_count);
      }
    }
  };
  const addEditionTag = (editionId, topicId, count) => {
    const eid = toStr(editionId);
    const tid = toStr(topicId);
    if (!eid || !tid) return;
    const c = toNum(count);
    rawEditionTags.push({ edition_id: eid, topic_id: tid, count: c && c > 0 ? c : 1 });
  };
  const addEditionTagEntries = (editionId, entries) => {
    for (const entry of normalizeWorkTopicEntries(entries)) {
      if (typeof entry === "string") addEditionTag(editionId, entry, 1);
      else if (entry && typeof entry === "object") {
        const tid = toStr(entry.topic_id) || toStr(entry.id) || toStr(entry.topic);
        if (tid) addEditionTag(editionId, tid, entry.count ?? entry.mentions ?? entry.mention_count);
      }
    }
  };
  const addMentionAsWorkTag = (m) => {
    if (!m || typeof m !== "object") return;
    let wid = toStr(m.work_id) || toStr(m.work);
    let eid = toStr(m.edition_id) || toStr(m.edition);
    const pid = toStr(m.passage_id) || toStr(m.passage);
    if (!wid && pid) {
      const p = passageById.get(pid);
      if (p) {
        wid = p.work_id;
        if (!eid) eid = p.edition_id;
      }
    }
    if (!wid && eid) {
      const e = editionByIdForTopics.get(eid);
      if (e) wid = e.work_id;
    }
    if (wid) addWorkTag(wid, toStr(m.topic_id) || toStr(m.topic), m.count ?? m.mentions ?? m.mention_count);
  };
  if (Array.isArray(topicsJson)) {
    rawTopics = topicsJson;
  } else if (topicsJson && typeof topicsJson === "object") {
    rawTopics = asArray(topicsJson.topics ?? topicsJson.items ?? []);
    rawTopicEdges.push(...asArray(topicsJson.topic_edges ?? topicsJson.edges ?? []));
    rawTopicMentions.push(...asArray(topicsJson.topic_mentions ?? topicsJson.mentions ?? []));
    if (topicsJson.mention_counts && typeof topicsJson.mention_counts === "object") {
      for (const [k, v] of Object.entries(topicsJson.mention_counts)) {
        if (typeof v === "number") topicMentionCounts[k] = v;
        else if (v && typeof v === "object" && v.count != null) topicMentionCounts[k] = v.count;
      }
    }
    if (topicsJson.mentions && !Array.isArray(topicsJson.mentions) && typeof topicsJson.mentions === "object") {
      for (const [k, v] of Object.entries(topicsJson.mentions)) {
        if (typeof v === "number") topicMentionCounts[k] = v;
        else if (v && typeof v === "object" && typeof v.count === "number") topicMentionCounts[k] = v.count;
      }
    }
    const wt = topicsJson.work_topics ?? topicsJson.workTopics;
    if (Array.isArray(wt)) {
      for (const entry of wt) {
        if (!entry || typeof entry !== "object") continue;
        addWorkTag(
          toStr(entry.work_id) || toStr(entry.work),
          toStr(entry.topic_id) || toStr(entry.topic),
          entry.count ?? entry.mentions ?? entry.mention_count
        );
      }
    } else if (wt && typeof wt === "object") {
      for (const [wid, entries] of Object.entries(wt)) addWorkTagEntries(wid, entries);
    }
    const et = topicsJson.edition_topics ?? topicsJson.editionTopics;
    if (Array.isArray(et)) {
      for (const entry of et) {
        if (!entry || typeof entry !== "object") continue;
        addEditionTag(
          toStr(entry.edition_id) || toStr(entry.edition),
          toStr(entry.topic_id) || toStr(entry.topic),
          entry.count ?? entry.mentions ?? entry.mention_count
        );
      }
    } else if (et && typeof et === "object") {
      for (const [eid, entries] of Object.entries(et)) addEditionTagEntries(eid, entries);
    }
    if (topicsJson.works && typeof topicsJson.works === "object" && !Array.isArray(topicsJson.works)) {
      for (const [wid, entries] of Object.entries(topicsJson.works)) addWorkTagEntries(wid, entries);
    }
    for (const t of rawTopics) {
      if (!t || typeof t !== "object") continue;
      const tid = toStr(t.id) || slugify(toStr(t.name) || "");
      if (!tid) continue;
      if (Array.isArray(t.works)) {
        for (const w of t.works) {
          if (typeof w === "string") addWorkTag(w, tid, 1);
          else if (w && typeof w === "object") {
            addWorkTag(toStr(w.work_id) || toStr(w.id), tid, w.count ?? w.mentions ?? w.mention_count);
          }
        }
      }
      if (Array.isArray(t.mentions)) {
        for (const m of t.mentions) {
          if (m && typeof m === "object") addMentionAsWorkTag({ topic_id: tid, ...m });
        }
      }
      if (Array.isArray(t.passages)) {
        for (const p of t.passages) {
          if (typeof p === "string") addMentionAsWorkTag({ topic_id: tid, passage_id: p });
          else if (p && typeof p === "object") addMentionAsWorkTag({ topic_id: tid, ...p });
        }
      }
    }
  }
  rawTopicEdges.push(...asArray(readJson(path.join(dir, "topic_edges.json"), warnings)));
  rawTopicMentions.push(...asArray(readJson(path.join(dir, "topic_mentions.json"), warnings)));
  for (const m of rawTopicMentions) addMentionAsWorkTag(m);
  for (const t of detailWorkTopics) addWorkTag(t.work_id, t.topic_id, t.count);

  const topics = mergeBy(
    rawTopics.map((raw, i) => {
      const t = normTopic(raw, i);
      if (t.mention_count == null && topicMentionCounts[t.id] != null) t.mention_count = toNum(topicMentionCounts[t.id]);
      return t;
    }),
    (t) => t.id
  );
  const topicById = new Map(topics.map((t) => [t.id, t]));
  const topicSlugById = makeSlugMap(topics, "topic");
  const topicEdges = mergeBy(rawTopicEdges.map(normTopicEdge), (e) => e.id).filter((e) => e.from_topic_id && e.to_topic_id);

  // One tag per (topic, work), keeping the highest count.
  const tagMap = new Map();
  for (const raw of rawWorkTags) {
    if (!raw.topic_id || !raw.work_id) continue;
    const key = `${raw.topic_id}|${raw.work_id}`;
    const prev = tagMap.get(key);
    if (!prev) tagMap.set(key, { topic_id: raw.topic_id, work_id: raw.work_id, count: raw.count });
    else if (raw.count > prev.count) prev.count = raw.count;
  }
  const topicMentions = [...tagMap.values()].map((m) => ({
    id: `wt:${m.topic_id}|${m.work_id}`,
    topic_id: m.topic_id,
    passage_id: "",
    edition_id: "",
    work_id: m.work_id,
    count: m.count > 0 ? m.count : 1,
    method: "tag",
    confidence: "unknown",
  }));

  const topicEdgesByTopic = new Map();
  const mentionsByTopic = new Map();
  const mentionsByWork = new Map();
  const mentionsByPassage = new Map();
  const mentionsByEdition = new Map();
  for (const e of topicEdges) {
    addTo(topicEdgesByTopic, e.from_topic_id, e);
    addTo(topicEdgesByTopic, e.to_topic_id, e);
  }
  for (const m of topicMentions) {
    addTo(mentionsByTopic, m.topic_id, m);
    addTo(mentionsByWork, m.work_id, m);
  }

  const topicWorks = new Map();
  const topicEditions = new Map();
  const topicPassages = new Map();
  const workTopicsByWork = new Map();
  const bump = (map, topicId, key, count) => {
    if (!topicId || !key) return;
    if (!map.has(topicId)) map.set(topicId, new Map());
    const inner = map.get(topicId);
    inner.set(key, Math.max(inner.get(key) || 0, count || 1));
  };
  for (const m of topicMentions) {
    bump(topicWorks, m.topic_id, m.work_id, m.count);
    if (!workTopicsByWork.has(m.work_id)) workTopicsByWork.set(m.work_id, new Map());
    const inner = workTopicsByWork.get(m.work_id);
    inner.set(m.topic_id, Math.max(inner.get(m.topic_id) || 0, m.count));
  }
  // Editions of a tagged work are editions of that topic.
  for (const [tid, worksMap] of topicWorks) {
    for (const [wid, count] of worksMap) {
      for (const e of editionsByWork.get(wid) || []) bump(topicEditions, tid, e.id, count);
    }
  }
  for (const raw of rawEditionTags) bump(topicEditions, raw.topic_id, raw.edition_id, raw.count);

  for (const t of topics) {
    const explicit = (mentionsByTopic.get(t.id) || []).reduce((acc, m) => acc + m.count, 0);
    t.mention_total = explicit || t.mention_count || 0;
    t.work_total = topicWorks.get(t.id)?.size || 0;
    t.edition_total = topicEditions.get(t.id)?.size || 0;
    t.passage_total = 0;
  }

  const topicsByType = new Map();
  for (const t of topics) {
    if (!topicsByType.has(t.type)) topicsByType.set(t.type, []);
    topicsByType.get(t.type).push(t);
  }
  for (const list of topicsByType.values()) {
    list.sort((a, b) => b.mention_total - a.mention_total || a.name.localeCompare(b.name));
  }

  const worksByAuthor = new Map();
  for (const w of works) {
    if (!w.author_id) continue;
    if (!worksByAuthor.has(w.author_id)) worksByAuthor.set(w.author_id, []);
    worksByAuthor.get(w.author_id).push(w);
  }
  const editionsByAuthor = new Map();
  for (const e of editions) {
    if (!e.author_id) continue;
    if (!editionsByAuthor.has(e.author_id)) editionsByAuthor.set(e.author_id, []);
    editionsByAuthor.get(e.author_id).push(e);
  }
  const childrenByWork = new Map();
  const partsByWork = new Map();
  for (const w of works) {
    if (w.parent_work_id) addTo(childrenByWork, w.parent_work_id, w);
    if (w.part_of_work_id) addTo(partsByWork, w.part_of_work_id, w);
  }

  const categoryCounts = new Map();
  const subCounts = new Map();
  for (const w of works) {
    categoryCounts.set(w.category, (categoryCounts.get(w.category) || 0) + 1);
    if (w.subcategory) {
      const k = `${w.category}/${w.subcategory}`;
      subCounts.set(k, (subCounts.get(k) || 0) + 1);
    }
  }

  const sourceSet = new Set(editions.map((e) => e.source).filter(Boolean));
  const stats = {
    works: works.length,
    editions: editions.length,
    persons: persons.length,
    passages: passages.length,
    versions: versions.length,
    lineage_edges: edges.length,
    lineage_curated: edges.filter((e) => e.curated && !e.junk).length,
    lineage_extracted: edges.filter((e) => !e.curated && !e.junk).length,
    lineage_junk: edges.filter((e) => e.junk).length,
    topics: topics.length,
    topic_edges: topicEdges.length,
    topic_mentions: topicMentions.length,
    sources: Array.isArray(statsJson.sources)
      ? statsJson.sources.length
      : typeof statsJson.sources === "number"
        ? statsJson.sources
        : sourceSet.size,
    categories: new Set(works.map((w) => w.category)).size,
    generated_at: toStr(statsJson.generated_at || statsJson.updated_at || statsJson.exported_at || statsJson.built_at),
    raw: statsJson,
  };

  return {
    source: {
      dir,
      isFixture,
      label: isFixture ? "Sample fixture data" : "Catalog export",
      generatedAt: stats.generated_at,
    },
    works,
    editions,
    persons,
    edges,
    versions,
    passages,
    topics,
    topicEdges,
    topicMentions,
    workById,
    personById,
    editionById,
    topicById,
    passageById,
    workSlugById,
    personSlugById,
    editionSlugById,
    topicSlugById,
    editionsByWork,
    versionsByWork,
    passagesByWork,
    edgesByWork,
    edgesByPerson,
    edgesByEdition,
    worksByAuthor,
    editionsByAuthor,
    childrenByWork,
    partsByWork,
    categoryCounts,
    subCounts,
    topicEdgesByTopic,
    mentionsByTopic,
    mentionsByWork,
    mentionsByPassage,
    mentionsByEdition,
    topicWorks,
    topicEditions,
    topicPassages,
    workTopicsByWork,
    topicsByType,
    droppedTextUrls,
    stats,
    warnings,
  };
}

export function workTitle(w) {
  if (!w) return null;
  return w.title_translit || w.title_en || w.title_sa || w.id;
}

export function editionLabel(e) {
  if (!e) return null;
  return e.title || e.id;
}
