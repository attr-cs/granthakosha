// Scriptural genealogy loader and page renderer.
// Data: catalog/export/genealogy.json { beings, relations, dynasties } or
// site/fixtures/genealogy.json (clearly labeled sample fixture).

import fs from "node:fs";
import path from "node:path";
import { esc, safeUrl, extLink, badge, layout, pageHead, ornament, emptyState } from "./html.mjs";

export const GENEALOGY_REL_LABELS = {
  father_of: "father of",
  mother_of: "mother of",
  son_of: "son of",
  daughter_of: "daughter of",
  spouse_of: "spouse of",
  sibling_of: "sibling of",
  guru_of: "guru of",
  shishya_of: "shishya of",
  incarnation_of: "incarnation of",
  created_by: "created by",
  descended_from: "descended from",
};

export const BEING_TYPES = [
  "deva",
  "devi",
  "asura",
  "rakshasa",
  "yaksha",
  "kinnara",
  "naga",
  "gandharva",
  "apsara",
  "rishi",
  "prajapati",
  "manu",
  "king",
  "human",
  "avatar",
  "pitri",
  "other",
];

function toStr(v) {
  return v == null ? "" : String(v).trim();
}

function asArray(v) {
  if (Array.isArray(v)) return v;
  if (v == null) return [];
  return [v];
}

function asStringArray(v) {
  let p = v;
  if (typeof p === "string") {
    const s = p.trim();
    if (!s) return [];
    if (s.startsWith("[")) {
      try {
        p = JSON.parse(s);
      } catch (e) {
        p = [s];
      }
    } else {
      return [s];
    }
  }
  if (!Array.isArray(p)) return [];
  return p.map((x) => toStr(x)).filter(Boolean);
}

function readJsonl(file) {
  const out = [];
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    const s = line.trim();
    if (!s) continue;
    try {
      out.push(JSON.parse(s));
    } catch (e) {
      // skip malformed line
    }
  }
  return out;
}

function normBeing(raw, i) {
  const id = toStr(raw.id) || `being-${i + 1}`;
  const gen = raw.generation != null && raw.generation !== "" && Number.isFinite(Number(raw.generation)) ? Number(raw.generation) : null;
  return {
    id,
    name: toStr(raw.name) || id,
    name_sa: toStr(raw.name_sa),
    aliases: asStringArray(raw.aliases),
    type: (toStr(raw.type) || "other").toLowerCase(),
    description: toStr(raw.description),
    generation: gen,
    source_urls: asStringArray(raw.source_urls),
  };
}

function normRelation(raw, i) {
  const from_id = toStr(raw.from_id);
  const to_id = toStr(raw.to_id);
  const relation = (toStr(raw.relation) || "related").toLowerCase();
  return {
    id: toStr(raw.id) || `gr:${from_id}|${relation}|${to_id}|${i}`,
    from_id,
    to_id,
    relation,
    source: toStr(raw.source),
    confidence: (toStr(raw.confidence) || "unknown").toLowerCase(),
  };
}

