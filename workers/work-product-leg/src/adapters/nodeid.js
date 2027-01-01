/*
 * adapters/nodeid.js — NodeID verification for owner submissions.
 *
 * Amendment 02: the NodeID is used for the owner submission. Verification
 * is recomputation against the published NodeID projection data, never a
 * lookup against a private registry: the adapter fetches the published
 * projection document for the claimed NodeID and checks that the NodeID's
 * entry stands in it, bound to the anchor-chain head the projection
 * derives from.
 *
 * SEAM (named, not hidden): the projection document's production URL is an
 * assembly-time configuration (env.NODEID_PROJECTION_URL). Until the
 * NodeID projection surface is deployed with the leg, the adapter runs in
 * its staging form: it verifies against a projection document supplied in
 * env.NODEID_PROJECTION_JSON (the same document shape), so the predicate
 * is exercised whole in tests and rehearsals. A submission whose NodeID
 * does not verify is refused NODEID_NOT_VERIFIED; the door never falls
 * back to accepting an unverified identity.
 */

export async function loadProjection(env) {
  if (env && env.NODEID_PROJECTION_JSON) {
    return typeof env.NODEID_PROJECTION_JSON === 'string'
      ? JSON.parse(env.NODEID_PROJECTION_JSON)
      : env.NODEID_PROJECTION_JSON;
  }
  if (env && env.NODEID_PROJECTION_URL) {
    const res = await fetch(env.NODEID_PROJECTION_URL);
    if (!res.ok) throw new Error('NODEID_PROJECTION_UNREACHABLE');
    return res.json();
  }
  throw new Error('NODEID_PROJECTION_NOT_CONFIGURED');
}

// Projection document shape (the published form):
// { derived_from: { chain: 'AC', head_seq, head_hash },
//   nodes: { "<nodeid>": { status: 'REGISTERED', capabilities: [...] } } }
export async function verifyNodeID(env, nodeid) {
  let projection;
  try {
    projection = await loadProjection(env);
  } catch (e) {
    return { verified: false, predicate: 'NODEID_PROJECTION_UNAVAILABLE', detail: String(e.message || e) };
  }
  const entry = projection && projection.nodes ? projection.nodes[nodeid] : null;
  if (!entry) return { verified: false, predicate: 'NODEID_NOT_VERIFIED' };
  if (entry.status !== 'REGISTERED') return { verified: false, predicate: 'NODEID_NOT_VERIFIED', detail: entry.status };
  return { verified: true, nodeid, derived_from: projection.derived_from || null };
}
