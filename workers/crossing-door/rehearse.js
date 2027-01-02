// rehearse.js — the rehearsal harness for build step 1
// (DOOR__CONVERSION__07). Node runner; loads the Worker-form
// modules, fetches the published export in the form the merged
// chain-exports Worker serves it, and proves the EVALUATION form
// against the published record at two fold points:
//
//   1. The PAIR-000730 presentation, re-run at the fold where the
//      published chain stood at 729 pairs (terminal d72d9942...):
//      the form must verify the payment and construct the same
//      pair the record carries — entries binding 22bbf27b... as
//      the terminal, disposition ALLOW, settlement PENDING.
//      The presentation is sourced from the published export
//      itself (entries 1729/1730 carry it in full: payment
//      evidence, signature, window, and the pair's own act-time
//      ts, which the window verdict reads as its clock input).
//   2. The current published fold (731 pairs, terminal
//      0b8309c3...): the form's fold must show PAIR-000730
//      SETTLED via PAIR-000731.
//
// Exit code 0 only if every check passes. Nothing is deployed;
// no live service is touched; the only network act is reading
// the published export.

import {
  fetchPublishedExport, buildFold, settlementStanding
} from "./fold.js";
import { evaluateCrossing, Refuse } from "./evaluate.js";

const EXPECT = {
  fold729: {
    entries: 1728, pairs: 729,
    head: "d72d9942dfc09a4451eae0696a40ca61abe8bf8f04946768ed38b119eec6f13b"
  },
  pair730: {
    entry1729: "7e417f803445d19a8d61ea61309051d539cd45eadf7c0778c83c40882466957d",
    entry1730: "22bbf27ba3d673863d871f7f1d63880b0f09465784cffb7eaebb299d16e42934",
    disposition: "ALLOW",
    settlement_state: "PENDING"
  },
  foldNow: {
    entries: 1732, pairs: 731,
    head: "0b8309c3bea4b0e2e3d275325f1f2b9317a0472808256291c675b9d5f939b1dc"
  },
  settled730: {
    state: "SETTLED",
    via: "PAIR-000731",
    txHash: "0x9f818aaa7e064a6306108ab15bd7d54be477d2b4fa881fa7f62c0ffabb01fdd5",
    blockNumber: 75137172
  }
};

const checks = [];
function check(name, ok, evidence) {
  checks.push({ name, ok, evidence });
  console.log((ok ? "PASS" : "FAIL") + "  " + name + "  — " + evidence);
}

async function main() {
  const { url, entries } = await fetchPublishedExport();
  console.log("published export read from " + url
    + " (" + entries.length + " entries)");

  // --- fold at 729 pairs --------------------------------------
  const fold729 = await buildFold(entries, EXPECT.fold729.entries);
  check("fold@729 census",
    fold729.entries === EXPECT.fold729.entries
      && fold729.pairs === EXPECT.fold729.pairs
      && fold729.head === EXPECT.fold729.head,
    "entries " + fold729.entries + ", pairs " + fold729.pairs
      + ", head " + fold729.head);

  // --- re-run the PAIR-000730 presentation --------------------
  const a = entries[1728].content;             // entry 1729
  const bFull = entries[1729].content;         // entry 1730
  const b = { ...bFull };
  delete b.pair_anchor;                        // as presented
  const actTimeSeconds = Math.floor(Date.parse(a.ts) / 1000);
  console.log("act-time clock input: the pair's own recorded ts "
    + a.ts + " (" + actTimeSeconds + ")");

  let result = null;
  try {
    result = await evaluateCrossing({
      fold: fold729, aContent: a, bContent: b, actTimeSeconds
    });
  } catch (e) {
    if (e instanceof Refuse) {
      check("PAIR-000730 presentation verifies", false,
        "refused: " + JSON.stringify(e.body));
    } else throw e;
  }
  if (result) {
    check("PAIR-000730 presentation verifies", true,
      "payment digest recomputed, signature recovered to "
      + result.verification.payment.recovered
      + ", value consistent, window covers the act time, "
      + "nonce unspent at the fold");
    check("constructed entry 1729 binds the published hash",
      result.records[0].hash === EXPECT.pair730.entry1729,
      "constructed " + result.records[0].hash
        + " vs published " + EXPECT.pair730.entry1729);
    check("constructed entry 1730 binds the published terminal",
      result.records[1].hash === EXPECT.pair730.entry1730
        && result.staged_head === EXPECT.pair730.entry1730,
      "constructed " + result.records[1].hash
        + " vs published " + EXPECT.pair730.entry1730);
    check("disposition and settlement standing as constructed",
      result.disposition === EXPECT.pair730.disposition
        && result.settlement_state === EXPECT.pair730.settlement_state,
      "disposition " + result.disposition
        + ", settlement " + result.settlement_state);
  }

  // --- the current published fold ------------------------------
  const foldNow = await buildFold(entries);
  check("fold@731 census",
    foldNow.entries === EXPECT.foldNow.entries
      && foldNow.pairs === EXPECT.foldNow.pairs
      && foldNow.head === EXPECT.foldNow.head,
    "entries " + foldNow.entries + ", pairs " + foldNow.pairs
      + ", head " + foldNow.head);
  const standing = settlementStanding(foldNow, "PAIR-000730");
  check("PAIR-000730 stands SETTLED via PAIR-000731",
    standing.state === EXPECT.settled730.state
      && standing.via === EXPECT.settled730.via
      && standing.txHash === EXPECT.settled730.txHash
      && standing.blockNumber === EXPECT.settled730.blockNumber,
    JSON.stringify(standing));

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
