// fold.js — the published fold, read the way the door reads it:
// the export fetched whole, every entry's hash recomputed before
// the census is trusted (ChainState.refresh_base's discipline,
// carried into the form). The fold is a pure function of the
// published export; nothing here reads host state.
//
// The export form is the one the merged chain-exports Worker
// serves (DOOR__CONVERSION__05 step 5): the Worker route on
// 8374.stegverse.org, backed by the Site-published file the
// establishment loop lands. The Site file is the same bytes.

import { entryDigest } from "./canon.js";

export const EXPORT_URLS = [
  "https://8374.stegverse.org/chain/export.ndjson",
  "https://stegverse.org/chain8374/data/export.ndjson"
];

export async function fetchPublishedExport(urls = EXPORT_URLS) {
  let lastError = null;
  for (const url of urls) {
    try {
      const res = await fetch(url);
      if (!res.ok) {
        lastError = new Error("export answered HTTP " + res.status);
        continue;
      }
      const text = await res.text();
      const entries = text.split("\n")
        .filter(l => l.trim().length)
        .map(l => JSON.parse(l));
      return { url, entries };
    } catch (e) {
      lastError = e;
    }
  }
  throw lastError || new Error("published export unreadable");
}

// The sublane exports, at the addresses the door reads them
// (crossing_door.py's _chain_url over SITE_BASE): the Site's
// published chain8374 tree. A sublane's fold is built by the
// same discipline as the parent's — every entry's hash
// recomputed before the census is trusted (buildFold).
export function sublaneExportUrl(name) {
  return "https://stegverse.org/chain8374/sublanes/"
    + name + "/export.ndjson";
}

export async function fetchSublaneExport(name) {
  const url = sublaneExportUrl(name);
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error("sublane " + name + " export answered "
      + "HTTP " + res.status);
  }
  const text = await res.text();
  const entries = text.split("\n")
    .filter(l => l.trim().length)
    .map(l => JSON.parse(l));
  return { url, entries };
}

// Build the fold over the first `upto` entries (default: all).
// Every entry's digest recomputes from its stated prev, exactly
// as the door recomputes it; a mismatch throws, naming the entry.
export async function buildFold(entries, upto = null) {
  const recs = upto === null ? entries : entries.slice(0, upto);
  const nonces = new Set();
  const pairIds = new Set();
  const pairStartIds = new Set();
  let pairStarts = 0;
  let head = "GENESIS";
  for (const rec of recs) {
    const d = await entryDigest(rec.prev, rec.content);
    if (d !== rec.hash) {
      throw new Error(
        "published export fails hash recompute at entry " + rec.i);
    }
    head = rec.hash;
    const c = rec.content;
    if (c.pair_id) {
      pairIds.add(c.pair_id);
      if (c.index_in_pair === 0) {
        pairStarts += 1;
        pairStartIds.add(c.pair_id);
      }
    }
    const pay = c.payment;
    if (pay && pay.nonce) nonces.add(String(pay.nonce).toLowerCase());
  }
  // The published census counts distinct pair ids: PAIR-000123
  // stands twice on the parent chain (the disclosed fork the
  // door's next_pair_number comment names), so the pair-start
  // count reads one higher — the door's own census carries that
  // same +1 delta against the published figures. Both counts are
  // carried here; `pairs` is the published form.
  return {
    entries: recs.length,
    pairs: pairStartIds.size,
    pairStarts,
    head,
    nonces,
    pairIds,
    recs
  };
}

export function pairFirstContent(fold, pairId) {
  for (const rec of fold.recs) {
    const c = rec.content;
    if (c.pair_id === pairId && c.index_in_pair === 0) return c;
  }
  return null;
}

// The endpoint's _settled_record_for, over a fold: the settlement
// record standing for a pair, and the settlement pair's id.
export function settledRecordFor(fold, pairId) {
  for (const want of ["SETTLED", "SUBMITTED"]) {
    for (const rec of fold.recs) {
      const c = rec.content;
      if (c.pair_class === "SETTLEMENT" && c.index_in_pair === 0
          && c.settles_pair_id === pairId) {
        const s = c.settlement || {};
        if (s.status === want
            || (want === "SETTLED" && s.settlement_state === "SETTLED")) {
          return { settlement: s, settlementPairId: c.pair_id };
        }
      }
    }
  }
  for (const rec of fold.recs) {
    const c = rec.content;
    if (c.pair_id === pairId && c.index_in_pair === 0) {
      const s = c.settlement;
      if (s && typeof s === "object"
          && (s.status === "SETTLED" || s.settlement_state === "SETTLED")) {
        return { settlement: s, settlementPairId: null };
      }
    }
  }
  return { settlement: null, settlementPairId: null };
}

// A pair's settlement standing as the fold derives it: the pair's
// own settlement block until a settlement pair stands over it.
export function settlementStanding(fold, pairId) {
  const { settlement, settlementPairId } = settledRecordFor(fold, pairId);
  if (settlement) {
    return {
      state: settlement.status || settlement.settlement_state,
      via: settlementPairId,
      txHash: settlement.tx_hash || null,
      blockNumber: settlement.block_number || null
    };
  }
  const first = pairFirstContent(fold, pairId);
  const own = first && first.settlement;
  if (own && typeof own === "object") {
    return {
      state: own.settlement_state || own.status || null,
      via: null,
      txHash: own.tx_hash || null,
      blockNumber: own.block_number || null
    };
  }
  return { state: null, via: null, txHash: null, blockNumber: null };
}
