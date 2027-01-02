// skaprelease.js — the SKAP release-reach requester surface
// (DOOR__CONVERSION__08 build step 5), carried in the merged
// Worker beside the crossing surface.
//
// Step 5's discharge names a requester on a surface other than
// the signing host, presenting {payload_digest,
// authorization_ref} and receiving {signature, receipt pair},
// with the requester's verification proved from the requester
// side. This module is that requester surface:
//
//   POST /skap-release/present — the presentation, forwarded
//     verbatim to the release-reach executor's public face
//     (skap-release.stegverse.org, the tunnel hostname placed
//     for this leg). The executor admits the presentation under
//     the signing operation's own predicates, the governed
//     retrieval runs under a per-act release with the
//     Authority's unwrap served per act, and the answer —
//     {signature, receipt pair} on ALLOW, a six-field refusal
//     otherwise — returns through this surface. Nothing is
//     stored, cached, or held here: this surface carries the
//     request to the custody act and the signature back, and
//     it is never where key material is released — the scoping
//     graded the edge conformant for exactly this carriage and
//     non-conformant as the act's executing context, and this
//     module holds that line.
//
//   POST /skap-release/verify {payload_digest, signature,
//     pair_id} — the requester-side verification, executed
//     here, not taken from any server's say-so: the published
//     operation export is fetched from stegverse.org/skap/data
//     and re-folded under the chain's own rule (every index,
//     prev linkage, and entry digest recomputed with the
//     bundle's verified canon core), the manifest must agree,
//     the named pair must stand in the fold with its content
//     binding the presented digest, the pinned public address,
//     and the presented signature's SHA-256 — and the signature
//     itself must recover, under the bundle's verified
//     secp256k1 core, to the specimen's pinned public address.
//     A cure is not a pass and a component check is not the
//     outer path: this is the whole verification a requester
//     runs, run where the requester stands.
//
//   GET /skap-release/health — this surface's own state: the
//     executor face's health, read through at query time.

import { sha256Hex, entryDigest } from "./canon.js";
import { recoverAddress } from "./secp256k1.js";

const SKAP_DATA = "https://stegverse.org/skap/data";
const EXECUTOR_FACE = "https://skap-release.stegverse.org";
const PINNED_ADDRESS =
  "0x7721aB66161e60fCcA59CCe2A86817cbdd9b16Be";

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj, null, 1), {
    status,
    headers: { "content-type": "application/json",
               "access-control-allow-origin": "*" },
  });
}

function hexToBytes(hex) {
  const h = hex.startsWith("0x") ? hex.slice(2) : hex;
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function derBytesToBigInt(bytes) {
  let v = 0n;
  for (const b of bytes) v = (v << 8n) | BigInt(b);
  return v;
}

// DER-encoded ECDSA signature -> {r, s}, or null. The signing
// operation's signature form (DER hex), distinct from the
// door's 65-byte presenter form recoverSigner takes.
function derParse(sig) {
  if (sig[0] !== 0x30 || (sig[1] & 0x80)) return null;
  let i = 2;
  if (sig[i] !== 0x02) return null;
  const rLen = sig[i + 1];
  const r = derBytesToBigInt(sig.slice(i + 2, i + 2 + rLen));
  i += 2 + rLen;
  if (sig[i] !== 0x02) return null;
  const sLen = sig[i + 1];
  const s = derBytesToBigInt(sig.slice(i + 2, i + 2 + sLen));
  return { r, s };
}

async function present(request) {
  const body = await request.text();
  const res = await fetch(EXECUTOR_FACE + "/present", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body,
  });
  return new Response(await res.text(), {
    status: res.status,
    headers: { "content-type": "application/json",
               "access-control-allow-origin": "*" },
  });
}

