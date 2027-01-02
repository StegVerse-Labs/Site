// evaluate.js — the crossing door's EVALUATION verification and
// pair construction as a Worker-form module
// (DOOR__CONVERSION__07, build step 1, REHEARSAL grade).
//
// A pure function of three inputs, as the scoping determined the
// door's math to be: the presentation, the published fold, and
// the executing surface's clock — the last carried as an explicit
// input (actTimeSeconds), because the scoping names the clock
// term rather than dissolving it: a window verdict reads the
// clock of the surface that executes the act, and the form says
// whose clock it read. Nothing here reads host state, holds a
// secret, or writes anywhere: the staged records it constructs
// are returned to the caller, whose custody act (the per-act
// projection to the Ecosystem KV) is build step 2, not this one.
//
// The verification reproduces crossing_door.py's verify_payment
// and the EVALUATION path of verify_presentation, refusal codes
// included; the construction reproduces the door's /present
// record construction (indices, prev linkage, pair_anchor).

import { keccak256, keccak256Hex } from "./keccak.js";
import { entryDigest, utf8 } from "./canon.js";
import { recoverSigner } from "./secp256k1.js";

export class Refuse extends Error {
  constructor(code, predicate, repair) {
    super(predicate);
    this.body = {
      error: "door refusal (worker form)",
      disposition: "FAIL_CLOSED",
      executed: false,
      failure_code: code,
      failed_predicate: predicate,
      required_evidence_or_repair: repair,
      retry_entrypoint: "present to the converted door with "
        + "the defect cured",
      owning_goal: "the endpoint door execution conversion "
        + "(DOOR__CONVERSION__07)",
      next_attempt: "the presenter cures and re-presents"
    };
  }
}

// ---------------- EIP-712 (USDC transferWithAuthorization) ----

const USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const ASSET_NAME = "USD Coin";
const ASSET_VERSION = "2";
const CHAIN_ID = 8453n;

function u256(n) {
  const out = new Uint8Array(32);
  let v = BigInt(n);
  for (let i = 31; i >= 0; i--) {
    out[i] = Number(v & 0xffn);
    v >>= 8n;
  }
  return out;
}

