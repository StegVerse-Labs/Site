#!/usr/bin/env node
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
if (!globalThis.crypto) globalThis.crypto = require("node:crypto").webcrypto;
const vault = require("../stegos-node/skap-vault.js");
const site = fs.readFileSync(require.resolve("../index.html"), "utf8");
const nodePage = fs.readFileSync(require.resolve("../stegos-node/stegverse-me-resolver.html"), "utf8");
const rootPage = fs.readFileSync(require.resolve("../stegos-node/stegverse-me-origin-root.html"), "utf8");

class MemoryStorage {
  constructor() { this.values = new Map(); }
  getItem(key) { return this.values.has(key) ? this.values.get(key) : null; }
  setItem(key, value) { this.values.set(key, String(value)); }
}

(async function () {
  const storage = new MemoryStorage();
  const nodeId = "SV-NODE-test-local-only";
  const initialized = await vault.initialize(nodeId, storage);
  assert.equal(initialized.created, true);
  assert.equal(initialized.state.record.entries[0].receipt, "StegVerse-Labs/Site#1");
  const publicKey = await crypto.subtle.importKey(
    "jwk", initialized.state.keys.public_key_jwk, { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"]
  );
  const publicBytes = await crypto.subtle.exportKey("raw", publicKey);
  const fingerprint = Buffer.from(await crypto.subtle.digest("SHA-256", publicBytes)).toString("hex");
  assert.equal(initialized.state.record.entries[0].public_key_fingerprint, fingerprint);
  assert.equal((await vault.replay(initialized.state.record)).checked, 1);

  const sealed = await vault.seal(nodeId, "recovery phrase", "private-value-never-listed", storage);
  const stored = storage.getItem(vault.storageKey(nodeId));
  assert.equal(stored.includes("private-value-never-listed"), false);
  assert.equal(await vault.unseal(nodeId, sealed.entry_id, storage), "private-value-never-listed");
  const standing = await vault.replay(JSON.parse(stored).record);
  assert.equal(standing.active_entries.length, 1);
  assert.equal(standing.active_entries[0].label, "recovery phrase");
  assert.equal(standing.active_entries[0].ciphertext.includes("private-value-never-listed"), false);

  const exported = await vault.exportCustody(nodeId, storage);
  assert.equal(exported.private_key_included, true);
  assert.equal(exported.record.entries[0].receipt, "StegVerse-Labs/Site#1");

  const tampered = structuredClone(exported.record);
  tampered.entries[1].label = "changed";
  await assert.rejects(vault.replay(tampered), /signature or digest mismatch/);

  const afterDelete = await vault.deleteEntry(nodeId, sealed.entry_id, storage);
  assert.equal(afterDelete.active_entries.length, 0);
  assert.equal(afterDelete.checked, 3);
  await assert.rejects(vault.unseal(nodeId, sealed.entry_id, storage), /not standing/);

  const otherNode = await vault.initialize("SV-NODE-other", storage);
  assert.notEqual(otherNode.state.record.node_id_sha256, initialized.state.record.node_id_sha256);
  assert.equal((await vault.kvProjection(nodeId, storage)).grade, "NOT_INSTALLED");

  const kvEntry = { seq: 1, ts: "2026-01-01T00:00:00.000Z", act: "kv_stage", refs: { stage: "3" }, prev: vault.GENESIS };
  kvEntry.hash = await vault.sha256(kvEntry.prev + "\n" + vault.canonical(kvEntry));
  storage.setItem("sl-kv-" + nodeId, JSON.stringify({ node: nodeId, chain: [kvEntry] }));
  const projection = await vault.kvProjection(nodeId, storage);
  assert.equal(projection.installed, true);
  assert.equal(projection.grade, "REPLAY MATCH");
  assert.equal(projection.head, kvEntry.hash);
  kvEntry.refs.stage = "5";
  storage.setItem("sl-kv-" + nodeId, JSON.stringify({ node: nodeId, chain: [kvEntry] }));
  assert.equal((await vault.kvProjection(nodeId, storage)).grade, "REPLAY FAIL");

  assert.match(site, /<button id="skap-vault-entry" type="button">SKAP Vault<\/button>/);
  assert.match(rootPage, /location\.replace\(href\)/);
  assert.match(rootPage, /StegVerseOpaqueNodeResolver\.resolve\(evidence/);
  assert.match(rootPage, /history\.replaceState/);
  assert.match(nodePage, /StegVerseSkapVault\.mount\(x\.node\.node_id\)/);
  assert.match(nodePage, /id="kv-projection"/);
  assert.match(nodePage, /id="vault-state"/);
  console.log("SKAP_VAULT_TEST_PASS");
  console.log("PRIVATE_VALUE_STORED_AS_CIPHERTEXT=true");
  console.log("GENESIS_RECEIPT=StegVerse-Labs/Site#1");
  console.log("AUTHORITY_EFFECT=NONE");
}()).catch(function (error) {
  console.error(error);
  process.exit(1);
});
