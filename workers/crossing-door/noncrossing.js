// noncrossing.js — the non-crossing classes in Worker form
// (DOOR-NONCROSSING-CLASSES-001, the DOOR__CONVERSION__07
// remainder executed directly, 2026-12-26): FOLD, SIGNATURE,
// REFUND, AUTHORIZATION, REVOCATION, TRANSCRIPT and the
// DOWNSTREAM singletons, ported faithfully from the two host
// implementations they convert — the endpoint's constructors
// and decisions (machine-economy-endpoint/endpoint.py) and the
// crossing door's verifiers (crossing_door.py). No parallel
// machinery: every construction below is its endpoint writer
// with the lock and the append removed (the surface constructs
// records over the act fold and returns them; custody and
// establishment are the caller's, in custody.js's form), and
// every verifier is its door verifier with the ChainState
// replaced by the act fold. Refusal codes, six-field details,
// member kinds, zk fields and governing rules are carried
// verbatim; where the endpoint's text interpolates a value
// from its fold, the port interpolates the same value from
// the act fold.
//
// Like evaluate.js, this module is a pure function of its
// inputs: the published fold (fold.js), the staged run the
// act carries, the act's own presentation, and public reads
// (Base, for the EIP-1271 revocation path — the door's own
// _rpc form carried to a fetch). It holds no state, no key,
// and no host file.
//
// Two determinations taken at the conversion, both stated in
// the run's Phase 0 record and in DOOR__CONVERSION__07's
// discharging amendment:
//  - AUTHORIZATION: the tier set is read from the published
//    fold's EVALUATION payments (a tier the record has never
//    priced fails closed), and the amount cap is supplied
//    explicitly by the act — the form holds no quote
//    machinery and invents none (the endpoint's own answer
//    when its quote is unavailable is a 422).
//  - TRANSCRIPT: the endpoint's step capture was in-process
//    co-residence, a host accident rather than a form. The
//    steps are presenter-carried in the converted form: each
//    converted act's response carries its step in the
//    endpoint's step forms, and the closing act presents the
//    run's steps as captured — digests and public addresses
//    only, never wallet internals, the capture discipline
//    stated on the act.
//
// Recorded-by: pairs the surface constructs carry the
// assembled surface's name on their endpoint-side members —
// the standing precedent of the converted EVALUATION pairs
// (PAIR-000732, PAIR-000745: "crossing-door worker-form
// surface (StegVerse LLC)"). Counterparty-side members keep
// the endpoint forms' own names (the payer, the signer, the
// refund's payer), which are content, not attribution.

import { canon, entryDigest, sha256Hex, utf8 } from "./canon.js";
import { keccak256 } from "./keccak.js";
import { recoverAddress } from "./secp256k1.js";
import { Refuse } from "./evaluate.js";
import { pairFirstContent, settledRecordFor } from "./fold.js";
import { nextPairId, pairNumberOf } from "./reservation.js";

export const SURFACE_RECORDED_BY =
  "crossing-door worker-form surface (StegVerse LLC)";

const ZK_BACK_ABSENT = "ABSENT_NO_REFERENT";
const ZK_NOT_INDETERMINATE = "NOT_INDETERMINATE";
const OWNING_GOAL = "MACHINE-ECONOMY-ENTRY-01 / BUILD-Q-13";
const OWNING_GOAL_Q18 = "MACHINE-ECONOMY-ENTRY-01 / BUILD-Q-18";
const DEFAULT_AUTHORIZATION_PAIR_SPAN = 100;

// The two-order trace governing rule, a stated constant of
// the record exactly as the endpoint carries it
// (TRACE_GOVERNING_RULE, the principal's direction of
// 2026-12-09): AUTHORIZATION, REVOCATION and TRANSCRIPT
// pairs issue under it; the remaining classes issue under
// the offer rule read from the published fold.
export const TRACE_GOVERNING_RULE = {
  artifact: "PRINCIPAL_DIRECTION_2026-12-09",
  version: "01", issued: "2026-12-09",
  project_id: "MACHINE-ECONOMY-ENTRY-01",
  direction: "two-order trace staging: the revocable "
    + "authorization instrument, revocation as the "
    + "payer's signed act, and step-capture transcripts "
    + "on the governed rails (the principal, 2026-12-09)"
};

function sixField(code, predicate, repair, retry, nextAttempt,
                  owning = OWNING_GOAL) {
  return {
    failure_code: code, failed_predicate: predicate,
    required_evidence_or_repair: repair,
    retry_entrypoint: retry, owning_goal: owning,
    next_attempt: nextAttempt
  };
}

function zkFields(governingRule, backReference,
                  reopeningCondition) {
  return {
    back_reference: backReference,
    governing_rule: governingRule,
    reopening_condition: reopeningCondition
  };
}

// The endpoint's _zk_reopening_from_detail, verbatim in
// substance: a refused pair's reopening condition composed
// from the six-field detail it carries.
function reopeningFromDetail(detail, disposition) {
  detail = detail || {};
  const repair = detail.required_evidence_or_repair;
  if (repair) {
    let cond = "Reopens on the evidence the refusal itself "
      + "names — '" + repair + "'";
    if (detail.retry_entrypoint) {
      cond += " — re-presented through '"
        + detail.retry_entrypoint + "'";
    }
    if (detail.next_attempt) {
      cond += "; per the record's next_attempt: '"
        + detail.next_attempt + "'";
    }
    return cond + ".";
  }
  if (detail.failed_predicate) {
    return "Reopens when the failed predicate named in this "
      + "pair's disposition detail no longer stands: '"
      + detail.failed_predicate + "'.";
  }
  return "Reopens on evidence curing this pair's disposition ("
    + disposition + "); no required-evidence statement stands "
    + "in the pair's disposition detail.";
}

// ---------------- byte helpers --------------------------------

function concatBytes(...parts) {
  let n = 0;
  for (const p of parts) n += p.length;
  const out = new Uint8Array(n);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}