export function loadGenealogy({ exportDir, siteDir, isFixtureSource = false, warnings = [] }) {
  let raw = null;
  let isFixture = false;
  let file = null;
  const fixturesDir = path.resolve(siteDir, "fixtures");

  const exportFile = exportDir ? path.join(exportDir, "genealogy.json") : null;
  if (exportFile && fs.existsSync(exportFile)) {
    try {
      const j = JSON.parse(fs.readFileSync(exportFile, "utf8"));
      if (j && (asArray(j.beings).length || asArray(j.relations).length)) {
        raw = j;
        file = exportFile;
        isFixture = isFixtureSource || path.resolve(exportDir) === fixturesDir;
      }
    } catch (e) {
      warnings.push(`genealogy.json could not be parsed: ${e.message}`);
    }
  }
  if (!raw && exportDir) {
    const bj = path.join(exportDir, "genealogy", "beings.jsonl");
    const rj = path.join(exportDir, "genealogy", "relations.jsonl");
    if (fs.existsSync(bj) && fs.existsSync(rj)) {
      raw = { beings: readJsonl(bj), relations: readJsonl(rj), dynasties: [] };
      file = path.dirname(bj);
    }
  }
  if (!raw) {
    const fx = path.join(siteDir, "fixtures", "genealogy.json");
    if (fs.existsSync(fx)) {
      try {
        raw = JSON.parse(fs.readFileSync(fx, "utf8"));
        isFixture = true;
        file = fx;
      } catch (e) {
        warnings.push(`genealogy fixture could not be parsed: ${e.message}`);
      }
    }
  }
  if (!raw) raw = { beings: [], relations: [], dynasties: [] };

  const beings = [];
  const seen = new Set();
  for (const [i, b] of asArray(raw.beings).entries()) {
    if (!b || typeof b !== "object") continue;
    const n = normBeing(b, i);
    if (seen.has(n.id)) continue;
    seen.add(n.id);
    beings.push(n);
  }
  const byId = new Map(beings.map((b) => [b.id, b]));

  const relations = [];
  const relSeen = new Set();
  let droppedRelations = 0;
  for (const [i, r] of asArray(raw.relations).entries()) {
    if (!r || typeof r !== "object") continue;
    const n = normRelation(r, i);
    if (!n.from_id || !n.to_id || !byId.has(n.from_id) || !byId.has(n.to_id)) {
      droppedRelations++;
      continue;
    }
    if (relSeen.has(n.id)) continue;
    relSeen.add(n.id);
    relations.push(n);
  }
  if (droppedRelations) {
    warnings.push(`Genealogy: dropped ${droppedRelations} relation(s) whose endpoints are not in the beings list.`);
  }

  // Parent -> child adjacency for generation depth.
  const parentsOf = new Map();
  const childrenOf = new Map();
  const addParent = (parentId, childId) => {
    if (!byId.has(parentId) || !byId.has(childId) || parentId === childId) return;
    if (!parentsOf.has(childId)) parentsOf.set(childId, new Set());
    parentsOf.get(childId).add(parentId);
    if (!childrenOf.has(parentId)) childrenOf.set(parentId, new Set());
    childrenOf.get(parentId).add(childId);
  };
  for (const r of relations) {
    if (r.relation === "father_of" || r.relation === "mother_of") addParent(r.from_id, r.to_id);
    else if (r.relation === "son_of" || r.relation === "daughter_of") addParent(r.to_id, r.from_id);
    else if (r.relation === "created_by") addParent(r.to_id, r.from_id);
    else if (r.relation === "descended_from") addParent(r.to_id, r.from_id);
  }

  const gen = new Map();
  for (const b of beings) if (b.generation != null) gen.set(b.id, b.generation);
  const queue = [];
  for (const b of beings) {
    if (!parentsOf.has(b.id)) {
      if (!gen.has(b.id)) gen.set(b.id, 0);
      queue.push(b.id);
    }
  }
  let guard = 0;
  while (queue.length && guard < beings.length * 8) {
    guard++;
    const id = queue.shift();
    const g = gen.get(id);
    if (g == null) continue;
    for (const child of childrenOf.get(id) || []) {
      const explicit = byId.get(child)?.generation;
      if (explicit != null) {
        if (!gen.has(child)) gen.set(child, explicit);
      } else if (!gen.has(child) || gen.get(child) < g + 1) {
        gen.set(child, g + 1);
        queue.push(child);
      }
    }
  }
  for (const b of beings) {
    if (!gen.has(b.id)) gen.set(b.id, b.generation != null ? b.generation : null);
    b.generation = gen.get(b.id);
  }

  const genMap = new Map();
  for (const b of beings) {
    const key = b.generation == null ? "other" : String(b.generation);
    if (!genMap.has(key)) genMap.set(key, []);
    genMap.get(key).push(b);
  }
  const generations = [...genMap.entries()]
    .map(([key, list]) => ({
      generation: key === "other" ? null : Number(key),
      beings: list.slice().sort((a, b) => a.name.localeCompare(b.name)),
    }))
    .sort((a, b) => {
      if (a.generation == null) return 1;
      if (b.generation == null) return -1;
      return a.generation - b.generation;
    });

  const dynasties = asArray(raw.dynasties)
    .filter((d) => d && typeof d === "object")
    .map((d, i) => ({
      id: toStr(d.id) || `dynasty-${i + 1}`,
      name: toStr(d.name) || toStr(d.id) || `Dynasty ${i + 1}`,
      beings: asStringArray(d.beings).filter((id) => byId.has(id)),
    }));

  return {
    beings,
    relations,
    dynasties,
    generations,
    byId,
    source: {
      isFixture,
      label: isFixture ? "Sample genealogy fixture" : "Catalog genealogy export",
      generatedAt: toStr(raw.generated_at),
      file,
    },
  };
}

export function buildGenealogyData(genealogy) {
  return {
    beings: genealogy.beings.map((b) => ({
      id: b.id,
      name: b.name,
      name_sa: b.name_sa,
      aliases: b.aliases,
      type: b.type,
      description: b.description ? b.description.slice(0, 600) : null,
      generation: b.generation,
      source_urls: b.source_urls,
    })),
    relations: genealogy.relations.map((r) => ({
      id: r.id,
      from_id: r.from_id,
      to_id: r.to_id,
      relation: r.relation,
      source: r.source,
      confidence: r.confidence,
    })),
    dynasties: genealogy.dynasties,
    is_fixture: genealogy.source.isFixture,
  };
}

