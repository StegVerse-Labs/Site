/*
 * index.js — the work-product leg door route (production form).
 *
 * DOOR__CONVERSION__10 as amended 01–06. This module is a route directory
 * of the anchor-door Worker: the assembly imports handleWorkProductLeg
 * and mounts it at the leg's prefix. It also runs standalone (default
 * fetch export) for rehearsal. Bindings and seams are named in the
 * README; nothing in this module performs a live transfer, issues an
 * anchor, or holds a credential.
 *
 * Routes (suffix-matched under the mount prefix):
 *   POST /submit      the owner's one act (Amendment 01)
 *   POST /acts        a replayer's named act, receipted
 *   POST /release     key release against accomplished acts (Amendment 03)
 *   POST /replay      full-segment replay, receipted, compensated (05)
 *   GET  /offer       the standing offer descriptor for a work (§2, §3)
 *   GET  /projection  the owner's book: interactions, sales, splits (§4)
 *   POST /cost-components  set a cost component (§11b registry act)
 *   GET  /basis       the contemporaneous cost basis for a network (§9.3)
 *   POST /convert     a Steg conversion, receipted (§9.4–§9.6, §11a)
 *   GET  /conversion  one conversion receipt, verified (§9.5)
 *   GET  /custody     a holder's units in open segments (§9.6)
 *   POST /boundary-flows   a receipted boundary flow (§10)
 *   POST /netting     an epoch's netting determination (§10, §11c)
 *
 * Refusals are the filing's named predicates, returned as
 * {refused: true, predicate} with HTTP 403 (404 unknown work, 400
 * malformed). Dispositions are receipts, returned with their fold hashes.
 */

import {
  sha256Hex, digestOf, foldHash, b64, unb64,
  ledgerAppend, ledgerRead, ledgerVerify,
  sealSegment, openSegment, buildManifest, finalizeManifest,
  actsSatisfied, splitLegs, RAMP_UP_SPLIT, reconcileAgreement, priceInForce,
} from './core.js';
import { setComponent, deriveBasis } from './costregistry.js';
import { convert, verifyConversion, custody } from './conversion.js';
import { recordFlow, nettingDetermination } from './netting.js';
import { storeFromEnv } from './store.js';
import { verifyNodeID } from './adapters/nodeid.js';
import { emitStatus } from './adapters/stegmessage.js';
import { custodySeal, custodyOpen } from './adapters/custody.js';

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj, null, 2), { status, headers: { 'content-type': 'application/json' } });
const refuse = (predicate, extra = {}) => json({ refused: true, predicate, ...extra }, 403);

async function loadManifest(store, workId) {
  return store.getJSON('manifest:' + workId);
}

async function acHead(env) {
  // The anchor payload is staged against the published Anchor Chain head.
  // Issuance itself runs through the establishment loop
  // (DOOR__CONVERSION__06) — an assembly seam, not this module's act.
  if (env && env.AC_CHAIN_MANIFEST_URL) {
    try {
      const res = await fetch(env.AC_CHAIN_MANIFEST_URL);
      if (res.ok) {
        const m = await res.json();
        if (m && m.head_seq !== undefined && m.head_hash) return { seq: m.head_seq, hash: m.head_hash, source: 'published-manifest' };
      }
    } catch (_) { /* fall through to the configured head */ }
  }
  if (env && env.AC_HEAD_JSON) {
    const h = typeof env.AC_HEAD_JSON === 'string' ? JSON.parse(env.AC_HEAD_JSON) : env.AC_HEAD_JSON;
    return { ...h, source: 'configured' };
  }
  return null;
}