function ncHexToBytes(hex) {
  const h = hex.startsWith("0x") ? hex.slice(2) : hex;
  if (h.length % 2 || /[^0-9a-fA-F]/.test(h)) return null;
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function bytesHex(bytes) {
  return [...bytes]
    .map(b => b.toString(16).padStart(2, "0")).join("");
}

function ncU256(n) {
  const out = new Uint8Array(32);
  let v = BigInt(n);
  for (let i = 31; i >= 0; i--) {
    out[i] = Number(v & 0xffn);
    v >>= 8n;
  }
  return out;
}

// ---------------- the act fold --------------------------------

// A fold view over a record list, in buildFold's shape — the
// verifiers and derivations below read folds only through
// .recs, .entries and .head.
export function foldView(recs) {
  return {
    recs,
    entries: recs.length,
    head: recs.length ? recs[recs.length - 1].hash : "GENESIS"
  };
}

// Construct one pair's two records over a fold view, exactly
// as the door's /present does (evaluate.js's constructPair,
// restated here over fold views so multi-record acts can
// extend the run in-act): member 1 carries member 0's hash
// as its pair_anchor.
export async function constructPairRecords(fold, a, b) {
  const ra = { i: fold.entries + 1, prev: fold.head, content: a };
  ra.hash = await entryDigest(fold.head, a);
  const b2 = { ...b, pair_anchor: ra.hash };
  const rb = { i: fold.entries + 2, prev: ra.hash, content: b2 };
  rb.hash = await entryDigest(ra.hash, b2);
  return [ra, rb];
}

export async function constructSingletonRecord(fold, content) {
  const rec = { i: fold.entries + 1, prev: fold.head, content };
  rec.hash = await entryDigest(fold.head, content);
  return rec;
}

// ---------------- shared derivations (the door's forms) -------

// The door's _refund_figures, verbatim in substance: the
// figures computed only from the pair's own payment evidence.
export function refundFigures(payment) {
  payment = payment || {};
  let total = payment.total_authorized_micro_usdc;
  if (total === undefined || total === null) {
    total = payment.value_micro_usdc;
  }
  let fee = payment.governance_fee_micro_usdc;
  if (fee === undefined || fee === null) {
    fee = payment.required_micro_usdc;
  }
  let charge = payment.settlement_charge_micro_usdc;
  if ((charge === undefined || charge === null)
      && total !== undefined && total !== null
      && fee !== undefined && fee !== null) {
    charge = total - fee;
  }
  let refundable = null;
  if (total !== undefined && total !== null
      && charge !== undefined && charge !== null) {
    refundable = total - charge;
  }
  return {
    total_paid_micro_usdc: total === undefined ? null : total,
    governance_fee_micro_usdc: fee === undefined ? null : fee,
    rail_costs_micro_usdc: charge === undefined ? null : charge,
    rail_cost_components: {
      settlement_charge_micro_usdc:
        payment.settlement_charge_micro_usdc
        === undefined ? null
        : payment.settlement_charge_micro_usdc,
      settlement_charge_quote:
        payment.settlement_charge_quote === undefined
          ? null : payment.settlement_charge_quote
    },
    refundable_micro_usdc: refundable,
    asset: payment.asset === undefined ? null : payment.asset,
    network: payment.network === undefined
      ? null : payment.network
  };
}

// The door's authorization_fold, over a fold's records: the
// authorization's standing derived, never stored.
// extraHeadSeq counts the presenting pair's own number in
// the head position, as the fold at issuance time counts
// the chain head the new pair extends.
export function authorizationFold(recs, authorizationId,
                                  atIso, extraHeadSeq = 0) {
  atIso = atIso || new Date().toISOString();
  let auth = null, authPairId = null, authDigest = null;
  let authI = null, revocation = null;
  let headPairSeq = extraHeadSeq;
  for (const r of recs) {
    const c = r.content;
    const pid = c.pair_id;
    if (pid) {
      const n = pairNumberOf(pid);
      if (n > headPairSeq) headPairSeq = n;
    }
    if (c.index_in_pair !== 0) continue;
    if (c.pair_class === "AUTHORIZATION") {
      const rec = c.authorization || {};
      if (rec.authorization_id === authorizationId) {
        auth = rec; authPairId = c.pair_id;
        authDigest = r.hash; authI = r.i;
      }
    } else if (c.pair_class === "REVOCATION"
        && c.disposition === "REVOKED"
        && authI !== null && r.i > authI) {
      const rec = c.revocation || {};
      if (rec.authorization_id === authorizationId
          && revocation === null) {
        revocation = { pair_id: c.pair_id, entry_i: r.i,
                       record: rec };
      }
    }
  }
  if (auth === null) {
    return { found: false, authorization_id: authorizationId };
  }
  let bound = auth.payer;
  if (!bound) {
    for (const r of recs) {
      const c = r.content;
      if (c.pair_class === "EVALUATION"
          && c.index_in_pair === 0
          && c.disposition === "ALLOW") {
        const az = (c.crossing || {}).authorization || {};
        if (az.authorization_id === authorizationId) {
          bound = (c.payment || {}).from;
          break;
        }
      }
    }
  }
  let spanBound = null;
  const sb = parseInt(auth.expires_pair_seq, 10);
  if (Number.isFinite(sb)) spanBound = sb;
  let state;
  if (revocation !== null) state = "REVOKED";
  else if (spanBound !== null && headPairSeq >= spanBound) {
    state = "EXPIRED";
  } else if (spanBound === null
      && atIso >= String(auth.expires_ts || "")) {
    state = "EXPIRED";
  } else state = "STANDING";
  return {
    found: true, authorization_id: authorizationId,
    authorization: auth, authorization_pair_id: authPairId,
    authorization_digest: authDigest, state,
    bound_payer: bound === undefined ? null : bound,
    revocation
  };
}

// The seal digest: SHA-256 over the canonical six-field core
// (the door's _seal_digest_of; the endpoint's seal_digest_of
// computes the identical value).
export async function sealDigestOf(seal) {
  const core = {};
  for (const k of ["sublane", "segment_index",
                   "terminal_anchor", "entry_count",
                   "pair_count", "prev_seal_digest"]) {
    core[k] = seal[k];
  }
  return sha256Hex(utf8(canon(core)));
}

// ---------------- revocation digests (the endpoint's forms) --

export function revocationPayload(authorizationId) {
  return { action: "REVOKE_AUTHORIZATION",
           authorization_id: authorizationId, rail: "8374" };
}

function revocationDigest(authorizationId) {
  const msg = utf8(canon(revocationPayload(authorizationId)));
  const prefix = utf8("\x19Ethereum Signed Message:\n"
    + String(msg.length));
  return keccak256(concatBytes(prefix, msg));
}

const REVOCATION_DOMAIN_TYPEHASH = keccak256(utf8(
  "EIP712Domain(string name,string version,uint256 chainId)"));
const REVOCATION_STRUCT_TYPEHASH = keccak256(utf8(
  "Revocation(string action,string authorization_id,string rail)"));

function revocationTypedDigest(authorizationId) {
  const p = revocationPayload(authorizationId);
  const dom = keccak256(concatBytes(
    REVOCATION_DOMAIN_TYPEHASH,
    keccak256(utf8("StegVerse Trace")),
    keccak256(utf8("1")),
    ncU256(8453n)));
  const structHash = keccak256(concatBytes(
    REVOCATION_STRUCT_TYPEHASH,
    keccak256(utf8(p.action)),
    keccak256(utf8(p.authorization_id)),
    keccak256(utf8(p.rail))));
  return keccak256(concatBytes(
    new Uint8Array([0x19, 0x01]), dom, structHash));
}

export function revocationSchemeDigest(scheme, authorizationId) {
  if (scheme === "EIP712_TYPED") {
    return revocationTypedDigest(authorizationId);
  }
  return revocationDigest(authorizationId);
}

export function revocationTypedData(authorizationId) {
  return {
    types: {
      EIP712Domain: [
        { name: "name", type: "string" },
        { name: "version", type: "string" },
        { name: "chainId", type: "uint256" }],
      Revocation: [
        { name: "action", type: "string" },
        { name: "authorization_id", type: "string" },
        { name: "rail", type: "string" }]
    },
    primaryType: "Revocation",
    domain: { name: "StegVerse Trace", version: "1",
              chainId: 8453 },
    message: revocationPayload(authorizationId)
  };
}

// ECDSA-recover the signer of a 65-byte r||s||v signature
// (v as 27/28 or 0/1) over a digest, or null — the door's
// _recover_signer, over secp256k1.js's recoverAddress.
export function recoverSignerOverDigest(digestBytes,
                                        signatureHex) {
  if (typeof signatureHex !== "string") return null;
  const sig = ncHexToBytes(signatureHex);
  if (!sig || sig.length !== 65) return null;
  const v = sig[64];
  const recid = (v === 27 || v === 28) ? v - 27 : v;
  if (recid !== 0 && recid !== 1) return null;
  try {
    return recoverAddress(digestBytes,
      BigInt("0x" + bytesHex(sig.slice(0, 32))),
      BigInt("0x" + bytesHex(sig.slice(32, 64))), recid);
  } catch (e) {
    return null;
  }
}

// Base reads for the EIP-1271 path: the door's RPC_URLS and
// its fail-over form, carried to fetches. An unanswered read
// verifies nothing.
const BASE_RPC_URLS = ["https://mainnet.base.org",
                       "https://base-rpc.publicnode.com"];

async function baseRpc(method, params) {
  for (const url of BASE_RPC_URLS) {
    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", id: 1,
                               method, params })
      });
      if (!res.ok) continue;
      const out = await res.json();
      if (out && typeof out.result === "string") {
        return out.result;
      }
    } catch (e) { /* the next URL answers, or none does */ }
  }
  return null;
}

