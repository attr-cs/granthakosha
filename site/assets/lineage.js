(function () {
  "use strict";

  var DATA = window.GK_LINEAGE;
  var svg = document.getElementById("lineage-graph");
  var panel = document.getElementById("lineage-panel");
  if (!DATA || !svg || !panel) return;
  var allNodes = Array.isArray(DATA.nodes) ? DATA.nodes : [];
  var allEdges = Array.isArray(DATA.edges) ? DATA.edges : [];
  if (!allNodes.length || !allEdges.length) return;

  var searchInput = document.getElementById("lineage-search");
  var relSel = document.getElementById("lineage-relation");
  var typeSel = document.getElementById("lineage-type");
  var resetBtn = document.getElementById("lineage-reset");
  var extractedBox = document.getElementById("lineage-extracted");
  var edgeSearch = document.getElementById("edge-search");
  var edgeRelSel = document.getElementById("edge-relation");
  var edgeListEl = document.getElementById("edge-list");
  var edgeCountEl = document.getElementById("edge-count");
  var edgeMoreBtn = document.getElementById("edge-more");
  var graphNote = document.getElementById("lineage-graph-note");
  var staticList = document.getElementById("lineage-static-list");
  if (staticList) staticList.hidden = true;

  var REL_LABELS = {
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
  function relLabel(r) {
    return REL_LABELS[r] || String(r || "related").replace(/_/g, " ");
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function norm(s) {
    return String(s == null ? "" : s)
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }
  function safeHttp(u) {
    if (!u) return null;
    var s = String(u).trim();
    return /^https?:\/\//i.test(s) ? s : null;
  }

  var NS = "http://www.w3.org/2000/svg";
  function svgEl(name, attrs) {
    var el = document.createElementNS(NS, name);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k)) el.setAttribute(k, attrs[k]);
      }
    }
    return el;
  }

  var nodeByKey = new Map();
  allNodes.forEach(function (n) {
    nodeByKey.set(n.key, n);
  });

  var includeExtracted = false;
  var selectedKey = null;
  var graphNodes = [];
  var graphEdges = [];
  var nodeEls = new Map();
  var edgeEls = new Map();
  var labelKeys = new Set();
  var showAllLabels = false;
  var edgeLimit = 100;

  function currentEdges() {
    if (includeExtracted) return allEdges;
    return allEdges.filter(function (e) {
      return e.curated;
    });
  }

  // Deterministic force-directed layout.
  function computeLayout(nodes, edges) {
    var W = 1000;
    var H = 640;
    var n = nodes.length;
    var pos = new Map();
    function rnd(i) {
      var x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
      return x - Math.floor(x);
    }
    nodes.forEach(function (node, i) {
      var angle = (i / Math.max(1, n)) * Math.PI * 2;
      var radius = node.type === "work" ? 180 : 270;
      pos.set(node.key, {
        x: W / 2 + Math.cos(angle) * radius + (rnd(i) - 0.5) * 50,
        y: H / 2 + Math.sin(angle) * radius * 0.72 + (rnd(i + 100) - 0.5) * 50,
        vx: 0,
        vy: 0,
      });
    });
    var iterations = n > 220 ? 110 : 260;
    var kRep = 14000 * (22 / Math.max(22, n));
    var springLen = 120 * Math.sqrt(22 / Math.max(22, n));
    for (var it = 0; it < iterations; it++) {
      var cool = 1 - (it / iterations) * 0.85;
      for (var i = 0; i < n; i++) {
        var a = pos.get(nodes[i].key);
        for (var j = i + 1; j < n; j++) {
          var b = pos.get(nodes[j].key);
          var dx = a.x - b.x;
          var dy = a.y - b.y;
          var d2 = dx * dx + dy * dy + 0.01;
          var d = Math.sqrt(d2);
          var f = Math.min(kRep / d2, 12) * cool;
          var fx = (dx / d) * f;
          var fy = (dy / d) * f;
          a.vx += fx;
          a.vy += fy;
          b.vx -= fx;
          b.vy -= fy;
        }
      }
      for (var e = 0; e < edges.length; e++) {
        var p1 = pos.get(edges[e].from);
        var p2 = pos.get(edges[e].to);
        if (!p1 || !p2) continue;
        var ex = p2.x - p1.x;
        var ey = p2.y - p1.y;
        var ed = Math.sqrt(ex * ex + ey * ey) + 0.01;
        var sf = (ed - springLen) * 0.012 * cool;
        var sfx = (ex / ed) * sf;
        var sfy = (ey / ed) * sf;
        p1.vx += sfx;
        p1.vy += sfy;
        p2.vx -= sfx;
        p2.vy -= sfy;
      }
      for (var m = 0; m < n; m++) {
        var p = pos.get(nodes[m].key);
        p.vx += (W / 2 - p.x) * 0.006 * cool;
        p.vy += (H / 2 - p.y) * 0.006 * cool;
        p.x += Math.max(-18, Math.min(18, p.vx));
        p.y += Math.max(-18, Math.min(18, p.vy));
        p.vx *= 0.72;
        p.vy *= 0.72;
        p.x = Math.max(50, Math.min(W - 50, p.x));
        p.y = Math.max(36, Math.min(H - 36, p.y));
      }
    }
    return pos;
  }

  function renderGraph() {
    var edges = currentEdges();
    var degree = new Map();
    edges.forEach(function (e) {
      degree.set(e.from, (degree.get(e.from) || 0) + 1);
      degree.set(e.to, (degree.get(e.to) || 0) + 1);
    });
    var candidates = [];
    degree.forEach(function (_d, key) {
      var n = nodeByKey.get(key);
      if (n) candidates.push(n);
    });
    var maxNodes = includeExtracted ? 60 : 100;
    var byDegree = function (a, b) {
      return (degree.get(b.key) || 0) - (degree.get(a.key) || 0) || String(a.label || "").localeCompare(String(b.label || ""));
    };
    var selected = candidates;
    if (candidates.length > maxNodes) {
      var perType = Math.floor(maxNodes / 2);
      var topWorks = candidates
        .filter(function (n) {
          return n.type === "work";
        })
        .sort(byDegree)
        .slice(0, perType);
      var topOther = candidates
        .filter(function (n) {
          return n.type !== "work";
        })
        .sort(byDegree)
        .slice(0, maxNodes - topWorks.length);
      selected = topWorks.concat(topOther);
    }
    var keep = new Set();
    selected.forEach(function (n) {
      keep.add(n.key);
    });
    graphNodes = selected;
    graphEdges = edges.filter(function (e) {
      return keep.has(e.from) && keep.has(e.to);
    });

    var pos = computeLayout(graphNodes, graphEdges);
    svg.innerHTML = "";
    var edgeLayer = svgEl("g", { class: "lg-edges" });
    var nodeLayer = svgEl("g", { class: "lg-nodes" });
    svg.appendChild(edgeLayer);
    svg.appendChild(nodeLayer);

    edgeEls = new Map();
    graphEdges.forEach(function (e) {
      var p1 = pos.get(e.from);
      var p2 = pos.get(e.to);
      if (!p1 || !p2) return;
      var line = svgEl("line", {
        x1: p1.x.toFixed(1),
        y1: p1.y.toFixed(1),
        x2: p2.x.toFixed(1),
        y2: p2.y.toFixed(1),
        class: "lg-edge",
      });
      edgeLayer.appendChild(line);
      edgeEls.set(e.id, line);
    });

    nodeEls = new Map();
    showAllLabels = graphNodes.length <= 45;
    labelKeys = new Set();
    if (showAllLabels) {
      graphNodes.forEach(function (n) {
        labelKeys.add(n.key);
      });
    } else {
      graphNodes
        .slice()
        .sort(byDegree)
        .slice(0, 10)
        .forEach(function (n) {
          labelKeys.add(n.key);
        });
    }
    graphNodes.forEach(function (node) {
      var p = pos.get(node.key);
      var r = 6 + Math.min(degree.get(node.key) || 0, 8) * 1.1;
      var g = svgEl("g", {
        class: "lg-node " + node.type,
        transform: "translate(" + p.x.toFixed(1) + "," + p.y.toFixed(1) + ")",
        tabindex: "0",
        role: "button",
        "aria-label": (node.type === "work" ? "Work: " : node.type === "person" ? "Person: " : "Translation: ") + node.label,
      });
      g.dataset.key = node.key;
      g.dataset.type = node.type;
      g.dataset.label = norm(node.label + " " + (node.sa || ""));
      g.appendChild(svgEl("circle", { r: r.toFixed(1) }));
      var labelText = node.label.length > 24 ? node.label.slice(0, 23) + "…" : node.label;
      var text = svgEl("text", { y: (r + 13).toFixed(1), "text-anchor": "middle" });
      text.textContent = labelText;
      if (!labelKeys.has(node.key)) text.style.display = "none";
      g.appendChild(text);
      g.addEventListener("click", function (ev) {
        ev.stopPropagation();
        selectNode(node.key);
      });
      g.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          selectNode(node.key);
        }
      });
      nodeLayer.appendChild(g);
      nodeEls.set(node.key, g);
    });

    if (selectedKey && !nodeEls.has(selectedKey)) selectedKey = null;

    if (graphNote) {
      var scope = includeExtracted ? "extracted + curated" : "curated";
      if (candidates.length > maxNodes) {
        graphNote.hidden = false;
        graphNote.textContent =
          "Showing the " +
          graphNodes.length +
          " most connected nodes of " +
          candidates.length.toLocaleString("en-US") +
          " " +
          scope +
          " nodes, with " +
          graphEdges.length.toLocaleString("en-US") +
          " edges between them. The edge list below covers all " +
          edges.length.toLocaleString("en-US") +
          " " +
          scope +
          " edges.";
      } else {
        graphNote.hidden = false;
        graphNote.textContent =
          "Showing all " +
          graphNodes.length.toLocaleString("en-US") +
          " " +
          scope +
          " nodes and " +
          graphEdges.length.toLocaleString("en-US") +
          " edges. The edge list below covers all " +
          edges.length.toLocaleString("en-US") +
          " " +
          scope +
          " edges.";
      }
    }
    applyVisualState();
  }

  svg.addEventListener("click", function () {
    selectNode(null);
  });

  var DEFAULT_PANEL = '<p class="muted">Select a node to see its links.</p>';

  function renderPanel(node) {
    var html = "<h3>" + esc(node.label) + "</h3>";
    if (node.sa) html += '<p class="sa-inline" lang="sa">' + esc(node.sa) + "</p>";
    html += '<p class="small muted">' + (node.type === "work" ? "Work" : node.type === "person" ? "Person" : "Translation") + (node.sub ? " · " + esc(node.sub) : "") + "</p>";
    if (node.url) html += '<p><a href="' + esc(node.url) + '">Open ' + (node.type === "work" ? "work page" : "person page") + " →</a></p>";
    var conn = currentEdges().filter(function (e) {
      return e.from === node.key || e.to === node.key;
    });
    html += '<p class="small muted">' + conn.length + " connection" + (conn.length === 1 ? "" : "s") + "</p><ul>";
    conn.slice(0, 60).forEach(function (e) {
      var otherKey = e.from === node.key ? e.to : e.from;
      var other = nodeByKey.get(otherKey);
      var dir = e.from === node.key ? "→" : "←";
      var otherHtml = other && other.url ? '<a href="' + esc(other.url) + '">' + esc(other.label) + "</a>" : "<span>" + esc(other ? other.label : otherKey) + "</span>";
      html += "<li><div>" + esc(dir) + ' <span class="edge-rel">' + esc(relLabel(e.relation)) + "</span> " + otherHtml + "</div>";
      html += '<div class="small muted">confidence: ' + esc(e.confidence || "unknown") + (e.curated ? " · curated" : " · extracted") + "</div>";
      if (e.evidence_quote) html += '<div class="small">“' + esc(e.evidence_quote) + "”</div>";
      var links = [];
      if (e.evidence_edition_url) links.push('<a href="' + esc(e.evidence_edition_url) + '">Evidence edition</a>');
      if (safeHttp(e.source_url)) links.push('<a href="' + esc(e.source_url) + '" target="_blank" rel="noopener noreferrer">Source ↗</a>');
      if (links.length) html += '<div class="small">' + links.join(" · ") + "</div>";
      html += "</li>";
    });
    html += "</ul>";
    if (conn.length > 60) html += '<p class="small muted">Showing the first 60 of ' + conn.length + " connections.</p>";
    return html;
  }

  function applyVisualState() {
    var q = norm(searchInput ? searchInput.value.trim() : "");
    var rel = relSel ? relSel.value : "";
    var type = typeSel ? typeSel.value : "";

    var visible = new Set();
    graphNodes.forEach(function (node) {
      var el = nodeEls.get(node.key);
      if (!el) return;
      var okType = !type || node.type === type;
      var okQ = !q || el.dataset.label.indexOf(q) !== -1;
      var ok = okType && okQ;
      if (ok) visible.add(node.key);
      el.style.display = ok ? "" : "none";
    });

    if (selectedKey && !visible.has(selectedKey)) {
      selectedKey = null;
      panel.innerHTML = DEFAULT_PANEL;
    }

    var neighbors = new Set();
    if (selectedKey) {
      neighbors.add(selectedKey);
      graphEdges.forEach(function (e) {
        if (e.from === selectedKey) neighbors.add(e.to);
        if (e.to === selectedKey) neighbors.add(e.from);
      });
    }

    graphNodes.forEach(function (node) {
      var el = nodeEls.get(node.key);
      if (!el) return;
      var ok = visible.has(node.key);
      var dim = !ok || (selectedKey && !neighbors.has(node.key));
      el.classList.toggle("is-dim", !!dim);
      el.classList.toggle("is-selected", node.key === selectedKey);
      var textEl = el.querySelector("text");
      if (textEl) {
        var show = labelKeys.has(node.key) || (!!selectedKey && neighbors.has(node.key));
        textEl.style.display = show ? "" : "none";
      }
    });

    graphEdges.forEach(function (e) {
      var el = edgeEls.get(e.id);
      if (!el) return;
      var okRel = !rel || e.relation === rel;
      var ok = okRel && visible.has(e.from) && visible.has(e.to);
      el.style.display = ok ? "" : "none";
      var active = !!selectedKey && (e.from === selectedKey || e.to === selectedKey);
      el.classList.toggle("is-active", active);
      el.classList.toggle("is-dim", !ok || (!!selectedKey && !active));
    });
  }

  function selectNode(key) {
    selectedKey = key && nodeByKey.has(key) ? key : null;
    if (selectedKey) {
      panel.innerHTML = renderPanel(nodeByKey.get(selectedKey));
    } else {
      panel.innerHTML = DEFAULT_PANEL;
    }
    applyVisualState();
  }

  function edgeRowHtml(e) {
    var from = nodeByKey.get(e.from);
    var to = nodeByKey.get(e.to);
    function nodeHtml(n, key) {
      if (!n) return "<span>" + esc(key) + "</span>";
      if (n.url) return '<a href="' + esc(n.url) + '">' + esc(n.label) + "</a>";
      return "<span>" + esc(n.label) + "</span>";
    }
    var meta = ['<span class="badge badge-neutral">' + esc(e.confidence || "unknown") + "</span>"];
    if (e.curated) meta.push('<span class="badge badge-accent">curated</span>');
    if (e.evidence_edition_url) meta.push('<a class="small" href="' + esc(e.evidence_edition_url) + '">Evidence edition</a>');
    if (safeHttp(e.source_url)) meta.push('<a class="small" href="' + esc(e.source_url) + '" target="_blank" rel="noopener noreferrer">Source ↗</a>');
    return (
      '<li class="edge-row">' +
      '<div class="edge-main">' +
      nodeHtml(from, e.from) +
      ' <span class="edge-rel">' +
      esc(relLabel(e.relation)) +
      "</span> " +
      nodeHtml(to, e.to) +
      "</div>" +
      '<div class="edge-meta">' +
      meta.join(" ") +
      "</div>" +
      (e.evidence_quote ? '<blockquote class="evidence">“' + esc(e.evidence_quote) + "”</blockquote>" : "") +
      "</li>"
    );
  }

  function renderEdgeList() {
    if (!edgeListEl) return;
    var edges = currentEdges();
    var q = norm(edgeSearch ? edgeSearch.value.trim() : "");
    var rel = edgeRelSel ? edgeRelSel.value : "";
    var filtered = edges.filter(function (e) {
      if (rel && e.relation !== rel) return false;
      if (!q) return true;
      var from = nodeByKey.get(e.from);
      var to = nodeByKey.get(e.to);
      var hay = norm(
        [from ? from.label : e.from, to ? to.label : e.to, relLabel(e.relation), e.relation, e.confidence, e.evidence_quote || ""].join(" \n ")
      );
      return hay.indexOf(q) !== -1;
    });
    var shown = filtered.slice(0, edgeLimit);
    if (edgeCountEl) {
      var txt = filtered.length.toLocaleString("en-US") + " edge" + (filtered.length === 1 ? "" : "s");
      if (filtered.length !== edges.length) txt += " of " + edges.length.toLocaleString("en-US");
      if (filtered.length > shown.length) txt += " · showing first " + shown.length.toLocaleString("en-US");
      edgeCountEl.textContent = txt;
    }
    if (!filtered.length) {
      edgeListEl.innerHTML =
        '<div class="empty-state"><p class="empty-title">No edges match</p><p class="muted">Try a shorter term or clear the relation filter.</p></div>';
    } else {
      edgeListEl.innerHTML = '<ul class="edge-list">' + shown.map(edgeRowHtml).join("") + "</ul>";
    }
    if (edgeMoreBtn) {
      var remaining = filtered.length - shown.length;
      edgeMoreBtn.hidden = remaining <= 0;
      edgeMoreBtn.textContent = remaining > 0 ? "Show more (" + remaining.toLocaleString("en-US") + " remaining)" : "Show more";
    }
  }

  if (searchInput) searchInput.addEventListener("input", applyVisualState);
  if (relSel) relSel.addEventListener("change", applyVisualState);
  if (typeSel) typeSel.addEventListener("change", applyVisualState);
  if (extractedBox) {
    extractedBox.addEventListener("change", function () {
      includeExtracted = !!extractedBox.checked;
      edgeLimit = 100;
      renderGraph();
      renderEdgeList();
    });
  }
  if (edgeSearch) {
    edgeSearch.addEventListener("input", function () {
      edgeLimit = 100;
      renderEdgeList();
    });
  }
  if (edgeRelSel) {
    edgeRelSel.addEventListener("change", function () {
      edgeLimit = 100;
      renderEdgeList();
    });
  }
  if (edgeMoreBtn) {
    edgeMoreBtn.addEventListener("click", function () {
      edgeLimit += 100;
      renderEdgeList();
    });
  }
  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (searchInput) searchInput.value = "";
      if (relSel) relSel.value = "";
      if (typeSel) typeSel.value = "";
      if (edgeSearch) edgeSearch.value = "";
      if (edgeRelSel) edgeRelSel.value = "";
      if (extractedBox) extractedBox.checked = false;
      includeExtracted = false;
      edgeLimit = 100;
      selectedKey = null;
      panel.innerHTML = DEFAULT_PANEL;
      renderGraph();
      renderEdgeList();
    });
  }

  renderGraph();
  renderEdgeList();

  var focus = null;
  try {
    focus = new URLSearchParams(location.search).get("focus");
  } catch (e) {}
  if (focus && nodeByKey.has(focus)) {
    if (!nodeEls.has(focus) && extractedBox) {
      includeExtracted = true;
      extractedBox.checked = true;
      renderGraph();
      renderEdgeList();
    }
    if (nodeEls.has(focus)) selectNode(focus);
  }
})();