async function submit(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.owner_nodeid || !body.media_b64 || !body.snippet_b64) {
    return json({ refused: true, predicate: 'MALFORMED_SUBMISSION' }, 400);
  }
  const idCheck = await verifyNodeID(env, body.owner_nodeid);
  if (!idCheck.verified) return refuse(idCheck.predicate, { detail: idCheck.detail || null });

  const media = unb64(body.media_b64);
  const snippet = unb64(body.snippet_b64);
  const plainSha = await sha256Hex(media);
  const workId = 'WP-' + plainSha.slice(0, 12);

  const existing = await loadManifest(store, workId);
  if (existing) return refuse('DIGEST_ALREADY_ANCHORED', { work_id: workId, manifest_digest: existing.manifest_digest });

  const { sealed, iv, rawKey } = await sealSegment(media);
  await store.putBytes('sealed:' + workId, sealed);
  await custodySeal(store, workId, b64(rawKey));

  const defaults = body.defaults || {};
  let manifest = await buildManifest({
    workId,
    title: body.title || workId,
    mediaBytes: media,
    snippetBytes: snippet,
    snippetSeconds: body.snippet_seconds || null,
    ownerNodeid: body.owner_nodeid,
    attribution: body.attribution,
    rights: {
      acts_required: defaults.acts_required || [],
      per_replay_compensation_steg: defaults.per_replay_compensation_steg || 0,
    },
    offer: body.offer || null,
  });
  manifest = await finalizeManifest(manifest, { sealed, iv });
  await store.putJSON('manifest:' + workId, manifest);

  const head = await acHead(env);
  let anchorPayload = null;
  if (head) {
    anchorPayload = {
      seq: head.seq + 1, prev_hash: head.hash, kind: 'work-product',
      digest: manifest.manifest_digest, owner_nodeid: body.owner_nodeid, payment: 'NONE',
      head_source: head.source,
    };
    anchorPayload.entry_hash_preview = await foldHash(head.hash, anchorPayload);
  }
  await store.putJSON('anchor-payload:' + workId, anchorPayload);

  const receipt = await ledgerAppend(store, 'submissions', {
    kind: 'submission', work_id: workId, manifest_digest: manifest.manifest_digest, owner_nodeid: body.owner_nodeid,
  });
  const tracked = await emitStatus(store, env, { work_id: workId, owner_nodeid: body.owner_nodeid, state: 'submitted', detail: { manifest_digest: manifest.manifest_digest } });
  if (manifest.offer) {
    await emitStatus(store, env, { work_id: workId, owner_nodeid: body.owner_nodeid, state: 'listed', detail: { offer: manifest.offer } });
  }
  return json({ submitted: workId, manifest, anchor_payload: anchorPayload, receipt: receipt.hash, stegmessage: tracked });
}

async function acts(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.work_id || !body.replayer_nodeid || !body.act) return json({ refused: true, predicate: 'MALFORMED_ACT' }, 400);
  const manifest = await loadManifest(store, body.work_id);
  if (!manifest) return json({ refused: true, predicate: 'UNKNOWN_WORK' }, 404);
  const e = await ledgerAppend(store, 'acts:' + body.work_id, {
    kind: 'act_accomplished', work_id: body.work_id, manifest_digest: manifest.manifest_digest,
    replayer_nodeid: body.replayer_nodeid,
    act: { kind: body.act.kind, amount_steg: Number(body.act.amount_steg || 0), rail: body.act.rail || null, settlement_ref: body.act.settlement_ref || null },
  });
  return json({ act_receipt: e.hash, seq: e.seq });
}

async function release(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.work_id || !body.replayer_nodeid) return json({ refused: true, predicate: 'MALFORMED_RELEASE' }, 400);
  const manifest = await loadManifest(store, body.work_id);
  if (!manifest) return json({ refused: true, predicate: 'UNKNOWN_WORK' }, 404);
  const actsEntries = await ledgerRead(store, 'acts:' + body.work_id);
  if (!actsSatisfied(actsEntries, manifest, body.replayer_nodeid)) return refuse('ACTS_NOT_ACCOMPLISHED');
  const keyB64 = await custodyOpen(store, body.work_id);
  if (!keyB64) return refuse('CUSTODY_NOT_HELD');
  const e = await ledgerAppend(store, 'releases:' + body.work_id, {
    kind: 'key_released', work_id: body.work_id, manifest_digest: manifest.manifest_digest, to_nodeid: body.replayer_nodeid,
    against: 'acts ledger verified in the act', key_fingerprint: await sha256Hex(unb64(keyB64)),
  });
  await ledgerAppend(store, 'key-delivery', {
    kind: 'key_delivered', work_id: body.work_id, manifest_digest: manifest.manifest_digest,
    to_nodeid: body.replayer_nodeid, release_receipt: e.hash, key_fingerprint: e.key_fingerprint,
  });
  await emitStatus(store, env, { work_id: body.work_id, owner_nodeid: manifest.owner.nodeid, state: 'served', detail: { release_receipt: e.hash, to_nodeid: body.replayer_nodeid } });
  // Staging form: the key returns on the release call itself. Carriage of
  // the key payload inside StegMessage is the transport seam named in
  // adapters/stegmessage.js, bound when the published contract is read.
  return json({ released: true, release_receipt: e.hash, work_id: body.work_id, manifest_digest: manifest.manifest_digest, key_b64: keyB64 });
}

