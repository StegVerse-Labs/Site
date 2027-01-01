// rehearse-step3.js — the rehearsal harness for build step 3
// (DOOR__CONVERSION__07): the assembled execution surface,
// driven through its own fetch handler under node, end to end
// in one run, against the published record:
//
//   1. fold/health — the surface reads the published fold.
//   2. challenge — refused without the quote's public inputs
//      (the live-or-fail-closed determination, operating),
//      then priced at act time from them: 402, quote, total.
//   3. reserve — the reservation derives its pair number from
//      the fold and reads STANDING (derived independently by
//      this harness from its own fold build, as a check).
//   4. present — a fresh EVALUATION presentation, its payment
//      authorization self-signed by a locally generated payer
//      key, verified by the surface against the fold, the pair
//      constructed on the reservation's record.
//   5. custody — the constructed pair carried into its
//      custody projection in the act; the projection re-folds
//      to the staged head the surface derives.
//   6. readback — the staged run read back from the
//      projection through the surface.
//
// REHEARSAL ONLY. The pair this run constructs is a rehearsal
// artifact: it is NOT presented to the live door, NOT staged
// at any live surface, and NOT established. It exists in this
// process's memory and in the custody projection this run
// prints, nowhere else.
//
// Harness-supplied inputs (each stands in for what a live act
// supplies): the payer key (a counterparty wallet); the act
// time (the executing surface's clock — here the rehearsal
// host's clock, named as such in every act); the quote's
// public inputs (a live Base fee read and ETH/USD spot at
// challenge time — here PAIR-000730's receipted figures, read
// from the published record itself); the reservation's terms
// and reserving party (the act's own statement).
//
// Exit code 0 only if every check passes. Nothing is deployed;
// no live service is touched; the only network act is reading
// the published export.

import worker from "./worker.js";
import { fetchPublishedExport, buildFold } from "./fold.js";
import { deriveStanding, actTermsDigest } from "./reservation.js";
import { authorizationDigest } from "./evaluate.js";
import { generatePayerKey, payerAddress, signDigest } from "./sign.js";

const CLOCK = "the rehearsal host's clock (node), supplied as "
  + "the executing surface's named clock input";
const COUNTERPARTY = "worker-form rehearsal specimen (locally "
  + "generated payer key) - DOOR__CONVERSION__07 step 3 "
  + "assembled-surface rehearsal; NOT a live crossing";
const TERMS = {
  pair_class: "EVALUATION",
  action: "evaluate",
  resource: "governed-evaluation",
  scope_ref: "ME-EVAL-01",
  tier: "receipt-only"
};

const EXPECT = {
  entries: 1732, pairs: 731,
  head: "0b8309c3bea4b0e2e3d275325f1f2b9317a0472808256291c675b9d5f939b1dc",
  pairId: "PAIR-000732"
};

const checks = [];
function check(name, ok, evidence) {
  checks.push({ name, ok, evidence });
  console.log((ok ? "PASS" : "FAIL") + "  " + name + "  — " + evidence);
}

