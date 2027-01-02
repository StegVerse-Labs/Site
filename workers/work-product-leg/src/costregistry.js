/*
 * costregistry.js — the unified cost basis (Amendment 06 §11b).
 *
 * Every Steg derivation reads its cost basis from one place: this
 * registry. The census found the basis existing only in pieces (the
 * payables ledger, merged SDK tier pricing, one measured lane specimen);
 * the registry is the single record those pieces are entered into, in
 * the pricing book's own form (PRICING__OF__RECORD__11): the paying
 * network's transaction costs, the dual receipt where the service
 * issues one, and the margin over the cost of one unit of compute.
 *
 * A component is set by an act appended to the registry fold; a set
 * supersedes the component's earlier value prospectively and never
 * edits it. A derivation names the registry head it derived against,
 * so "the cost of compute at the time that act is made" (§9.2) is a
 * replayable fact: the basis in force at a past head recomputes
 * identically forever, and history is never re-priced.
 *
 * Component kinds:
 *   compute_unit_cost        {currency, amount} — the cost of one unit
 *                            of compute, in a stated currency. The
 *                            book's form: the ecosystem token price is
 *                            the usage-weighted average of provider
 *                            market rates, ledgered whenever it moves;
 *                            a component_set act is that ledgering.
 *   network_transaction_cost {network, currency, amount} — the paying
 *                            network's transaction cost per conversion.
 *   dual_receipt_cost        {network, currency, amount} — the dual
 *                            receipt's cost on that network, where the
 *                            service issues one.
 *   margin_pct               {pct} — the margin over the basis, the
 *                            handling's earning (the book's margin).
 *
 * Staging form: the registry fold is a door ledger (core.js). Its
 * production carriage is an anchored record like every other act on
 * the leg; the seam is the same establishment loop as the door's
 * other ledgers, named in the README.
 */

import { ledgerAppend, ledgerRead } from './core.js';

export const REGISTRY_LEDGER = 'cost-components';
export const BASIS_DERIVATION = 'STEG-BASIS-01';

export async function setComponent(store, component) {
  // component: {component, network?, currency?, amount?, pct?, note?}
  if (!component || !component.component) throw new Error('COMPONENT_NOT_NAMED');
  const records = await ledgerRead(store, REGISTRY_LEDGER);
  const prior = records.filter(
    (r) => r.kind === 'component_set' && r.component === component.component && (r.network || null) === (component.network || null)
  );
  const e = await ledgerAppend(store, REGISTRY_LEDGER, {
    kind: 'component_set',
    component: component.component,
    network: component.network || null,
    currency: component.currency || null,
    amount: component.amount === undefined ? null : Number(component.amount),
    pct: component.pct === undefined ? null : Number(component.pct),
    note: component.note || null,
    supersedes: prior.length ? prior[prior.length - 1].seq : null,
  });
  return e;
}

// The component in force at a registry head: the latest set for that
// component (and network) at or before headSeq. Omitting headSeq reads
// the current head.
export async function componentInForce(store, component, network = null, headSeq = null) {
  const records = await ledgerRead(store, REGISTRY_LEDGER);
  const scoped = records.filter(
    (r) =>
      r.kind === 'component_set' &&
      r.component === component &&
      (r.network || null) === (network || null) &&
      (headSeq === null || r.seq <= headSeq)
  );
  return scoped.length ? scoped[scoped.length - 1] : null;
}

// Derive the contemporaneous basis for a conversion over `network`,
// in `currency`. dualReceiptIssued states whether the service issues
// a dual receipt on this act (§9.4: "the dual receipt where issued");
// when it does not, the basis records the component as not issued
// rather than omitting it, so the receipt's set stays complete as
// named. Returns {refused} instead of a basis when a required
// component is not in force — a conversion never derives against a
// partial basis.
export async function deriveBasis(store, { network, currency, dualReceiptIssued, headSeq = null }) {
  const records = await ledgerRead(store, REGISTRY_LEDGER);
  const head = headSeq !== null ? records.filter((r) => r.seq <= headSeq).pop() : records[records.length - 1];
  if (!head) return { refused: true, predicate: 'BASIS_NOT_DERIVABLE', missing: ['registry_empty'] };

  const unitCost = await componentInForce(store, 'compute_unit_cost', null, head.seq);
  const netCost = await componentInForce(store, 'network_transaction_cost', network, head.seq);
  const margin = await componentInForce(store, 'margin_pct', null, head.seq);
  const dualCost = dualReceiptIssued
    ? await componentInForce(store, 'dual_receipt_cost', network, head.seq)
    : null;

  const missing = [];
  if (!unitCost || unitCost.currency !== currency || !(unitCost.amount > 0)) missing.push('compute_unit_cost');
  if (!netCost || netCost.currency !== currency || netCost.amount === null) missing.push('network_transaction_cost');
  if (!margin || margin.pct === null) missing.push('margin_pct');
  if (dualReceiptIssued && (!dualCost || dualCost.currency !== currency || dualCost.amount === null)) {
    missing.push('dual_receipt_cost');
  }
  if (missing.length) return { refused: true, predicate: 'BASIS_NOT_DERIVABLE', missing };

  return {
    derivation: BASIS_DERIVATION,
    registry_head_seq: head.seq,
    registry_head_hash: head.hash,
    currency,
    network,
    compute_unit_cost: unitCost.amount,
    network_transaction_cost: netCost.amount,
    dual_receipt: dualReceiptIssued
      ? { issued: true, cost: dualCost.amount }
      : { issued: false, cost: 0 },
    margin_pct: margin.pct,
  };
}
