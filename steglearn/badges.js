/* StegLearn badges.
 *
 * A lesson's standing for one Node ID, read from two records and no
 * other place: Completed folds from the StegLearn chain itself (a
 * validation segment standing under the Node ID with that lesson
 * recomputed clean); In Progress is the learner's own device record
 * of opened lessons; everything else is New. The Node ID and the
 * opened marks live on this device only. The ID crosses to the node
 * only when the learner presents it with a record for validation,
 * which is the act that puts it on the chain.
 */
(function () {
  var CORE = { "1": "hash-check", "2": "chain-builder", "3": "replay-bench", "4": "divergence-finder",
               "5": "signing-bench", "6": "anchor-desk", "7": "crossing-bench", "8": "determination-desk" };
  var SKIP = { "": 1, "record": 1, "completion": 1, "machine": 1, "submit-lesson": 1,
               "language-request": 1, "language-pending": 1, "language-unrecognized": 1,
               "recompute": 1, "lessons": 1, "chain-health": 1, "badges.json": 1 };
  function clean(id) {
    id = (id || "").trim();
    return /^[A-Za-z0-9._:-]{1,64}$/.test(id) ? id : "";
  }
  function nodeFromAddress() {
    var m = /[?&]node=([^&]+)/.exec(window.location.search || "");
    return m ? clean(decodeURIComponent(m[1])) : "";
  }
  var node = nodeFromAddress();
  try {
    if (node) localStorage.setItem("sl-node", node);
    else node = clean(localStorage.getItem("sl-node") || "");
  } catch (e) { node = node || ""; }
  function openedKey() { return "sl-opened-" + node; }
  function getOpened() {
    try { return JSON.parse(localStorage.getItem(openedKey()) || "[]"); } catch (e) { return []; }
  }
  function markOpened(slug) {
    if (!node || !slug || SKIP[slug]) return;
    var o = getOpened();
    if (o.indexOf(slug) === -1) { o.push(slug); try { localStorage.setItem(openedKey(), JSON.stringify(o)); } catch (e) {} }
  }
  var style = document.createElement("style");
  style.textContent =
    ".sl-badge{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.04em;" +
    "border:1px solid var(--line,#c9c9c9);border-radius:999px;padding:1px 8px;margin-left:8px;vertical-align:middle;}" +
    ".sl-done{color:#137333;border-color:#137333;}" +
    ".sl-prog{color:#9a6a00;border-color:#9a6a00;}" +
    ".sl-new{color:var(--dim,#5a5a5a);}" +
    ".sl-nodebar{border:1px solid var(--line,#c9c9c9);border-radius:8px;background:var(--card,#f4f4f2);" +
    "padding:12px 14px;margin:0 0 20px;}" +
    ".sl-nodebar input{font-size:16px;padding:4px 8px;border:1px solid var(--line,#c9c9c9);border-radius:6px;" +
    "background:transparent;color:inherit;max-width:100%;}" +
    ".sl-nodebar button{font-size:16px;padding:4px 12px;margin-left:8px;}" +
    ".sl-nodebar .sl-note{color:var(--dim,#5a5a5a);font-size:14px;margin-top:8px;}" +
    ".sl-standing{margin:0 0 14px;}";
  document.head.appendChild(style);
  function badgeEl(state) {
    var s = document.createElement("span");
    s.className = "sl-badge " + (state === "Completed" ? "sl-done" : state === "In Progress" ? "sl-prog" : "sl-new");
    s.textContent = state;
    return s;
  }
  function carryNode() {
    if (!node) return;
    var links = document.querySelectorAll('a[href^="/"]');
    for (var i = 0; i < links.length; i++) {
      var h = links[i].getAttribute("href");
      if (h.indexOf("node=") === -1 && h.indexOf(".json") === -1 && h.indexOf(".js") === -1) {
        links[i].setAttribute("href", h + (h.indexOf("?") === -1 ? "?" : "&") + "node=" + encodeURIComponent(node));
      }
    }
  }
  function applyBadges(completed) {
    var opened = getOpened();
    var state = function (slug) {
      if (completed.indexOf(slug) !== -1) return "Completed";
      if (opened.indexOf(slug) !== -1) return "In Progress";
      return "New";
    };
    var path = window.location.pathname.replace(/\/$/, "");
    if (path === "" || path === "/") {
      var bar = document.createElement("div");
      bar.className = "sl-nodebar";
      bar.innerHTML = "<strong>Your Node ID</strong><br>" +
        "<input id=\"sl-node-input\" type=\"text\" size=\"28\" placeholder=\"e.g. your node's ID\" value=\"\">" +
        "<button type=\"button\" id=\"sl-node-set\">Set</button>" +
        "<div class=\"sl-note\">Badges read the StegLearn record. A lesson shows Completed when a validation " +
        "segment under your Node ID stands on the chain with that lesson recomputed clean. Opened lessons show " +
        "In Progress from this device's own record. The ID and the opened marks stay on this device; the ID " +
        "crosses only when you present it with a record for validation, which is what puts it on the chain.</div>" +
        "<div class=\"sl-note\">Your device's Node ID and its status are shown on the StegOS Node page: " +
        "<a href=\"https://stegverse.org/stegos-node/\">stegverse.org/stegos-node/</a>. The node itself is taught in " +
        "<a href=\"/stegarchitecture\">The StegArchitecture</a> and <a href=\"/device\">Device Continuity</a>, " +
        "and its name is examined in <a href=\"/name-is-not-the-node\">The Name Is Not the Node</a>.</div>";
      var main = document.querySelector("main");
      var firstCat = main ? main.querySelector("details.cat") : null;
      if (main && firstCat) main.insertBefore(bar, firstCat); else if (main) main.appendChild(bar);
      var input = document.getElementById("sl-node-input");
      input.value = node;
      document.getElementById("sl-node-set").addEventListener("click", function () {
        var v = clean(input.value);
        try { if (v) localStorage.setItem("sl-node", v); else localStorage.removeItem("sl-node"); } catch (e) {}
        window.location.href = v ? "/?node=" + encodeURIComponent(v) : "/";
      });
      var entries = document.querySelectorAll('a.lesson[href^="/"]');
      for (var i = 0; i < entries.length; i++) {
        var slug = entries[i].getAttribute("href").replace(/^\//, "").split("?")[0];
        var name = entries[i].querySelector(".name") || entries[i];
        name.appendChild(badgeEl(state(slug)));
      }
    } else {
      var slug = path.replace(/^\//, "");
      markOpened(slug);
      var h1 = document.querySelector("h1");
      if (h1 && !SKIP[slug]) {
        var p = document.createElement("p");
        p.className = "sl-standing";
        p.appendChild(document.createTextNode("Your standing for this lesson:"));
        p.appendChild(badgeEl(state(slug)));
        h1.parentNode.insertBefore(p, h1.nextSibling);
      }
    }
    carryNode();
  }
  function init() {
    var slug = window.location.pathname.replace(/\/$/, "").replace(/^\//, "");
    if (slug) markOpened(slug);
    if (!node) { applyBadges([]); return; }
    fetch("/badges.json?node=" + encodeURIComponent(node))
      .then(function (r) { return r.json(); })
      .then(function (d) { applyBadges(d.completed || []); })
      .catch(function () { applyBadges([]); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
