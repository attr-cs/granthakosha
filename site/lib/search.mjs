// Builds the client-side search index and lineage graph payload.
// Emitted as JS files (window.GK_INDEX / window.GK_PASSAGES / window.GK_LINEAGE)
// so the built site also works when opened directly from disk (file://).

import { workTitle } from "./data.mjs";
import { categoryLabel, TOPIC_TYPES } from "./taxonomy.mjs";

export function buildSearchIndex(data) {
  const works = data.works.map((w) => ({
    id: w.id,
    url: `work/${data.workSlugById.get(w.id)}.html`,
    title_sa: w.title_sa,
    title_translit: w.title_translit,
    title_en: w.title_en,
    aliases: w.aliases,
    category: w.category,
    subcategory: w.subcategory,
    author: w.author_id ? data.personById.get(w.author_id)?.name || w.author_id : null,
    author_id: w.author_id,
    description: w.description ? w.description.slice(0, 600) : null,
    status: w.status,
  }));

  const editions = data.editions.map((e) => {
    const w = e.work_id ? data.workById.get(e.work_id) : null;
    return {
      id: e.id,
      url: `edition/${data.editionSlugById.get(e.id)}.html`,
      work_id: e.work_id,
      work_title: w ? workTitle(w) : null,
      title: e.title,
      type: e.type,
      author: e.author_id ? data.personById.get(e.author_id)?.name || e.author_id : null,
      editor: e.editor,
      publisher: e.publisher,
      year: e.year,
      language: e.language,
      script: e.script,
      source: e.source,
      quality: e.quality,
      source_url: e.source_url,
      text_url: e.text_url,
      download_url: e.download_url,
    };
  });

  const persons = data.persons.map((p) => ({
    id: p.id,
    url: `person/${data.personSlugById.get(p.id)}.html`,
    name: p.name,
    aliases: p.aliases,
    roles: p.roles,
    dates: p.dates,
    tradition: p.tradition,
    bio: p.bio ? p.bio.slice(0, 500) : null,
  }));

  const passages = data.passages.map((p) => ({
    id: p.id,
    work_id: p.work_id,
    edition_id: p.edition_id,
    location: p.location,
    text: p.text ? p.text.slice(0, 6000) : null,
    lang: p.lang,
    translation: p.translation ? p.translation.slice(0, 6000) : null,
    translation_lang: p.translation_lang,
    source_url: p.source_url,
  }));

  return { works, editions, persons, passages };
}

export function buildTopicsData(data) {
  const topics = data.topics.map((t) => ({
    id: t.id,
    url: `topic/${data.topicSlugById.get(t.id)}.html`,
    name: t.name,
    name_sa: t.name_sa,
    aliases: t.aliases,
    type: t.type,
    description: t.description ? t.description.slice(0, 600) : null,
    status: t.status,
    mention_total: t.mention_total,
    work_total: t.work_total,
    edition_total: t.edition_total,
    passage_total: t.passage_total,
  }));
  const edges = data.topicEdges.map((e) => ({
    from: e.from_topic_id,
    to: e.to_topic_id,
    relation: e.relation,
    confidence: e.confidence,
  }));
  const mentions = data.topicMentions.map((m) => ({
    topic_id: m.topic_id,
    work_id: m.work_id,
    edition_id: m.edition_id,
    passage_id: m.passage_id,
    count: m.count,
  }));
  const mapToObj = (map) => {
    const out = {};
    for (const [tid, inner] of map) out[tid] = Object.fromEntries(inner);
    return out;
  };
  return {
    topics,
    edges,
    mentions,
    types: Object.fromEntries(TOPIC_TYPES.map((t) => [t.id, t.singular])),
    workCounts: mapToObj(data.topicWorks),
    editionCounts: mapToObj(data.topicEditions),
    passageCounts: mapToObj(data.topicPassages),
  };
}

export function buildLineageData(data) {
  const nodeMap = new Map();
  const ensureWork = (id) => {
    const key = `work:${id}`;
    if (nodeMap.has(key)) return key;
    const w = data.workById.get(id);
    nodeMap.set(key, {
      key,
      type: "work",
      id,
      label: w ? workTitle(w) : id || "unknown",
      sa: w?.title_sa || null,
      sub: w ? categoryLabel(w.category) : "unresolved reference",
      url: w ? `work/${data.workSlugById.get(id)}.html` : null,
    });
    return key;
  };
  const ensurePerson = (id) => {
    const key = `person:${id}`;
    if (nodeMap.has(key)) return key;
    const p = data.personById.get(id);
    nodeMap.set(key, {
      key,
      type: "person",
      id,
      label: p ? p.name : id || "unknown",
      sa: null,
      sub: p ? p.tradition || p.roles.join(", ") || "person" : "unresolved reference",
      url: p ? `person/${data.personSlugById.get(id)}.html` : null,
    });
    return key;
  };
  const ensureOther = (type, id) => {
    const key = `${type}:${id}`;
    if (nodeMap.has(key)) return key;
    nodeMap.set(key, {
      key,
      type,
      id,
      label: id || type || "unknown",
      sa: null,
      sub: type === "translation" ? "translation" : type || "other",
      url: null,
    });
    return key;
  };
  const ensureNode = (type, id) => {
    if (type === "work") return ensureWork(id);
    if (type === "person") return ensurePerson(id);
    return ensureOther(type, id);
  };

  const edges = [];
  for (const e of data.edges) {
    if (e.junk) continue;
    ensureNode(e.from_type, e.from_id);
    ensureNode(e.to_type, e.to_id);
    const evEd = e.evidence_edition_id ? data.editionById.get(e.evidence_edition_id) : null;
    edges.push({
      id: e.id,
      from: `${e.from_type}:${e.from_id}`,
      to: `${e.to_type}:${e.to_id}`,
      from_type: e.from_type,
      to_type: e.to_type,
      relation: e.relation,
      confidence: e.confidence,
      curated: !!e.curated,
      origin: e.origin || (e.curated ? "canon" : "extracted"),
      evidence_quote: e.evidence_quote,
      evidence_edition_id: e.evidence_edition_id,
      evidence_edition_url: evEd ? `edition/${data.editionSlugById.get(evEd.id)}.html` : null,
      source_url: e.source_url,
    });
  }

  const degree = new Map();
  for (const e of edges) {
    degree.set(e.from, (degree.get(e.from) || 0) + 1);
    degree.set(e.to, (degree.get(e.to) || 0) + 1);
  }
  const nodes = [...nodeMap.values()].map((n) => ({ ...n, degree: degree.get(n.key) || 0 }));
  const connectedWorks = new Set(nodes.filter((n) => n.type === "work").map((n) => n.id));
  const connectedPersons = new Set(nodes.filter((n) => n.type === "person").map((n) => n.id));

  return {
    nodes,
    edges,
    unconnected: {
      works: data.works.filter((w) => !connectedWorks.has(w.id)).length,
      persons: data.persons.filter((p) => !connectedPersons.has(p.id)).length,
    },
  };
}
