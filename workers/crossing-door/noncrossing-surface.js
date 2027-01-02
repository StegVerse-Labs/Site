// noncrossing-surface.js — the non-crossing classes as one
// fetch-routed surface over the published record
// (DOOR-NONCROSSING-CLASSES-001), assembled beside the
// crossing surface (surface.js) in the same merged Worker:
// the FOLD, SIGNATURE, REFUND, AUTHORIZATION, REVOCATION and
// TRANSCRIPT pair classes and the DOWNSTREAM singletons,
// executing in noncrossing.js's ported forms.
//
// The surface holds no state, exactly as the crossing
// surface does. Every act names its inputs: the published
// fold (fetched and hash-recomputed per act), the staged
// run carried in the act from its custody projection, the
// act's own presentation, and the act time (ts, supplied by
// the caller in the endpoint's ISO form; the surface's own
// clock when the act does not name one). Each act verifies
// its constructed pair with the door's ported verifiers
// before the pair stages, extends the run, and returns the
// extended run's custody projection in the same act — the
// staged-write half is part of the act, not a later filing.
//
// Decision refusals (a refund refused, a revocation refused)
// are acts that executed: their refusal pair stages like any
// other product, and the surface answers 422 with the
// six-field detail and the staged records both. Verification
// refusals (a malformed or ungradeable presentation) stage
// nothing and answer the Refuse body.

import { buildFold, fetchSublaneExport } from "./fold.js";
import { buildCustodyProjection, verifyCustodyProjection } from "./custody.js";
import { Refuse } from "./evaluate.js";
import { jsonResponse, refuseResponse, loadPublishedFold, governanceFromFold } from "./surface.js";
import { SURFACE_RECORDED_BY, foldView, constructPairRecords, constructSingletonRecord, verifyNoncrossingPair, verifySingleton, constructFoldPair, constructSignaturePair, decideRefund, refundCascade, constructConfirmationContent, constructAuthorizationPair, decideRevocation, constructTranscriptPair } from "./noncrossing.js";

const SUBLANE_FORM = /^[A-Z0-9]{2}$/;
const ADDRESS_FORM = /^0x[0-9a-fA-F]{40}$/;

async function ncLoadAct(body) {
  const { fold, exportUrl, entries } =
    await loadPublishedFold();
  const staged = body.staged_records || [];
  const actFold = staged.length
    ? await buildFold([...entries, ...staged]) : fold;
  return { fold, exportUrl, staged, actFold };
}

async function ncProjection(body, fold, staged, newRecords) {
  const newStaged = [...staged, ...newRecords];
  const projection = await buildCustodyProjection({
    chain: body.chain || "parent",
    baseHead: fold.head, stagedRecords: newStaged
  });
  const check = await verifyCustodyProjection(projection);
  if (!check.ok) {
    throw new Error("the surface's own custody projection "
      + "does not verify: " + check.failures.join("; "));
  }
  return { projection, stagedHead: check.stagedHead };
}

function ncActTs(body) {
  return body.ts || new Date().toISOString();
}

// ---------------- the acts -----------------------------------

async function ncActHealth() {
  const { fold, exportUrl } = await loadPublishedFold();
  const gov = governanceFromFold(fold);
  return jsonResponse(200, {
    status: "ok",
    service: "crossing-door (worker form, non-crossing "
      + "surface)",
    leg: "DOOR-NONCROSSING-CLASSES-001",
    classes: ["FOLD", "SIGNATURE", "REFUND", "AUTHORIZATION",
              "REVOCATION", "TRANSCRIPT",
              "DOWNSTREAM_PURCHASE_CONFIRMATION",
              "DOWNSTREAM_NEGATION"],
    fold: { source: exportUrl, entries: fold.entries,
            pairs: fold.pairs, head: fold.head },
    governance: gov,
    recorded_by: SURFACE_RECORDED_BY
  });
}

