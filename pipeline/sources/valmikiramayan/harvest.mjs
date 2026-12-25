#!/usr/bin/env node
// Harvest the Valmiki Ramayana (Sanskrit + word-for-word + English translation + comments)
// from valmikiramayan.net (Desiraju Hanumanta Rao's word-for-word translation site).
//
// The site sits behind a JS proof-of-work challenge; challenge.mjs solves it and keeps the
// wssplashchk cookie. Every sarga (chapter) of the six kandas is fetched, parsed into verses
// (Sanskrit shloka, ITRANS, pratipada/word-for-word, tat/translation, comment), cached as JSON,
// and assembled into the Granthakosha source raw contract:
//
//   catalog/raw/valmikiramayan/items.jsonl      one item per sarga
//   catalog/raw/valmikiramayan/sargas.jsonl     structured per-sarga records (verses included)
//   catalog/raw/valmikiramayan/text/<id>.txt.gz readable per-sarga text
//   catalog/raw/valmikiramayan/manifest.json
//   catalog/raw/valmikiramayan/README.md
//   catalog/raw/valmikiramayan/cache/<kanda>_<sarga>.json   resumable cache
//   catalog/raw/valmikiramayan/harvest.log
//
// Usage:
//   node pipeline/sources/valmikiramayan/harvest.mjs                 # harvest all + build
//   node pipeline/sources/valmikiramayan/harvest.mjs --workers 4
//   node pipeline/sources/valmikiramayan/harvest.mjs --limit 3       # smoke test
//   node pipeline/sources/valmikiramayan/harvest.mjs --build-only
//   node pipeline/sources/valmikiramayan/harvest.mjs --status
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { ChallengeClient } from './challenge.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..', '..');
const RAW_DIR = path.join(ROOT, 'catalog', 'raw', 'valmikiramayan');
const CACHE_DIR = path.join(RAW_DIR, 'cache');
const TEXT_DIR = path.join(RAW_DIR, 'text');
const ITEMS_PATH = path.join(RAW_DIR, 'items.jsonl');
const SARGAS_PATH = path.join(RAW_DIR, 'sargas.jsonl');
const MANIFEST_PATH = path.join(RAW_DIR, 'manifest.json');
const LOG_PATH = path.join(RAW_DIR, 'harvest.log');
const BASE = 'https://valmikiramayan.net';

const SOURCE = 'valmikiramayan';
const KANDAS = [
  { id: 'baala', name: 'Bala Kanda', prefix: 'bala', contents: 'baala/baala_contents.htm', sargas: 77 },
  { id: 'ayodhya', name: 'Ayodhya Kanda', prefix: 'ayodhya', contents: 'ayodhya/ayodhya_contents.htm', sargas: 119 },
  { id: 'aranya', name: 'Aranya Kanda', prefix: 'aranya', contents: 'aranya/aranya_contents.htm', sargas: 75 },
  { id: 'kish', name: 'Kishkindha Kanda', prefix: 'kishkindha', contents: 'kish/kishkindha_contents.htm', sargas: 67 },
  { id: 'sundara', name: 'Sundara Kanda', prefix: 'sundara', contents: 'sundara/sundara_contents.htm', sargas: 68 },
  { id: 'yuddha', name: 'Yuddha Kanda', prefix: 'yuddha', contents: 'yuddha/yuddha_contents.htm', sargas: 128 },
];

const args = process.argv.slice(2);
function argNum(name, def) {
  const i = args.indexOf(name);
  return i >= 0 && args[i + 1] ? parseInt(args[i + 1], 10) : def;
}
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
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"')
    .replace(/&#0?39;|&apos;|&#x27;/gi, "'")
    .replace(/&ldquo;/gi, '\u201c').replace(/&rdquo;/gi, '\u201d')
    .replace(/&lsquo;/gi, '\u2018').replace(/&rsquo;/gi, '\u2019')
    .replace(/&mdash;/gi, '\u2014').replace(/&ndash;/gi, '\u2013')
    .replace(/&hellip;/gi, '\u2026')
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)));
}

function cleanHtml(frag) {
  let s = frag;
  s = s.replace(/<script[\s\S]*?<\/script>/gi, '');
  s = s.replace(/<style[\s\S]*?<\/style>/gi, '');
  s = s.replace(/<br\s*\/?>/gi, '\n');
  s = s.replace(/<\/p\s*>/gi, '\n');
  s = s.replace(/<[^>]+>/g, '');
  s = decodeEntities(s);
  s = s.replace(/\u00a0/g, ' ').replace(/\r/g, '').replace(/\ufeff/g, '').replace(/\u200b/g, '');
  const lines = s.split('\n').map(l => l.replace(/[ \t]+/g, ' ').trim());
  const out = [];
  for (const ln of lines) {
    if (ln === '' && (out.length === 0 || out[out.length - 1] === '')) continue;
    out.push(ln);
  }
  return out.join('\n').trim();
}