function typeBadge(type) {
  const key = (type || "other").toLowerCase();
  return badge(key, key === "avatar" || key === "deva" || key === "devi" ? "accent" : key === "asura" || key === "rakshasa" ? "warn" : "neutral", `Being type: ${key}`);
}

export function renderGenealogyPage(genealogy, site) {
  const rel = "";
  const { beings, relations, generations, dynasties, source } = genealogy;
  const genCount = generations.filter((g) => g.generation != null).length;

  const head = pageHead({
    kicker: "Genealogy",
    title: "Scriptural genealogy",
    sub: "The scriptural family tree: father, mother, child, spouse, sibling, guru–shishya and incarnation relations among gods, rishis, kings and epic families, with sources for each link.",
  });

  if (!beings.length) {
    const body = `${head}${ornament("ornament--small")}${emptyState("No genealogy data yet", "Beings and relations appear here when the catalog exports genealogy.json.")}`;
    return layout({
      title: "Genealogy",
      description: "Scriptural genealogy explorer: beings and relations with sources.",
      rel,
      active: "genealogy",
      body,
      site,
    });
  }

  const fixtureNotice = source.isFixture
    ? `<p class="notice-inline"><strong>Sample genealogy fixture.</strong> The genealogy export is not connected yet; the beings and relations shown are illustrative placeholders matching the export schema.</p>`
    : "";

  const stats = `<p class="stats-sub muted genealogy-stats">${beings.length.toLocaleString("en-US")} being${beings.length === 1 ? "" : "s"} · ${relations.length.toLocaleString("en-US")} relation${relations.length === 1 ? "" : "s"} · ${genCount} generation${genCount === 1 ? "" : "s"}${dynasties.length ? ` · ${dynasties.length} dynast${dynasties.length === 1 ? "y" : "ies"}` : ""}</p>`;

  const dynastyChips = dynasties.length
    ? `<div class="chip-row genealogy-dynasties">${dynasties
        .map((d) => `<button type="button" class="chip" data-dynasty="${esc(d.id)}">${esc(d.name)} <span class="chip-count">${d.beings.length}</span></button>`)
        .join("")}</div>`
    : "";

  const noscriptList = generations
    .map(
      (g) => `<section class="gen-section">
      <h2>${g.generation == null ? "Other beings" : `Generation ${g.generation}`} <span class="count">${g.beings.length}</span></h2>
      <ul class="gen-static-list">${g.beings
        .slice(0, 300)
        .map(
          (b) =>
            `<li><strong>${esc(b.name)}</strong>${b.name_sa ? ` <span lang="sa">${esc(b.name_sa)}</span>` : ""} ${typeBadge(b.type)}${b.description ? ` — <span class="muted">${esc(b.description)}</span>` : ""}</li>`
        )
        .join("")}</ul>
      ${g.beings.length > 300 ? `<p class="small muted">Showing 300 of ${g.beings.length} beings.</p>` : ""}
    </section>`
    )
    .join("");

  const body = `
${head}
${ornament("ornament--small")}
${fixtureNotice}
${stats}
<div class="genealogy-controls">
  <label class="filter-field genealogy-search-field">Search a being
    <input id="genealogy-search" type="search" placeholder="Brahma, Vishnu, Shiva, Manu, Ravana, Krishna, Arjuna…" autocomplete="off" aria-controls="genealogy-results">
  </label>
  <div id="genealogy-results" class="genealogy-results" hidden></div>
</div>
${dynastyChips}
<div class="genealogy-layout">
  <div class="genealogy-tree-wrap">
    <div class="section-head"><h2>Generations <span class="count">${genCount}</span></h2><div class="section-actions"><button type="button" id="genealogy-expand" class="btn-ghost">Expand all</button><button type="button" id="genealogy-collapse" class="btn-ghost">Collapse all</button></div></div>
    <div id="genealogy-tree" class="genealogy-tree"></div>
  </div>
  <aside id="genealogy-panel" class="genealogy-panel" aria-live="polite">
    <p class="muted">Select a being to see its relations and sources.</p>
  </aside>
</div>
<noscript>
  <div class="notice-inline">The interactive tree needs JavaScript. The beings are listed by generation below.</div>
  ${noscriptList}
</noscript>`;

  return layout({
    title: "Genealogy",
    description: "Scriptural genealogy explorer: father, mother, child, spouse, sibling, guru–shishya and incarnation relations with sources.",
    rel,
    active: "genealogy",
    body,
    site,
    scripts: [{ src: "data/genealogy.js" }, { src: "assets/genealogy.js" }],
  });
}
