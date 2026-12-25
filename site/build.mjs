#!/usr/bin/env node
// Granthakosha static site build.
// Usage: npm run build            (reads ../catalog/export if present, else fixtures/)
//        node build.mjs --data <dir>
// Output: site/dist/ — open dist/index.html directly or run `npm run preview`.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { loadData } from "./lib/data.mjs";
import { CATEGORIES } from "./lib/taxonomy.mjs";
import { buildSearchIndex, buildLineageData, buildTopicsData } from "./lib/search.mjs";
import { loadGenealogy, buildGenealogyData, renderGenealogyPage } from "./lib/genealogy.mjs";
import { jsonForScript } from "./lib/html.mjs";
import {
  renderHome,
  renderSearchPage,
  renderWork,
  renderEdition,
  renderPerson,
  renderBrowseIndex,
  renderCategoryPage,
  renderTopicsIndex,
  renderTopicPage,
  renderLineagePage,
  renderLearnPage,
  renderAboutPage,
  renderNotFound,
} from "./lib/pages.mjs";

const siteDir = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.join(siteDir, "dist");

let dataDirArg = null;
const args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--data" && args[i + 1]) dataDirArg = args[++i];
  else if (args[i].startsWith("--data=")) dataDirArg = args[i].slice("--data=".length);
}

const t0 = Date.now();
const data = loadData({ siteDir, dataDir: dataDirArg });
const genealogy = loadGenealogy({ exportDir: data.source.dir, siteDir, isFixtureSource: data.source.isFixture, warnings: data.warnings });
const site = {
  isFixture: data.source.isFixture,
  label: data.source.label,
  generatedAt: data.source.generatedAt,
  stats: data.stats,
};

fs.rmSync(distDir, { recursive: true, force: true });
for (const dir of ["", "work", "edition", "person", "browse", "topic", "data", "assets"]) {
  fs.mkdirSync(path.join(distDir, dir), { recursive: true });
}

let pageCount = 0;
function write(relPath, content) {
  const fp = path.join(distDir, relPath);
  fs.mkdirSync(path.dirname(fp), { recursive: true });
  fs.writeFileSync(fp, content, "utf8");
  if (relPath.endsWith(".html")) pageCount++;
}

// Static assets
const assetsDir = path.join(siteDir, "assets");
if (fs.existsSync(assetsDir)) {
  for (const f of fs.readdirSync(assetsDir)) {
    const src = path.join(assetsDir, f);
    if (fs.statSync(src).isFile()) fs.copyFileSync(src, path.join(distDir, "assets", f));
  }
}

const lineage = buildLineageData(data);
const searchIndex = buildSearchIndex(data);
const topicsData = buildTopicsData(data);

// Root pages
write("index.html", renderHome(data, site));
write("search.html", renderSearchPage(data, site));
write("browse.html", renderBrowseIndex(data, site));
write("topics.html", renderTopicsIndex(data, site));
write("lineage.html", renderLineagePage(data, site, lineage));
write("genealogy.html", renderGenealogyPage(genealogy, site));
write("learn.html", renderLearnPage(data, site));
write("about.html", renderAboutPage(data, site));
write("404.html", renderNotFound(data, site));

// Category pages (all taxonomy categories, including empty ones)
for (const cat of CATEGORIES) {
  write(`browse/${cat.id}.html`, renderCategoryPage(data, site, cat));
}

// Work, edition, person and topic pages
for (const w of data.works) {
  write(`work/${data.workSlugById.get(w.id)}.html`, renderWork(data, site, w));
}
for (const e of data.editions) {
  write(`edition/${data.editionSlugById.get(e.id)}.html`, renderEdition(data, site, e));
}
for (const p of data.persons) {
  write(`person/${data.personSlugById.get(p.id)}.html`, renderPerson(data, site, p));
}
for (const t of data.topics) {
  write(`topic/${data.topicSlugById.get(t.id)}.html`, renderTopicPage(data, site, t));
}