function parseSarga(html, kanda, sarga, url) {
  const titleM = html.match(/<title>([\s\S]*?)<\/title>/i);
  const pageTitle = titleM ? decodeEntities(titleM[1]).replace(/\ufeff/g, '').trim() : '';
  const firstVerloc = html.indexOf('<p class="verloc"');
  const head = firstVerloc >= 0 ? html.slice(0, firstVerloc) : html;
  const intro = [];
  for (const m of head.matchAll(/<p class="([^"]+)"[^>]*>([\s\S]*?)<\/p>/gi)) {
    const t = cleanHtml(m[2]);
    if (t) intro.push({ cls: m[1], text: t });
  }
  const h3 = head.match(/<h3[^>]*>([\s\S]*?)<\/h3>/i);
  const heading = h3 ? cleanHtml(h3[1]) : '';
  let rest = firstVerloc >= 0 ? html.slice(firstVerloc) : '';
  // cut the Verse Locator table and footer
  const locIdx = rest.search(/<h3>\s*<a name="VerseLocator"|<a name="VerseLocator"/i);
  let tail = '';
  if (locIdx >= 0) { tail = rest.slice(locIdx); rest = rest.slice(0, locIdx); }
  const colophonM = tail.match(/<h4[^>]*>([\s\S]*?)<\/h4>/i);
  const colophon = colophonM ? cleanHtml(colophonM[1]) : '';
  const creditM = tail.match(/<p[^>]*class="smItS"[^>]*>([\s\S]*?)<\/p>/i);
  const credits = creditM ? cleanHtml(creditM[1]) : '';
  const segs = rest.split(/<p class="verloc"[^>]*>/i).slice(1);
  const verses = [];
  for (const seg of segs) {
    const anchors = [...seg.matchAll(/<a name="Verse(\d+)"/gi)].map(m => parseInt(m[1], 10));
    const numbers = anchors.length ? anchors : [verses.length + 1];
    const v = { numbers, sanskrit: [], itrans: [], pratipada: [], translation: [], comment: [], other: [] };
    for (const b of seg.matchAll(/<p class="([^"]+)"[^>]*>([\s\S]*?)<\/p>/gi)) {
      const cls = b[1];
      const raw = b[2];
      if (cls === 'SanSloka') {
        if (/<audio/i.test(raw) && !cleanHtml(raw)) continue;
        const t = cleanHtml(raw);
        if (t) v.sanskrit.push(t);
      } else if (cls === 'ItrSloka') {
        const t = cleanHtml(raw); if (t) v.itrans.push(t);
      } else if (cls === 'pratipada') {
        const t = cleanHtml(raw); if (t) v.pratipada.push(t);
      } else if (cls === 'tat') {
        const t = cleanHtml(raw); if (t) v.translation.push(t);
      } else if (cls === 'comment') {
        const t = cleanHtml(raw); if (t) v.comment.push(t);
      } else {
        const t = cleanHtml(raw); if (t) v.other.push({ cls, text: t });
      }
    }
    verses.push({
      numbers,
      sanskrit: v.sanskrit.join('\n'),
      itrans: v.itrans.join('\n'),
      pratipada: v.pratipada.join('\n'),
      translation: v.translation.join('\n'),
      comment: v.comment.join('\n'),
      other: v.other,
    });
  }
  return {
    kanda: kanda.id,
    kanda_name: kanda.name,
    sarga,
    page_title: pageTitle,
    heading,
    intro,
    verses,
    verse_numbers: [...new Set(verses.flatMap(v => v.numbers))],
    colophon,
    credits,
    source_url: url,
    fetched_at: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
  };
}

function cachePath(kanda, sarga) { return path.join(CACHE_DIR, `${kanda}_${sarga}.json`); }
function sargaUrl(kanda, sarga) { return `${BASE}/${kanda.id}/sarga${sarga}/${kanda.prefix}sans${sarga}.htm`; }

