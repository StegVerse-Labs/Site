#!/usr/bin/env python3
"""Tests for the service-payments entry type (one payment system
across services, design addendum 2026-11-25 16:11 CST).

unittest-style (no pytest in the VM). The service is imported
against a throwaway LB_STATE, following
test_evaluation_liquidity.py. Run:
python3 -m unittest test_service_payments -v
"""
import hashlib
import importlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ITEMS = [{"label": "tier_price", "amount_cents": 1400},
         {"label": "print_induction_cost", "amount_cents": 1090},
         {"label": "platform_amount", "amount_cents": 310}]
OBLIGATION = 1090
REF = "SVM-000777-SPECIMEN"


def load_service(state_dir):
    os.environ["LB_STATE"] = state_dir
    os.environ["LB_PORT"] = "8899"
    for mod in ("legal_briefs_service", "chain"):
        sys.modules.pop(mod, None)
    svc = importlib.import_module("legal_briefs_service")

    def fake_deposit(brief_ref, role, filename, data, released_to):
        sha = hashlib.sha256(data).hexdigest()
        return {"escrow_ref": "ESCREF-" + sha[:12], "sha256": sha,
                "bytes": len(data)}

    svc.escrow_deposit = fake_deposit
    svc.escrow_release = lambda ref, to: True
    svc.escrow_read = lambda ref, grant: b"stub"
    return svc


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lb-sp-test-")
        self.svc = load_service(self.dir)

    def account(self, funds=None):
        code, r = self.svc.do_account_create(
            {"client_ref": "StegVerse LLC"})
        self.assertEqual(code, 201, r)
        aid, tok = r["account_id"], r["capability_token"]
        if funds:
            code, r2 = self.svc.do_account_deposit({
                "account_id": aid, "rail": "usdc",
                "rail_ref": "dep-1", "amount_cents": funds})
            self.assertEqual(code, 200, r2)
        return aid, tok

    def view(self, aid):
        return self.svc.account_view(self.svc.load_account(aid))

    def record(self, aid, ref=REF, items=ITEMS,
               obligation=OBLIGATION):
        return self.svc.do_service_payment({
            "account_id": aid, "service": "stegverse-mail",
            "external_ref": ref, "items": items,
            "obligation_cents": obligation})


