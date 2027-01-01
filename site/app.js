/* Page behaviour: OS tabs, copy buttons and the demo. Text is always set as plain text, never as markup. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // ---- OS tabs ----
  var tabs = Array.prototype.slice.call(document.querySelectorAll("#os-tabs [role=tab]"));
  function detectOS() {
    var hint = ((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "") +
      " " + (navigator.userAgent || "");
    if (/win/i.test(hint)) return "windows";
    if (/mac|iphone|ipad/i.test(hint)) return "macos";
    return "linux";
  }
  function selectTab(os, focus) {
    tabs.forEach(function (tab) {
      var on = tab.getAttribute("data-os") === os;
      tab.setAttribute("aria-selected", on ? "true" : "false");
      tab.tabIndex = on ? 0 : -1;
      document.getElementById(tab.getAttribute("aria-controls")).hidden = !on;
      if (on && focus) tab.focus();
    });
  }
  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () { selectTab(tab.getAttribute("data-os"), false); });
    tab.addEventListener("keydown", function (e) {
      var next = null;
      if (e.key === "ArrowRight") next = tabs[(i + 1) % tabs.length];
      else if (e.key === "ArrowLeft") next = tabs[(i + tabs.length - 1) % tabs.length];
      if (next) { e.preventDefault(); selectTab(next.getAttribute("data-os"), true); }
    });
  });
  selectTab(detectOS(), false);

  // ---- Copy buttons ----
  Array.prototype.forEach.call(document.querySelectorAll(".copy"), function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.parentNode.querySelector("code").textContent;
      function done(ok) {
        btn.textContent = ok ? "Copied" : "Press Ctrl+C";
        setTimeout(function () { btn.textContent = "Copy"; }, 1800);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else { done(false); }
    });
  });

  // ---- Demo ----
  var form = document.getElementById("demo");
  if (!form || !window.QPCSim) return;
  var presets = {
    bell: { n: 2, text: "h 0\ncx 0 1" },
    ghz: { n: 4, text: "h 0\ncx 0 1\ncx 0 2\ncx 0 3" },
    plus: { n: 3, text: "h 0\nh 1\nh 2" },
    swap: { n: 3, text: "x 0\nswap 0 2" },
  };
  var presetSel = document.getElementById("preset");
  var qubitsIn = document.getElementById("qubits");
  var circuitIn = document.getElementById("circuit");
  var errorEl = document.getElementById("demo-error");
  var outEl = document.getElementById("demo-out");
  var barsEl = document.getElementById("bars");
  var countsEl = document.getElementById("counts");

  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function loadPreset() {
    var p = presets[presetSel.value];
    qubitsIn.value = String(p.n);
    circuitIn.value = p.text;
    run();
  }
  function run() {
    errorEl.hidden = true;
    try {
      var n = parseInt(qubitsIn.value, 10);
      var ops = window.QPCSim.parse(circuitIn.value, n);
      var state = window.QPCSim.simulate(ops, n);
      var rows = window.QPCSim.top(state, 16);
      clear(barsEl);
      rows.forEach(function (row) {
        var line = el("div", "bar-row");
        line.appendChild(el("span", "", row[0]));
        var track = el("div", "bar-track");
        var fill = el("div", "bar-fill");
        fill.style.setProperty("--w", (row[1] * 100).toFixed(2) + "%");
        track.appendChild(fill);
        line.appendChild(track);
        line.appendChild(el("span", "bar-val", (row[1] * 100).toFixed(1) + "%"));
        barsEl.appendChild(line);
      });
      var counts = window.QPCSim.sample(state, 1000, 42);
      var keys = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a] || (a < b ? -1 : 1); });
      clear(countsEl);
      var shown = keys.slice(0, 16);
      countsEl.appendChild(el("div", "counts", shown.map(function (k) { return k + ": " + counts[k]; }).join("   ")));
      if (keys.length > shown.length) countsEl.appendChild(el("div", "", "and " + (keys.length - shown.length) + " more outcomes"));
      outEl.hidden = false;
    } catch (err) {
      errorEl.textContent = err.message;
      errorEl.hidden = false;
      outEl.hidden = true;
    }
  }
  presetSel.addEventListener("change", loadPreset);
  form.addEventListener("submit", function (e) { e.preventDefault(); run(); });
  run();
})();
