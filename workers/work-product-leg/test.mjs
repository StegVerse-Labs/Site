/*
 * test.mjs — parity and production checks for the work-product leg door.
 *
 * The parity set rehearses the proof-of-shape demo's 11 checks against
 * the production core (WebCrypto, store-backed ledgers, route handler):
 * submission; snippet bound; sealed segment; anchor payload staged;
 * KEY_NOT_RELEASED; ACTS_NOT_ACCOMPLISHED; act receipted; key released;
 * two byte-identical replays with the capability retained; tamper
 * refused FULL_SEGMENT_INTEGRITY; final verification MATCH with owner
 * compensation 2 x 1 = 2 acts (Steg figures are act counts throughout;
 * fractional Stegs do not exist — seq 226 determination).
 *
 * The production set exercises what the demo did not have: NodeID
 * verification, duplicate refusal, the offer descriptor's rail honesty,
 * and Amendment 06 §6 replay-gating (divergence halts the segment; a
 * cure entry restores it — the halt is by derivation, not a switch).
 *
 * The §11 set (C1–C21) exercises the cost component registry, the
 * universal conversion receipt (§9.4 set, two locations, segment
 * close/open, contemporaneous basis), and the netting mechanism.
 */
import { handleWorkProductLeg } from './src/index.js';
import { KVStore } from './src/store.js';
import { sha256Hex, b64, unb64, ledgerAppend, ledgerRead, ledgerVerify, manifestDigestRecomputes } from './src/core.js';
import { verifyConversion, conversionSetComplete } from './src/conversion.js';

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

const defaults = { acts_required: [{ kind: 'payment', amount_acts: 1 }], per_replay_compensation_acts: 1 };
const offer = { agreement_id: 'AGR-DEMO-001', price: { amount: 3, currency: 'USD' }, split: { owner_acts: 1, ecosystem_acts: 0, partner_acts: 0 } };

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
const act = await call('POST', '/acts', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, act: { kind: 'payment', amount_acts: 1, rail: 'SCRATCH' } });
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
check('11 verification MATCH; owner compensation 2 x 1 = 2 acts',
  verifies.manifest && verifies.acts.verdict === 'MATCH' && verifies.releases.verdict === 'MATCH' &&
  verifies.replays.verdict === 'MATCH' && workRow && workRow.sales_acts === 2 && workRow.legs_total.owner === 2,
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
  gross_acts: 1, split: { owner_acts: 1, ecosystem_acts: 0, partner_acts: 0 },
  legs: { owner: 0, ecosystem: 1, partner: 0 }, replay_receipt: 'crafted-divergence',
});
const halted = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('P4 divergence halts the segment (SEGMENT_HALTED)', halted.predicate === 'SEGMENT_HALTED', JSON.stringify(halted).slice(0, 200));
await ledgerAppend(store, 'agreement:AGR-DEMO-001', { kind: 'cure', sale_seq: badSale.seq, note: 'settlement brought accurate by appended act' });
const cured = await call('POST', '/replay', { work_id: manifest.work.id, replayer_nodeid: REPLAYER, key_b64: rel.key_b64 });
check('P5 cure restores selling by the same derivation', cured.replayed === true, JSON.stringify(cured).slice(0, 160));

// -- §11b: the cost component registry, and the basis it derives
await call('POST', '/cost-components', { component: 'compute_unit_cost', currency: 'USD', amount: 0.02 });
await call('POST', '/cost-components', { component: 'network_transaction_cost', network: 'stripe', currency: 'USD', amount: 0.60 });
await call('POST', '/cost-components', { component: 'dual_receipt_cost', network: 'stripe', currency: 'USD', amount: 0.40 });
await call('POST', '/cost-components', { component: 'network_transaction_cost', network: 'base-usdc', currency: 'USD', amount: 0.10 });
await call('POST', '/cost-components', { component: 'dual_receipt_cost', network: 'base-usdc', currency: 'USD', amount: 0.05 });
await call('POST', '/cost-components', { component: 'margin_pct', pct: 10 });
const basisNow = await call('GET', '/basis?network=stripe&currency=USD&dual=1');
check('C1 basis derives whole from the registry', basisNow.compute_unit_cost === 0.02 && basisNow.network_transaction_cost === 0.60 &&
  basisNow.dual_receipt.cost === 0.40 && basisNow.margin_pct === 10 && !!basisNow.registry_head_hash, JSON.stringify(basisNow).slice(0, 200));
