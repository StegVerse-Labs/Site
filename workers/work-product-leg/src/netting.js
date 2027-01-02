/*
 * netting.js — the netting mechanism at the currency boundary
 * (Amendment 06 §10, §11c).
 *
 * The December treasury mechanism stands as cited in §10: conversion
 * of USDC/USDT occurs only on dollar need; receipts otherwise stay
 * in kind; the portion of USD sales belongs to StegVerse and is paid
 * in dollars always, dollars never converting back to crypto; all
 * internal transactions are performed in Steg, and the conversion
 * rules reach only the outer boundary. What §10 adds, new, is the
 * netting: compensation volume in USDC/USDT and expected payables in
 * USD are netted against each other, so conversion happens on the
 * net flow or not at all, and conversion fees are capable of being
 * minimized to $0.
 *
 * The mechanism's inputs are receipted flows only — a flow without
 * its receipt reference is refused (FLOW_NOT_RECEIPTED), because a
 * netting over unreceipted flows would be an assertion, not a
 * derivation. In-kind flows are USDC/USDT; payables are USD; the two
 * sides net at par, which is the boundary's own terms (stablecoin
 * volume against dollar payables, §10).
 *
 * For an epoch the determination folds the flows and states:
 *   conversion_amount = min(in_kind_total, payables_total)
 *   stays_in_kind     = in_kind_total − conversion_amount
 *   pool_draw         = payables_total − conversion_amount
 * When the conversion amount is 0 there is no conversion act at all
 * — the determination records conversion_act: null with its reason
 * (NO_PAYABLES: receipts stay in kind untouched; NO_IN_KIND: the
 * payables draw the USD pool whole). The conversion act the
 * determination names, when there is one, is an intent in the leg's
 * standing form (a settlement intent against the boundary rails),
 * never a transfer performed by this module.
 *
 * One determination per epoch: a second determination for the same
 * epoch is refused (EPOCH_ALREADY_DETERMINED). A correction is a new
 * epoch, never an edit — the same segment rule as everywhere else on
 * the leg.
 *
 * The USD pool's floor and trigger band are not consulted here and
 * are not parameters of this module: under the December mechanism
 * the pool level is set by the expected volume, and expected volume
 * is itself a fold over receipted flow history — the folds this
 * module produces. The determination carries each epoch's totals so
 * that derivation has its inputs standing on the record.
 */

import { ledgerAppend, ledgerRead } from './core.js';

export const FLOWS_LEDGER = 'boundary-flows';
export const NETTING_LEDGER = 'netting';

const round6 = (n) => Math.round(n * 1e6) / 1e6;

export async function recordFlow(store, flow) {
  const { epoch, direction, currency, amount, ref } = flow || {};
  if (!epoch || !direction || !currency || !(amount > 0)) {
    return { refused: true, predicate: 'FLOW_MALFORMED' };
  }
  if (!ref) return { refused: true, predicate: 'FLOW_NOT_RECEIPTED' };
  if (direction === 'in_kind' && currency !== 'USDC' && currency !== 'USDT') {
    return { refused: true, predicate: 'FLOW_CURRENCY_OUT_OF_BOUNDARY', currency };
  }
  if (direction === 'payable' && currency !== 'USD') {
    return { refused: true, predicate: 'FLOW_CURRENCY_OUT_OF_BOUNDARY', currency };
  }
  if (direction !== 'in_kind' && direction !== 'payable') {
    return { refused: true, predicate: 'FLOW_MALFORMED', direction };
  }
  const e = await ledgerAppend(store, FLOWS_LEDGER, {
    kind: 'flow', epoch, direction, currency, amount: round6(amount), ref,
  });
  return { recorded: true, flow: e };
}

export async function nettingDetermination(store, epoch) {
  if (!epoch) return { refused: true, predicate: 'EPOCH_NOT_NAMED' };
  const prior = (await ledgerRead(store, NETTING_LEDGER)).filter((e) => e.kind === 'netting_determination' && e.epoch === epoch);
  if (prior.length) return { refused: true, predicate: 'EPOCH_ALREADY_DETERMINED', epoch, determination_seq: prior[prior.length - 1].seq };

  const flows = (await ledgerRead(store, FLOWS_LEDGER)).filter((f) => f.kind === 'flow' && f.epoch === epoch);
  const inKind = flows.filter((f) => f.direction === 'in_kind');
  const payables = flows.filter((f) => f.direction === 'payable');
  const inKindTotal = round6(inKind.reduce((s, f) => s + f.amount, 0));
  const payablesTotal = round6(payables.reduce((s, f) => s + f.amount, 0));

  const conversionAmount = Math.min(inKindTotal, payablesTotal);
  const staysInKind = round6(inKindTotal - conversionAmount);
  const poolDraw = round6(payablesTotal - conversionAmount);
  const conversionAct = conversionAmount > 0
    ? { amount: conversionAmount, from: 'USDC/USDT in kind', to: 'USD', purpose: 'net payables of epoch ' + epoch, form: 'settlement_intent' }
    : null;
  const reason = conversionAmount > 0 ? null : (payablesTotal === 0 ? 'NO_PAYABLES' : 'NO_IN_KIND');

  const e = await ledgerAppend(store, NETTING_LEDGER, {
    kind: 'netting_determination',
    epoch,
    flows_folded: flows.map((f) => f.ref),
    in_kind_total: inKindTotal,
    payables_total: payablesTotal,
    conversion_amount: conversionAmount,
    conversion_act: conversionAct,
    conversion_act_reason: reason,
    stays_in_kind: staysInKind,
    pool_draw: poolDraw,
  });
  return { determined: true, determination: e };
}
