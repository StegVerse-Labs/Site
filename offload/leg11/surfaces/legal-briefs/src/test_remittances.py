#!/usr/bin/env python3
"""Tests for the remittance layer (the remittance rule, design
addendum 2026-11-25 17:26-17:34 CST): vendor registry,
CONVERT-v1, and the confirmation-bound remittance flow over
service-payment obligations.

unittest-style (no pytest in the VM). The service is imported
against a throwaway LB_STATE, following test_service_payments.py.
Run: python3 -m unittest test_remittances -v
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
REF = "SVM-000888-REMIT-SPECIMEN"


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
        self.dir = tempfile.mkdtemp(prefix="lb-remit-test-")
        self.svc = load_service(self.dir)

    def account(self, funds=100000):
        code, r = self.svc.do_account_create(
            {"client_ref": "StegVerse LLC"})
        self.assertEqual(code, 201, r)
        aid = r["account_id"]
        if funds:
            code, r2 = self.svc.do_account_deposit({
                "account_id": aid, "rail": "usdc",
                "rail_ref": "dep-1", "amount_cents": funds})
            self.assertEqual(code, 200, r2)
        return aid

    def obligation(self, aid, ref=REF):
        code, r = self.svc.do_service_payment({
            "account_id": aid, "service": "stegverse-mail",
            "external_ref": ref, "items": ITEMS,
            "obligation_cents": OBLIGATION})
        self.assertEqual(code, 201, r)
        return r["obligation_id"]

    def vendor(self, accepted, vendor_id=None, name="Vendor"):
        body = {"name": name, "kind": "print_induction",
                "accepted_assets": accepted,
                "confirmation": "operator record"}
        if vendor_id:
            body["vendor_id"] = vendor_id
        code, r = self.svc.do_vendor_create(body)
        self.assertEqual(code, 201, r)
        return r["vendor_id"]

    def rate(self, pair, rate):
        code, r = self.svc.do_remittance_rate_create(
            {"pair": pair, "rate": rate, "source": "operator"})
        self.assertEqual(code, 201, r)
        return r["rate_id"]

    def view(self, aid):
        return self.svc.account_view(self.svc.load_account(aid))

    def obligation_record(self, aid, obligation_id):
        for o in self.view(aid)["service_obligations"]:
            if o["obligation_id"] == obligation_id:
                return o
        return None


class TestHeldAssetCycle(Base):
    def test_usdc_vendor_full_cycle_zero_conversion(self):
        aid = self.account()
        oid = self.obligation(aid)
        vid = self.vendor([{"asset": "USDC", "network": "base"}])
        code, r = self.svc.do_remittance_create({
            "obligation_id": oid, "vendor_id": vid,
            "held_asset": "USDC", "held_network": "base"})
        self.assertEqual(code, 201, r)
        rem = r["remittance"]
        self.assertEqual(rem["state"],
                         "AWAITING_VENDOR_CONFIRMATION")
        instr = r["instruction"]
        self.assertEqual(instr["function_version"], "CONVERT-v1")
        self.assertEqual(instr["branch"], "held_asset")
        self.assertEqual(instr["pay_asset"], "USDC")
        self.assertEqual(instr["pay_amount_cents"], OBLIGATION)
        self.assertIsNone(instr["conversion"])
        self.assertEqual(instr["conversion_cost_cents"], 0)
        self.assertEqual(instr["total_remittance_cost_cents"], 0)
        rid = r["remittance_id"]
        # Confirm: the instruction freezes.
        code, r = self.svc.do_remittance_confirm(
            rid, {"confirmation_ref": "vendor-conf-1"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["remittance"]["state"], "CONFIRMED")
        self.assertEqual(r["frozen_instruction"]["pay_asset"],
                         "USDC")
        self.assertIsNone(r["conversion_pair"])
        # Settle: the obligation settles through the existing
        # service-payments path and draws its funded amount.
        code, r = self.svc.do_remittance_settle(
            rid, {"remittance_ref": "0xabc123"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["remittance"]["state"], "SETTLED")
        ob = self.obligation_record(aid, oid)
        self.assertEqual(ob["status"], "SETTLED")
        self.assertEqual(ob["settled_pay_asset"], "USDC")
        self.assertEqual(ob["settled_pay_amount_cents"], OBLIGATION)
        self.assertEqual(self.view(aid)["funds_cents"],
                         100000 - OBLIGATION)
        ok, div = self.svc.CHAIN.verify()
        self.assertTrue(ok, div)


class TestConversionPath(Base):
    def test_usd_only_vendor_converts_at_quoted_rate(self):
        aid = self.account()
        oid = self.obligation(aid)
        self.rate("USDC/USD", 0.99)
        vid = self.vendor([{"asset": "USD", "network": "ACH"}])
        code, r = self.svc.do_remittance_create({
            "obligation_id": oid, "vendor_id": vid,
            "held_asset": "USDC"})
        self.assertEqual(code, 201, r)
        instr = r["instruction"]
        self.assertEqual(instr["branch"], "conversion")
        self.assertEqual(instr["pay_asset"], "USD")
        # 1090 * 0.99 = 1079.1 -> 1079; conversion cost 11.
        self.assertEqual(instr["pay_amount_cents"], 1079)
        self.assertEqual(instr["conversion"]["rate"], 0.99)
        self.assertEqual(instr["conversion_cost_cents"], 11)
        rid = r["remittance_id"]
        code, r = self.svc.do_remittance_confirm(
            rid, {"confirmation_ref": "induction-record-1"})
        self.assertEqual(code, 200, r)
        self.assertIsNotNone(r["conversion_pair"])
        # The conversion is its own ledger entry.
        conv_entries = [e for e in self.svc.CHAIN.entries()
                        if e.get("kind") == "conversion_pair"
                        and e.get("side") == "service"]
        self.assertEqual(len(conv_entries), 1)
        ce = conv_entries[0]
        self.assertEqual(ce["pair"], "USDC/USD")
        self.assertEqual(ce["rate"], 0.99)
        self.assertEqual(ce["from_amount_cents"], OBLIGATION)
        self.assertEqual(ce["to_amount_cents"], 1079)
        self.assertEqual(ce["conversion_cost_cents"], 11)
        code, r = self.svc.do_remittance_settle(
            rid, {"remittance_ref": "ach-ref-9"})
        self.assertEqual(code, 200, r)
        ob = self.obligation_record(aid, oid)
        self.assertEqual(ob["status"], "SETTLED")
        # The obligation settles at the CONVERTED amount.
        self.assertEqual(ob["settled_pay_asset"], "USD")
        self.assertEqual(ob["settled_pay_amount_cents"], 1079)
        ok, div = self.svc.CHAIN.verify()
        self.assertTrue(ok, div)


class TestStateDiscipline(Base):
    def test_settle_before_confirm_refused_and_receipted(self):
        aid = self.account()
        oid = self.obligation(aid)
        vid = self.vendor([{"asset": "USDC"}])
        code, r = self.svc.do_remittance_create({
            "obligation_id": oid, "vendor_id": vid,
            "held_asset": "USDC"})
        self.assertEqual(code, 201, r)
        rid = r["remittance_id"]
        code, r = self.svc.do_remittance_settle(
            rid, {"remittance_ref": "too-early"})
        self.assertEqual(code, 409, r)
        self.assertEqual(r["failed_predicate"],
                         "vendor_confirmation_required")
        # The refusal is itself a receipted NON-ALLOW pair.
        refusals = [e for e in self.svc.CHAIN.entries()
                    if e.get("kind") == "remittance_settled_pair"
                    and e.get("disposition") == "NON-ALLOW"]
        self.assertEqual(len(refusals), 2)
        rem = self.svc.load_remittance(rid)
        self.assertEqual(rem["state"],
                         "AWAITING_VENDOR_CONFIRMATION")
        ob = self.obligation_record(aid, oid)
        self.assertEqual(ob["status"], "RECORDED")

    def test_confirm_freezes_instruction_against_rate_change(self):
        aid = self.account()
        oid = self.obligation(aid)
        self.rate("USDC/USD", 1.0)
        vid = self.vendor([{"asset": "USD"}])
        code, r = self.svc.do_remittance_create({
            "obligation_id": oid, "vendor_id": vid,
            "held_asset": "USDC"})
        self.assertEqual(code, 201, r)
        rid = r["remittance_id"]
        code, r = self.svc.do_remittance_confirm(
            rid, {"confirmation_ref": "conf-freeze"})
        self.assertEqual(code, 200, r)
        self.assertEqual(
            r["frozen_instruction"]["pay_amount_cents"], OBLIGATION)
        # A new operator quote lands AFTER the freeze...
        self.rate("USDC/USD", 0.50)
        # ...the frozen instruction does not move...
        rem = self.svc.load_remittance(rid)
        frozen = rem["frozen_instruction"]
        self.assertEqual(frozen["pay_amount_cents"], OBLIGATION)
        self.assertEqual(frozen["conversion"]["rate"], 1.0)
        # ...while a fresh route computation sees the new rate,
        # proving the freeze is what held the instruction.
        code, r = self.svc.remittance_cost(vid, OBLIGATION, "USDC")
        self.assertEqual(code, 200, r)
        self.assertEqual(r["instruction"]["pay_amount_cents"], 545)


class TestSelectionFactor(Base):
    def test_usdc_vendor_cheaper_by_exactly_conversion_cost(self):
        self.rate("USDC/USD", 0.99)
        vid_a = self.vendor([{"asset": "USDC", "network": "base"}],
                            name="Crypto-native printer")
        vid_b = self.vendor([{"asset": "USD", "network": "ACH"}],
                            name="Dollar-only printer")
        code, ra = self.svc.remittance_cost(vid_a, OBLIGATION,
                                            "USDC")
        self.assertEqual(code, 200, ra)
        code, rb = self.svc.remittance_cost(vid_b, OBLIGATION,
                                            "USDC")
        self.assertEqual(code, 200, rb)
        cost_a = ra["total_remittance_cost_cents"]
        cost_b = rb["total_remittance_cost_cents"]
        conv_cost = rb["instruction"]["conversion_cost_cents"]
        self.assertEqual(conv_cost, 11)
        self.assertEqual(cost_a, 0)
        self.assertEqual(cost_b - cost_a, conv_cost)


class TestRegistryValidation(Base):
    def test_vendor_validation_and_rate_validation(self):
        code, r = self.svc.do_vendor_create({
            "name": "", "kind": "print_induction",
            "accepted_assets": [{"asset": "USDC"}],
            "confirmation": "x"})
        self.assertEqual(code, 422, r)
        self.assertEqual(r["failed_predicate"], "name_present")
        code, r = self.svc.do_vendor_create({
            "name": "Bad Asset", "kind": "print_induction",
            "accepted_assets": [{"asset": "BTC"}],
            "confirmation": "x"})
        self.assertEqual(code, 422, r)
        self.assertEqual(r["failed_predicate"],
                         "accepted_assets_valid")
        code, r = self.svc.do_remittance_rate_create(
            {"pair": "USDC/EUR", "rate": 1.0, "source": "operator"})
        self.assertEqual(code, 422, r)
        self.assertEqual(r["failed_predicate"], "pair_valid")
        ok, div = self.svc.CHAIN.verify()
        self.assertTrue(ok, div)


if __name__ == "__main__":
    unittest.main()