const EIP1271_MAGIC = "1626ba7e";

// The door's _eip1271_valid: EIP-1271 isValidSignature
// against the payer's contract on Base. Returns
// [ok, detail].
export async function eip1271Valid(payer, digestBytes,
                                   signatureBytes) {
  try {
    const sel = keccak256(utf8(
      "isValidSignature(bytes32,bytes)")).slice(0, 4);
    const pad = (32 - (signatureBytes.length % 32)) % 32;
    const data = concatBytes(
      sel, digestBytes, ncU256(64),
      ncU256(signatureBytes.length), signatureBytes,
      new Uint8Array(pad));
    const result = await baseRpc("eth_call", [
      { to: payer, data: "0x" + bytesHex(data) }, "latest"]);
    const raw = (typeof result === "string"
      && result.startsWith("0x")) ? result.slice(2) : "";
    const out = raw ? ncHexToBytes(raw) : null;
    if (out && bytesHex(out.slice(0, 4)) === EIP1271_MAGIC) {
      return [true, "the wallet contract's isValidSignature "
        + "returned the EIP-1271 magic value 0x1626ba7e"];
    }
    return [false, "the wallet contract's isValidSignature "
      + "returned " + (out && out.length
        ? "0x" + bytesHex(out.slice(0, 4))
        : "no data (the payer address does not answer as "
          + "a contract)")
      + ", not the EIP-1271 magic value"];
  } catch (e) {
    return [false, "the EIP-1271 isValidSignature call "
      + "failed: " + e.name + ": " + String(e.message)
        .slice(0, 200)];
  }
}

// ---------------- presentation verification (the door's) -----

function pairStructure(a, b) {
  if (a.index_in_pair !== 0 || b.index_in_pair !== 1) {
    throw new Refuse("DOOR_PAIR_STRUCTURE",
      "the presentation is a pair: member 0 then member 1",
      "present both members in order");
  }
  if (a.pair_id !== b.pair_id) {
    throw new Refuse("DOOR_PAIR_STRUCTURE",
      "both members carry the same pair id",
      "construct the pair under one id");
  }
}

export async function verifyFold(parentFold, sublaneFold, a) {
  const seal = a.seal;
  if (!seal || typeof seal !== "object"
      || Array.isArray(seal)) {
    throw new Refuse("DOOR_FOLD_MALFORMED",
      "a fold pair carries its seal",
      "present the seal the endpoint computed");
  }
  const name = seal.sublane;
  const prior = [];
  for (const r of parentFold.recs) {
    const c = r.content;
    if (c.pair_class === "FOLD" && c.index_in_pair === 0
        && (c.seal || {}).sublane === name) {
      prior.push(c.seal);
    }
  }
  if (seal.segment_index !== prior.length) {
    throw new Refuse("DOOR_FOLD_SEGMENT_INDEX",
      "the seal's segment index is the count of the "
      + "sublane's folds already on the parent record",
      "seal the sublane's next open segment");
  }
  const wantPrev = prior.length
    ? prior[prior.length - 1].seal_digest : "GENESIS";
  if (seal.prev_seal_digest !== wantPrev) {
    throw new Refuse("DOOR_FOLD_PREV_SEAL",
      "the seal's previous-seal digest is the sublane's "
      + "last folded seal digest, or GENESIS",
      "seal against the sublane's standing seal history");
  }
  const recs = sublaneFold.recs;
  const consumed = prior.reduce(
    (s, x) => s + (parseInt(x.entry_count, 10) || 0), 0);
  const ec = parseInt(seal.entry_count, 10) || 0;
  const span = recs.slice(consumed, consumed + ec);
  if (span.length !== ec || !span.length) {
    throw new Refuse("DOOR_FOLD_SPAN",
      "the sublane record carries the sealed span: the "
      + "entries after the previously folded segments, "
      + "entry_count of them",
      "present a seal over entries standing on the "
      + "sublane's established record or staged run");
  }
  if (span[span.length - 1].hash !== seal.terminal_anchor) {
    throw new Refuse("DOOR_FOLD_TERMINAL_ANCHOR",
      "the seal's terminal anchor is the span's last entry "
      + "hash on the sublane record",
      "seal the segment as it stands on the record");
  }
  const pairCount = span.filter(
    r => r.content.index_in_pair === 0).length;
  if (pairCount !== seal.pair_count) {
    throw new Refuse("DOOR_FOLD_PAIR_COUNT",
      "the seal's pair count is the span's count of "
      + "pair-starts on the sublane record",
      "seal the segment as it stands on the record");
  }
  let dg;
  try {
    dg = await sealDigestOf(seal);
  } catch (e) {
    throw new Refuse("DOOR_FOLD_MALFORMED",
      "the seal carries its six state-bearing fields",
      "present the complete seal");
  }
  if (dg !== seal.seal_digest) {
    throw new Refuse("DOOR_FOLD_SEAL_DIGEST",
      "the seal digest recomputes from the seal's own "
      + "state-bearing fields",
      "present the seal as computed over the standing span");
  }
}

export async function verifySignaturePair(fold, a) {
  const rec = a.segment_signature;
  if (!rec || typeof rec !== "object") {
    throw new Refuse("DOOR_SIGNATURE_MALFORMED",
      "a signature pair carries its segment signature record",
      "present the record the custody operation returned");
  }
  const foldContent = pairFirstContent(fold, rec.fold_pair_id);
  if (!foldContent || foldContent.pair_class !== "FOLD") {
    throw new Refuse("DOOR_SIGNATURE_FOLD_UNKNOWN",
      "the signature's fold pair stands on the parent "
      + "record, established or staged",
      "sign a segment whose fold stands on the record");
  }
  const seal = foldContent.seal || {};
  if (seal.seal_digest !== rec.seal_digest
      || seal.sublane !== rec.sublane
      || seal.segment_index !== rec.segment_index) {
    throw new Refuse("DOOR_SIGNATURE_SEAL_BINDING",
      "the signature record names the fold pair's own seal: "
      + "its digest, sublane, and segment index",
      "sign the seal digest the endpoint recomputed from "
      + "the sublane chain");
  }
  const raw = ncHexToBytes(String(rec.signature || ""))
    || new Uint8Array(0);
  const dg = await sha256Hex(raw);
  if (dg !== rec.signature_sha256) {
    throw new Refuse("DOOR_SIGNATURE_DIGEST",
      "the record's signature_sha256 is the SHA-256 of its "
      + "signature",
      "present the signature the operation returned, with "
      + "its digest");
  }
}