class TestServicePayments(Base):
    def test_obligation_itemized_funded_and_reserved(self):
        aid, tok = self.account(funds=100000)
        code, r = self.record(aid)
        self.assertEqual(code, 201, r)
        ob = r["obligation"]
        self.assertEqual(ob["items"], ITEMS)
        self.assertEqual(ob["items_total_cents"], 2800)
        self.assertEqual(ob["obligation_cents"], OBLIGATION)
        self.assertEqual(ob["funding_status"], "FUNDED")
        self.assertEqual(ob["status"], "RECORDED")
        view = self.view(aid)
        self.assertEqual(len(view["service_obligations"]), 1)
        # A FUNDED obligation reserves its amount: withdrawable
        # drops by exactly the obligation, funds are untouched
        # until settlement.
        self.assertEqual(view["funds_cents"], 100000)
        self.assertEqual(view["committed_cents"], OBLIGATION)
        self.assertEqual(view["withdrawable_cents"],
                         100000 - OBLIGATION)
        self.assertEqual(
            view["service_obligations_reserved_cents"], OBLIGATION)
        self.assertEqual(
            view["unfunded_service_obligations_cents"], 0)

    def test_unfunded_obligation_visible_never_paid(self):
        aid, tok = self.account()  # funds 0
        code, r = self.record(aid)
        self.assertEqual(code, 201, r)
        self.assertEqual(r["obligation"]["funding_status"],
                         "UNFUNDED")
        view = self.view(aid)
        self.assertEqual(view["funds_cents"], 0)
        self.assertEqual(
            view["unfunded_service_obligations_cents"], OBLIGATION)
        self.assertEqual(view["settled_service_payments_cents"], 0)
        ob = view["service_obligations"][0]
        self.assertEqual(ob["status"], "RECORDED")
        # Settling an UNFUNDED obligation records the fact but
        # draws nothing and keeps the UNFUNDED status on record.
        code, r = self.svc.do_service_payment_settle({
            "account_id": aid, "service": "stegverse-mail",
            "external_ref": REF, "settlement_ref": "edge-pay-1"})
        self.assertEqual(code, 200, r)
        view = self.view(aid)
        self.assertEqual(view["funds_cents"], 0)
        self.assertEqual(
            view["settled_service_payments_cents"], OBLIGATION)
        self.assertEqual(
            view["service_obligations"][0]["funding_status"],
            "UNFUNDED")

    def test_settle_draws_funds_and_is_idempotent(self):
        aid, tok = self.account(funds=100000)
        code, r = self.record(aid)
        oid = r["obligation_id"]
        code, r = self.svc.do_service_payment_settle({
            "account_id": aid, "obligation_id": oid,
            "settlement_ref": "hip-order-1"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["obligation"]["status"], "SETTLED")
        view = self.view(aid)
        self.assertEqual(view["funds_cents"], 100000 - OBLIGATION)
        self.assertEqual(
            view["settled_service_payments_cents"], OBLIGATION)
        self.assertEqual(view["committed_cents"], 0)
        # Same settlement ref again: idempotent replay, no draw.
        code, r = self.svc.do_service_payment_settle({
            "account_id": aid, "obligation_id": oid,
            "settlement_ref": "hip-order-1"})
        self.assertEqual(code, 200, r)
        self.assertTrue(r["idempotent_replay"])
        self.assertEqual(self.view(aid)["funds_cents"],
                         100000 - OBLIGATION)
        # A different ref on a settled obligation conflicts.
        code, r = self.svc.do_service_payment_settle({
            "account_id": aid, "obligation_id": oid,
            "settlement_ref": "hip-order-2"})
        self.assertEqual(code, 409)
        self.assertEqual(r["failed_predicate"], "already_settled")

    def test_record_replay_idempotent(self):
        aid, tok = self.account(funds=100000)
        code, r1 = self.record(aid)
        self.assertEqual(code, 201, r1)
        n_chain = len(self.svc.CHAIN)
        code, r2 = self.record(aid)
        self.assertEqual(code, 200, r2)
        self.assertTrue(r2["idempotent_replay"])
        self.assertEqual(r2["obligation_id"], r1["obligation_id"])
        self.assertEqual(len(self.svc.CHAIN), n_chain)
        self.assertEqual(
            len(self.view(aid)["service_obligations"]), 1)

    def test_obligation_above_items_total_receipted_nonallow(self):
        aid, tok = self.account(funds=100000)
        code, r = self.record(aid, obligation=999999)
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"], "obligation_valid")
        self.assertEqual(
            len(self.view(aid)["service_obligations"]), 0)
        kinds = [e["kind"] for e in self.svc.CHAIN.entries()
                 if e.get("kind") == "service_payment_pair"]
        self.assertTrue(kinds)  # the refusal itself is receipted

    def test_reservation_blocks_withdrawal(self):
        aid, tok = self.account(funds=1000)
        code, r = self.record(aid, obligation=800)
        self.assertEqual(code, 201, r)
        self.assertEqual(r["obligation"]["funding_status"],
                         "FUNDED")
        code, r = self.svc.do_account_withdraw({
            "account_id": aid, "token": tok, "amount_cents": 300})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"], "funds_uncommitted")
        code, r = self.svc.do_account_withdraw({
            "account_id": aid, "token": tok, "amount_cents": 200})
        self.assertEqual(code, 200, r)

    def test_unknown_account_and_obligation(self):
        code, r = self.svc.do_service_payment({
            "account_id": "ACCT-999999-NOPE", "service": "x",
            "external_ref": "y", "items": ITEMS,
            "obligation_cents": 1})
        self.assertEqual(code, 404)
        aid, tok = self.account(funds=1000)
        code, r = self.svc.do_service_payment_settle({
            "account_id": aid, "obligation_id": "SPAY-999999-NOPE",
            "settlement_ref": "z"})
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()
