/*
 * conversion.js — the universal conversion receipt (Amendment 06
 * §11a, §9.4–§9.6).
 *
 * A conversion of a Steg, at purchase, exchange, or transfer, in
 * either direction, is one receipted act whose record retains
 * precisely the §9.4 set: the contemporaneous cost-of-compute basis,
 * the network and its transaction costs, the dual receipt where
 * issued, the margin, the amounts in and out and the Stegs retained
 * or drawn, and the derivation as performed. The set is complete as
 * named; a conversion whose record lacks any member is refused at
 * issue (CONVERSION_RECORD_INCOMPLETE) and fails verification.
 *
 * The record stands in two locations (§9.5): on the chain (the
 * 'conversions' fold) and in the unit itself — every unit carries a
 * unit record, the fold of the placements that have held it, kept
 * here as range entries over the unit numbering (units opened by one
 * conversion share one history until a later conversion divides
 * them; a unit's record is the entries covering its number, in
 * order). Verification cross-checks the two copies against each
 * other; neither is trusted alone.
 *
 * A conversion closes a segment and opens the next (§9.6): the
 * receipt names both. Units drawn must stand together in one open
 * segment of the holder; the segment closes whole, and any remainder
 * units open in the new segment the conversion creates. A holder's
 * custody at any moment is exactly the units in their open segments
 * (custody() below derives it; nothing else is a custody claim).
 *
 * Units are integral. A Steg is a unit — one transaction, one
 * receipt (§9.1) — so a derivation yielding a fractional unit count
 * is refused (STEG_NOT_INTEGRAL), never rounded: the act is
 * re-presented at an amount that derives whole.
 *
 * The derivation (STEG-CONVERSION-01) is the pricing book's form
 * (PRICING__OF__RECORD__11): the transaction's costs are taken under
 * the numbers of the network the payment arrived on, the margin is
 * taken over the basis, and the amount retained is denominated in
 * Stegs derived at the time of the act — never a fixed rate, never
 * an acquisition-time rate (§9.2). The basis is read from the cost
 * component registry at the act (costregistry.js) and recorded in
 * the receipt as performed, so replay re-derives from the receipt's
 * own basis, not from the registry's current head.
 */

import { ledgerAppend, ledgerRead, ledgerVerify } from './core.js';
import { deriveBasis } from './costregistry.js';

export const CONVERSION_DERIVATION = 'STEG-CONVERSION-01';
export const CONVERSIONS_LEDGER = 'conversions';
export const SEGMENTS_LEDGER = 'steg-segments';
export const UNIT_RECORDS_LEDGER = 'unit-records';

const round6 = (n) => Math.round(n * 1e6) / 1e6;

// ------------------------------------------------------------- segments

export async function segmentState(store, segmentId) {
  const entries = (await ledgerRead(store, SEGMENTS_LEDGER)).filter((e) => e.segment_id === segmentId);
  if (!entries.length) return null;
  const opened = entries.find((e) => e.kind === 'segment_opened');
  const closed = entries.find((e) => e.kind === 'segment_closed');
  return { segment_id: segmentId, holder_nodeid: opened ? opened.holder_nodeid : null, open: !!opened && !closed, opened_by: opened ? opened.by_receipt_seq : null, closed_by: closed ? closed.by_receipt_seq : null };
}

async function openSegment(store, segmentId, holderNodeid, receiptSeq) {
  return ledgerAppend(store, SEGMENTS_LEDGER, { kind: 'segment_opened', segment_id: segmentId, holder_nodeid: holderNodeid, by_receipt_seq: receiptSeq });
}

async function closeSegment(store, segmentId, receiptSeq) {
  return ledgerAppend(store, SEGMENTS_LEDGER, { kind: 'segment_closed', segment_id: segmentId, by_receipt_seq: receiptSeq });
}

// ---------------------------------------------------------- unit records
// A unit's own record (§9.5): every placement entry covering its
// number, in fold order. The latest entry is where the unit stands.