export function verifyRefund(fold, a) {
  const refund = a.refund;
  const target = a.refunds_pair_id;
  if (!refund || typeof refund !== "object" || !target) {
    throw new Refuse("DOOR_REFUND_MALFORMED",
      "an issued refund pair carries its refund record and "
      + "names the refunded pair",
      "present the refund as the endpoint decided it");
  }
  const recs = fold.recs;
  const first = pairFirstContent(fold, target);
  if (!first) {
    throw new Refuse("DOOR_REFUND_TARGET_UNKNOWN",
      "the refunded pair stands on the record",
      "refund a pair that stands on the chain");
  }
  for (const r of recs) {
    const c = r.content;
    if (c.pair_class === "REFUND"
        && c.refunds_pair_id === target
        && c.disposition === "REFUND_ISSUED") {
      throw new Refuse("DOOR_REFUND_ALREADY_REFUNDED",
        "a settled pair is refunded exactly once; no refund "
        + "pair already stands against it",
        "the refund already stands on the record");
    }
  }
  const { settlement: srec, settlementPairId: spair } =
    settledRecordFor(fold, target);
  if (!srec) {
    throw new Refuse("DOOR_REFUND_NOT_SETTLED",
      "the refunded pair's settlement stands SETTLED (or "
      + "SUBMITTED in flight) on the record",
      "refund once the pair's settlement stands");
  }
  const payment = first.payment || {};
  const payer = payment.from;
  if (!payer || String(refund.payer || "").toLowerCase()
      !== String(payer).toLowerCase()) {
    throw new Refuse("DOOR_REFUND_PAYER",
      "the refund's payer is the refunded pair's payer of "
      + "record",
      "issue the refund to the payer of record");
  }
  const figures = refundFigures(payment);
  const figVal = x => x === undefined ? null : x;
  for (const k of Object.keys(figures)) {
    if (canon(figVal(refund[k])) !== canon(figVal(figures[k]))) {
      throw new Refuse("DOOR_REFUND_FIGURES",
        "the refund figures recompute from the refunded "
        + "pair's own payment evidence (" + k + ")",
        "present figures computed from the pair's payment "
        + "evidence");
    }
  }
  if (refund.settlement_pair_id !== spair
      || refund.settlement_tx_hash !== srec.tx_hash
      || refund.payTo !== payment.payTo
      || refund.refunds_pair_id !== target) {
    throw new Refuse("DOOR_REFUND_BINDING",
      "the refund record binds the standing settlement: its "
      + "pair, its transaction, and the payment's payee",
      "present the refund against the settlement that "
      + "stands on the record");
  }
}

export function verifyAuthorization(fold, a) {
  const auth = a.authorization;
  if (!auth || typeof auth !== "object") {
    throw new Refuse("DOOR_AUTHORIZATION_MALFORMED",
      "an authorization pair carries its authorization "
      + "record",
      "present the authorization as issued");
  }
  let count = 0;
  for (const r of fold.recs) {
    const c = r.content;
    if (c.pair_class === "AUTHORIZATION"
        && c.index_in_pair === 0) count += 1;
  }
  if (auth.authorization_id !== "AUTH-"
      + String(count + 1).padStart(6, "0")) {
    throw new Refuse("DOOR_AUTHORIZATION_ID",
      "the authorization id is the next in the record's own "
      + "count of authorization pairs",
      "issue the authorization under the id the record "
      + "assigns");
  }
  const n = pairNumberOf(a.pair_id);
  if (auth.authorization_pair_id !== a.pair_id
      || auth.effective_from_pair_seq !== n) {
    throw new Refuse("DOOR_AUTHORIZATION_POSITION",
      "the authorization binds its own pair: its id as the "
      + "authorization pair id, its number as the effective "
      + "position",
      "issue the authorization under the reserved pair id");
  }
  let span = auth.validity_pair_span;
  if (span === undefined || span === null) {
    span = DEFAULT_AUTHORIZATION_PAIR_SPAN;
  }
  if (auth.expires_pair_seq !== n + Number(span)) {
    throw new Refuse("DOOR_AUTHORIZATION_EXPIRY",
      "the expiry position is the effective position plus "
      + "the named span (the standing default span when "
      + "none is named)",
      "issue the authorization with its expiry derived "
      + "from the record");
  }
}

export async function verifyRevocation(fold, a, evidence,
                                       pairNumber) {
  const rev = a.revocation;
  if (!rev || typeof rev !== "object") {
    throw new Refuse("DOOR_REVOCATION_MALFORMED",
      "an issued revocation pair carries its revocation "
      + "record",
      "present the revocation as verified by the endpoint");
  }
  const authzId = rev.authorization_id;
  const recs = fold.recs;
  const fold0 = authorizationFold(recs, authzId, null,
                                  pairNumber);
  if (!fold0.found) {
    throw new Refuse("DOOR_REVOCATION_UNKNOWN",
      "the authorization the revocation names stands on "
      + "the record",
      "revoke an authorization issued on the chain");
  }
  if (fold0.state !== "STANDING") {
    throw new Refuse("DOOR_REVOCATION_NOT_STANDING",
      "the authorization stands unrevoked and unexpired at "
      + "the revocation's position (it folds "
      + fold0.state + ")",
      "revoke a standing authorization");
  }
  const bound = fold0.bound_payer;
  if (!bound) {
    throw new Refuse("DOOR_REVOCATION_UNBOUND",
      "the authorization has a bound payer whose signature "
      + "the revocation must carry",
      "revoke after a payer binds");
  }
  if (rev.authorization_pair_id
        !== fold0.authorization_pair_id
      || rev.authorization_digest
        !== fold0.authorization_digest) {
    throw new Refuse("DOOR_REVOCATION_BINDING",
      "the revocation names the authorization pair and "
      + "digest the record folds",
      "present the revocation against the standing "
      + "authorization record");
  }
  const scheme = rev.signature_scheme;
  if (scheme !== "EIP191_PERSONAL" && scheme !== "EIP712_TYPED") {
    throw new Refuse("DOOR_REVOCATION_SCHEME",
      "the revocation stands under a named signature scheme",
      "sign under EIP191_PERSONAL or EIP712_TYPED");
  }
  const dg = revocationSchemeDigest(scheme, authzId);
  if (rev.payload_digest !== "0x" + bytesHex(dg)) {
    throw new Refuse("DOOR_REVOCATION_PAYLOAD_DIGEST",
      "the revocation's payload digest is the named "
      + "scheme's digest of the canonical revocation "
      + "payload",
      "present the revocation over the canonical payload");
  }
  const signature = (evidence || {}).revocation_signature;
  if (typeof signature !== "string" || !signature) {
    throw new Refuse("DOOR_REVOCATION_EVIDENCE_MISSING",
      "an issued revocation presents its signature as "
      + "evidence beside the pair (the pair itself carries "
      + "only the signature's digest)",
      "present the bound payer's signature with the "
      + "presentation");
  }
  const sigBytes = ncHexToBytes(signature) || new Uint8Array(0);
  const sigDigest = "sha256:" + await sha256Hex(sigBytes);
  if (sigDigest !== rev.signature_digest) {
    throw new Refuse("DOOR_REVOCATION_SIGNATURE_DIGEST",
      "the presented signature's SHA-256 is the signature "
      + "digest the pair records",
      "present the signature the pair's digest names");
  }
  const verification = rev.verification;
  if (verification === "ECDSA_RECOVERY") {
    const rec = recoverSignerOverDigest(dg, signature);
    if (!rec || rec.toLowerCase() !== String(bound).toLowerCase()
        || String(rev.signer || "").toLowerCase()
          !== rec.toLowerCase()) {
      throw new Refuse("DOOR_REVOCATION_SIGNATURE",
        "the revocation signature recovers to the bound "
        + "payer over the scheme digest",
        "sign the revocation payload with the bound "
        + "payer's wallet");
    }
  } else if (verification === "EIP1271_CONTRACT") {
    if (String(rev.signer || "").toLowerCase()
        !== String(bound).toLowerCase()) {
      throw new Refuse("DOOR_REVOCATION_SIGNATURE",
        "an EIP-1271 revocation names the bound payer as "
        + "its signer",
        "present the revocation the bound payer signed");
    }
    const [ok, detail] = await eip1271Valid(
      String(bound), dg, sigBytes);
    if (!ok) {
      throw new Refuse("DOOR_REVOCATION_SIGNATURE",
        "the payer's contract validates the signature "
        + "under EIP-1271: " + detail,
        "present a signature the payer's wallet contract "
        + "validates");
    }
  } else {
    throw new Refuse("DOOR_REVOCATION_VERIFICATION",
      "the revocation names the verification path that "
      + "verified it: ECDSA_RECOVERY or EIP1271_CONTRACT",
      "verify the signature by one of the two paths "
      + "before presenting");
  }
}

