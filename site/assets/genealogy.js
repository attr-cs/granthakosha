(function () {
  "use strict";

  var DATA = window.GK_GENEALOGY;
  var treeEl = document.getElementById("genealogy-tree");
  var panel = document.getElementById("genealogy-panel");
  if (!DATA || !treeEl || !panel) return;
  var beings = Array.isArray(DATA.beings) ? DATA.beings : [];
  var relations = Array.isArray(DATA.relations) ? DATA.relations : [];
  if (!beings.length) return;

  var searchInput = document.getElementById("genealogy-search");
  var resultsEl = document.getElementById("genealogy-results");
  var expandBtn = document.getElementById("genealogy-expand");
  var collapseBtn = document.getElementById("genealogy-collapse");

  var REL_LABELS = {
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

  var byId = new Map();
  beings.forEach(function (b) {
    byId.set(b.id, b);
  });

  // Relation indexes. parent/child include father, mother, created_by and descended_from.
  var parents = new Map();
  var children = new Map();
  var spouses = new Map();
  var siblings = new Map();
  var gurus = new Map();
  var shishyas = new Map();
  var incarnations = new Map();
  var allRels = new Map();

  function add(map, key, entry) {
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(entry);
  }
  function addBoth(map, a, b, entry) {
    add(map, a, entry);
    add(map, b, entry);
  }

  relations.forEach(function (r) {
    if (!byId.has(r.from_id) || !byId.has(r.to_id)) return;
    var entry = { rel: r, other: r.from_id === r.to_id ? r.to_id : null };
    add(allRels, r.from_id, { rel: r, other: r.to_id, dir: "out" });
    add(allRels, r.to_id, { rel: r, other: r.from_id, dir: "in" });
    var a = r.from_id;
    var b = r.to_id;
    if (r.relation === "father_of" || r.relation === "mother_of") {
      add(parents, b, { rel: r, other: a });
      add(children, a, { rel: r, other: b });
    } else if (r.relation === "son_of" || r.relation === "daughter_of") {
      add(parents, a, { rel: r, other: b });
      add(children, b, { rel: r, other: a });
    } else if (r.relation === "created_by") {
      add(parents, a, { rel: r, other: b });
      add(children, b, { rel: r, other: a });
    } else if (r.relation === "descended_from") {
      add(parents, a, { rel: r, other: b });
      add(children, b, { rel: r, other: a });
    } else if (r.relation === "spouse_of") {
      addBoth(spouses, a, b, { rel: r, other: null });
      add(spouses, a, { rel: r, other: b });
      add(spouses, b, { rel: r, other: a });
    } else if (r.relation === "sibling_of") {
      add(siblings, a, { rel: r, other: b });
      add(siblings, b, { rel: r, other: a });
    } else if (r.relation === "guru_of") {
      add(gurus, b, { rel: r, other: a });
      add(shishyas, a, { rel: r, other: b });
    } else if (r.relation === "shishya_of") {
      add(gurus, a, { rel: r, other: b });
      add(shishyas, b, { rel: r, other: a });
    } else if (r.relation === "incarnation_of") {
      add(incarnations, a, { rel: r, other: b });
    }
  });

  function list(map, id) {
    return map.get(id) || [];
  }

  var selectedId = null;
  var dynastyFilter = null;
  var nodeEls = new Map();

  function typeBadge(type) {
    var key = String(type || "other").toLowerCase();
    var kind = key === "avatar" || key === "deva" || key === "devi" ? "accent" : key === "asura" || key === "rakshasa" ? "warn" : "neutral";
    return '<span class="badge badge-' + kind + '">' + esc(key) + "</span>";
  }

  function inDynasty(id) {
    if (!dynastyFilter) return true;
    var d = (DATA.dynasties || []).filter(function (x) {
      return x.id === dynastyFilter;
    })[0];
    return !!(d && d.beings && d.beings.indexOf(id) !== -1);
  }

  function childrenFor(id) {
    return list(children, id).filter(function (c) {
      return inDynasty(c.other);
    });
  }

  function nodeHtml(b) {
    var kids = childrenFor(b.id);
    var hasKids = kids.length > 0;
    var genText = b.generation == null ? "" : "Gen " + b.generation;
    return (
      '<div class="gen-row" data-id="' + esc(b.id) + '">' +
      (hasKids
        ? '<button type="button" class="gen-toggle" aria-expanded="false" aria-label="Toggle children of ' + esc(b.name) + '">▸</button>'
        : '<span class="gen-toggle gen-toggle-empty" aria-hidden="true"></span>') +
      '<button type="button" class="gen-name" data-being="' + esc(b.id) + '">' + esc(b.name) + "</button>" +
      (b.name_sa ? ' <span class="gen-sa" lang="sa">' + esc(b.name_sa) + "</span>" : "") +
      " " +
      typeBadge(b.type) +
      (genText ? ' <span class="gen-gen small muted">' + esc(genText) + "</span>" : "") +
      "</div>" +
      (hasKids ? '<ul class="gen-children" hidden></ul>' : "")
    );
  }

  function renderChildren(li, id) {
    var ul = li.querySelector(":scope > .gen-children");
    if (!ul) return;
    if (ul.dataset.rendered === "1") return;
    ul.dataset.rendered = "1";
    var kids = childrenFor(id);
    kids.forEach(function (c) {
      var child = byId.get(c.other);
      if (!child) return;
      var cli = document.createElement("li");
      cli.className = "gen-node";
      cli.dataset.id = child.id;
      cli.innerHTML = nodeHtml(child);
      ul.appendChild(cli);
      nodeEls.set(child.id, cli);
    });
  }

  function toggleNode(li, expand) {
    var btn = li.querySelector(":scope > .gen-row > .gen-toggle");
    var ul = li.querySelector(":scope > .gen-children");
    if (!btn || !ul) return;
    var open = typeof expand === "boolean" ? expand : ul.hidden;
    if (open) renderChildren(li, li.dataset.id);
    ul.hidden = !open;
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    btn.textContent = open ? "▾" : "▸";
  }

  function buildTree() {
    treeEl.innerHTML = "";
    nodeEls = new Map();
    var roots = [];
    var reachable = new Set();
    beings.forEach(function (b) {
      if (!inDynasty(b.id)) return;
      var ps = list(parents, b.id).filter(function (p) {
        return inDynasty(p.other);
      });
      if (!ps.length) roots.push(b);
    });
    var bfs = roots.map(function (b) {
      return b.id;
    });
    while (bfs.length) {
      var cur = bfs.shift();
      if (reachable.has(cur)) continue;
      reachable.add(cur);
      list(children, cur).forEach(function (c) {
        if (inDynasty(c.other) && !reachable.has(c.other)) bfs.push(c.other);
      });
    }
    var byGen = new Map();
    roots.forEach(function (b) {
      var key = b.generation == null ? "other" : String(b.generation);
      if (!byGen.has(key)) byGen.set(key, []);
      byGen.get(key).push(b);
    });
    var keys = Array.from(byGen.keys()).sort(function (a, b) {
      if (a === "other") return 1;
      if (b === "other") return -1;
      return Number(a) - Number(b);
    });
    keys.forEach(function (key) {
      var listBeings = byGen.get(key).slice().sort(function (a, b) {
        return a.name.localeCompare(b.name);
      });
      var section = document.createElement("section");
      section.className = "gen-section";
      var h = document.createElement("h3");
      h.className = "gen-heading";
      h.innerHTML = (key === "other" ? "Other beings" : "Generation " + key) + ' <span class="count">' + listBeings.length + "</span>";
      section.appendChild(h);
      var ul = document.createElement("ul");
      ul.className = "gen-roots";
      var limit = 300;
      listBeings.slice(0, limit).forEach(function (b) {
        var li = document.createElement("li");
        li.className = "gen-node";
        li.dataset.id = b.id;
        li.innerHTML = nodeHtml(b);
        ul.appendChild(li);
        nodeEls.set(b.id, li);
      });
      section.appendChild(ul);
      if (listBeings.length > limit) {
        var note = document.createElement("p");
        note.className = "small muted";
        note.textContent = "Showing " + limit + " of " + listBeings.length + " beings in this generation. Use search to find a being.";
        section.appendChild(note);
      }
      treeEl.appendChild(section);
    });
    // Beings with parents that are not reachable from any root (cycles or filtered parents).
    var orphans = beings.filter(function (b) {
      return inDynasty(b.id) && !reachable.has(b.id) && !nodeEls.has(b.id);
    });
    if (orphans.length) {
      var os = document.createElement("section");
      os.className = "gen-section";
      os.innerHTML = '<h3 class="gen-heading">Other beings <span class="count">' + orphans.length + "</span></h3>";
      var oul = document.createElement("ul");
      oul.className = "gen-roots";
      orphans.forEach(function (b) {
        var li = document.createElement("li");
        li.className = "gen-node";
        li.dataset.id = b.id;
        li.innerHTML = nodeHtml(b);
        oul.appendChild(li);
        nodeEls.set(b.id, li);
      });
      os.appendChild(oul);
      treeEl.appendChild(os);
    }
    if (!treeEl.children.length) {
      treeEl.innerHTML = '<div class="empty-state"><p class="empty-title">No beings in this dynasty</p></div>';
    }
    if (selectedId) highlightSelected();
  }

  function highlightSelected() {
    nodeEls.forEach(function (el, id) {
      var row = el.querySelector(":scope > .gen-row");
      if (row) row.classList.toggle("is-selected", id === selectedId);
    });
  }

  function relationItem(entry, labelOverride) {
    var other = byId.get(entry.other);
    if (!other) return "";
    var r = entry.rel;
    var label = labelOverride || relLabel(r.relation);
    var html =
      '<li class="gen-rel-item">' +
      '<div><button type="button" class="gen-link" data-being="' + esc(other.id) + '">' + esc(other.name) + "</button>" +
      (other.name_sa ? ' <span class="sa-inline" lang="sa">' + esc(other.name_sa) + "</span>" : "") +
      ' <span class="edge-rel">' + esc(label) + "</span>" +
      ' <span class="badge badge-neutral">' + esc(r.confidence || "unknown") + "</span></div>" +
      (r.source ? '<div class="small muted">' + esc(r.source) + "</div>" : "") +
      "</li>";
    return html;
  }

  function groupHtml(title, items) {
    if (!items.length) return "";
    return '<div class="gen-rel-group"><h4>' + esc(title) + ' <span class="count">' + items.length + "</span></h4><ul>" + items.join("") + "</ul></div>";
  }

  function renderPanel(id) {
    var b = byId.get(id);
    if (!b) {
      panel.innerHTML = '<p class="muted">Select a being to see its relations and sources.</p>';
      return;
    }
    var html = "<h3>" + esc(b.name) + "</h3>";
    if (b.name_sa) html += '<p class="sa-title-sm" lang="sa">' + esc(b.name_sa) + "</p>";
    if (b.aliases && b.aliases.length) html += '<p class="small muted">Also known as: ' + b.aliases.map(esc).join(", ") + "</p>";
    html += '<div class="badge-row">' + typeBadge(b.type) + (b.generation == null ? "" : '<span class="badge badge-neutral">Generation ' + esc(String(b.generation)) + "</span>") + "</div>";
    if (b.description) html += '<p class="gen-desc">' + esc(b.description) + "</p>";
    if (b.source_urls && b.source_urls.length) {
      var links = b.source_urls
        .map(function (u) {
          var s = safeHttp(u);
          return s ? '<a href="' + esc(s) + '" target="_blank" rel="noopener noreferrer">' + esc(s.replace(/^https?:\/\/(www\.)?/, "").slice(0, 48)) + " ↗</a>" : "";
        })
        .filter(Boolean);
      if (links.length) html += '<p class="small">Sources: ' + links.join(" · ") + "</p>";
    }

    var parentItems = list(parents, id).map(function (e) {
      var label = e.rel.relation === "created_by" ? "created by" : e.rel.relation === "descended_from" ? "descended from" : relLabel(e.rel.relation);
      return relationItem(e, label);
    });
    var childItems = list(children, id).map(function (e) {
      var label = e.rel.relation === "created_by" ? "created" : e.rel.relation === "descended_from" ? "ancestor of" : relLabel(e.rel.relation);
      return relationItem(e, label);
    });
    var spouseItems = list(spouses, id).map(function (e) {
      return relationItem(e, "spouse");
    });
    var siblingItems = list(siblings, id).map(function (e) {
      return relationItem(e, "sibling");
    });
    var guruItems = list(gurus, id).map(function (e) {
      return relationItem(e, "guru");
    });
    var shishyaItems = list(shishyas, id).map(function (e) {
      return relationItem(e, "shishya");
    });
    var incItems = list(incarnations, id).map(function (e) {
      return relationItem(e, "incarnation of");
    });
    // Reverse incarnation: deities show their avatars.
    var avatarItems = [];
    relations.forEach(function (r) {
      if (r.relation === "incarnation_of" && r.to_id === id && byId.has(r.from_id)) {
        avatarItems.push(relationItem({ rel: r, other: r.from_id }, "avatar"));
      }
    });

    html += groupHtml("Parents", parentItems);
    html += groupHtml("Children", childItems);
    html += groupHtml("Spouses", spouseItems);
    html += groupHtml("Siblings", siblingItems);
    html += groupHtml("Guru", guruItems);
    html += groupHtml("Shishyas", shishyaItems);
    html += groupHtml("Incarnation of", incItems);
    html += groupHtml("Avatars", avatarItems);
    if (!parentItems.length && !childItems.length && !spouseItems.length && !siblingItems.length && !guruItems.length && !shishyaItems.length && !incItems.length && !avatarItems.length) {
      html += '<p class="small muted">No relations recorded for this being yet.</p>';
    }
    panel.innerHTML = html;
  }

  function revealBeing(id) {
    // Expand the ancestor path so the being is visible in the tree, then scroll to it.
    var path = [];
    var cur = id;
    var guard = 0;
    var seen = new Set();
    while (guard++ < 200 && !seen.has(cur)) {
      seen.add(cur);
      var ps = list(parents, cur).filter(function (p) {
        return inDynasty(p.other);
      });
      if (!ps.length) break;
      cur = ps[0].other;
      path.push(cur);
    }
    path.reverse();
    path.forEach(function (pid) {
      var el = nodeEls.get(pid);
      if (el) toggleNode(el, true);
    });
    var target = nodeEls.get(id);
    if (target) {
      if (typeof target.scrollIntoView === "function") target.scrollIntoView({ block: "center", behavior: "smooth" });
      highlightSelected();
    }
  }

  function selectBeing(id) {
    if (!byId.has(id)) return;
    selectedId = id;
    renderPanel(id);
    highlightSelected();
  }

  function openBeing(id) {
    selectBeing(id);
    revealBeing(id);
  }

  treeEl.addEventListener("click", function (ev) {
    var toggle = ev.target.closest(".gen-toggle");
    if (toggle && !toggle.classList.contains("gen-toggle-empty")) {
      var li = toggle.closest(".gen-node");
      if (li) toggleNode(li);
      return;
    }
    var nameBtn = ev.target.closest(".gen-name");
    if (nameBtn) {
      var id = nameBtn.dataset.being;
      openBeing(id);
      var node = nodeEls.get(id);
      if (node) toggleNode(node, true);
    }
  });

  panel.addEventListener("click", function (ev) {
    var link = ev.target.closest(".gen-link");
    if (link) openBeing(link.dataset.being);
  });

  function renderResults() {
    if (!resultsEl) return;
    var q = norm(searchInput ? searchInput.value.trim() : "");
    if (!q) {
      resultsEl.hidden = true;
      resultsEl.innerHTML = "";
      return;
    }
    var matches = beings
      .filter(function (b) {
        var hay = norm([b.name, b.name_sa, (b.aliases || []).join(" "), b.type].join(" \n "));
        return hay.indexOf(q) !== -1;
      })
      .sort(function (a, b) {
        var an = norm(a.name);
        var bn = norm(b.name);
        var ap = an.indexOf(q) === 0 ? 0 : an.indexOf(q) !== -1 ? 1 : 2;
        var bp = bn.indexOf(q) === 0 ? 0 : bn.indexOf(q) !== -1 ? 1 : 2;
        return ap - bp || a.name.localeCompare(b.name);
      });
    if (!matches.length) {
      resultsEl.hidden = false;
      resultsEl.innerHTML = '<p class="small muted">No being matches “' + esc(searchInput.value.trim()) + "”.</p>";
      return;
    }
    var shown = matches.slice(0, 30);
    resultsEl.hidden = false;
    resultsEl.innerHTML =
      '<ul class="gen-results-list">' +
      shown
        .map(function (b) {
          return (
            '<li><button type="button" class="gen-result" data-being="' + esc(b.id) + '">' +
            "<strong>" + esc(b.name) + "</strong>" +
            (b.name_sa ? ' <span lang="sa">' + esc(b.name_sa) + "</span>" : "") +
            " " + typeBadge(b.type) +
            (b.generation == null ? "" : ' <span class="small muted">Gen ' + esc(String(b.generation)) + "</span>") +
            "</button></li>"
          );
        })
        .join("") +
      "</ul>" +
      (matches.length > shown.length ? '<p class="small muted">Showing ' + shown.length + " of " + matches.length + " matches. Keep typing to narrow.</p>" : "");
  }

  if (searchInput) {
    searchInput.addEventListener("input", renderResults);
    searchInput.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        var first = resultsEl ? resultsEl.querySelector(".gen-result") : null;
        if (first) {
          ev.preventDefault();
          openBeing(first.dataset.being);
        }
      }
    });
  }
  if (resultsEl) {
    resultsEl.addEventListener("click", function (ev) {
      var btn = ev.target.closest(".gen-result");
      if (btn) openBeing(btn.dataset.being);
    });
  }

  if (expandBtn) {
    expandBtn.addEventListener("click", function () {
      var count = 0;
      function expandAll(container) {
        var toggles = container.querySelectorAll(".gen-toggle:not(.gen-toggle-empty)");
        for (var i = 0; i < toggles.length && count < 600; i++) {
          var t = toggles[i];
          if (t.getAttribute("aria-expanded") !== "true") {
            var li = t.closest(".gen-node");
            if (li) {
              toggleNode(li, true);
              count++;
            }
          }
        }
        if (count < 600) {
          var nested = container.querySelectorAll(".gen-children:not([hidden])");
          for (var j = 0; j < nested.length && count < 600; j++) expandAll(nested[j]);
        }
      }
      expandAll(treeEl);
    });
  }
  if (collapseBtn) {
    collapseBtn.addEventListener("click", function () {
      var toggles = treeEl.querySelectorAll(".gen-toggle:not(.gen-toggle-empty)");
      Array.prototype.forEach.call(toggles, function (t) {
        var li = t.closest(".gen-node");
        if (li) toggleNode(li, false);
      });
    });
  }

  var dynastyChips = document.querySelectorAll("[data-dynasty]");
  Array.prototype.forEach.call(dynastyChips, function (chip) {
    chip.addEventListener("click", function () {
      var id = chip.dataset.dynasty;
      dynastyFilter = dynastyFilter === id ? null : id;
      Array.prototype.forEach.call(dynastyChips, function (c) {
        c.classList.toggle("is-active", c.dataset.dynasty === dynastyFilter);
      });
      buildTree();
    });
  });

  buildTree();

  var focus = null;
  try {
    focus = new URLSearchParams(location.search).get("being");
  } catch (e) {}
  if (focus && byId.has(focus)) {
    openBeing(focus);
  } else {
    var first = beings.filter(function (b) {
      return b.generation === 0;
    })[0];
    if (first) selectBeing(first.id);
  }
})();