async function replay(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.work_id || !body.replayer_nodeid || !body.key_b64) return json({ refused: true, predicate: 'MALFORMED_REPLAY' }, 400);
  const manifest = await loadManifest(store, body.work_id);
  if (!manifest) return json({ refused: true, predicate: 'UNKNOWN_WORK' }, 404);
  const releases = await ledgerRead(store, 'releases:' + body.work_id);
  const released = releases.some((r) => r.kind === 'key_released' && r.to_nodeid === body.replayer_nodeid && r.manifest_digest === manifest.manifest_digest);
  if (!released) return refuse('KEY_NOT_RELEASED');

  const agreementId = manifest.offer && manifest.offer.agreement_id;
  if (agreementId) {
    const rec = await reconcileAgreement(store, agreementId);
    if (rec.halted) return refuse('SEGMENT_HALTED', { agreement: agreementId, divergences: rec.divergences });
  }

  const sealed = await store.getBytes('sealed:' + body.work_id);
  let plain;
  try {
    plain = await openSegment(sealed, unb64(manifest.segments.full.iv_b64), unb64(body.key_b64));
  } catch (_) {
    return refuse('FULL_SEGMENT_INTEGRITY');
  }
  if ((await sha256Hex(plain)) !== manifest.segments.full.plaintext_sha256) return refuse('FULL_SEGMENT_INTEGRITY');

  const compensation = Number(manifest.rights.per_replay_compensation_steg || 0);
  const split = (manifest.offer && manifest.offer.split) || RAMP_UP_SPLIT;
  const legs = splitLegs(compensation, split);
  const e = await ledgerAppend(store, 'replays:' + body.work_id, {
    kind: 'replay', work_id: body.work_id, manifest_digest: manifest.manifest_digest, replayer_nodeid: body.replayer_nodeid,
    compensation_steg: compensation, legs, proceeds_nodeid: manifest.rights.proceeds_nodeid,
  });
  if (agreementId) {
    await ledgerAppend(store, 'agreement:' + agreementId, {
      kind: 'sale', work_id: body.work_id, manifest_digest: manifest.manifest_digest,
      gross_steg: compensation, split, legs, replay_receipt: e.hash,
    });
  }
  await emitStatus(store, env, { work_id: body.work_id, owner_nodeid: manifest.owner.nodeid, state: 'sold', detail: { replay_receipt: e.hash, compensation_steg: compensation, legs } });
  return json({ replayed: true, replay_receipt: e.hash, compensation_steg: compensation, legs, media_b64: b64(plain) });
}

async function offer(req, env, store) {
  const url = new URL(req.url);
  const workId = url.searchParams.get('work');
  const manifest = workId ? await loadManifest(store, workId) : null;
  if (!manifest) return json({ refused: true, predicate: 'UNKNOWN_WORK' }, 404);
  const priceRecord = await priceInForce(store, manifest.owner.nodeid, workId);
  const rails = (env && env.WP_RAILS ? String(env.WP_RAILS) : '').split(',').map((s) => s.trim()).filter(Boolean);
  return json({
    work_id: workId,
    manifest_digest: manifest.manifest_digest,
    owner_nodeid: manifest.owner.nodeid,
    attribution: manifest.owner.attribution,
    snippet: { free_replay: true, sha256: manifest.segments.snippet.sha256, seconds: manifest.segments.snippet.seconds },
    offer: manifest.offer,
    price_in_force: priceRecord ? priceRecord.price : (manifest.offer ? manifest.offer.price || null : null),
    rails_available: rails, // only rails wired at this node are advertised (§3)
    acts_required: manifest.rights.acts_required,
    per_replay_compensation_steg: manifest.rights.per_replay_compensation_steg,
    delivery: 'sealed full segment; key released against receipted acts; replay capability retained, ownership unmoved',
  });
}

async function projection(req, env, store) {
  const url = new URL(req.url);
  const owner = url.searchParams.get('owner');
  if (!owner) return json({ refused: true, predicate: 'MALFORMED_PROJECTION' }, 400);
  const submissions = (await ledgerRead(store, 'submissions')).filter((s) => s.owner_nodeid === owner);
  const works = [];
  let totalCompensation = 0;
  for (const s of submissions) {
    const manifest = await loadManifest(store, s.work_id);
    const acts = await ledgerRead(store, 'acts:' + s.work_id);
    const releases = await ledgerRead(store, 'releases:' + s.work_id);
    const replays = await ledgerRead(store, 'replays:' + s.work_id);
    const compensation = replays.reduce((sum, r) => sum + Number(r.compensation_steg || 0), 0);
    totalCompensation += compensation;
    works.push({
      work_id: s.work_id, title: manifest ? manifest.title : null, manifest_digest: s.manifest_digest,
      interactions: { acts: acts.length, releases: releases.length, replays: replays.length },
      sales_steg: compensation,
      legs_total: replays.reduce((acc, r) => ({
        owner: acc.owner + (r.legs ? r.legs.owner : 0),
        ecosystem: acc.ecosystem + (r.legs ? r.legs.ecosystem : 0),
        partner: acc.partner + (r.legs ? r.legs.partner : 0),
      }), { owner: 0, ecosystem: 0, partner: 0 }),
    });
  }
  const outbox = await ledgerRead(store, 'stegmessage-outbox');
  return json({
    owner_nodeid: owner,
    derived_from: 'the leg staging ledgers, folded at read time',
    works,
    totals: { works: works.length, compensation_steg: totalCompensation },
    status_events: outbox.filter((e) => e.owner_nodeid === owner).length,
    ledgers_verify: {
      submissions: await ledgerVerify(store, 'submissions'),
    },
  });
}

