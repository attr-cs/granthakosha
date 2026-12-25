#!/usr/bin/env node
// Harvest bhagavad-gita.org: every verse page linked from the 18 chapter pages, with the
// commentaries of the four Vaisnava sampradayas (Rudra / Brahma / Sri / Kumara) in text.
//
// The site sits behind a JS proof-of-work challenge (challenge.mjs solves it and keeps the
// wssplashchk cookie). On this site the Sanskrit shloka, transliteration, anvaya and translation
// are PNG images; the four commentaries are HTML text. The site's own verse numbering differs
// from the standard 701-verse numbering (e.g. URL verse-02-47.html is labelled "Chapter 2, Verse 48",
// and some pages combine verses), so the site's own label is stored verbatim and the URL numbers
// are kept as chapter/verse_url_number.
//
// Output (Granthakosha source raw contract):
//   catalog/raw/bhagavad-gita-org/items.jsonl      one item per verse page
//   catalog/raw/bhagavad-gita-org/text/<id>.txt.gz readable text (commentaries + image/audio URLs)
//   catalog/raw/bhagavad-gita-org/manifest.json
//   catalog/raw/bhagavad-gita-org/README.md
//   catalog/raw/bhagavad-gita-org/cache/<ch>_<v>.json   resumable cache
//   catalog/raw/bhagavad-gita-org/harvest.log
//
// Usage:
//   node pipeline/sources/bhagavad-gita-org/harvest.mjs                # all + build
//   node pipeline/sources/bhagavad-gita-org/harvest.mjs --workers 4
//   node pipeline/sources/bhagavad-gita-org/harvest.mjs --limit 3      # smoke test
//   node pipeline/sources/bhagavad-gita-org/harvest.mjs --build-only
//   node pipeline/sources/bhagavad-gita-org/harvest.mjs --status
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { ChallengeClient } from './challenge.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..', '..');
const RAW_DIR = path.join(ROOT, 'catalog', 'raw', 'bhagavad-gita-org');
const CACHE_DIR = path.join(RAW_DIR, 'cache');
const TEXT_DIR = path.join(RAW_DIR, 'text');
const ITEMS_PATH = path.join(RAW_DIR, 'items.jsonl');
const MANIFEST_PATH = path.join(RAW_DIR, 'manifest.json');
const LOG_PATH = path.join(RAW_DIR, 'harvest.log');
const BASE = 'https://www.bhagavad-gita.org';
const SOURCE = 'bhagavad-gita-org';

const args = process.argv.slice(2);
function argNum(name, def) { const i = args.indexOf(name); return i >= 0 && args[i + 1] ? parseInt(args[i + 1], 10) : def; }
const WORKERS = argNum('--workers', 4);
const LIMIT = argNum('--limit', 0);
const BUILD_ONLY = args.includes('--build-only');
const STATUS = args.includes('--status');

fs.mkdirSync(CACHE_DIR, { recursive: true });
fs.mkdirSync(TEXT_DIR, { recursive: true });

function log(msg) {
  const line = `[${new Date().toISOString().slice(11, 19)}] ${msg}`;
  console.log(line);
  try { fs.appendFileSync(LOG_PATH, line + '\n'); } catch {}
}

function decodeEntities(s) {
  return s
    .replace(/&nbsp;/gi, ' ').replace(/&amp;/gi, '&').replace(/&lt;/gi, '<').replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"').replace(/&#0?39;|&apos;|&#x27;/gi, "'")
    .replace(/&ldquo;/gi, '\u201c').replace(/&rdquo;/gi, '\u201d').replace(/&lsquo;/gi, '\u2018').replace(/&rsquo;/gi, '\u2019')
    .replace(/&mdash;/gi, '\u2014').replace(/&ndash;/gi, '\u2013').replace(/&hellip;/gi, '\u2026')
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)));
}