// Client-side data files (JS assignments so file:// works without fetch/CORS)
write(
  "data/index.js",
  `window.GK_INDEX = ${jsonForScript({
    works: searchIndex.works,
    editions: searchIndex.editions,
    persons: searchIndex.persons,
    categories: Object.fromEntries(CATEGORIES.map((c) => [c.id, c.label])),
  })};\n`
);
write("data/passages.js", `window.GK_PASSAGES = ${jsonForScript(searchIndex.passages)};\n`);
write("data/topics.js", `window.GK_TOPICS = ${jsonForScript(topicsData)};\n`);
write("data/lineage.js", `window.GK_LINEAGE = ${jsonForScript(lineage)};\n`);
write("data/genealogy.js", `window.GK_GENEALOGY = ${jsonForScript(buildGenealogyData(genealogy))};\n`);

const buildInfo = {
  built_at: new Date().toISOString(),
  data_source: data.source.isFixture ? "site/fixtures" : "catalog/export",
  is_fixture: data.source.isFixture,
  snapshot_date: data.source.generatedAt,
  counts: {
    works: data.stats.works,
    editions: data.stats.editions,
    passages: data.stats.passages,
    persons: data.stats.persons,
    versions: data.stats.versions,
    lineage_edges: data.stats.lineage_edges,
    topics: data.stats.topics,
    topic_edges: data.stats.topic_edges,
    topic_mentions: data.stats.topic_mentions,
    sources: data.stats.sources,
    categories: data.stats.categories,
  },
  pages: pageCount,
  genealogy: {
    source: genealogy.source.isFixture ? "site/fixtures" : "catalog/export",
    is_fixture: genealogy.source.isFixture,
    beings: genealogy.beings.length,
    relations: genealogy.relations.length,
    dynasties: genealogy.dynasties.length,
    generations: genealogy.generations.length,
  },
  dropped_text_urls: {
    count: data.droppedTextUrls.length,
    items: data.droppedTextUrls,
  },
  warnings: data.warnings,
};
write("build-info.json", JSON.stringify(buildInfo, null, 2) + "\n");

function dirSize(dir) {
  let total = 0;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const fp = path.join(dir, entry.name);
    if (entry.isDirectory()) total += dirSize(fp);
    else total += fs.statSync(fp).size;
  }
  return total;
}

const distBytes = dirSize(distDir);
const mb = (n) => `${(n / 1024 / 1024).toFixed(2)} MB`;
const elapsed = ((Date.now() - t0) / 1000).toFixed(2);

console.log(`Granthakosha site built in ${elapsed}s`);
console.log(`  data source : ${data.source.isFixture ? "site/fixtures (SAMPLE FIXTURE)" : "catalog/export"} (${data.source.dir})`);
console.log(`  works       : ${data.stats.works}`);
console.log(`  editions    : ${data.stats.editions}`);
console.log(`  passages    : ${data.stats.passages}`);
console.log(`  persons     : ${data.stats.persons}`);
console.log(`  versions    : ${data.stats.versions}`);
console.log(`  lineage     : ${data.stats.lineage_edges} edges (${data.stats.lineage_curated} curated, ${data.stats.lineage_extracted} extracted, ${data.stats.lineage_junk} junk-name hidden)`);
console.log(`  topics      : ${data.stats.topics} (${data.stats.topic_edges} edges, ${data.stats.topic_mentions} work tags)`);
console.log(`  genealogy   : ${genealogy.beings.length} beings, ${genealogy.relations.length} relations (${genealogy.source.isFixture ? "SAMPLE FIXTURE" : "catalog/export"})`);
console.log(`  pages       : ${pageCount}`);
console.log(`  dist size   : ${mb(distBytes)} (${distBytes} bytes)`);
if (data.warnings.length) {
  console.log(`  warnings    : ${data.warnings.length}`);
  for (const w of data.warnings.slice(0, 10)) console.log(`    - ${w}`);
}
if (data.droppedTextUrls.length) {
  console.log(`  dropped text_url (guessed _djvu.txt, source_url used instead): ${data.droppedTextUrls.length}`);
  for (const d of data.droppedTextUrls) console.log(`    - ${d.edition_id}: ${d.text_url}`);
}
console.log(`  output      : ${distDir}`);