const noBasis = await call('GET', '/basis?network=unknown-net&currency=USD&dual=1');
check('C2 unknown network refuses BASIS_NOT_DERIVABLE', noBasis.predicate === 'BASIS_NOT_DERIVABLE', JSON.stringify(noBasis).slice(0, 160));

// -- §11a: conversions. Into Steg over stripe at the 0.02 basis:
// costs 0.60 + 0.40 = 1.00; net 99; margin 9.90; retained 89.10 -> 4455 Stegs.
const conv1 = await call('POST', '/convert', {
  holder_nodeid: OWNER, direction: 'into_steg', network: 'stripe', currency: 'USD',
  dual_receipt_issued: true, dual_receipt_ref: 'DR-TEST-1', amount_in: 100, source_segment: 'RAIL:stripe:pi_test_1',
});
check('C3 into_steg retains 4455 Stegs, segments named', conv1.converted === true && conv1.receipt.stegs.retained === 4455 &&
  conv1.receipt.stegs.unit_range.join(',') === '1,4455' && conv1.receipt.segment_opened === 'SEG-1' &&
  conv1.receipt.segment_closed === 'RAIL:stripe:pi_test_1', JSON.stringify(conv1).slice(0, 240));
check('C4 the receipt carries the §9.4 set complete as named', conversionSetComplete(conv1.receipt).complete === true &&
  conv1.receipt.derivation.rule === 'STEG-CONVERSION-01' && !!conv1.receipt.basis.registry_head_hash,
  JSON.stringify(conversionSetComplete(conv1.receipt)));
const incomplete = await call('POST', '/convert', { holder_nodeid: OWNER, direction: 'into_steg', currency: 'USD', amount_in: 50, source_segment: 'RAIL:stripe:pi_x' });
check('C5 a conversion missing its network refuses CONVERSION_RECORD_INCOMPLETE', incomplete.predicate === 'CONVERSION_RECORD_INCOMPLETE', JSON.stringify(incomplete).slice(0, 160));

// The basis moves; history is never re-priced. At 0.04: 101 in, costs
// 1.00, net 100, margin 10, retained 90 -> 2250 Stegs.
await call('POST', '/cost-components', { component: 'compute_unit_cost', currency: 'USD', amount: 0.04 });
const conv2 = await call('POST', '/convert', {
  holder_nodeid: OWNER, direction: 'into_steg', network: 'stripe', currency: 'USD',
  dual_receipt_issued: true, dual_receipt_ref: 'DR-TEST-2', amount_in: 101, source_segment: 'RAIL:stripe:pi_test_2',
});
check('C6 second conversion derives at the contemporaneous basis', conv2.converted === true && conv2.receipt.stegs.retained === 2250 &&
  conv2.receipt.basis.compute_unit_cost === 0.04 && conv2.receipt.segment_opened === 'SEG-2', JSON.stringify(conv2).slice(0, 200));
const v1 = await verifyConversion(store, 1);
check('C7 the first receipt still verifies against its own recorded basis', v1.verdict === 'MATCH', JSON.stringify(v1));
const cust1 = await call('GET', '/custody?holder=' + encodeURIComponent(OWNER));
check('C8 custody is exactly the units in open segments', cust1.total_units === 6705, JSON.stringify(cust1).slice(0, 200));

// Out of Steg: draw 455 units of SEG-1 at the 0.04 basis over
// base-usdc: gross 18.20, costs 0.15, margin 1.82, out 16.23.
const conv3 = await call('POST', '/convert', {
  holder_nodeid: OWNER, direction: 'from_steg', network: 'base-usdc', currency: 'USD',
  dual_receipt_issued: true, dual_receipt_ref: 'DR-TEST-3', draw_range: [1, 455],
});
check('C9 from_steg closes SEG-1 whole and pays 16.23', conv3.converted === true && conv3.receipt.amount_out.amount === 16.23 &&
  conv3.receipt.segment_closed === 'SEG-1' && conv3.receipt.segment_opened === 'SEG-3', JSON.stringify(conv3).slice(0, 240));
const cust2 = await call('GET', '/custody?holder=' + encodeURIComponent(OWNER));
check('C10 custody after the draw: 4000 remainder + 2250 = 6250', cust2.total_units === 6250, JSON.stringify(cust2).slice(0, 200));
const v3 = await verifyConversion(store, 3);
check('C11 the draw verifies in both locations', v3.verdict === 'MATCH', JSON.stringify(v3));
const redraw = await call('POST', '/convert', {
  holder_nodeid: OWNER, direction: 'from_steg', network: 'base-usdc', currency: 'USD', draw_range: [1, 10],
});
check('C12 converted-out units refuse SEGMENT_ALREADY_CLOSED', redraw.predicate === 'SEGMENT_ALREADY_CLOSED', JSON.stringify(redraw).slice(0, 160));
const foreign = await call('POST', '/convert', {
  holder_nodeid: REPLAYER, direction: 'from_steg', network: 'base-usdc', currency: 'USD', draw_range: [4456, 4460],
});
check('C13 another holder drawing refuses SEGMENT_NOT_HELD', foreign.predicate === 'SEGMENT_NOT_HELD', JSON.stringify(foreign).slice(0, 160));