function addrWord(a) {
  const h = a.startsWith("0x") ? a.slice(2) : a;
  const out = new Uint8Array(32);
  for (let i = 0; i < 20; i++) {
    out[12 + i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function hexBytes(hex) {
  const h = hex.startsWith("0x") ? hex.slice(2) : hex;
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function concat(...parts) {
  const total = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(total);
  let off = 0;
  for (const p of parts) {
    out.set(p, off);
    off += p.length;
  }
  return out;
}

const DOMAIN_TYPEHASH = keccak256(utf8(
  "EIP712Domain(string name,string version,uint256 chainId,"
  + "address verifyingContract)"));
const AUTH_TYPEHASH = keccak256(utf8(
  "TransferWithAuthorization(address from,address to,uint256 value,"
  + "uint256 validAfter,uint256 validBefore,bytes32 nonce)"));

function domainSeparator() {
  return keccak256(concat(
    DOMAIN_TYPEHASH,
    keccak256(utf8(ASSET_NAME)),
    keccak256(utf8(ASSET_VERSION)),
    u256(CHAIN_ID),
    addrWord(USDC)));
}

export function authorizationDigest(auth) {
  const structHash = keccak256(concat(
    AUTH_TYPEHASH,
    addrWord(auth.from),
    addrWord(auth.to),
    u256(auth.value),
    u256(auth.validAfter),
    u256(auth.validBefore),
    hexBytes(auth.nonce)));
  return keccak256(concat(
    new Uint8Array([0x19, 0x01]), domainSeparator(), structHash));
}

// ---------------- payment verification (the door's) -----------

export function verifyPayment(fold, pay, actTimeSeconds) {
  if (!pay || typeof pay !== "object" || Array.isArray(pay)) {
    throw new Refuse("DOOR_PAYMENT_MALFORMED",
      "the pair's payment is an evidence object",
      "present the verified x402 evidence dict");
  }
  const auth = {
    from: pay.from,
    to: pay.to,
    value: pay.value,
    validAfter: pay.valid_after,
    validBefore: pay.valid_before,
    nonce: pay.nonce
  };
  const dg = authorizationDigest(auth);
  if ("0x" + [...dg].map(b => b.toString(16).padStart(2, "0")).join("")
      !== String(pay.authorization_digest).toLowerCase()) {
    throw new Refuse("DOOR_PAYMENT_DIGEST_MISMATCH",
      "the payment's authorization digest recomputes from its "
      + "own fields",
      "present evidence whose digest is the EIP-712 digest of "
      + "its stated authorization");
  }
  const recovered = recoverSigner(dg, String(pay.signature || ""));
  if (recovered === null
      || recovered.toLowerCase() !== String(pay.from).toLowerCase()) {
    throw new Refuse("DOOR_PAYMENT_SIGNATURE_INVALID",
      "the payment signature recovers to the payer over the "
      + "authorization digest",
      "sign the authorization digest with the payer key");
  }
  const total = Number(pay.governance_fee_micro_usdc)
    + Number(pay.settlement_charge_micro_usdc);
  if (Number(pay.value) !== total
      || Number(pay.required_micro_usdc) !== total) {
    throw new Refuse("DOOR_PAYMENT_VALUE_INCONSISTENT",
      "the authorized value equals governance fee plus "
      + "settlement charge, as the pair records it",
      "present evidence whose figures agree");
  }
  if (!(Number(pay.valid_after) - 120 <= actTimeSeconds
        && actTimeSeconds < Number(pay.valid_before) + 120)) {
    throw new Refuse("DOOR_PAYMENT_WINDOW",
      "the authorization window covers the presentation "
      + "(executing surface's clock, 120s tolerance)",
      "present a crossing whose authorization is in its window");
  }
  if (fold.nonces.has(String(pay.nonce).toLowerCase())) {
    throw new Refuse("DOOR_PAYMENT_NONCE_REUSED",
      "the authorization nonce stands under no pair on the "
      + "chain's established record or staged run",
      "sign a fresh authorization with a fresh nonce");
  }
  return {
    digest: "0x" + [...dg].map(
      b => b.toString(16).padStart(2, "0")).join(""),
    recovered
  };
}

// Settlement claims inside an EVALUATION pair's own settlement
// block: the door verifies a claim against Base only when the
// block asserts an outcome (SETTLED / SUBMITTED /
// FAILED_TERMINAL) carrying a transaction. A PENDING block — the
// pair-first form — asserts nothing and verifies structurally.
// This rehearsal module makes no Base RPC call: a presentation
// asserting an outcome is refused at this grade, naming the
// missing public-read input, rather than passed unverified.
function verifyEvaluationSettlementBlock(a) {
  const st = a.settlement;
  if (!st || typeof st !== "object") return;
  const status = st.status || st.settlement_state;
  if ((status === "SETTLED" || status === "SUBMITTED"
       || status === "FAILED_TERMINAL") && st.tx_hash) {
    throw new Refuse("DOOR_SETTLEMENT_UNVERIFIED",
      "a settlement outcome asserted inside an EVALUATION pair "
      + "verifies against Base itself",
      "the Worker form's Base public read is not an input to "
      + "this rehearsal module; present the pair-first (PENDING) "
      + "form, whose outcome is receipted by its settlement pair");
  }
}

// ---------------- presentation verification -------------------

export function verifyEvaluationPresentation(fold, a, b, actTimeSeconds) {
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
  if (a.pair_class !== "EVALUATION" || b.pair_class !== "EVALUATION") {
    throw new Refuse("DOOR_CLASS_NOT_CONVERTED",
      "this module stands converted for the EVALUATION class "
      + "only (DOOR__CONVERSION__07 build step 1)",
      "present an EVALUATION pair; other classes take their "
      + "own build step");
  }
  let payment = null;
  if (a.payment !== undefined && a.payment !== null) {
    payment = verifyPayment(fold, a.payment, actTimeSeconds);
  }
  verifyEvaluationSettlementBlock(a);
  return { payment };
}

// ---------------- pair construction (the door's /present) -----

// Construct the pair's two records over the fold head, exactly
// as the door's /present does: indices from the fold's entry
// count extended by the staged run's length, prev linkage from
// the standing head, member 1 carrying member 0's hash as its
// pair_anchor. stagedCount is the caller's staged-run length
// (0 against a pure published fold).
export async function constructPair(fold, a, b, stagedCount = 0) {
  const i0 = fold.entries + stagedCount;
  const prev = fold.head;
  const ra = { i: i0 + 1, prev, content: a };
  ra.hash = await entryDigest(prev, a);
  const b2 = { ...b, pair_anchor: ra.hash };
  const rb = { i: i0 + 2, prev: ra.hash, content: b2 };
  rb.hash = await entryDigest(ra.hash, b2);
  return [ra, rb];
}

// The EVALUATION act end to end, at form grade: verify the
// presentation against the fold, then construct its records.
// Returns the staged records (their custody act is the caller's)
// and the pair's standing as constructed.
export async function evaluateCrossing({
  fold, aContent, bContent, actTimeSeconds, stagedCount = 0
}) {
  const verification = verifyEvaluationPresentation(
    fold, aContent, bContent, actTimeSeconds);
  const records = await constructPair(
    fold, aContent, bContent, stagedCount);
  const st = aContent.settlement || {};
  return {
    pair_id: aContent.pair_id,
    disposition: aContent.disposition,
    settlement_state: st.settlement_state || st.status || null,
    records,
    staged_head: records[1].hash,
    base_head: fold.head,
    verification
  };
}
