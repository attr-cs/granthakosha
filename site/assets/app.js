(function () {
  "use strict";
  var root = document.documentElement;
  var btn = document.querySelector("[data-theme-toggle]");
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function stored() {
    try {
      var v = localStorage.getItem("gk-theme");
      return v === "light" || v === "dark" ? v : null;
    } catch (e) {
      return null;
    }
  }

  function currentTheme() {
    var t = root.dataset.theme;
    if (t === "light" || t === "dark") return t;
    return media && media.matches ? "dark" : "light";
  }

  function label() {
    if (!btn) return;
    var dark = currentTheme() === "dark";
    btn.textContent = dark ? "Day" : "Night";
    btn.setAttribute("aria-label", dark ? "Switch to day reading" : "Switch to night reading");
    btn.setAttribute("title", dark ? "Switch to day reading" : "Switch to night reading");
  }

  var saved = stored();
  if (saved) root.dataset.theme = saved;
  label();

  if (btn) {
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        localStorage.setItem("gk-theme", next);
      } catch (e) {}
      label();
    });
  }

  if (media) {
    var onChange = function () {
      if (!stored()) label();
    };
    if (media.addEventListener) media.addEventListener("change", onChange);
    else if (media.addListener) media.addListener(onChange);
  }
})();
