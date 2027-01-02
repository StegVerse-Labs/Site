// surface.js — the assembled execution surface,
// DOOR__CONVERSION__07 build step 3: the crossing acts for the
// EVALUATION class as one fetch-routed surface over the
// published record, assembling step 1's EVALUATION form
// (evaluate.js) and step 2's custody act and reservation
// (custody.js, reservation.js) without rewriting their cores.
//
// The surface holds no state. Every act names its inputs:
//
//   fold            — the published export, fetched and
//                     hash-recomputed per act (fold.js); never
//                     a host file, never a cached copy.
//   staged run      — carried by the caller in the act itself,
//                     read from the act's custody projection;
//                     the surface extends it and returns its
//                     new custody projection. Custody is the
//                     serialization (step 2's form).
//   governance      — read from the published record: the most
//                     recent EVALUATION pair on the fold carries
//                     the governing rule (the offer artifact and
//                     its version) and the tier's figures the
//                     surface grades and prices under. No host
//                     configuration file is read.
//   quote inputs    — the quote's public inputs (Base fee
//                     conditions, ETH/USD spot, the gas basis),
//                     supplied to the challenge act at act
//                     time. See the staleness determination.
//   act time        — the executing surface's clock, supplied
//                     per act and named by the caller
//                     (act_time_seconds, clock). A window
//                     verdict states whose clock it read.
//
// The quote's staleness determination, taken at this step as
// the record directs: LIVE-OR-FAIL-CLOSED. The quote is
// computed at the executing surface at challenge time from
// public inputs read at that moment; the surface holds no
// quote cache and serves no stale quote, flagged or otherwise.
// With the live inputs absent, no paid challenge issues — the
// act fails closed. (The scoping's other admissible form — a
// staleness rule over the last receipted quote — was not
// taken: a cache by another name, and this surface keeps no
// state to cache in.)

import { fetchPublishedExport, buildFold } from "./fold.js";
import { evaluateCrossing, Refuse } from "./evaluate.js";
import { buildCustodyProjection, verifyCustodyProjection } from "./custody.js";
import { constructReservation, deriveStanding, RESERVATION_KIND } from "./reservation.js";

export const QUOTE_STALENESS_DETERMINATION =
  "live-or-fail-closed: the quote is computed at challenge "
  + "time from public inputs read at that moment; the surface "
  + "holds no quote cache and serves no stale quote; absent "
  + "the live inputs, no paid challenge issues";

const USDC_ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const QUOTE_FORMULA = "ceil(gas_units_basis * (2*base_fee_per_gas"
  + " + priority_fee_per_gas) * eth_usd / 1e18, to the next"
  + " micro-USDC)";
const QUOTE_TTL_SECONDS = 45;

export const SURFACE_INPUTS = [
  "the published export (fetched and hash-recomputed per act)",
  "the staged run, carried in the act from its custody projection",
  "the governance configuration, read from the published fold",
  "the quote's public inputs, supplied at challenge time",
  "the act time, supplied per act with its clock named"
];

export function jsonResponse(status, obj) {
  return new Response(JSON.stringify(obj, null, 1), {
    status,
    headers: {
      "content-type": "application/json",
      "access-control-allow-origin": "*"
    }
  });
}

export function refuseResponse(e) {
  if (e instanceof Refuse) return jsonResponse(422, e.body);
  return jsonResponse(500, {
    error: "surface error",
    detail: String(e && e.message || e)
  });
}

// The published fold, read the door's way: fetched whole,
// every entry's hash recomputed before its census is trusted.
export async function loadPublishedFold() {
  const { url, entries } = await fetchPublishedExport();
  const fold = await buildFold(entries);
  return { fold, exportUrl: url, entries };
}

// The governance the surface grades under, read from the
// published record: the most recent EVALUATION pair standing
// on the fold carries the governing rule (offer artifact,
// version) and, in its payment, the tier's governance fee and
// the payTo its accepts entry names. A fold carrying no
// EVALUATION pair states no governance, and the surface fails
// closed rather than grading under law it cannot read.
export function governanceFromFold(fold, tier) {
  for (let i = fold.recs.length - 1; i >= 0; i--) {
    const c = fold.recs[i].content;
    if (c.pair_class === "EVALUATION" && c.index_in_pair === 0
        && c.payment && c.governing_rule
        && (tier === undefined || c.payment.tier === tier)) {
      return {
        governing_rule: c.governing_rule,
        tier: c.payment.tier,
        governance_fee_micro_usdc:
          c.payment.governance_fee_micro_usdc,
        pay_to: c.payment.accepts_entry
          ? c.payment.accepts_entry.payTo : c.payment.payTo,
        read_from: "the published fold's most recent EVALUATION"
          + " pair, " + c.pair_id + " (entry " + fold.recs[i].i + ")"
      };
    }
  }
  throw new Refuse("DOOR_GOVERNANCE_NOT_ON_RECORD",
    "the published fold carries an EVALUATION pair whose "
    + "governing rule and tier figures the surface reads",
    "publish the governance with the record it governs; the "
    + "surface reads no host configuration file");
}