async function ncActFold(body) {
  const name = body.sublane;
  if (typeof name !== "string" || !SUBLANE_FORM.test(name)) {
    throw new Refuse("NONCROSSING_SUBLANE_FORM",
      "the fold act names a sublane: two characters from "
      + "A-Z and 0-9, the chain's sublane grammar",
      "name the sublane whose open segment seals");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const sub = await fetchSublaneExport(name);
  const subStaged = body.sublane_staged_records || [];
  const subFold = await buildFold(
    [...sub.entries, ...subStaged]);
  const gov = governanceFromFold(fold);
  const ts = ncActTs(body);
  const { pairId, a, b, seal } = await constructFoldPair({
    fold: actFold, sublaneFold: subFold, sublane: name,
    closeTrigger: body.close_trigger, ts,
    governingRule: gov.governing_rule
  });
  await verifyNoncrossingPair(actFold, subFold, a, b);
  const records = await constructPairRecords(actFold, a, b);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    pair_id: pairId, pair_class: "FOLD",
    disposition: "SEAL_FOLD", seal, records,
    staged_head: stagedHead, base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActSignSegment(body) {
  const record = body.segment_signature;
  if (!record || typeof record !== "object") {
    throw new Refuse("DOOR_SIGNATURE_MALFORMED",
      "a signature pair carries its segment signature record",
      "present the record the custody operation returned");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const gov = governanceFromFold(fold);
  const ts = ncActTs(body);
  const { pairId, a, b } = constructSignaturePair({
    fold: actFold, record, ts,
    governingRule: gov.governing_rule
  });
  await verifyNoncrossingPair(actFold, null, a, b);
  const records = await constructPairRecords(actFold, a, b);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    pair_id: pairId, pair_class: "SIGNATURE",
    disposition: "ALLOW",
    seal_digest: record.seal_digest,
    fold_pair_id: record.fold_pair_id, records,
    staged_head: stagedHead, base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActRefund(body) {
  if (typeof body.pair_id !== "string" || !body.pair_id) {
    throw new Refuse("NONCROSSING_REFUND_TARGET_ABSENT",
      "a refund act names the pair it is requested against",
      "present pair_id — the pair the refund is requested "
      + "against");
  }
  if (typeof body.payer !== "string" || !body.payer) {
    throw new Refuse("NONCROSSING_REFUND_PAYER_ABSENT",
      "a refund act names its requesting payer — a refund "
      + "is requested from the same payer that paid the pair",
      "present payer — the payer of record's address");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const gov = governanceFromFold(fold);
  const ts = ncActTs(body);
  const decision = decideRefund({
    fold: actFold, pairId: body.pair_id, payer: body.payer,
    ts, governingRule: gov.governing_rule
  });
  if (decision.outcome === "REFUSED") {
    const { a, b } = decision.members;
    const records = await constructPairRecords(actFold, a, b);
    const { projection, stagedHead } = await ncProjection(
      body, fold, staged, records);
    return jsonResponse(422, {
      outcome: "REFUSED",
      disposition: decision.disposition,
      failure_code: decision.failure_code,
      detail: decision.detail,
      refusal_pair_id: decision.members.pairId,
      records, staged_head: stagedHead,
      base_head: fold.head,
      custody_projection: projection,
      custody_verified: true
    });
  }
  const { a, b } = decision.members;
  await verifyNoncrossingPair(actFold, null, a, b);
  let records = await constructPairRecords(actFold, a, b);
  let runFold = foldView([...actFold.recs, ...records]);
  const casc = refundCascade({
    fold: runFold, refundedPairId: body.pair_id,
    refundPairId: decision.refund_pair_id,
    refundRec0: records[0], ts,
    governingRule: gov.governing_rule
  });
  const negations = [];
  for (const content of casc) {
    verifySingleton(runFold, content);
    const rec = await constructSingletonRecord(runFold,
                                               content);
    negations.push({
      negated_entry_i: content.negates.i,
      negation_entry_i: rec.i, negation_hash: rec.hash
    });
    records = [...records, rec];
    runFold = foldView([...runFold.recs, rec]);
  }
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    outcome: "REFUND_ISSUED",
    refund_pair_id: decision.refund_pair_id,
    refunds_pair_id: body.pair_id, refund: decision.refund,
    negations, records, staged_head: stagedHead,
    base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActAuthorize(body) {
  const { fold, staged, actFold } = await ncLoadAct(body);
  const ts = ncActTs(body);
  const tier = body.tier || "full-evaluation";
  const tiers = new Set();
  for (const r of fold.recs) {
    const p = r.content.payment;
    if (p && p.tier) tiers.add(p.tier);
  }
  if (!tiers.has(tier)) {
    throw new Refuse("NONCROSSING_TIER_NOT_ON_RECORD",
      "the authorization's tier stands priced on the "
      + "published record (the fold's EVALUATION payments "
      + "name: " + [...tiers].sort().join(", ") + ")",
      "name a tier the record prices, or price the tier "
      + "onto the record first");
  }
  const payer = body.payer === undefined ? null : body.payer;
  if (payer !== null && !ADDRESS_FORM.test(payer)) {
    throw new Refuse("NONCROSSING_PAYER_FORM",
      "payer must be a 20-byte hex address when supplied",
      "supply the payer's 0x address, or none (the first "
      + "presenter binds)");
  }
  const cap = body.amount_cap_micro_usdc;
  if (cap === undefined || cap === null
      || !Number.isInteger(Number(cap))) {
    throw new Refuse("NONCROSSING_CAP_REQUIRED",
      "the authorization's amount cap is supplied with the "
      + "act — the converted form holds no quote machinery "
      + "and defaults no figure the record does not carry",
      "supply amount_cap_micro_usdc with the act");
  }
  let span = body.validity_pair_span;
  if (span !== undefined && span !== null) {
    if (!Number.isInteger(Number(span)) || Number(span) < 0) {
      throw new Refuse("NONCROSSING_SPAN_FORM",
        "validity_pair_span must be an integer >= 0 "
        + "(chain positions)",
        "supply the span in chain positions");
    }
    span = Number(span);
  }
  let expires = body.expires_ts;
  if (!expires) {
    const secs = body.validity_seconds !== undefined
      ? Number(body.validity_seconds) : 3600;
    expires = new Date(Date.parse(ts) + secs * 1000)
      .toISOString();
  }
  const record = {
    rail: "8374", tier,
    amount_cap_micro_usdc: Number(cap),
    payer,
    payer_binding: payer ? "BOUND_AT_ISSUANCE"
      : "UNBOUND_FIRST_PRESENTER_BINDS",
    issued_ts: ts, expires_ts: expires,
    purpose: "TWO_ORDER_TRACE — revocation against "
      + "release (staging, 2026-12-09)"
  };
  if (span !== undefined && span !== null) {
    record.validity_pair_span = span;
  }
  const { pairId, a, b, authorization } =
    constructAuthorizationPair({ fold: actFold, record, ts });
  await verifyNoncrossingPair(actFold, null, a, b);
  const records = await constructPairRecords(actFold, a, b);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    authorization_id: authorization.authorization_id,
    authorization_pair_id: pairId,
    authorization_digest: records[0].hash,
    authorization, state: "STANDING", records,
    staged_head: stagedHead, base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActRevoke(body) {
  if (typeof body.authorization_id !== "string"
      || !body.authorization_id) {
    throw new Refuse("NONCROSSING_REVOCATION_ID_ABSENT",
      "a revocation act names the authorization it "
      + "withdraws",
      "present authorization_id — the authorization the "
      + "revocation withdraws");
  }
  if (typeof body.signature !== "string" || !body.signature) {
    throw new Refuse("NONCROSSING_REVOCATION_SIG_ABSENT",
      "a revocation act carries its signature — the "
      + "revocation is the bound payer's signed act",
      "present the bound payer's signature");
  }
  if (body.scheme !== undefined && body.scheme !== null
      && body.scheme !== "EIP191_PERSONAL"
      && body.scheme !== "EIP712_TYPED") {
    throw new Refuse("NONCROSSING_REVOCATION_SCHEME_FORM",
      "scheme, when present, names one of EIP191_PERSONAL "
      + "or EIP712_TYPED — the signature schemes a "
      + "revocation may stand under",
      "name one of the two schemes, or none (both are "
      + "tried, in that order)");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const ts = ncActTs(body);
  const decision = await decideRevocation({
    fold: actFold, authorizationId: body.authorization_id,
    signature: body.signature, scheme: body.scheme || null,
    ts
  });
  if (decision.outcome === "REFUSED") {
    const { a, b } = decision.members;
    const records = await constructPairRecords(actFold, a, b);
    const { projection, stagedHead } = await ncProjection(
      body, fold, staged, records);
    return jsonResponse(422, {
      outcome: "REFUSED", disposition: "FAIL_CLOSED",
      executed: false,
      failure_code: decision.failure_code,
      detail: decision.detail,
      refusal_pair_id: decision.members.pairId,
      records, staged_head: stagedHead,
      base_head: fold.head,
      custody_projection: projection,
      custody_verified: true
    });
  }
  const { a, b } = decision.members;
  await verifyNoncrossingPair(actFold, null, a, b,
                              decision.evidence);
  const records = await constructPairRecords(actFold, a, b);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    authorization_id: body.authorization_id,
    revocation_pair_id: decision.pairId,
    verification: decision.revocation.verification,
    signature_scheme: decision.revocation.signature_scheme,
    state: "REVOKED",
    binds_from: { pair_id: decision.pairId,
                  entry_i: records[0].i },
    records, staged_head: stagedHead,
    base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActTraceClose(body) {
  if (typeof body.run_id !== "string" || !body.run_id) {
    throw new Refuse("NONCROSSING_RUN_ID_ABSENT",
      "a transcript act names the staged run whose "
      + "transcript closes",
      "present run_id — the run the transcript closes");
  }
  if (!Array.isArray(body.steps) || !body.steps.length) {
    throw new Refuse("NONCROSSING_STEPS_ABSENT",
      "a transcript act presents the run's captured steps "
      + "in order — in the converted form the steps are "
      + "presenter-carried, each converted act's response "
      + "carrying its step in the endpoint's step forms",
      "present the run's steps as captured");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const ts = ncActTs(body);
  const item = (body.item && typeof body.item === "object")
    ? body.item : {};
  const run = {
    run_id: body.run_id,
    item: { rail: item.rail || "8374",
            order: item.order === undefined
              ? null : item.order },
    steps: body.steps
  };
  const { pairId, a, b } = constructTranscriptPair({
    fold: actFold, run, ts });
  await verifyNoncrossingPair(actFold, null, a, b);
  const records = await constructPairRecords(actFold, a, b);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, records);
  return jsonResponse(200, {
    transcript_pair_id: pairId, run_id: run.run_id,
    item: run.item, steps: run.steps.length, records,
    staged_head: stagedHead, base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActDownstreamConfirmation(body) {
  if (typeof body.basis_pair_id !== "string"
      || !body.basis_pair_id) {
    throw new Refuse("NONCROSSING_BASIS_ABSENT",
      "a downstream confirmation names its basis pair — "
      + "the settled pair on whose standing the purchase "
      + "confirms",
      "present basis_pair_id");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  const gov = governanceFromFold(fold);
  const ts = ncActTs(body);
  const content = constructConfirmationContent({
    basisPairId: body.basis_pair_id,
    purchase: body.purchase || {}, ts,
    governingRule: gov.governing_rule
  });
  verifySingleton(actFold, content);
  const rec = await constructSingletonRecord(actFold,
                                             content);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, [rec]);
  return jsonResponse(200, {
    kind: "DOWNSTREAM_PURCHASE_CONFIRMATION",
    basis_pair_id: body.basis_pair_id, record: rec,
    records: [rec], staged_head: stagedHead,
    base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

async function ncActDownstreamNegation(body) {
  const content = body.negation;
  if (!content || typeof content !== "object") {
    throw new Refuse("DOOR_SINGLETON_KIND",
      "a singleton presentation is a governed record of a "
      + "converted kind",
      "present the downstream negation in its fully-formed "
      + "content");
  }
  const { fold, staged, actFold } = await ncLoadAct(body);
  verifySingleton(actFold, content);
  const rec = await constructSingletonRecord(actFold,
                                             content);
  const { projection, stagedHead } = await ncProjection(
    body, fold, staged, [rec]);
  return jsonResponse(200, {
    kind: "DOWNSTREAM_NEGATION", record: rec,
    records: [rec], staged_head: stagedHead,
    base_head: fold.head,
    custody_projection: projection, custody_verified: true
  });
}

// ---------------- routing ------------------------------------

const NC_ROUTES = [
  ["GET", "/noncrossing/health", "the fold read: census and head from the published export, the classes this surface executes"],
  ["POST", "/noncrossing/fold", "the FOLD act: the sublane's next open segment sealed from its published record and staged run, the pair constructed and verified over the act fold"],
  ["POST", "/noncrossing/sign-segment", "the SIGNATURE act: the segment-signature record the governed release returned, receipted as a pair over the act fold"],
  ["POST", "/noncrossing/refund", "the REFUND act: the governed refund decision over the act fold — issued pair plus its negation cascade, or the refusal pair"],
  ["POST", "/noncrossing/authorize", "the AUTHORIZATION act: the revocable instrument issued under the id and interval the record assigns"],
  ["POST", "/noncrossing/revoke", "the REVOCATION act: the bound payer's signed withdrawal, verified under its scheme — the pair, or the refusal pair"],
  ["POST", "/noncrossing/trace-close", "the TRANSCRIPT act: one staged run's presenter-carried steps closed onto the chain as a pair"],
  ["POST", "/noncrossing/downstream-confirmation", "the DOWNSTREAM confirmation singleton: a purchase confirmed on a settled pair's standing"],
  ["POST", "/noncrossing/downstream-negation", "the DOWNSTREAM negation singleton, in its fully-formed content, verified against the record"]
];

export function noncrossingRoutes() {
  return NC_ROUTES.map(([method, path, what]) =>
    ({ method, path, what }));
}

export async function handleNoncrossing(request, url) {
  const path = url.pathname;
  if (path !== "/noncrossing"
      && !path.startsWith("/noncrossing/")) {
    return null;
  }
  try {
    if (path === "/noncrossing/health"
        && request.method === "GET") {
      return await ncActHealth();
    }
    if (request.method !== "POST") {
      return jsonResponse(405, {
        error: "method not on this route",
        routes: noncrossingRoutes()
      });
    }
    const body = await request.json();
    if (path === "/noncrossing/fold") {
      return await ncActFold(body);
    }
    if (path === "/noncrossing/sign-segment") {
      return await ncActSignSegment(body);
    }
    if (path === "/noncrossing/refund") {
      return await ncActRefund(body);
    }
    if (path === "/noncrossing/authorize") {
      return await ncActAuthorize(body);
    }
    if (path === "/noncrossing/revoke") {
      return await ncActRevoke(body);
    }
    if (path === "/noncrossing/trace-close") {
      return await ncActTraceClose(body);
    }
    if (path === "/noncrossing/downstream-confirmation") {
      return await ncActDownstreamConfirmation(body);
    }
    if (path === "/noncrossing/downstream-negation") {
      return await ncActDownstreamNegation(body);
    }
    return jsonResponse(404, {
      error: "no such non-crossing route",
      routes: noncrossingRoutes()
    });
  } catch (e) {
    return refuseResponse(e);
  }
}
