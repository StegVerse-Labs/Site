// rehearse-step2.js — the rehearsal harness for build step 2
// (DOOR__CONVERSION__07): the custody act and the reservation
// carried as a staged record. Proves, against live state:
//
//   1. Custody. Sublane 99's staged run, read fresh from the
//      door (GET /staged, a read), is projected by custody.js;
//      the projection's re-fold must reproduce the staged head
//      exactly. The projection bytes are written to the file
//      the KV filing carries.
//   2. Reservation. A reservation record constructed against
//      the current published parent fold derives STANDING from
//      that fold; a second reservation against the same head
//      reads the first in the staged run and derives the next
//      pair id; and a reservation constructed on the 729-pair
//      base (terminal d72d9942...) derives LAPSED at the
//      current fold, because establishments seq 12 and 13
//      advanced the fold past its base without the reserved
//      act standing in the run they landed.
//
// Exit code 0 only if every check passes. Nothing is deployed;
// the door is read, never written; the only other network act
// is reading the published export.

import { writeFileSync } from "node:fs";
import {
  buildCustodyProjection, verifyCustodyProjection, custodyBytes
} from "./custody.js";
import {
  constructReservation, deriveStanding
} from "./reservation.js";
import { fetchPublishedExport, buildFold } from "./fold.js";

const DOOR_STAGED_99 = "http://127.0.0.1:8842/staged?chain=99";
const PROJECTION_PATH =
  "/home/hatch/workspace/crossing-door/worker-form/"
  + "CHAIN__99__STAGED__CUSTODY__PROJECTION__01.json";
const EXPECT = {
  staged99Head:
    "f4ce74093839251fad06da0473d127da63a0c7f48468b52c7f1e9c3b97d2d5ab",
  fold729Head:
    "d72d9942dfc09a4451eae0696a40ca61abe8bf8f04946768ed38b119eec6f13b",
  foldNow: {
    entries: 1732, pairs: 731,
    head: "0b8309c3bea4b0e2e3d275325f1f2b9317a0472808256291c675b9d5f939b1dc"
  }
};
const PARTY = "Muse lane (coordinator seat), "
  + "DOOR__CONVERSION__07 step 2 rehearsal";

const checks = [];
function check(name, ok, evidence) {
  checks.push({ name, ok, evidence });
  console.log((ok ? "PASS" : "FAIL") + "  " + name + "  — " + evidence);
}

async function main() {
  // --- custody: sublane 99's live staged run ------------------
  const res = await fetch(DOOR_STAGED_99);
  if (!res.ok) throw new Error("door /staged answered HTTP " + res.status);
  const stagedBody = await res.json();
  const staged = stagedBody.staged;
  console.log("door /staged?chain=99 read fresh: " + staged.length
    + " staged records on base " + stagedBody.base_head);

  const projection = await buildCustodyProjection({
    chain: "99", baseHead: stagedBody.base_head, stagedRecords: staged
  });
  const verdict = await verifyCustodyProjection(projection);
  check("custody projection re-folds to the staged head",
    verdict.ok && verdict.stagedHead === EXPECT.staged99Head
      && projection.staged_head === EXPECT.staged99Head,
    "re-folded head " + verdict.stagedHead
      + " over " + verdict.records + " records on base "
      + projection.base_head
      + (verdict.failures.length
        ? "; failures: " + verdict.failures.join("; ") : ""));

  const bytes = custodyBytes(projection);
  writeFileSync(PROJECTION_PATH, bytes);
  console.log("projection written: " + PROJECTION_PATH
    + " (" + bytes.length + " bytes)");

  // --- the published parent folds ------------------------------
  const { url, entries } = await fetchPublishedExport();
  console.log("published export read from " + url
    + " (" + entries.length + " entries)");
  const foldNow = await buildFold(entries);
  check("current published fold census",
    foldNow.entries === EXPECT.foldNow.entries
      && foldNow.pairs === EXPECT.foldNow.pairs
      && foldNow.head === EXPECT.foldNow.head,
    "entries " + foldNow.entries + ", pairs " + foldNow.pairs
      + ", head " + foldNow.head);
  const fold729 = await buildFold(entries, 1728);
  check("729-pair fold census",
    fold729.entries === 1728 && fold729.head === EXPECT.fold729Head,
    "entries " + fold729.entries + ", head " + fold729.head);

  // --- reservation on the current fold: STANDING ---------------
  const r1 = await constructReservation({
    chain: "parent", fold: foldNow,
    terms: {
      pair_class: "EVALUATION",
      purpose: "DOOR__CONVERSION__07 step 2 rehearsal specimen; "
        + "no presentation will be made under this reservation"
    },
    reservingParty: PARTY
  });
  const s1 = deriveStanding(r1, foldNow);
  check("reservation on the current fold derives the next pair id",
    r1.content.pair_id === "PAIR-000732" && r1.prev === foldNow.head
      && r1.i === foldNow.entries + 1,
    "pair " + r1.content.pair_id + " at index " + r1.i
      + ", record hash " + r1.hash);
  check("reservation on the current fold stands STANDING",
    s1.standing === "STANDING",
    s1.standing + " — " + s1.ground);

  // --- a second reservation reads the first --------------------
  const r2 = await constructReservation({
    chain: "parent", fold: foldNow, stagedRecords: [r1],
    terms: {
      pair_class: "EVALUATION",
      purpose: "DOOR__CONVERSION__07 step 2 rehearsal specimen; "
        + "the second reservation against the same head"
    },
    reservingParty: PARTY
  });
  check("second reservation reads the first and derives the next id",
    r2.content.pair_id === "PAIR-000733" && r2.prev === r1.hash
      && r2.content.base_head === foldNow.head,
    "pair " + r2.content.pair_id + " chained on the first "
      + "reservation's record (" + r2.prev + ")");

  // --- reservation on the 729-pair base: LAPSED -----------------
  const r729 = await constructReservation({
    chain: "parent", fold: fold729,
    terms: {
      pair_class: "EVALUATION",
      purpose: "DOOR__CONVERSION__07 step 2 rehearsal specimen "
        + "constructed on the 729-pair base to prove the lapse "
        + "derivation; never presented"
    },
    reservingParty: PARTY
  });
  const s729 = deriveStanding(r729, foldNow);
  check("reservation on the 729-pair base derives its pair id",
    r729.content.pair_id === "PAIR-000730"
      && r729.content.base_head === EXPECT.fold729Head,
    "pair " + r729.content.pair_id + " on base "
      + r729.content.base_head);
  check("reservation on the 729-pair base stands LAPSED at the current fold",
    s729.standing === "LAPSED",
    s729.standing + " — " + s729.ground);

  const failed = checks.filter(c => !c.ok);
  console.log("\nrehearsal verdict: " + (failed.length === 0
    ? "ALL " + checks.length + " CHECKS PASS"
    : failed.length + " OF " + checks.length + " CHECKS FAILED"));
  process.exit(failed.length === 0 ? 0 : 1);
}

main().catch(e => {
  console.error("rehearsal errored: " + (e && e.stack || e));
  process.exit(2);
});