export function verifyTranscript(a) {
  const tr = a.transcript;
  if (!tr || typeof tr !== "object"
      || !Array.isArray(tr.steps)) {
    throw new Refuse("DOOR_TRANSCRIPT_MALFORMED",
      "a transcript pair carries its transcript: the run's "
      + "captured steps in order",
      "present the transcript the run captured");
  }
  if (tr.step_count !== tr.steps.length) {
    throw new Refuse("DOOR_TRANSCRIPT_MALFORMED",
      "the transcript's step count is its steps' count",
      "present the transcript as captured");
  }
  const back = a.back_reference;
  if (back && typeof back === "object"
      && !Array.isArray(back)
      && back.run_id !== tr.run_id) {
    throw new Refuse("DOOR_TRANSCRIPT_BINDING",
      "the transcript's back reference names the run the "
      + "transcript closes",
      "present the transcript under its own run");
  }
}

export function verifySingleton(fold, content) {
  const kind = content.kind;
  if (kind !== "DOWNSTREAM_PURCHASE_CONFIRMATION"
      && kind !== "DOWNSTREAM_NEGATION") {
    throw new Refuse("DOOR_SINGLETON_KIND",
      "a singleton presentation is a governed record of a "
      + "converted kind",
      "present a downstream confirmation or its negation");
  }
  if (content.pair_id !== undefined
      && content.pair_id !== null) {
    throw new Refuse("DOOR_SINGLETON_STRUCTURE",
      "a singleton record carries no pair id",
      "present the record in its singleton form");
  }
  if (kind === "DOWNSTREAM_PURCHASE_CONFIRMATION") {
    if (!fold.recs.some(r =>
          r.content.pair_id === content.basis_pair_id)) {
      throw new Refuse("DOOR_SINGLETON_BASIS",
        "the confirmation's basis pair stands on the record",
        "confirm against a pair that stands on the chain");
    }
  } else {
    const neg = content.negates || {};
    const caused = content.caused_by_refund || {};
    let target = null;
    for (const r of fold.recs) {
      if (r.i === neg.i) { target = r; break; }
    }
    if (!target || target.hash !== neg.hash
        || target.content.kind
          !== "DOWNSTREAM_PURCHASE_CONFIRMATION") {
      throw new Refuse("DOOR_NEGATION_TARGET",
        "the negation names a downstream confirmation "
        + "entry standing on the record, by its index and "
        + "hash",
        "negate the confirmation entry as it stands on "
        + "the record");
    }
    const rc = pairFirstContent(fold, caused.pair_id);
    if (!rc || rc.pair_class !== "REFUND"
        || rc.disposition !== "REFUND_ISSUED") {
      throw new Refuse("DOOR_NEGATION_CAUSE",
        "the negation's causing refund pair stands issued "
        + "on the record",
        "negate on the refund pair that issued");
    }
  }
}

// The pair-structure + class dispatch over a constructed
// pair, mirroring the door's verify_presentation for the
// classes this module constructs. (The door additionally
// runs verify_settlement_claims over every presentation;
// the classes constructed here carry no settlement block
// and no payment, so that pass is a no-op over them, as it
// is over the door's own non-crossing presentations without
// a settlement claim.)
export async function verifyNoncrossingPair(
  parentFold, sublaneFold, a, b, evidence) {
  pairStructure(a, b);
  const cls = a.pair_class;
  if (cls === "FOLD") {
    await verifyFold(parentFold, sublaneFold, a);
  } else if (cls === "SIGNATURE") {
    await verifySignaturePair(parentFold, a);
  } else if (cls === "REFUND"
      && a.disposition === "REFUND_ISSUED") {
    verifyRefund(parentFold, a);
  } else if (cls === "AUTHORIZATION") {
    verifyAuthorization(parentFold, a);
  } else if (cls === "REVOCATION"
      && a.disposition === "REVOKED") {
    await verifyRevocation(parentFold, a, evidence,
                            pairNumberOf(a.pair_id));
  } else if (cls === "TRANSCRIPT") {
    verifyTranscript(a);
  }
}

// ---------------- construction (the endpoint's writers) ------

function pairBase(pairId, pairClass, disposition, ts,
                  governingRule, back, reopening) {
  return {
    pair_id: pairId, pair_class: pairClass,
    disposition, ts,
    ...zkFields(governingRule, back, reopening)
  };
}

