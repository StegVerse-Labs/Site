#!/usr/bin/env python3
"""Tests for the Receipt Mailer: gate-bound custody, hash-only
chain, destruction at the gate. No SMTP is configured in the
test state, so every delivery stands PENDING -- the honest
state the chain must record. Run: python3 -m unittest
test_receipt_mailer -v
"""
import importlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ADDR = "submitter@example.com"


def load_mailer(state_dir):
    os.environ["RM_STATE"] = state_dir
    os.environ["RM_PORT"] = "8897"
    for mod in ("receipt_mailer_service", "chain"):
        sys.modules.pop(mod, None)
    return importlib.import_module("receipt_mailer_service")


class T(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="rm-test-")
        self.svc = load_mailer(self.dir)

    def hold(self):
        code, r = self.svc.do_hold({
            "to": ADDR, "gate_ref": "SVM-TEST-001",
            "subject": "Your Mailed receipt",
            "body": "Order SVM-TEST-001 placed."})
        self.assertEqual(code, 201, r)
        return r["delivery_id"]

    def chain_text(self):
        with open(os.path.join(self.dir, "notify_chain.jsonl")) as f:
            return f.read()

    def test_01_hold_records_pending_and_hash_only(self):
        did = self.hold()
        code, r = self.svc.do_hold({"to": "not-an-email",
                                    "gate_ref": "X", "body": "b"})
        self.assertEqual(code, 422)
        holds = self.svc.load_holds()
        self.assertIn(did, holds)
        self.assertEqual(holds[did]["stages"]["submission"], "PENDING")
        text = self.chain_text()
        self.assertNotIn(ADDR, text)
        self.assertIn(holds[did]["email_sha256"], text)

    def test_02_notify_then_complete_destroys(self):
        did = self.hold()
        code, r = self.svc.do_notify(did, {
            "stage": "funded", "subject": "Funded",
            "body": "Your order is funded."})
        self.assertEqual(code, 200, r)
        code, r = self.svc.do_complete(did, {
            "subject": "Complete", "body": "Delivered."})
        self.assertEqual(code, 200, r)
        self.assertTrue(r["address_destroyed"])
        # the address is gone from every resting place
        self.assertNotIn(did, self.svc.load_holds())
        self.assertFalse(os.path.exists(
            os.path.join(self.dir, "pending", did + ".json")))
        with open(os.path.join(self.dir, "holds.json")) as f:
            self.assertNotIn(ADDR, f.read())
        # and the destruction is on the chain, naming the gate
        text = self.chain_text()
        self.assertIn("address_destroyed", text)
        self.assertIn("gate_complete", text)
        self.assertIn("SVM-TEST-001", text)
        self.assertNotIn(ADDR, text)
        # a destroyed hold refuses further use
        code, r = self.svc.do_notify(did, {"stage": "funded",
                                           "body": "x"})
        self.assertEqual(code, 404)
        ok = self.svc.CHAIN.replay()
        self.assertEqual(ok["verdict"], "MATCH")

    def test_04_raw_password_config_is_out_of_custody(self):
        # The requirement: a credential resting in a component's
        # config is out-of-custody by definition; the mailer
        # refuses it and records the delivery OUT_OF_CUSTODY.
        d = tempfile.mkdtemp(prefix="rm-test-ooc-")
        with open(os.path.join(d, "smtp.json"), "w") as f:
            json.dump({"host": "smtp.example.com", "port": 587,
                       "user": "receipts@stegverse.org",
                       "from_addr": "receipts@stegverse.org",
                       "password": "should-never-be-used"}, f)
        svc = load_mailer(d)
        code, r = svc.do_hold({"to": ADDR, "gate_ref": "G-OOC",
                               "subject": "s", "body": "b"})
        self.assertEqual(code, 201, r)
        self.assertEqual(r["state"], "OUT_OF_CUSTODY")
        with open(os.path.join(d, "notify_chain.jsonl")) as f:
            self.assertIn("OUT_OF_CUSTODY", f.read())

    def test_05_credential_ref_without_release_route_pends(self):
        d = tempfile.mkdtemp(prefix="rm-test-ref-")
        with open(os.path.join(d, "smtp.json"), "w") as f:
            json.dump({"host": "smtp.office365.com", "port": 587,
                       "user": "stegverse@stegverse.org",
                       "from_addr": "stegverse@stegverse.org",
                       "credential_ref": "SKAP://ecosystem/smtp/"
                                         "stegverse-mailbox"}, f)
        os.environ.pop("SKAP_RELEASE_URL", None)
        svc = load_mailer(d)
        code, r = svc.do_hold({"to": ADDR, "gate_ref": "G-REF",
                               "subject": "s", "body": "b"})
        self.assertEqual(code, 201, r)
        self.assertEqual(r["state"], "PENDING")

    def test_03_cancel_destroys_without_completion(self):
        did = self.hold()
        code, r = self.svc.do_cancel(did)
        self.assertEqual(code, 200, r)
        self.assertNotIn(did, self.svc.load_holds())
        self.assertIn("transaction_closed", self.chain_text())


if __name__ == "__main__":
    unittest.main(verbosity=1)
