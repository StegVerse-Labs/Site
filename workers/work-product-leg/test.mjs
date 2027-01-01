/*
 * test.mjs — parity and production checks for the work-product leg door.
 *
 * The parity set rehearses the proof-of-shape demo's 11 checks against
 * the production core (WebCrypto, store-backed ledgers, route handler):
 * submission; snippet bound; sealed segment; anchor payload staged;
 * KEY_NOT_RELEASED; ACTS_NOT_ACCOMPLISHED; act receipted; key released;
 * two byte-identical replays with the capability retained; tamper
 * refused FULL_SEGMENT_INTEGRITY; final verification MATCH with owner
 * compensation 2 x 0.25 = 0.5 Steg.
 *
 * The production set exercises what the demo did not have: NodeID
 * verification, duplicate refusal, the offer descriptor's rail honesty,
 * and Amendment 06 §6 replay-gating (divergence halts the segment; a
 * cure entry restores it — the halt is by derivation, not a switch).
 */
import { handleWorkProductLeg } from './src/index.js';
import { KVStore } from './src/store.js';
import { sha256Hex, b64, unb64, ledgerAppend, ledgerVerify, manifestDigestRecomputes } from './src/core.js';

class FakeKV {
  constructor() { this.m = new Map(); }
  async get(k, type) {
    const v = this.m.get(k);
    if (v === undefined) return null;
    if (type === 'json') return JSON.parse(v);
    if (type === 'arrayBuffer') return v;
    return v;
  }
  async put(k, v) { this.m.set(k, v); }
}

const kv = new FakeKV();
const store = new KVStore(kv);
const OWNER = '8374:owner-alice';
const REPLAYER = '8374:replayer-bob';
const env = {
  WP_KV: kv,
  NODEID_PROJECTION_JSON: JSON.stringify({
    derived_from: { chain: 'AC', head_seq: 370, head_hash: '66d14f9ea26311ea30cf21b0159ab463fed5c177c77a1a84c2bfbeb173c54d1b' },
    nodes: { [OWNER]: { status: 'REGISTERED', capabilities: ['submit'] } },
  }),
  AC_HEAD_JSON: JSON.stringify({ seq: 370, hash: '66d14f9ea26311ea30cf21b0159ab463fed5c177c77a1a84c2bfbeb173c54d1b' }),
  WP_RAILS: 'stripe,usdc',
};

const call = (method, path, body) =>
  handleWorkProductLeg(new Request('https://door.test/work-product' + path, {
    method, headers: { 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined,
  }), env).then((r) => r.json());

const results = [];
const check = (name, ok, detail = '') => { results.push({ name, ok, detail }); if (!ok) console.error('FAIL:', name, detail); };

// Scratch media: synthetic bytes stand in for the media file; the snippet
// is the submitting surface's derivation, as the production form takes it.
const media = new Uint8Array(45000).map((_, i) => (i * 7) % 251);
const snippet = media.slice(0, 15000);

const defaults = { acts_required: [{ kind: 'payment', amount_steg: 1.0 }], per_replay_compensation_steg: 0.25 };
const offer = { agreement_id: 'AGR-DEMO-001', price: { amount: 3, currency: 'USD' }, split: { owner_pct: 100, ecosystem_pct: 0, partner_pct: 0 } };

// -- parity 1–4: the one act, and everything the automation derives
const sub = await call('POST', '/submit', {
  owner_nodeid: OWNER, title: 'scratch-media.bin', media_b64: b64(media), snippet_b64: b64(snippet),
  snippet_seconds: 15, defaults, offer,
});
check('1 submission builds the manifest', !!sub.manifest && !!sub.manifest.manifest_digest, JSON.stringify(sub).slice(0, 200));
const manifest = sub.manifest;
check('2 snippet bound by hash', manifest.segments.snippet.sha256 === (await sha256Hex(snippet)));
const sealedStored = await store.getBytes('sealed:' + manifest.work.id);
check('3 full segment sealed and stored', !!sealedStored && manifest.segments.full.sealed_sha256 === (await sha256Hex(sealedStored)));
check('4 anchor payload staged against AC 370', !!sub.anchor_payload && sub.anchor_payload.seq === 371 && !!sub.anchor_payload.entry_hash_preview);

// -- parity 5–6: the two refusals, in order
const earlyReplay = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: b64(new Uint8Array(32)) });
check('5 replay before release refused KEY_NOT_RELEASED', earlyReplay.predicate === 'KEY_NOT_RELEASED', JSON.stringify(earlyReplay));
const earlyRelease = await call('POST', '/release', { work_id: manifest.work.id, replayer_nodeid: REPLAYER });
check('6 release before acts refused ACTS_NOT_ACCOMPLISHED', earlyRelease.predicate === 'ACTS_NOT_ACCOMPLISHED', JSON.stringify(earlyRelease));