// The two locations check each other: corrupt the unit-side copy of
// receipt 2's placement and verification names the unit record.
const unitRecs = await ledgerRead(store, 'unit-records');
const target = unitRecs.find((e) => e.receipt_seq === 2);
target.receipt_seq = 999;
await store.putJSON('ledger:unit-records', unitRecs);
const vTampered = await verifyConversion(store, 2);
check('C14 a divergent unit copy fails verification by name', vTampered.verdict === 'MISMATCH' && vTampered.failures.some((f) => f.startsWith('unit_record_mismatch')), JSON.stringify(vTampered).slice(0, 200));
target.receipt_seq = 2;
await store.putJSON('ledger:unit-records', unitRecs);
const vRestored = await verifyConversion(store, 2);
check('C15 restored copies verify MATCH again', vRestored.verdict === 'MATCH', JSON.stringify(vRestored));

// -- §11c: netting at the boundary
await call('POST', '/boundary-flows', { epoch: '2027-01-W1', direction: 'in_kind', currency: 'USDC', amount: 500, ref: 'RCPT-1' });
await call('POST', '/boundary-flows', { epoch: '2027-01-W1', direction: 'in_kind', currency: 'USDT', amount: 250, ref: 'RCPT-2' });
await call('POST', '/boundary-flows', { epoch: '2027-01-W1', direction: 'payable', currency: 'USD', amount: 600, ref: 'PAY-1' });
const net1 = await call('POST', '/netting', { epoch: '2027-01-W1' });
check('C16 netting converts on the net flow only', net1.determined === true && net1.determination.conversion_amount === 600 &&
  net1.determination.stays_in_kind === 150 && net1.determination.pool_draw === 0, JSON.stringify(net1).slice(0, 220));
await call('POST', '/boundary-flows', { epoch: '2027-01-W2', direction: 'in_kind', currency: 'USDC', amount: 300, ref: 'RCPT-3' });
await call('POST', '/boundary-flows', { epoch: '2027-01-W2', direction: 'payable', currency: 'USD', amount: 900, ref: 'PAY-2' });
const net2 = await call('POST', '/netting', { epoch: '2027-01-W2' });
check('C17 shortfall draws the pool for the remainder only', net2.determined === true && net2.determination.conversion_amount === 300 &&
  net2.determination.pool_draw === 600, JSON.stringify(net2).slice(0, 200));
await call('POST', '/boundary-flows', { epoch: '2027-01-W3', direction: 'in_kind', currency: 'USDC', amount: 100, ref: 'RCPT-4' });
const net3 = await call('POST', '/netting', { epoch: '2027-01-W3' });
check('C18 no payables: no conversion act at all', net3.determined === true && net3.determination.conversion_act === null &&
  net3.determination.conversion_act_reason === 'NO_PAYABLES', JSON.stringify(net3).slice(0, 200));
const netDup = await call('POST', '/netting', { epoch: '2027-01-W1' });
check('C19 a second determination for an epoch refuses', netDup.predicate === 'EPOCH_ALREADY_DETERMINED', JSON.stringify(netDup).slice(0, 160));
const flowNoRef = await call('POST', '/boundary-flows', { epoch: '2027-01-W3', direction: 'in_kind', currency: 'USDC', amount: 5 });
check('C20 an unreceipted flow refuses FLOW_NOT_RECEIPTED', flowNoRef.predicate === 'FLOW_NOT_RECEIPTED', JSON.stringify(flowNoRef).slice(0, 160));
const flowUsd = await call('POST', '/boundary-flows', { epoch: '2027-01-W3', direction: 'in_kind', currency: 'USD', amount: 5, ref: 'X' });
check('C21 dollars never enter the in-kind side', flowUsd.predicate === 'FLOW_CURRENCY_OUT_OF_BOUNDARY', JSON.stringify(flowUsd).slice(0, 160));

const passed = results.filter((r) => r.ok).length;
console.log(JSON.stringify({ checks: results.length, passed, failed: results.length - passed, results }, null, 2));
process.exit(passed === results.length ? 0 : 1);
