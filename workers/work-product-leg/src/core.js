/*
 * core.js — the governed core of the work-product anchor leg, production form.
 *
 * DOOR__CONVERSION__10 as amended 01–06. Pure logic over WebCrypto; no I/O
 * except through the store interface (store.js). Every function here is
 * exercised by ../test.mjs against the in-memory store, at the same checks
 * the proof-of-shape demo passed (11/11) against its Node form.
 *
 * The owner's whole part is one act: submit the media file. The automation
 * derives everything else. The replayer's whole part is the owner's named
 * acts; on their receipted accomplishment the key releases, and every
 * replay is receipted with its per-replay compensation to the owner.
 * Ownership never moves; the replayer retains a capability (Amendment 04).
 */

export const MANIFEST_SCHEMA = 'stegverse.work-product-manifest/v2';
// v2 adds the Amendment 06 sections (offer, pricing, split agreement) to the
// demo's v1 manifest. The digest rule is unchanged: SHA-256 over the
// canonical form of the manifest without its digest field.

const enc = new TextEncoder();
const dec = new TextDecoder();

export function canon(o) {
  if (o === null || typeof o !== 'object') return JSON.stringify(o);
  if (Array.isArray(o)) return '[' + o.map(canon).join(',') + ']';
  return '{' + Object.keys(o).sort().map((k) => JSON.stringify(k) + ':' + canon(o[k])).join(',') + '}';
}

export async function sha256Hex(data) {
  const buf = typeof data === 'string' ? enc.encode(data) : data;
  const h = await crypto.subtle.digest('SHA-256', buf);
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export const digestOf = async (o) => sha256Hex(canon(o));
export const foldHash = async (prev, entryMinusHash) => sha256Hex(prev + '\n' + canon(entryMinusHash));

export function b64(bytes) {
  let out = '';
  const CHUNK = 0x8000;
  for (let i = 0; i < bytes.length; i += CHUNK) {
    out += String.fromCharCode(...bytes.subarray(i, i + CHUNK));
  }
  return btoa(out);
}
export const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

// ---------------------------------------------------------------- ledgers
// A ledger is a fold-hash chain held in the store under one key. Entries are
// {seq, prev, ...fields, hash}; verification recomputes the whole fold.
// These staging ledgers are the door's working state; the published chains
// are reached through the establishment loop (DOOR__CONVERSION__06), which
// is an assembly seam named in the README, not re-implemented here.

export async function ledgerAppend(store, name, fields) {
  const entries = (await store.getJSON('ledger:' + name)) || [];
  const prev = entries.length ? entries[entries.length - 1].hash : 'GENESIS';
  const e = { seq: entries.length + 1, prev, ...fields };
  e.hash = await foldHash(prev, e);
  entries.push(e);
  await store.putJSON('ledger:' + name, entries);
  return e;
}

export async function ledgerRead(store, name) {
  return (await store.getJSON('ledger:' + name)) || [];
}

export async function ledgerVerify(store, name) {
  const entries = await ledgerRead(store, name);
  let prev = 'GENESIS';
  for (const e of entries) {
    const { hash, ...rest } = e;
    if (e.prev !== prev || (await foldHash(prev, rest)) !== hash) {
      return { verdict: 'MISMATCH', entries: entries.length, at: e.seq };
    }
    prev = hash;
  }
  return { verdict: 'MATCH', entries: entries.length, terminal: prev };
}

// ---------------------------------------------------------------- sealing
// AES-256-GCM over WebCrypto. The key is generated per work, exported raw,
// and handed to the custody adapter; it never appears in the manifest.

export async function sealSegment(plaintextBytes) {
  const key = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const sealed = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, plaintextBytes));
  const rawKey = new Uint8Array(await crypto.subtle.exportKey('raw', key));
  return { sealed, iv, rawKey };
}

export async function openSegment(sealedBytes, iv, rawKey) {
  const key = await crypto.subtle.importKey('raw', rawKey, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
  const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, key, sealedBytes);
  return new Uint8Array(plain);
}

// ---------------------------------------------------------------- manifest

export async function buildManifest({ workId, title, mediaBytes, snippetBytes, snippetSeconds, ownerNodeid, attribution, rights, offer }) {
  // Steg figures are counts of acts (seq 226 determination): a compensation
  // term stated in fractional Stegs is refused here, never rounded.
  const compActs = rights.per_replay_compensation_acts;
  if (compActs !== undefined && (!Number.isInteger(compActs) || compActs < 0)) {
    throw new Error('STEG_NOT_INTEGRAL');
  }
  const plainSha = await sha256Hex(mediaBytes);
  const manifest = {
    schema: MANIFEST_SCHEMA,
    work: { id: workId, title, media_sha256: plainSha, media_size: mediaBytes.length },
    owner: { nodeid: ownerNodeid, attribution: attribution || ownerNodeid },
    segments: {
      snippet: { role: 'intro', free_replay: true, size: snippetBytes.length, sha256: await sha256Hex(snippetBytes), seconds: snippetSeconds },
      full: { role: 'full-segment', sealed: true, cipher: 'aes-256-gcm', plaintext_sha256: plainSha },
    },
    rights: {
      acts_required: rights.acts_required,
      per_replay_compensation_acts: rights.per_replay_compensation_acts,
      proceeds_nodeid: ownerNodeid,
      terms: 'Replay capability only; ownership does not transfer. The capability is retained once the named acts stand accomplished.',
    },
    // Amendment 06: the standing offer, the price record reference, and the
    // split agreement this work sells under. Prices derive from the owner's
    // NodeID price record (§4); the split agreement is the fork anchor (§5).
    offer: offer || null,
  };
  return manifest;
}

