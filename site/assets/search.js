(function () {
  "use strict";

  var INDEX = window.GK_INDEX || { works: [], editions: [], persons: [], categories: {} };
  var CATEGORY_LABELS = INDEX.categories || {};
  var PASSAGES = [];
  var TOPICS_DATA = { topics: [], edges: [], mentions: [], types: {} };
  var dataState = "idle"; // idle | loading | ready
  var dataWaiters = [];
  var passagesFailed = false;
  var topicsFailed = false;

  var form = document.getElementById("search-form");
  var input = document.getElementById("search-q");
  var tabsEl = document.getElementById("search-tabs");
  var catSel = document.getElementById("filter-category");
  var langSel = document.getElementById("filter-lang");
  var clearBtn = document.getElementById("clear-filters");
  var activeWorkEl = document.getElementById("active-work");
  var statusEl = document.getElementById("search-status");
  var resultsEl = document.getElementById("search-results");
  if (!form || !input || !resultsEl) return;

  var state = { q: "", type: "all", category: "", lang: "", work: "" };

  var workById = new Map();
  INDEX.works.forEach(function (w) {
    workById.set(w.id, w);
  });
  var editionById = new Map();
  INDEX.editions.forEach(function (e) {
    editionById.set(e.id, e);
  });

  // Precomputed filter sets
  var workLangs = new Map();
  var personLangs = new Map();
  var personCategories = new Map();
  function addSet(map, key, value) {
    if (!key || !value) return;
    if (!map.has(key)) map.set(key, new Set());
    map.get(key).add(value);
  }
  INDEX.editions.forEach(function (e) {
    if (e.work_id && e.language) addSet(workLangs, e.work_id, e.language);
    if (e.author && e.language) {
      INDEX.persons.forEach(function (p) {
        if (p.name === e.author) addSet(personLangs, p.id, e.language);
      });
    }
  });
  INDEX.works.forEach(function (w) {
    if (w.author_id) addSet(personCategories, w.author_id, w.category);
  });

  function norm(s) {
    return String(s == null ? "" : s)
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function safeHttp(u) {
    if (!u) return null;
    var s = String(u).trim();
    return /^https?:\/\//i.test(s) ? s : null;
  }

  function categoryLabel(id) {
    return CATEGORY_LABELS[id] || "Other / Unclassified";
  }

  function topicTypeLabel(type) {
    return (TOPICS_DATA.types && TOPICS_DATA.types[type]) || "Topic";
  }

  function qualityBadge(q) {
    var key = String(q || "unknown").toLowerCase();
    var kind = { ok: "good", broken: "bad", truncated: "bad", partial: "warn", low_ocr: "warn", unverified: "neutral", unknown: "neutral" }[key] || "neutral";
    var label = key === "low_ocr" ? "low OCR" : key;
    return '<span class="badge badge-' + kind + '">' + escapeHtml(label) + "</span>";
  }

  function parseQuery(q) {
    var terms = [];
    var re = /"([^"]+)"|(\S+)/g;
    var m;
    while ((m = re.exec(q))) {
      var raw = (m[1] || m[2] || "").trim();
      if (!raw) continue;
      var n = norm(raw);
      if (n) terms.push({ raw: raw, norm: n });
    }
    return terms;
  }

  function matches(hay, terms) {
    for (var i = 0; i < terms.length; i++) {
      if (hay.indexOf(terms[i].norm) === -1) return false;
    }
    return true;
  }

  function countOccurrences(hay, needle) {
    if (!needle) return 0;
    var count = 0;
    var pos = 0;
    while (count < 6) {
      var i = hay.indexOf(needle, pos);
      if (i === -1) break;
      count++;
      pos = i + needle.length;
    }
    return count;
  }

  function highlight(text, terms) {
    var rawText = String(text == null ? "" : text);
    if (!terms || !terms.length) return escapeHtml(rawText);
    var raws = [];
    for (var i = 0; i < terms.length; i++) {
      var r = terms[i].raw;
      if (r && r.length >= 2) raws.push(r);
    }
    if (!raws.length) return escapeHtml(rawText);
    raws.sort(function (a, b) {
      return b.length - a.length;
    });
    var pattern = raws
      .map(function (r) {
        return r.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      })
      .join("|");
    try {
      var re = new RegExp("(" + pattern + ")", "gi");
      var out = "";
      var last = 0;
      var m;
      while ((m = re.exec(rawText))) {
        if (m.index === re.lastIndex) re.lastIndex++;
        out += escapeHtml(rawText.slice(last, m.index)) + "<mark>" + escapeHtml(m[0]) + "</mark>";
        last = m.index + m[0].length;
      }
      out += escapeHtml(rawText.slice(last));
      return out;
    } catch (e) {
      return escapeHtml(rawText);
    }
  }

  function makeSnippet(text, terms, maxLen) {
    var s = String(text == null ? "" : text);
    if (!s) return "";
    if (s.length <= maxLen) return highlight(s, terms);
    var lower = s.toLowerCase();
    var idx = -1;
    for (var i = 0; i < terms.length; i++) {
      var raw = terms[i].raw.toLowerCase();
      if (!raw) continue;
      var p = lower.indexOf(raw);
      if (p !== -1 && (idx === -1 || p < idx)) idx = p;
    }
    if (idx === -1) {
      var n = norm(s);
      var nIdx = -1;
      for (var j = 0; j < terms.length; j++) {
        var p2 = n.indexOf(terms[j].norm);
        if (p2 !== -1 && (nIdx === -1 || p2 < nIdx)) nIdx = p2;
      }
      if (nIdx !== -1) idx = Math.floor((nIdx / Math.max(1, n.length)) * s.length);
    }
    if (idx === -1) idx = 0;
    var start = Math.max(0, idx - Math.floor(maxLen * 0.3));
    var end = Math.min(s.length, start + maxLen);
    if (start > 0) {
      var sp = s.indexOf(" ", start);
      if (sp !== -1 && sp < idx) start = sp + 1;
    }
    if (end < s.length) {
      var sp2 = s.lastIndexOf(" ", end);
      if (sp2 > idx) end = sp2;
    }
    return (start > 0 ? "…" : "") + highlight(s.slice(start, end), terms) + (end < s.length ? "…" : "");
  }

  // Lazily computed normalized haystacks
  var workHay = null;
  var editionHay = null;
  var personHay = null;
  var passageHay = null;
  var passageMeta = null;
  var topicHay = null;
  var topicNameHay = null;
  var topicById = new Map();
  var topicWorkMentions = new Map();
  var topicEditionMentions = new Map();
  var topicPassageMentions = new Map();
  var topicCategories = new Map();
  var topicLangs = new Map();

  function ensureWorkHay() {
    if (!workHay) {
      workHay = INDEX.works.map(function (w) {
        return norm(
          [w.title_sa, w.title_translit, w.title_en, (w.aliases || []).join(" "), w.description, categoryLabel(w.category), w.subcategory, w.author, w.status]
            .filter(Boolean)
            .join(" \n ")
        );
      });
    }
    return workHay;
  }
  function ensureEditionHay() {
    if (!editionHay) {
      editionHay = INDEX.editions.map(function (e) {
        return norm([e.title, e.author, e.editor, e.publisher, e.year, e.language, e.script, e.source, e.type, e.quality, e.work_title, e.id].filter(Boolean).join(" \n "));
      });
    }
    return editionHay;
  }
  function ensurePersonHay() {
    if (!personHay) {
      personHay = INDEX.persons.map(function (p) {
        return norm([p.name, (p.aliases || []).join(" "), (p.roles || []).join(" "), p.dates, p.tradition, p.bio, p.id].filter(Boolean).join(" \n "));
      });
    }
    return personHay;
  }
  function ensurePassageHay() {
    if (!passageHay) {
      passageHay = new Array(PASSAGES.length);
      passageMeta = new Array(PASSAGES.length);
      for (var i = 0; i < PASSAGES.length; i++) {
        var p = PASSAGES[i];
        var w = p.work_id ? workById.get(p.work_id) : null;
        var ed = p.edition_id ? editionById.get(p.edition_id) : null;
        var wt = w ? norm(w.title_translit || w.title_en || w.title_sa || w.id) : "";
        var et = ed ? norm(ed.title || ed.id) : "";
        passageMeta[i] = { wt: wt, et: et };
        passageHay[i] = norm([p.text, p.translation, p.location, wt, et].filter(Boolean).join(" \n "));
      }
    }
    return passageHay;
  }

  function bump(map, tid, key, count) {
    if (!tid || !key) return;
    if (!map.has(tid)) map.set(tid, new Map());
    var inner = map.get(tid);
    inner.set(key, Math.max(inner.get(key) || 0, count || 1));
  }

  function ensureTopicIndexes() {
    if (topicHay) return;
    topicById = new Map();
    topicWorkMentions = new Map();
    topicEditionMentions = new Map();
    topicPassageMentions = new Map();
    topicCategories = new Map();
    topicLangs = new Map();
    var T = TOPICS_DATA || { topics: [], mentions: [] };
    (T.topics || []).forEach(function (t) {
      topicById.set(t.id, t);
    });
    function loadCounts(map, obj) {
      if (!obj) return;
      Object.keys(obj).forEach(function (tid) {
        var inner = obj[tid];
        if (!inner) return;
        Object.keys(inner).forEach(function (key) {
          bump(map, tid, key, inner[key]);
        });
      });
    }
    if (T.workCounts || T.editionCounts || T.passageCounts) {
      loadCounts(topicWorkMentions, T.workCounts);
      loadCounts(topicEditionMentions, T.editionCounts);
      loadCounts(topicPassageMentions, T.passageCounts);
    } else {
      (T.mentions || []).forEach(function (m) {
        bump(topicWorkMentions, m.topic_id, m.work_id, m.count);
        bump(topicEditionMentions, m.topic_id, m.edition_id, m.count);
        bump(topicPassageMentions, m.topic_id, m.passage_id, m.count);
      });
    }
    topicWorkMentions.forEach(function (inner, tid) {
      inner.forEach(function (_count, wid) {
        var w = workById.get(wid);
        if (w) addSet(topicCategories, tid, w.category);
      });
    });
    topicEditionMentions.forEach(function (inner, tid) {
      inner.forEach(function (_count, eid) {
        var e = editionById.get(eid);
        if (e && e.language) addSet(topicLangs, tid, e.language);
      });
    });
    topicHay = (T.topics || []).map(function (t) {
      return norm([t.name, t.name_sa, (t.aliases || []).join(" "), t.type, t.description].filter(Boolean).join(" \n "));
    });
    topicNameHay = (T.topics || []).map(function (t) {
      return norm([t.name, t.name_sa, (t.aliases || []).join(" ")].filter(Boolean).join(" \n "));
    });
  }

  function scoreWork(w, terms) {
    if (!terms.length) return 1;
    var score = 0;
    var titles = [w.title_translit, w.title_en, w.title_sa].filter(Boolean).map(norm);
    var aliases = (w.aliases || []).map(norm);
    var desc = norm(w.description || "");
    var author = norm(w.author || "");
    var cat = norm(categoryLabel(w.category));
    terms.forEach(function (t) {
      var n = t.norm;
      if (titles.some(function (x) { return x === n; })) score += 120;
      else if (titles.some(function (x) { return x.indexOf(n) === 0; })) score += 80;
      else if (titles.some(function (x) { return x.indexOf(n) !== -1; })) score += 50;
      if (aliases.some(function (x) { return x.indexOf(n) !== -1; })) score += 40;
      if (author.indexOf(n) !== -1) score += 25;
      if (desc.indexOf(n) !== -1) score += 15;
      if (cat.indexOf(n) !== -1) score += 10;
    });
    return score || 1;
  }

  function scoreEdition(e, terms) {
    if (!terms.length) return 1;
    var score = 0;
    var title = norm(e.title || "");
    var work = norm(e.work_title || "");
    var people = norm([e.author, e.editor].filter(Boolean).join(" "));
    var pub = norm([e.publisher, e.year, e.language, e.source].filter(Boolean).join(" "));
    terms.forEach(function (t) {
      var n = t.norm;
      if (title === n) score += 100;
      else if (title.indexOf(n) === 0) score += 60;
      else if (title.indexOf(n) !== -1) score += 40;
      if (work.indexOf(n) !== -1) score += 20;
      if (people.indexOf(n) !== -1) score += 25;
      if (pub.indexOf(n) !== -1) score += 12;
    });
    return score || 1;
  }

  function scorePerson(p, terms) {
    if (!terms.length) return 1;
    var score = 0;
    var name = norm(p.name || "");
    var aliases = norm((p.aliases || []).join(" "));
    var bio = norm([p.bio, p.tradition, p.dates, (p.roles || []).join(" ")].filter(Boolean).join(" "));
    terms.forEach(function (t) {
      var n = t.norm;
      if (name === n) score += 100;
      else if (name.indexOf(n) === 0) score += 60;
      else if (name.indexOf(n) !== -1) score += 40;
      if (aliases.indexOf(n) !== -1) score += 30;
      if (bio.indexOf(n) !== -1) score += 10;
    });
    return score || 1;
  }

  function scorePassage(p, terms, meta) {
    var text = norm(p.text || "");
    var trans = norm(p.translation || "");
    var loc = norm(p.location || "");
    var score = 0;
    terms.forEach(function (t) {
      var n = t.norm;
      var c = countOccurrences(text, n) + countOccurrences(trans, n);
      score += Math.min(c, 5) * 6;
      if (loc === n) score += 40;
      else if (loc.indexOf(n) !== -1) score += 20;
      if (meta.wt.indexOf(n) !== -1) score += 8;
      if (meta.et.indexOf(n) !== -1) score += 4;
    });
    return score;
  }

  function scoreTopic(t, terms) {
    if (!terms.length) return 1;
    var score = 0;
    var names = [t.name, t.name_sa].filter(Boolean).map(norm);
    var aliases = (t.aliases || []).map(norm);
    var desc = norm(t.description || "");
    var typeLabel = norm(topicTypeLabel(t.type));
    terms.forEach(function (term) {
      var n = term.norm;
      if (names.some(function (x) { return x === n; })) score += 220;
      else if (names.some(function (x) { return x.indexOf(n) === 0; })) score += 140;
      else if (names.some(function (x) { return x.indexOf(n) !== -1; })) score += 90;
      if (aliases.some(function (x) { return x === n; })) score += 200;
      else if (aliases.some(function (x) { return x.indexOf(n) !== -1; })) score += 80;
      if (desc.indexOf(n) !== -1) score += 15;
      if (typeLabel.indexOf(n) !== -1) score += 10;
    });
    return score || 1;
  }

  function byScore(a, b) {
    return b.score - a.score || a.idx - b.idx;
  }

  function topicHitBadge(r) {
    if (!r.topicHit || !r.topicHit.length) return "";
    var label = r.topicHit.slice(0, 2).join(", ") + (r.topicHit.length > 2 ? " +" + (r.topicHit.length - 2) : "");
    return '<span class="badge badge-accent" title="Matched through the topic layer">topic: ' + escapeHtml(label) + (r.topicCount ? " × " + r.topicCount : "") + "</span>";
  }

  function renderTopic(r, terms) {
    var t = r.item;
    var meta = ['<span class="badge badge-neutral">' + escapeHtml(topicTypeLabel(t.type)) + "</span>"];
    if (t.status && t.status !== "canonical") meta.push('<span class="badge badge-warn">' + escapeHtml(t.status) + "</span>");
    meta.push("<span>" + t.mention_total + " mention" + (t.mention_total === 1 ? "" : "s") + "</span>");
    meta.push("<span>" + t.work_total + " work" + (t.work_total === 1 ? "" : "s") + "</span>");
    if (t.passage_total) meta.push("<span>" + t.passage_total + " passage" + (t.passage_total === 1 ? "" : "s") + "</span>");
    return (
      '<article class="result-card result-topic">' +
      '<p class="result-title"><a href="' + t.url + '">' + (t.name_sa ? '<span lang="sa">' + escapeHtml(t.name_sa) + "</span> · " : "") + highlight(t.name, terms) + "</a></p>" +
      '<div class="result-meta">' + meta.join("") + "</div>" +
      (t.description ? '<p class="result-snippet">' + makeSnippet(t.description, terms, 240) + "</p>" : "") +
      '<div class="result-links"><a href="' + t.url + '">Open topic →</a><a href="search.html?q=' + encodeURIComponent(t.name) + '&type=passages">Passages →</a></div>' +
      "</article>"
    );
  }

  function renderWork(r, terms) {
    var w = r.item;
    var title = w.title_translit || w.title_en || w.title_sa || w.id;
    var sa = w.title_sa ? '<span lang="sa">' + escapeHtml(w.title_sa) + "</span> · " : "";
    var meta = ['<span class="badge badge-neutral">' + escapeHtml(categoryLabel(w.category)) + "</span>"];
    if (w.author) meta.push("<span>" + escapeHtml(w.author) + "</span>");
    if (w.status && w.status !== "canonical") meta.push('<span class="badge badge-warn">' + escapeHtml(w.status) + "</span>");
    meta.push(topicHitBadge(r));
    return (
      '<article class="result-card">' +
      '<p class="result-title"><a href="' + w.url + '">' + sa + highlight(title, terms) + "</a></p>" +
      '<div class="result-meta">' + meta.join("") + "</div>" +
      (w.description ? '<p class="result-snippet">' + makeSnippet(w.description, terms, 220) + "</p>" : "") +
      '<div class="result-links"><a href="' + w.url + '">Open work →</a><a href="search.html?work=' + encodeURIComponent(w.id) + '">Search inside →</a></div>' +
      "</article>"
    );
  }

  function renderEdition(r, terms) {
    var e = r.item;
    var meta = ['<span class="badge badge-neutral">' + escapeHtml(e.type || "unknown") + "</span>"];
    if (e.work_title) {
      var w = e.work_id ? workById.get(e.work_id) : null;
      meta.push(w ? '<a href="' + w.url + '">' + escapeHtml(e.work_title) + "</a>" : "<span>" + escapeHtml(e.work_title) + "</span>");
    }
    if (e.author) meta.push("<span>" + escapeHtml(e.author) + "</span>");
    if (e.editor) meta.push("<span>ed. " + escapeHtml(e.editor) + "</span>");
    if (e.publisher) meta.push("<span>" + escapeHtml(e.publisher) + "</span>");
    if (e.year) meta.push("<span>" + escapeHtml(e.year) + "</span>");
    if (e.language) meta.push("<span>" + escapeHtml(e.language) + "</span>");
    meta.push(qualityBadge(e.quality));
    meta.push(topicHitBadge(r));
    var links = ['<a href="' + e.url + '">Edition details →</a>'];
    var readUrl = safeHttp(e.text_url) || safeHttp(e.source_url);
    if (readUrl) links.push('<a href="' + escapeHtml(readUrl) + '" target="_blank" rel="noopener noreferrer">Read ↗</a>');
    if (safeHttp(e.download_url)) links.push('<a href="' + escapeHtml(e.download_url) + '" target="_blank" rel="noopener noreferrer">Download ↗</a>');
    return (
      '<article class="result-card">' +
      '<p class="result-title"><a href="' + e.url + '">' + highlight(e.title || e.id, terms) + "</a></p>" +
      '<div class="result-meta">' + meta.join("") + "</div>" +
      '<div class="result-links">' + links.join("") + "</div>" +
      "</article>"
    );
  }

  function renderPassage(r, terms) {
    var p = r.item;
    var w = p.work_id ? workById.get(p.work_id) : null;
    var ed = p.edition_id ? editionById.get(p.edition_id) : null;
    var meta = [];
    if (w) meta.push('<a href="' + w.url + '">' + escapeHtml(w.title_translit || w.title_en || w.title_sa || w.id) + "</a>");
    if (ed) meta.push('<a href="' + ed.url + '">' + escapeHtml(ed.title || ed.id) + "</a>");
    if (p.location) meta.push('<span class="loc">' + escapeHtml(p.location) + "</span>");
    meta.push(topicHitBadge(r));
    var links = [];
    if (safeHttp(p.source_url)) links.push('<a href="' + escapeHtml(p.source_url) + '" target="_blank" rel="noopener noreferrer">Open source page ↗</a>');
    else links.push('<span class="muted">No deep link recorded</span>');
    if (ed) links.push('<a href="' + ed.url + '">Edition details →</a>');
    if (w) links.push('<a href="' + w.url + '">Work page →</a>');
    return (
      '<article class="result-card">' +
      '<div class="result-meta">' + meta.join("") + "</div>" +
      (p.text ? '<p class="result-snippet sa" lang="' + escapeHtml(p.lang || "sa") + '">' + makeSnippet(p.text, terms, 260) + "</p>" : "") +
      (p.translation ? '<p class="result-snippet">' + makeSnippet(p.translation, terms, 260) + "</p>" : "") +
      '<div class="result-links">' + links.join("") + "</div>" +
      "</article>"
    );
  }

  function renderPerson(r, terms) {
    var p = r.item;
    var meta = [];
    (p.roles || []).forEach(function (role) {
      meta.push('<span class="badge badge-accent">' + escapeHtml(role) + "</span>");
    });
    if (p.dates) meta.push("<span>" + escapeHtml(p.dates) + "</span>");
    if (p.tradition) meta.push("<span>" + escapeHtml(p.tradition) + "</span>");
    return (
      '<article class="result-card">' +
      '<p class="result-title"><a href="' + p.url + '">' + highlight(p.name, terms) + "</a></p>" +
      '<div class="result-meta">' + meta.join("") + "</div>" +
      (p.bio ? '<p class="result-snippet">' + makeSnippet(p.bio, terms, 220) + "</p>" : "") +
      '<div class="result-links"><a href="' + p.url + '">Open person →</a></div>' +
      "</article>"
    );
  }

  function renderGroup(title, results, limit, renderItem, terms) {
    if (!results.length) return "";
    var total = results.length;
    var html = '<section class="result-group"><h2>' + escapeHtml(title) + ' <span class="count">' + total + "</span></h2>";
    html += results
      .slice(0, limit)
      .map(function (r) {
        return renderItem(r, terms);
      })
      .join("");
    if (total > limit) {
      html += '<p class="result-more">Showing ' + limit + " of " + total + " matches. Narrow the query or use filters to see fewer.</p>";
    }
    html += "</section>";
    return html;
  }

  function renderSuggestions() {
    var picks = INDEX.works.slice(0, 8);
    var html = '<section class="result-group"><h2>Start somewhere</h2><div class="work-grid">';
    picks.forEach(function (w) {
      html +=
        '<article class="work-card"><div class="work-card-top">' +
        (w.title_sa ? '<p class="sa-card" lang="sa">' + escapeHtml(w.title_sa) + "</p>" : "") +
        '<h3><a href="' + w.url + '">' + escapeHtml(w.title_translit || w.title_en || w.title_sa || w.id) + "</a></h3>" +
        "</div>" +
        '<div class="work-card-meta"><span class="badge badge-neutral">' + escapeHtml(categoryLabel(w.category)) + "</span></div>" +
        "</article>";
    });
    html += "</div></section>";
    return html;
  }

  function loadScript(src, onDone) {
    var s = document.createElement("script");
    s.src = src;
    s.async = true;
    var done = false;
    function finish() {
      if (done) return;
      done = true;
      onDone();
    }
    s.onload = finish;
    s.onerror = finish;
    document.head.appendChild(s);
  }

  function loadSearchData() {
    if (dataState === "loading" || dataState === "ready") return;
    dataState = "loading";
    var remaining = 2;
    function oneDone() {
      remaining--;
      if (remaining > 0) return;
      TOPICS_DATA =
        window.GK_TOPICS && Array.isArray(window.GK_TOPICS.topics)
          ? window.GK_TOPICS
          : { topics: [], edges: [], mentions: [], types: {} };
      PASSAGES = Array.isArray(window.GK_PASSAGES) ? window.GK_PASSAGES : [];
      dataState = "ready";
      var waiters = dataWaiters.splice(0);
      waiters.forEach(function (fn) {
        fn();
      });
    }
    loadScript("data/topics.js", function () {
      if (!window.GK_TOPICS || !Array.isArray(window.GK_TOPICS.topics)) topicsFailed = true;
      oneDone();
    });
    loadScript("data/passages.js", function () {
      if (!Array.isArray(window.GK_PASSAGES)) passagesFailed = true;
      oneDone();
    });
  }

  function runSearch() {
    var terms = parseQuery(state.q);
    var q = state.q.trim();
    var hasFilters = !!(state.category || state.lang || state.work);
    if (!q && !hasFilters) {
      if (state.type === "topics") {
        if (dataState !== "ready") {
          statusEl.textContent = "Loading topics…";
          if (dataState === "idle") loadSearchData();
          if (dataWaiters.indexOf(runSearch) === -1) dataWaiters.push(runSearch);
          return;
        }
        ensureTopicIndexes();
        var allTopics = (TOPICS_DATA.topics || [])
          .map(function (t, i) {
            return { item: t, score: t.mention_total || 0, idx: i };
          })
          .sort(byScore);
        statusEl.textContent = allTopics.length + " topic" + (allTopics.length === 1 ? "" : "s") + " in the catalog.";
        resultsEl.innerHTML = renderGroup("Topics", allTopics, 100, renderTopic, []);
        return;
      }
      statusEl.textContent = "Type a word or phrase to search topics, titles, authors and full text — or pick a category, language or work filter.";
      resultsEl.innerHTML = renderSuggestions();
      return;
    }

    if (dataState !== "ready") {
      statusEl.textContent = "Loading search index…";
      if (dataState === "idle") loadSearchData();
      if (dataWaiters.indexOf(runSearch) === -1) dataWaiters.push(runSearch);
      return;
    }

    ensureTopicIndexes();
    var T = TOPICS_DATA || { topics: [], mentions: [] };
    var topicResults = [];
    var strongTopics = [];

    if (terms.length) {
      for (var ti = 0; ti < T.topics.length; ti++) {
        var t = T.topics[ti];
        if (matches(topicNameHay[ti], terms)) strongTopics.push(t);
        if (!matches(topicHay[ti], terms)) continue;
        if (state.work && !(topicWorkMentions.get(t.id) && topicWorkMentions.get(t.id).has(state.work))) continue;
        if (state.category && !(topicCategories.get(t.id) && topicCategories.get(t.id).has(state.category))) continue;
        if (state.lang && !(topicLangs.get(t.id) && topicLangs.get(t.id).has(state.lang))) continue;
        topicResults.push({ item: t, score: scoreTopic(t, terms), idx: ti });
      }
      topicResults.sort(byScore);
    } else if (state.type === "all" || state.type === "topics") {
      for (var tj = 0; tj < T.topics.length; tj++) {
        var t2 = T.topics[tj];
        if (state.work && !(topicWorkMentions.get(t2.id) && topicWorkMentions.get(t2.id).has(state.work))) continue;
        if (state.category && !(topicCategories.get(t2.id) && topicCategories.get(t2.id).has(state.category))) continue;
        if (state.lang && !(topicLangs.get(t2.id) && topicLangs.get(t2.id).has(state.lang))) continue;
        topicResults.push({ item: t2, score: 1, idx: tj });
      }
    }

    // Topic mention boosts for works / editions / passages
    var workBoost = new Map();
    var editionBoost = new Map();
    var passageBoost = new Map();
    function addBoost(map, key, count, topicName) {
      if (!key) return;
      var entry = map.get(key);
      if (!entry) {
        entry = { count: 0, topics: [] };
        map.set(key, entry);
      }
      entry.count += count || 1;
      if (entry.topics.indexOf(topicName) === -1) entry.topics.push(topicName);
    }
    strongTopics.forEach(function (t) {
      var wm = topicWorkMentions.get(t.id);
      if (wm) wm.forEach(function (count, wid) { addBoost(workBoost, wid, count, t.name); });
      var em = topicEditionMentions.get(t.id);
      if (em) em.forEach(function (count, eid) { addBoost(editionBoost, eid, count, t.name); });
      var pm = topicPassageMentions.get(t.id);
      if (pm) pm.forEach(function (count, pid) { addBoost(passageBoost, pid, count, t.name); });
    });

    var workResults = [];
    var editionResults = [];
    var personResults = [];
    var passageResults = [];

    if (state.type === "all" || state.type === "works") {
      var wh = ensureWorkHay();
      for (var i = 0; i < INDEX.works.length; i++) {
        var w = INDEX.works[i];
        if (state.category && w.category !== state.category) continue;
        if (state.lang && !(workLangs.get(w.id) && workLangs.get(w.id).has(state.lang))) continue;
        if (state.work && w.id !== state.work) continue;
        var directW = terms.length ? matches(wh[i], terms) : true;
        var boostW = workBoost.get(w.id);
        if (terms.length && !directW && !boostW) continue;
        var scoreW = (terms.length ? scoreWork(w, terms) : 1) + (boostW ? Math.min(boostW.count, 20) * 4 + 10 : 0);
        workResults.push({
          item: w,
          score: scoreW,
          idx: i,
          topicHit: boostW ? boostW.topics : null,
          topicCount: boostW ? boostW.count : 0,
        });
      }
      workResults.sort(byScore);
    }

    if (state.type === "all" || state.type === "editions") {
      var eh = ensureEditionHay();
      for (var j = 0; j < INDEX.editions.length; j++) {
        var e = INDEX.editions[j];
        if (state.category) {
          var ew = e.work_id ? workById.get(e.work_id) : null;
          if (!ew || ew.category !== state.category) continue;
        }
        if (state.lang && e.language !== state.lang) continue;
        if (state.work && e.work_id !== state.work) continue;
        var directE = terms.length ? matches(eh[j], terms) : true;
        var boostE = editionBoost.get(e.id);
        if (terms.length && !directE && !boostE) continue;
        var scoreE = (terms.length ? scoreEdition(e, terms) : 1) + (boostE ? Math.min(boostE.count, 20) * 4 + 10 : 0);
        editionResults.push({
          item: e,
          score: scoreE,
          idx: j,
          topicHit: boostE ? boostE.topics : null,
          topicCount: boostE ? boostE.count : 0,
        });
      }
      editionResults.sort(byScore);
    }

    if (state.type === "all" || state.type === "persons") {
      var ph = ensurePersonHay();
      for (var k = 0; k < INDEX.persons.length; k++) {
        var p = INDEX.persons[k];
        if (state.category && !(personCategories.get(p.id) && personCategories.get(p.id).has(state.category))) continue;
        if (state.lang && !(personLangs.get(p.id) && personLangs.get(p.id).has(state.lang))) continue;
        if (state.work) {
          var fw = workById.get(state.work);
          if (!fw || fw.author_id !== p.id) continue;
        }
        if (terms.length && !matches(ph[k], terms)) continue;
        personResults.push({ item: p, score: scorePerson(p, terms), idx: k });
      }
      personResults.sort(byScore);
    }

    var wantPassages = (state.type === "all" || state.type === "passages") && terms.length > 0;
    if (wantPassages) {
      var pah = ensurePassageHay();
      for (var m = 0; m < PASSAGES.length; m++) {
        var ps = PASSAGES[m];
        if (state.work && ps.work_id !== state.work) continue;
        if (state.category) {
          var pw = ps.work_id ? workById.get(ps.work_id) : null;
          if (!pw || pw.category !== state.category) continue;
        }
        if (state.lang && ps.lang !== state.lang && ps.translation_lang !== state.lang) continue;
        var directP = matches(pah[m], terms);
        var boostP = passageBoost.get(ps.id);
        if (!directP && !boostP) continue;
        var scoreP = (directP ? scorePassage(ps, terms, passageMeta[m]) : 0) + (boostP ? Math.min(boostP.count, 10) * 6 + 10 : 0);
        passageResults.push({
          item: ps,
          score: scoreP,
          idx: m,
          topicHit: boostP ? boostP.topics : null,
          topicCount: boostP ? boostP.count : 0,
        });
      }
      passageResults.sort(byScore);
    }

    var total = topicResults.length + workResults.length + editionResults.length + personResults.length + passageResults.length;
    var parts = [];
    if (q) parts.push('"' + q + '"');
    if (state.work) {
      var aw = workById.get(state.work);
      parts.push("in " + (aw ? aw.title_translit || aw.title_en || aw.title_sa || aw.id : state.work));
    }
    if (state.category) parts.push("category: " + categoryLabel(state.category));
    if (state.lang) parts.push("language: " + state.lang);

    if (total === 0) {
      statusEl.textContent = "No matches for " + parts.join(" · ") + ".";
      resultsEl.innerHTML =
        '<div class="empty-state"><p class="empty-title">No matches</p><p class="muted">Try fewer or shorter terms, check the spelling, or clear a filter. Diacritics are ignored, so <em>ramayana</em> matches <em>Rāmāyaṇa</em>.</p></div>';
      return;
    }

    var counts = [];
    if (topicResults.length) counts.push(topicResults.length + " topic" + (topicResults.length === 1 ? "" : "s"));
    if (workResults.length) counts.push(workResults.length + " work" + (workResults.length === 1 ? "" : "s"));
    if (editionResults.length) counts.push(editionResults.length + " edition" + (editionResults.length === 1 ? "" : "s"));
    if (passageResults.length) counts.push(passageResults.length + " passage" + (passageResults.length === 1 ? "" : "s"));
    if (personResults.length) counts.push(personResults.length + " person" + (personResults.length === 1 ? "" : "s"));
    var statusText = total.toLocaleString("en-US") + " match" + (total === 1 ? "" : "es") + " for " + parts.join(" · ") + " — " + counts.join(", ");
    if (passagesFailed && wantPassages) statusText += " · full-text index could not be loaded";
    if (topicsFailed) statusText += " · topic index could not be loaded";
    statusEl.textContent = statusText;

    var html = "";
    if (state.type === "all" || state.type === "topics") html += renderGroup("Topics", topicResults, 20, renderTopic, terms);
    if (state.type === "all" || state.type === "works") html += renderGroup("Works", workResults, 30, renderWork, terms);
    if (state.type === "all" || state.type === "editions") html += renderGroup("Editions", editionResults, 30, renderEdition, terms);
    if (state.type === "all" || state.type === "passages") {
      if (terms.length === 0) {
        html += '<section class="result-group"><h2>Passages</h2><p class="result-more">Type a word or phrase to search inside the full text of passages.</p></section>';
      } else {
        html += renderGroup("Passages", passageResults, 60, renderPassage, terms);
      }
    }
    if (state.type === "all" || state.type === "persons") html += renderGroup("Persons", personResults, 20, renderPerson, terms);
    resultsEl.innerHTML = html;
  }

  function syncControls() {
    input.value = state.q;
    if (catSel) catSel.value = state.category;
    if (langSel) langSel.value = state.lang;
    if (tabsEl) {
      Array.prototype.forEach.call(tabsEl.querySelectorAll("button[data-type]"), function (b) {
        b.setAttribute("aria-selected", b.dataset.type === state.type ? "true" : "false");
      });
    }
    if (activeWorkEl) {
      if (state.work) {
        var w = workById.get(state.work);
        var label = w ? w.title_translit || w.title_en || w.title_sa || w.id : state.work;
        activeWorkEl.hidden = false;
        activeWorkEl.innerHTML = '<span>Searching inside: <strong>' + escapeHtml(label) + '</strong></span><button type="button" id="remove-work">Remove</button>';
        var rm = document.getElementById("remove-work");
        if (rm) {
          rm.addEventListener("click", function () {
            state.work = "";
            writeUrl();
            syncControls();
            runSearch();
          });
        }
      } else {
        activeWorkEl.hidden = true;
        activeWorkEl.innerHTML = "";
      }
    }
    if (clearBtn) clearBtn.hidden = !(state.category || state.lang || state.work);
  }

  function readUrl() {
    var params = new URLSearchParams(location.search);
    state.q = params.get("q") || "";
    var t = params.get("type") || "all";
    state.type = ["all", "topics", "works", "editions", "passages", "persons"].indexOf(t) !== -1 ? t : "all";
    state.category = params.get("category") || "";
    state.lang = params.get("lang") || "";
    state.work = params.get("work") || "";
  }

  function writeUrl() {
    var params = new URLSearchParams();
    if (state.q) params.set("q", state.q);
    if (state.type !== "all") params.set("type", state.type);
    if (state.category) params.set("category", state.category);
    if (state.lang) params.set("lang", state.lang);
    if (state.work) params.set("work", state.work);
    var qs = params.toString();
    try {
      history.replaceState(null, "", "search.html" + (qs ? "?" + qs : ""));
    } catch (e) {}
  }

  var debounceTimer = null;
  input.addEventListener("input", function () {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () {
      state.q = input.value;
      writeUrl();
      runSearch();
    }, 160);
  });

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    state.q = input.value;
    writeUrl();
    runSearch();
  });

  if (tabsEl) {
    tabsEl.addEventListener("click", function (ev) {
      var btn = ev.target.closest ? ev.target.closest("button[data-type]") : null;
      if (!btn) return;
      state.type = btn.dataset.type;
      writeUrl();
      syncControls();
      runSearch();
    });
  }

  if (catSel) {
    catSel.addEventListener("change", function () {
      state.category = catSel.value;
      writeUrl();
      syncControls();
      runSearch();
    });
  }
  if (langSel) {
    langSel.addEventListener("change", function () {
      state.lang = langSel.value;
      writeUrl();
      syncControls();
      runSearch();
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      state.category = "";
      state.lang = "";
      state.work = "";
      writeUrl();
      syncControls();
      runSearch();
    });
  }

  window.addEventListener("popstate", function () {
    readUrl();
    syncControls();
    runSearch();
  });

  readUrl();
  syncControls();
  runSearch();
})();
