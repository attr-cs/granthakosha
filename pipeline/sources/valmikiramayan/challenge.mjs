// Client for sites behind the JS "One moment, please..." proof-of-work challenge
// (valmikiramayan.net, bhagavad-gita.org). Solves the challenge in a Node vm sandbox,
// keeps the resulting wssplashchk cookie in a shared jar, and retries the request.
import vm from 'node:vm';

export const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

export class CookieJar {
  constructor() { this.cookies = new Map(); }
  addFromHeaders(headers) {
    let sc = headers.getSetCookie ? headers.getSetCookie() : [];
    if (!sc.length) {
      const raw = headers.get('set-cookie');
      if (raw) sc = [raw];
    }
    for (const c of sc) {
      const [pair] = c.split(';');
      const idx = pair.indexOf('=');
      if (idx > 0) this.cookies.set(pair.slice(0, idx).trim(), pair.slice(idx + 1).trim());
    }
  }
  header() {
    return [...this.cookies.entries()].map(([k, v]) => `${k}=${v}`).join('; ');
  }
}

function makeEl(tag) {
  return {
    tagName: String(tag).toUpperCase(), id: '', name: '', value: '', type: '', method: '', action: '',
    style: {}, children: [],
    appendChild(c) { this.children.push(c); return c; },
    addEventListener() {}, removeEventListener() {},
    submit() { if (this._onSubmit) this._onSubmit(this); },
  };
}

export function solveChallenge(html, pageUrl) {
  const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  const script = scripts.find(s => s.includes('wsidchk')) || scripts.sort((a, b) => b.length - a.length)[0];
  if (!script) throw new Error('no challenge script');
  let submitted = null;
  const container = makeEl('div');
  const doc = {
    getElementById() { return container; },
    createElement(tag) {
      const el = makeEl(tag);
      if (tag === 'form') el._onSubmit = (form) => { submitted = form; };
      return el;
    },
    addEventListener(type, fn) { if (type === 'DOMContentLoaded' && typeof fn === 'function') fn(); },
    attachEvent(type, fn) { if (typeof fn === 'function') fn(); },
    body: makeEl('body'),
  };
  function PluginArray() {}
  function MimeTypeArray() {}
  function Plugin() {}
  function MimeType() {}
  const plugins = new PluginArray(); plugins.length = 0;
  const mimeTypes = new MimeTypeArray(); mimeTypes.length = 0;
  const navigator = {
    userAgent: UA, appVersion: UA.replace('Mozilla/', ''), language: 'en-US', languages: ['en-US', 'en'],
    plugins, mimeTypes, webdriver: false, platform: 'Win32',
  };
  const windowObj = {
    navigator, document: doc, location: { href: pageUrl, reload() {}, replace() {} },
    outerWidth: 1920, outerHeight: 1080, innerWidth: 1920, innerHeight: 900,
    addEventListener(type, fn) { if (type === 'DOMContentLoaded' && typeof fn === 'function') fn(); },
    removeEventListener() {}, setTimeout: (fn) => { fn(); return 0; },
    clearTimeout() {}, PluginArray, MimeTypeArray, Plugin, MimeType,
  };
  windowObj.window = windowObj; windowObj.self = windowObj; windowObj.top = windowObj;
  class XMLHttpRequest {
    open(method, url) { this._m = method; this._u = url; }
    setRequestHeader() {}
    send() {}
  }
  const sandbox = {
    window: windowObj, document: doc, navigator, location: windowObj.location,
    PluginArray, MimeTypeArray, Plugin, MimeType, XMLHttpRequest,
    URLSearchParams, setTimeout: (fn) => { fn(); return 0; }, clearTimeout() {},
    console, encodeURIComponent, decodeURIComponent, parseInt, parseFloat, isNaN,
    Object, Array, String, Number, Boolean, RegExp, Error, JSON, Math, Date,
  };
  sandbox.self = sandbox; sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(script, sandbox, { timeout: 5000 });
  if (!submitted) throw new Error('challenge did not submit a form');
  const params = new URLSearchParams();
  for (const c of submitted.children) if (c.name) params.append(c.name, c.value);
  return { action: new URL(submitted.action, pageUrl).toString(), params: params.toString() };
}

export class ChallengeClient {
  constructor({ log = () => {} } = {}) {
    this.jar = new CookieJar();
    this.log = log;
    this.solving = null;
  }

  async _fetch(url, extraHeaders = {}) {
    const headers = {
      'User-Agent': UA,
      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
      'Accept-Language': 'en-US,en;q=0.9',
      ...extraHeaders,
    };
    if (this.jar.header()) headers['Cookie'] = this.jar.header();
    return fetch(url, { headers, redirect: 'manual' });
  }

  async _solve(html, pageUrl) {
    if (this.solving) { await this.solving; return; }
    this.solving = (async () => {
      const ch = solveChallenge(html, pageUrl);
      const chalUrl = ch.action + '?' + ch.params;
      const r2 = await this._fetch(chalUrl, { Referer: pageUrl, Accept: '*/*' });
      await r2.text();
      this.jar.addFromHeaders(r2.headers);
      this.log(`challenge solved: status=${r2.status} cookies=${this.jar.header().slice(0, 60)}`);
    })();
    try { await this.solving; } finally { this.solving = null; }
  }

  async get(url, { retries = 4, timeoutMs = 45000 } = {}) {
    let lastErr = null;
    for (let attempt = 0; attempt <= retries; attempt++) {
      try {
        const ctrl = new AbortController();
        const timer = setTimeout(() => ctrl.abort(), timeoutMs);
        let res;
        try {
          res = await this._fetch(url);
          this.jar.addFromHeaders(res.headers);
          let body = await res.text();
          if (res.status >= 300 && res.status < 400 && res.headers.get('location')) {
            const loc = new URL(res.headers.get('location'), url).toString();
            res = await this._fetch(loc);
            this.jar.addFromHeaders(res.headers);
            body = await res.text();
          }
          if (body.includes('wsidchk') && body.includes('One moment')) {
            await this._solve(body, url);
            continue;
          }
          if (res.status === 200) return { status: 200, body, url };
          if (res.status === 404) return { status: 404, body, url };
          lastErr = new Error(`HTTP ${res.status}`);
        } finally {
          clearTimeout(timer);
        }
      } catch (e) {
        lastErr = e;
      }
      await new Promise(r => setTimeout(r, 1200 * (attempt + 1)));
    }
    throw new Error(`get failed ${url}: ${lastErr}`);
  }
}
