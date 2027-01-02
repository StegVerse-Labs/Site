// worker.js — the assembled execution surface as a Worker
// entry (DOOR__CONVERSION__07 build step 3): one fetch handler
// routing the crossing acts for the EVALUATION class over the
// published record. The acts themselves live in surface.js,
// assembled from step 1's form (evaluate.js) and step 2's
// custody act and reservation (custody.js, reservation.js);
// their verified cores are reused, not rewritten.
//
// This entry is the crossing surface alone. The deployment
// form — this surface merged with the chain-exports Worker's
// existing routes (the AC, DCAC, and 8374 chain reads) as one
// script — is built by build-merged.js and stands beside this
// file, ready to deploy. Nothing here is deployed by this
// step, and no live service is touched.

import { handleCrossing, crossingRoutes } from "./surface.js";

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const crossed = await handleCrossing(request, url);
    if (crossed) return crossed;
    return new Response(JSON.stringify({
      error: "not found",
      service: "crossing-door (worker form, assembled surface)",
      routes: crossingRoutes()
    }, null, 1), {
      status: 404,
      headers: {
        "content-type": "application/json",
        "access-control-allow-origin": "*"
      }
    });
  }
};
