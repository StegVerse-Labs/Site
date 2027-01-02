// anchor-door: the anchor service's machine door in stage-and-establish
// form (DOOR__CONVERSION__01, 2026-12-24). Stateless. A presentation is
// verified against public records (the rail's published chain and the
// published anchor chain), the entry is fold-computed under
// ANCHOR__WRITER__RULE__01 in the writer's canonical form, and the
// computed entry is STAGED in KV. Staging is not issuance: the entry
// enters the chain only through the publish -> workflow-establish ->
// mirror-sync cycle.
const AC_EXPORT = "https://stegverse.org/recheck/data/ac-chain.json";
const EP_EXPORT = "https://8374.stegverse.org/chain/export.ndjson";
const CHAIN4_EXPORT = "https://4lph4.stegverse.org/chain4.json";
const TIER_MIN_4LPH4 = 15000;
const ATTEST_PUBKEY_B64 = "HG50518jUY2UDm1OmlZ0cWT8lYRL0sv3VAXAxjHeN3k=";
const ATTEST_MAX_AGE_SECONDS = 1800;

function b64ToBytes(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

async function verifyAttestation(att) {
  if (!att || typeof att !== "object") return "fee_attestation must be the signed attestation object issued by the fee-attestation route";
  if (att.type !== "ANCHOR_FEE_ATTESTATION_V1") return "fee_attestation type is not ANCHOR_FEE_ATTESTATION_V1";
  if (att.rail !== "stripe" || typeof att.ref !== "string" ||
      !(att.ref.startsWith("pi_") || att.ref.startsWith("cs_"))) {
    return "the attestation does not name a Stripe payment reference";
  }
  if (att.status !== "settled") return `the attested payment stands ${att.status}, not settled`;
  if (att.amount_cents !== 300 || att.currency !== "usd") {
    return `the attested payment stands at ${att.amount_cents} ${att.currency}, not the ratified fee of 300 usd`;
  }
  const checked = Date.parse(att.checked_at);
  if (!checked || Math.abs(Date.now() - checked) > ATTEST_MAX_AGE_SECONDS * 1000) {
    return "the attestation's check time is outside its freshness window; obtain a fresh attestation from the fee-attestation route";
  }
  const stmt = {};
  for (const k of Object.keys(att)) if (k !== "signature") stmt[k] = att[k];
  const msg = new TextEncoder().encode(ensureAscii(canon(stmt)));
  let sig;
  try { sig = b64ToBytes(att.signature); } catch { return "the attestation signature is not readable base64"; }
  if (sig.length !== 64) return "the attestation signature is not a 64-byte Ed25519 signature";
  let ok = false;
  try {
    const key = await crypto.subtle.importKey(
      "raw", b64ToBytes(ATTEST_PUBKEY_B64), { name: "Ed25519" }, false, ["verify"]);
    ok = await crypto.subtle.verify("Ed25519", key, sig, msg);
  } catch {
    return "the attestation signature does not verify against the pinned attestation key";
  }
  if (!ok) return "the attestation signature does not verify against the pinned attestation key";
  return null;
}
const GOVERNING_RULE = "ANCHOR__WRITER__RULE__01";
const GOVERNING_RULE_NOTE = "Dated rule artifact ANCHOR__WRITER__RULE__01 (2026-12-18) governs this entry. The writer loads the artifact from its own record and verifies its SHA-256 against its pin before naming it, per CURE-2.";
const FEE_LEG = "SETTLED_AT_MACHINE_DOOR - the settled crossing is the act price at the machine door (0.015 tier) and no separate fee is owed; the human-door price of the same act is $3.00, collected by the anchor fee leg (Stripe \"Anchor issuance\") and recorded in this field when that leg is presented";
const TIER_MIN_8374 = 15000;
const NULL_DIGEST = "0".repeat(64);

function canon(o) {
  if (o === null) return "null";
  if (Array.isArray(o)) return "[" + o.map(canon).join(",") + "]";
  if (typeof o === "object") {
    return "{" + Object.keys(o).sort().map(
      k => JSON.stringify(k) + ":" + canon(o[k])).join(",") + "}";
  }
  return JSON.stringify(o);
}
function ensureAscii(s) {
  let out = "";
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c >= 0x80) out += "\\u" + c.toString(16).padStart(4, "0");
    else out += s[i];
  }
  return out;
}
async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256",
    new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(
    b => b.toString(16).padStart(2, "0")).join("");
}
async function entryHash(seq, prev, payload) {
  return sha256hex(ensureAscii(canon({ seq, prev, payload })));
}
function fail(status, predicate) {
  return new Response(JSON.stringify(
    { ok: false, error: "presentation does not verify; nothing staged",
      failed_predicate: predicate }),
    { status, headers: { "content-type": "application/json" } });
}