// The settlement charge, by the formula the record receipts:
// ceil(gas_units_basis * (2*base_fee + priority) * eth_usd
// / 1e18, to the next micro-USDC), computed in integers —
// eth_usd carried as a decimal scaled by 1e6, so no float
// stands between the inputs and the figure.
function settlementChargeMicro(q) {
  const wei = BigInt(q.gas_units_basis)
    * (2n * BigInt(q.base_fee_per_gas_wei)
       + BigInt(q.priority_fee_per_gas_wei));
  const scaled = decimalScaled(q.eth_usd, 6);
  const denom = 10n ** 18n;
  const num = wei * scaled;
  return Number((num + denom - 1n) / denom);
}

function decimalScaled(x, scale) {
  const s = String(x);
  const neg = s.startsWith("-");
  const [ip, fp = ""] = (neg ? s.slice(1) : s).split(".");
  const frac = (fp + "0".repeat(scale)).slice(0, scale);
  const v = BigInt(ip || "0") * 10n ** BigInt(scale) + BigInt(frac || "0");
  return neg ? -v : v;
}

// ---------------- the acts -----------------------------------

async function actHealth() {
  const { fold, exportUrl } = await loadPublishedFold();
  const gov = governanceFromFold(fold);
  return jsonResponse(200, {
    status: "ok",
    service: "crossing-door (worker form, assembled surface)",
    leg: "DOOR__CONVERSION__07 build step 3",
    fold: {
      source: exportUrl,
      entries: fold.entries,
      pairs: fold.pairs,
      head: fold.head
    },
    governance: gov,
    inputs: SURFACE_INPUTS,
    quote_staleness_determination: QUOTE_STALENESS_DETERMINATION
  });
}

// The 402 challenge: priced at act time from the quote's
// public inputs, supplied with the act. Absent them, the
// challenge fails closed — no paid challenge issues (the
// staleness determination, operating).
async function actChallenge(body) {
  const { fold, exportUrl } = await loadPublishedFold();
  const crossing = body.crossing || {};
  const gov = governanceFromFold(fold, crossing.tier);
  const q = body.quote_inputs;
  const required = ["gas_units_basis", "base_fee_per_gas_wei",
    "priority_fee_per_gas_wei", "eth_usd"];
  if (!q || required.some(k => q[k] === undefined || q[k] === null)) {
    throw new Refuse("DOOR_QUOTE_INPUTS_ABSENT",
      "the challenge prices from the quote's public inputs "
      + "read at challenge time (live-or-fail-closed; the "
      + "surface holds no quote cache)",
      "supply gas_units_basis, base_fee_per_gas_wei, "
      + "priority_fee_per_gas_wei and eth_usd with the act, "
      + "read live at challenge time");
  }
  if (body.act_time_seconds === undefined || !body.clock) {
    throw new Refuse("DOOR_CLOCK_UNNAMED",
      "the challenge names its act time and whose clock read it",
      "supply act_time_seconds and clock with the act");
  }
  const charge = settlementChargeMicro(q);
  const total = gov.governance_fee_micro_usdc + charge;
  const quote = {
    base_fee_per_gas_wei: Number(q.base_fee_per_gas_wei),
    eth_usd: Number(q.eth_usd),
    formula: QUOTE_FORMULA,
    gas_units_basis: Number(q.gas_units_basis),
    max_fee_per_gas_wei: q.max_fee_per_gas_wei !== undefined
      ? Number(q.max_fee_per_gas_wei)
      : Number(2n * BigInt(q.base_fee_per_gas_wei)
               + BigInt(q.priority_fee_per_gas_wei)),
    priority_fee_per_gas_wei: Number(q.priority_fee_per_gas_wei),
    quote_stale: false,
    quote_ttl_seconds: QUOTE_TTL_SECONDS,
    quoted_at_unix: body.act_time_seconds,
    settlement_charge_micro_usdc: charge
  };
  return jsonResponse(402, {
    error: "payment required",
    x402_version: 1,
    accepts: [{
      scheme: "exact",
      network: "eip155:8453",
      asset: USDC_ASSET,
      payTo: gov.pay_to,
      index: 0,
      option: "standard",
      max_amount_required_micro_usdc: total
    }],
    crossing,
    governance: gov,
    governance_fee_micro_usdc: gov.governance_fee_micro_usdc,
    settlement_charge_micro_usdc: charge,
    required_micro_usdc: total,
    settlement_charge_quote: quote,
    quote_staleness_determination: QUOTE_STALENESS_DETERMINATION,
    clock: { act_time_seconds: body.act_time_seconds,
             read_from: body.clock },
    fold: { source: exportUrl, entries: fold.entries,
            pairs: fold.pairs, head: fold.head }
  });
}

