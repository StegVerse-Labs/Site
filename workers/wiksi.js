// WikSI Worker: serves the Site projection at wiksi.stegverse.org and runs
// the live door. Acts at the door reference the submitting NodeID, which is
// generated at the device's crossing at the front door; the door mints no
// NodeIDs and populates none. Live entries append to the published seed
// chains by the same appending mechanism as the anchor chain: append-only,
// hash-linked, grades carried on the entry.
const SEED = {
  corpus_head: "8e39e55fb97a7f53c0a1c113f49a7dd02d828cd407b929865b5a0523258ae207",
  topics: {
    "wiksi": { title: "WikSI", seed_count: 8, seed_head: "40e85ed9e82ec430728fc5ff7f76bce2ab3517dfbb5d06abf78c4abd561d3d08" },
    "governed-update": { title: "Governed update", seed_count: 3, seed_head: "8ba2ec0d516150670560b0399e5110a0d4517fdc2e0eeb13686aa473c4cdf5b6" },
    "derived-grade": { title: "Derived grade", seed_count: 3, seed_head: "293113c2f74bcf0cfd5757e7d0f6f4c1baef1dbd410a2db4a61cf69312c19c34" }
  }
};
const NODEID_RE = /^SV-NODE-[0-9a-f]{24}$/;
const GENESIS = "0".repeat(64);