function call(method, path, body) {
  const init = { method, headers: {} };
  if (body !== undefined) {
    init.headers["content-type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  return worker.fetch(new Request("https://8374.stegverse.org" + path, init));
}

function hexOf(bytes) {
  return [...bytes].map(b => b.toString(16).padStart(2, "0")).join("");
}

async function main() {
  console.log("REHEARSAL ONLY — the pair constructed in this run "
    + "is a rehearsal artifact: NOT presented to the live door, "
    + "NOT staged at any live surface, NOT established.\n");

  const actTime = Math.floor(Date.now() / 1000);
  console.log("act time input: " + actTime + " — " + CLOCK + "\n");

  // The harness's own read of the published record: the quote
  // inputs are taken from its most recent crossing's receipted
  // quote (PAIR-000730), and the fold built here checks the
  // surface's derivations independently.
  const { entries } = await fetchPublishedExport();
  const harnessFold = await buildFold(entries);
  const lastQuote = entries[entries.length - 3].content.payment
    .settlement_charge_quote;
  const quoteInputs = {
    gas_units_basis: lastQuote.gas_units_basis,
    base_fee_per_gas_wei: lastQuote.base_fee_per_gas_wei,
    priority_fee_per_gas_wei: lastQuote.priority_fee_per_gas_wei,
    max_fee_per_gas_wei: lastQuote.max_fee_per_gas_wei,
    eth_usd: lastQuote.eth_usd
  };
  console.log("quote inputs supplied from the published record's "
    + "most recent receipted quote (PAIR-000730): "
    + JSON.stringify(quoteInputs) + "\n");

  // --- 1. fold / health ---------------------------------------
  const health = await (await call("GET", "/crossing/health")).json();
  check("fold read through the surface",
    health.fold && health.fold.entries === EXPECT.entries
      && health.fold.pairs === EXPECT.pairs
      && health.fold.head === EXPECT.head,
    "entries " + (health.fold || {}).entries + ", pairs "
      + (health.fold || {}).pairs + ", head " + (health.fold || {}).head);
  check("governance read from the published record",
    health.governance && health.governance.governing_rule
      && health.governance.governing_rule.artifact
        === "OFFER__MACHINE__READABLE__01"
      && health.governance.governing_rule.version === "11",
    JSON.stringify(health.governance && health.governance.governing_rule)
      + "; " + (health.governance || {}).read_from);

  // --- 2. challenge --------------------------------------------
  const refused = await call("POST", "/crossing/challenge", {
    crossing: { ...TERMS, counterparty: COUNTERPARTY },
    act_time_seconds: actTime, clock: CLOCK
  });
  const refusedBody = await refused.json();
  check("challenge without quote inputs fails closed",
    refused.status === 422
      && refusedBody.failure_code === "DOOR_QUOTE_INPUTS_ABSENT",
    "HTTP " + refused.status + ", failure_code "
      + refusedBody.failure_code
      + " — live-or-fail-closed, no cache served");

  const challenge = await call("POST", "/crossing/challenge", {
    crossing: { ...TERMS, counterparty: COUNTERPARTY },
    quote_inputs: quoteInputs,
    act_time_seconds: actTime, clock: CLOCK
  });
  const ch = await challenge.json();
  check("challenge priced at act time",
    challenge.status === 402
      && ch.settlement_charge_micro_usdc
        === lastQuote.settlement_charge_micro_usdc
      && ch.governance_fee_micro_usdc === 500
      && ch.required_micro_usdc
        === lastQuote.settlement_charge_micro_usdc + 500
      && ch.settlement_charge_quote.quoted_at_unix === actTime
      && ch.settlement_charge_quote.quote_stale === false,
    "HTTP 402, settlement charge " + ch.settlement_charge_micro_usdc
      + " micro-USDC (the receipted formula over the supplied "
      + "inputs), governance fee " + ch.governance_fee_micro_usdc
      + ", required " + ch.required_micro_usdc
      + ", quoted at the act time");
  const payTo = ch.accepts[0].payTo;
  const total = ch.required_micro_usdc;

  // --- 3. reserve ----------------------------------------------
  const reserveRes = await call("POST", "/crossing/reserve", {
    chain: "parent", terms: TERMS,
    reserving_party: COUNTERPARTY, staged_records: []
  });
  const reserve = await reserveRes.json();
  const reservation = reserve.reservation;
  check("reservation derives its pair number and stands",
    reserveRes.status === 200
      && reservation.content.pair_id === EXPECT.pairId
      && reservation.prev === EXPECT.head
      && reserve.standing.standing === "STANDING",
    "pair " + (reservation.content || {}).pair_id + " at index "
      + reservation.i + ", chained on the fold head; standing "
      + (reserve.standing || {}).standing);
  const independent = deriveStanding(reservation, harnessFold);
  check("standing derives independently from the harness's fold",
    independent.standing === "STANDING",
    independent.ground);

  // --- 4. present ------------------------------------------------
  const key = generatePayerKey();
  const from = payerAddress(key.privateKey);
  const nonceBytes = new Uint8Array(32);
  crypto.getRandomValues(nonceBytes);
  const nonce = "0x" + hexOf(nonceBytes);
  const auth = {
    from, to: payTo, value: String(total),
    validAfter: 0, validBefore: actTime + 3600, nonce
  };
  const digestBytes = authorizationDigest(auth);
  const digest = "0x" + hexOf(digestBytes);
  const signature = signDigest(key.privateKey, digestBytes);
  console.log("\npayer (locally generated, this run only): " + from);
  console.log("authorization digest: " + digest + "\n");

  const ts = new Date(actTime * 1000).toISOString();
  const termsDigest = await actTermsDigest(TERMS);
  const payment = {
    accepts_entry: { index: 0, option: "standard", payTo },
    asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    authorization_digest: digest,
    from,
    governance_fee_micro_usdc: ch.governance_fee_micro_usdc,
    network: "eip155:8453",
    nonce,
    payTo,
    payment_header: "X-PAYMENT",
    required_micro_usdc: total,
    scheme: "exact",
    settlement: "authorization verified at crossing; settlement "
      + "is submitted by the endpoint's gas-only relayer (Gate 2) "
      + "and the outcome is receipted in this pair under "
      + "'settlement'",
    settlement_charge_micro_usdc: ch.settlement_charge_micro_usdc,
    settlement_charge_quote: ch.settlement_charge_quote,
    signature,
    signature_verified: true,
    tier: TERMS.tier,
    to: payTo,
    total_authorized_micro_usdc: total,
    valid_after: auth.validAfter,
    valid_before: auth.validBefore,
    value: String(total),
    value_micro_usdc: total,
    x402_version: 1
  };
  const settlement = {
    asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    attempted: false,
    build: "GATE-2",
    mode: "self-relayer",
    nonce,
    note: "pair-first (BUILD-Q-45): this pair was written before "
      + "any settlement submission; settlement is an eventual "
      + "leg -- attempted immediately when the RPC answers, "
      + "swept while PENDING, and its outcome is receipted as "
      + "an appended settlement record bound to this pair",
    payTo,
    settlement_state: "PENDING",
    status: "PENDING",
    value_micro_usdc: total
  };
  const crossingBody = {
    action: TERMS.action, counterparty: COUNTERPARTY,
    resource: TERMS.resource, scope_ref: TERMS.scope_ref,
    tier: TERMS.tier
  };
  const aContent = {
    act_terms_digest: termsDigest,
    back_reference: "ABSENT_NO_REFERENT",
    crossing: crossingBody,
    disposition: "ALLOW",
    governing_rule: health.governance.governing_rule,
    index_in_pair: 0,
    kind: "RECEIPT_ENDPOINT_SIDE",
    pair_class: "EVALUATION",
    pair_id: EXPECT.pairId,
    payment,
    recorded_by: "machine-economy-endpoint (StegVerse LLC)",
    reopening_condition: "NOT_INDETERMINATE",
    settlement,
    side: "endpoint",
    ts
  };
  const bContent = {
    ...aContent,
    index_in_pair: 1,
    kind: "RECEIPT_COUNTERPARTY_SIDE",
    recorded_by: COUNTERPARTY,
    side: "counterparty"
  };

  const presentRes = await call("POST", "/crossing/present", {
    chain: "parent", a: aContent, b: bContent,
    act_time_seconds: actTime, clock: CLOCK,
    staged_records: [reservation]
  });
  const present = await presentRes.json();
  if (presentRes.status !== 200) {
    check("presentation verifies and constructs", false,
      "HTTP " + presentRes.status + ": " + JSON.stringify(present));
  } else {
    const [r0, r1] = present.records;
    check("presentation verifies and constructs",
      present.disposition === "ALLOW"
        && present.settlement_state === "PENDING",
      "payment digest recomputed, signature recovered to the "
        + "payer " + from + ", value consistent with the "
        + "challenge, window covers the act time on the named "
        + "clock, nonce unspent at the fold; disposition "
        + present.disposition + ", settlement "
        + present.settlement_state);
    check("pair constructed on the reservation's record",
      r0.i === EXPECT.entries + 2 && r1.i === EXPECT.entries + 3
        && r0.prev === reservation.hash
        && r1.prev === r0.hash
        && r1.content.pair_anchor === r0.hash,
      "entries " + r0.i + "/" + r1.i + "; member 0 chained on "
        + "the reservation record " + reservation.hash
        + "; member 1 anchored on member 0");
    // --- 5. custody ---------------------------------------------
    check("custody projection carries the act and re-folds",
      present.custody_verified === true
        && present.custody_projection.staged_head
          === present.staged_head
        && present.staged_head === r1.hash
        && present.custody_projection.staged_count === 3
        && present.custody_projection.base_head === EXPECT.head,
      "projection over base " + present.base_head + ": "
        + "reservation + pair, staged head " + present.staged_head);
    // --- 6. staged readback --------------------------------------
    const readRes = await call("POST", "/crossing/staged", {
      projection: present.custody_projection
    });
    const readback = await readRes.json();
    check("staged run read back from the projection",
      readRes.status === 200 && readback.ok === true
        && readback.staged_count === 3
        && readback.staged_head === present.staged_head
        && readback.staged_records[2].hash === r1.hash,
      "readback verifies by re-fold: " + readback.staged_count
        + " records, staged head " + readback.staged_head);
  }

  console.log("\nharness-supplied inputs: the payer key (locally "
    + "generated; a counterparty wallet); the act time (" + CLOCK
    + "); the quote's public inputs (PAIR-000730's receipted "
    + "figures, read from the published record; a live Base fee "
    + "read and ETH/USD spot in a live act); the reservation "
    + "terms and reserving party (the act's own statement); the "
    + "staged run, carried in each act from its custody "
    + "projection.");
  const failed = checks.filter(c => !c.ok);
  console.log("\nrehearsal verdict: " + (failed.length === 0
    ? "ALL " + checks.length + " CHECKS PASS"
    : failed.length + " OF " + checks.length + " CHECKS FAILED"));
  console.log("the constructed pair is a rehearsal artifact: NOT "
    + "presented to the live door, NOT established.");
  process.exit(failed.length === 0 ? 0 : 1);
}

main().catch(e => {
  console.error("rehearsal errored: " + (e && e.stack || e));
  process.exit(2);
});
