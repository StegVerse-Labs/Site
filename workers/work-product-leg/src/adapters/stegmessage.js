/*
 * adapters/stegmessage.js — StegMessage status tracking (Amendment 02).
 *
 * StegMessage tracks all submissions and their status: submitted,
 * anchored, listed, sold, served, settled — and carries key delivery on
 * release (Amendment 03: distribution is receipted and carried inside
 * StegMessage). The leg emits one event per state transition through this
 * adapter; the event is also appended to the door's own outbox ledger, so
 * the tracking record exists in the leg's fold whether or not the
 * transport is configured.
 *
 * SEAM (named, not hidden): StegMessage's send API contract was not
 * verified from published sources at build time. The HTTP transport below
 * is therefore CONFIGURATION, not a claimed wire: set env.STEGMESSAGE_URL
 * and env.STEGMESSAGE_TOKEN at assembly time once the published contract
 * is read, and this adapter posts the same event objects it already
 * writes to the outbox ledger. With no transport configured the adapter
 * is outbox-only and says so in every result. Nothing here fakes a send.
 */

import { ledgerAppend } from '../core.js';

export const TRACKED_STATES = ['submitted', 'anchored', 'listed', 'sold', 'served', 'settled'];

export async function emitStatus(store, env, event) {
  // event: {work_id, owner_nodeid, state, detail} — state in TRACKED_STATES
  // (key delivery rides as a 'served' event whose detail carries the
  // release receipt; the key itself travels the custody channel, not this
  // event log — see adapters/custody.js).
  const entry = await ledgerAppend(store, 'stegmessage-outbox', { kind: 'status_event', ...event });
  let transport = 'outbox-only';
  if (env && env.STEGMESSAGE_URL) {
    const res = await fetch(env.STEGMESSAGE_URL, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        ...(env.STEGMESSAGE_TOKEN ? { authorization: 'Bearer ' + env.STEGMESSAGE_TOKEN } : {}),
      },
      body: JSON.stringify({ ...event, outbox_seq: entry.seq, outbox_receipt: entry.hash }),
    });
    transport = res.ok ? 'sent' : 'transport-failed:' + res.status;
  }
  return { outbox_seq: entry.seq, outbox_receipt: entry.hash, transport };
}
