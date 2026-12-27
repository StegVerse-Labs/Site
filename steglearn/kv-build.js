/* StegLearn — the learner's KV build.
 *
 * The KV in its simplest form, built by the learner, stage by stage,
 * in the same device space the badges already use (localStorage,
 * keyed under the learner's Node ID). Nothing is installed and
 * nothing is uploaded: the KV is a hash-chained record in the
 * construction the lessons teach (each entry's hash is the SHA-256
 * of the previous entry's hash, a newline, and the entry's
 * canonical line; the genesis entry's previous hash is 64 zeros),
 * a content store by digest, key material, a vault compartment,
 * and contacts folded from the chain. Every stage act appends to
 * the KV's own chain, so the KV's standing folds from its own
 * record and replays clean.
 *
 * The build is a dependency graph, not one line: each component
 * declares its own prerequisites, a stage whose prerequisites do
 * not stand does not fire, and a route is a set of components
 * closed under prerequisites — viable exactly when everything it
 * requires stands. This spine is the BYOC build in StegLearn form:
 * the chain lives in the learner's own KV, under their own
 * credentials, on their own device. StegVerse sells only the
 * graded determination on its rails.
 */
(function () {
  "use strict";
  var GENESIS = "0000000000000000000000000000000000000000000000000000000000000000";

  /* The orgs (Rigel, 2026-12-16): standing org nodes, each a
   * contact like any other, each with its commons chain on the
   * StegApp face, read and posted to over the orgs' public routes.
   * All are orgs from which the user accepted their App build, so
   * membership follows the door and the act that built the KV:
   * StegVerseKV is every KV user's org, its membership among the
   * first acts a new KV's chain ever takes; StegLearnKV is the
   * org for all learners that build their KV install with
   * Messenger, its membership landing when Messaging (component
   * 10) stages in the KV; DevKV is added automatically when a
   * learner starts their first pay-as-you-go lesson, because the
   * pay-as-you-go lessons are carried out in live environments -
   * its membership lands at that start act, or at the KV's
   * creation when the start came first and the entitlement stood
   * in the learner record. Each org contact folds from its
   * membership act, the way StegVerseKV's always has. */
  var ORG_ID = "StegVerseKV";
  var LEARN_ORG_ID = "StegLearnKV";
  var DEV_ORG_ID = "DevKV";
  var FOUNDER_ORG_ID = "FounderKV";
  var ORG_IDS = [ORG_ID, LEARN_ORG_ID, DEV_ORG_ID, FOUNDER_ORG_ID];
  var ORG_BASE = "https://stegapp.stegverse.org";
  var ORG_LINES = {
    "StegVerseKV": "the commons org - every KV user's standing contact",
    "StegLearnKV": "the learners' org - the KV installs built with Messenger",
    "DevKV": "the pay-as-you-go org - the lessons are carried out in live environments",
    "FounderKV": "the founders' org - deployed by attribution receipt, and gated by its verification"
  };
  var ORG_BLURBS = {
    "StegVerseKV": "The org you are a member of from your KV's creation. Its chain is read from the org's public route at this moment; posts to the org are visible to all members.",
    "StegLearnKV": "The org for all learners that build their KV install with Messenger. You are a member because Messaging is staged in your KV; the membership stands on your chain from that act, and the org stands here like any other contact.",
    "DevKV": "The org added when you started your first pay-as-you-go lesson, because the pay-as-you-go lessons are carried out in live environments. It stands in your contacts from that start, like any other contact.",
    "FounderKV": "The gated org: membership is deployed by on-chain attribution receipt - attributed at more than one location, verified on the FounderKV chain - and the commons serves only a verified member. Your membership stands in this KV from the act that presented the name your attributions stand under and the gate served it. On this org your posts carry that name as their author, the identity the gate knows."
  };

  /* Membership labels (Rigel, 2026-12-16): for any group of
   * which a user is a member, that group's label is AVAILABLE
   * on any of their messages - available, never automatic;
   * carrying it is the author's option, per message, and the
   * default is none. A carried label rides in the act's refs,
   * naming the membership act it rests on (here, the
   * org_membership entry on this KV's own chain: its sequence
   * and its hash), so the label is verifiable from the record,
   * not a display string. Until now attributions stood on
   * chains for examiners to verify; the label is the first
   * attribution a user can themselves display, and it renders
   * FIRST, beside the author's name, ahead of any other
   * attribution display. FounderKV's label text is 'Founder'
   * (Rigel's word), resting on the attribution receipts
   * themselves; every other group's label is its own name. */
  var LABEL_TEXT = { "FounderKV": "Founder" };
  function labelText(orgId) { return LABEL_TEXT[orgId] || orgId; }
  function availableLabels(kv) {
    if (!kv) return [];
    return ORG_IDS.filter(function (id) { return membershipStands(kv, id); })
      .map(function (id) {
        var e = membershipEntry(kv, id);
        return { org: id, label: labelText(id), seq: e.seq, receipt: e.hash };
      });
  }
  function labelEntriesFor(kv, orgIds) {
    /* The carriage form of the labels an author chose: one
     * entry per chosen org whose membership stands in this KV,
     * naming the membership act it rests on. A chosen org with
     * no standing membership contributes nothing - a label is
     * carried only on a standing membership. */
    var out = [];
    (orgIds || []).forEach(function (id) {
      var e = membershipEntry(kv, id);
      if (!e) return;
      var entry = { org: id, label: labelText(id), basis: "author_chain",
        membership_act: "org_membership", membership_seq: e.seq,
        membership_receipt: e.hash };
      if (e.refs && e.refs.member_name) entry.member = e.refs.member_name;
      out.push(entry);
    });
    return out;
  }
  function labelStandsLocally(kv, lb) {
    /* A carried label verified against this KV's own chain -
     * the record as presented on this device: the membership
     * entry it names stands here, with the hash it names. */
    if (!kv || !lb || !lb.org) return false;
    if (lb.label !== labelText(lb.org)) return false;
    var e = membershipEntry(kv, lb.org);
    return !!e && e.hash === lb.membership_receipt;
  }

  /* ---------------- identity and storage ---------------- */

  function clean(id) {
    id = (id || "").trim();
    return /^[A-Za-z0-9._:-]{1,64}$/.test(id) ? id : "";
  }
  function storage() {
    try { return window.localStorage || localStorage; } catch (e) { return null; }
  }
  function nodeId() {
    var m = /[?&]node=([^&]+)/.exec((window.location && window.location.search) || "");
    var n = m ? clean(decodeURIComponent(m[1])) : "";
    var st = storage();
    if (n) { if (st) try { st.setItem("sl-node", n); } catch (e) {} return n; }
    if (st) { try { n = clean(st.getItem("sl-node") || ""); } catch (e) { n = ""; } }
    return n;
  }
  function kvKey(node) { return "sl-kv-" + node; }

  function emptyContainer(node) {
    return { v: 1, node: node, created: null, chain: [], content: {}, keys: null, vault: { sealed: {} } };
  }
  function loadKV() {
    var node = nodeId();
    if (!node) return null;
    var st = storage();
    if (!st) return null;
    var raw = null;
    try { raw = st.getItem(kvKey(node)); } catch (e) { raw = null; }
    if (!raw) return emptyContainer(node);
    try {
      var kv = JSON.parse(raw);
      if (!kv || !Array.isArray(kv.chain)) return emptyContainer(node);
      kv.content = kv.content || {};
      kv.vault = kv.vault || { sealed: {} };
      if (!("keys" in kv)) kv.keys = null;
      return kv;
    } catch (e) { return emptyContainer(node); }
  }
  function saveKV(kv) {
    var st = storage();
    if (!st) throw new Error("This device offers no storage the KV can stand in.");
    st.setItem(kvKey(kv.node), JSON.stringify(kv));
  }

  /* ---------------- canonical form and hashes ---------------- */

  function canonical(x) {
    if (x === null || typeof x !== "object") return JSON.stringify(x);
    if (Array.isArray(x)) return "[" + x.map(canonical).join(",") + "]";
    var keys = Object.keys(x).sort();
    var parts = [];
    for (var i = 0; i < keys.length; i++) parts.push(JSON.stringify(keys[i]) + ":" + canonical(x[keys[i]]));
    return "{" + parts.join(",") + "}";
  }
  function sha256hex(data) {
    var bytes = typeof data === "string" ? new TextEncoder().encode(data) : data;
    return crypto.subtle.digest("SHA-256", bytes).then(function (buf) {
      var arr = new Uint8Array(buf), out = "";
      for (var i = 0; i < arr.length; i++) out += arr[i].toString(16).padStart(2, "0");
      return out;
    });
  }
  function b64url(bytes) {
    var bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function nowTs() { return new Date().toISOString().replace(/\.\d+Z$/, "Z"); }

  function entryHash(prev, entry) {
    var bare = {};
    Object.keys(entry).forEach(function (k) { if (k !== "hash") bare[k] = entry[k]; });
    return sha256hex(prev + "\n" + canonical(bare));
  }

  /* ---------------- the chain ---------------- */

  function appendActRaw(kv, act, refs) {
    var prev = kv.chain.length ? kv.chain[kv.chain.length - 1].hash : GENESIS;
    var entry = { seq: kv.chain.length + 1, ts: nowTs(), act: act, refs: refs || {}, prev: prev };
    return entryHash(prev, entry).then(function (h) {
      entry.hash = h;
      kv.chain.push(entry);
      if (!kv.created) kv.created = entry.ts;
      saveKV(kv);
      return entry;
    });
  }
  /* ---------------- org memberships ---------------- */

  function membershipEntry(kv, orgId) {
    for (var i = 0; i < kv.chain.length; i++) {
      var e = kv.chain[i];
      if (e.act === "org_membership" && e.refs && e.refs.org === orgId) return e;
    }
    return null;
  }
  function membershipStands(kv, orgId) { return !!membershipEntry(kv, orgId); }
  function membershipRefs(orgId, node) {
    if (orgId === LEARN_ORG_ID) return {
      org: LEARN_ORG_ID,
      form: "automatic membership: this KV install stands with Messenger - Messaging (component 10) is staged in this KV, and the membership stands from that act",
      door: "StegLearn",
      trigger: "component 10 (Messaging) staged"
    };
    if (orgId === DEV_ORG_ID) {
      var ent = devKVEntitlement(node) || {};
      return {
        org: DEV_ORG_ID,
        form: "automatic membership: added at the start of this learner's first pay-as-you-go lesson, because the pay-as-you-go lessons are carried out in live environments",
        door: "StegLearn",
        trigger: "the first pay-as-you-go lesson started",
        series: ent.slug || "",
        series_started_at: ent.at || ""
      };
    }
    return {
      org: ORG_ID,
      form: "automatic membership: every KV user is a member of the StegVerseKV org, and the membership stands from the KV's creation",
      door: "StegLearn"
    };
  }

  /* ---------------- the learner record: entitlements ----------------
   * What stands for the learner beyond the KV itself, on this
   * device, keyed under the Node ID: tonight, the DevKV
   * entitlement - the record that a first pay-as-you-go lesson
   * was started. It is what the DevKV membership lands from when
   * no KV stood at the start: the entitlement stands in the
   * record, and the membership act lands when the KV exists. */
  function entKey(node) { return "sl-entitlements-" + node; }
  function readEntitlements(node) {
    var st = storage();
    if (!st || !node) return {};
    try { return JSON.parse(st.getItem(entKey(node)) || "{}") || {}; } catch (e) { return {}; }
  }
  function writeEntitlements(node, ent) {
    var st = storage();
    if (!st || !node) return;
    try { st.setItem(entKey(node), JSON.stringify(ent)); } catch (e) {}
  }
  function devKVEntitlement(node) {
    var ent = readEntitlements(node);
    return (ent && ent.devkv) || null;
  }
  function noteSeriesStart(slug) {
    /* The series entry act, from the KV side: a learner starting
     * a pay-as-you-go lesson. The first start records the DevKV
     * entitlement in the learner record; when a KV already stands,
     * the membership lands here, at the start act; when none
     * stands yet, it lands at the KV's creation, from the
     * entitlement, in the birth membership sequence. A later start
     * changes nothing - the membership is written once. */
    var node = nodeId();
    if (!node) return Promise.resolve({ ok: false, landed: false, determination: "No Node ID stands on this device, so the start cannot be recorded. Set your Node ID on the StegLearn index first." });
    var ent = readEntitlements(node);
    var first = !ent.devkv;
    if (first) {
      ent.devkv = { slug: slug || "", at: nowTs(), why: "the pay-as-you-go lessons are carried out in live environments" };
      writeEntitlements(node, ent);
    }
    var kv = loadKV();
    if (kv && kv.chain.length && !membershipStands(kv, DEV_ORG_ID)) {
      return appendAct(kv, "org_membership", membershipRefs(DEV_ORG_ID, node)).then(function (entry) {
        return { ok: true, first: first, landed: true, entry: entry };
      });
    }
    return Promise.resolve({ ok: true, first: first, landed: false });
  }

  function appendMembershipsAtBirth(kv) {
    /* The membership sequence a new KV is born into, in order:
     * StegVerseKV, every KV user's org; then DevKV, when the
     * learner record carries the entitlement - a first
     * pay-as-you-go lesson started before this KV stood, and the
     * membership lands here, at the KV's creation, in the same
     * sequence. StegLearnKV is not a birth membership: it lands
     * when Messaging stages. */
    var p = appendActRaw(kv, "org_membership", membershipRefs(ORG_ID, kv.node));
    if (devKVEntitlement(kv.node)) {
      p = p.then(function () {
        return appendActRaw(kv, "org_membership", membershipRefs(DEV_ORG_ID, kv.node));
      });
    }
    return p;
  }
  function appendAct(kv, act, refs) {
    /* A KV is born a member: the birth membership sequence is
     * the first thing a new KV's chain ever takes, so the org
     * contacts stand in the KV from its creation. A KV whose
     * chain already stands keeps its own record - a membership
     * is not written back into a chain that was born before it;
     * it lands on the chain's next relevant act instead. */
    if (kv.chain.length === 0) {
      return appendMembershipsAtBirth(kv).then(function () {
        if (act === "org_membership" && refs && refs.org && membershipStands(kv, refs.org)) {
          return membershipEntry(kv, refs.org);
        }
        return appendActRaw(kv, act, refs);
      });
    }
    return appendActRaw(kv, act, refs);
  }
  function ensureLearnOrg(kv) {
    /* StegLearnKV membership lands when Messaging (component 10)
     * stands staged in the KV, by whichever act staged it: the
     * stage act itself, the first message, or the first post.
     * Idempotent - a membership that stands is not written twice -
     * and on a KV born before this org stood, it lands on the
     * next messaging act, that store's next relevant act. */
    kv = kv || loadKV();
    if (!kv || !kv.chain.length || membershipStands(kv, LEARN_ORG_ID)) return Promise.resolve(null);
    if (!stageEntryOf(kv, "10")) return Promise.resolve(null);
    return appendAct(kv, "org_membership", membershipRefs(LEARN_ORG_ID, kv.node));
  }
  function replayChain(chain) {
    var prev = GENESIS, chainP = Promise.resolve({ ok: true, checked: 0, head: GENESIS, firstBad: null });
    chain.forEach(function (entry, idx) {
      chainP = chainP.then(function (res) {
        if (!res.ok) return res;
        if (entry.prev !== prev) return { ok: false, checked: idx, head: prev, firstBad: entry.seq, why: "prev does not name the entry before it" };
        return entryHash(prev, entry).then(function (h) {
          if (h !== entry.hash) return { ok: false, checked: idx, head: prev, firstBad: entry.seq, why: "hash does not recompute" };
          prev = entry.hash;
          return { ok: true, checked: idx + 1, head: prev, firstBad: null };
        });
      });
    });
    return chainP;
  }
  function headOf(kv) { return kv.chain.length ? kv.chain[kv.chain.length - 1].hash : GENESIS; }

  /* ---------------- content, keys, vault, contacts ---------------- */

  function storeContent(kv, text) {
    return sha256hex(text).then(function (digest) {
      if (!kv.content[digest]) {
        var bytes = new TextEncoder().encode(text).length;
        kv.content[digest] = bytes <= 100000
          ? { enc: "utf8", data: text, bytes: bytes }
          : { enc: "digest-only", data: "", bytes: bytes };
        saveKV(kv);
      }
      return digest;
    });
  }
  function generateKeys(kv) {
    return crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]).then(function (kp) {
      return Promise.all([
        crypto.subtle.exportKey("jwk", kp.publicKey),
        crypto.subtle.exportKey("jwk", kp.privateKey),
        crypto.subtle.exportKey("raw", kp.publicKey)
      ]).then(function (r) {
        var raw = new Uint8Array(r[2]);
        return sha256hex(raw).then(function (fp) {
          kv.keys = { algo: "ECDSA P-256", pubJwk: r[0], privJwk: r[1], pubRawB64Url: b64url(raw), fingerprint: fp };
          saveKV(kv);
          return kv.keys;
        });
      });
    });
  }
  function importPub(kv) {
    return crypto.subtle.importKey("jwk", kv.keys.pubJwk, { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"]);
  }
  function importPriv(kv) {
    return crypto.subtle.importKey("jwk", kv.keys.privJwk, { name: "ECDSA", namedCurve: "P-256" }, true, ["sign"]);
  }
  function signText(kv, text) {
    return importPriv(kv).then(function (priv) {
      return crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, priv, new TextEncoder().encode(text));
    }).then(function (sig) { return b64url(new Uint8Array(sig)); });
  }
  function verifyText(kv, text, sigB64) {
    return importPub(kv).then(function (pub) {
      var s = sigB64.replace(/-/g, "+").replace(/_/g, "/");
      while (s.length % 4) s += "=";
      var bin = atob(s), bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, pub, bytes, new TextEncoder().encode(text));
    });
  }
  function contactsOf(kv) {
    var out = [];
    kv.chain.forEach(function (e) {
      if (e.act === "org_membership" && e.refs && e.refs.org) out.push({ name: e.refs.org, address: e.refs.org, org: ORG_LINES[e.refs.org] || "a commons org", seq: e.seq });
      if (e.act === "contact_add" && e.refs && e.refs.address) out.push({ name: e.refs.name || e.refs.address, address: e.refs.address, seq: e.seq });
    });
    return out;
  }
  function stageEntryOf(kv, key) {
    for (var i = 0; i < kv.chain.length; i++) {
      var e = kv.chain[i];
      if (e.act === "kv_stage" && e.refs && e.refs.stage === key) return e;
    }
    return null;
  }

  /* ---------------- the component graph ---------------- */
  /* Each component declares its own prerequisites. A route is a
   * set of components closed under these prerequisites. */

  var COMPONENTS = {
    "1": { n: 1, slug: "hash-check", title: "The Hash", req: [] },
    "2": { n: 2, slug: "chain-builder", title: "The Chain", req: ["1"] },
    "3": { n: 3, slug: "replay-bench", title: "Replay", req: ["2"] },
    "4": { n: 4, slug: "divergence-finder", title: "The Pair", req: ["3"] },
    "5": { n: 5, slug: "signing-bench", title: "The Signature", req: ["2"] },
    "6": { n: 6, slug: "anchor-desk", title: "The Anchor", req: ["2"] },
    "7": { n: 7, slug: "crossing-bench", title: "The Receipt", req: ["2"] },
    "8": { n: 8, slug: "determination-desk", title: "The Determination", req: ["7"] },
    "9": { n: 9, slug: "kv-assistant-capability", title: "The KV Assistant", req: ["4", "5", "6", "8"] },
    "skap": { key: "skap", slug: null, title: "SKAP — the vault", req: ["3", "5"] },
    "interlacing": { key: "interlacing", slug: "messaging-interlacing", title: "The Interlacing capability", req: ["6", "7"] },
    "10": { n: 10, slug: "messaging-interlacing", title: "Messaging", req: ["interlacing"] },
    "eos": { n: 11, key: "eos", slug: "eos-app", title: "EOS — your ecosystem chat", req: ["9"] },
    "stegws": { n: 12, key: "stegws", slug: "workspace-capability", title: "StegWS — your workspace", req: ["2"] }
  };
  var ORDER = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "skap", "interlacing", "10", "eos", "stegws"];
  var ROUTES = {
    "skap-messaging": {
      name: "SKAP + Messaging",
      line: "The minimal route: the minimal KV components SKAP requires, SKAP itself, the interlacing capability, and messaging. The standalone-SKAP form: SKAP requires only the minimal KV package, and this route never asks for the Assistant or the continuation stages.",
      components: ["1", "2", "3", "5", "6", "7", "skap", "interlacing", "10"]
    },
    "full": {
      name: "The Full Build",
      line: "Every component: the KV, the Assistant, SKAP, the interlacing capability, messaging, and then EOS and StegWS — the same form, built the same staged way over the KV this build raises. EOS and StegWS are one form at two faces: the chat over the KV, and the workspace over the KV.",
      components: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "skap", "interlacing", "10", "eos", "stegws"]
    }
  };
  function closureOf(keys) {
    var seen = {}, out = [];
    function visit(k) {
      if (seen[k]) return;
      seen[k] = 1;
      (COMPONENTS[k].req || []).forEach(visit);
      out.push(k);
    }
    keys.forEach(visit);
    return out;
  }
  function missingFor(kv, key) {
    if (!kv) return closureOf([key]);
    return COMPONENTS[key].req.filter(function (r) { return !stageEntryOf(kv, r); });
  }
  function determinationFor(kv, key) {
    var c = COMPONENTS[key];
    if (!nodeId()) return { ok: false, missing: closureOf([key]), text: "No Node ID stands on this device, so no KV can be read or built. Set your Node ID on the StegLearn index first; the KV is keyed under it and lives nowhere else." };
    var missing = missingFor(kv, key);
    if (!missing.length) return { ok: true, missing: [] };
    if (!kv || !kv.chain.length) return { ok: false, missing: missing, text: c.title + " does not stand yet: your KV does not stand yet. The build begins at Stage 1, The Hash, where your KV's chain is born." };
    var names = missing.map(function (k) {
      var m = COMPONENTS[k];
      return "Stage " + (m.n || "") + " " + m.title + (m.slug ? " (/" + m.slug + ")" : "");
    });
    return { ok: false, missing: missing, text: c.title + " does not stand yet: it stands on " + names.join(" and ") + ", which " + (missing.length === 1 ? "is" : "are") + " not staged in your KV. A stage whose prerequisites do not stand does not fire; build the missing stage first." };
  }
  function routeStanding(kv, routeKey) {
    var route = ROUTES[routeKey];
    var missing = route.components.filter(function (k) { return !kv || !stageEntryOf(kv, k); });
    return { route: route, missing: missing, viable: missing.length === 0 };
  }

  /* ---------------- the stage acts ---------------- */

  function dualReceipt(crossingId, holder) {
    return sha256hex("dual receipt\n" + crossingId + "\n" + holder);
  }
  function crossingBody(kv, counterparty) {
    return { from: kv.node, to: counterparty, at: nowTs(), head: headOf(kv) };
  }

  var GATHER = {
    "1": function (kv) {
      var t = document.getElementById("textInput"), s = document.getElementById("textSha");
      var text = t ? t.value : "", sha = s ? s.textContent.trim() : "";
      if (!text || !/^[0-9a-f]{64}$/.test(sha)) {
        return Promise.reject({ determination: "The stage act stores what the exercise produced, and the exercise has produced nothing yet: type a sentence in section 1 of this lesson and let its SHA-256 compute, then stage it here." });
      }
      return storeContent(kv, text).then(function (digest) {
        if (digest !== sha) return Promise.reject({ determination: "The digest your KV computes does not match the one the lesson computed. The stage does not fire on a mismatch." });
        return { digest: digest, bytes: new TextEncoder().encode(text).length, source: "the Hash Check exercise" };
      });
    },
    "2": function (kv) {
      return Promise.resolve({ continues: "the KV chain", entries_before: kv.chain.length, form: "the construction the Chain Builder teaches: each entry sealed to the entry before it" });
    },
    "3": function (kv) {
      return replayChain(kv.chain).then(function (r) {
        if (!r.ok) return Promise.reject({ determination: "Your KV's chain does not replay clean: entry " + r.firstBad + " — " + r.why + ". The replay stage records a check that passes; a chain that does not recompute is named here, not staged over." });
        return { checked: r.checked, head: r.head, verdict: "MATCH" };
      });
    },
    "4": function (kv) {
      return replayChain(kv.chain).then(function (r) {
        var firstDiv = null;
        if (!r.ok) firstDiv = r.firstBad;
        return { compared: kv.chain.length, copies: "the chain as stored, and the chain as recomputed from its own fields", first_divergence: firstDiv, head: headOf(kv), verdict: firstDiv === null ? "the copies agree at every entry" : "the copies part at entry " + firstDiv };
      });
    },
    "5": function (kv) {
      var head = headOf(kv);
      return generateKeys(kv).then(function (keys) {
        return signText(kv, head).then(function (sig) {
          return verifyText(kv, head, sig).then(function (ok) {
            return { fingerprint: keys.fingerprint, algo: keys.algo, public_key: keys.pubRawB64Url, head_signed: head, signature: sig, signature_verified: !!ok };
          });
        });
      });
    },
    "6": function (kv) {
      return Promise.resolve({ anchored_head: headOf(kv), placed_in: "your own anchor chain, in this KV", bridge: "the StegVerse Anchor Chain, reached by connection through the anchor service; what crosses is the head digest alone" });
    },
    "7": function (kv) {
      var inp = document.getElementById("slkv-counterparty");
      var counterparty = (inp && inp.value.trim()) || "the witness";
      var body = crossingBody(kv, counterparty);
      return sha256hex(canonical(body)).then(function (cid) {
        return Promise.all([dualReceipt(cid, kv.node), dualReceipt(cid, counterparty)]).then(function (rr) {
          return { crossing: cid, body: body, counterparty: counterparty, receipt_yours: rr[0], receipt_theirs: rr[1] };
        });
      });
    },
    "8": function (kv) {
      var x = stageEntryOf(kv, "7");
      if (!x) return Promise.reject({ determination: "No crossing stands in your KV to determine. Stage 7 performs it." });
      var body = x.refs.body;
      return sha256hex(canonical(body)).then(function (cid) {
        return Promise.all([dualReceipt(cid, kv.node), dualReceipt(cid, body.to)]).then(function (rr) {
          var pairOk = cid === x.refs.crossing && rr[0] === x.refs.receipt_yours && rr[1] === x.refs.receipt_theirs;
          return { crossing_act: x.seq, crossing: x.refs.crossing, receipts_recomputed: 2, pair_complete: pairOk, disposition: pairOk ? "ALLOW — the pair recomputes clean from your KV's record; both receipts stand, one in each custody" : "NON-ALLOW — the crossing's receipts do not recompute from your KV's record" };
        });
      });
    },
    "9": function (kv) {
      return Promise.resolve({ assistant: "KV Assistant", scope: "this KV only", answers_over: ["chain standing and head", "contents by digest", "determinations", "stage standing", "contacts", "the signing key's fingerprint", "the anchor"] });
    },
    "skap": function (kv) {
      var inp = document.getElementById("slkv-vault-secret");
      var secret = inp ? inp.value : "";
      if (!secret) return Promise.reject({ determination: "The vault seals what you give it, and nothing has been given: type a value to seal in the vault field first. In this local form the sealed value stays in the vault compartment of your own container, on this device; its digest is what the chain records." });
      return sha256hex(secret).then(function (digest) {
        kv.vault.sealed[digest] = { enc: "utf8", data: secret, sealed_at: nowTs() };
        saveKV(kv);
        return { vault: "SKAP compartment installed in this KV", sealed_digest: digest, form: "the local form: the vault over your own KV. SKAP's governed release into the ecosystem is the native form, reached by connection, not built here." };
      });
    },
    "eos": function (kv) {
      return Promise.resolve({ surface: "EOS — the ecosystem chat over this KV", answers_via: "the KV Assistant, over this KV's record only", form: "the local form: your chat surface over your own KV, in your browser space, nothing installed. The hosted EOS is the native form, reached by connection; it is not built here." });
    },
    "stegws": function (kv) {
      return Promise.resolve({ surface: "StegWS — the workspace over this KV", presents: ["the chain", "contents by digest", "contacts", "capabilities and their standing"], form: "the local form: your workspace over your own KV, in your browser space, nothing installed." });
    },
    "interlacing": function (kv) {
      var nodeEl = document.getElementById("node-id"), pairEl = document.getElementById("pair-head");
      var aName = document.getElementById("a-name"), bName = document.getElementById("b-name");
      var node = nodeEl ? nodeEl.textContent.trim() : "", pair = pairEl ? pairEl.textContent.trim() : "";
      if (!node || !/^[0-9a-f]{64}$/.test(pair)) {
        return Promise.reject({ determination: "The capability stages what the demonstration performed, and the establishment has not been performed on this page yet: build the two frameworks in Part 1 and arrive at the address, then stage the capability here. The lesson itself stands open either way; it is the KV capability that is staged." });
      }
      var refs = { node: node, pair_head: pair, inviter: aName ? aName.value : "", arriver: bName ? bName.value : "" };
      return appendAct(kv, "contact_add", { name: refs.arriver, address: node, via: "the interlacing establishment on the Messaging lesson" }).then(function () {
        return refs;
      });
    }
  };

  function doStage(key) {
    var kv = loadKV();
    var det = determinationFor(kv, key);
    if (!det.ok) return Promise.resolve({ ok: false, determination: det.text, missing: det.missing });
    var gather = GATHER[key] || function () { return Promise.resolve({}); };
    return gather(kv).then(function (refs) {
      refs.stage = key;
      refs.component = COMPONENTS[key].title;
      return appendAct(kv, "kv_stage", refs).then(function (entry) {
        if (key === "10") {
          /* Messaging stands staged in this KV: the StegLearnKV
           * membership lands from this act. */
          return ensureLearnOrg(loadKV()).then(function () {
            return { ok: true, entry: entry };
          });
        }
        return { ok: true, entry: entry };
      });
    }, function (err) {
      if (err && err.determination) return { ok: false, determination: err.determination, missing: [] };
      throw err;
    });
  }

  /* ---------------- the terms acceptance gate ----------------
   * The same gate as the StegApp door, on this door's chain: an
   * acceptance of the current StegApp terms, receipted on the
   * learner's own KV chain, must stand before the KV's messaging
   * functions (sending, and reading or posting the commons)
   * open. The terms are the canonical bundle the StegApp door
   * serves from ~/workspace/stegapp/terms/; this face serves the
   * identical files at /terms, and the acceptance verifies the
   * served text hashes to the canonical terms hash before it
   * binds it. The LESSON is never gated - only the KV-side
   * messaging function is. */

  var ATTESTATION_TEXT = "I am 18 years of age or older and I accept these Terms of Service.";
  var TERMS_DRAFT_STATUS = "DRAFT FOR COUNSEL REVIEW";
  var _termsInfoP = null;

  function termsInfo() {
    if (!_termsInfoP) {
      _termsInfoP = fetch("/terms.json").then(function (r) {
        if (!r.ok) throw new Error("the terms route answered " + r.status);
        return r.json();
      });
    }
    return _termsInfoP;
  }
  function termsAcceptanceEntry(kv) {
    if (!kv) return null;
    var found = null;
    kv.chain.forEach(function (e) {
      if (e.act === "terms_acceptance") found = e;
    });
    return found;
  }
  function termsStanding(kv) {
    return termsInfo().then(function (info) {
      var entry = termsAcceptanceEntry(kv);
      var standing = !!(entry && entry.refs
        && entry.refs.terms_sha256 === info.terms_sha256);
      return { standing: standing, entry: entry, info: info };
    });
  }
  function termsRefusal(kv) {
    /* The determination naming the missing acceptance, or null
     * when the gate stands open. With no Node ID the build order
     * speaks first, so this returns null there and the standing
     * determinations answer instead. */
    if (!nodeId()) return Promise.resolve(null);
    return termsStanding(kv).then(function (ts) {
      if (ts.standing) return null;
      if (ts.entry) {
        return "Your terms acceptance does not stand for the current terms: an acceptance of an earlier version (version "
          + (ts.entry.refs.terms_version || "") + ") stands on your KV's chain, and the current terms (version "
          + ts.info.version + ") require re-acceptance before messaging from your KV opens. Read the terms to the bottom and accept on the terms page: /terms";
      }
      return "Your terms acceptance does not stand: no acceptance of the current terms (version "
        + ts.info.version + ") stands on your KV's chain. StegApp is an 18 and over service; messaging from your KV - sending, and reading or posting the commons - opens when your acceptance stands. Read the terms to the bottom, attest that you are 18 years of age or older, and accept on the terms page: /terms";
    }).catch(function (e) {
      return "Your terms acceptance could not be verified just now: the current terms could not be read from this face (" + (e && e.message || e) + "), so no acceptance can be checked against them. Messaging from your KV stays closed until the terms read stands.";
    });
  }
  function acceptTerms() {
    var kv = loadKV();
    if (!kv || !nodeId()) return Promise.resolve({ ok: false, determination: "No Node ID stands on this device, so no KV chain stands to carry the acceptance. Set your Node ID on the StegLearn index first." });
    return termsInfo().then(function (info) {
      return fetch("/terms/raw").then(function (r) {
        if (!r.ok) throw new Error("the raw terms route answered " + r.status);
        return r.text();
      }).then(function (raw) {
        return sha256hex(raw).then(function (servedHash) {
          if (servedHash !== info.terms_sha256) {
            return { ok: false, determination: "The served terms do not hash to the canonical terms hash: served " + servedHash + ", canonical " + info.terms_sha256 + ". The acceptance does not bind a text that is not the canonical text, so no act was written." };
          }
          var entry = termsAcceptanceEntry(kv);
          if (entry && entry.refs && entry.refs.terms_sha256 === info.terms_sha256) {
            return { ok: true, already: true, entry: entry, info: info };
          }
          return appendAct(kv, "terms_acceptance", {
            terms_version: info.version,
            terms_sha256: info.terms_sha256,
            attestation: ATTESTATION_TEXT,
            accepted_at: nowTs(),
            draft_status: TERMS_DRAFT_STATUS
          }).then(function (e2) {
            return { ok: true, entry: e2, info: info };
          });
        });
      });
    }).catch(function (e) {
      return { ok: false, determination: "The acceptance did not land: " + (e && e.message || e) };
    });
  }

  /* The gated forms of the messaging functions: each checks the
   * acceptance first, and the refusal names the missing
   * acceptance. The Standing forms below carry the acts. */
  function kvMessage(body, counterparty, labels) {
    var kv = loadKV();
    return termsRefusal(kv).then(function (ref) {
      if (ref) return { ok: false, determination: ref, missing: ["terms_acceptance"] };
      return kvMessageStanding(body, counterparty, labels);
    });
  }
  function orgPosts(orgId) {
    var kv = loadKV();
    return termsRefusal(kv).then(function (ref) {
      if (ref) throw new Error(ref);
      return orgPostsStanding(orgId);
    });
  }
  function orgPost(subject, body, orgId, labels) {
    var kv = loadKV();
    return termsRefusal(kv).then(function (ref) {
      if (ref) return { ok: false, determination: ref, missing: ["terms_acceptance"] };
      return orgPostStanding(subject, body, orgId, labels);
    });
  }

  /* ---------------- messaging from the KV ---------------- */
  /* The KV-side capability: a message crossing from the learner's
   * own KV. It requires component 10 (Messaging), whose prerequisite
   * is the interlacing capability — which is why the determination
   * names the capability when it is absent. The Messaging LESSON is
   * not gated by any of this; only this KV function is. */

  function kvMessageStanding(body, counterparty, labels) {
    var kv = loadKV();
    var det = determinationFor(kv, "10");
    if (!det.ok) return Promise.resolve({ ok: false, determination: det.text, missing: det.missing });
    if (!body) return Promise.resolve({ ok: false, determination: "A message carries a body; write one first.", missing: [] });
    var to = counterparty || "the counterparty";
    var carriedLabels = labelEntriesFor(kv, labels);
    var stageP = stageEntryOf(kv, "10") ? Promise.resolve(null)
      : appendAct(kv, "kv_stage", { stage: "10", component: COMPONENTS["10"].title, via: "the first message crossed from this KV" });
    return stageP.then(function () {
      /* Messaging stands staged in this KV, by this act if by no
       * earlier one: the StegLearnKV membership lands from it. */
      return ensureLearnOrg(loadKV());
    }).then(function () {
      kv = loadKV();
      return storeContent(kv, body);
    }).then(function (digest) {
      kv = loadKV();
      var mb = { from: kv.node, to: to, body_digest: digest, at: nowTs(), head: headOf(kv) };
      return sha256hex(canonical(mb)).then(function (mid) {
        return Promise.all([dualReceipt(mid, kv.node), dualReceipt(mid, to)]).then(function (rr) {
          var mrefs = { message: mid, to: to, body_digest: digest, receipt_yours: rr[0], receipt_theirs: rr[1] };
          if (carriedLabels.length) mrefs.labels = carriedLabels;
          return appendAct(kv, "kv_message", mrefs).then(function (entry) {
            return { ok: true, entry: entry, message: mid, receipt_yours: rr[0], receipt_theirs: rr[1], body_digest: digest, labels: carriedLabels };
          });
        });
      });
    });
  }

  /* ---------------- the orgs, and contacts by NodeID ---------------- */
  /* Each org is a contact like any other, and posting to one is
   * messaging from the KV: the same determination (component 10,
   * standing on the interlacing capability) names itself when it
   * does not stand. The post crosses to the org's public route,
   * receipts on the org's chain as this KV's act, and its receipt
   * stages into this KV's chain on confirmation - the dual. One
   * pair of functions serves every org; the org is a parameter,
   * and StegVerseKV is the default, as it was when it stood
   * alone. */

  function founderMemberName(kv) {
    var e = kv ? membershipEntry(kv, FOUNDER_ORG_ID) : null;
    return (e && e.refs && e.refs.member_name) || "";
  }
  function noteFounderMembership(memberName) {
    /* The FounderKV arrival, on this door: a founder's
     * membership stands on the FounderKV chain under the name
     * their attributions stand under, deployed by attribution
     * receipt verification. Presenting that name here asks the
     * org's own gate: if the gate serves the name, the
     * membership is a verified member's, and its dual lands in
     * this KV as an org_membership act naming the name and the
     * gate that served it - the act the Founder label's
     * availability folds from. If the gate refuses, no act is
     * written, and the determination is the gate's own. */
    var kv = loadKV();
    if (!kv || !nodeId()) return Promise.resolve({ ok: false, determination: "No Node ID stands on this device, so no KV can be read or built. Set your Node ID on the StegLearn index first." });
    var name = (memberName || "").trim();
    if (!name) return Promise.resolve({ ok: false, determination: "Present the name your attributions stand under: the FounderKV membership stands under that name, and the gate is asked by it." });
    if (membershipStands(kv, FOUNDER_ORG_ID)) {
      var standing = membershipEntry(kv, FOUNDER_ORG_ID);
      if (standing.refs && standing.refs.member_name === name) {
        return Promise.resolve({ ok: true, already: true, entry: standing });
      }
      return Promise.resolve({ ok: false, determination: "A FounderKV membership already stands in this KV, under the name " + (standing.refs.member_name || "") + ". One membership stands per KV in this form." });
    }
    return fetch(ORG_BASE + "/orgs/" + FOUNDER_ORG_ID + "/posts?as=" + encodeURIComponent(name)).then(function (r) {
      return r.json().then(function (j) { return { served: r.ok, payload: j }; });
    }).then(function (res) {
      if (!res.served) {
        return { ok: false, determination: "The FounderKV gate refused the name " + name + ": " + ((res.payload && res.payload.statement) || "FounderKV cannot be accessed without the attribution receipt verification.") };
      }
      kv = loadKV();
      return appendAct(kv, "org_membership", {
        org: FOUNDER_ORG_ID,
        member_name: name,
        form: "membership deployed by on-chain attribution receipt: the name presented stands as a verified member on the FounderKV chain, its membership anchored to the attribution receipts themselves, and this act is its dual in this KV",
        door: "StegLearn",
        trigger: "the FounderKV gate served the presented name"
      }).then(function (entry) {
        return { ok: true, entry: entry };
      });
    }).catch(function (e) {
      return { ok: false, determination: "The FounderKV gate could not be asked just now: " + (e && e.message || e) };
    });
  }
  function orgPostsStanding(orgId) {
    orgId = orgId || ORG_ID;
    var url = ORG_BASE + "/orgs/" + orgId + "/posts";
    if (orgId === FOUNDER_ORG_ID) {
      /* The gated org serves only a verified member: the read
       * carries the member name this KV's membership names. */
      var mn = founderMemberName(loadKV());
      if (mn) url += "?as=" + encodeURIComponent(mn);
    }
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error("the org's route answered " + r.status);
      return r.json();
    });
  }
  function orgPostStanding(subject, body, orgId, labels) {
    orgId = orgId || ORG_ID;
    var kv = loadKV();
    var det = determinationFor(kv, "10");
    if (!det.ok) return Promise.resolve({ ok: false, determination: det.text, missing: det.missing });
    if (!body) return Promise.resolve({ ok: false, determination: "A post carries a body; write one first.", missing: [] });
    var carriedLabels = labelEntriesFor(kv, labels);
    var form = new URLSearchParams();
    /* On the gated org, the author of record is the verified
     * member identity the membership names - the name the gate
     * knows - not the device Node ID. */
    var author = kv.node;
    if (orgId === FOUNDER_ORG_ID) {
      var mn = founderMemberName(kv);
      if (mn) author = mn;
    }
    form.set("author", author);
    form.set("subject", subject || "");
    form.set("body", body);
    if (carriedLabels.length) form.set("labels", JSON.stringify(carriedLabels));
    return fetch(ORG_BASE + "/orgs/" + orgId + "/post", { method: "POST", body: form }).then(function (r) {
      return r.json();
    }).then(function (j) {
      if (!j || !j.ok) return { ok: false, determination: "The org did not receipt the post: " + ((j && j.error) || "no answer from the org's route"), missing: [] };
      kv = loadKV();
      return storeContent(kv, body).then(function (digest) {
        kv = loadKV();
        var stageP = stageEntryOf(kv, "10") ? Promise.resolve(null)
          : appendAct(kv, "kv_stage", { stage: "10", component: COMPONENTS["10"].title, via: "the first post crossed from this KV to " + orgId });
        return stageP.then(function () {
          /* Messaging stands staged in this KV, by this act if by
           * no earlier one: the StegLearnKV membership lands. */
          return ensureLearnOrg(loadKV());
        }).then(function () {
          kv = loadKV();
          var dualRefs = { org: orgId, org_act: j.act_id, org_receipt: j.receipt, dual_of: j.act_id, body_sha256: digest, subject: subject || "" };
          if (carriedLabels.length) dualRefs.labels = carriedLabels;
          return appendAct(kv, "org_post", dualRefs).then(function (entry) {
            return { ok: true, entry: entry, org_act: j.act_id, org_receipt: j.receipt, body_sha256: digest, labels: carriedLabels };
          });
        });
      });
    });
  }
  function addContactByNodeId(sharedId, name) {
    var kv = loadKV();
    if (!kv || !nodeId()) return Promise.resolve({ ok: false, determination: "No Node ID stands on this device, so no KV can be read or built. Set your Node ID on the StegLearn index first." });
    var id = clean(sharedId || "");
    if (!id) return Promise.resolve({ ok: false, determination: "A shared NodeID is the address and the introduction, and the value given does not parse as one." });
    return appendAct(kv, "contact_add", { name: (name || "").trim() || id, address: id, via: "a shared NodeID" }).then(function (entry) {
      return { ok: true, entry: entry, address: id };
    });
  }

  /* ---------------- the Assistant over the KV ---------------- */

  function assistantAnswer(kv, q) {
    q = (q || "").toLowerCase();
    if (!kv || !kv.chain.length) return Promise.resolve("Your KV does not stand yet, so there is nothing to answer over. The Assistant answers only over what your KV holds, and it holds nothing until Stage 1 is staged.");
    if (/head|standing|chain/.test(q)) {
      return replayChain(kv.chain).then(function (r) {
        return "Your chain stands at " + kv.chain.length + " entries. Its head is " + headOf(kv) + ". Recomputed from the genesis just now: " + (r.ok ? "MATCH — every link recomputes clean." : "it parts at entry " + r.firstBad + " — " + r.why + ".");
      });
    }
    if (/content|stored|digest|hold/.test(q)) {
      var ds = Object.keys(kv.content);
      if (!ds.length) return Promise.resolve("Your KV holds no content yet. Stage 1 stores your first piece by digest.");
      return Promise.resolve("Your KV holds " + ds.length + " piece" + (ds.length === 1 ? "" : "s") + " of content, by digest: " + ds.map(function (d) {
        var c = kv.content[d];
        return d + (c.enc === "utf8" ? " — “" + (c.data.length > 60 ? c.data.slice(0, 60) + "…”" : c.data + "”") : " (digest only, " + c.bytes + " bytes)");
      }).join("; ") + ".");
    }
    if (/determination|disposition|judg/.test(q)) {
      var d8 = stageEntryOf(kv, "8");
      if (!d8) return Promise.resolve("No determination stands in your KV. Stage 8 records the first one, over the crossing of Stage 7.");
      return Promise.resolve("Your KV's determination, at entry " + d8.seq + ": " + d8.refs.disposition + ".");
    }
    if (/stage|progress|built|route|viable/.test(q)) {
      var parts = ORDER.map(function (k) {
        var c = COMPONENTS[k];
        return (c.n ? "Stage " + c.n + " " : "") + c.title + ": " + (stageEntryOf(kv, k) ? "staged" : "not staged");
      });
      var rs = Object.keys(ROUTES).map(function (rk) {
        var s = routeStanding(kv, rk);
        return ROUTES[rk].name + " route: " + (s.viable ? "viable — everything it requires stands" : "not yet viable — missing " + s.missing.map(function (k) { return COMPONENTS[k].title; }).join(", "));
      });
      return Promise.resolve(parts.join(". ") + ". " + rs.join(". ") + ".");
    }
    if (/contact/.test(q)) {
      var cs = contactsOf(kv);
      if (!cs.length) return Promise.resolve("Your KV holds no contacts yet. Contacts arrive from establishments, the interlacing capstone among them.");
      return Promise.resolve("Your KV's contacts: " + cs.map(function (c) { return c.name + " (" + c.address + ")"; }).join("; ") + ".");
    }
    if (/key|sign|fingerprint/.test(q)) {
      if (!kv.keys) return Promise.resolve("No signing key stands in your KV. Stage 5 generates it on this device and installs it.");
      return Promise.resolve("Your KV's signing key is " + kv.keys.algo + ", fingerprint " + kv.keys.fingerprint + ". The private key has never left this container.");
    }
    if (/anchor/.test(q)) {
      var a6 = stageEntryOf(kv, "6");
      if (!a6) return Promise.resolve("No anchor stands in your KV. Stage 6 records the first one, over your chain's head.");
      return Promise.resolve("Your KV's anchor, at entry " + a6.seq + ", names the head " + a6.refs.anchored_head + ", placed in your own anchor chain in this KV.");
    }
    if (/vault|skap|secret|sealed/.test(q)) {
      var sk = stageEntryOf(kv, "skap");
      var sealed = Object.keys(kv.vault.sealed);
      if (!sk) return Promise.resolve("SKAP does not stand in your KV yet. It is a component of the build, staged on the index spine over the minimal KV package.");
      return Promise.resolve("SKAP stands in your KV (entry " + sk.seq + "), with " + sealed.length + " sealed item" + (sealed.length === 1 ? "" : "s") + (sealed.length ? ": " + sealed.join(", ") : "") + ". The Assistant can name a sealed item's digest; it cannot read the sealed value out — that is what the vault is for.");
    }
    if (/message|messag/.test(q)) {
      var det = determinationFor(kv, "10");
      if (!det.ok) return Promise.resolve("Messaging from your KV does not stand: " + det.text);
      return Promise.resolve("Messaging stands in your KV: the interlacing capability is staged, so a message can cross from this KV with its dual receipt. Use the message form below the Assistant, or the one on the Messaging lesson.");
    }
    return Promise.resolve("Your KV holds nothing that answers that. The Assistant answers only over what your KV holds: its chain standing and head, its contents by digest, its determinations, its stage standing and route viability, its contacts, its signing key's fingerprint, its anchor, and its vault. Ask about one of those.");
  }

  /* ---------------- portability: export and import ---------------- */

  function exportKV(includePrivate) {
    var kv = loadKV();
    if (!kv) return null;
    return {
      form: "steglearn-kv-export", v: 1, node: kv.node, exported_at: nowTs(),
      chain: kv.chain, content: kv.content,
      keys: kv.keys ? { algo: kv.keys.algo, pubJwk: kv.keys.pubJwk, pubRawB64Url: kv.keys.pubRawB64Url, fingerprint: kv.keys.fingerprint, privJwk: includePrivate ? kv.keys.privJwk : null, private_included: !!includePrivate } : null,
      vault: { sealed: includePrivate ? kv.vault.sealed : {} },
      contacts: contactsOf(kv)
    };
  }
  function importKV(obj) {
    if (!obj || obj.form !== "steglearn-kv-export" || !Array.isArray(obj.chain)) {
      return Promise.resolve({ ok: false, reason: "That is not a KV export: the form line is missing or the record is unreadable." });
    }
    var node = clean(obj.node || "");
    if (!node) return Promise.resolve({ ok: false, reason: "The export names no Node ID to restore under." });
    return replayChain(obj.chain).then(function (r) {
      if (!r.ok) return { ok: false, reason: "The exported record does not replay clean: it parts at entry " + r.firstBad + " — " + r.why + ". Nothing was imported." };
      var kv = emptyContainer(node);
      kv.chain = obj.chain;
      kv.content = obj.content || {};
      kv.created = kv.chain.length ? kv.chain[0].ts : null;
      if (obj.keys && obj.keys.pubJwk) {
        kv.keys = { algo: obj.keys.algo, pubJwk: obj.keys.pubJwk, privJwk: obj.keys.privJwk || null, pubRawB64Url: obj.keys.pubRawB64Url, fingerprint: obj.keys.fingerprint };
        if (!kv.keys.privJwk) kv.keys = { algo: obj.keys.algo, pubJwk: obj.keys.pubJwk, privJwk: null, pubRawB64Url: obj.keys.pubRawB64Url, fingerprint: obj.keys.fingerprint };
      }
      if (obj.vault && obj.vault.sealed) kv.vault.sealed = obj.vault.sealed;
      var st = storage();
      if (st) { try { st.setItem("sl-node", node); } catch (e) {} }
      saveKV(kv);
      return { ok: true, node: node, entries: kv.chain.length, head: r.head };
    });
  }

  /* ---------------- EOS and StegWS over the KV ---------------- */
  /* EOS is the ecosystem chat over the learner's KV: it queries
   * the KV and answers from the record through the Assistant.
   * StegWS is the workspace over the same KV: the chains, contents,
   * contacts and capabilities presented as one surface. Both answer
   * only over what the learner built — this view is the whole of
   * what either surface can see. */

  function workspaceView(kv) {
    if (!kv) return { stands: false, entries: 0, head: GENESIS, contents: [], contacts: [], components: [] };
    return {
      stands: kv.chain.length > 0,
      entries: kv.chain.length,
      head: headOf(kv),
      contents: Object.keys(kv.content).map(function (d) {
        var c = kv.content[d];
        return { digest: d, enc: c.enc, bytes: c.bytes, preview: c.enc === "utf8" ? (c.data.length > 80 ? c.data.slice(0, 80) + "…" : c.data) : "" };
      }),
      contacts: contactsOf(kv),
      components: ORDER.map(function (k) {
        var e = stageEntryOf(kv, k);
        return { key: k, title: COMPONENTS[k].title, staged: !!e, seq: e ? e.seq : null };
      }),
      determinations: kv.chain.filter(function (e) { return e.act === "kv_stage" && e.refs && e.refs.stage === "8"; }).map(function (e) { return e.refs.disposition; }),
      messages: kv.chain.filter(function (e) { return e.act === "kv_message"; }).length
    };
  }

  window.SLKV = {
    GENESIS: GENESIS, COMPONENTS: COMPONENTS, ORDER: ORDER, ROUTES: ROUTES,
    workspaceView: workspaceView,
    nodeId: nodeId, loadKV: loadKV, saveKV: saveKV, appendAct: appendAct,
    replayChain: replayChain, headOf: headOf, storeContent: storeContent,
    stageEntryOf: stageEntryOf, contactsOf: contactsOf, closureOf: closureOf,
    determinationFor: determinationFor, routeStanding: routeStanding,
    doStage: doStage, kvMessage: kvMessage, assistantAnswer: assistantAnswer,
    orgPosts: orgPosts, orgPost: orgPost, addContactByNodeId: addContactByNodeId,
    availableLabels: availableLabels, labelEntriesFor: labelEntriesFor,
    labelStandsLocally: labelStandsLocally, labelText: labelText,
    noteFounderMembership: noteFounderMembership,
    founderMemberName: founderMemberName,
    membershipStands: membershipStands, membershipEntry: membershipEntry,
    noteSeriesStart: noteSeriesStart, devKVEntitlement: devKVEntitlement,
    ensureLearnOrg: ensureLearnOrg,
    acceptTerms: acceptTerms, termsStanding: termsStanding,
    termsRefusal: termsRefusal, termsAcceptanceEntry: termsAcceptanceEntry,
    termsInfo: termsInfo, ATTESTATION_TEXT: ATTESTATION_TEXT,
    ORG_ID: ORG_ID, LEARN_ORG_ID: LEARN_ORG_ID, DEV_ORG_ID: DEV_ORG_ID,
    ORG_IDS: ORG_IDS, ORG_LINES: ORG_LINES, ORG_BLURBS: ORG_BLURBS,
    exportKV: exportKV, importKV: importKV, sha256hex: sha256hex, canonical: canonical
  };
})();

