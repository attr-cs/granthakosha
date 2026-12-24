// Page renderers. Every function returns a complete HTML document string.
// All catalog values are escaped; missing values render as "—" (unknown).

import {
  esc,
  safeUrl,
  unknown,
  fmt,
  fmtText,
  bytes,
  badge,
  qualityBadge,
  statusBadge,
  confidenceBadge,
  typeBadge,
  extLink,
  layout,
  pageHead,
  emptyState,
} from "./html.mjs";
import {
  CATEGORIES,
  CATEGORY_BY_ID,
  TOPIC_TYPES,
  TOPIC_TYPE_BY_ID,
  categoryLabel,
  subcategoryLabel,
  categoryOrder,
  normalizeCategory,
  slugify,
  topicTypeLabel,
  topicTypeOrder,
} from "./taxonomy.mjs";
import { workTitle, editionLabel } from "./data.mjs";
import { PATHS, GLOSSARY, QUALITY_FLAGS } from "./learn.mjs";

const REL_LABELS = {
  guru_of: "guru of",
  shishya_of: "shishya of",
  commentary_on: "commentary on",
  translation_of: "translation of",
  quotes: "quotes",
  cites: "cites",
  part_of: "part of",
  authored_by: "authored by",
  commented_by: "commented by",
  translated_by: "translated by",
  revised_by: "revised by",
  related: "related to",
};

const REL_ORDER = [
  "commentary_on",
  "translation_of",
  "authored_by",
  "guru_of",
  "shishya_of",
  "quotes",
  "cites",
  "part_of",
  "commented_by",
  "translated_by",
  "revised_by",
];

function relLabel(relation) {
  return REL_LABELS[relation] || String(relation || "related").replace(/_/g, " ");
}

function truncate(s, n) {
  const str = String(s ?? "");
  if (str.length <= n) return str;
  const cut = str.slice(0, n);
  const sp = cut.lastIndexOf(" ");
  return (sp > n * 0.6 ? cut.slice(0, sp) : cut).replace(/[\s,;:.]+$/, "") + "…";
}