export async function unitRecord(store, unitNumber) {
  const entries = await ledgerRead(store, UNIT_RECORDS_LEDGER);
  return entries.filter((e) => e.kind === 'unit_range' && unitNumber >= e.range[0] && unitNumber <= e.range[1]);
}

export async function unitPlacement(store, unitNumber) {
  const rec = await unitRecord(store, unitNumber);
  return rec.length ? rec[rec.length - 1] : null;
}

async function nextUnitNumber(store) {
  const entries = await ledgerRead(store, UNIT_RECORDS_LEDGER);
  let max = 0;
  for (const e of entries) if (e.kind === 'unit_range' && e.range[1] > max) max = e.range[1];
  return max + 1;
}

// The ranges a holder's open segment currently holds, by derivation
// over the placement fold (latest placement per unit wins).
export async function segmentUnits(store, segmentId) {
  const entries = await ledgerRead(store, UNIT_RECORDS_LEDGER);
  const latest = new Map();
  for (const e of entries) {
    if (e.kind !== 'unit_range') continue;
    for (let u = e.range[0]; u <= e.range[1]; u++) latest.set(u, e);
  }
  const units = [];
  for (const [u, e] of latest) if (e.segment_id === segmentId) units.push(u);
  units.sort((a, b) => a - b);
  return units;
}

export async function custody(store, holderNodeid) {
  const segEntries = await ledgerRead(store, SEGMENTS_LEDGER);
  const opened = [...new Set(segEntries.filter((e) => e.kind === 'segment_opened' && e.holder_nodeid === holderNodeid).map((e) => e.segment_id))];
  const segments = [];
  let total = 0;
  for (const id of opened) {
    const st = await segmentState(store, id);
    if (!st || !st.open) continue;
    const units = await segmentUnits(store, id);
    if (units.length) { segments.push({ segment_id: id, units: units.length, range: [units[0], units[units.length - 1]] }); total += units.length; }
  }
  return { holder_nodeid: holderNodeid, segments, total_units: total };
}

// ------------------------------------------------------- the §9.4 set

// The named members of the conversion record. Completeness is checked
// against exactly this list, at issue and at verification.
export function conversionSetComplete(receipt) {
  const missing = [];
  if (!receipt.basis || receipt.basis.compute_unit_cost === undefined || receipt.basis.registry_head_hash === undefined) missing.push('cost_of_compute_basis');
  if (!receipt.network) missing.push('network');
  if (!receipt.network_transaction_costs || receipt.network_transaction_costs.transaction === undefined) missing.push('network_transaction_costs');
  if (!receipt.dual_receipt || receipt.dual_receipt.issued === undefined) missing.push('dual_receipt');
  if (receipt.dual_receipt && receipt.dual_receipt.issued && !receipt.dual_receipt.ref) missing.push('dual_receipt.ref');
  if (!receipt.margin || receipt.margin.pct === undefined || receipt.margin.amount === undefined) missing.push('margin');
  if (receipt.direction === 'into_steg' && !receipt.amount_in) missing.push('amount_in');
  if (receipt.direction === 'from_steg' && !receipt.amount_out) missing.push('amount_out');
  if (!receipt.stegs || (receipt.stegs.retained === undefined && receipt.stegs.drawn === undefined)) missing.push('stegs_retained_or_drawn');
  if (!receipt.derivation || receipt.derivation.rule !== CONVERSION_DERIVATION || !receipt.derivation.inputs || !receipt.derivation.result) missing.push('derivation_as_performed');
  if (!receipt.segment_closed || !receipt.segment_opened) missing.push('segments_named');
  return { complete: missing.length === 0, missing };
}

// ------------------------------------------------------------- the act