// FOLD — the endpoint's seal_open_segment derivation and
// issue_fold_pair construction. The seal is computed over
// the sublane's record (its published export extended by
// the staged run the act carries) against the parent act
// fold's FOLD history: the next segment is the whole open
// span after the previously folded segments.
export async function constructFoldPair(
  { fold, sublaneFold, sublane, closeTrigger, ts,
    governingRule }) {
  const prior = [];
  for (const r of fold.recs) {
    const c = r.content;
    if (c.pair_class === "FOLD" && c.index_in_pair === 0
        && (c.seal || {}).sublane === sublane) {
      prior.push(c.seal);
    }
  }
  const consumed = prior.reduce(
    (s, x) => s + (parseInt(x.entry_count, 10) || 0), 0);
  const span = sublaneFold.recs.slice(consumed);
  if (!span.length) {
    throw new Refuse("DOOR_FOLD_SPAN",
      "the sublane record carries the sealed span: the "
      + "entries after the previously folded segments, "
      + "entry_count of them",
      "present a seal over entries standing on the "
      + "sublane's established record or staged run");
  }
  const seal = {
    sublane,
    segment_index: prior.length,
    terminal_anchor: span[span.length - 1].hash,
    entry_count: span.length,
    pair_count: span.filter(
      r => r.content.index_in_pair === 0).length,
    prev_seal_digest: prior.length
      ? prior[prior.length - 1].seal_digest : "GENESIS",
    close_trigger: closeTrigger || {
      kind: "MANUAL",
      note: "sealed by the explicit /noncrossing/fold act, "
        + "not by a threshold"
    }
  };
  seal.seal_digest = await sealDigestOf(seal);
  const pairId = nextPairId(fold.recs);
  const base = pairBase(pairId, "FOLD", "SEAL_FOLD", ts,
    governingRule,
    { sealed_segment: {
        sublane: seal.sublane,
        segment_index: seal.segment_index,
        terminal_anchor: seal.terminal_anchor,
        entry_count: seal.entry_count,
        pair_count: seal.pair_count,
        seal_digest: seal.seal_digest },
      relation: "the sub-lane segment this fold seals "
        + "onto the parent chain" },
    ZK_NOT_INDETERMINATE);
  base.seal = seal;
  const a = { ...base, kind: "SEAL_FOLD_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base, kind: "SEAL_FOLD_PARENT_ANCHOR",
    index_in_pair: 1, side: "parent_anchor",
    recorded_by: SURFACE_RECORDED_BY, pair_anchor: null };
  return { pairId, a, b, seal };
}

// SIGNATURE — issue_signature_pair's construction over the
// segment-signature record the governed release returned.
export function constructSignaturePair(
  { fold, record, ts, governingRule }) {
  const pairId = nextPairId(fold.recs);
  const base = pairBase(pairId, "SIGNATURE", "ALLOW", ts,
    governingRule,
    { fold_pair_id: record.fold_pair_id,
      seal_digest: record.seal_digest,
      sublane: record.sublane,
      segment_index: record.segment_index,
      relation: "the segment seal (fold pair) this "
        + "signature binds" },
    ZK_NOT_INDETERMINATE);
  base.segment_signature = record;
  const a = { ...base, kind: "SEGMENT_SIGNATURE_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base,
    kind: "SEGMENT_SIGNATURE_PARENT_ANCHOR",
    index_in_pair: 1, side: "parent_anchor",
    recorded_by: SURFACE_RECORDED_BY, pair_anchor: null };
  return { pairId, a, b };
}

// The refusal pair, in the form issue_refund_refusal_pair
// and issue_revocation_refusal_pair share: attempt +
// disposition members, the six-field detail on the
// disposition member, the reopening condition composed
// from it.
function constructRefusalPair(
  { fold, pairClass, disposition, requestKey, request,
    detail, ts, governingRule, back }) {
  const pairId = nextPairId(fold.recs);
  const base = pairBase(pairId, pairClass, disposition, ts,
    governingRule, back,
    reopeningFromDetail(detail, disposition));
  base[requestKey] = request;
  const a = { ...base, kind: "REFUSAL_ATTEMPT",
    index_in_pair: 0, side: "attempt",
    recorded_by: SURFACE_RECORDED_BY, executed: false };
  const b = { ...base, kind: "REFUSAL_DISPOSITION",
    index_in_pair: 1, side: "disposition",
    recorded_by: SURFACE_RECORDED_BY, pair_anchor: null,
    executed: false, disposition_detail: detail };
  return { pairId, a, b };
}

// REFUND — the endpoint's request_refund decision, ported
// whole: every outcome is receipted in the same act. The
// decision reads the act fold; an issued refund's negation
// cascade is constructed by the surface over the fold the
// refund pair extends (actRefund below).
export function decideRefund(
  { fold, pairId, payer, ts, governingRule }) {
  const recs = fold.recs;
  const request = { pair_id: pairId, payer,
    requested_at: ts, entrypoint: "POST /refund" };
  const refuse = (code, predicate, repair, retry, nxt,
                  disposition = "FAIL_CLOSED") => {
    const detail = sixField(code, predicate, repair, retry,
                             nxt);
    const members = constructRefusalPair({
      fold, pairClass: "REFUND", disposition,
      requestKey: "refund_request", request, detail, ts,
      governingRule,
      back: { requested_pair_id: request.pair_id,
        relation: "the pair the refused refund request "
          + "named" }
    });
    return { outcome: "REFUSED", disposition,
             failure_code: code, detail, members };
  };
  const members = recs.filter(
    r => r.content.pair_id === pairId);
  if (!members.length) {
    return refuse("REFUND_TARGET_NOT_FOUND",
      "a refund names a pair that stands on this chain; no "
      + "pair with the named id stands in the record",
      "the pair id of a settled crossing, as issued in its "
      + "crossing response",
      "POST /refund with the pair id of a settled pair",
      "the payer names the pair id from its own crossing "
      + "record");
  }
  for (const r of recs) {
    const c = r.content;
    if (c.pair_class === "REFUND"
        && c.refunds_pair_id === pairId
        && c.disposition === "REFUND_ISSUED") {
      return refuse("REFUND_ALREADY_REFUNDED",
        "a settled pair is refunded exactly once; a refund "
        + "pair already stands against the named pair",
        "none — the refund stands; a second refund would "
        + "return the same crossing's price twice",
        "none — no retry of a completed refund exists",
        "no further refund act is available for this pair",
        "DENY");
    }
  }
  const { settlement: settlementRec,
          settlementPairId } = settledRecordFor(fold, pairId);
  if (!settlementRec) {
    return refuse("REFUND_PAIR_NOT_SETTLED",
      "a refund issues only against a pair whose settlement "
      + "stands SETTLED on this chain; no settled settlement "
      + "record stands for the named pair",
      "the pair's settlement standing SETTLED on the chain "
      + "(its settlement pair appended, or its own "
      + "settlement block standing SETTLED)",
      "POST /refund once the pair's settlement stands",
      "the payer re-presents the refund request after the "
      + "pair's settlement lands");
  }
  const first = [...members].sort((x, y) =>
    (x.content.index_in_pair || 0)
    - (y.content.index_in_pair || 0))[0];
  const payment = first.content.payment || {};
  const payerOfRecord = payment.from;
  if (!payerOfRecord || !payer
      || String(payer).toLowerCase()
        !== String(payerOfRecord).toLowerCase()) {
    return refuse("REFUND_PAYER_MISMATCH",
      "a refund is requested from the same payer that paid "
      + "the pair; the requesting payer does not equal the "
      + "pair's payer of record in its payment evidence",
      "the refund request presented from the payer of "
      + "record named in the pair's payment evidence",
      "POST /refund from the payer of record",
      "the payer of record presents the refund request",
      "DENY");
  }
  const figures = refundFigures(payment);
  const refund = {
    refunds_pair_id: pairId,
    settlement_pair_id: settlementPairId,
    settlement_tx_hash: settlementRec.tx_hash
      === undefined ? null : settlementRec.tx_hash,
    payer: payerOfRecord,
    payTo: payment.payTo === undefined ? null : payment.payTo,
    ...figures,
    issued: "immediately on request — no review queue "
      + "(the principal's refund determination, 2026-12-09)",
    return_leg: "this refund pair is the governed act of "
      + "record; the value return to the payer of record "
      + "rides the rail's settlement machinery and is "
      + "receipted when it lands"
  };
  const refundPairId = nextPairId(recs);
  const base = pairBase(refundPairId, "REFUND",
    "REFUND_ISSUED", ts, governingRule,
    { refunds_pair_id: pairId,
      settlement_pair_id: refund.settlement_pair_id,
      relation: "the settled pair this refund reverses" },
    ZK_NOT_INDETERMINATE);
  base.refunds_pair_id = pairId;
  base.refund = refund;
  const a = { ...base, kind: "REFUND_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base, kind: "REFUND_COUNTERPARTY_SIDE",
    index_in_pair: 1, side: "counterparty",
    recorded_by: refund.payer, pair_anchor: null };
  return { outcome: "REFUND_ISSUED",
           refund_pair_id: refundPairId, refund,
           members: { pairId: refundPairId, a, b } };
}

