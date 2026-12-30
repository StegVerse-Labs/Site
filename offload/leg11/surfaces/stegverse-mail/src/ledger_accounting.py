#!/usr/bin/env python3
"""Mailed -> unified StegCoin ledger accounting.

One payment system across services (design addendum,
2026-11-25 16:11 CST): Mailed's service payments are accounted
in the internal unit on the same ledger as Legal Briefs (the
GEN 04 service). This module is Mailed's client for the
ledger's service-payments entry type
(POST /service-payments, POST /service-payments/settle).

What is recorded, per ALLOW order, at internal resolution:
  tier_price            the one price the customer saw/paid
  print_induction_cost  Mailed's fulfillment cost obligation
                        (INTERNAL-COST-v1 schedule below --
                        internal estimates, never served to
                        customers)
  platform_amount       tier price minus the cost obligation
The OBLIGATION the operations account must cover is the
print/induction cost. When the order settles on Mailed's own
existing rails (the edge payment), the settlement is recorded
on the ledger too. The ledger moves no money and changes
nothing about Mailed's external payment behavior: external
USD / USDC / USDT are debited only when a payment is needed,
at the edges, exactly as before (just-in-time).

Every call is best-effort and its outcome is recorded on the
order record (status recorded / failed + reason): a ledger
outage never blocks or alters an order, and a failure is
visible, never silent.

Config: SVMAIL_LEDGER_URL (default http://127.0.0.1:8806),
SVMAIL_LEDGER_ACCOUNT (default the Mailed operations account
ACCT-000014-679D205F).
"""

import json
import os
import urllib.error
import urllib.request

LEDGER_URL = os.environ.get("SVMAIL_LEDGER_URL",
                            "http://127.0.0.1:8806")
LEDGER_ACCOUNT = os.environ.get("SVMAIL_LEDGER_ACCOUNT",
                                "ACCT-000014-679D205F")
SERVICE = "stegverse-mail"
COST_VERSION = "INTERNAL-COST-v1"

# Internal print + induction cost schedule, in cents. ESTIMATES
# at internal resolution only: they exist so the obligation is
# itemized and estimable today; the operator revises them as
# real induction costs land. Never exposed on any customer
# surface (the customer sees exactly one price: the tier).
PRINT_INDUCTION_CENTS = {
    "letter": {"base": 190, "per_extra_page": 12},
    "certified": {"base": 890, "per_extra_page": 12},
    "certified_rr": {"base": 1090, "per_extra_page": 12},
    "flat_tracked": {"base": 1090, "per_extra_page": 20},
}


def itemize(mail_class, pages, included_pages, price_cents):
    """(items, obligation_cents) for one order, internal
    resolution. The obligation is the print/induction cost,
    clamped at the tier price so the platform amount is never
    negative."""
    sched = PRINT_INDUCTION_CENTS[mail_class]
    extra = max(0, pages - included_pages)
    print_cost = sched["base"] + extra * sched["per_extra_page"]
    if print_cost > price_cents:
        print_cost = price_cents
    items = [
        {"label": "tier_price", "amount_cents": price_cents},
        {"label": "print_induction_cost",
         "amount_cents": print_cost},
        {"label": "platform_amount",
         "amount_cents": price_cents - print_cost},
    ]
    return items, print_cost


def _post(path, payload, timeout=3.0):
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


def record_obligation(crossing_id, mail_class, pages,
                      included_pages, price_cents):
    """Record the order's obligation on the ledger. Returns the
    accounting block stored on the order record."""
    items, obligation = itemize(mail_class, pages,
                                included_pages, price_cents)
    code, r = _post("/service-payments", {
        "account_id": LEDGER_ACCOUNT, "service": SERVICE,
        "external_ref": crossing_id, "items": items,
        "obligation_cents": obligation})
    block = {"account_id": LEDGER_ACCOUNT,
             "cost_version": COST_VERSION,
             "obligation_cents": obligation}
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
            "error": r.get("error")
            or "ledger_http_%s" % code,
            "failed_predicate": r.get("failed_predicate"),
        })
    return block


def record_settled(crossing_id, settlement_ref):
    """Record the obligation's settlement on the ledger after
    the order's edge settlement on Mailed's own rails."""
    code, r = _post("/service-payments/settle", {
        "account_id": LEDGER_ACCOUNT, "service": SERVICE,
        "external_ref": crossing_id,
        "settlement_ref": settlement_ref})
    if code == 200 and r.get("obligation_id"):
        return {"status": "recorded",
                "obligation_id": r["obligation_id"],
                "idempotent_replay": bool(
                    r.get("idempotent_replay"))}
    return {"status": "failed",
            "error": r.get("error") or "ledger_http_%s" % code,
            "failed_predicate": r.get("failed_predicate")}