function normalizeText(s) {
  return String(s ?? "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\u0900-\u097f]+/g, " ")
    .trim();
}

function workHref(data, id, rel) {
  const slug = data.workSlugById.get(id);
  return slug ? `${rel}work/${slug}.html` : null;
}

function personHref(data, id, rel) {
  const slug = data.personSlugById.get(id);
  return slug ? `${rel}person/${slug}.html` : null;
}

function editionHref(data, id, rel) {
  const slug = data.editionSlugById.get(id);
  return slug ? `${rel}edition/${slug}.html` : null;
}

function workLink(data, id, rel, label = null) {
  if (!id) return unknown();
  const w = data.workById.get(id);
  const href = workHref(data, id, rel);
  const text = label || (w ? workTitle(w) : id);
  if (href) return `<a href="${href}">${esc(text)}</a>`;
  return `<span class="unresolved" title="Referenced id not found in the catalog">${esc(text)}</span>`;
}

function personLink(data, id, rel, label = null) {
  if (!id) return unknown();
  const p = data.personById.get(id);
  const href = personHref(data, id, rel);
  const text = label || (p ? p.name : id);
  if (href) return `<a href="${href}">${esc(text)}</a>`;
  return `<span class="unresolved" title="Referenced id not found in the catalog">${esc(text)}</span>`;
}

function editionLink(data, id, rel, label = null) {
  if (!id) return unknown();
  const e = data.editionById.get(id);
  const href = editionHref(data, id, rel);
  const text = label || (e ? editionLabel(e) : id);
  if (href) return `<a href="${href}">${esc(text)}</a>`;
  return `<span class="unresolved" title="Referenced id not found in the catalog">${esc(text)}</span>`;
}

function topicHref(data, id, rel) {
  const slug = data.topicSlugById.get(id);
  return slug ? `${rel}topic/${slug}.html` : null;
}

function topicLink(data, id, rel, label = null) {
  if (!id) return unknown();
  const t = data.topicById.get(id);
  const href = topicHref(data, id, rel);
  const text = label || (t ? t.name : id);
  if (href) return `<a href="${href}">${esc(text)}</a>`;
  return `<span class="unresolved" title="Referenced topic not found in the catalog">${esc(text)}</span>`;
}

function topicTypeBadge(type) {
  const key = TOPIC_TYPE_BY_ID.has(type) ? type : "other";
  return badge(topicTypeLabel(key, true), "neutral", `Topic type: ${topicTypeLabel(key, true)}`);
}

function topicChip(data, t, rel) {
  const slug = data.topicSlugById.get(t.id);
  return `<a class="chip" href="${rel}topic/${slug}.html">${esc(t.name)}${t.name_sa ? ` <span class="sa-inline" lang="sa">${esc(t.name_sa)}</span>` : ""} <span class="chip-count">${t.mention_total}</span></a>`;
}

function topicCard(data, t, rel) {
  const slug = data.topicSlugById.get(t.id);
  return `<a class="topic-card" href="${rel}topic/${slug}.html">
    <span class="topic-card-head"><span class="topic-name">${esc(t.name)}</span>${t.name_sa ? `<span class="sa-inline" lang="sa">${esc(t.name_sa)}</span>` : ""}</span>
    ${t.description ? `<span class="topic-desc muted">${esc(truncate(t.description, 120))}</span>` : ""}
    <span class="topic-stats small muted">${t.mention_total} mention${t.mention_total === 1 ? "" : "s"} · ${t.work_total} work${t.work_total === 1 ? "" : "s"}</span>
  </a>`;
}

function endpointLink(data, type, id, rel) {
  if (!id) return unknown();
  if (type === "work") return workLink(data, id, rel);
  if (type === "person") return personLink(data, id, rel);
  return `<span class="unresolved">${esc(id)}</span>`;
}

function edgeRow(data, e, rel) {
  const evEd = e.evidence_edition_id ? data.editionById.get(e.evidence_edition_id) : null;
  const meta = [];
  meta.push(confidenceBadge(e.confidence));
  if (e.evidence_edition_id) {
    meta.push(`<span class="small">Evidence: ${editionLink(data, e.evidence_edition_id, rel)}</span>`);
  }
  if (safeUrl(e.source_url)) meta.push(`<span class="small">${extLink(e.source_url, "Source")}</span>`);
  return `<li class="edge-row">
    <div class="edge-main">${endpointLink(data, e.from_type, e.from_id, rel)} <span class="edge-rel">${esc(relLabel(e.relation))}</span> ${endpointLink(data, e.to_type, e.to_id, rel)}</div>
    <div class="edge-meta">${meta.join(" ")}</div>
    ${e.evidence_quote ? `<blockquote class="evidence">“${esc(e.evidence_quote)}”</blockquote>` : ""}
  </li>`;
}

function edgeList(data, edges, rel) {
  return `<ul class="edge-list">${edges.map((e) => edgeRow(data, e, rel)).join("")}</ul>`;
}

function groupEdgesByRelation(edges) {
  const groups = new Map();
  for (const e of edges) {
    if (!groups.has(e.relation)) groups.set(e.relation, []);
    groups.get(e.relation).push(e);
  }
  return [...groups.entries()].sort((a, b) => {
    const ia = REL_ORDER.indexOf(a[0]);
    const ib = REL_ORDER.indexOf(b[0]);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a[0].localeCompare(b[0]);
  });
}

function workCard(data, w, rel) {
  const slug = data.workSlugById.get(w.id);
  const edCount = (data.editionsByWork.get(w.id) || []).length;
  const pCount = (data.passagesByWork.get(w.id) || []).length;
  const author = w.author_id ? data.personById.get(w.author_id) : null;
  return `<article class="work-card">
    <div class="work-card-top">
      ${w.title_sa ? `<p class="sa-card" lang="sa">${esc(w.title_sa)}</p>` : ""}
      <h3><a href="${rel}work/${slug}.html">${esc(workTitle(w))}</a></h3>
      ${w.title_en && w.title_translit ? `<p class="work-card-en">${esc(w.title_en)}</p>` : ""}
    </div>
    <div class="work-card-meta">
      <span class="badge badge-neutral">${esc(categoryLabel(w.category))}</span>
      ${author ? `<span class="small">${esc(author.name)}</span>` : ""}
      ${w.status !== "canonical" ? statusBadge(w.status) : ""}
    </div>
    <p class="work-card-stats small muted">${edCount} edition${edCount === 1 ? "" : "s"} · ${pCount} passage${pCount === 1 ? "" : "s"}</p>
  </article>`;
}

function categoryCard(c, count, href) {
  return `<a class="category-card${count ? "" : " is-empty"}" href="${href}">
    <span class="cat-sa" lang="sa">${esc(c.sa)}</span>
    <span class="cat-name">${esc(c.label)}</span>
    <span class="cat-count">${count} work${count === 1 ? "" : "s"}</span>
  </a>`;
}

function pickFeaturedWorks(data, limit = 8) {
  const preferred = [
    "bhagavad-gita",
    "rigveda",
    "brahma-sutras",
    "yoga-sutras",
    "ramayana",
    "mahabharata",
    "isha-upanishad",
    "brihadaranyaka-upanishad",
    "bhagavata-purana",
    "samkhyakarika",
  ];
  const picked = [];
  const seen = new Set();
  for (const id of preferred) {
    const w = data.workById.get(id);
    if (w && !seen.has(w.id)) {
      picked.push(w);
      seen.add(w.id);
    }
  }
  if (picked.length < limit) {
    const rest = data.works
      .filter((w) => !seen.has(w.id))
      .sort((a, b) => categoryOrder(a.category) - categoryOrder(b.category) || workTitle(a).localeCompare(workTitle(b)));
    for (const w of rest) {
      if (picked.length >= limit) break;
      picked.push(w);
      seen.add(w.id);
    }
  }
  return picked.slice(0, limit);
}

// ---------------------------------------------------------------- Home

export function renderHome(data, site) {
  const rel = "";
  const s = data.stats;
  const featured = pickFeaturedWorks(data);
  const body = `
<section class="hero">
  <p class="hero-sa" lang="sa">ग्रन्थकोश</p>
  <h1>A treasury of Hindu and Vedic texts, structured and verifiable.</h1>
  <p class="lede">Search titles, authors and full text. Every edition carries its provenance; every lineage link carries its evidence. Unknown fields are shown as <span class="unknown" title="Not recorded in the catalog">—</span>.</p>
  <form class="search-form search-form-lg" action="search.html" method="get" role="search">
    <label class="sr-only" for="home-q">Search the catalog</label>
    <input id="home-q" name="q" type="search" placeholder="Search texts, authors, verses, pages…" autocomplete="off">
    <button type="submit">Search</button>
  </form>
  <div class="quick-links">
    <span class="muted">Try:</span>
    <a href="search.html?q=dharma">dharma</a>
    <a href="search.html?q=upanishad">upanishad</a>
    <a href="search.html?q=yoga">yoga</a>
    <a href="search.html?q=2.47">2.47</a>
    <a href="topics.html">topics →</a>
  </div>
</section>

<section class="stats-grid" aria-label="Catalog statistics">
  <a class="stat-card" href="browse.html"><span class="stat-num">${s.works.toLocaleString("en-US")}</span><span class="stat-label">Works</span></a>
  <a class="stat-card" href="search.html?type=editions"><span class="stat-num">${s.editions.toLocaleString("en-US")}</span><span class="stat-label">Editions</span></a>
  <a class="stat-card" href="search.html?type=passages"><span class="stat-num">${s.passages.toLocaleString("en-US")}</span><span class="stat-label">Passages</span></a>
  <a class="stat-card" href="lineage.html"><span class="stat-num">${s.persons.toLocaleString("en-US")}</span><span class="stat-label">Persons</span></a>
</section>
<p class="stats-sub muted">${s.topics.toLocaleString("en-US")} topics · ${s.versions.toLocaleString("en-US")} timeline events · ${s.lineage_edges.toLocaleString("en-US")} lineage edges · ${s.sources.toLocaleString("en-US")} source${s.sources === 1 ? "" : "s"} · ${s.categories} categories in use</p>

<section class="home-section">
  <div class="section-head"><h2>Browse by category</h2><a href="browse.html">All categories →</a></div>
  <div class="category-grid">
    ${CATEGORIES.map((c) => categoryCard(c, data.categoryCounts.get(c.id) || 0, `browse/${c.id}.html`)).join("")}
  </div>
</section>

${
  data.topics.length
    ? `<section class="home-section">
  <div class="section-head"><h2>Browse topics</h2><a href="topics.html">All topics →</a></div>
  <p class="muted section-note">Search a topic — Dharma, Shiva, Sandhya, Ashvamedha — and get the works, editions and passages where it appears, ranked, with citations.</p>
  <div class="category-grid">
    ${TOPIC_TYPES.filter((tp) => (data.topicsByType.get(tp.id) || []).length)
      .map((tp) => {
        const count = (data.topicsByType.get(tp.id) || []).length;
        return `<a class="category-card" href="topics.html#${tp.id}"><span class="cat-name">${esc(tp.label)}</span><span class="cat-count">${count} topic${count === 1 ? "" : "s"}</span></a>`;
      })
      .join("")}
  </div>
  <div class="chip-row">${[...data.topics]
    .sort((a, b) => b.mention_total - a.mention_total || a.name.localeCompare(b.name))
    .slice(0, 12)
    .map((t) => topicChip(data, t, rel))
    .join("")}</div>
</section>`
    : ""
}

<section class="home-section">
  <div class="section-head"><h2>Beginner paths</h2><a href="learn.html">All paths →</a></div>
  <div class="path-grid">
    ${PATHS.slice(0, 4)
      .map(
        (p) => `<a class="path-card" href="learn.html#${p.id}">
      <span class="badge badge-accent">${esc(p.level)}</span>
      <h3>${esc(p.title)}</h3>
      <p class="muted">${esc(truncate(p.intro, 150))}</p>
      <span class="path-more">Start path →</span>
    </a>`
      )
      .join("")}
  </div>
</section>

${
  featured.length
    ? `<section class="home-section">
  <div class="section-head"><h2>Start with these works</h2><a href="search.html">Search all →</a></div>
  <div class="work-grid">${featured.map((w) => workCard(data, w, rel)).join("")}</div>
</section>`
    : ""
}

<section class="home-section">
  <div class="section-head"><h2>How to read this catalog</h2><a href="about.html">About &amp; data →</a></div>
  <div class="explainer-grid">
    <div class="explainer"><h3>Editions &amp; provenance</h3><p class="muted">Every scan, e-text, translation and commentary is an edition with its own source, publisher, year, language, quality flag and download or read link.</p></div>
    <div class="explainer"><h3>Versions timeline</h3><p class="muted">Each work can carry a git-log-like timeline: composed, revised, commented, translated, printed, scanned, digitized — with dates and actors where recorded.</p></div>
    <div class="explainer"><h3>Lineage</h3><p class="muted">Works and persons are connected by commentary, translation, authorship, quotation and guru–shishya links, each with its confidence and evidence.</p></div>
    <div class="explainer"><h3>Quality flags</h3><p class="muted">Broken, truncated, partial, low-OCR and unverified items are flagged, never silently dropped. Unknown values are shown as <span class="unknown" title="Not recorded in the catalog">—</span>.</p></div>
  </div>
</section>`;

  return layout({
    title: "Home",
    description: "Granthakosha — search and browse a public, deduplicated, structured catalog of Hindu and Vedic texts with lineage, versions, provenance and full-text search.",
    rel,
    active: "home",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Search

export function renderSearchPage(data, site) {
  const rel = "";
  const langs = new Set();
  for (const e of data.editions) if (e.language) langs.add(e.language);
  for (const p of data.passages) {
    if (p.lang) langs.add(p.lang);
    if (p.translation_lang) langs.add(p.translation_lang);
  }
  const langOptions = [...langs].sort((a, b) => a.localeCompare(b)).map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
  const catOptions = CATEGORIES.map(
    (c) => `<option value="${esc(c.id)}">${esc(c.label)} (${data.categoryCounts.get(c.id) || 0})</option>`
  ).join("");

  const body = `
${pageHead({
  kicker: "Search",
  title: "Search the catalog",
  sub: "Topics, works, editions, persons and full-text passages. Type a topic such as dharma or shiva to get its topic page plus the works, editions and passages where it appears, ranked, with citations.",
})}
<form class="search-form search-form-lg" id="search-form" action="search.html" method="get" role="search">
  <label class="sr-only" for="search-q">Search query</label>
  <input id="search-q" name="q" type="search" placeholder="Search topics, titles, authors, verses, pages…" autocomplete="off">
  <button type="submit">Search</button>
</form>
<div class="search-controls">
  <div class="tabs" role="tablist" aria-label="Result type" id="search-tabs">
    <button type="button" role="tab" data-type="all" aria-selected="true">All</button>
    <button type="button" role="tab" data-type="topics" aria-selected="false">Topics</button>
    <button type="button" role="tab" data-type="works" aria-selected="false">Works</button>
    <button type="button" role="tab" data-type="editions" aria-selected="false">Editions</button>
    <button type="button" role="tab" data-type="passages" aria-selected="false">Passages</button>
    <button type="button" role="tab" data-type="persons" aria-selected="false">Persons</button>
  </div>
  <div class="filter-row">
    <label class="filter-field">Category
      <select id="filter-category"><option value="">All categories</option>${catOptions}</select>
    </label>
    <label class="filter-field">Language
      <select id="filter-lang"><option value="">All languages</option>${langOptions}</select>
    </label>
    <button type="button" id="clear-filters" class="btn-ghost" hidden>Clear filters</button>
  </div>
  <div id="active-work" class="active-work" hidden></div>
</div>
<div id="search-status" class="search-status" role="status" aria-live="polite">Loading search index…</div>
<div id="search-results" class="search-results"></div>
<noscript>
  <div class="empty-state">
    <p class="empty-title">Search needs JavaScript</p>
    <p class="muted">The search index is a static file loaded in your browser. Enable JavaScript, or browse the catalog by category from the <a href="browse.html">Browse page</a>.</p>
  </div>
</noscript>`;

  return layout({
    title: "Search",
    description: "Search works, editions, persons and full-text passages across the Granthakosha catalog.",
    rel,
    active: "search",
    body,
    site,
    scripts: [{ src: "data/index.js" }, { src: "assets/search.js" }],
  });
}

// ---------------------------------------------------------------- Work

export function renderWork(data, site, w) {
  const rel = "../";
  const slug = data.workSlugById.get(w.id);
  const editions = data.editionsByWork.get(w.id) || [];
  const versions = data.versionsByWork.get(w.id) || [];
  const passages = data.passagesByWork.get(w.id) || [];
  const edges = data.edgesByWork.get(w.id) || [];
  const subLabel = w.subcategory ? subcategoryLabel(w.category, w.subcategory) : null;
  const author = w.author_id ? data.personById.get(w.author_id) : null;
  const parent = w.parent_work_id ? data.workById.get(w.parent_work_id) : null;
  const partOf = w.part_of_work_id ? data.workById.get(w.part_of_work_id) : null;

  const breadcrumb = `<nav class="breadcrumb" aria-label="Breadcrumb">
    <a href="../index.html">Home</a><span class="sep">/</span>
    <a href="../browse.html">Browse</a><span class="sep">/</span>
    <a href="../browse/${esc(w.category)}.html">${esc(categoryLabel(w.category))}</a>
    ${subLabel ? `<span class="sep">/</span><span>${esc(subLabel)}</span>` : ""}
    <span class="sep">/</span><span aria-current="page">${esc(workTitle(w))}</span>
  </nav>`;

  const head = `<header class="work-head">
    <div class="work-titles">
      ${w.title_sa ? `<p class="sa-title-lg" lang="sa">${esc(w.title_sa)}</p>` : ""}
      <h1>${esc(workTitle(w))}</h1>
      ${w.title_translit && w.title_en ? `<p class="alt-title">${esc(w.title_en)}</p>` : ""}
      ${w.aliases.length ? `<p class="aliases">Also known as: ${w.aliases.map((a) => esc(a)).join(", ")}</p>` : ""}
    </div>
    <div class="badge-row">
      ${statusBadge(w.status)}
      <a class="badge badge-neutral" href="../browse/${esc(w.category)}.html">${esc(categoryLabel(w.category))}</a>
      ${subLabel ? `<span class="badge badge-neutral">${esc(subLabel)}</span>` : ""}
      ${w.category_raw && w.category === "other" && w.category_raw.toLowerCase() !== "other" ? `<span class="badge badge-warn" title="Original category value recorded in the catalog">raw category: ${esc(w.category_raw)}</span>` : ""}
    </div>
  </header>
  ${w.description ? `<p class="lede work-desc">${esc(w.description)}</p>` : ""}`;

  const facts = `<section class="work-facts" aria-label="Work facts">
    <dl class="facts">
      <div><dt>Author</dt><dd>${w.author_id ? personLink(data, w.author_id, rel) : unknown()}</dd></div>
      <div><dt>Tradition</dt><dd>${fmt(w.tradition)}</dd></div>
      <div><dt>Language</dt><dd>${fmt(w.language)}</dd></div>
      <div><dt>Script</dt><dd>${fmt(w.script)}</dd></div>
      <div><dt>Period (traditional)</dt><dd>${fmt(w.period_traditional)}</dd></div>
      <div><dt>Period (scholarly)</dt><dd>${fmt(w.period_scholarly)}</dd></div>
      <div><dt>Parent work</dt><dd>${w.parent_work_id ? workLink(data, w.parent_work_id, rel) : unknown()}</dd></div>
      <div><dt>Part of</dt><dd>${w.part_of_work_id ? workLink(data, w.part_of_work_id, rel) : unknown()}</dd></div>
      <div><dt>Status</dt><dd>${statusBadge(w.status)}</dd></div>
      <div><dt>Catalog ID</dt><dd><code>${esc(w.id)}</code></dd></div>
    </dl>
  </section>
  <div class="action-row">
    <a class="btn" href="../search.html?work=${encodeURIComponent(w.id)}">Search inside this work${passages.length ? ` · ${passages.length} passage${passages.length === 1 ? "" : "s"}` : ""}</a>
    <a class="btn btn-ghost" href="../lineage.html?focus=work:${encodeURIComponent(w.id)}">View in lineage explorer</a>
  </div>`;

  const editionsSection = `<section class="work-section" id="editions">
    <div class="section-head"><h2>Editions <span class="count">${editions.length}</span></h2></div>
    ${
      editions.length
        ? `<div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Edition</th><th>Type</th><th>Author / Editor</th><th>Publisher · Year</th><th>Language</th><th>Source</th><th>Pages</th><th>Quality</th><th>Links</th></tr></thead>
        <tbody>
        ${editions
          .slice(0, 200)
          .map((e) => {
            const links = [`<a href="../edition/${data.editionSlugById.get(e.id)}.html">Details</a>`];
            if (safeUrl(e.text_url)) links.push(extLink(e.text_url, "Read"));
            if (safeUrl(e.source_url)) links.push(extLink(e.source_url, "Source"));
            if (safeUrl(e.download_url)) links.push(extLink(e.download_url, "Download"));
            return `<tr>
              <td><a href="../edition/${data.editionSlugById.get(e.id)}.html">${esc(e.title || e.id)}</a>
                ${e.duplicate_of ? `<div class="small muted">Duplicate of ${esc(e.duplicate_of)}</div>` : ""}
                <div class="small muted mono">${esc(e.id)}</div></td>
              <td>${typeBadge(e.type)}</td>
              <td>${e.author_id ? personLink(data, e.author_id, rel) : fmt(e.editor)}${e.author_id && e.editor ? `<div class="small muted">ed. ${esc(e.editor)}</div>` : ""}</td>
              <td>${fmt(e.publisher)}<div class="small muted">${fmt(e.year)}</div></td>
              <td>${fmt(e.language)}${e.script ? `<div class="small muted">${esc(e.script)}</div>` : ""}</td>
              <td>${fmt(e.source)}</td>
              <td>${fmt(e.pages)}</td>
              <td>${qualityBadge(e.quality)}</td>
              <td class="links-cell">${links.join(" · ")}</td>
            </tr>`;
          })
          .join("")}
        </tbody>
      </table>
    </div>${editions.length > 200 ? `<p class="small muted">Showing 200 of ${editions.length} editions. <a href="../search.html?work=${encodeURIComponent(w.id)}&amp;type=editions">Search all editions →</a></p>` : ""}`
        : emptyState("No editions recorded yet", "Editions appear here as the catalog harvests and validates them.")
    }
  </section>`;

  const versionsSection = `<section class="work-section" id="versions">
    <div class="section-head"><h2>Versions timeline <span class="count">${versions.length}</span></h2></div>
    ${
      versions.length
        ? `<ol class="timeline">
      ${versions
        .map((v) => {
          const dateText = v.date_label || [v.date_start, v.date_end].filter(Boolean).join(" – ");
          return `<li class="timeline-item">
          <div class="timeline-body">
            <div class="timeline-head"><span class="badge badge-accent">${esc(v.event)}</span> <span class="timeline-date">${fmt(dateText)}</span></div>
            ${v.actor_id ? `<p class="small">Actor: ${personLink(data, v.actor_id, rel)}</p>` : ""}
            ${v.notes ? `<p>${esc(v.notes)}</p>` : ""}
            <p class="small muted">${v.edition_id ? `Edition: ${editionLink(data, v.edition_id, rel)}` : ""}${v.edition_id && safeUrl(v.source_url) ? " · " : ""}${safeUrl(v.source_url) ? extLink(v.source_url, "Source") : ""}</p>
          </div>
        </li>`;
        })
        .join("")}
    </ol>`
        : emptyState("No versions recorded yet", "Timeline events (composed, revised, commented, translated, printed, scanned, digitized) appear here when the catalog records them.")
    }
  </section>`;

  // Lineage groups
  const commentaryEdges = edges.filter((e) => e.relation === "commentary_on" && e.to_type === "work" && e.to_id === w.id);
  const commentsOnEdges = edges.filter((e) => e.relation === "commentary_on" && e.from_type === "work" && e.from_id === w.id);
  const translationEdges = edges.filter((e) => e.relation === "translation_of" && e.to_type === "work" && e.to_id === w.id);
  const translatesEdges = edges.filter((e) => e.relation === "translation_of" && e.from_type === "work" && e.from_id === w.id);
  const partEdges = edges.filter((e) => e.relation === "part_of" && e.to_type === "work" && e.to_id === w.id);
  const partOfEdges = edges.filter((e) => e.relation === "part_of" && e.from_type === "work" && e.from_id === w.id);
  const used = new Set([...commentaryEdges, ...commentsOnEdges, ...translationEdges, ...translatesEdges, ...partEdges, ...partOfEdges].map((e) => e.id));
  const otherEdges = edges.filter((e) => !used.has(e.id));

  const lineageGroup = (title, list) =>
    list.length ? `<div class="lineage-group"><h3>${esc(title)} <span class="count">${list.length}</span></h3>${edgeList(data, list, rel)}</div>` : "";

  const lineageSection = `<section class="work-section" id="lineage">
    <div class="section-head"><h2>Lineage <span class="count">${edges.length}</span></h2><a href="../lineage.html?focus=work:${encodeURIComponent(w.id)}">Open in explorer →</a></div>
    ${
      edges.length
        ? `${lineageGroup("Commentaries on this work", commentaryEdges)}
           ${lineageGroup("This work comments on", commentsOnEdges)}
           ${lineageGroup("Translations of this work", translationEdges)}
           ${lineageGroup("This work translates", translatesEdges)}
           ${lineageGroup("Parts of this work", partEdges)}
           ${lineageGroup("Part of", partOfEdges)}
           ${lineageGroup("Authorship & other relations", otherEdges)}`
        : emptyState("No lineage links recorded yet", "Commentary, translation, authorship and guru–shishya edges appear here when the catalog records them with evidence.")
    }
  </section>`;

  // Related works
  const related = [];
  const seenRelated = new Set([w.id]);
  const addRelated = (rw) => {
    if (!rw || seenRelated.has(rw.id)) return;
    seenRelated.add(rw.id);
    related.push(rw);
  };
  if (parent) addRelated(parent);
  if (partOf) addRelated(partOf);
  for (const c of data.childrenByWork.get(w.id) || []) addRelated(c);
  for (const p of data.partsByWork.get(w.id) || []) addRelated(p);
  for (const e of edges) {
    if (e.from_type === "work" && e.from_id !== w.id) addRelated(data.workById.get(e.from_id));
    if (e.to_type === "work" && e.to_id !== w.id) addRelated(data.workById.get(e.to_id));
  }
  if (w.author_id) for (const aw of data.worksByAuthor.get(w.author_id) || []) addRelated(aw);
  const workTopicMap = data.workTopicsByWork.get(w.id) || new Map();
  for (const [tid] of workTopicMap) {
    const tw = data.topicWorks.get(tid);
    if (!tw) continue;
    const sharing = [...tw.entries()]
      .map(([wid, c]) => ({ rw: data.workById.get(wid), c }))
      .filter((x) => x.rw && x.rw.id !== w.id)
      .sort((a, b) => b.c - a.c);
    for (const { rw } of sharing.slice(0, 3)) addRelated(rw);
  }
  if (w.subcategory) {
    for (const sw of data.works) {
      if (sw.category === w.category && sw.subcategory === w.subcategory) addRelated(sw);
    }
  }
  for (const cw of data.works) {
    if (cw.category === w.category) addRelated(cw);
  }
  const relatedSlice = related.slice(0, 8);

  const workTopics = [...workTopicMap.entries()]
    .map(([tid, count]) => ({ topic: data.topicById.get(tid), count }))
    .filter((x) => x.topic)
    .sort((a, b) => b.count - a.count || a.topic.name.localeCompare(b.topic.name));

  const topicsSection = `<section class="work-section" id="topics">
    <div class="section-head"><h2>Topics in this book <span class="count">${workTopics.length}</span></h2>${data.topics.length ? `<a href="../topics.html">Browse all topics →</a>` : ""}</div>
    ${
      workTopics.length
        ? `<ul class="topic-list">${workTopics
            .map(
              ({ topic, count }) => `<li class="topic-row">
          <a class="topic-row-name" href="../topic/${data.topicSlugById.get(topic.id)}.html">${esc(topic.name)}${topic.name_sa ? ` <span class="sa-inline" lang="sa">${esc(topic.name_sa)}</span>` : ""}</a>
          ${topicTypeBadge(topic.type)}
          <span class="small muted">${count} mention${count === 1 ? "" : "s"}</span>
        </li>`
            )
            .join("")}</ul>`
        : emptyState("No topics recorded for this work yet", "Topics appear here when the catalog links them to this work or its passages.")
    }
  </section>`;

  const relatedSection = `<section class="work-section" id="related">
    <div class="section-head"><h2>Related works <span class="count">${relatedSlice.length}</span></h2></div>
    ${
      relatedSlice.length
        ? `<div class="work-grid">${relatedSlice.map((rw) => workCard(data, rw, rel)).join("")}</div>`
        : emptyState("No related works recorded yet", "Related works are drawn from parent/part links, shared authors, lineage edges and category.")
    }
  </section>`;

  const passagesSection = `<section class="work-section" id="passages">
    <div class="section-head"><h2>Passages <span class="count">${passages.length}</span></h2>${passages.length ? `<a href="../search.html?work=${encodeURIComponent(w.id)}">Search all passages →</a>` : ""}</div>
    ${
      passages.length
        ? `<ul class="passage-list">
      ${passages
        .slice(0, 5)
        .map((p) => {
          const ed = p.edition_id ? data.editionById.get(p.edition_id) : null;
          return `<li class="passage-card">
          <div class="passage-head">
            <span class="loc">${fmt(p.location)}</span>
            ${ed ? `<a class="small" href="../edition/${data.editionSlugById.get(ed.id)}.html">${esc(editionLabel(ed))}</a>` : ""}
          </div>
          ${p.text ? `<p class="passage-text" lang="${esc(p.lang || "sa")}">${esc(truncate(p.text, 360))}</p>` : ""}
          ${p.translation ? `<p class="passage-translation">${esc(truncate(p.translation, 360))}</p>` : ""}
          <div class="passage-links">${safeUrl(p.source_url) ? extLink(p.source_url, "Open source page") : `<span class="small muted">No deep link recorded</span>`}</div>
        </li>`;
        })
        .join("")}
    </ul>
    ${passages.length > 5 ? `<p class="small muted">Showing 5 of ${passages.length} passages. <a href="../search.html?work=${encodeURIComponent(w.id)}">Search all passages in this work →</a></p>` : ""}`
        : emptyState("No full-text passages indexed yet", "Passages appear here once the catalog indexes text for this work.")
    }
  </section>`;

  const body = `${breadcrumb}${head}${facts}${editionsSection}${versionsSection}${lineageSection}${topicsSection}${relatedSection}${passagesSection}`;

  return layout({
    title: workTitle(w),
    description: w.description ? truncate(w.description, 180) : `${workTitle(w)} — editions, versions, lineage and provenance on Granthakosha.`,
    rel,
    active: "browse",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Edition

export function renderEdition(data, site, e) {
  const rel = "../";
  const w = e.work_id ? data.workById.get(e.work_id) : null;
  const edges = data.edgesByEdition.get(e.id) || [];
  const dup = e.duplicate_of ? data.editionById.get(e.duplicate_of) : null;

  const breadcrumb = `<nav class="breadcrumb" aria-label="Breadcrumb">
    <a href="../index.html">Home</a><span class="sep">/</span>
    ${w ? `<a href="../work/${data.workSlugById.get(w.id)}.html">${esc(workTitle(w))}</a><span class="sep">/</span>` : `<a href="../browse.html">Browse</a><span class="sep">/</span>`}
    <span aria-current="page">Edition</span>
  </nav>`;

  const readUrl = safeUrl(e.text_url) || safeUrl(e.source_url);
  const actions = `<div class="action-row">
    ${readUrl ? extLink(readUrl, e.text_url ? "Read text" : "Open source page", { cls: "btn" }) : `<span class="btn btn-disabled" title="No read URL recorded">Read — not recorded</span>`}
    ${safeUrl(e.download_url) ? extLink(e.download_url, "Download", { cls: "btn btn-ghost" }) : `<span class="btn btn-ghost btn-disabled" title="No download URL recorded">Download — not recorded</span>`}
    ${safeUrl(e.source_url) ? extLink(e.source_url, "Source record", { cls: "btn btn-ghost" }) : ""}
  </div>`;

  const head = `<header class="work-head">
    <p class="kicker">Edition</p>
    <h1>${esc(e.title || e.id)}</h1>
    <div class="badge-row">
      ${typeBadge(e.type)}
      ${qualityBadge(e.quality)}
      ${w ? `<a class="badge badge-neutral" href="../work/${data.workSlugById.get(w.id)}.html">${esc(workTitle(w))}</a>` : `<span class="badge badge-warn">Unclassified — not yet linked to a work</span>`}
    </div>
  </header>`;

  const row = (dt, dd) => `<div><dt>${esc(dt)}</dt><dd>${dd}</dd></div>`;

  const facts = `<section class="work-section" id="provenance">
    <div class="section-head"><h2>Provenance</h2></div>
    <dl class="facts facts-wide">
      ${row("Edition ID", `<code>${esc(e.id)}</code>`)}
      ${row("Work", e.work_id ? workLink(data, e.work_id, rel) : `<span class="muted">Unclassified — not yet linked to a work</span>`)}
      ${row("Type", typeBadge(e.type))}
      ${row("Author", e.author_id ? personLink(data, e.author_id, rel) : unknown())}
      ${row("Editor", fmt(e.editor))}
      ${row("Publisher", fmt(e.publisher))}
      ${row("Place", fmt(e.place))}
      ${row("Year", fmt(e.year))}
      ${row("Language", fmt(e.language))}
      ${row("Script", fmt(e.script))}
      ${row("Pages", fmt(e.pages))}
      ${row("Source", fmt(e.source))}
      ${row("Source item ID", e.source_item_id ? `<code>${esc(e.source_item_id)}</code>` : unknown())}
      ${row("Source URL", safeUrl(e.source_url) ? extLink(e.source_url, e.source_url) : unknown())}
      ${row("Download URL", safeUrl(e.download_url) ? extLink(e.download_url, e.download_url) : unknown())}
      ${row("Text URL", safeUrl(e.text_url) ? extLink(e.text_url, e.text_url) : unknown())}
      ${row("File SHA-256", e.file_sha256 ? `<code class="hash">${esc(e.file_sha256)}</code>` : unknown())}
      ${row("File size", bytes(e.file_size))}
      ${row("License", fmt(e.license))}
      ${row("Rights", fmt(e.rights))}
      ${row("Quality", qualityBadge(e.quality))}
      ${row("Quality notes", fmt(e.quality_notes))}
      ${row("Duplicate of", e.duplicate_of ? (dup ? editionLink(data, e.duplicate_of, rel) : `<code>${esc(e.duplicate_of)}</code>`) : `<span class="muted">Not a recorded duplicate</span>`)}
      ${row("Harvested at", fmt(e.harvested_at))}
    </dl>
  </section>`;

  const rawMeta =
    e.metadata_json != null
      ? `<section class="work-section">
    <details class="raw-meta"><summary>Raw source metadata</summary><pre>${esc(
      typeof e.metadata_json === "string" ? e.metadata_json : JSON.stringify(e.metadata_json, null, 2)
    )}</pre></details>
  </section>`
      : `<section class="work-section"><p class="small muted">No raw source metadata recorded for this edition.</p></section>`;

  const evidenceSection = edges.length
    ? `<section class="work-section" id="evidence">
    <div class="section-head"><h2>Lineage evidence from this edition <span class="count">${edges.length}</span></h2></div>
    ${edgeList(data, edges, rel)}
  </section>`
    : "";

  const body = `${breadcrumb}${head}${actions}${facts}${evidenceSection}${rawMeta}`;

  return layout({
    title: e.title || e.id,
    description: `Provenance for edition ${e.title || e.id} on Granthakosha.`,
    rel,
    active: "browse",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Person

export function renderPerson(data, site, p) {
  const rel = "../";
  const authoredWorks = data.worksByAuthor.get(p.id) || [];
  const authoredEditions = data.editionsByAuthor.get(p.id) || [];
  const edges = data.edgesByPerson.get(p.id) || [];

  const gurus = new Map();
  const shishyas = new Map();
  for (const id of p.guru_ids) gurus.set(id, data.personById.get(id) || null);
  for (const id of p.shishya_ids) shishyas.set(id, data.personById.get(id) || null);
  for (const e of edges) {
    if (e.relation === "guru_of") {
      if (e.to_type === "person" && e.to_id === p.id && e.from_type === "person") gurus.set(e.from_id, data.personById.get(e.from_id) || null);
      if (e.from_type === "person" && e.from_id === p.id && e.to_type === "person") shishyas.set(e.to_id, data.personById.get(e.to_id) || null);
    }
    if (e.relation === "shishya_of") {
      if (e.from_type === "person" && e.from_id === p.id && e.to_type === "person") gurus.set(e.to_id, data.personById.get(e.to_id) || null);
      if (e.to_type === "person" && e.to_id === p.id && e.from_type === "person") shishyas.set(e.from_id, data.personById.get(e.from_id) || null);
    }
  }

  const personList = (map) => {
    if (!map.size) return `<p class="muted">None recorded.</p>`;
    return `<ul class="plain-list">${[...map.entries()]
      .map(([id, person]) => `<li>${person ? personLink(data, id, rel) : `<span class="unresolved">${esc(id)}</span>`}</li>`)
      .join("")}</ul>`;
  };

  const head = `<header class="work-head">
    <p class="kicker">Person</p>
    <h1>${esc(p.name)}</h1>
    ${p.aliases.length ? `<p class="aliases">Also known as: ${p.aliases.map((a) => esc(a)).join(", ")}</p>` : ""}
    <div class="badge-row">
      ${p.roles.length ? p.roles.map((r) => badge(r, "accent")).join("") : badge("role unknown", "neutral")}
      ${p.tradition ? `<span class="badge badge-neutral">${esc(p.tradition)}</span>` : ""}
    </div>
  </header>
  ${p.bio ? `<p class="lede work-desc">${esc(p.bio)}</p>` : ""}`;

  const facts = `<section class="work-section">
    <dl class="facts">
      <div><dt>Dates</dt><dd>${fmt(p.dates)}</dd></div>
      <div><dt>Tradition</dt><dd>${fmt(p.tradition)}</dd></div>
      <div><dt>Roles</dt><dd>${fmt(p.roles)}</dd></div>
      <div><dt>Source</dt><dd>${safeUrl(p.source_url) ? extLink(p.source_url, p.source_url) : unknown()}</dd></div>
      <div><dt>Catalog ID</dt><dd><code>${esc(p.id)}</code></dd></div>
    </dl>
  </section>`;

  const relations = `<section class="work-section">
    <div class="section-head"><h2>Guru &amp; shishya</h2></div>
    <div class="two-col">
      <div><h3>Guru</h3>${personList(gurus)}</div>
      <div><h3>Shishya</h3>${personList(shishyas)}</div>
    </div>
  </section>`;

  const worksSection = `<section class="work-section" id="works">
    <div class="section-head"><h2>Works <span class="count">${authoredWorks.length}</span></h2></div>
    ${
      authoredWorks.length
        ? `<div class="work-grid">${authoredWorks.map((w) => workCard(data, w, rel)).join("")}</div>`
        : emptyState("No works linked to this person yet", "Works are linked through the work's author field or lineage edges.")
    }
  </section>`;

  const editionsSection = authoredEditions.length
    ? `<section class="work-section" id="editions">
    <div class="section-head"><h2>Editions <span class="count">${authoredEditions.length}</span></h2></div>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Edition</th><th>Work</th><th>Type</th><th>Publisher · Year</th><th>Language</th><th>Quality</th></tr></thead>
        <tbody>
        ${authoredEditions
          .map(
            (e) => `<tr>
          <td><a href="../edition/${data.editionSlugById.get(e.id)}.html">${esc(e.title || e.id)}</a></td>
          <td>${e.work_id ? workLink(data, e.work_id, rel) : unknown()}</td>
          <td>${typeBadge(e.type)}</td>
          <td>${fmt(e.publisher)}<div class="small muted">${fmt(e.year)}</div></td>
          <td>${fmt(e.language)}</td>
          <td>${qualityBadge(e.quality)}</td>
        </tr>`
          )
          .join("")}
        </tbody>
      </table>
    </div>
  </section>`
    : "";

  const lineageSection = `<section class="work-section" id="lineage">
    <div class="section-head"><h2>Lineage links <span class="count">${edges.length}</span></h2><a href="../lineage.html?focus=person:${encodeURIComponent(p.id)}">Open in explorer →</a></div>
    ${
      edges.length
        ? groupEdgesByRelation(edges)
            .map(
              ([relation, list]) =>
                `<div class="lineage-group"><h3>${esc(relLabel(relation))} <span class="count">${list.length}</span></h3>${edgeList(data, list, rel)}</div>`
            )
            .join("")
        : emptyState("No lineage links recorded yet", "Guru–shishya, authorship, commentary and translation edges appear here when the catalog records them.")
    }
  </section>`;

  const body = `${head}${facts}${relations}${worksSection}${editionsSection}${lineageSection}`;

  return layout({
    title: p.name,
    description: p.bio ? truncate(p.bio, 180) : `${p.name} — works, dates, tradition and lineage on Granthakosha.`,
    rel,
    active: "lineage",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Browse

export function renderBrowseIndex(data, site) {
  const rel = "";
  const total = data.stats.works;
  const body = `
${pageHead({
  kicker: "Browse",
  title: "Browse by category",
  sub: `The catalog's taxonomy, from the Veda and its layers through Itihasa, Purana, Darshana, Tantra–Agama and beyond. ${total.toLocaleString("en-US")} works across ${data.stats.categories} categories in use.`,
})}
<div class="browse-grid">
  ${CATEGORIES.map((c) => {
    const count = data.categoryCounts.get(c.id) || 0;
    const subs = c.subs
      .map((s) => {
        const sc = data.subCounts.get(`${c.id}/${s.id}`) || 0;
        return `<a class="chip" href="browse/${c.id}.html#${s.id}">${esc(s.label)} <span class="chip-count">${sc}</span></a>`;
      })
      .join("");
    return `<section class="browse-card${count ? "" : " is-empty"}" id="${c.id}">
      <div class="browse-card-head">
        <span class="cat-sa" lang="sa">${esc(c.sa)}</span>
        <h2><a href="browse/${c.id}.html">${esc(c.label)}</a></h2>
        <span class="count">${count} work${count === 1 ? "" : "s"}</span>
      </div>
      <p class="muted">${esc(c.blurb)}</p>
      ${subs ? `<div class="chip-row">${subs}</div>` : ""}
    </section>`;
  }).join("")}
</div>`;
  return layout({
    title: "Browse",
    description: "Browse Hindu and Vedic texts by category: Veda, Vedanga, Upanishad, Itihasa, Purana, Smriti, Darshana, Tantra–Agama, Stotra, Kavya, Bhashya, Bhakti and Modern Study.",
    rel,
    active: "browse",
    body,
    site,
  });
}

export function renderCategoryPage(data, site, cat) {
  const rel = "../";
  const works = data.works
    .filter((w) => w.category === cat.id)
    .sort((a, b) => workTitle(a).localeCompare(workTitle(b)));

  const knownSubs = cat.subs.map((s) => s.id);
  const extraSubs = [...new Set(works.map((w) => w.subcategory).filter((s) => s && !knownSubs.includes(s)))].sort();
  const noSub = works.filter((w) => !w.subcategory);

  const workRow = (w) => {
    const edCount = (data.editionsByWork.get(w.id) || []).length;
    const pCount = (data.passagesByWork.get(w.id) || []).length;
    return `<li class="work-row">
      <div class="work-row-main">
        <a class="work-row-title" href="../work/${data.workSlugById.get(w.id)}.html">${w.title_sa ? `<span lang="sa">${esc(w.title_sa)}</span> · ` : ""}${esc(workTitle(w))}</a>
        ${w.title_en && w.title_translit ? `<span class="work-row-en">${esc(w.title_en)}</span>` : ""}
      </div>
      <div class="work-row-meta">
        ${w.author_id ? `<span class="small">${personLink(data, w.author_id, rel)}</span>` : ""}
        ${w.status !== "canonical" ? statusBadge(w.status) : ""}
        <span class="small muted">${edCount} ed. · ${pCount} pass.</span>
      </div>
    </li>`;
  };

  const subSection = (id, label, list, sa = "") => {
    if (!list.length) return "";
    return `<section class="work-section" id="${esc(id)}">
      <div class="section-head"><h2>${sa ? `<span class="sa-inline" lang="sa">${esc(sa)}</span> ` : ""}${esc(label)} <span class="count">${list.length}</span></h2></div>
      <ul class="work-list">${list.map(workRow).join("")}</ul>
    </section>`;
  };

  const sections = [];
  for (const s of cat.subs) {
    const list = works.filter((w) => w.subcategory === s.id);
    sections.push(subSection(s.id, s.label, list, s.sa));
  }
  for (const s of extraSubs) {
    const list = works.filter((w) => w.subcategory === s);
    sections.push(subSection(s, subcategoryLabel(cat.id, s), list));
  }
  sections.push(subSection("general", cat.subs.length ? "General / no subcategory" : "Works", noSub));

  const body = `
<nav class="breadcrumb" aria-label="Breadcrumb">
  <a href="../index.html">Home</a><span class="sep">/</span>
  <a href="../browse.html">Browse</a><span class="sep">/</span>
  <span aria-current="page">${esc(cat.label)}</span>
</nav>
${pageHead({
  kicker: "Category",
  sa: cat.sa,
  title: esc(cat.label),
  sub: `${esc(cat.blurb)} <span class="count-inline">${works.length} work${works.length === 1 ? "" : "s"}.</span>`,
})}
${works.length ? sections.join("") : emptyState("No works catalogued in this category yet", `Nothing has been classified under ${esc(cat.label)} in this data snapshot. <a href="../browse.html">Back to Browse</a>`)}`;

  return layout({
    title: cat.label,
    description: `${cat.label} — ${cat.blurb}`,
    rel,
    active: "browse",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Topics

export function renderTopicsIndex(data, site) {
  const rel = "";
  const total = data.topics.length;
  const typesWithTopics = TOPIC_TYPES.filter((tp) => (data.topicsByType.get(tp.id) || []).length);
  const typeNav = typesWithTopics
    .map((tp) => `<a class="chip" href="#${tp.id}">${esc(tp.label)} <span class="chip-count">${(data.topicsByType.get(tp.id) || []).length}</span></a>`)
    .join("");
  const sections = typesWithTopics
    .map((tp) => {
      const list = data.topicsByType.get(tp.id) || [];
      return `<section class="work-section" id="${tp.id}">
      <div class="section-head"><h2>${esc(tp.label)} <span class="count">${list.length}</span></h2></div>
      <p class="muted section-note">${esc(tp.blurb)}</p>
      <div class="topic-grid">${list.map((t) => topicCard(data, t, rel)).join("")}</div>
    </section>`;
    })
    .join("");

  const body = `
${pageHead({
  kicker: "Topics",
  title: "Browse topics",
  sub: total
    ? `${total.toLocaleString("en-US")} topic${total === 1 ? "" : "s"} across ${typesWithTopics.length} type${typesWithTopics.length === 1 ? "" : "s"}. Topics connect ideas, deities, places, rituals and schools across works — open a topic to see every work, edition and passage where it appears, with citations.`
    : "Topics connect ideas, deities, places, rituals and schools across works. No topics have been recorded in this data snapshot yet.",
})}
${total ? `<div class="chip-row topic-type-nav">${typeNav}</div>${sections}` : emptyState("No topics recorded yet", "Topics appear here when the catalog exports topics.json and per-work topics.")}`;

  return layout({
    title: "Topics",
    description: "Browse topics across the Granthakosha catalog by type: concepts, deities, persons, places, texts, rituals, mantras, herbs, festivals, schools and terms.",
    rel,
    active: "topics",
    body,
    site,
  });
}

export function renderTopicPage(data, site, t) {
  const rel = "../";
  const typeLabel = topicTypeLabel(t.type, true);
  const edges = data.topicEdgesByTopic.get(t.id) || [];
  const broader = new Map();
  const narrower = new Map();
  const related = new Map();
  const synonyms = new Map();
  const partOf = new Map();
  const addTopic = (map, id) => {
    if (id && id !== t.id && data.topicById.has(id)) map.set(id, data.topicById.get(id));
  };
  if (t.parent_topic_id) addTopic(broader, t.parent_topic_id);
  for (const e of edges) {
    const outgoing = e.from_topic_id === t.id;
    const other = outgoing ? e.to_topic_id : e.from_topic_id;
    if (e.relation === "broader") addTopic(outgoing ? broader : narrower, other);
    else if (e.relation === "narrower") addTopic(outgoing ? narrower : broader, other);
    else if (e.relation === "synonym") addTopic(synonyms, other);
    else if (e.relation === "part_of") addTopic(outgoing ? partOf : narrower, other);
    else addTopic(related, other);
  }
  for (const other of data.topics) {
    if (other.parent_topic_id === t.id) addTopic(narrower, other.id);
  }
  const chipList = (map) =>
    map.size
      ? `<div class="chip-row">${[...map.values()].map((x) => topicChip(data, x, rel)).join("")}</div>`
      : `<p class="muted small">None recorded.</p>`;

  const workCounts = data.topicWorks.get(t.id) || new Map();
  const works = [...workCounts.entries()]
    .map(([wid, count]) => ({ work: data.workById.get(wid), count }))
    .filter((x) => x.work)
    .sort((a, b) => b.count - a.count || workTitle(a.work).localeCompare(workTitle(b.work)));

  const editionCounts = data.topicEditions.get(t.id) || new Map();
  const editions = [...editionCounts.entries()]
    .map(([eid, count]) => ({ edition: data.editionById.get(eid), count }))
    .filter((x) => x.edition)
    .sort((a, b) => b.count - a.count || editionLabel(a.edition).localeCompare(editionLabel(b.edition)));

  const passageCounts = data.topicPassages.get(t.id) || new Map();
  const passages = [...passageCounts.entries()]
    .map(([pid, count]) => {
      const p = data.passageById.get(pid);
      const mention = (data.mentionsByPassage.get(pid) || []).find((m) => m.topic_id === t.id) || null;
      return { passage: p, count, mention };
    })
    .filter((x) => x.passage)
    .sort(
      (a, b) =>
        b.count - a.count ||
        (a.passage.work_id || "").localeCompare(b.passage.work_id || "") ||
        (a.passage.location || "").localeCompare(b.passage.location || "")
    );

  const breadcrumb = `<nav class="breadcrumb" aria-label="Breadcrumb">
    <a href="../index.html">Home</a><span class="sep">/</span>
    <a href="../topics.html">Topics</a><span class="sep">/</span>
    <a href="../topics.html#${esc(t.type)}">${esc(typeLabel)}</a><span class="sep">/</span>
    <span aria-current="page">${esc(t.name)}</span>
  </nav>`;

  const head = `<header class="work-head">
    <p class="kicker">Topic · ${esc(typeLabel)}</p>
    ${t.name_sa ? `<p class="sa-title-lg" lang="sa">${esc(t.name_sa)}</p>` : ""}
    <h1>${esc(t.name)}</h1>
    ${t.aliases.length ? `<p class="aliases">Also known as: ${t.aliases.map((a) => esc(a)).join(", ")}</p>` : ""}
    <div class="badge-row">
      ${topicTypeBadge(t.type)}
      ${statusBadge(t.status)}
      <span class="badge badge-neutral">${t.mention_total} mention${t.mention_total === 1 ? "" : "s"}</span>
    </div>
  </header>
  ${t.description ? `<p class="lede work-desc">${esc(t.description)}</p>` : ""}`;

  const facts = `<section class="work-section">
    <dl class="facts">
      <div><dt>Type</dt><dd>${esc(typeLabel)}</dd></div>
      <div><dt>Status</dt><dd>${statusBadge(t.status)}</dd></div>
      <div><dt>Mentions</dt><dd>${t.mention_total}</dd></div>
      <div><dt>Works</dt><dd>${works.length}</dd></div>
      <div><dt>Editions</dt><dd>${editions.length}</dd></div>
      <div><dt>Passages</dt><dd>${passages.length}</dd></div>
      <div><dt>Catalog ID</dt><dd><code>${esc(t.id)}</code></dd></div>
      <div><dt>Source</dt><dd>${safeUrl(t.source_url) ? extLink(t.source_url, t.source_url) : unknown()}</dd></div>
    </dl>
  </section>
  <div class="action-row">
    <a class="btn" href="../search.html?q=${encodeURIComponent(t.name)}">Search everything for “${esc(t.name)}”</a>
    <a class="btn btn-ghost" href="../search.html?q=${encodeURIComponent(t.name)}&amp;type=passages">Search passages →</a>
  </div>`;

  const relatedSection = `<section class="work-section" id="related-topics">
    <div class="section-head"><h2>Related topics</h2></div>
    <div class="topic-rel-grid">
      <div><h3>Broader</h3>${chipList(broader)}</div>
      <div><h3>Narrower</h3>${chipList(narrower)}</div>
      <div><h3>Related</h3>${chipList(related)}</div>
      ${synonyms.size ? `<div><h3>Synonyms</h3>${chipList(synonyms)}</div>` : ""}
      ${partOf.size ? `<div><h3>Part of</h3>${chipList(partOf)}</div>` : ""}
    </div>
  </section>`;

  const worksSection = `<section class="work-section" id="works">
    <div class="section-head"><h2>Works mentioning this topic <span class="count">${works.length}</span></h2></div>
    ${
      works.length
        ? `<ul class="work-list">${works
            .slice(0, 100)
            .map(
              ({ work, count }) => `<li class="work-row">
          <div class="work-row-main">
            <a class="work-row-title" href="../work/${data.workSlugById.get(work.id)}.html">${work.title_sa ? `<span lang="sa">${esc(work.title_sa)}</span> · ` : ""}${esc(workTitle(work))}</a>
            ${work.title_en && work.title_translit ? `<span class="work-row-en">${esc(work.title_en)}</span>` : ""}
          </div>
          <div class="work-row-meta">
            <span class="badge badge-neutral">${esc(categoryLabel(work.category))}</span>
            <span class="badge badge-accent">${count} mention${count === 1 ? "" : "s"}</span>
          </div>
        </li>`
            )
            .join("")}</ul>${works.length > 100 ? `<p class="small muted">Showing 100 of ${works.length} works.</p>` : ""}`
        : emptyState("No works recorded for this topic yet", "Works appear here when the catalog records mentions of this topic.")
    }
  </section>`;

  const editionsSection = `<section class="work-section" id="editions">
    <div class="section-head"><h2>Editions mentioning this topic <span class="count">${editions.length}</span></h2></div>
    ${
      editions.length
        ? `<div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Edition</th><th>Work</th><th>Publisher · Year</th><th>Language</th><th>Quality</th><th>Mentions</th><th>Links</th></tr></thead>
        <tbody>
        ${editions
          .slice(0, 100)
          .map(({ edition: e, count }) => {
            const links = [`<a href="../edition/${data.editionSlugById.get(e.id)}.html">Details</a>`];
            const readUrl = safeUrl(e.text_url) || safeUrl(e.source_url);
            if (readUrl) links.push(extLink(readUrl, "Read"));
            if (safeUrl(e.download_url)) links.push(extLink(e.download_url, "Download"));
            return `<tr>
              <td><a href="../edition/${data.editionSlugById.get(e.id)}.html">${esc(e.title || e.id)}</a><div class="small muted mono">${esc(e.id)}</div></td>
              <td>${e.work_id ? workLink(data, e.work_id, rel) : unknown()}</td>
              <td>${fmt(e.publisher)}<div class="small muted">${fmt(e.year)}</div></td>
              <td>${fmt(e.language)}</td>
              <td>${qualityBadge(e.quality)}</td>
              <td><span class="badge badge-accent">${count}</span></td>
              <td class="links-cell">${links.join(" · ")}</td>
            </tr>`;
          })
          .join("")}
        </tbody>
      </table>
    </div>${editions.length > 100 ? `<p class="small muted">Showing 100 of ${editions.length} editions.</p>` : ""}`
        : emptyState("No editions recorded for this topic yet", "Editions appear here when mentions are recorded at edition level.")
    }
  </section>`;

  const passagesSection = `<section class="work-section" id="passages">
    <div class="section-head"><h2>Passages mentioning this topic <span class="count">${passages.length}</span></h2></div>
    ${
      passages.length
        ? `<ul class="passage-list">
      ${passages
        .slice(0, 50)
        .map(({ passage: p, count, mention }) => {
          const w = p.work_id ? data.workById.get(p.work_id) : null;
          const ed = p.edition_id ? data.editionById.get(p.edition_id) : null;
          return `<li class="passage-card">
          <div class="passage-head">
            ${w ? `<a href="../work/${data.workSlugById.get(w.id)}.html"><strong>${esc(workTitle(w))}</strong></a>` : ""}
            ${ed ? `<a class="small" href="../edition/${data.editionSlugById.get(ed.id)}.html">${esc(editionLabel(ed))}</a>` : ""}
            <span class="loc">${fmt(p.location)}</span>
            <span class="badge badge-accent">${count} mention${count === 1 ? "" : "s"}</span>
            ${mention ? `<span class="small muted">method: ${esc(mention.method)} · confidence: ${esc(mention.confidence)}</span>` : ""}
          </div>
          ${p.text ? `<p class="passage-text" lang="${esc(p.lang || "sa")}">${esc(truncate(p.text, 420))}</p>` : ""}
          ${p.translation ? `<p class="passage-translation">${esc(truncate(p.translation, 420))}</p>` : ""}
          <div class="passage-links">${safeUrl(p.source_url) ? extLink(p.source_url, "Open source page") : `<span class="small muted">No deep link recorded</span>`}${ed ? ` · <a href="../edition/${data.editionSlugById.get(ed.id)}.html">Edition details →</a>` : ""}</div>
        </li>`;
        })
        .join("")}
    </ul>${passages.length > 50 ? `<p class="small muted">Showing 50 of ${passages.length} passages. <a href="../search.html?q=${encodeURIComponent(t.name)}&amp;type=passages">Search all passages →</a></p>` : ""}`
        : emptyState("No passages recorded for this topic yet", "Passages appear here when mentions are recorded at passage level.")
    }
  </section>`;

  const body = `${breadcrumb}${head}${facts}${relatedSection}${worksSection}${editionsSection}${passagesSection}`;

  return layout({
    title: t.name,
    description: t.description ? truncate(t.description, 180) : `${t.name} — topic page with works, editions and passages on Granthakosha.`,
    rel,
    active: "topics",
    body,
    site,
  });
}

// ---------------------------------------------------------------- Lineage

export function renderLineagePage(data, site, lineage) {
  const rel = "";
  const edges = lineage.edges;
  const nodes = lineage.nodes;
  const relationOptions = [...new Set(edges.map((e) => e.relation))]
    .sort((a, b) => {
      const ia = REL_ORDER.indexOf(a);
      const ib = REL_ORDER.indexOf(b);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
    })
    .map((r) => `<option value="${esc(r)}">${esc(relLabel(r))}</option>`)
    .join("");

  const endpoint = (key) => {
    const [type, ...rest] = String(key).split(":");
    const id = rest.join(":");
    return endpointLink(data, type, id, rel);
  };

  const listHtml = groupEdgesByRelation(data.edges)
    .map(
      ([relation, list]) => `<div class="lineage-group">
      <h3>${esc(relLabel(relation))} <span class="count">${list.length}</span></h3>
      <ul class="edge-list">${list
        .map((e) => {
          const meta = [confidenceBadge(e.confidence)];
          if (e.evidence_edition_id) meta.push(`<span class="small">Evidence: ${editionLink(data, e.evidence_edition_id, rel)}</span>`);
          if (safeUrl(e.source_url)) meta.push(`<span class="small">${extLink(e.source_url, "Source")}</span>`);
          return `<li class="edge-row">
          <div class="edge-main">${endpointLink(data, e.from_type, e.from_id, rel)} <span class="edge-rel">${esc(relLabel(e.relation))}</span> ${endpointLink(data, e.to_type, e.to_id, rel)}</div>
          <div class="edge-meta">${meta.join(" ")}</div>
          ${e.evidence_quote ? `<blockquote class="evidence">“${esc(e.evidence_quote)}”</blockquote>` : ""}
        </li>`;
        })
        .join("")}</ul>
    </div>`
    )
    .join("");

  const body = `
${pageHead({
  kicker: "Lineage explorer",
  title: "Works, persons and their connections",
  sub: `Commentary, translation, authorship, quotation and guru–shishya links recorded in the catalog. ${nodes.length} connected node${nodes.length === 1 ? "" : "s"}, ${edges.length} edge${edges.length === 1 ? "" : "s"}.`,
})}
${
  edges.length
    ? `<div class="lineage-toolbar">
  <label class="filter-field">Filter nodes
    <input id="lineage-search" type="search" placeholder="Filter by name…" autocomplete="off">
  </label>
  <label class="filter-field">Relation
    <select id="lineage-relation"><option value="">All relations</option>${relationOptions}</select>
  </label>
  <label class="filter-field">Type
    <select id="lineage-type"><option value="">Works &amp; persons</option><option value="work">Works</option><option value="person">Persons</option></select>
  </label>
  <button type="button" id="lineage-reset" class="btn-ghost">Reset</button>
</div>
<div class="lineage-layout">
  <div class="lineage-graph-wrap">
    <svg id="lineage-graph" class="lineage-graph" viewBox="0 0 1000 640" role="img" aria-label="Lineage graph of works and persons"></svg>
    <p class="graph-legend small muted"><span class="legend-dot legend-work"></span> Work <span class="legend-dot legend-person"></span> Person · click a node to inspect its links</p>
  </div>
  <aside id="lineage-panel" class="lineage-panel" aria-live="polite">
    <p class="muted">Select a node in the graph to see its lineage links.</p>
  </aside>
</div>
<p class="small muted">${lineage.unconnected.works} work${lineage.unconnected.works === 1 ? "" : "s"} and ${lineage.unconnected.persons} person${lineage.unconnected.persons === 1 ? "" : "s"} in the catalog have no lineage edges recorded yet.</p>
<details class="lineage-list-wrap" open>
  <summary>All lineage edges (${edges.length})</summary>
  ${listHtml}
</details>`
    : emptyState("No lineage edges recorded yet", "Lineage edges connect works and persons through commentary, translation, authorship, quotation and guru–shishya relations. They appear here as the catalog records them with evidence.")
}`;

  return layout({
    title: "Lineage explorer",
    description: "Explore the lineage graph of works and persons in the Granthakosha catalog.",
    rel,
    active: "lineage",
    body,
    site,
    scripts: [{ src: "data/lineage.js" }, { src: "assets/lineage.js" }],
  });
}

// ---------------------------------------------------------------- Learn

function resolveWorkRef(data, ref) {
  const id = typeof ref === "string" ? ref : ref.id;
  const label = typeof ref === "string" ? null : ref.label || null;
  if (data.workById.has(id)) return data.workById.get(id);
  const slug = slugify(id);
  if (data.workById.has(slug)) return data.workById.get(slug);
  if (label) {
    const norm = normalizeText(label);
    for (const w of data.works) {
      const names = [w.title_en, w.title_translit, w.title_sa, ...w.aliases].filter(Boolean).map(normalizeText);
      if (names.includes(norm)) return w;
    }
  }
  return null;
}

export function renderLearnPage(data, site) {
  const rel = "";

  const renderRef = (ref) => {
    const label = typeof ref === "string" ? ref : ref.label || ref.id;
    const w = resolveWorkRef(data, ref);
    if (w) {
      return `<a class="ref-link" href="work/${data.workSlugById.get(w.id)}.html">${esc(label)}</a>`;
    }
    const q = encodeURIComponent(label);
    return `<span class="ref-missing">${esc(label)} <span class="small muted">(not yet in catalog)</span></span> <a class="small" href="search.html?q=${q}">search</a>`;
  };

  const renderStep = (step, i) => {
    const refs = [];
    for (const ref of step.works || []) refs.push(renderRef(ref));
    if (step.search) {
      const params = new URLSearchParams();
      if (step.search.q) params.set("q", step.search.q);
      if (step.search.work) params.set("work", step.search.work);
      if (step.search.type) params.set("type", step.search.type);
      refs.push(`<a class="ref-link" href="search.html?${params.toString()}">${esc(step.search.label || "Search")} →</a>`);
    }
    if (step.browse) {
      const c = CATEGORY_BY_ID.get(step.browse);
      refs.push(`<a class="ref-link" href="browse/${esc(step.browse)}.html">Browse ${esc(c ? c.label : step.browse)} →</a>`);
    }
    if (step.lineage) refs.push(`<a class="ref-link" href="lineage.html">Open lineage explorer →</a>`);
    return `<li class="learn-step">
      <div class="learn-step-num" aria-hidden="true">${i + 1}</div>
      <div class="learn-step-body">
        <h3>${esc(step.title)}</h3>
        <p>${esc(step.text)}</p>
        ${refs.length ? `<div class="ref-row">${refs.join("")}</div>` : ""}
      </div>
    </li>`;
  };

  const pathsHtml = PATHS.map(
    (p) => `<section class="learn-path" id="${esc(p.id)}">
    <div class="learn-path-head">
      <span class="badge badge-accent">${esc(p.level)}</span>
      <h2>${esc(p.title)}</h2>
    </div>
    <p class="lede">${esc(p.intro)}</p>
    <ol class="learn-steps">${p.steps.map(renderStep).join("")}</ol>
  </section>`
  ).join("");

  const qualityHtml = QUALITY_FLAGS.map(
    (q) => `<li>${badge(q.flag === "low_ocr" ? "low OCR" : q.flag, q.kind)} <span class="muted">${esc(q.def)}</span></li>`
  ).join("");

  const glossaryHtml = GLOSSARY.map(
    (g) => `<div class="glossary-item"><dt>${esc(g.term)}${g.sa && g.sa !== "—" ? ` <span class="sa-inline" lang="sa">${esc(g.sa)}</span>` : ""}</dt><dd>${esc(g.def)}</dd></div>`
  ).join("");

  const body = `
${pageHead({
  kicker: "Learn",
  title: "Beginner paths into the corpus",
  sub: "Guided reading paths and plain explanations of how the catalog works. This page is editorial guidance written for Granthakosha — not catalog metadata. Where a text is already in the catalog its name links to the work page; where it is not yet catalogued it is shown as plain text with a search link.",
})}

<section class="home-section">
  <div class="section-head"><h2>How to use this site</h2></div>
  <div class="explainer-grid">
    <div class="explainer"><h3>Search</h3><p class="muted">One box over titles, authors and full text. Passage hits show the work, edition, location (chapter.verse or page), a snippet and a deep link to the source page when one is recorded.</p><a href="search.html">Open search →</a></div>
    <div class="explainer"><h3>Work page</h3><p class="muted">The canonical entry for a text: titles in Devanagari, IAST and English; category, tradition, period and author; every edition; the versions timeline; lineage; related works.</p><a href="browse.html">Browse works →</a></div>
    <div class="explainer"><h3>Edition page</h3><p class="muted">Full provenance for one concrete item — scan, e-text, translation or commentary: source, URLs, publisher, year, language, script, pages, license, file hash and size, quality flags and raw metadata.</p></div>
    <div class="explainer"><h3>Lineage explorer</h3><p class="muted">A graph and list of works and persons connected by commentary, translation, authorship, quotation and guru–shishya links, each with its confidence and evidence.</p><a href="lineage.html">Open explorer →</a></div>
    <div class="explainer"><h3>Topics</h3><p class="muted">Search a topic — Dharma, Shiva, Sandhya, Ashvamedha — and get its topic page plus the works, editions and passages where it appears, ranked, with citations. Every work page lists its topics.</p><a href="topics.html">Browse topics →</a></div>
  </div>
</section>

<section class="home-section">
  <div class="section-head"><h2>Quality flags</h2></div>
  <p class="muted">Broken, truncated, partial and low-OCR items are flagged, never silently dropped. Unknown values are shown as <span class="unknown" title="Not recorded in the catalog">—</span>.</p>
  <ul class="quality-list">${qualityHtml}</ul>
</section>

<section class="home-section" id="paths">
  <div class="section-head"><h2>Reading paths</h2></div>
  ${pathsHtml}
</section>

<section class="home-section" id="glossary">
  <div class="section-head"><h2>Glossary</h2></div>
  <dl class="glossary">${glossaryHtml}</dl>
</section>

<p class="small muted learn-note">This page is editorial guidance written for Granthakosha. It is not catalog metadata, and the absence of a work here does not mean it is absent from the tradition — the catalog is growing.</p>`;

  return layout({
    title: "Learn",
    description: "Beginner paths into Hindu and Vedic texts, plus a guide to reading editions, provenance, quality flags and lineage on Granthakosha.",
    rel,
    active: "learn",
    body,
    site,
  });
}

// ---------------------------------------------------------------- About

export function renderAboutPage(data, site) {
  const rel = "";
  const s = data.stats;
  const warningsHtml = data.warnings.length
    ? `<section class="home-section"><div class="section-head"><h2>Build notes</h2></div><ul class="plain-list">${data.warnings
        .slice(0, 20)
        .map((w) => `<li class="small muted">${esc(w)}</li>`)
        .join("")}</ul></section>`
    : "";

  const body = `
${pageHead({
  kicker: "About",
  title: "About Granthakosha",
  sub: "A public, deduplicated, structured and verifiable catalog of Hindu and Vedic texts — with lineage, versions, provenance and full-text search. Minimal, fast, and honest about what is unknown.",
})}

<section class="home-section prose">
  <h2>What this is</h2>
  <p>Granthakosha (ग्रन्थकोश, “treasury of books”) aims to be one public platform for every Hindu and Vedic text that exists digitally. Instead of scattered scans and duplicate uploads, it groups items under canonical <strong>works</strong>, records every concrete <strong>edition</strong> (scan, e-text, translation, commentary) with its provenance, and connects works and persons through <strong>lineage</strong> and <strong>versions</strong>.</p>
  <p>This site is a static front end over the catalog's JSON export. It needs no backend and no network connection: open <code>dist/index.html</code> or run the preview server.</p>
</section>

<section class="home-section prose">
  <h2>How the catalog is structured</h2>
  <ul>
    <li><strong>Works</strong> — canonical texts with titles in Devanagari, IAST and English, category, tradition, period, author, description and status (<em>canonical</em> or <em>provisional</em>).</li>
    <li><strong>Editions</strong> — every concrete item: source, source URL, download and text URLs, publisher, year, language, script, pages, license, file hash and size, quality flag and notes, raw metadata. Unclassified items are still catalogued.</li>
    <li><strong>Passages</strong> — searchable text units (verse or page level) with location and a deep link to the scan page or e-text where recorded.</li>
    <li><strong>Persons</strong> — authors, commentators, translators, editors and teachers with dates, tradition, guru/shishya links and works.</li>
    <li><strong>Lineage edges</strong> — relations between works and persons (commentary, translation, authorship, quotation, guru–shishya, revision), each with confidence and evidence where recorded.</li>
    <li><strong>Versions</strong> — a timeline per work: composed, revised, commented, translated, printed, scanned, digitized.</li>
    <li><strong>Topics</strong> — concepts, deities, persons, places, texts, rituals, mantras, herbs, festivals, schools and terms, with broader/narrower/related links and mention counts per passage, edition and work.</li>
  </ul>
</section>

<section class="home-section">
  <h2>This data snapshot</h2>
  <dl class="facts">
    <div><dt>Data source</dt><dd>${esc(site.label)}</dd></div>
    <div><dt>Snapshot date</dt><dd>${fmt(site.generatedAt)}</dd></div>
    <div><dt>Works</dt><dd>${s.works.toLocaleString("en-US")}</dd></div>
    <div><dt>Editions</dt><dd>${s.editions.toLocaleString("en-US")}</dd></div>
    <div><dt>Passages</dt><dd>${s.passages.toLocaleString("en-US")}</dd></div>
    <div><dt>Persons</dt><dd>${s.persons.toLocaleString("en-US")}</dd></div>
    <div><dt>Versions</dt><dd>${s.versions.toLocaleString("en-US")}</dd></div>
    <div><dt>Lineage edges</dt><dd>${s.lineage_edges.toLocaleString("en-US")}</dd></div>
    <div><dt>Topics</dt><dd>${s.topics.toLocaleString("en-US")}</dd></div>
    <div><dt>Topic edges</dt><dd>${s.topic_edges.toLocaleString("en-US")}</dd></div>
    <div><dt>Topic mentions</dt><dd>${s.topic_mentions.toLocaleString("en-US")}</dd></div>
    <div><dt>Sources</dt><dd>${s.sources.toLocaleString("en-US")}</dd></div>
    <div><dt>Categories in use</dt><dd>${s.categories}</dd></div>
  </dl>
  ${site.isFixture ? `<p class="notice-inline"><strong>Sample fixture data.</strong> The live catalog export is not connected yet; the records shown are illustrative placeholders matching the export schema.</p>` : ""}
</section>

<section class="home-section prose">
  <h2>Truth and provenance</h2>
  <p>Nothing on this site is invented. Fields the catalog does not record are shown as <span class="unknown" title="Not recorded in the catalog">—</span>. Every edition links to its source where a URL is recorded; every lineage edge carries its confidence and, where available, an evidence edition, quotation and source URL. Quality flags mark broken, truncated, partial, low-OCR and unverified items rather than hiding them.</p>
  <p>Links to external sources (such as archive.org, GRETIL, SARIT, Wikisource and others) open the original item. Each edition records its own license and rights fields; Granthakosha does not grant rights it does not hold.</p>
</section>

${warningsHtml}`;

  return layout({
    title: "About",
    description: "About Granthakosha: the data model, provenance, quality flags and the current data snapshot.",
    rel,
    active: "about",
    body,
    site,
  });
}

// ---------------------------------------------------------------- 404

export function renderNotFound(data, site) {
  const rel = "";
  const body = `
${pageHead({
  kicker: "404",
  title: "Page not found",
  sub: "That page is not in this build of the catalog. Try searching, or browse by category.",
})}
<div class="action-row">
  <a class="btn" href="search.html">Search the catalog</a>
  <a class="btn btn-ghost" href="browse.html">Browse categories</a>
  <a class="btn btn-ghost" href="index.html">Home</a>
</div>`;
  return layout({ title: "Not found", description: "Page not found.", rel, active: "", body, site });
}