async function loadContents(client) {
  const out = {};
  for (const k of KANDAS) {
    const cp = path.join(CACHE_DIR, `_contents_${k.id}.json`);
    if (fs.existsSync(cp)) {
      try { out[k.id] = JSON.parse(fs.readFileSync(cp, 'utf8')); continue; } catch {}
    }
    const r = await client.get(`${BASE}/${k.contents}`);
    const titles = {};
    for (const m of r.body.matchAll(/<div class="chpt">\s*(\d+)\s*:\s*([\s\S]*?)<\/div>/gi)) {
      titles[parseInt(m[1], 10)] = cleanHtml(m[2]);
    }
    for (const m of r.body.matchAll(/<div class="style1">\s*(\d+)\.\s*(?:&nbsp;|\s)*([\s\S]*?)<\/div>/gi)) {
      const n = parseInt(m[1], 10);
      if (!(n in titles)) titles[n] = cleanHtml(m[2]);
    }
    for (const m of r.body.matchAll(/<a class="nav"[^>]*>\s*(\d+)\s*:\s*([\s\S]*?)<\/a>/gi)) {
      const n = parseInt(m[1], 10);
      if (!(n in titles)) titles[n] = cleanHtml(m[2]);
    }
    const links = [...new Set([...r.body.matchAll(/href\s*=\s*["']?([^"'\s>]*sarga(\d+)[^"'\s>]*frame\.htm)/gi)].map(m => parseInt(m[2], 10)))].sort((a, b) => a - b);
    out[k.id] = { kanda: k.id, sargas: k.sargas, links, titles };
    fs.writeFileSync(cp, JSON.stringify(out[k.id], null, 1));
    log(`contents ${k.id}: ${links.length} sarga links, ${Object.keys(titles).length} titles`);
  }
  return out;
}

async function harvestOne(client, kanda, sarga) {
  const cp = cachePath(kanda.id, sarga);
  if (fs.existsSync(cp)) {
    try {
      const d = JSON.parse(fs.readFileSync(cp, 'utf8'));
      if (d && Array.isArray(d.verses) && d.verses.length > 0) return 'cached';
    } catch {}
  }
  const url = sargaUrl(kanda, sarga);
  const r = await client.get(url);
  if (r.status !== 200) throw new Error(`HTTP ${r.status} for ${url}`);
  const rec = parseSarga(r.body, kanda, sarga, url);
  if (!rec.verses.length) throw new Error(`no verses parsed for ${url} (len=${r.body.length})`);
  const tmp = cp + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(rec));
  fs.renameSync(tmp, cp);
  return 'fetched';
}

function renderText(rec, sargaTitle) {
  const lines = [];
  lines.push(`Valmiki Ramayana — ${rec.kanda_name} — Sarga ${rec.sarga}${sargaTitle ? ': ' + sargaTitle : ''}`);
  lines.push(`Source: ${rec.source_url}`);
  lines.push(`Fetched: ${rec.fetched_at}`);
  if (rec.heading) lines.push(rec.heading);
  lines.push('');
  if (rec.intro.length) {
    lines.push('=== Introduction ===');
    for (const p of rec.intro) lines.push(p.text, '');
  }
  for (const v of rec.verses) {
    const label = v.numbers.length > 1 ? `${v.numbers[0]}-${v.numbers[v.numbers.length - 1]}` : String(v.numbers[0]);
    lines.push(`## Verse ${rec.kanda} ${rec.sarga}.${label}`);
    if (v.sanskrit) { lines.push('### Sanskrit', v.sanskrit, ''); }
    if (v.itrans) { lines.push('### ITRANS', v.itrans, ''); }
    if (v.pratipada) { lines.push('### Word-for-word', v.pratipada, ''); }
    if (v.translation) { lines.push('### Translation', v.translation, ''); }
    if (v.comment) { lines.push('### Comment', v.comment, ''); }
    for (const o of v.other) { lines.push(`### ${o.cls}`, o.text, ''); }
  }
  if (rec.colophon) lines.push('=== Colophon ===', rec.colophon, '');
  if (rec.credits) lines.push('=== Credits ===', rec.credits, '');
  return lines.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}