// The reservation: a staged record constructed against the
// published fold (reservation.js), its standing derived from
// the fold in the same act.
async function actReserve(body) {
  const { fold } = await loadPublishedFold();
  const staged = body.staged_records || [];
  const rec = await constructReservation({
    chain: body.chain || "parent",
    fold,
    stagedRecords: staged,
    terms: body.terms,
    reservingParty: body.reserving_party
  });
  return jsonResponse(200, {
    reservation: rec,
    standing: deriveStanding(rec, fold),
    base_head: fold.head
  });
}

// The presentation: verify and construct over the fold the
// staged run extends, then carry the extended run into its
// custody projection in the same act — the staged-write half
// is part of the act, not a later filing.
async function actPresent(body) {
  const chain = body.chain || "parent";
  const staged = body.staged_records || [];
  const { fold, entries } = await loadPublishedFold();
  // The act's fold: the published fold extended by the staged
  // run it carries — buildFold recomputes the staged records'
  // hashes on the same discipline as the published entries,
  // so the pair chains onto the run's head and the nonce
  // census covers the run whole.
  const actFold = staged.length
    ? await buildFold([...entries, ...staged]) : fold;
  // The reservation binding: a pair presented under a
  // reservation standing in the staged run carries that
  // reservation's act-terms digest on its first member — the
  // binding deriveStanding reads when the act establishes.
  const a = body.a || {};
  for (const rec of staged) {
    const c = rec.content || {};
    if (c.kind === RESERVATION_KIND && c.pair_id === a.pair_id
        && a.act_terms_digest !== c.act_terms_digest) {
      throw new Refuse("DOOR_RESERVATION_BINDING",
        "a pair presented under a standing reservation "
        + "carries the reservation's act-terms digest",
        "present the act the reservation reserved, its terms "
        + "digest on the pair's first member");
    }
  }
  const result = await evaluateCrossing({
    fold: actFold,
    aContent: body.a,
    bContent: body.b,
    actTimeSeconds: body.act_time_seconds,
    stagedCount: 0
  });
  const newStaged = [...staged, ...result.records];
  const projection = await buildCustodyProjection({
    chain, baseHead: fold.head, stagedRecords: newStaged
  });
  const check = await verifyCustodyProjection(projection);
  if (!check.ok) {
    throw new Error("the surface's own custody projection "
      + "does not verify: " + check.failures.join("; "));
  }
  return jsonResponse(200, {
    pair_id: result.pair_id,
    disposition: result.disposition,
    settlement_state: result.settlement_state,
    records: result.records,
    staged_head: result.staged_head,
    base_head: fold.head,
    custody_projection: projection,
    custody_verified: check.ok,
    clock: { act_time_seconds: body.act_time_seconds,
             read_from: body.clock || null }
  });
}

// The staged readback: a custody projection presented to the
// surface is verified by re-fold (custody.js) and its staged
// run returned as read — the readback a KV reader holds.
async function actStagedReadback(body) {
  const projection = body.projection;
  if (!projection || typeof projection !== "object") {
    throw new Refuse("DOOR_CUSTODY_PROJECTION_ABSENT",
      "the staged readback is read from a custody projection",
      "present the projection document the custody act issued");
  }
  const check = await verifyCustodyProjection(projection);
  if (!check.ok) {
    return jsonResponse(422, {
      ok: false, failures: check.failures
    });
  }
  return jsonResponse(200, {
    ok: true,
    chain: projection.chain,
    base_head: projection.base_head,
    staged_head: check.stagedHead,
    staged_count: check.records,
    staged_records: projection.staged_records
  });
}

// ---------------- routing ------------------------------------

const ROUTES = [
  ["GET", "/crossing/health", "the fold read: census and head from the published export, governance as read from the record"],
  ["POST", "/crossing/challenge", "the 402 challenge: the quote computed at act time from its supplied public inputs (live-or-fail-closed)"],
  ["POST", "/crossing/reserve", "the reservation as a staged record against the published fold, standing derived in the act"],
  ["POST", "/crossing/present", "the presentation: payment verified and pair constructed over the fold and staged run, the extended run carried into its custody projection"],
  ["POST", "/crossing/staged", "the staged readback: a custody projection verified by re-fold, its staged run returned as read"]
];

export function crossingRoutes() {
  return ROUTES.map(([method, path, what]) => ({ method, path, what }));
}

export async function handleCrossing(request, url) {
  const path = url.pathname;
  if (path !== "/crossing" && !path.startsWith("/crossing/")) {
    return null;
  }
  try {
    if (path === "/crossing/health" && request.method === "GET") {
      return await actHealth();
    }
    if (request.method !== "POST") {
      return jsonResponse(405, {
        error: "method not on this route",
        routes: crossingRoutes()
      });
    }
    const body = await request.json();
    if (path === "/crossing/challenge") return await actChallenge(body);
    if (path === "/crossing/reserve") return await actReserve(body);
    if (path === "/crossing/present") return await actPresent(body);
    if (path === "/crossing/staged") return await actStagedReadback(body);
    return jsonResponse(404, {
      error: "no such crossing route", routes: crossingRoutes()
    });
  } catch (e) {
    return refuseResponse(e);
  }
}
