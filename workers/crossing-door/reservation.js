// reservation.js — the reservation carried as a staged record,
// DOOR__CONVERSION__07 step 2. The door today holds a
// reservation in memory: a pair id derived from the record, a
// token, and a 120-second wall-clock expiry, serialized by a
// process-wide lock and dying with the process. In the
// converted form the reservation is a staged record like any
// other — constructed against a published fold, chained onto
// the fold's head (or onto the staged run already standing on
// it), and carrying its pair id, the base it stands on, the
// reserved act's terms, and the reserving party. The custody
// act is its serialization: a second reservation against the
// same head reads the first in the staged run it must extend,
// and derives the next pair id from the run whole.
//
// No wall-clock field stands anywhere in the record, and none
// carries its expiry. A reservation's standing is a derivation
// from a fold alone:
//
//   ESTABLISHED — the reserved act stands in the established
//     run that advanced past the reservation's base: a pair
//     with the reserved id whose first member carries this
//     reservation's act-terms digest (the binding a presenting
//     act takes from the reservation it presents under).
//   STANDING — no established head supersedes the base: the
//     fold still stands at the reservation's base, so the run
//     that would carry or lapse the reservation has not moved.
//   LAPSED — an establishment advanced past the base without
//     the reserved act standing in the run it landed: the
//     reservation was never presented, and it lapses by that
//     standing, not by a clock. A fold that does not carry the
//     base at all derives LAPSED on the same ground, stated.

import { canon, entryDigest, sha256Hex, utf8 } from "./canon.js";

export const RESERVATION_KIND = "PAIR_ID_RESERVATION";
export const RESERVATION_FORM =
  "crossing-door/worker-form (DOOR__CONVERSION__07 step 2)";

// The door's pair-number derivation (next_pair_number): the
// highest pair number on the record, plus one — never a count
// of pair-starts (PAIR-000123 stands twice on the parent
// chain, so a count would skip a number).
export function pairNumberOf(pairId) {
  const m = /^PAIR-(\d+)$/.exec(String(pairId || ""));
  return m ? parseInt(m[1], 10) : 0;
}

export function nextPairId(recs) {
  let n = 0;
  for (const rec of recs) {
    const pid = rec && rec.content && rec.content.pair_id;
    if (pid) n = Math.max(n, pairNumberOf(pid));
  }
  return "PAIR-" + String(n + 1).padStart(6, "0");
}

// The reserved act's identity, beyond its pair number: the
// digest of its stated terms. A pair standing in the
// established run is the reserved act only when its first
// member carries this digest — a different act that took the
// number is not the act this reservation reserved.
export async function actTermsDigest(terms) {
  return sha256Hex(utf8(canon(terms)));
}

// Construct a reservation as a staged record against a
// published fold. `stagedRecords` are the records already
// staged on that fold (the run this reservation must extend);
// the pair id derives from the fold and the run together, the
// record chains onto the run's head, and its index continues
// the fold's census — the door's /present construction, one
// record wide.
export async function constructReservation(
  { chain, fold, stagedRecords = [], terms, reservingParty }) {
  const run = [...fold.recs, ...stagedRecords];
  const prev = stagedRecords.length
    ? stagedRecords[stagedRecords.length - 1].hash
    : fold.head;
  const content = {
    kind: RESERVATION_KIND,
    chain,
    pair_id: nextPairId(run),
    base_head: fold.head,
    base_entries: fold.entries,
    terms,
    act_terms_digest: await actTermsDigest(terms),
    reserving_party: reservingParty,
    form: RESERVATION_FORM
  };
  const rec = {
    i: fold.entries + stagedRecords.length + 1,
    prev,
    content
  };
  rec.hash = await entryDigest(prev, content);
  return rec;
}

// Derive a reservation record's standing from a fold alone.
// The fold's every hash stands recomputed by buildFold before
// this derivation is read. Returns the standing and the
// evidence it was derived from.
export function deriveStanding(reservationRecord, fold) {
  const res = reservationRecord.content;
  const baseIdx = fold.recs.findIndex(r => r.hash === res.base_head);
  if (baseIdx === -1) {
    return {
      standing: "LAPSED",
      pair_id: res.pair_id,
      base_head: res.base_head,
      fold_head: fold.head,
      fold_entries: fold.entries,
      ground: "the fold does not carry the reservation's base; "
        + "no standing derives from a fold the reservation "
        + "does not stand on"
    };
  }
  const advancing = fold.recs.slice(baseIdx + 1);
  for (const rec of advancing) {
    const c = rec.content;
    if (c.pair_id === res.pair_id && c.index_in_pair === 0
        && c.act_terms_digest === res.act_terms_digest) {
      return {
        standing: "ESTABLISHED",
        pair_id: res.pair_id,
        base_head: res.base_head,
        fold_head: fold.head,
        fold_entries: fold.entries,
        ground: "the reserved act stands in the established run "
          + "at entry " + rec.i + " (" + rec.hash + ")"
      };
    }
  }
  if (advancing.length === 0) {
    return {
      standing: "STANDING",
      pair_id: res.pair_id,
      base_head: res.base_head,
      fold_head: fold.head,
      fold_entries: fold.entries,
      ground: "the fold stands at the reservation's base; no "
        + "established head supersedes it"
    };
  }
  const advancedPairs = [...new Set(advancing
    .filter(r => r.content.pair_id && r.content.index_in_pair === 0)
    .map(r => r.content.pair_id))];
  return {
    standing: "LAPSED",
    pair_id: res.pair_id,
    base_head: res.base_head,
    fold_head: fold.head,
    fold_entries: fold.entries,
    ground: "establishments advanced the fold " + advancing.length
      + " entries past the base (pairs " + advancedPairs.join(", ")
      + ") and the reserved act does not stand in that run"
  };
}