const LANDING = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WikSI - a governed update interface for a knowledge corpus</title>
</head><body>
<h1>WikSI</h1>
<p>Pronounced whiksey. The projection is being prepared. See
<a href="https://github.com/StegVerse-Labs/WikSI">StegVerse-Labs/WikSI</a>.</p>
</body></html>`;

async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
function entryHash(prev, seq, ts, author, title, body) {
  return sha256hex(JSON.stringify([prev, seq, ts, author, title, body]));
}
function json(obj, status) {
  return new Response(JSON.stringify(obj, null, 1), {
    status: status || 200,
    headers: { "content-type": "application/json; charset=utf-8" }
  });
}
function nonAllow(predicate, detail) {
  return json({ disposition: "NON-ALLOW", failed_predicate: predicate, detail: detail || null }, 403);
}
async function getJSON(env, key, fallback) {
  const v = await env.WIKSI_STATE.get(key);
  return v ? JSON.parse(v) : fallback;
}
async function liveEntries(env, slug) {
  return getJSON(env, "wiksi:live:" + slug, []);
}
async function liveTopics(env) {
  return getJSON(env, "wiksi:topics-live", []);
}
async function founding(env) {
  return getJSON(env, "wiksi:founding", []);
}
async function allSlugs(env) {
  const lt = await liveTopics(env);
  return Object.keys(SEED.topics).concat(lt.map(t => t.slug));
}
async function topicHead(env, slug) {
  const live = await liveEntries(env, slug);
  if (live.length) return live[live.length - 1].hash;
  if (SEED.topics[slug]) return SEED.topics[slug].seed_head;
  const lt = await liveTopics(env);
  const t = lt.find(x => x.slug === slug);
  return t ? t.genesis_prev : GENESIS;
}
async function standing(env, nodeid) {
  const f = await founding(env);
  let proposals = 0, promoted = 0, examinations = 0;
  for (const slug of await allSlugs(env)) {
    for (const e of await liveEntries(env, slug)) {
      if (e.nodeid === nodeid) {
        proposals++;
        if (e.grade === "standing") promoted++;
      }
      if (e.promoted_by === nodeid) examinations++;
    }
  }
  const isFounding = f.includes(nodeid);
  let rung = 0, name = "Reader";
  if (NODEID_RE.test(nodeid || "")) { rung = 1; name = "Crossed: may propose edits at derived grade"; }
  if (promoted >= 1) { rung = 2; name = "Contributor: may propose topics"; }
  if (isFounding || promoted >= 3) { rung = 3; name = "Examiner: may examine and promote"; }
  return { nodeid: nodeid || null, rung, standing: name, founding: isFounding,
           counts: { proposals, promoted, examinations } };
}

const DOOR = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Door - WikSI</title>
<style>body{font-family:Georgia,serif;max-width:46rem;margin:2.5rem auto;padding:0 1.2rem;line-height:1.55;color:#111}
h1{font-size:1.9rem;border-bottom:1px solid #a2a9b1;padding-bottom:.3rem}
h2{font-size:1.3rem;border-bottom:1px solid #c8ccd1;padding-bottom:.2rem;margin-top:2rem}
a{color:#0645ad}.meta{color:#54595d;font-size:.92rem}.hash{font-family:monospace;font-size:.78rem;word-break:break-all}
.entry{border-left:3px solid #c8ccd1;padding:.2rem 0 .2rem .8rem;margin:.7rem 0}
.derived{border-left-color:#e0a800}.standing{border-left-color:#2a7d2a}
input,textarea,select{width:100%;margin:.3rem 0 .8rem;padding:.4rem;font-size:1rem}
button{font-size:1rem;padding:.35rem .9rem;cursor:pointer}pre{white-space:pre-wrap;font-size:.85rem}</style>
</head><body>
<p class="meta"><a href="index.html">WikSI</a></p>
<h1>The Door</h1>
<p>Every act at this door references the submitting NodeID. A NodeID is
generated at a device's crossing at the front door; this door mints none and
populates none. Editing works the way Wikipedia's editing works, with WikSI
as the interface: propose an edit under your NodeID, and it lands at derived
grade, labeled unexamined, until an examiner's act promotes it.</p>
<h2>The ladder</h2>
<p>Rung 1, Crossed: a NodeID presented in form may propose edits at derived
grade. Rung 2, Contributor: one promoted proposal; may propose topics, which
begin as forked segments from the corpus entry. Rung 3, Examiner: three
promoted proposals, or the founding record; may examine and promote, never
their own proposal. Standing is computed from the chain, never granted.</p>
<p><input id="sid" placeholder="SV-NODE-...">
<button onclick="lookup()">Look up standing</button></p>
<pre id="standing"></pre>
<h2>Live entries</h2>
<div id="live"></div>
<h2>Propose an edit</h2>
<p>NodeID <input id="p_node" placeholder="SV-NODE-...">
Topic <select id="p_slug"></select>
Section title <input id="p_title">
Text <textarea id="p_body" rows="5"></textarea>
<button onclick="propose()">Propose</button></p>
<pre id="p_out"></pre>
<h2>Propose a topic</h2>
<p>Contributor rung or above. NodeID <input id="t_node" placeholder="SV-NODE-...">
Topic title <input id="t_title">
Opening text <textarea id="t_body" rows="5"></textarea>
<button onclick="proposeTopic()">Propose topic</button></p>
<pre id="t_out"></pre>
<h2>Examine</h2>
<p>Examiner rung. Your NodeID <input id="e_node" placeholder="SV-NODE-...">
Topic <select id="e_slug"></select>
Entry hash <input id="e_hash">
Decision <select id="e_dec"><option value="promote">promote</option><option value="refuse">refuse</option></select>
Reason (required to refuse) <input id="e_reason">
<button onclick="examine()">Examine</button></p>
<pre id="e_out"></pre>
<script>
async function api(path, opts){ const r = await fetch(path, opts); return { status: r.status, body: await r.json() }; }
async function load(){
  const s = await api("/api/state");
  const slugs = s.body.topics.map(t => t.slug);
  for (const id of ["p_slug", "e_slug"]) {
    document.getElementById(id).innerHTML = slugs.map(x => "<option>" + x + "</option>").join("");
  }
  let html = "";
  for (const t of s.body.topics) {
    html += "<h3>" + t.title + " (" + t.slug + ")</h3>";
    if (!t.live.length) html += "<p class='meta'>No live entries yet. Seed head <span class='hash'>" + (t.seed_head || t.genesis_prev || "") + "</span></p>";
    for (const e of t.live) {
      html += "<div class='entry " + e.grade + "'><strong>" + e.title + "</strong> <span class='meta'>seq " + e.seq + ", " + e.grade + ", by <span class='hash'>" + e.nodeid + "</span></span><br>" + e.body + "<br><span class='hash'>" + e.hash + "</span></div>";
    }
  }
  document.getElementById("live").innerHTML = html;
}
async function lookup(){
  const id = document.getElementById("sid").value.trim();
  const r = await api("/api/standing?nodeid=" + encodeURIComponent(id));
  document.getElementById("standing").textContent = JSON.stringify(r.body, null, 1);
}
async function propose(){
  const r = await api("/api/propose", { method: "POST", headers: {"content-type": "application/json"},
    body: JSON.stringify({ nodeid: p_node.value.trim(), slug: p_slug.value, title: p_title.value, body: p_body.value }) });
  document.getElementById("p_out").textContent = JSON.stringify(r.body, null, 1);
  load();
}
async function proposeTopic(){
  const r = await api("/api/propose-topic", { method: "POST", headers: {"content-type": "application/json"},
    body: JSON.stringify({ nodeid: t_node.value.trim(), title: t_title.value, body: t_body.value }) });
  document.getElementById("t_out").textContent = JSON.stringify(r.body, null, 1);
  load();
}
async function examine(){
  const r = await api("/api/examine", { method: "POST", headers: {"content-type": "application/json"},
    body: JSON.stringify({ nodeid: e_node.value.trim(), slug: e_slug.value, hash: e_hash.value.trim(), decision: e_dec.value, reason: e_reason.value }) });
  document.getElementById("e_out").textContent = JSON.stringify(r.body, null, 1);
  load();
}
load();
</script>
</body></html>`;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;

    if (path === "/door") {
      return new Response(DOOR, { headers: { "content-type": "text/html; charset=utf-8" } });
    }
    if (path === "/api/state") {
      const topics = [];
      for (const slug of Object.keys(SEED.topics)) {
        topics.push({ slug, title: SEED.topics[slug].title, seed_head: SEED.topics[slug].seed_head,
                      live: await liveEntries(env, slug) });
      }
      for (const t of await liveTopics(env)) {
        topics.push({ slug: t.slug, title: t.title, genesis_prev: t.genesis_prev,
                      live: await liveEntries(env, t.slug) });
      }
      return json({ corpus_head: SEED.corpus_head, founding_seated: (await founding(env)).length > 0, topics });
    }
    if (path === "/api/standing") {
      return json(await standing(env, url.searchParams.get("nodeid")));
    }
    if (path === "/api/propose" && request.method === "POST") {
      const b = await request.json().catch(() => ({}));
      if (!NODEID_RE.test(b.nodeid || "")) return nonAllow("NODEID_FORM", "The act must reference a submitting NodeID of the form SV-NODE-<24 hex>.");
      const slugs = await allSlugs(env);
      if (!slugs.includes(b.slug)) return nonAllow("TOPIC_NOT_FOUND", b.slug || null);
      if (!b.title || !b.body) return nonAllow("CONTENT_MISSING", "A proposal carries a section title and text.");
      if (b.body.length > 4000) return nonAllow("CONTENT_TOO_LONG", "4000 characters at this door.");
      const live = await liveEntries(env, b.slug);
      const seedCount = SEED.topics[b.slug] ? SEED.topics[b.slug].seed_count : 0;
      const seq = seedCount + live.length + 1;
      const prev = await topicHead(env, b.slug);
      const ts = new Date().toISOString();
      const hash = await entryHash(prev, seq, ts, b.nodeid, b.title, b.body);
      const entry = { seq, timestamp: ts, nodeid: b.nodeid, title: b.title, body: b.body,
                      hash, grade: "derived", promoted_by: null, promotion_hash: null };
      live.push(entry);
      await env.WIKSI_STATE.put("wiksi:live:" + b.slug, JSON.stringify(live));
      return json({ disposition: "ALLOW", grade: "derived", slug: b.slug, seq, hash,
                    note: "Landed at derived grade. Standing comes only by an examiner's act." });
    }
    if (path === "/api/propose-topic" && request.method === "POST") {
      const b = await request.json().catch(() => ({}));
      if (!NODEID_RE.test(b.nodeid || "")) return nonAllow("NODEID_FORM", "The act must reference a submitting NodeID of the form SV-NODE-<24 hex>.");
      const st = await standing(env, b.nodeid);
      if (st.rung < 2) return nonAllow("RUNG", "Topic proposals require the Contributor rung: one promoted proposal. Current standing: " + st.standing);
      if (!b.title || !b.body) return nonAllow("CONTENT_MISSING", "A topic proposal carries a title and opening text.");
      const slug = b.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
      const slugs = await allSlugs(env);
      if (!slug || slugs.includes(slug)) return nonAllow("TOPIC_EXISTS_OR_UNFORMED", slug || null);
      const lt = await liveTopics(env);
      lt.push({ slug, title: b.title, genesis_prev: SEED.corpus_head, proposed_by: b.nodeid });
      await env.WIKSI_STATE.put("wiksi:topics-live", JSON.stringify(lt));
      const ts = new Date().toISOString();
      const hash = await entryHash(SEED.corpus_head, 1, ts, b.nodeid, b.title, b.body);
      const entry = { seq: 1, timestamp: ts, nodeid: b.nodeid, title: b.title, body: b.body,
                      hash, grade: "derived", promoted_by: null, promotion_hash: null };
      await env.WIKSI_STATE.put("wiksi:live:" + slug, JSON.stringify([entry]));
      return json({ disposition: "ALLOW", grade: "derived", slug, seq: 1, hash,
                    forked_from: SEED.corpus_head,
                    note: "Topic begun as a forked segment from the corpus entry, at derived grade." });
    }
    if (path === "/api/examine" && request.method === "POST") {
      const b = await request.json().catch(() => ({}));
      if (!NODEID_RE.test(b.nodeid || "")) return nonAllow("NODEID_FORM", "The act must reference a submitting NodeID of the form SV-NODE-<24 hex>.");
      const st = await standing(env, b.nodeid);
      if (st.rung < 3) return nonAllow("RUNG", "Examination requires the Examiner rung. Current standing: " + st.standing);
      const live = await liveEntries(env, b.slug);
      const entry = live.find(e => e.hash === b.hash);
      if (!entry) return nonAllow("ENTRY_NOT_FOUND", b.hash || null);
      if (entry.nodeid === b.nodeid) return nonAllow("SAME_HAND", "An author does not determine their own matter.");
      if (entry.grade === "standing") return nonAllow("ALREADY_STANDING", entry.hash);
      const ts = new Date().toISOString();
      if (b.decision === "promote") {
        entry.grade = "standing";
        entry.promoted_by = b.nodeid;
        entry.examined_at = ts;
        entry.promotion_hash = await sha256hex(JSON.stringify([entry.hash, b.nodeid, "promote", ts]));
        await env.WIKSI_STATE.put("wiksi:live:" + b.slug, JSON.stringify(live));
        return json({ disposition: "ALLOW", act: "promotion", slug: b.slug, hash: entry.hash,
                      promotion_hash: entry.promotion_hash });
      }
      if (b.decision === "refuse") {
        if (!b.reason) return nonAllow("REASON_REQUIRED", "A refusal names the missing fact.");
        entry.refused_by = b.nodeid;
        entry.refusal_reason = b.reason;
        entry.refused_at = ts;
        entry.refusal_hash = await sha256hex(JSON.stringify([entry.hash, b.nodeid, "refuse", b.reason, ts]));
        await env.WIKSI_STATE.put("wiksi:live:" + b.slug, JSON.stringify(live));
        return json({ disposition: "ALLOW", act: "refusal", slug: b.slug, hash: entry.hash,
                      refusal_hash: entry.refusal_hash, reason: b.reason });
      }
      return nonAllow("DECISION_FORM", "promote or refuse.");
    }

    // The published projection, as before.
    const origin = "https://stegverse.org/wiksi" + path + url.search;
    try {
      const r = await fetch(origin, { method: request.method });
      if (r.status === 200) {
        const h = new Headers(r.headers);
        h.set("x-wiksi-projection", "site");
        return new Response(r.body, { status: 200, headers: h });
      }
    } catch (e) { /* fall through to the held face */ }
    if (path === "/" || path === "") {
      return new Response(LANDING, { status: 200, headers: { "content-type": "text/html; charset=utf-8", "x-wiksi-projection": "held" } });
    }
    return new Response("Not found. The WikSI projection has not landed at this path yet.\n",
      { status: 404, headers: { "content-type": "text/plain; charset=utf-8" } });
  }
};