async function verify(request) {
  const body = await request.json();
  const pd = body.payload_digest;
  const sigHex = body.signature;
  const pairId = body.pair_id;
  const checks = {};
  // the signature side: recovery to the pinned address
  let recovered = [];
  try {
    const sig = hexToBytes(sigHex);
    const parsed = derParse(sig);
    checks.signature_is_der = parsed !== null;
    if (parsed) {
      const digestBytes = hexToBytes(pd);
      for (const recid of [0, 1]) {
        const addr = recoverAddress(
          digestBytes, parsed.r, parsed.s, recid);
        if (addr) recovered.push(addr);
      }
    }
  } catch (e) {
    checks.signature_is_der = false;
  }
  checks.signature_recovers_pinned_address = recovered.some(
    a => a.toLowerCase() === PINNED_ADDRESS.toLowerCase());
  // the fold side: the pair against the published record
  const [expRes, manRes] = await Promise.all([
    fetch(SKAP_DATA + "/export.ndjson"),
    fetch(SKAP_DATA + "/manifest.json"),
  ]);
  const text = await expRes.text();
  const manifest = await manRes.json();
  const lines = text.split("\n").filter(l => l.trim());
  let prev = "GENESIS";
  let foldOk = true;
  const pairs = {};
  let i = 0;
  for (const line of lines) {
    const e = JSON.parse(line);
    i += 1;
    if (e.i !== i || e.prev !== prev) foldOk = false;
    const d = await entryDigest(e.prev, e.content);
    if (d !== e.hash) foldOk = false;
    prev = e.hash;
    (pairs[e.content.pair_id] =
      pairs[e.content.pair_id] || []).push(e.content);
  }
  checks.fold_recomputes = foldOk;
  checks.fold_entries = i;
  checks.fold_pairs = Object.keys(pairs).length;
  checks.fold_head = prev;
  checks.manifest_agrees =
    manifest.entries === i &&
    manifest.pairs === Object.keys(pairs).length &&
    manifest.terminal_anchor === prev;
  const members = pairs[pairId] || [];
  checks.pair_in_published_fold = members.length === 2;
  if (members.length === 2) {
    const c0 = members.find(m => m.index_in_pair === 0);
    checks.pair_binds_payload_digest =
      c0.payload_digest === pd;
    checks.pair_names_pinned_address =
      c0.public_address === PINNED_ADDRESS;
    checks.pair_binds_signature =
      (await sha256Hex(hexToBytes(sigHex))) ===
      c0.signature_sha256;
    checks.pair_disposition_allow =
      c0.disposition === "ALLOW";
  }
  const verdict = Object.values(checks).every(
    v => v === true || typeof v === "number" ||
         typeof v === "string")
    && checks.signature_recovers_pinned_address
    && checks.fold_recomputes && checks.manifest_agrees
    && checks.pair_in_published_fold
    && checks.pair_binds_payload_digest
    && checks.pair_names_pinned_address
    && checks.pair_binds_signature
    && checks.pair_disposition_allow
    ? "MATCH" : "MISMATCH";
  return json({
    verdict, pair_id: pairId, checks,
    recovered_addresses: recovered,
    pinned_address: PINNED_ADDRESS,
    verified_from: "the requester surface (this Worker), "
      + "against the published fold at " + SKAP_DATA,
  });
}

export async function handleSkapRelease(request, url) {
  if (!url.pathname.startsWith("/skap-release")) return null;
  try {
    if (url.pathname === "/skap-release/present" &&
        request.method === "POST") {
      return await present(request);
    }
    if (url.pathname === "/skap-release/verify" &&
        request.method === "POST") {
      return await verify(request);
    }
    if (url.pathname === "/skap-release/health" &&
        request.method === "GET") {
      const res = await fetch(EXECUTOR_FACE + "/health");
      return json({
        status: "ok", surface: "skap-release (requester)",
        executor_face: EXECUTOR_FACE,
        executor: await res.json(),
      });
    }
  } catch (e) {
    return json({ error: String(e) }, 502);
  }
  return json({ error: "not found" }, 404);
}