function cleanHtml(frag) {
  let s = frag;
  s = s.replace(/<script[\s\S]*?<\/script>/gi, '').replace(/<style[\s\S]*?<\/style>/gi, '');
  s = s.replace(/<br\s*\/?>/gi, '\n').replace(/<\/p\s*>/gi, '\n\n').replace(/<p[^>]*>/gi, '');
  s = s.replace(/<\/div\s*>/gi, '\n').replace(/<[^>]+>/g, '');
  s = decodeEntities(s).replace(/\u00a0/g, ' ').replace(/\r/g, '').replace(/\ufeff/g, '');
  const lines = s.split('\n').map(l => l.replace(/[ \t]+/g, ' ').trim());
  const out = [];
  for (const ln of lines) {
    if (ln === '' && (out.length === 0 || out[out.length - 1] === '')) continue;
    out.push(ln);
  }
  return out.join('\n').trim();
}

function parseVerse(html, ch, v, url) {
  const titleM = html.match(/<title>([\s\S]*?)<\/title>/i);
  const pageTitle = titleM ? decodeEntities(titleM[1]).trim() : '';
  const siteLabelM = pageTitle.match(/Chapter\s+(\d+)\s*,\s*Verse\s+([\d,\s-]+)/i);
  const siteLabel = siteLabelM ? `Chapter ${siteLabelM[1]}, Verse ${siteLabelM[2].trim()}` : pageTitle;
  const chapterTitleM = html.match(/<td[^>]*valign=middle[^>]*align=center[^>]*>[\s\S]*?<font size=5>([\s\S]*?)<\/font>/i);
  const chapterTitle = chapterTitleM ? cleanHtml(chapterTitleM[1]) : '';
  // commentaries: each cell starts with <div align=center><u>Sampradaya:</u></div>
  const commentaries = [];
  const marks = [...html.matchAll(/<div align=center>\s*<u>([\s\S]*?)<\/u>\s*<\/div>/gi)];
  for (let i = 0; i < marks.length; i++) {
    const start = marks[i].index;
    const end = i + 1 < marks.length ? marks[i + 1].index : html.length;
    const cell = html.slice(start, end);
    const sampradaya = cleanHtml(marks[i][1]).replace(/:$/, '');
    const achM = cell.match(/<font size=1>([\s\S]*?)<\/font>/i);
    const acharya = achM ? cleanHtml(achM[1]) : '';
    const cm = cell.match(/<center>([\s\S]*?)<\/center>/i);
    const ctitle = cm ? cleanHtml(cm[1]) : '';
    const jm = cell.match(/<div align=justify>([\s\S]*?)<\/div>/i);
    const text = jm ? cleanHtml(jm[1]) : '';
    if (text) commentaries.push({ sampradaya, acharya, title: ctitle, text });
  }
  const images = [...new Set([...html.matchAll(/src=["']?(png\/verse-[^"'\s>]+\.png)/gi)].map(x => `${BASE}/Gita/${x[1]}`))];
  const audio = [...new Set([...html.matchAll(/src=["']?(\/AudioArchive\/Gita\/[^"'\s>]+\.mp3)/gi)].map(x => `${BASE}${x[1]}`))];
  return {
    chapter: ch,
    verse_url_number: v,
    site_label: siteLabel,
    page_title: pageTitle,
    chapter_title: chapterTitle,
    commentaries,
    images,
    audio,
    source_url: url,
    fetched_at: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
  };
}

function cachePath(ch, v) { return path.join(CACHE_DIR, `${ch}_${v}.json`); }
function verseUrl(ch, v) { return `${BASE}/Gita/verse-${String(ch).padStart(2, '0')}-${String(v).padStart(2, '0')}.html`; }

async function loadChapters(client) {
  const cp = path.join(CACHE_DIR, '_chapters.json');
  if (fs.existsSync(cp)) {
    try { return JSON.parse(fs.readFileSync(cp, 'utf8')); } catch {}
  }
  const out = {};
  for (let ch = 1; ch <= 18; ch++) {
    const url = `${BASE}/Gita/chapter-${String(ch).padStart(2, '0')}.html`;
    const r = await client.get(url);
    const verses = [...new Set([...r.body.matchAll(/verse-(\d+)-(\d+)\.html/g)].map(x => parseInt(x[2], 10)))].sort((a, b) => a - b);
    const titleM = r.body.match(/<title>([\s\S]*?)<\/title>/i);
    out[ch] = { verses, page_title: titleM ? decodeEntities(titleM[1]).trim() : '' };
    log(`chapter ${ch}: ${verses.length} verse pages (${verses[0]}..${verses[verses.length - 1]})`);
  }
  fs.writeFileSync(cp, JSON.stringify(out, null, 1));
  return out;
}

async function harvestOne(client, ch, v) {
  const cp = cachePath(ch, v);
  if (fs.existsSync(cp)) {
    try {
      const d = JSON.parse(fs.readFileSync(cp, 'utf8'));
      if (d && Array.isArray(d.commentaries)) return 'cached';
    } catch {}
  }
  const url = verseUrl(ch, v);
  const r = await client.get(url);
  if (r.status !== 200) throw new Error(`HTTP ${r.status} for ${url}`);
  const rec = parseVerse(r.body, ch, v, url);
  if (!rec.commentaries.length) throw new Error(`no commentaries parsed for ${url} (len=${r.body.length})`);
  const tmp = cp + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(rec));
  fs.renameSync(tmp, cp);
  return 'fetched';
}

function renderText(rec) {
  const lines = [];
  lines.push(`Bhagavad-Gita — ${rec.site_label} (bhagavad-gita.org)`);
  lines.push(`Source: ${rec.source_url}`);
  lines.push(`Fetched: ${rec.fetched_at}`);
  if (rec.chapter_title) lines.push(`Chapter: ${rec.chapter_title}`);
  lines.push('');
  lines.push('Note: on bhagavad-gita.org the Sanskrit shloka, transliteration, anvaya and translation are images; the commentaries below are text.');
  lines.push('');
  for (const c of rec.commentaries) {
    lines.push(`=== ${c.sampradaya} — ${c.title || c.acharya} ===`);
    lines.push(c.text);
    lines.push('');
  }
  if (rec.images.length) { lines.push('=== Images (Sanskrit, transliteration, anvaya, translation) ==='); lines.push(...rec.images); lines.push(''); }
  if (rec.audio.length) { lines.push('=== Audio ==='); lines.push(...rec.audio); lines.push(''); }
  return lines.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}

function build(chapters) {
  const items = [];
  const missing = [];
  let textBytes = 0;
  for (let ch = 1; ch <= 18; ch++) {
    const verses = (chapters[ch] && chapters[ch].verses) || [];
    for (const v of verses) {
      const cp = cachePath(ch, v);
      if (!fs.existsSync(cp)) { missing.push(`${ch}:${v}`); continue; }
      const rec = JSON.parse(fs.readFileSync(cp, 'utf8'));
      const tid = `bhagavad-gita-org_${ch}_${v}`;
      const tp = path.join(TEXT_DIR, `${tid}.txt.gz`);
      const gz = zlib.gzipSync(Buffer.from(renderText(rec), 'utf8'), { level: 6 });
      fs.writeFileSync(tp, gz);
      textBytes += gz.length;
      const commentators = [...new Set(rec.commentaries.map(c => c.acharya).filter(Boolean))];
      const item = {
        source: SOURCE,
        source_item_id: `bhagavad-gita-org:${ch}:${v}`,
        source_url: rec.source_url,
        download_url: rec.source_url,
        text_path: `text/${tid}.txt.gz`,
        title: `Bhagavad-Gita ${rec.site_label} — commentaries of the four Vaisnava sampradayas (bhagavad-gita.org)`,
        title_sa: null,
        author: 'Vyasa (traditional attribution)',
        commentator: commentators.join('; ') || null,
        translator: null,
        editor: null,
        publisher: 'Bhagavad-Gita Trust (bhagavad-gita.org)',
        year: null,
        language: 'en, sa',
        script: 'Latin',
        pages: null,
        license: 'unknown',
        rights: '© Bhagavad-Gita Trust 1998-2015 (bhagavad-gita.org); preserved with attribution.',
        metadata: {
          raw: {
            chapter: ch,
            verse_url_number: v,
            site_label: rec.site_label,
            page_title: rec.page_title,
            chapter_title: rec.chapter_title,
            commentaries: rec.commentaries,
            images: rec.images,
            audio: rec.audio,
            source_url: rec.source_url,
            fetched_at: rec.fetched_at,
            note: 'Sanskrit shloka, transliteration, anvaya and translation are PNG images on bhagavad-gita.org; commentaries are text. The site verse numbering differs from the standard 701-verse numbering; site_label is verbatim.',
          },
        },
      };
      items.push(item);
    }
  }
  fs.writeFileSync(ITEMS_PATH, items.map(x => JSON.stringify(x)).join('\n') + (items.length ? '\n' : ''));
  const expected = Object.values(chapters).reduce((a, c) => a + c.verses.length, 0);
  const manifest = {
    source: SOURCE,
    generated_at: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
    count: items.length,
    expected,
    missing,
    bytes: { items_jsonl: fs.statSync(ITEMS_PATH).size, text_gz: textBytes },
    notes: 'bhagavad-gita.org verse pages linked from the 18 chapter pages (653 pages; the site does not host all 701 standard verses and combines some verses). Four Vaisnava sampradaya commentaries in text (Sridhara Swami, Madhvacarya, Ramanuja, Kesava Kasmiri); Sanskrit/transliteration/anvaya/translation are images (URLs recorded).',
  };
  fs.writeFileSync(MANIFEST_PATH, JSON.stringify(manifest, null, 1));
  return manifest;
}

async function main() {
  const client = new ChallengeClient({ log });
  const chapters = await loadChapters(client);
  const pairs = [];
  for (let ch = 1; ch <= 18; ch++) for (const v of (chapters[ch] ? chapters[ch].verses : [])) pairs.push([ch, v]);
  const cached = pairs.filter(([ch, v]) => fs.existsSync(cachePath(ch, v))).length;
  if (STATUS) { console.log(JSON.stringify({ expected: pairs.length, cached, missing: pairs.length - cached })); return; }
  if (BUILD_ONLY) { const m = build(chapters); log(`build: ${m.count} items missing=${m.missing.length} bytes=${JSON.stringify(m.bytes)}`); return; }
  let todo = pairs.filter(([ch, v]) => !fs.existsSync(cachePath(ch, v)));
  if (LIMIT) todo = todo.slice(0, LIMIT);
  log(`start: expected=${pairs.length} cached=${cached} todo=${todo.length} workers=${WORKERS}`);
  const t0 = Date.now();
  let done = 0, errors = 0, idx = 0;
  async function worker() {
    while (idx < todo.length) {
      const [ch, v] = todo[idx++];
      try {
        const how = await harvestOne(client, ch, v);
        done++;
        if (done % 25 === 0 || done === todo.length) {
          const rate = done / Math.max((Date.now() - t0) / 1000, 0.01);
          log(`progress ${done}/${todo.length} (${how}) ${rate.toFixed(2)} pages/s errors=${errors}`);
        }
      } catch (e) { errors++; log(`ERROR ${ch}:${v}: ${e.message}`); }
    }
  }
  await Promise.all(Array.from({ length: Math.max(1, WORKERS) }, () => worker()));
  const m = build(chapters);
  log(`done: items=${m.count} missing=${m.missing.length} errors=${errors} elapsed=${((Date.now() - t0) / 1000).toFixed(1)}s`);
  if (m.missing.length) process.exitCode = 1;
}

main().catch(e => { console.error(e); process.exit(1); });