/* ---------------- the shared UI layer ----------------
 * Appended to the core above: the stage sections' machinery, the
 * index spine, the Assistant surface, the messaging capability
 * panel, and the face-wide "Required to get here" tree — one
 * renderer over the one graph, so every page's tree agrees with
 * every other page's. */
(function () {
  "use strict";
  var S = window.SLKV;
  var COMPONENTS = S.COMPONENTS, ORDER = S.ORDER, ROUTES = S.ROUTES;

  var style = document.createElement("style");
  style.textContent =
    ".slkv{border-top:2px solid var(--fg,#111);padding:20px 0 24px;margin-top:8px}" +
    ".slkv h2{font-size:21px;margin:0 0 10px}" +
    ".slkv .slkv-adds,.slkv .slkv-stands,.slkv .slkv-bridge,.slkv .slkv-note{margin:0 0 10px}" +
    ".slkv .slkv-bridge{border-left:3px solid var(--line,#c8c8c8);padding-left:10px;color:var(--muted,#555)}" +
    ".slkv-box{border:1px solid var(--line,#c8c8c8);border-radius:8px;padding:12px 14px;background:var(--card,var(--panel,#f4f4f4))}" +
    ".slkv-standing{font-weight:700}" +
    ".slkv-det{border:1px solid var(--line,#c8c8c8);border-radius:8px;padding:10px 12px;margin:10px 0;background:var(--panel,#f4f4f4)}" +
    ".slkv-hash{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;word-break:break-all}" +
    ".slkv button{min-height:44px;font:inherit;cursor:pointer;border-radius:8px;padding:8px 16px;border:2px solid var(--fg,#111);background:var(--btn-bg,#111);color:var(--btn-fg,#fff);font-weight:600}" +
    ".slkv button[disabled]{opacity:.45;cursor:default}" +
    ".slkv input[type=text],.slkv textarea{width:100%;font:inherit;color:inherit;background:transparent;border:2px solid var(--line,#c8c8c8);border-radius:8px;padding:10px;margin:0 0 10px}" +
    ".slkv-tree{border:1px solid var(--line,#c8c8c8);border-radius:8px;padding:8px 14px;margin:0 0 20px;background:var(--card,var(--panel,#f4f4f4))}" +
    ".slkv-tree summary{cursor:pointer;font-weight:700;padding:6px 0}" +
    ".slkv-tree ul{margin:6px 0 10px;padding-left:22px}" +
    ".slkv-tree li{margin:3px 0}" +
    ".slkv-tree .slkv-t-state{font-size:13px;color:var(--muted,#555)}" +
    ".slkv-route{border:1px solid var(--line,#c8c8c8);border-radius:8px;padding:10px 12px;margin:10px 0}" +
    ".slkv-qa-answer{white-space:pre-wrap;margin-top:10px}" +
    ".slkv-label{font-weight:700;margin-left:6px}" +
    ".slkv-label.unverified{font-weight:400;opacity:.6}" +
    ".slkv-labels label{display:inline-block;margin:0 14px 6px 0}";
  document.head.appendChild(style);

  function esc(t) {
    return String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function short(h) { return h && h.length > 16 ? h.slice(0, 16) + "…" : h; }
  function compLabel(k) {
    var c = COMPONENTS[k];
    return (c.n ? "Stage " + c.n + " — " : "") + c.title;
  }
  function compLink(k) {
    var c = COMPONENTS[k];
    return c.slug ? "<a href=\"/" + c.slug + "\">" + esc(compLabel(k)) + "</a>" : esc(compLabel(k));
  }

  /* ---------- stage sections (lessons 1–9, SKAP on the spine) ---------- */

  function mountStage(el) {
    var key = el.getAttribute("data-slkv-stage");
    var kv = S.loadKV();
    var c = COMPONENTS[key];
    var html = "";
    var entry = kv ? S.stageEntryOf(kv, key) : null;
    if (!S.nodeId()) {
      html = "<p class=\"slkv-det\">No Node ID stands on this device, so no KV can be read or built. Set your Node ID on the StegLearn index first; the KV is keyed under it and lives nowhere else.</p>";
      el.innerHTML = html;
      return;
    }
    if (entry) {
      html += "<p><span class=\"slkv-standing\">Staged in your KV</span> — entry " + entry.seq + ", <span class=\"slkv-hash\">" + esc(entry.hash) + "</span>. Your KV's chain carries this stage; replaying the chain re-derives it.</p>";
    } else {
      var det = S.determinationFor(kv, key);
      if (!det.ok) html += "<p class=\"slkv-det\">" + esc(det.text) + "</p>";
      html += "<p><button type=\"button\" data-slkv-act=\"" + key + "\">Stage it in your KV</button></p>";
    }
    html += "<div data-slkv-result aria-live=\"polite\"></div>";
    el.innerHTML = html;
    var btn = el.querySelector("[data-slkv-act]");
    if (btn) btn.addEventListener("click", function () {
      btn.disabled = true;
      var res = el.querySelector("[data-slkv-result]");
      res.innerHTML = "<p>Staging…</p>";
      S.doStage(key).then(function (r) {
        if (r.ok) {
          res.innerHTML = "<p><span class=\"slkv-standing\">Staged.</span> Entry " + r.entry.seq + " of your KV's chain, <span class=\"slkv-hash\">" + esc(r.entry.hash) + "</span>.</p>";
          setTimeout(function () { mountStage(el); }, 1200);
        } else {
          res.innerHTML = "<p class=\"slkv-det\">" + esc(r.determination) + "</p>";
          btn.disabled = false;
        }
      }).catch(function (e) {
        res.innerHTML = "<p class=\"slkv-det\">The stage did not fire: " + esc(e && e.message || e) + "</p>";
        btn.disabled = false;
      });
    });
  }

  /* ---------- messaging from the KV (capability panel) ---------- */

  function mountMsgPanel(el) {
    /* The acceptance gate stands in front of the whole panel:
     * reads and posts, for every org, stay locked until the
     * learner's acceptance of the current terms stands on their
     * own chain. The lesson around the panel is never gated. */
    var kv = S.loadKV();
    el.innerHTML = "<div class=\"slkv-box\"><p>Reading your terms acceptance standing…</p></div>";
    S.termsStanding(kv).then(function (ts) {
      if (!ts.standing) { renderTermsLock(el, ts); return; }
      mountMsgPanelStanding(el, ts);
    }).catch(function (e) {
      el.innerHTML = "<div class=\"slkv-box\"><p class=\"slkv-det\">Your terms acceptance could not be verified just now: the current terms could not be read from this face (" + esc(e && e.message || e) + "). The messaging panel stays locked until the terms read stands.</p></div>";
    });
  }

  function renderTermsLock(el, ts) {
    var ret = encodeURIComponent(window.location.pathname || "/messaging-interlacing");
    var prior = "";
    if (ts.entry) {
      prior = "<p>An acceptance of an earlier version (version " + esc(ts.entry.refs.terms_version || "") + ") stands on your KV's chain. The terms have changed, and the current version requires re-acceptance.</p>";
    }
    el.innerHTML =
      "<div class=\"slkv-box\">" +
      "<p><strong>Terms acceptance required.</strong> Before you can send or read messages, or read or post commons posts, from your KV, your acceptance of the StegApp Terms of Service must stand on your KV's own chain. StegApp is an 18 and over service.</p>" +
      prior +
      "<p>Open the terms, read them to the bottom, attest that you are 18 years of age or older, and accept. The acceptance is an act on your chain, binding the terms by their SHA-256 (version " + esc(ts.info.version) + ", <span class=\"slkv-hash\">" + esc(ts.info.terms_sha256) + "</span>), and its receipt stands disclosed in this panel from then on.</p>" +
      "<p><a href=\"/terms?return=" + ret + "\">Read the terms and accept</a></p>" +
      "<p>The record itself is never gated: the chains' replay and verification stay open whether or not an acceptance stands. The gate binds only sending and reading from your KV.</p>" +
      "</div>";
  }

  function mountMsgPanelStanding(el, ts) {
    el.innerHTML =
      "<div class=\"slkv-box\">" +
      "<p><strong>Messaging from your KV.</strong> A message crossing from the KV you built, its body stored by digest in your KV, its dual receipt held there. This is a function of your KV, and it stands on the interlacing capability staged above — not on this lesson, which stands open regardless.</p>" +
      "<label>Counterparty <input type=\"text\" data-slkv-msg-to value=\"the counterparty\" autocomplete=\"off\" /></label>" +
      "<label>Message <input type=\"text\" data-slkv-msg-body value=\"\" placeholder=\"Write the message\" autocomplete=\"off\" /></label>" +
      "<div data-slkv-msg-labels></div>" +
      "<p><button type=\"button\" data-slkv-msg-send>Cross from your KV</button></p>" +
      "<div data-slkv-msg-result aria-live=\"polite\"></div></div>";
    el.insertAdjacentHTML("afterbegin",
      "<div class=\"slkv-box\" style=\"margin-bottom:12px\"><p><strong>Your acceptance receipt.</strong> Your acceptance of the StegApp Terms of Service stands on your KV's chain: version "
      + esc(ts.info.version) + ", terms SHA-256 <span class=\"slkv-hash\">" + esc(ts.entry.refs.terms_sha256) + "</span>, accepted at " + esc(ts.entry.refs.accepted_at || ts.entry.ts) + ", entry " + ts.entry.seq + ". <a href=\"/terms\">Read the terms</a></p></div>");
    var btn = el.querySelector("[data-slkv-msg-send]");
    btn.addEventListener("click", function () {
      var body = el.querySelector("[data-slkv-msg-body]").value;
      var to = el.querySelector("[data-slkv-msg-to]").value.trim() || "the counterparty";
      var res = el.querySelector("[data-slkv-msg-result]");
      var labs = Array.prototype.map.call(el.querySelectorAll("[data-slkv-msg-label]:checked"), function (b) { return b.getAttribute("data-slkv-msg-label"); });
      btn.disabled = true;
      S.kvMessage(body, to, labs).then(function (r) {
        btn.disabled = false;
        if (r.ok) {
          res.innerHTML = "<p><span class=\"slkv-standing\">Crossed from your KV.</span> Entry " + r.entry.seq + ". Message <span class=\"slkv-hash\">" + esc(r.message) + "</span>; body digest <span class=\"slkv-hash\">" + esc(r.body_digest) + "</span>.<br>Your receipt: <span class=\"slkv-hash\">" + esc(r.receipt_yours) + "</span><br>Their receipt: <span class=\"slkv-hash\">" + esc(r.receipt_theirs) + "</span></p>";
          refreshMembershipViews();
        } else {
          res.innerHTML = "<p class=\"slkv-det\">" + esc(r.determination) + "</p>";
        }
      }).catch(function (e) {
        btn.disabled = false;
        res.innerHTML = "<p class=\"slkv-det\">The message did not cross: " + esc(e && e.message || e) + "</p>";
      });
    });
    /* Contacts, and the orgs: contacts form by shared NodeIDs, and
     * the orgs stand here as contacts do - StegVerseKV from the
     * KV's creation, StegLearnKV from the act that stages
     * Messaging, DevKV from the first pay-as-you-go lesson. Each
     * commons is read from its org's public route at this moment;
     * a post crosses to that route and its receipt stages into
     * this KV. */
    var kv0 = S.loadKV();
    var cs0 = kv0 ? S.contactsOf(kv0) : [];
    var memberOrgs0 = kv0 ? S.ORG_IDS.filter(function (id) { return S.membershipStands(kv0, id); }) : [];
    var orgOptions0 = memberOrgs0.map(function (id) {
      return "<option value=\"" + esc(id) + "\">" + esc(id) + " — " + esc(S.ORG_LINES[id] || "a commons org") + "</option>";
    }).join("");
    el.insertAdjacentHTML("beforeend",
      "<div class=\"slkv-box\" style=\"margin-top:12px\">" +
      "<p><strong>Contacts.</strong> Contacts form by shared NodeIDs: anyone can share their NodeID and become a contact — the NodeID is the address and the introduction. StegVerseKV is everyone's standing contact: you are a member of the org from your KV's creation. StegLearnKV joins it when Messaging stages in a KV built here, and DevKV joins it when a first pay-as-you-go lesson starts, because those lessons are carried out in live environments. Each org stands here like any other contact.</p>" +
      "<p data-slkv-ct-list>" + (cs0.length ? cs0.map(function (c) { return esc(c.name) + " (" + esc(c.address) + ")"; }).join("; ") : "No contacts stand in your KV yet.") + "</p>" +
      "<label>Their shared NodeID <input type=\"text\" data-slkv-ct-id placeholder=\"The NodeID they shared with you\" autocomplete=\"off\" /></label>" +
      "<label>Name (optional) <input type=\"text\" data-slkv-ct-name placeholder=\"A name for the contact\" autocomplete=\"off\" /></label>" +
      "<p><button type=\"button\" data-slkv-ct-add>Add the contact</button></p>" +
      "<div data-slkv-ct-result aria-live=\"polite\"></div>" +
      "<div data-slkv-founder></div></div>" +
      "<div class=\"slkv-box\" style=\"margin-top:12px\">" +
      "<p><strong>Your orgs — the commons.</strong> Each org you are a member of stands here. Select one to read its commons, read from the org's public route at this moment; posts to an org are visible to all its members. Posting is messaging from your KV, and stands on the same capability as the panel above — the determination names itself when it does not stand.</p>" +
      "<label>Org <select data-slkv-org-select>" + orgOptions0 + "</select></label>" +
      "<p data-slkv-org-blurb></p>" +
      "<div data-slkv-org-list><p>Reading the commons…</p></div>" +
      "<label>Subject <input type=\"text\" data-slkv-org-subject placeholder=\"Subject\" autocomplete=\"off\" /></label>" +
      "<label>Post <input type=\"text\" data-slkv-org-body placeholder=\"Write the post\" autocomplete=\"off\" /></label>" +
      "<div data-slkv-org-labels></div>" +
      "<p><button type=\"button\" data-slkv-org-send>Post to the selected org</button></p>" +
      "<div data-slkv-org-result aria-live=\"polite\"></div></div>");
    var ctBtn = el.querySelector("[data-slkv-ct-add]");
    ctBtn.addEventListener("click", function () {
      var id = el.querySelector("[data-slkv-ct-id]").value;
      var nm = el.querySelector("[data-slkv-ct-name]").value;
      var res = el.querySelector("[data-slkv-ct-result]");
      ctBtn.disabled = true;
      S.addContactByNodeId(id, nm).then(function (r) {
        ctBtn.disabled = false;
        if (r.ok) {
          res.innerHTML = "<p><span class=\"slkv-standing\">Contact entered.</span> Entry " + r.entry.seq + " of your KV's chain: " + esc(r.address) + " stands as a contact, selectable for messaging above.</p>";
          var kv1 = S.loadKV();
          var cs1 = kv1 ? S.contactsOf(kv1) : [];
          el.querySelector("[data-slkv-ct-list]").textContent = cs1.map(function (c) { return c.name + " (" + c.address + ")"; }).join("; ");
        } else {
          res.innerHTML = "<p class=\"slkv-det\">" + esc(r.determination) + "</p>";
        }
      }).catch(function (e) {
        ctBtn.disabled = false;
        res.innerHTML = "<p class=\"slkv-det\">The contact was not entered: " + esc(e && e.message || e) + "</p>";
      });
    });
    var orgList = el.querySelector("[data-slkv-org-list]");
    var orgSel = el.querySelector("[data-slkv-org-select]");
    var orgBlurb = el.querySelector("[data-slkv-org-blurb]");
    function selectedOrg() { return orgSel && orgSel.value ? orgSel.value : S.ORG_ID; }
    /* A carried label renders FIRST, beside the author's name,
     * ahead of any other attribution display. It renders as
     * standing only when it verifies in the record as presented
     * here: the org route's own fold against the org's roll, or
     * - for a label resting on this KV's own chain - this KV's
     * membership entry standing with the hash the label names.
     * Otherwise it is marked unverified, never shown as standing. */
    function labelsHTML(p, kvR) {
      if (!p.labels || !p.labels.length) return "";
      return p.labels.map(function (lb) {
        var verified = !!lb.verified || S.labelStandsLocally(kvR, lb);
        return verified
          ? "<span class=\"slkv-label\">" + esc(lb.label) + "</span>"
          : "<span class=\"slkv-label unverified\">" + esc(lb.label) + " (unverified)</span>";
      }).join("");
    }
    function labelChoicesHTML(attr, kvR) {
      var labs = kvR ? S.availableLabels(kvR) : [];
      if (!labs.length) return "";
      return "<p class=\"slkv-note\">Labels — your displayed attribution. Attributions stood on chains for examiners to verify; a label is the first attribution you can yourself display, resting on the membership receipt it names — the Founder label rests on the attribution receipts themselves. These are the labels your standing memberships make available; carrying one is your option, per message, and the default is none.</p>" +
        "<p class=\"slkv-labels\">" + labs.map(function (l) {
          return "<label><input type=\"checkbox\" " + attr + "=\"" + esc(l.org) + "\" /> " + esc(l.label) + "</label>";
        }).join("") + "</p>";
    }
    function renderLabelBlocks() {
      var kvR = S.loadKV();
      var mb = el.querySelector("[data-slkv-msg-labels]");
      if (mb) mb.innerHTML = labelChoicesHTML("data-slkv-msg-label", kvR);
      var ob = el.querySelector("[data-slkv-org-labels]");
      if (ob) ob.innerHTML = labelChoicesHTML("data-slkv-org-label", kvR);
    }
    function renderFounder() {
      var box = el.querySelector("[data-slkv-founder]");
      if (!box) return;
      var kvR = S.loadKV();
      var mn = kvR ? S.founderMemberName(kvR) : "";
      if (mn) {
        box.innerHTML = "<p><strong>FounderKV.</strong> Your membership stands in this KV under the name " + esc(mn) + " — deployed by attribution receipt verification on the FounderKV chain. The Founder label is available on your messages, and the gated commons serves you under that name.</p>";
        return;
      }
      box.innerHTML = "<p><strong>FounderKV.</strong> The founders' org is gated: membership is deployed by on-chain attribution receipt — attributed at more than one location, verified on the FounderKV chain — and it cannot be accessed without that verification. If your attributions stand on the chain, present the name they stand under; the gate is asked by it, and on its serving the membership lands in this KV.</p>" +
        "<label>The name your attributions stand under <input type=\"text\" data-slkv-founder-name placeholder=\"Your name as attributed\" autocomplete=\"off\" /></label>" +
        "<p><button type=\"button\" data-slkv-founder-present>Present the name to the gate</button></p>" +
        "<div data-slkv-founder-result aria-live=\"polite\"></div>";
      var fb = box.querySelector("[data-slkv-founder-present]");
      fb.addEventListener("click", function () {
        var name = box.querySelector("[data-slkv-founder-name]").value;
        var res = box.querySelector("[data-slkv-founder-result]");
        fb.disabled = true;
        S.noteFounderMembership(name).then(function (r) {
          fb.disabled = false;
          if (r.ok) {
            res.innerHTML = "<p><span class=\"slkv-standing\">Membership stands.</span> The gate served the name; the membership is entry " + r.entry.seq + " of your KV's chain, and the Founder label is available on your messages.</p>";
            refreshMembershipViews();
          } else {
            res.innerHTML = "<p class=\"slkv-det\">" + esc(r.determination) + "</p>";
          }
        }).catch(function (e) {
          fb.disabled = false;
          res.innerHTML = "<p class=\"slkv-det\">The gate could not be asked: " + esc(e && e.message || e) + "</p>";
        });
      });
    }
    function renderOrg() {
      var oid = selectedOrg();
      if (orgBlurb) orgBlurb.textContent = S.ORG_BLURBS[oid] || "";
      orgList.innerHTML = "<p>Reading the commons…</p>";
      S.orgPosts(oid).then(function (d) {
        var posts = (d && d.posts) || [];
        if (!posts.length) { orgList.innerHTML = "<p>No posts stand on this commons chain yet. The first member's post stands here.</p>"; return; }
        var kvR = S.loadKV();
        orgList.innerHTML = posts.slice().reverse().map(function (p) {
          return "<p><strong>" + esc(p.subject || "(no subject)") + "</strong> — by " + esc(p.author) + labelsHTML(p, kvR) + "<br>" + esc(p.body) + "<br><span class=\"slkv-hash\">org receipt " + esc(short(p.receipt)) + "</span></p>";
        }).join("");
      }).catch(function (e) {
        orgList.innerHTML = "<p class=\"slkv-det\">The commons could not be read from the org's public route just now: " + esc(e && e.message || e) + "</p>";
      });
    }
    if (orgSel) orgSel.addEventListener("change", renderOrg);
    renderOrg();
    var orgBtn = el.querySelector("[data-slkv-org-send]");
    orgBtn.addEventListener("click", function () {
      var oid = selectedOrg();
      var subject = el.querySelector("[data-slkv-org-subject]").value;
      var body = el.querySelector("[data-slkv-org-body]").value;
      var res = el.querySelector("[data-slkv-org-result]");
      var olabs = Array.prototype.map.call(el.querySelectorAll("[data-slkv-org-label]:checked"), function (b) { return b.getAttribute("data-slkv-org-label"); });
      orgBtn.disabled = true;
      S.orgPost(subject, body, oid, olabs).then(function (r) {
        orgBtn.disabled = false;
        if (r.ok) {
          res.innerHTML = "<p><span class=\"slkv-standing\">Posted to " + esc(oid) + ".</span> The post stands on the org's chain as " + esc(r.org_act) + ", receipt <span class=\"slkv-hash\">" + esc(r.org_receipt) + "</span>; its dual stands in your KV at entry " + r.entry.seq + ".</p>";
          refreshMembershipViews();
        } else {
          res.innerHTML = "<p class=\"slkv-det\">" + esc(r.determination) + "</p>";
        }
      }).catch(function (e) {
        orgBtn.disabled = false;
        res.innerHTML = "<p class=\"slkv-det\">The post did not cross: " + esc(e && e.message || e) + "</p>";
      });
    });
    /* A membership can land from an act in this panel - the first
     * message or post stages Messaging, and StegLearnKV stands
     * from it - so the contacts list and the org selector are
     * re-folded from the chain after such an act, and a newly
     * landed org is selectable without leaving the page. */
    function refreshMembershipViews() {
      var kvR = S.loadKV();
      if (!kvR) return;
      var csR = S.contactsOf(kvR);
      var listEl = el.querySelector("[data-slkv-ct-list]");
      if (listEl) listEl.textContent = csR.length ? csR.map(function (c) { return c.name + " (" + c.address + ")"; }).join("; ") : "No contacts stand in your KV yet.";
      var sel = el.querySelector("[data-slkv-org-select]");
      if (sel) {
        var cur = sel.value;
        var ids = S.ORG_IDS.filter(function (id) { return S.membershipStands(kvR, id); });
        sel.innerHTML = ids.map(function (id) {
          return "<option value=\"" + esc(id) + "\">" + esc(id) + " — " + esc(S.ORG_LINES[id] || "a commons org") + "</option>";
        }).join("");
        if (ids.indexOf(cur) !== -1) sel.value = cur;
      }
      renderLabelBlocks();
      renderFounder();
      renderOrg();
    }
    renderLabelBlocks();
    renderFounder();
  }

  /* ---------- the Assistant surface (stage 9 page) ---------- */

  function mountAssistant(el) {
    el.innerHTML =
      "<div class=\"slkv-box\">" +
      "<p><strong>Ask your Assistant.</strong> It answers over your KV and nothing else: ask about your chain, your contents, your determination, your stages and routes, your contacts, your key, your anchor, your vault.</p>" +
      "<label>Question <input type=\"text\" data-slkv-q placeholder=\"e.g. What is my chain's head?\" autocomplete=\"off\" /></label>" +
      "<p><button type=\"button\" data-slkv-ask>Ask</button></p>" +
      "<div class=\"slkv-qa-answer\" data-slkv-answer aria-live=\"polite\"></div></div>";
    var btn = el.querySelector("[data-slkv-ask]");
    btn.addEventListener("click", function () {
      var q = el.querySelector("[data-slkv-q]").value;
      var out = el.querySelector("[data-slkv-answer]");
      out.textContent = "Reading your KV…";
      S.assistantAnswer(S.loadKV(), q).then(function (a) { out.textContent = a; });
    });
  }

  /* ---------- portability controls ---------- */

  function download(name, text) {
    var blob = new Blob([text], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 400);
  }
  function mountPort(el) {
    el.innerHTML =
      "<div class=\"slkv-box\">" +
      "<p><strong>Your KV is portable by its record.</strong> Export downloads the KV as its record — chain, content manifest, public key. The private key is not in the export unless you ask for it as its own act, below, and a KV restored from an export without it can verify but cannot sign. Import restores an export on this device and replays it before it stands.</p>" +
      "<p><button type=\"button\" data-slkv-export>Export your KV (no private key)</button></p>" +
      "<label><input type=\"checkbox\" data-slkv-priv-ok /> I understand: include the private key. Whoever holds it holds the KV's signing hand.</label>" +
      "<p><button type=\"button\" data-slkv-export-priv>Export including the private key</button></p>" +
      "<label>Import an export — choose the file <input type=\"file\" data-slkv-import-file /></label>" +
      "<label>…or paste it <textarea data-slkv-import-text rows=\"4\"></textarea></label>" +
      "<p><button type=\"button\" data-slkv-import>Import and replay</button></p>" +
      "<div data-slkv-port-result aria-live=\"polite\"></div></div>";
    var res = el.querySelector("[data-slkv-port-result]");
    function doExport(priv) {
      if (priv && !el.querySelector("[data-slkv-priv-ok]").checked) {
        res.innerHTML = "<p class=\"slkv-det\">The private key crosses only as its own act: tick the understanding first, so the export is a decision and not a default.</p>";
        return;
      }
      var obj = S.exportKV(priv);
      if (!obj) { res.innerHTML = "<p class=\"slkv-det\">No KV stands under a Node ID on this device; there is nothing to export.</p>"; return; }
      download("steglearn-kv-" + obj.node + (priv ? "-with-private-key" : "") + ".json", JSON.stringify(obj, null, 2));
      res.innerHTML = "<p>Exported. " + obj.chain.length + " entries" + (priv ? ", private key included — keep the file as you would keep the key itself." : ", no private key.") + "</p>";
    }
    el.querySelector("[data-slkv-export]").addEventListener("click", function () { doExport(false); });
    el.querySelector("[data-slkv-export-priv]").addEventListener("click", function () { doExport(true); });
    var fileInp = el.querySelector("[data-slkv-import-file]");
    fileInp.addEventListener("change", function () {
      var f = fileInp.files && fileInp.files[0];
      if (!f) return;
      var rd = new FileReader();
      rd.onload = function () { el.querySelector("[data-slkv-import-text]").value = String(rd.result || ""); };
      rd.readAsText(f);
    });
    el.querySelector("[data-slkv-import]").addEventListener("click", function () {
      var raw = el.querySelector("[data-slkv-import-text]").value.trim();
      var obj = null;
      try { obj = JSON.parse(raw); } catch (e) { res.innerHTML = "<p class=\"slkv-det\">That text is not a KV export: it does not parse.</p>"; return; }
      res.innerHTML = "<p>Replaying the record…</p>";
      S.importKV(obj).then(function (r) {
        if (r.ok) {
          res.innerHTML = "<p><span class=\"slkv-standing\">Imported and replayed clean.</span> The KV for Node ID " + esc(r.node) + " stands on this device at " + r.entries + " entries, head <span class=\"slkv-hash\">" + esc(r.head) + "</span>. Nothing was installed; the record is the KV.</p>";
        } else {
          res.innerHTML = "<p class=\"slkv-det\">" + esc(r.reason) + "</p>";
        }
      });
    });
  }

  /* ---------- the index spine ---------- */

  function mountSpine(el) {
    var kv = S.loadKV();
    function fillStandings(completed) {
      ORDER.forEach(function (k) {
        var span = document.getElementById("slkv-standing-" + k);
        if (!span) return;
        var c = COMPONENTS[k];
        var state;
        if (completed && c.slug && completed.indexOf(c.slug) !== -1) state = "Completed by validation";
        else if (kv && S.stageEntryOf(kv, k)) state = "Staged in your KV";
        else {
          var opened = [];
          try { opened = JSON.parse((storageGet("sl-opened-" + S.nodeId()) || "[]")); } catch (e) { opened = []; }
          state = c.slug && opened.indexOf(c.slug) !== -1 ? "In Progress" : "Not started";
        }
        span.textContent = state;
        span.className = "sl-badge " + (state === "Completed by validation" ? "sl-done" : state === "Staged in your KV" ? "sl-done" : state === "In Progress" ? "sl-prog" : "sl-new");
      });
      Object.keys(ROUTES).forEach(function (rk) {
        var box = document.getElementById("slkv-route-" + rk);
        if (!box) return;
        var s = S.routeStanding(kv, rk);
        var marks = s.route.components.map(function (k) {
          var on = kv && S.stageEntryOf(kv, k);
          return (on ? "✓ " : "· ") + compLabel(k);
        }).join("<br>");
        var verdict = s.viable
          ? "<strong>Viable.</strong> Everything this route requires stands in your KV; nothing it needs is missing."
          : "<strong>Not yet viable.</strong> Missing: " + s.missing.map(function (k) { return compLabel(k); }).join(", ") + ". A route is viable exactly when everything it requires is completed up to it — and a learner may stop at any viable route. The full build is not required for a route that does not include it.";
        if (s.route.continuation) verdict += "<br>Continuation, named and not built in this pass: " + s.route.continuation.join(" and ") + " — stages to come, the same form, standing on the KV this build raises.";
        box.innerHTML = "<p>" + esc(s.route.line) + "</p><p>" + marks + "</p><p>" + verdict + "</p>";
      });
    }
    function storageGet(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
    var node = S.nodeId();
    if (!node) { fillStandings([]); return; }
    fetch("/badges.json?node=" + encodeURIComponent(node))
      .then(function (r) { return r.json(); })
      .then(function (d) { fillStandings(d.completed || []); })
      .catch(function () { fillStandings([]); });
  }

  /* ---------- the "Required to get here" tree ---------- */

  var SKIP = { "": 1, "record": 1, "completion": 1, "machine": 1, "submit-lesson": 1,
    "language-request": 1, "language-pending": 1, "language-unrecognized": 1,
    "recompute": 1, "lessons": 1, "chain-health": 1, "badges.json": 1 };
  var SLUG_TO_COMPONENT = {};
  ORDER.forEach(function (k) { if (COMPONENTS[k].slug) SLUG_TO_COMPONENT[COMPONENTS[k].slug] = k; });

  function treeNodesFor(slug) {
    var key = SLUG_TO_COMPONENT[slug];
    if (!key) return { key: null, nodes: [] };
    return { key: key, nodes: S.closureOf([key]) };
  }
  function treeHTML(slug, kv) {
    var t = treeNodesFor(slug);
    if (!t.key) {
      return "<p>This lesson stands at a root of the build graph: nothing is required to get here. It can be taken on its own, in any order.</p>";
    }
    var seen = {};
    function unfold(k) {
      var c = COMPONENTS[k];
      var staged = kv && S.stageEntryOf(kv, k);
      var label = esc(compLabel(k)) + " <span class=\"slkv-t-state\">— " + (staged ? "staged in your KV" : "not staged") + "</span>";
      if (seen[k]) return "<li>" + label + " <span class=\"slkv-t-state\">(shown above)</span></li>";
      seen[k] = 1;
      var kids = (c.req || []).map(unfold).join("");
      return "<li>" + label + (kids ? "<ul>" + kids + "</ul>" : "") + "</li>";
    }
    var body = "<ul>" + unfold(t.key) + "</ul>";
    if (slug === "messaging-interlacing" && t.key === "10") {
      body += "<p>Read it exactly: this tree is the requirement of the <em>capability</em> — messaging as a function of your built KV. The Messaging <em>lesson</em> itself stands independently, like many other lessons: its demonstration above is performable by anyone, gated by nothing. It is the KV, and its Assistant, that require this capability for messaging.</p>";
    }
    return body;
  }
  function mountTree() {
    var slug = window.location.pathname.replace(/\/$/, "").replace(/^\//, "");
    if (SKIP[slug] || slug.indexOf("series/") === 0) return;
    var h1 = document.querySelector("h1");
    if (!h1) return;
    var det = document.createElement("details");
    det.className = "slkv-tree";
    var sum = document.createElement("summary");
    sum.textContent = "Required to get here";
    det.appendChild(sum);
    var body = document.createElement("div");
    body.innerHTML = treeHTML(slug, S.loadKV());
    det.appendChild(body);
    var anchor = h1;
    var standing = document.querySelector(".sl-standing");
    if (standing && standing.parentNode === h1.parentNode) anchor = standing;
    anchor.parentNode.insertBefore(det, anchor.nextSibling);
  }

  /* ---------- the messaging lesson: mirroring (never gating) ---------- */

  function mountMessaging() {
    var mirrored = {};
    function mirrorEstablishment() {
      var nodeEl = document.getElementById("node-id");
      var wrap = document.getElementById("node-result");
      if (!nodeEl || !wrap || wrap.hidden) return;
      var node = nodeEl.textContent.trim();
      if (!node || mirrored[node]) return;
      mirrored[node] = 1;
      var kv = S.loadKV();
      if (!kv || !S.nodeId()) return;
      var aName = document.getElementById("a-name"), bName = document.getElementById("b-name");
      var pairEl = document.getElementById("pair-head");
      S.appendAct(kv, "contact_add", { name: bName ? bName.value : "", address: node, via: "the interlacing establishment on the Messaging lesson" }).then(function () {
        kv = S.loadKV();
        return S.appendAct(kv, "kv_establishment", { node: node, pair_head: pairEl ? pairEl.textContent.trim() : "", inviter: aName ? aName.value : "", arriver: bName ? bName.value : "" });
      }).catch(function () {});
    }
    function mirrorCrossing() {
      var kv = S.loadKV();
      if (!kv || !S.nodeId()) return;
      var pairEl = document.getElementById("pair-head");
      var ra = document.getElementById("receipt-a-hash"), rb = document.getElementById("receipt-b-hash");
      var bodyEl = document.getElementById("msg-body");
      var fromEl = document.getElementById("msg-from");
      var body = bodyEl ? bodyEl.value : "";
      S.storeContent(kv, body).then(function (digest) {
        kv = S.loadKV();
        return S.appendAct(kv, "kv_message_record", { pair_head: pairEl ? pairEl.textContent.trim() : "", body_digest: digest, receipt_a: ra ? ra.textContent.trim() : "", receipt_b: rb ? rb.textContent.trim() : "", from: fromEl ? fromEl.value : "" });
      }).catch(function () {});
    }
    var arrive = document.getElementById("arrive-btn");
    if (arrive) arrive.addEventListener("click", function () { setTimeout(mirrorEstablishment, 700); });
    var cross = document.getElementById("cross-btn");
    if (cross) cross.addEventListener("click", function () { setTimeout(mirrorCrossing, 700); });
    var cross5 = document.getElementById("cross-five-btn");
    if (cross5) cross5.addEventListener("click", function () { setTimeout(mirrorCrossing, 900); });
  }

  /* ---------- EOS chat and StegWS workspace surfaces ---------- */

  function mountEOS(el) {
    el.innerHTML =
      "<div class=\"slkv-box\">" +
      "<p><strong>Your EOS.</strong> The ecosystem chat over your own KV: ask, and it answers from your record, through your Assistant. It can see nothing your KV does not hold.</p>" +
      "<label>Ask EOS <input type=\"text\" data-slkv-eos-q placeholder=\"e.g. What does my KV hold?\" autocomplete=\"off\" /></label>" +
      "<p><button type=\"button\" data-slkv-eos-ask>Ask</button></p>" +
      "<div class=\"slkv-qa-answer\" data-slkv-eos-log aria-live=\"polite\"></div></div>";
    var btn = el.querySelector("[data-slkv-eos-ask]");
    var log = el.querySelector("[data-slkv-eos-log]");
    btn.addEventListener("click", function () {
      var q = el.querySelector("[data-slkv-eos-q]").value;
      var kv = S.loadKV();
      var det = S.determinationFor(kv, "eos");
      if (!det.ok) { log.textContent = det.text; return; }
      log.textContent = "Reading your KV…";
      S.assistantAnswer(kv, q).then(function (a) {
        log.textContent = "You: " + q + "\nEOS: " + a;
      });
    });
  }
  function mountWorkspace(el) {
    var kv = S.loadKV();
    var v = S.workspaceView(kv);
    if (!v.stands) {
      el.innerHTML = "<div class=\"slkv-box\"><p>Your workspace stands over your KV, and your KV does not stand yet. The build begins at Stage 1, The Hash.</p></div>";
      return;
    }
    var html = "<div class=\"slkv-box\"><p><strong>Your StegWS.</strong> Your workspace over your KV — everything below is folded from your KV's own record at this moment, and nothing else exists to it.</p>";
    html += "<p>Chain: " + v.entries + " entries, head <span class=\"slkv-hash\">" + esc(v.head) + "</span>.</p>";
    html += "<p>Contents (" + v.contents.length + "): " + (v.contents.length ? v.contents.map(function (c) { return "<span class=\"slkv-hash\">" + esc(c.digest) + "</span>" + (c.preview ? " — “" + esc(c.preview) + "”" : ""); }).join("; ") : "none yet") + ".</p>";
    html += "<p>Contacts (" + v.contacts.length + "): " + (v.contacts.length ? v.contacts.map(function (c) { return esc(c.name) + " (" + esc(c.address) + ")"; }).join("; ") : "none yet") + ".</p>";
    html += "<p>Capabilities: " + v.components.map(function (c) { return esc(c.title) + " — " + (c.staged ? "staged (entry " + c.seq + ")" : "not staged"); }).join("; ") + ".</p>";
    if (v.determinations.length) html += "<p>Determinations: " + v.determinations.map(esc).join("; ") + ".</p>";
    html += "<p>Messages crossed from this KV: " + v.messages + ".</p></div>";
    el.innerHTML = html;
  }

  /* ---------- auto-mount ---------- */

  function init() {
    document.querySelectorAll("[data-slkv-stage]").forEach(function (el) { mountStage(el); });
    document.querySelectorAll("[data-slkv-msgpanel]").forEach(function (el) { mountMsgPanel(el); });
    document.querySelectorAll("[data-slkv-assistant]").forEach(function (el) { mountAssistant(el); });
    document.querySelectorAll("[data-slkv-eos]").forEach(function (el) { mountEOS(el); });
    document.querySelectorAll("[data-slkv-workspace]").forEach(function (el) { mountWorkspace(el); });
    document.querySelectorAll("[data-slkv-port]").forEach(function (el) { mountPort(el); });
    var spine = document.getElementById("slkv-spine");
    if (spine) mountSpine(spine);
    if (document.getElementById("arrive-btn")) mountMessaging();
    mountTree();
  }
  S.treeNodesFor = treeNodesFor;
  S.treeHTML = treeHTML;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
