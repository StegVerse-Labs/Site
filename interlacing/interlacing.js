"use strict";

const SOURCES = [
  "https://ac.stegverse.org/anchor/chain",
  "https://dcac.stegverse.org/dcac/chain",
  "https://dcac.stegverse.org/dcac/replay",
  "https://8374.stegverse.org/chain/manifest.json"
];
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
    const records = await Promise.all(SOURCES.map(async url => {
      const response = await fetch(url, {cache: "no-store"});
      if (!response.ok) throw Error(`${url}: HTTP ${response.status}`);
      return response.json();
    }));
    const [ac, dcac, replay, rail] = records;
    const result = analyse(ac, dcac, replay, rail);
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
        acDigest === dcDigest ? acDigest : `Anchor: ${acDigest}\nDCAC: ${dcDigest}`, row.state]
        .forEach(value => { const td = document.createElement("td"); td.append(text("code", value)); tr.append(td); });
      table.append(tr);
    });
    status.textContent = "Live records loaded. Replay verdicts are reported by their respective services.";
  } catch (error) {
    status.textContent = `UNVERIFIED: live records could not be read or parsed (${error.message}). Cross-origin access may be unavailable.`;
  }
}

if (typeof document !== "undefined") load();
if (typeof module !== "undefined") module.exports = {analyse, containsValue, WELD_8374};
