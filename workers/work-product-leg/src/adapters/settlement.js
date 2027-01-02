/*
 * adapters/settlement.js — settlement intents on the ecosystem rails.
 *
 * The leg does not move money. When an act is a payment, the door records
 * a settlement INTENT in the 8374 crossing-intent form — the same shape
 * the endpoint takes at a crossing — and the act is accomplished when the
 * settlement evidence for that intent stands on the published record.
 * Live transfers are the rails' own acts, reached through the endpoint,
 * never performed by this module (Amendment 06 §3: the disposition issues
 * on settlement evidence from whichever rail the buyer chose — Stripe, or
 * the USDC/USDT rails — and the receipt binds the rail and its reference).
 *
 * An intent carries: the work and manifest it pays toward, the act it
 * satisfies, the amount and rail, the split legs computed by core.js
 * (whole-act cycle counts; dual-receipt and margin cost lines stand
 * outside the split), and the agreement it settles under. Its state is INTENT until
 * settlement evidence is presented to /acts, which is what makes the
 * corresponding act_accomplished entry.
 */

import { ledgerAppend, splitLegs, RAMP_UP_SPLIT } from '../core.js';

export async function createIntent(store, { workId, manifestDigest, actKind, amount, currency, rail, agreementId, split }) {
  const legs = currency === 'STEG' ? splitLegs(amount, split || RAMP_UP_SPLIT) : null;
  const entry = await ledgerAppend(store, 'settlement-intents', {
    kind: 'settlement_intent',
    work_id: workId,
    manifest_digest: manifestDigest,
    act: { kind: actKind, amount, currency, rail },
    agreement_id: agreementId || null,
    split: split || RAMP_UP_SPLIT,
    legs_acts: legs,
    state: 'INTENT',
  });
  return entry;
}

export async function intentBySeq(store, seq) {
  const entries = (await store.getJSON('ledger:settlement-intents')) || [];
  return entries.find((e) => e.seq === seq) || null;
}