// -- parity 7–8: the named act, receipted; the key released against it
const act = await call('POST', '/acts', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, act: { kind: 'payment', amount_steg: 1.0, rail: 'SCRATCH' } });
check('7 named act receipted', !!act.act_receipt, JSON.stringify(act));
const rel = await call('POST', '/release', { work_id: manifest.work.id, replayer_nodeid: REPLAYER });
check('8 key released against the acts', rel.released === true && !!rel.key_b64, JSON.stringify(rel).slice(0, 160));

// -- parity 9: two replays, byte-identical, capability retained
const r1 = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
const r2 = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('9 two replays byte-identical, capability retained',
  r1.replayed === true && r2.replayed === true && r1.media_b64 === r2.media_b64 && b64(media) === r1.media_b64);

// -- parity 10: tamper refused
const tampered = Uint8Array.from(sealedStored); tampered[10] ^= 0xff;
await store.putBytes('sealed:' + manifest.work.id, tampered);
const bad = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('10 tampered segment refused FULL_SEGMENT_INTEGRITY', bad.predicate === 'FULL_SEGMENT_INTEGRITY', JSON.stringify(bad));
await store.putBytes('sealed:' + manifest.work.id, sealedStored);

// -- parity 11: final verification
const proj = await call('GET', '/projection?owner=' + encodeURIComponent(OWNER));
const workRow = proj.works.find((w) => w.work_id === manifest.work.id);
const verifies = {
  manifest: await manifestDigestRecomputes(manifest),
  acts: await ledgerVerify(store, 'acts:' + manifest.work.id),
  releases: await ledgerVerify(store, 'releases:' + manifest.work.id),
  replays: await ledgerVerify(store, 'replays:' + manifest.work.id),
};
check('11 verification MATCH; owner compensation 2 x 0.25 = 0.5 Steg',
  verifies.manifest && verifies.acts.verdict === 'MATCH' && verifies.releases.verdict === 'MATCH' &&
  verifies.replays.verdict === 'MATCH' && workRow && workRow.sales_steg === 0.5 && workRow.legs_total.owner === 0.5,
  JSON.stringify({ verifies, workRow }));

// -- production checks (beyond the demo's 11)
const stranger = await call('POST', '/submit', {
  owner_nodeid: '8374:stranger', title: 'x.bin', media_b64: b64(new Uint8Array([1, 2, 3])), snippet_b64: b64(new Uint8Array([1])), defaults,
});
check('P1 unverified NodeID refused NODEID_NOT_VERIFIED', stranger.predicate === 'NODEID_NOT_VERIFIED', JSON.stringify(stranger));

const dup = await call('POST', '/submit', {
  owner_nodeid: OWNER, title: 'scratch-media.bin', media_b64: b64(media), snippet_b64: b64(snippet), snippet_seconds: 15, defaults, offer,
});
check('P2 duplicate submission refused DIGEST_ALREADY_ANCHORED', dup.predicate === 'DIGEST_ALREADY_ANCHORED', JSON.stringify(dup));

const off = await call('GET', '/offer?work=' + manifest.work.id);
check('P3 offer advertises only wired rails', Array.isArray(off.rails_available) && off.rails_available.join(',') === 'stripe,usdc' && !!off.price_in_force, JSON.stringify(off).slice(0, 200));

// §6: a sale whose recorded legs diverge from its split halts the segment
// by derivation; a cure entry for that sale restores it.
const badSale = await ledgerAppend(store, 'agreement:AGR-DEMO-001', {
  kind: 'sale', work_id: manifest.work.id, manifest_digest: manifest.manifest_digest,
  gross_steg: 0.25, split: { owner_pct: 100, ecosystem_pct: 0, partner_pct: 0 },
  legs: { owner: 0.2, ecosystem: 0.05, partner: 0 }, replay_receipt: 'crafted-divergence',
});
const halted = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('P4 divergence halts the segment (SEGMENT_HALTED)', halted.predicate === 'SEGMENT_HALTED', JSON.stringify(halted).slice(0, 200));
await ledgerAppend(store, 'agreement:AGR-DEMO-001', { kind: 'cure', sale_seq: badSale.seq, note: 'settlement brought accurate by appended act' });
const cured = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('P5 cure restores selling by the same derivation', cured.replayed === true, JSON.stringify(cured).slice(0, 160));

const passed = results.filter((r) => r.ok).length;
console.log(JSON.stringify({ checks: results.length, passed, failed: results.length - passed, results }, null, 2));
process.exit(passed === results.length ? 0 : 1);