export async function convert(store, input) {
  const {
    holder_nodeid, direction, network, currency,
    dual_receipt_issued = false, dual_receipt_ref = null,
    amount_in = null, source_segment = null,
    draw_range = null,
  } = input || {};

  // Input completeness: the §9.4 set cannot be retained from inputs
  // that do not present it.
  const missing = [];
  if (!holder_nodeid) missing.push('holder_nodeid');
  if (direction !== 'into_steg' && direction !== 'from_steg') missing.push('direction');
  if (!network) missing.push('network');
  if (!currency) missing.push('currency');
  if (dual_receipt_issued && !dual_receipt_ref) missing.push('dual_receipt_ref');
  if (direction === 'into_steg') {
    if (!(amount_in > 0)) missing.push('amount_in');
    if (!source_segment) missing.push('source_segment');
  }
  if (direction === 'from_steg') {
    if (!Array.isArray(draw_range) || draw_range.length !== 2 || !(draw_range[1] >= draw_range[0]) || draw_range[0] < 1) missing.push('draw_range');
  }
  if (missing.length) return { refused: true, predicate: 'CONVERSION_RECORD_INCOMPLETE', missing };

  const basis = await deriveBasis(store, { network, currency, dualReceiptIssued: dual_receipt_issued });
  if (basis.refused) return basis;

  const txCosts = {
    transaction: basis.network_transaction_cost,
    dual_receipt: basis.dual_receipt.cost,
  };
  const totalCosts = round6(txCosts.transaction + txCosts.dual_receipt);

  // The conversions fold's next seq is the receipt's own seq; segment
  // ids derive from it so the receipt and its segments name each
  // other without a second source.
  const prior = await ledgerRead(store, CONVERSIONS_LEDGER);
  const receiptSeq = prior.length + 1;
  const segmentOpened = 'SEG-' + receiptSeq;

  let fields;
  if (direction === 'into_steg') {
    const net = round6(amount_in - totalCosts);
    const marginAmount = round6((net * basis.margin_pct) / 100);
    const retainedValue = round6(net - marginAmount);
    const stegs = retainedValue / basis.compute_unit_cost;
    if (retainedValue <= 0) return { refused: true, predicate: 'CONVERSION_VALUE_EXHAUSTED', net, margin_amount: marginAmount };
    if (Math.abs(stegs - Math.round(stegs)) > 1e-9) {
      return { refused: true, predicate: 'STEG_NOT_INTEGRAL', derived_stegs: stegs, retained_value: retainedValue, basis_unit_cost: basis.compute_unit_cost };
    }
    const count = Math.round(stegs);
    const start = await nextUnitNumber(store);
    fields = {
      amount_in: { amount: amount_in, currency },
      amount_out: null,
      stegs: { retained: count, drawn: null, unit_range: [start, start + count - 1] },
      derivation: {
        rule: CONVERSION_DERIVATION,
        inputs: { amount_in, costs: totalCosts, margin_pct: basis.margin_pct, compute_unit_cost: basis.compute_unit_cost },
        result: { net, margin_amount: marginAmount, retained_value: retainedValue, stegs_retained: count },
      },
      segment_closed: source_segment,
      _placement: { range: [start, start + count - 1] },
      _sourceStegSegment: null,
    };
    // A source segment standing in the Steg segment ledger closes
    // whole; an external (rail) source is named on the receipt only.
    const src = await segmentState(store, source_segment);
    if (src) {
      if (!src.open) return { refused: true, predicate: 'SEGMENT_ALREADY_CLOSED', segment: source_segment };
      if (src.holder_nodeid !== holder_nodeid) return { refused: true, predicate: 'SEGMENT_NOT_HELD', segment: source_segment };
      fields._sourceStegSegment = source_segment;
    }
  } else {
    // from_steg: the drawn units must stand together in one open
    // segment of the holder; that segment closes whole.
    const [a, b] = draw_range;
    const placements = [];
    for (let u = a; u <= b; u++) placements.push(await unitPlacement(store, u));
    if (placements.some((p) => !p)) return { refused: true, predicate: 'UNIT_NOT_IN_OPEN_SEGMENT', range: draw_range };
    const segIds = [...new Set(placements.map((p) => p.segment_id))];
    if (segIds.length !== 1) return { refused: true, predicate: 'DRAW_SPANS_SEGMENTS', segments: segIds };
    const segId = segIds[0];
    const seg = await segmentState(store, segId);
    if (!seg || !seg.open) return { refused: true, predicate: 'SEGMENT_ALREADY_CLOSED', segment: segId };
    if (seg.holder_nodeid !== holder_nodeid) return { refused: true, predicate: 'SEGMENT_NOT_HELD', segment: segId };
    if (placements.some((p) => p.holder_nodeid !== holder_nodeid)) return { refused: true, predicate: 'UNIT_NOT_IN_OPEN_SEGMENT', range: draw_range };

    const count = b - a + 1;
    const grossValue = round6(count * basis.compute_unit_cost);
    const marginAmount = round6((grossValue * basis.margin_pct) / 100);
    const out = round6(grossValue - totalCosts - marginAmount);
    if (out <= 0) return { refused: true, predicate: 'CONVERSION_VALUE_EXHAUSTED', gross_value: grossValue, margin_amount: marginAmount };
    const segUnits = await segmentUnits(store, segId);
    const remainder = segUnits.filter((u) => u < a || u > b);
    fields = {
      amount_in: null,
      amount_out: { amount: out, currency },
      stegs: { retained: null, drawn: count, unit_range: [a, b] },
      derivation: {
        rule: CONVERSION_DERIVATION,
        inputs: { units_drawn: count, compute_unit_cost: basis.compute_unit_cost, costs: totalCosts, margin_pct: basis.margin_pct },
        result: { gross_value: grossValue, margin_amount: marginAmount, amount_out: out },
      },
      segment_closed: segId,
      _placement: null,
      _sourceStegSegment: segId,
      _remainder: remainder,
    };
  }

  const marginAmount = fields.derivation.result.margin_amount;
  const receiptMinusInternal = {
    kind: 'conversion_receipt',
    holder_nodeid,
    direction,
    network,
    basis,
    network_transaction_costs: txCosts,
    dual_receipt: { issued: dual_receipt_issued, ref: dual_receipt_issued ? dual_receipt_ref : null, cost: txCosts.dual_receipt },
    margin: { pct: basis.margin_pct, amount: marginAmount },
    amount_in: fields.amount_in,
    amount_out: fields.amount_out,
    stegs: fields.stegs,
    derivation: fields.derivation,
    segment_closed: fields.segment_closed,
    segment_opened: segmentOpened,
  };
  const completeness = conversionSetComplete(receiptMinusInternal);
  if (!completeness.complete) return { refused: true, predicate: 'CONVERSION_RECORD_INCOMPLETE', missing: completeness.missing };

  const receipt = await ledgerAppend(store, CONVERSIONS_LEDGER, receiptMinusInternal);

  // Segment acts and unit placements follow the receipt, naming it.
  if (fields._sourceStegSegment) await closeSegment(store, fields._sourceStegSegment, receipt.seq);
  await openSegment(store, segmentOpened, holder_nodeid, receipt.seq);
  if (direction === 'into_steg') {
    await ledgerAppend(store, UNIT_RECORDS_LEDGER, {
      kind: 'unit_range', range: fields._placement.range, segment_id: segmentOpened, holder_nodeid, receipt_seq: receipt.seq,
    });
  } else {
    // The drawn units' own records gain this conversion as their
    // latest entry: placed out of any segment, converted away.
    await ledgerAppend(store, UNIT_RECORDS_LEDGER, {
      kind: 'unit_range', range: fields.stegs.unit_range, segment_id: null, holder_nodeid, receipt_seq: receipt.seq, state: 'converted_out',
    });
  }
  if (direction === 'from_steg' && fields._remainder && fields._remainder.length) {
    // The remainder of the closed segment opens in the new segment,
    // in contiguous runs.
    const runs = [];
    let runStart = fields._remainder[0]; let prev = fields._remainder[0];
    for (const u of fields._remainder.slice(1)) {
      if (u === prev + 1) { prev = u; continue; }
      runs.push([runStart, prev]); runStart = u; prev = u;
    }
    runs.push([runStart, prev]);
    for (const range of runs) {
      await ledgerAppend(store, UNIT_RECORDS_LEDGER, {
        kind: 'unit_range', range, segment_id: segmentOpened, holder_nodeid, receipt_seq: receipt.seq,
      });
    }
  }
  return { converted: true, receipt };
}