async function verify8374(pairId) {
  const res = await fetch(EP_EXPORT);
  if (!res.ok) return { failed: "8374 chain export could not be read at presentation time" };
  const text = await res.text();
  const entries = text.split("\n").filter(l => l.trim()).map(l => JSON.parse(l));
  const tiers = {};
  for (const e of entries) {
    const c = e.content || {};
    if (c.kind === "RECEIPT_ENDPOINT_SIDE") {
      tiers[c.pair_id] = (c.crossing || {}).tier;
    }
  }
  let lastFail = null;
  for (const e of entries) {
    const c = e.content || {};
    const s = c.settlement || {};
    if (c.kind === "SETTLEMENT_ENDPOINT_SIDE" && c.settles_pair_id === pairId) {
      if (s.status !== "SETTLED" || !s.tx_hash) {
        lastFail = `8374 pair ${pairId} settlement status is ${s.status}, not SETTLED with a tx hash`;
        continue;
      }
      if (tiers[pairId] !== "full-evaluation") {
        lastFail = `8374 pair ${pairId} crossed at tier ${tiers[pairId]}, not full-evaluation`;
        continue;
      }
      if (parseInt(s.value_micro_usdc || 0) < TIER_MIN_8374) {
        lastFail = `8374 pair ${pairId} settled value below the full-evaluation minimum`;
        continue;
      }
      return { evidence: { rail: "8374", pair_id: pairId,
        tier: "full-evaluation", value_micro_usdc: s.value_micro_usdc,
        asset: "USDC (Base)", tx_hash: s.tx_hash,
        settlement_entry_hash: e.hash } };
    }
  }
  return { failed: lastFail || `no SETTLEMENT entry settling pair ${pairId} on the 8374 chain` };
}

