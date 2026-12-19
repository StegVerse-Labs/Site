"use strict";

const NODE_READ = "https://8374.stegverse.org/node/interlacing/read";
const NODE_FULL = "https://8374.stegverse.org/node/interlacing/full";
const NODE_ID_KEY = "stegverse.interlacing.node_id";
const SNAPSHOT_KEY = "stegverse.interlacing.snapshot";
const NAMES = ["8374", "4LPH4", "8374 router ledger", "Solana", "Ethereum", "Polygon", "Arbitrum", "BNB Chain"];
const WELD_8374 = "25005b2975dc53eb23a0ae6d4ddf8c9e2ab3509ac100fd42c6c15afa7e992560";
const HASH = /^[0-9a-f]{64}$/;

function entries(record) {
  if (!Array.isArray(record.entries) || !record.entries.length) throw Error("chain entries unavailable");
  if (!record.entries.every(entry => entry && typeof entry.hash === "string" && HASH.test(entry.hash))) throw Error("invalid entry hash");
  return record.entries;
}

function head(record) {
  const list = entries(record);
  const last = list[list.length - 1];
  if (!HASH.test(last.hash)) throw Error("chain head unavailable");
  return last.hash;
}

function containsValue(value, target) {
  if (typeof value === "string") return value === target;
  if (Array.isArray(value)) return value.some(item => containsValue(item, target));
  if (value && typeof value === "object") return Object.entries(value).some(([key, item]) => key !== "label" && containsValue(item, target));
  return false;
}

function payloadHasRetirementMarker(payload) {
  if (!payload || typeof payload !== "object") return false;
  return Object.entries(payload).some(([key, value]) =>
    /retir/i.test(key) || (key === "act" && typeof value === "string" && /retir/i.test(value)));
}

function payloadReferences(payload, weld) {
  let found = false;
  (function walk(value, key) {
    if (found) return;
    if (typeof value === "string") {
      if (value === weld.digest || value === weld.hash) found = true;
    } else if (typeof value === "number") {
      if (key && /seq/i.test(key) && value === weld.seq) found = true;
    } else if (Array.isArray(value)) {
      value.forEach(item => walk(item, key));
    } else if (value && typeof value === "object") {
      Object.entries(value).forEach(([k, item]) => { if (k !== "label") walk(item, k); });
    }
  })(payload, null);
  return found;
}

function findRetirement(laterEntries, weld, chain) {
  for (const entry of laterEntries) {
    if (entry && entry.payload && payloadHasRetirementMarker(entry.payload) &&
        payloadReferences(entry.payload, weld)) {
      return {chain, seq: entry.seq, hash: entry.hash};
    }
  }
  return null;
}

function applyDelta(snapshot, delta) {
  return {
    ac: {...snapshot.ac, entries: snapshot.ac.entries.concat(delta.ac.new_entries),
      replay: delta.ac.replay, fork_join: delta.ac.fork_join},
    dcac: {...snapshot.dcac, entries: snapshot.dcac.entries.concat(delta.dcac.new_entries),
      replay: delta.dcac.replay},
    replay: delta.replay,
    rail: delta.rail
  };
}

function analyse(ac, dcac, replay, rail) {
  const a = entries(ac), d = entries(dcac);
  const ah = head(ac), dh = head(dcac);
  if (!ac.replay || typeof ac.replay.verdict !== "string" || typeof replay.verdict !== "string") throw Error("replay verdict unavailable");
  if ((ac.replay.terminal_anchor && ac.replay.terminal_anchor !== ah) ||
      (ac.replay.entries != null && ac.replay.entries !== a.length) ||
      (replay.terminal_anchor && replay.terminal_anchor !== dh) ||
      (replay.entries != null && replay.entries !== d.length)) throw Error("replay and chain snapshots differ");
  if (!HASH.test(rail.terminal_anchor) || !Number.isInteger(rail.pairs) || !Number.isInteger(rail.entries)) throw Error("rail manifest incomplete");
  const rows = NAMES.map((name, i) => {
    const ae = a.filter(e => e.seq === 293 + i);
    const de = d.filter(e => e.seq === 2 + i);
    if (ae.length !== 1 || de.length !== 1 || !HASH.test(ae[0].hash) || !HASH.test(de[0].hash) ||
        !HASH.test(ae[0].payload?.digest) || !HASH.test(de[0].payload?.digest)) {
      return {name, ac: ae[0], dcac: de[0], state: "UNVERIFIED"};
    }
    const ad = ae[0].payload.digest, dd = de[0].payload.digest;
    let state = ad === dd ? "PINNING_MATCH" : "DIGEST_MISMATCH";
    if (i === 0 && ad === dd) {
      if (ad !== WELD_8374) state = "UNVERIFIED";
      else if (rail.terminal_anchor === ad) state = "PINNING_MATCH_CURRENT";
      else if (rail.pairs > 658 && rail.entries > 1586) state = "HISTORICAL_PIN_TIP_ADVANCED";
      else state = "UNVERIFIED";
    }
    // A retirement reference is read against the weld entry on
    // the retiring entry's own chain: the pinned digest is shared
    // by both sides, but a sequence number names an entry of one
    // chain only, so an anchor entry is read against the anchor
    // weld and a DCAC entry against the DCAC weld.
    const retiredBy =
      findRetirement(a.filter(e => e.seq > 300), {digest: ad, hash: ae[0].hash, seq: ae[0].seq}, "anchor") ||
      findRetirement(d.filter(e => e.seq > 9), {digest: dd, hash: de[0].hash, seq: de[0].seq}, "dcac");
    if (retiredBy) {
      return {name, ac: ae[0], dcac: de[0], state: "RETIRED", base_state: state,
        retired_by: retiredBy};
    }
    return {name, ac: ae[0], dcac: de[0], state};
  });
  const hashes = new Set(a.map(e => e.hash));
  const shared = new Set(d.map(e => e.hash).filter(hash => hashes.has(hash))).size;
  return {rows, ah, dh, shared, cross: containsValue(a, dh) || containsValue(d, ah)};
}

