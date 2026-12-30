#!/usr/bin/env python3
"""MailHub -> unified StegCoin ledger accounting.

One payment system across services: MailHub records its
service-payment obligations on the same GEN 04 ledger as Legal
Briefs and Mailed (POST /service-payments on 127.0.0.1:8806),
against the hub's own operations account, created once via
POST /accounts and persisted in the hub state directory.

DESTINATION-BOUND PAYMENT (the principal's delivery-payment
principle, 2026-11-25 17:10 CST): a delivery is a chain of
receipt-capable crossings, and no delivery is fully paid until
the DESTINATION ACTION is reached. This client therefore has
two distinct acts and they are never collapsed:

  record_obligation()  at DISPATCH -- the obligation is
                       RECORDED on the ledger (FUNDED if the
                       operations account's uncommitted funds
                       cover it, UNFUNDED otherwise -- visible,
                       never shown as paid).
  record_settled()     at the DESTINATION ACTION only -- the
                       hub calls this when the delivery
                       transition receipts on the hub chain,
                       never at dispatch or induction.

Every call is best-effort and its outcome is recorded on the
submission record: a ledger outage never blocks or alters a
dispatch, and a failure is visible, never silent.

Internal resolution (what the customer never sees; the
customer sees exactly one price per offer):
  lane_cost       what the performing lane costs the hub
                  (INTERNAL-COST-v1 hub schedule below --
                  for the usps lane, Mailed's own internal
                  print/induction cost schedule, by class)
  proof_cost      the hub's cost of producing/retaining the
                  proof artifact at the chosen tier
                  (INTERNAL-COST-v1 hub estimates)
  platform_amount customer price minus lane and proof costs
The OBLIGATION the operations account must cover is
lane_cost + proof_cost.

Config: MAILHUB_LEDGER_URL (default http://127.0.0.1:8806),
MAILHUB_LEDGER_ACCOUNT (default: the persisted hub account).
"""

import json
import os
import urllib.error
import urllib.request

LEDGER_URL = os.environ.get("MAILHUB_LEDGER_URL",
                            "http://127.0.0.1:8806")
SERVICE = "mailhub"
COST_VERSION = "INTERNAL-COST-v1"
ACCOUNT_CLIENT_REF = "StegVerse LLC (MailHub operations)"

# Internal lane cost schedule, in cents. ESTIMATES at internal
# resolution only. For the usps lane these are Mailed's own
# INTERNAL-COST-v1 print/induction costs by class (one page,
# no extra pages -- the hub composes a one-page letter), the
# same numbers Mailed records against its own account.
LANE_COST_CENTS = {
    "usps": {
        "letter": 190,
        "certified": 890,
        "certified_rr": 1090,
        "flat_tracked": 1090,
    },
}

# Internal proof-artifact cost schedule, in cents. ESTIMATES:
# the hub's cost of producing, retaining, and serving the
# proof artifact at each tier, at internal resolution only.
PROOF_COST_CENTS = {
    "scan": 25,
    "photo": 150,
    "signature": 75,
    "video": 300,
}


def itemize(lane, mail_class, proof_tier, price_cents):
    """(items, obligation_cents) for one dispatch, internal
    resolution. The obligation is lane + proof cost, clamped
    at the customer price so the platform amount is never
    negative."""
    lane_cost = LANE_COST_CENTS.get(lane, {}).get(mail_class, 0)
    proof_cost = PROOF_COST_CENTS.get(proof_tier, 0)
    obligation = lane_cost + proof_cost
    if obligation > price_cents:
        obligation = price_cents
        lane_cost = min(lane_cost, obligation)
        proof_cost = obligation - lane_cost
    items = [
        {"label": "customer_price", "amount_cents": price_cents},
        {"label": "lane_cost", "amount_cents": lane_cost},
        {"label": "proof_cost", "amount_cents": proof_cost},
        {"label": "platform_amount",
         "amount_cents": price_cents - lane_cost - proof_cost},
    ]
    return items, obligation