// The DOWNSTREAM negation of one confirmation, in
// issue_negation's form.
export function constructNegationContent(
  { negatedRec, refundPairId, refundRec, ts,
    governingRule }) {
  const nc = negatedRec.content;
  return {
    kind: "DOWNSTREAM_NEGATION", state: "NEGATED",
    basis_pair_id: nc.basis_pair_id,
    negates: { i: negatedRec.i, hash: negatedRec.hash,
               kind: nc.kind, basis_pair_id: nc.basis_pair_id },
    caused_by_refund: { pair_id: refundPairId,
                        i: refundRec.i, hash: refundRec.hash },
    ts, recorded_by: SURFACE_RECORDED_BY,
    ...zkFields(governingRule,
      { refund_pair_id: refundPairId,
        negated_entry_i: negatedRec.i,
        relation: "the downstream confirmation this "
          + "negation withdraws, on the refund of its "
          + "basis pair" },
      ZK_NOT_INDETERMINATE)
  };
}

// The DOWNSTREAM confirmation, in
// issue_downstream_confirmation's form.
export function constructConfirmationContent(
  { basisPairId, purchase, ts, governingRule }) {
  return {
    kind: "DOWNSTREAM_PURCHASE_CONFIRMATION",
    basis_pair_id: basisPairId, state: "CONFIRMED",
    purchase, ts, recorded_by: SURFACE_RECORDED_BY,
    ...zkFields(governingRule,
      { basis_pair_id: basisPairId,
        relation: "the settled pair on whose standing "
          + "this downstream purchase confirms" },
      ZK_NOT_INDETERMINATE)
  };
}

// The refund cascade (request_refund's second half): one
// negation for every downstream confirmation standing
// CONFIRMED on the refunded pair and not already negated,
// read from the fold the refund pair extends.
export function refundCascade(
  { fold, refundedPairId, refundPairId, refundRec0, ts,
    governingRule }) {
  const negatedI = new Set();
  for (const r of fold.recs) {
    const c = r.content;
    if (c.kind === "DOWNSTREAM_NEGATION") {
      const neg = c.negates || {};
      if (neg.i !== undefined && neg.i !== null) {
        negatedI.add(neg.i);
      }
    }
  }
  const contents = [];
  for (const r of fold.recs) {
    const c = r.content;
    if (c.kind === "DOWNSTREAM_PURCHASE_CONFIRMATION"
        && c.basis_pair_id === refundedPairId
        && c.state === "CONFIRMED"
        && !negatedI.has(r.i)) {
      contents.push(constructNegationContent({
        negatedRec: r, refundPairId,
        refundRec: refundRec0, ts, governingRule }));
    }
  }
  return contents;
}

// AUTHORIZATION — _authorize's record and
// issue_authorization_pair's assignment of the id and the
// effective interval from the record. Tier validity and the
// cap are the surface's determinations (see the header):
// the act names its tier and its cap; the tier must stand
// on the fold.
export function constructAuthorizationPair(
  { fold, record, ts }) {
  const pairId = nextPairId(fold.recs);
  const pairSeq = pairNumberOf(pairId);
  let count = 0;
  for (const r of fold.recs) {
    const c = r.content;
    if (c.pair_class === "AUTHORIZATION"
        && c.index_in_pair === 0) count += 1;
  }
  const authorization = { ...record };
  authorization.authorization_id =
    "AUTH-" + String(count + 1).padStart(6, "0");
  authorization.authorization_pair_id = pairId;
  authorization.effective_from_pair_seq = pairSeq;
  let span = authorization.validity_pair_span;
  if (span === undefined || span === null) {
    span = DEFAULT_AUTHORIZATION_PAIR_SPAN;
  }
  authorization.expires_pair_seq = pairSeq + Number(span);
  const base = pairBase(pairId, "AUTHORIZATION",
    "AUTHORIZED", ts, TRACE_GOVERNING_RULE,
    ZK_BACK_ABSENT, ZK_NOT_INDETERMINATE);
  base.authorization = authorization;
  const a = { ...base, kind: "AUTHORIZATION_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base, kind: "AUTHORIZATION_PAYER_SIDE",
    index_in_pair: 1, side: "payer",
    recorded_by: authorization.payer
      || "UNBOUND (the first presenter binds)",
    pair_anchor: null };
  return { pairId, a, b, authorization };
}