function build(contents) {
  const items = [];
  const sargas = [];
  const missing = [];
  let textBytes = 0;
  for (const k of KANDAS) {
    const titles = (contents[k.id] && contents[k.id].titles) || {};
    for (let s = 1; s <= k.sargas; s++) {
      const cp = cachePath(k.id, s);
      if (!fs.existsSync(cp)) { missing.push(`${k.id}:${s}`); continue; }
      const rec = JSON.parse(fs.readFileSync(cp, 'utf8'));
      const sargaTitle = titles[s] || null;
      rec.sarga_title = sargaTitle;
      sargas.push(rec);
      const text = renderText(rec, sargaTitle);
      const tid = `valmikiramayan_${k.id}_${s}`;
      const tp = path.join(TEXT_DIR, `${tid}.txt.gz`);
      const gz = zlib.gzipSync(Buffer.from(text, 'utf8'), { level: 6 });
      fs.writeFileSync(tp, gz);
      textBytes += gz.length;
      const item = {
        source: SOURCE,
        source_item_id: `valmikiramayan:${k.id}:${s}`,
        source_url: rec.source_url,
        download_url: rec.source_url,
        text_path: `text/${tid}.txt.gz`,
        title: `Valmiki Ramayana — ${k.name} — Sarga ${s}${sargaTitle ? ': ' + sargaTitle : ''}`,
        title_sa: null,
        author: 'Valmiki (traditional attribution)',
        commentator: null,
        translator: 'Desiraju Hanumanta Rao (word-for-word and English translation)',
        editor: rec.credits && /Kumuda Rao/i.test(rec.credits) ? 'Dr. Kumuda Rao' : null,
        publisher: 'valmikiramayan.net',
        year: null,
        language: 'sa, en',
        script: 'Devanagari',
        pages: null,
        license: 'unknown',
        rights: rec.credits || '© Desiraju Hanumanta Rao; preserved with attribution.',
        metadata: {
          raw: {
            kanda: k.id,
            kanda_name: k.name,
            sarga: s,
            sarga_title: sargaTitle,
            verse_count: rec.verses.length,
            verse_numbers: rec.verse_numbers,
            page_title: rec.page_title,
            colophon: rec.colophon,
            credits: rec.credits,
            source_url: rec.source_url,
            fetched_at: rec.fetched_at,
          },
        },
      };
      items.push(item);
    }
  }
  fs.writeFileSync(ITEMS_PATH, items.map(x => JSON.stringify(x)).join('\n') + (items.length ? '\n' : ''));
  fs.writeFileSync(SARGAS_PATH, sargas.map(x => JSON.stringify(x)).join('\n') + (sargas.length ? '\n' : ''));
  const expected = KANDAS.reduce((a, k) => a + k.sargas, 0);
  const manifest = {
    source: SOURCE,
    generated_at: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
    count: items.length,
    expected,
    missing,
    bytes: {
      items_jsonl: fs.statSync(ITEMS_PATH).size,
      sargas_jsonl: fs.statSync(SARGAS_PATH).size,
      text_gz: textBytes,
    },
    notes: 'Valmiki Ramayana, 6 kandas (Bala, Ayodhya, Aranya, Kishkindha, Sundara, Yuddha), one item per sarga with Sanskrit shloka, ITRANS, word-for-word, English translation and comments from valmikiramayan.net. The site has no Uttara Kanda.',
  };
  fs.writeFileSync(MANIFEST_PATH, JSON.stringify(manifest, null, 1));
  return manifest;
}

async function main() {
  const client = new ChallengeClient({ log });
  const contents = await loadContents(client);
  const pairs = [];
  for (const k of KANDAS) for (let s = 1; s <= k.sargas; s++) pairs.push([k, s]);
  const cached = pairs.filter(([k, s]) => fs.existsSync(cachePath(k.id, s))).length;
  if (STATUS) {
    console.log(JSON.stringify({ expected: pairs.length, cached, missing: pairs.length - cached }));
    return;
  }
  if (BUILD_ONLY) {
    const m = build(contents);
    log(`build: ${m.count} items, missing=${m.missing.length}, bytes=${JSON.stringify(m.bytes)}`);
    return;
  }
  let todo = pairs.filter(([k, s]) => !fs.existsSync(cachePath(k.id, s)));
  if (LIMIT) todo = todo.slice(0, LIMIT);
  log(`start: expected=${pairs.length} cached=${cached} todo=${todo.length} workers=${WORKERS}`);
  const t0 = Date.now();
  let done = 0, errors = 0, idx = 0;
  async function worker() {
    while (idx < todo.length) {
      const [k, s] = todo[idx++];
      try {
        const how = await harvestOne(client, k, s);
        done++;
        if (done % 20 === 0 || done === todo.length) {
          const rate = done / Math.max((Date.now() - t0) / 1000, 0.01);
          log(`progress ${done}/${todo.length} (${how}) ${rate.toFixed(2)} sargas/s errors=${errors}`);
        }
      } catch (e) {
        errors++;
        log(`ERROR ${k.id}:${s}: ${e.message}`);
      }
    }
  }
  await Promise.all(Array.from({ length: Math.max(1, WORKERS) }, () => worker()));
  const m = build(contents);
  log(`done: items=${m.count} missing=${m.missing.length} errors=${errors} elapsed=${((Date.now() - t0) / 1000).toFixed(1)}s`);
  if (m.missing.length) process.exitCode = 1;
}

main().catch(e => { console.error(e); process.exit(1); });
