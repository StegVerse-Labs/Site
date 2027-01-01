/*
 * adapters/custody.js — key custody for sealed full segments.
 *
 * Amendment 03: the owner's key custody is the SKAP form — sealed,
 * released per accomplished act, never standing in a service. The
 * production custody holder is SKAP; this adapter is the seam.
 *
 * The implementation shipped here is the KV-backed staging form: the key
 * is held in the door's store under a custody key, released only through
 * the release act in index.js after the acts predicate passes. It is a
 * stand-in of the same honesty class as the demo's custody file, and the
 * README names the SKAP replacement as an assembly step. The interface —
 * seal(workId, keyB64) / open(workId) / status(workId) — is the contract
 * the SKAP form must satisfy; nothing in the leg's logic depends on which
 * side of the seam custody stands.
 */

export async function custodySeal(store, workId, keyB64) {
  await store.putJSON('custody:' + workId, { work_id: workId, custody_form: 'KV_STAGING_STANDIN_FOR_SKAP_SEALED', key_b64: keyB64 });
  return { work_id: workId, custody_form: 'KV_STAGING_STANDIN_FOR_SKAP_SEALED' };
}

export async function custodyOpen(store, workId) {
  const c = await store.getJSON('custody:' + workId);
  return c ? c.key_b64 : null;
}

export async function custodyStatus(store, workId) {
  const c = await store.getJSON('custody:' + workId);
  return c ? { held: true, custody_form: c.custody_form } : { held: false };
}