async function costComponents(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.component) return json({ refused: true, predicate: 'COMPONENT_NOT_NAMED' }, 400);
  const e = await setComponent(store, body);
  return json({ set: true, component: e });
}

async function basis(req, env, store) {
  const url = new URL(req.url);
  const b = await deriveBasis(store, {
    network: url.searchParams.get('network'),
    currency: url.searchParams.get('currency') || 'USD',
    dualReceiptIssued: url.searchParams.get('dual') === '1',
  });
  if (b.refused) return refuse(b.predicate, { missing: b.missing || null });
  return json(b);
}

async function convertRoute(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body) return json({ refused: true, predicate: 'MALFORMED_CONVERSION' }, 400);
  const r = await convert(store, body);
  if (r.refused) return refuse(r.predicate, { missing: r.missing || null, detail: r });
  return json(r);
}

async function conversionRoute(req, env, store) {
  const url = new URL(req.url);
  const seq = Number(url.searchParams.get('seq'));
  const v = await verifyConversion(store, seq);
  const entries = await ledgerRead(store, 'conversions');
  return json({ verification: v, receipt: entries.find((e) => e.seq === seq) || null });
}

async function custodyRoute(req, env, store) {
  const url = new URL(req.url);
  const holder = url.searchParams.get('holder');
  if (!holder) return json({ refused: true, predicate: 'MALFORMED_CUSTODY' }, 400);
  return json(await custody(store, holder));
}

async function boundaryFlows(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body) return json({ refused: true, predicate: 'FLOW_MALFORMED' }, 400);
  const r = await recordFlow(store, body);
  if (r.refused) return refuse(r.predicate, { detail: r });
  return json(r);
}

async function nettingRoute(req, env, store) {
  const body = await req.json().catch(() => null);
  if (!body || !body.epoch) return json({ refused: true, predicate: 'EPOCH_NOT_NAMED' }, 400);
  const r = await nettingDetermination(store, body.epoch);
  if (r.refused) return refuse(r.predicate, { detail: r });
  return json(r);
}

export async function handleWorkProductLeg(req, env = {}) {
  const store = storeFromEnv(env);
  const path = new URL(req.url).pathname;
  try {
    if (req.method === 'POST' && path.endsWith('/submit')) return submit(req, env, store);
    if (req.method === 'POST' && path.endsWith('/acts')) return acts(req, env, store);
    if (req.method === 'POST' && path.endsWith('/release')) return release(req, env, store);
    if (req.method === 'POST' && path.endsWith('/replay')) return replay(req, env, store);
    if (req.method === 'GET' && path.endsWith('/offer')) return offer(req, env, store);
    if (req.method === 'GET' && path.endsWith('/projection')) return projection(req, env, store);
    if (req.method === 'POST' && path.endsWith('/cost-components')) return costComponents(req, env, store);
    if (req.method === 'GET' && path.endsWith('/basis')) return basis(req, env, store);
    if (req.method === 'POST' && path.endsWith('/convert')) return convertRoute(req, env, store);
    if (req.method === 'GET' && path.endsWith('/conversion')) return conversionRoute(req, env, store);
    if (req.method === 'GET' && path.endsWith('/custody')) return custodyRoute(req, env, store);
    if (req.method === 'POST' && path.endsWith('/boundary-flows')) return boundaryFlows(req, env, store);
    if (req.method === 'POST' && path.endsWith('/netting')) return nettingRoute(req, env, store);
    return json({ refused: true, predicate: 'UNKNOWN_ROUTE', path }, 404);
  } catch (e) {
    return json({ refused: true, predicate: 'DOOR_ERROR', detail: String((e && e.message) || e) }, 500);
  }
}

export default { fetch: (req, env) => handleWorkProductLeg(req, env) };