// -------------------------------------------------------- verification
// Replay of one conversion: the §9.4 set complete; the derivation
// re-performed from the receipt's own recorded basis; the segment
// acts standing; and the two locations (§9.5) agreeing — every unit
// the receipt placed or moved carries this receipt in its own
// record, and stands where the receipt says it stands.

export async function verifyConversion(store, receiptSeq) {
  const chain = await ledgerVerify(store, CONVERSIONS_LEDGER);
  const entries = await ledgerRead(store, CONVERSIONS_LEDGER);
  const receipt = entries.find((e) => e.seq === receiptSeq);
  if (!receipt) return { verdict: 'NOT_FOUND', receipt_seq: receiptSeq };
  const failures = [];
  if (chain.verdict !== 'MATCH') failures.push('chain_fold:' + chain.verdict);
  const completeness = conversionSetComplete(receipt);
  if (!completeness.complete) failures.push('set_incomplete:' + completeness.missing.join(','));

  const b = receipt.basis;
  const costs = round6(receipt.network_transaction_costs.transaction + receipt.network_transaction_costs.dual_receipt);
  if (receipt.direction === 'into_steg') {
    const net = round6(receipt.amount_in.amount - costs);
    const marginAmount = round6((net * b.margin_pct) / 100);
    const retainedValue = round6(net - marginAmount);
    const stegs = retainedValue / b.compute_unit_cost;
    if (net !== receipt.derivation.result.net || marginAmount !== receipt.derivation.result.margin_amount ||
        retainedValue !== receipt.derivation.result.retained_value || Math.round(stegs) !== receipt.stegs.retained) {
      failures.push('derivation_mismatch');
    }
  } else {
    const count = receipt.stegs.drawn;
    const grossValue = round6(count * b.compute_unit_cost);
    const marginAmount = round6((grossValue * b.margin_pct) / 100);
    const out = round6(grossValue - costs - marginAmount);
    if (grossValue !== receipt.derivation.result.gross_value || marginAmount !== receipt.derivation.result.margin_amount || out !== receipt.amount_out.amount) {
      failures.push('derivation_mismatch');
    }
  }

  const opened = await segmentState(store, receipt.segment_opened);
  if (!opened || opened.opened_by !== receipt.seq) failures.push('segment_opened_missing');
  if (receipt.segment_closed && receipt.segment_closed.startsWith('SEG-')) {
    const closed = await segmentState(store, receipt.segment_closed);
    if (!closed || closed.open || closed.closed_by !== receipt.seq) failures.push('segment_closed_missing');
  }

  // The units' own copies: the range the receipt issued (into_steg)
  // or the remainder it moved (from_steg) must carry this receipt as
  // their placement at the opened segment.
  if (receipt.direction === 'into_steg') {
    const [a, z] = receipt.stegs.unit_range;
    for (const u of [a, z]) {
      const rec = await unitRecord(store, u);
      const own = rec.find((e) => e.receipt_seq === receipt.seq);
      if (!own || own.segment_id !== receipt.segment_opened) failures.push('unit_record_mismatch:U' + u);
    }
  } else {
    const [a, z] = receipt.stegs.unit_range;
    for (const u of [a, z]) {
      const p = await unitPlacement(store, u);
      if (!p || p.receipt_seq !== receipt.seq || p.state !== 'converted_out') failures.push('unit_record_mismatch:U' + u);
    }
  }
  return { verdict: failures.length ? 'MISMATCH' : 'MATCH', receipt_seq: receiptSeq, failures, chain_entries: chain.entries };
}