def _post(path, payload, timeout=5.0):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        LEDGER_URL + path, data=data,
        headers={"Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(
                resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(
                e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return None, {"error": "ledger_unreachable: %s"
                      % type(e).__name__}


class HubAccount:
    """The hub operations account on the ledger: created once
    via POST /accounts, persisted as JSON at `path` (account id
    + capability token; the token never enters a receipt, a
    view, or the chain)."""

    def __init__(self, path):
        self.path = path
        self.account_id = os.environ.get(
            "MAILHUB_LEDGER_ACCOUNT") or None
        self.capability_token = None
        if self.account_id:
            return
        if os.path.exists(path):
            with open(path, "rb") as f:
                saved = json.loads(f.read().decode("utf-8"))
            self.account_id = saved.get("account_id")
            self.capability_token = saved.get("capability_token")

    def ensure(self):
        """Return (account_id, status_block). Creates the
        account on first use if the ledger is reachable."""
        if self.account_id:
            return self.account_id, {"status": "existing",
                                     "account_id": self.account_id}
        code, r = _post("/accounts",
                        {"client_ref": ACCOUNT_CLIENT_REF})
        if code == 201 and r.get("account_id"):
            self.account_id = r["account_id"]
            self.capability_token = r.get("capability_token")
            tmp = self.path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(json.dumps({
                    "account_id": self.account_id,
                    "capability_token": self.capability_token,
                    "client_ref": ACCOUNT_CLIENT_REF,
                }).encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
            return self.account_id, {"status": "created",
                                     "account_id": self.account_id}
        return None, {"status": "failed",
                      "error": r.get("error")
                      or "ledger_http_%s" % code}


def record_obligation(account, submission_id, lane, mail_class,
                      proof_tier, price_cents):
    """Record the dispatch's obligation on the ledger --
    RECORDED only; settlement waits for the destination
    action. Returns the accounting block stored on the
    submission record."""
    acct_id, acct_status = account.ensure()
    block = {"cost_version": COST_VERSION,
             "account_status": acct_status["status"]}
    if acct_id is None:
        block.update({"status": "failed",
                      "error": acct_status.get("error")})
        return block
    items, obligation = itemize(lane, mail_class, proof_tier,
                                price_cents)
    code, r = _post("/service-payments", {
        "account_id": acct_id, "service": SERVICE,
        "external_ref": submission_id, "items": items,
        "obligation_cents": obligation})
    block.update({"account_id": acct_id,
                  "obligation_cents": obligation,
                  "items": items})
    if code in (200, 201) and r.get("obligation_id"):
        ob = r.get("obligation") or {}
        block.update({
            "status": "recorded",
            "obligation_id": r["obligation_id"],
            "funding_status": ob.get("funding_status"),
            "idempotent_replay": bool(r.get("idempotent_replay")),
        })
    else:
        block.update({
            "status": "failed",
            "error": r.get("error") or "ledger_http_%s" % code,
            "failed_predicate": r.get("failed_predicate"),
        })
    return block


def record_settled(account, submission_id, settlement_ref):
    """Record the obligation's settlement on the ledger. The
    hub calls this ONLY from the destination-action
    (delivery) transition -- DESTINATION-BOUND PAYMENT."""
    acct_id = account.account_id
    if not acct_id:
        return {"status": "failed", "error": "no hub account"}
    code, r = _post("/service-payments/settle", {
        "account_id": acct_id, "service": SERVICE,
        "external_ref": submission_id,
        "settlement_ref": settlement_ref})
    if code == 200 and r.get("obligation_id"):
        return {"status": "recorded",
                "obligation_id": r["obligation_id"],
                "idempotent_replay": bool(
                    r.get("idempotent_replay"))}
    return {"status": "failed",
            "error": r.get("error") or "ledger_http_%s" % code,
            "failed_predicate": r.get("failed_predicate")}