// REVOCATION — _revoke's decision, ported whole: the fold,
// the scheme loop (ECDSA recovery, then the payer's own
// contract under EIP-1271), the issued pair, and every
// refusal receipted in the refusal-pair form with the
// endpoint's exact six-field details. Async for the
// EIP-1271 Base read.
export async function decideRevocation(
  { fold, authorizationId, signature, scheme, ts }) {
  const schemes = scheme ? [scheme]
    : ["EIP191_PERSONAL", "EIP712_TYPED"];
  const sigBytes = ncHexToBytes(signature || "")
    || new Uint8Array(0);
  const sigDigest = "sha256:" + await sha256Hex(sigBytes);
  const signer0 = recoverSignerOverDigest(
    revocationDigest(authorizationId), signature);
  const attempts = [];
  const refuse = (code, predicate, repair, retry, nxt) => {
    const detail = sixField(code, predicate, repair, retry,
                            nxt, OWNING_GOAL_Q18);
    const request = { authorization_id: authorizationId,
                      signer: signer0,
                      signature_digest: sigDigest };
    if (attempts.length) {
      request.signature_checks = attempts.map(x => ({ ...x }));
      for (const att of attempts) {
        if (att.eip1271_check) {
          request.eip1271_check = { ...att.eip1271_check };
          break;
        }
      }
    }
    const members = constructRefusalPair({
      fold, pairClass: "REVOCATION",
      disposition: "FAIL_CLOSED",
      requestKey: "revocation_request", request, detail,
      ts, governingRule: TRACE_GOVERNING_RULE,
      back: { authorization_id: request.authorization_id,
        relation: "the authorization the refused revocation "
          + "named" }
    });
    return { outcome: "REFUSED", disposition: "FAIL_CLOSED",
             failure_code: code, detail, members };
  };
  const folded = authorizationFold(fold.recs, authorizationId,
                                   ts, 0);
  if (!folded.found) {
    return refuse("AUTHORIZATION_NOT_FOUND",
      "the authorization the revocation names stands on "
      + "the receipt chain",
      "name an authorization issued at POST /authorize",
      "POST /revoke naming an issued authorization",
      "caller names an issued authorization");
  }
  if (folded.state === "REVOKED") {
    return refuse("AUTHORIZATION_ALREADY_REVOKED",
      "the authorization stands unrevoked at revocation "
      + "time (it was revoked by "
      + folded.revocation.pair_id + ")",
      "the authorization already stands revoked; no second "
      + "revocation binds",
      "POST /revoke naming a standing authorization",
      "no further act — the revocation already stands");
  }
  if (folded.state === "EXPIRED") {
    return refuse("AUTHORIZATION_EXPIRED",
      "the authorization stands unexpired at revocation "
      + "time (it expired at "
      + folded.authorization.expires_ts + ")",
      "an expired authorization binds nothing and needs "
      + "no revocation; issue a fresh authorization for "
      + "later crossings",
      "POST /authorize for a fresh authorization",
      "no revocation is required or possible");
  }
  if (!folded.bound_payer) {
    return refuse("AUTHORIZATION_PAYER_UNBOUND",
      "the authorization has a bound payer of record whose "
      + "signature a revocation must carry (it was issued "
      + "unbound and no presenter has bound it)",
      "revocation becomes possible once a payer is bound: "
      + "named at issuance, or by the first presenter under "
      + "the authorization",
      "POST /revoke after a payer binds",
      "the first presenter binds, then may revoke");
  }
  const boundPayer = String(folded.bound_payer);
  let verification = null, signatureScheme = null;
  let signer = signer0;
  for (const sch of schemes) {
    const digest = revocationSchemeDigest(sch,
                                           authorizationId);
    const att = { scheme: sch,
                  digest: "0x" + bytesHex(digest) };
    const rec = recoverSignerOverDigest(digest, signature);
    att.recovered_signer = rec;
    if (rec !== null
        && rec.toLowerCase() === boundPayer.toLowerCase()) {
      att.verification = "ECDSA_RECOVERY";
      attempts.push(att);
      verification = "ECDSA_RECOVERY";
      signatureScheme = sch;
      signer = rec;
      break;
    }
    const [ok1271, detail1271] = await eip1271Valid(
      boundPayer, digest, sigBytes);
    att.eip1271_check = { attempted: true, valid: ok1271,
                          detail: detail1271 };
    attempts.push(att);
    if (ok1271) {
      att.verification = "EIP1271_CONTRACT";
      verification = "EIP1271_CONTRACT";
      signatureScheme = sch;
      signer = boundPayer;
      break;
    }
  }
  if (verification === null) {
    const legs = attempts.map(att =>
      att.scheme + ": ECDSA recovery did not yield the "
      + "bound payer, and the EIP-1271 contract check did "
      + "not validate the signature — "
      + ((att.eip1271_check || {}).detail)).join("; ");
    return refuse("REVOCATION_SIGNATURE_INVALID",
      "the revocation is signed by the bound payer of the "
      + "authorization it names (" + boundPayer + "): "
      + legs,
      "sign the revocation with the bound payer's wallet "
      + "under either signature scheme — the canonical "
      + "revocation payload (action REVOKE_AUTHORIZATION, "
      + "the authorization id, rail 8374) as an EIP-191 "
      + "personal-sign, or as the Revocation typed data "
      + "under the StegVerse Trace EIP-712 domain (a smart "
      + "wallet's signature is verified against its own "
      + "contract under EIP-1271)",
      "POST /revoke with the bound payer's signature",
      "the bound payer signs and re-presents");
  }
  const revocation = {
    authorization_id: authorizationId,
    authorization_pair_id: folded.authorization_pair_id,
    authorization_digest: folded.authorization_digest,
    signer, verification, signature_scheme: signatureScheme,
    schemes_attempted: attempts.map(x => x.scheme),
    signature_digest: sigDigest,
    payload: revocationPayload(authorizationId),
    payload_digest: "0x" + bytesHex(revocationSchemeDigest(
      signatureScheme, authorizationId)),
    binds: "from this pair forward, never backward"
  };
  if (signatureScheme === "EIP712_TYPED") {
    revocation.typed_data = revocationTypedData(
      authorizationId);
  }
  const pairId = nextPairId(fold.recs);
  const authMembers = fold.recs.filter(r =>
    r.content.pair_id === folded.authorization_pair_id)
    .sort((x, y) => (x.content.index_in_pair || 0)
      - (y.content.index_in_pair || 0));
  const base = pairBase(pairId, "REVOCATION", "REVOKED", ts,
    TRACE_GOVERNING_RULE,
    { authorization_pair_id: folded.authorization_pair_id,
      authorization_id: authorizationId,
      member_hashes: authMembers.map(m => m.hash),
      relation: "the AUTHORIZATION pair this revocation "
        + "withdraws, from this pair forward" },
    ZK_NOT_INDETERMINATE);
  base.authorization_id = authorizationId;
  base.revocation = revocation;
  const a = { ...base, kind: "REVOCATION_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base, kind: "REVOCATION_PAYER_SIDE",
    index_in_pair: 1, side: "payer",
    recorded_by: revocation.signer, pair_anchor: null };
  return { outcome: "REVOKED", pairId,
           members: { pairId, a, b }, revocation,
           evidence: { revocation_signature: signature } };
}

// TRANSCRIPT — issue_transcript_pair's construction over
// the run the closing act presents.
export function constructTranscriptPair({ fold, run, ts }) {
  const pairId = nextPairId(fold.recs);
  const steps = [...(run.steps || [])];
  const named = [...new Set(steps.map(s => s.pair_id)
    .filter(x => x !== undefined && x !== null))].sort();
  const back = named.length
    ? { run_id: run.run_id, pair_ids: named,
        relation: "the governed pairs this transcript's "
          + "steps record, in the order they stand" }
    : ZK_BACK_ABSENT;
  const transcript = {
    run_id: run.run_id, item: run.item, steps,
    step_count: steps.length, closed_ts: ts
  };
  const base = pairBase(pairId, "TRANSCRIPT",
    "TRACE_TRANSCRIPT", ts, TRACE_GOVERNING_RULE, back,
    ZK_NOT_INDETERMINATE);
  base.transcript = transcript;
  const a = { ...base, kind: "TRANSCRIPT_ENDPOINT_SIDE",
    index_in_pair: 0, side: "endpoint",
    recorded_by: SURFACE_RECORDED_BY };
  const b = { ...base, kind: "TRANSCRIPT_PARENT_ANCHOR",
    index_in_pair: 1, side: "parent_anchor",
    recorded_by: SURFACE_RECORDED_BY, pair_anchor: null };
  return { pairId, a, b, transcript };
}