export async function finalizeManifest(manifest, sealedInfo) {
  manifest.segments.full.iv_b64 = b64(sealedInfo.iv);
  manifest.segments.full.sealed_size = sealedInfo.sealed.length;
  manifest.segments.full.sealed_sha256 = await sha256Hex(sealedInfo.sealed);
  manifest.manifest_digest = await digestOf(manifest);
  return manifest;
}

export async function manifestDigestRecomputes(manifest) {
  const { manifest_digest, ...rest } = manifest;
  return (await digestOf(rest)) === manifest_digest;
}

// ---------------------------------------------------------------- acts

export function actsSatisfied(actsEntries, manifest, replayerNodeid) {
  const acts = actsEntries.filter(
    (a) => a.kind === 'act_accomplished' && a.replayer_nodeid === replayerNodeid && a.manifest_digest === manifest.manifest_digest
  );
  return manifest.rights.acts_required.every((req) =>
    acts.some((a) => a.act.kind === req.kind && Number(a.act.amount_acts) >= Number(req.amount_acts))
  );
}

// ---------------------------------------------------------------- splits
// Splits allocate whole acts (seq 226 determination: a Steg is a count of
// acts; there is no fractional Steg, and a percentage of a count is where
// fractions crept in — percentages are out entirely). A split states whole
// acts per cycle — {owner_acts, ecosystem_acts, partner_acts} — and the
// gross count is allocated act by act in cycle order: act i takes the
// party whose block of the cycle covers position (i mod cycle length).
// Allocation is per act, never a division, so the legs are integers
// summing exactly to the gross for every gross; no remainder rule exists
// because no remainder can arise. The ecosystem leg is 0 during ramp-up;
// the anchoring and payment-rail dual receipts plus margin stand OUTSIDE
// the split as cost lines (§5.2), never as a share of the count.

export function splitLegs(grossActs, split) {
  if (!Number.isInteger(grossActs) || grossActs < 0) throw new Error('STEG_NOT_INTEGRAL');
  const blocks = [
    ['owner', split.owner_acts || 0],
    ['ecosystem', split.ecosystem_acts || 0],
    ['partner', split.partner_acts || 0],
  ];
  for (const [, n] of blocks) {
    if (!Number.isInteger(n) || n < 0) throw new Error('STEG_NOT_INTEGRAL');
  }
  const cycle = blocks.reduce((sum, [, n]) => sum + n, 0);
  if (cycle <= 0) throw new Error('SPLIT_EMPTY_CYCLE');
  const legs = { owner: 0, ecosystem: 0, partner: 0 };
  for (let i = 0; i < grossActs; i++) {
    let pos = i % cycle;
    for (const [party, n] of blocks) {
      if (pos < n) { legs[party]++; break; }
      pos -= n;
    }
  }
  return legs;
}

export const RAMP_UP_SPLIT = { owner_acts: 1, ecosystem_acts: 0, partner_acts: 0 };

// ------------------------------------------------------- replay-gating (§6)
// The halt is by derivation, never a stored switch: reconcile folds the
// agreement's sale entries, recomputes each sale's legs against the split
// anchored for that sale, and the segment is halted exactly while any
// sale's recorded legs disagree with the recomputation and no later cure
// entry has brought that sale accurate.

export async function reconcileAgreement(store, agreementId) {
  const entries = await ledgerRead(store, 'agreement:' + agreementId);
  const sales = entries.filter((e) => e.kind === 'sale');
  const cures = new Set(entries.filter((e) => e.kind === 'cure').map((e) => e.sale_seq));
  const divergences = [];
  for (const s of sales) {
    const expected = splitLegs(s.gross_acts, s.split);
    const accurate =
      expected.owner === s.legs.owner &&
      expected.ecosystem === s.legs.ecosystem &&
      expected.partner === s.legs.partner;
    if (!accurate && !cures.has(s.seq)) divergences.push({ sale_seq: s.seq, expected, recorded: s.legs });
  }
  return { agreement: agreementId, sales: sales.length, divergences, halted: divergences.length > 0 };
}

// ---------------------------------------------------------------- pricing
// §4: every pricing mechanism derives from the owner's NodeID price record.
// A price record is an anchored act on the owner's side; the door reads the
// latest record for an item and quotes it. History is never re-priced: a
// sale binds the price in force at its act.

export async function priceInForce(store, ownerNodeid, itemId) {
  const records = await ledgerRead(store, 'prices:' + ownerNodeid);
  const forItem = records.filter((r) => r.kind === 'price_set' && r.item_id === itemId);
  return forItem.length ? forItem[forItem.length - 1] : null;
}

export async function setPrice(store, ownerNodeid, itemId, price) {
  // price: {amount, currency} — currency is a boundary currency (USD, USDC,
  // USDT) or STEG. A price submit is unilateral and prospective (§4.1, §5).
  return ledgerAppend(store, 'prices:' + ownerNodeid, { kind: 'price_set', item_id: itemId, price });
}