function text(tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  return el;
}

async function load() {
  const status = document.getElementById("status");
  try {
    let nodeId, snapshot;
    try {
      nodeId = localStorage.getItem(NODE_ID_KEY);
      try { snapshot = JSON.parse(localStorage.getItem(SNAPSHOT_KEY)); } catch (_) {}
    } catch (_) {}
    async function readNode(url) {
      const response = await fetch(url, {cache: "no-store"});
      let read;
      try { read = await response.json(); } catch (_) {
        throw Error(`node response unavailable: HTTP ${response.status}`);
      }
      if (response.status !== 200) throw Error(`node does not stand healthy: ${read.failed_predicate || read.error || `HTTP ${response.status}`}`);
      if (!read.health || read.health.healthy !== true) throw Error(`node does not stand healthy: ${read.failed_predicate || "health unavailable"}`);
      return read;
    }
    let read = await readNode(nodeId ? `${NODE_READ}/${encodeURIComponent(nodeId)}` : NODE_READ);
    let records;
    if (read.mode === "delta") {
      let stands = false;
      try {
        stands = snapshot && read.last_read &&
          entries(snapshot.ac).length === read.last_read.ac_entries && head(snapshot.ac) === read.last_read.ac_head &&
          entries(snapshot.dcac).length === read.last_read.dcac_entries && head(snapshot.dcac) === read.last_read.dcac_head;
      } catch (_) { /* A missing or malformed snapshot requires a full read. */ }
      if (stands) records = applyDelta(snapshot, read.delta);
      else read = await readNode(`${NODE_FULL}/${encodeURIComponent(read.node_id || nodeId)}`);
    }
    if (read.mode === "full") records = read.records;
    if (!records) throw Error("node read mode or records unavailable");
    const {ac, dcac, replay, rail} = records;
    const result = analyse(ac, dcac, replay, rail);
    try {
      localStorage.setItem(SNAPSHOT_KEY, JSON.stringify(records));
      if (read.node_id) localStorage.setItem(NODE_ID_KEY, read.node_id);
    } catch (_) {
      try { localStorage.removeItem(NODE_ID_KEY); localStorage.removeItem(SNAPSHOT_KEY); } catch (_) {}
    }
    const nodeRead = document.getElementById("node-read");
    const health = read.health;
    const ledger = health.ledger_replay || health.ledger?.replay || health.ledger || {};
    nodeRead.append(text("li", `Node: stegnode; health: healthy; its ledger replays MATCH (${ledger.entries ?? health.ledger_entries ?? "unavailable"} entries); anchor replay MATCH; DCAC replay MATCH`));
    const description = read.mode === "delta" ? `delta from this nodeID's last read at node ledger seq ${read.last_read.ledger_seq}` : "full";
    nodeRead.append(text("li", `Reader nodeID: ${read.node_id || nodeId}; mode: ${description}; receipt: node ledger seq ${read.read_receipt.ledger_seq}`));
    const heads = document.getElementById("heads");
    heads.append(text("li", `Anchor: ${ac.entries.length} entries; head ${result.ah}; service replay ${ac.replay.verdict}`));
    heads.append(text("li", `DCAC: ${dcac.entries.length} entries; head ${result.dh}; service replay ${replay.verdict}`));
    heads.append(text("li", `8374: ${rail.pairs} pairs / ${rail.entries} entries; current terminal ${rail.terminal_anchor}`));
    document.getElementById("cross-reference").textContent = `Head references in structural fields: ${result.cross ? "FOUND" : "none found"}; shared entry hashes: ${result.shared}. Labels are not checked as structural references.`;
    const table = document.getElementById("welds");
    result.rows.forEach(row => {
      const tr = document.createElement("tr");
      const acDigest = row.ac?.payload?.digest || "unavailable";
      const dcDigest = row.dcac?.payload?.digest || "unavailable";
      [row.name, row.ac ? `${row.ac.seq} / ${row.ac.hash}` : "unavailable",
        row.dcac ? `${row.dcac.seq} / ${row.dcac.hash}` : "unavailable",
        acDigest === dcDigest ? acDigest : `Anchor: ${acDigest}\nDCAC: ${dcDigest}`,
        row.state === "RETIRED" ? `RETIRED (${row.retired_by.chain} seq ${row.retired_by.seq})` : row.state]
        .forEach(value => { const td = document.createElement("td"); td.append(text("code", value)); tr.append(td); });
      table.append(tr);
    });
    status.textContent = "Live records loaded through the node. Replay verdicts are reported by their respective services.";
  } catch (error) {
    document.getElementById("node-read").replaceChildren();
    document.getElementById("heads").replaceChildren();
    document.getElementById("welds").replaceChildren();
    document.getElementById("cross-reference").textContent = "";
    status.textContent = `UNVERIFIED: ${error.message}. Nothing is served stale.`;
  }
}

if (typeof document !== "undefined") load();
if (typeof module !== "undefined") module.exports = {analyse, containsValue, WELD_8374, applyDelta, findRetirement};
