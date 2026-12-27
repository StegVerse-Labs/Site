/* StegLearn pay-as-you-go series - the entry act.
 *
 * Injected at serve time into series lesson pages (the files
 * themselves are the generator's; the served page carries this
 * act, the same carriage as badges.js). Starting a pay-as-you-go
 * lesson is an act in a live environment: the series is carried
 * out in live environments, and that is why starting a first
 * lesson adds the learner to the DevKV org.
 *
 * The act, in order: the first start under a Node ID records the
 * DevKV entitlement in the learner's own record on this device
 * (sl-entitlements-<Node ID>); then the KV build module is read
 * in, and its noteSeriesStart lands the membership - on the KV's
 * chain at this start act when a KV already stands, or at the
 * KV's creation, from the entitlement, when the start came
 * first. A later start changes nothing: the entitlement and the
 * membership are each written once.
 */
(function () {
  "use strict";
  var m = /^\/series\/([a-z0-9-]+)\/?$/.exec(window.location.pathname || "");
  if (!m || m[1] === "index") return;
  var slug = "series/" + m[1];
  function clean(id) {
    id = (id || "").trim();
    return /^[A-Za-z0-9._:-]{1,64}$/.test(id) ? id : "";
  }
  var node = "";
  var q = /[?&]node=([^&]+)/.exec(window.location.search || "");
  if (q) node = clean(decodeURIComponent(q[1]));
  try {
    if (node) localStorage.setItem("sl-node", node);
    else node = clean(localStorage.getItem("sl-node") || "");
  } catch (e) { node = node || ""; }
  if (!node) return;
  var key = "sl-entitlements-" + node;
  var ent = {};
  try { ent = JSON.parse(localStorage.getItem(key) || "{}") || {}; } catch (e) { ent = {}; }
  if (!ent.devkv) {
    ent.devkv = {
      slug: slug,
      at: new Date().toISOString().replace(/\.\d+Z$/, "Z"),
      why: "the pay-as-you-go lessons are carried out in live environments"
    };
    try { localStorage.setItem(key, JSON.stringify(ent)); } catch (e) {}
  }
  var s = document.createElement("script");
  s.src = "/kv-build.js?v=2";
  s.onload = function () {
    if (window.SLKV && window.SLKV.noteSeriesStart) {
      window.SLKV.noteSeriesStart(slug).catch(function () {});
    }
  };
  document.head.appendChild(s);
})();
