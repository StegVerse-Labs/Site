#!/usr/bin/env python3
"""Tests for the funding pages (GEN 04 extension, 2026-11-25):
/fund/<brief_id> and /fund-account/<account_id> -- the funding
step contained in the domain window. The pages are pure functions
of the brief/account record + the offer's rails; the payment
recording they drive (POST /deposit, POST /accounts/deposit) is
covered by the GEN 04 suites. Run: python3 -m unittest
test_fund_page -v
"""
import hashlib
import importlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

USDC_ADDR = "0x7721aB66161e60fCcA59CCe2A86817cbdd9b16Be"
USDT_ADDR = "TAfcR4NLCgBFWUC4AjY4kEZShWJWRrmPWv"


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

    def fake_notify(path, payload):
        if path == "/holds":
            return {"delivery_id": "NTF-TEST000001",
                    "state": "PENDING"}
        return {"state": "PENDING", "address_destroyed": True}

    svc.notify_call = fake_notify
    return svc


class T(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lb-fund-")
        self.svc = load_service(self.dir)

    def post_brief(self):
        code, r = self.svc.do_post({
            "client_ref": "specimen-client",
            "matter_class": "filing_review", "jurisdiction": "USPTO",
            "scope_summary": "Nonprovisional conversion review of "
                             "provisional 64/198,910.",
            "fee_cents": 87500,
            "deadline_utc": "2030-01-01T00:00:00Z",
            "required_elements": ["as_filed_application"],
            "deliverable_spec": {
                "acceptance_test": "memorandum against the record",
                "milestones": [{"id": "M1", "title": "Review memo"}]},
            "rail": "usdc"})
        self.assertEqual(code, 201, r)
        return r["brief_id"]

    def test_01_brief_page_carries_both_rails_and_fee(self):
        bid = self.post_brief()
        html = self.svc.fund_page_brief(bid)
        self.assertIsNotNone(html)
        self.assertIn(USDC_ADDR, html)
        self.assertIn(USDT_ADDR, html)
        self.assertIn("875.00", html)
        self.assertIn("/assets/fund.js", html)
        self.assertIn("data-mode='brief'", html)

    def test_02_brief_page_after_deposit_still_renders(self):
        bid = self.post_brief()
        code, r = self.svc.do_deposit(
            {"brief_id": bid, "rail_ref": "0xabc123"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["state"], "OPEN")
        html = self.svc.fund_page_brief(bid)
        self.assertIsNotNone(html)
        self.assertIn(bid, html)

    def test_03_account_page(self):
        code, r = self.svc.do_account_create(
            {"client_ref": "specimen-client"})
        self.assertEqual(code, 201, r)
        html = self.svc.fund_page_account(r["account_id"])
        self.assertIsNotNone(html)
        self.assertIn(USDC_ADDR, html)
        self.assertIn("data-mode='account'", html)

    def test_04_unknown_ids_return_none(self):
        self.assertIsNone(self.svc.fund_page_brief("LB-999999-NOPE"))
        self.assertIsNone(
            self.svc.fund_page_account("ACCT-999999-NOPE"))

    def test_06_brief_deposit_with_email_option(self):
        bid = self.post_brief()
        code, r = self.svc.do_deposit({
            "brief_id": bid, "rail_ref": "0xabc123",
            "notify_email": "client@example.com"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["email_notification"]["funded_state"],
                         "PENDING")
        self.assertEqual(
            r["email_notification"]["email_fee_cents"], 100)
        brief = self.svc.load_brief(bid)
        self.assertEqual(brief["notify_delivery_id"],
                         "NTF-TEST000001")
        self.assertEqual(brief["email_fee_cents"], 100)
        ok, div = self.svc.CHAIN.verify()
        self.assertTrue(ok, div)
        # the address itself is nowhere in the service's records
        self.assertNotIn("client@example.com", str(brief))

    def test_07_account_deposit_email_gate_is_the_deposit(self):
        code, r = self.svc.do_account_create(
            {"client_ref": "specimen-client"})
        self.assertEqual(code, 201, r)
        aid = r["account_id"]
        code, r = self.svc.do_account_deposit({
            "account_id": aid, "rail": "usdc", "rail_ref": "dep-9",
            "amount_cents": 5000,
            "notify_email": "client@example.com"})
        self.assertEqual(code, 200, r)
        self.assertTrue(
            r["email_notification"]["address_destroyed"])
        ok, div = self.svc.CHAIN.verify()
        self.assertTrue(ok, div)

    def test_05_fund_js_asset(self):
        self.assertIn("/deposit", self.svc.FUND_JS)
        self.assertIn("/accounts/deposit", self.svc.FUND_JS)
        self.assertIn("capability_token", self.svc.FUND_JS)


if __name__ == "__main__":
    unittest.main(verbosity=1)
