// HTML helpers and the shared page layout.

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function safeUrl(u) {
  if (!u) return null;
  const s = String(u).trim();
  if (/^https?:\/\//i.test(s)) return s;
  return null;
}

export function unknown(label = "Not recorded in the catalog") {
  return `<span class="unknown" title="${esc(label)}">—</span>`;
}

export function fmt(v) {
  if (v == null) return unknown();
  if (Array.isArray(v)) {
    const parts = v
      .filter((x) => x != null && String(x).trim() !== "")
      .map((x) => esc(String(x)));
    return parts.length ? parts.join(", ") : unknown();
  }
  if (typeof v === "boolean") return v ? "Yes" : "No";
  if (typeof v === "number") return Number.isFinite(v) ? esc(String(v)) : unknown();
  const s = String(v).trim();
  return s ? esc(s) : unknown();
}

export function fmtText(v) {
  if (v == null) return "—";
  if (Array.isArray(v)) {
    const p = v.filter((x) => x != null && String(x).trim() !== "").map(String);
    return p.length ? p.join(", ") : "—";
  }
  const s = String(v).trim();
  return s || "—";
}

export function bytes(n) {
  if (n == null || !Number.isFinite(Number(n))) return unknown();
  const num = Number(n);
  if (num < 1024) return `${esc(String(num))} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let v = num / 1024;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `<span title="${esc(String(num))} bytes">${esc(v.toFixed(v >= 10 ? 1 : 2))} ${units[i]}</span>`;
}

export function badge(text, kind = "neutral", title = null) {
  const t = title ? ` title="${esc(title)}"` : "";
  return `<span class="badge badge-${esc(kind)}"${t}>${esc(text)}</span>`;
}

const QUALITY_KIND = {
  ok: "good",
  broken: "bad",
  truncated: "bad",
  partial: "warn",
  low_ocr: "warn",
  unverified: "neutral",
  unknown: "neutral",
};

export function qualityBadge(q) {
  const key = (q || "unknown").toLowerCase();
  const label = key === "low_ocr" ? "low OCR" : key;
  return badge(label, QUALITY_KIND[key] || "neutral", `Quality flag: ${label}`);
}

export function statusBadge(s) {
  const key = (s || "unknown").toLowerCase();
  const kind = key === "canonical" ? "accent" : key === "provisional" ? "warn" : "neutral";
  return badge(key, kind, `Catalog status: ${key}`);
}

export function confidenceBadge(c) {
  const key = (c || "unknown").toLowerCase();
  const kind = key === "high" ? "good" : key === "medium" ? "warn" : key === "low" ? "bad" : "neutral";
  return badge(`confidence: ${key}`, kind, `Lineage confidence: ${key}`);
}

export function typeBadge(t) {
  const key = (t || "unknown").toLowerCase();
  return badge(key, key === "original" ? "accent" : "neutral", `Edition type: ${key}`);
}

export function extLink(url, text, { cls = "", showArrow = true } = {}) {
  const u = safeUrl(url);
  if (!u) return unknown("No URL recorded");
  const arrow = showArrow ? ` <span class="ext-arrow" aria-hidden="true">↗</span>` : "";
  return `<a href="${esc(u)}"${cls ? ` class="${esc(cls)}"` : ""} target="_blank" rel="noopener noreferrer">${esc(text)}${arrow}</a>`;
}

export function jsonForScript(obj) {
  return JSON.stringify(obj).replace(/</g, "\\u003c").replace(/\u2028/g, "\\u2028").replace(/\u2029/g, "\\u2029");
}

const DEV_DIGITS = "०१२३४५६७८९";

export function devNum(n) {
  return String(n).replace(/[0-9]/g, (d) => DEV_DIGITS[Number(d)]);
}

// Lotus-rosette divider drawn inline (no external images).
export function ornament(extraClass = "") {
  const petals = [];
  const inner = [];
  for (let i = 0; i < 8; i++) {
    petals.push(`<path d="M180 5 C184.5 9 184.5 13.5 180 16 C175.5 13.5 175.5 9 180 5 Z" transform="rotate(${i * 45} 180 16)"/>`);
    inner.push(`<path d="M180 9.5 C182.4 11.2 182.4 13.6 180 16 C177.6 13.6 177.6 11.2 180 9.5 Z" transform="rotate(${i * 45 + 22.5} 180 16)" opacity="0.65"/>`);
  }
  return `<div class="ornament${extraClass ? " " + extraClass : ""}" aria-hidden="true"><svg viewBox="0 0 360 32" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round"><line x1="0" y1="16" x2="140" y2="16"/><path d="M142 16 l4 -3 l4 3 l-4 3 z" fill="currentColor" stroke="none"/><circle cx="158" cy="16" r="1.5" fill="currentColor" stroke="none"/>${petals.join("")}${inner.join("")}<circle cx="180" cy="16" r="2.2" fill="currentColor" stroke="none"/><circle cx="202" cy="16" r="1.5" fill="currentColor" stroke="none"/><path d="M210 16 l4 -3 l4 3 l-4 3 z" fill="currentColor" stroke="none"/><line x1="220" y1="16" x2="360" y2="16"/></svg></div>`;
}

const FAVICON =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%239a3412'/%3E%3Ctext x='32' y='46' font-size='40' text-anchor='middle' fill='%23fff' font-family='serif'%3E%E0%A4%97%3C/text%3E%3C/svg%3E";

const NAV = [
  { id: "browse", label: "Browse", href: "browse.html" },
  { id: "topics", label: "Topics", href: "topics.html" },
  { id: "search", label: "Search", href: "search.html" },
  { id: "lineage", label: "Lineage", href: "lineage.html" },
  { id: "genealogy", label: "Genealogy", href: "genealogy.html" },
  { id: "learn", label: "Learn", href: "learn.html" },
  { id: "about", label: "About", href: "about.html" },
];

export function layout({ title, description = "", rel = "", active = "", body, scripts = [], site, bodyClass = "" }) {
  const fullTitle = title ? `${title} · Granthakosha` : "Granthakosha · ग्रन्थकोश";
  const desc = description || "Granthakosha — a public, deduplicated, structured catalog of Hindu and Vedic texts with lineage, versions, provenance and full-text search.";
  const nav = NAV.map(
    (n) =>
      `<a href="${rel}${n.href}"${active === n.id ? ' aria-current="page" class="active"' : ""}>${esc(n.label)}</a>`
  ).join("");
  const fixtureNotice = site.isFixture
    ? `<div class="fixture-notice" role="status"><div class="wrap"><strong>Sample fixture data.</strong> The live catalog export is not connected yet — records on this site are illustrative placeholders, not verified catalog entries.</div></div>`
    : "";
  const snapshot = site.generatedAt ? ` · snapshot ${esc(site.generatedAt)}` : "";
  const scriptTags = scripts
    .map((s) => (s.inline ? `<script>${s.inline}</script>` : `<script src="${rel}${esc(s.src)}"${s.defer === false ? "" : " defer"}></script>`))
    .join("\n  ");

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${esc(fullTitle)}</title>
  <meta name="description" content="${esc(desc)}">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="${FAVICON}">
  <link rel="stylesheet" href="${rel}assets/style.css">
  <script>try{var t=localStorage.getItem("gk-theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}</script>
</head>
<body${bodyClass ? ` class="${esc(bodyClass)}"` : ""}>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="${rel}index.html" aria-label="Granthakosha home">
        <span class="brand-sa" lang="sa">ग्रन्थकोश</span>
        <span class="brand-en">Granthakosha</span>
      </a>
      <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch between day and night reading">Night</button>
      <nav class="site-nav" aria-label="Primary">${nav}</nav>
    </div>
  </header>
  ${fixtureNotice}
  <main id="main" class="wrap">
${body}
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      ${ornament("ornament--small")}
      <p class="footer-brand"><span lang="sa">॥ ग्रन्थकोश ॥</span> · Granthakosha</p>
      <p>A catalogue of Hindu and Vedic texts: works, editions, persons, lineage, versions and topics.</p>
      <p>Data: ${esc(site.label)}${snapshot} · Fields not recorded in the catalog are shown as <span class="unknown" title="Not recorded in the catalog">—</span>.</p>
      <p><a href="${rel}about.html">About &amp; data</a> · <a href="${rel}learn.html">Learn</a> · <a href="${rel}search.html">Search</a> · <a href="${rel}browse.html">Browse</a> · <a href="${rel}topics.html">Topics</a> · <a href="${rel}lineage.html">Lineage</a> · <a href="${rel}genealogy.html">Genealogy</a></p>
    </div>
  </footer>
  <script src="${rel}assets/app.js" defer></script>
  ${scriptTags}
</body>
</html>
`;
}

export function pageHead({ kicker = "", title, sub = "", sa = "" }) {
  return `<header class="page-head">
    ${kicker ? `<p class="kicker">${kicker}</p>` : ""}
    ${sa ? `<p class="sa-title" lang="sa">${esc(sa)}</p>` : ""}
    <h1>${title}</h1>
    ${sub ? `<p class="lede">${sub}</p>` : ""}
  </header>`;
}

export function emptyState(title, text = "") {
  return `<div class="empty-state"><p class="empty-title">${esc(title)}</p>${text ? `<p class="muted">${text}</p>` : ""}</div>`;
}