async function verify4lph4(pairId) {
  const res = await fetch(CHAIN4_EXPORT);
  if (!res.ok) return { failed: "the 4LPH4 chain export could not be read at presentation time" };
  const chain = await res.json();
  if (chain.verdict !== "MATCH") {
    return { failed: "the published 4LPH4 chain does not replay to MATCH; nothing staged on a broken record" };
  }
  for (const e of chain.segment || []) {
    const b = e.body || {};
    if (e.kind === "SETTLEMENT" && e.pair_id === pairId) {
      if (b.state !== "SETTLED" && b.state !== "SETTLED_AT_PRESENTATION") {
        return { failed: `4LPH4 pair ${pairId} settlement state is ${b.state}, not SETTLED` };
      }
      if (b.tier !== "anchor") {
        return { failed: `4LPH4 pair ${pairId} settled at tier ${b.tier}, not the anchor tier` };
      }
      if (parseInt(b.amount_base_units || 0) < TIER_MIN_4LPH4) {
        return { failed: `4LPH4 pair ${pairId} settled amount below the anchor tier minimum` };
      }
      if (!b.txid) {
        return { failed: `4LPH4 pair ${pairId} settlement carries no txid` };
      }
      return { evidence: { rail: "4lph4", pair_id: pairId, tier: "anchor",
        amount_base_units: b.amount_base_units, asset: "USDT (TRC-20)",
        settlement_state: b.state, txid: b.txid,
        settlement_entry_hash: e.hash } };
    }
  }
  return { failed: `no SETTLEMENT entry for pair ${pairId} on the 4LPH4 chain` };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/anchor/issue") {
      return new Response("not found", { status: 404 });
    }
    if (request.method !== "POST") {
      return new Response("method not allowed", { status: 405 });
    }
    let req;
    try { req = await request.json(); }
    catch { return fail(400, "request body must be a JSON presentation"); }
    const digest = req.digest;
    const label = req.label;
    if (typeof digest !== "string" || !/^[0-9a-f]{64}$/.test(digest)) {
      return fail(400, "digest must be a 64-char lowercase hex SHA-256");
    }
    if (digest === NULL_DIGEST) {
      return fail(400, "the null digest anchors nothing");
    }
    if (typeof label !== "string" || !label) {
      return fail(400, "label must be a non-empty string");
    }
    const feeAtt = req.fee_attestation || null;
    if (req.fee_ref && !feeAtt) {
      return fail(422, "a bare fee_ref cannot verify at the edge: the fee evidence sits behind Stripe under SKAP-governed warrant release. Obtain the signed attestation from the fee-attestation route (POST ac.stegverse.org/anchor/fee-attest with your fee_ref) and present it here as fee_attestation (DOOR__CONVERSION__03).");
    }
    let ref = null;
    if (!feeAtt) {
      const pr = req.payment_ref;
      if (typeof pr === "string" && pr.includes(":")) {
        const i = pr.indexOf(":");
        ref = { rail: pr.slice(0, i).trim().toLowerCase(),
                pair_id: pr.slice(i + 1).trim() };
      } else if (pr && typeof pr === "object") {
        ref = { rail: String(pr.rail || "").trim().toLowerCase(),
                pair_id: String(pr.pair_id || "").trim() };
      }
      if (!ref || !ref.pair_id) {
        return fail(400, "payment_ref must name rail (8374|4lph4) and pair_id, or present fee_attestation for the human leg");
      }
      if (ref.rail !== "8374" && ref.rail !== "4lph4") {
        return fail(400, "payment_ref must name rail (8374|4lph4) and pair_id");
      }
    }
    // The published anchor chain: replay it, then check consumption.
    const acRes = await fetch(AC_EXPORT);
    if (!acRes.ok) return fail(502, "the published anchor chain could not be read at presentation time");
    const ac = await acRes.json();
    const entries = ac.entries;
    let prev = "GENESIS";
    for (let i = 0; i < entries.length; i++) {
      const e = entries[i];
      const h = await entryHash(e.seq, e.prev, e.payload);
      if (e.seq !== i + 1 || e.prev !== prev || h !== e.hash) {
        return fail(502, "the published anchor chain does not replay to MATCH; nothing staged on a broken record");
      }
      prev = e.hash;
    }
    if (feeAtt) {
      for (const e of entries) {
        const p = (e.payload || {}).payment || {};
        const fl = p.fee_leg || {};
        if (fl.rail === "stripe" && fl.ref === feeAtt.ref) {
          return fail(409, `stripe payment ${feeAtt.ref} already backs anchor seq ${e.seq} as its fee leg`);
        }
      }
    } else {
      for (const e of entries) {
        const p = (e.payload || {}).payment || {};
        const r = p.ref || {};
        if (p.standing === "PAID" && r.rail === ref.rail && r.pair_id === ref.pair_id) {
          return fail(409, `crossing ${ref.rail}:${ref.pair_id} already backs anchor seq ${e.seq}`);
        }
      }
    }
    // Idempotent per payment: a presentation already staged returns
    // its staged entry, never a second candidate over the same head.
    const indexKey = feeAtt
      ? `by-fee/stripe/${feeAtt.ref}`
      : `by-payment/${ref.rail}/${ref.pair_id}`;
    const priorHash = await env.STAGING.get(indexKey);
    if (priorHash) {
      const prior = await env.STAGING.get(priorHash);
      if (prior) {
        const stagedPrior = JSON.parse(prior);
        if (stagedPrior.entry.payload.digest === digest) {
          return new Response(JSON.stringify({
            ok: true, staged: true, standing: "STAGED",
            already_staged: true,
            seq: stagedPrior.entry.seq, hash: stagedPrior.entry.hash,
            base_head: stagedPrior.base_head,
            note: "this payment already stands staged with this digest; the staged entry is returned unchanged"
          }), { status: 200, headers: { "content-type": "application/json" } });
        }
        return fail(409, `payment already stands staged for a different digest (staged entry ${priorHash})`);
      }
    }
    let payment, stagedEvidence;
    if (feeAtt) {
      const attErr = await verifyAttestation(feeAtt);
      if (attErr) return fail(422, attErr);
      const feeEvidence = {
        rail: feeAtt.rail, ref: feeAtt.ref, kind: feeAtt.kind,
        amount_cents: feeAtt.amount_cents, currency: feeAtt.currency,
        status: feeAtt.status,
        warrant_jti_sha256: feeAtt.warrant_jti_sha256,
        authority_release_hash: feeAtt.authority_release_hash,
        authority_chain_head: feeAtt.authority_chain_head
      };
      payment = { ref: null, standing: "PAID", basis: null,
        crossing_leg: "NOT_PRESENTED", fee_leg: feeEvidence };
      stagedEvidence = feeAtt;
    } else {
      const v = ref.rail === "8374"
        ? await verify8374(ref.pair_id)
        : await verify4lph4(ref.pair_id);
      if (v.failed) return fail(422, v.failed);
      payment = { ref, standing: "PAID", basis: v.evidence, fee_leg: FEE_LEG };
      stagedEvidence = v.evidence;
    }
    const now = new Date();
    const issued_at = now.toISOString().slice(0, 19) + "Z";
    const payload = {
      digest, label, issued_at, payment,
      back_reference: "ABSENT_NO_REFERENT",
      governing_rule: GOVERNING_RULE,
      governing_rule_note: GOVERNING_RULE_NOTE,
      reopening_condition: "NOT_INDETERMINATE"
    };
    const seq = entries.length + 1;
    const hash = await entryHash(seq, prev, payload);
    const entry = { seq, prev, payload, hash };
    const staged = { entry, evidence: stagedEvidence, base_head: prev,
      base_entries: entries.length, staged_at: issued_at,
      door: "anchor-door worker (DOOR__CONVERSION__01-03)" };
    await env.STAGING.put(hash, JSON.stringify(staged));
    await env.STAGING.put(indexKey, hash);
    return new Response(JSON.stringify({
      ok: true, staged: true, standing: "STAGED",
      seq, hash, base_head: prev,
      note: "staging is not issuance: the entry enters the chain through the publish -> workflow-establish -> mirror-sync cycle; its coordinates are final when the establishment lands"
    }), { status: 201, headers: { "content-type": "application/json" } });
  }
};
