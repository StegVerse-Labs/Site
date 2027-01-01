// custody.js — the custody act, DOOR__CONVERSION__07 step 2:
// a chain's staged run projected to the Ecosystem KV as one
// canonical document. The projection carries the chain id, the
// base head the run stands on, the staged records verbatim (as
// values), each record's hash recomputed, and the staged head
// the recompute arrives at. The verifier re-folds a projection
// from its base head and its records alone and proves the
// re-fold reproduces the staged head exactly — the same digest
// discipline the door applies to the published export
// (SHA-256(prev || canon(content)), canon.js), carried to the
// staged run.
//
// A projection is custody, not establishment: a staged pair is
// not an established pair, on any surface. The projection's
// bytes are its canonical form plus a single trailing newline;
// a reader who parses the document and re-folds it holds the
// same proof the filer held.

import { canon, entryDigest, utf8 } from "./canon.js";

export const CUSTODY_KIND = "STAGED_CUSTODY_PROJECTION";
export const CUSTODY_SCHEMA =
  "crossing-door/staged-custody-projection/v1";

// Re-fold a staged run from its base head: every record's prev
// must continue the run, and every record's stated hash must
// equal its recompute. Returns the per-record recomputed
// hashes and the head the fold arrives at; throws, naming the
// record, on any break.
export async function refoldStagedRun(baseHead, stagedRecords) {
  const recordHashes = [];
  let prev = baseHead;
  for (const rec of stagedRecords) {
    if (rec.prev !== prev) {
      throw new Error(
        "staged run breaks prev linkage at record " + rec.i
        + ": prev " + rec.prev + " does not continue " + prev);
    }
    const d = await entryDigest(rec.prev, rec.content);
    if (d !== rec.hash) {
      throw new Error(
        "staged record " + rec.i + " fails hash recompute: "
        + "stated " + rec.hash + ", recomputed " + d);
    }
    recordHashes.push(d);
    prev = rec.hash;
  }
  return { recordHashes, stagedHead: prev };
}

// Construct the custody projection of a staged run. The build
// re-folds as it constructs: a run that does not recompute
// constructs no projection.
export async function buildCustodyProjection(
  { chain, baseHead, stagedRecords }) {
  const { recordHashes, stagedHead } =
    await refoldStagedRun(baseHead, stagedRecords);
  return {
    kind: CUSTODY_KIND,
    schema: CUSTODY_SCHEMA,
    chain,
    base_head: baseHead,
    staged_count: stagedRecords.length,
    staged_records: stagedRecords,
    record_hashes: recordHashes,
    staged_head: stagedRecords.length ? stagedHead : null
  };
}

// Verify a custody projection as a reader of the KV holds it:
// re-fold from the carried base head and records alone, and
// compare every derived field the document carries. Returns
// { ok, stagedHead, records, failures } — failures names each
// field that does not reproduce.
export async function verifyCustodyProjection(projection) {
  const failures = [];
  if (projection.kind !== CUSTODY_KIND) {
    failures.push("kind is " + JSON.stringify(projection.kind)
      + ", not " + CUSTODY_KIND);
  }
  if (projection.schema !== CUSTODY_SCHEMA) {
    failures.push("schema is " + JSON.stringify(projection.schema)
      + ", not " + CUSTODY_SCHEMA);
  }
  const records = projection.staged_records;
  if (!Array.isArray(records)) {
    return { ok: false, stagedHead: null, records: 0,
             failures: failures.concat(["staged_records missing"]) };
  }
  if (projection.staged_count !== records.length) {
    failures.push("staged_count " + projection.staged_count
      + " != staged_records length " + records.length);
  }
  let folded = null;
  try {
    folded = await refoldStagedRun(projection.base_head, records);
  } catch (e) {
    failures.push("re-fold refuses: " + e.message);
  }
  if (folded) {
    const wantHead = records.length ? folded.stagedHead : null;
    if (projection.staged_head !== wantHead) {
      failures.push("staged_head " + projection.staged_head
        + " != re-folded " + wantHead);
    }
    const rh = projection.record_hashes || [];
    if (rh.length !== folded.recordHashes.length
        || rh.some((h, i) => h !== folded.recordHashes[i])) {
      failures.push("record_hashes do not reproduce the re-fold");
    }
  }
  return {
    ok: failures.length === 0,
    stagedHead: folded ? folded.stagedHead : null,
    records: records.length,
    failures
  };
}

// The filed form: the document's canonical bytes, one trailing
// newline — the bytes the KV readback's size/MD5 bind.
export function custodyBytes(projection) {
  return utf8(canon(projection) + "\n");
}
