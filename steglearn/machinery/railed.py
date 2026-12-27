#!/usr/bin/env python3
"""The railed form: a StegLearn determination issued as a paid crossing
on the 8374 rail.

The first form (validate.py, served at /validate-completion) issues the
evaluation on this node's own record: one hand grading its own work,
determined on the record as the proof of concept. The railed form makes
the determination a crossing. The node recomputes the record; the
determination is then issued as a governed evaluation act on the 8374
endpoint (POST /crossing, scope ME-EVAL-01, full-evaluation tier), paid
by an x402 "exact" authorization in USDC on Base that the learner
presents. On the rail's ALLOW the endpoint issues its matched receipt
pair, and this node appends its own segment naming that pair. The
learner's receipt therefore stands on two records under two custodians:
the StegLearn chain (the segment, whose hash is the key) and the
endpoint chain (the pair). Neither half alone carries the whole claim.

The price of record for a validation act is 0.50, ratified by the
principal 2026-12-13, denominated by the rail crossed (USDC on the
8374 router; USDT on the 4LPH4 crossing). The rail collects its own
ratified rung in the crossing itself (the full-evaluation governance
fee plus the settlement charge quoted at challenge time). Collection
of the full 0.50 at the StegLearn door waits on a StegLearn receptor;
that is the named remainder of this first railed form, stated here and
on the receipt, not silently absorbed.

An incomplete record is never carried to the rail: there is nothing
to determine. A record that departs is carried: the determination
states what the recompute found, either way.
"""
import json
import urllib.error
import urllib.request

import validate as V

ENDPOINT = "http://127.0.0.1:8794"
PRICE_USD = "0.50"
PRICE_CURRENCY = "USDC"


def build_crossing(result):
    """The governed-evaluation crossing body for one validation act,
    carrying the commit-time evidence object a full-evaluation crossing
    requires: the authority and its basis, the delegation position, the
    evidence known at the transition, the material exclusions stated,
    the current policy, and validity established at commit time (the
    node recomputed the record at presentation, before crossing)."""
    return {
        "tier": "full-evaluation",
        "counterparty": "StegLearn",
        "action": "evaluate",
        "scope_ref": "ME-EVAL-01",
        "resource": "governed-evaluation",
        "detail": {
            "kind": "steglearn-validation",
            "record": result["record_hash"],
            "result": result["overall"],
            "lessons": V.summary_line(result),
            "price_of_record": PRICE_USD,
            "price_currency": PRICE_CURRENCY,
        },
        "evidence": {
            "authority": "the learner's presentation of their completion record to the StegLearn node; the node presents the recomputed result for determination under the ratified StegLearn validation act (principal's ratification, 2026-12-13)",
            "delegation": "none: the node acts on the learner's own presentation; no delegation stands in this act",
            "evidence_refs": [
                "steglearn completion record " + result["record_hash"],
                "node recompute at presentation: " + result["overall"],
                "per-lesson states: " + V.summary_line(result),
            ],
            "exclusions": [
                "the performer's identity is not evidenced: recomputation proves the record sound and complete, not who performed it",
                "the learner's written answers are presented with the record, not recomputed; grading words is a reader's act",
            ],
            "policy": "ME-POLICY-01",
            "validity_at_commit": True,
        },
    }


def _post_crossing(crossing, x_payment=None):
    headers = {"Content-Type": "application/json"}
    if x_payment:
        headers["X-PAYMENT"] = x_payment
    req = urllib.request.Request(
        ENDPOINT + "/crossing",
        data=json.dumps(crossing).encode("utf-8"),
        headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"error": raw[:500]}
    except Exception as e:
        return 0, {"error": "the rail did not answer: %s" % e}


def request_gate(result):
    """Ask the rail for its payment challenge. Issues nothing, on
    either record: a challenge is not a crossing."""
    crossing = build_crossing(result)
    status, payload = _post_crossing(crossing)
    return {"crossing": crossing, "rail_status": status, "challenge": payload}


def present_payment(result, x_payment):
    """Present the learner's x402 authorization with the crossing.
    The rail verifies the payment before evaluation and, on ALLOW,
    settles and issues the matched pair."""
    crossing = build_crossing(result)
    status, payload = _post_crossing(crossing, x_payment)
    return {"crossing": crossing, "rail_status": status, "response": payload}
