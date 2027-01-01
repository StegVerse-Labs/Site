#!/usr/bin/env python3
"""Tests for the suite intake + collection path: the offer of
record, the 402 challenge, verified-payment intakes, replay
refusal, wrong-amount refusal, fail-closed six-field predicates.
Chain reads are mocked at payment_verify.FETCH — no live rails, no
real funds. Run standalone: python3 test_suite_intake.py"""
import importlib
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OPERATOR = "0xf6a1533FF7351Ad8247579903E2B2AEdC823D5d4"
BUYER = "0x1111111111111111111111111111111111111111"
RECEPTOR8374 = "0x7721aB66161e60fCcA59CCe2A86817cbdd9b16Be"
TXID = "a" * 64
REGULAR_MICRO = 150_000_000   # $150.00 first month
STUDENT_MICRO = 100_000_000   # $100.00 first month
CONTACT = "buyer@example.com / 1 Main St"


def eval_pair(pair_id, value=REGULAR_MICRO, payer=BUYER, settled=True):
    contents = [{
        "pair_id": pair_id, "pair_class": "EVALUATION",
        "disposition": "ALLOW", "index_in_pair": 0,
        "crossing": {"counterparty": payer, "tier": "full-evaluation"},
        "payment": {"signature_verified": True,
                    "value_micro_usdc": value,
                    "required_micro_usdc": value,
                    "from": payer, "payTo": RECEPTOR8374,
                    "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
                    "network": "eip155:8453"}}]
    if settled:
        contents.append({
            "pair_id": "PAIR-999999", "pair_class": "SETTLEMENT",
            "disposition": "SETTLEMENT_RESUBMISSION",
            "settles_pair_id": pair_id,
            "settlement": {"status": "SETTLED"}})
    return contents


def ndjson(contents):
    return "\n".join(json.dumps({"content": c, "hash": "x", "i": 0,
                                 "prev": "y"}) for c in contents).encode()


def chain4_doc(txid=TXID, amount=REGULAR_MICRO, payer="TBuyerAddress"):
    return json.dumps({
        "verdict": "MATCH", "entries": 3, "pairs": 1,
        "terminal_anchor": "z",
        "segment": [
            {"kind": "PAIR_A", "pair_id": "4LPH4-CROSSING-0001",
             "body": {"payment_txid": txid,
                      "receptor_address": "TAfcR4NLCgBFWUC4AjY4kEZShWJWRrmPWv",
                      "amount_base_units": amount, "tier": "receipt"}},
            {"kind": "PAIR_B", "pair_id": "4LPH4-CROSSING-0001",
             "body": {"disposition": "ALLOW", "payment_txid": txid,
                      "payment": {"payer": payer,
                                  "amount_base_units": amount}}},
            {"kind": "SETTLEMENT", "pair_id": None,
             "body": {"txid": txid, "state": "SETTLED",
                      "receipt_result": "SUCCESS",
                      "usdt_transfer_events": [
                          {"amount_base": amount,
                           "to": "TAfcR4NLCgBFWUC4AjY4kEZShWJWRrmPWv"}]}},
        ]}).encode()


class Fixture:
    """payment_verify.FETCH replacement keyed by URL substring."""

    def __init__(self):
        self.routes = {}
        self.down = False

    def __call__(self, url):
        if self.down:
            raise OSError("rail down (fixture)")
        for key, data in self.routes.items():
            if key in url:
                return data
        raise OSError(f"no fixture route for {url}")


SIX = ("failure_code", "failed_predicate",
       "required_evidence_or_repair", "retry_entrypoint",
       "owning_goal", "next_attempt")


class TestSuiteIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["SUITE_INTAKE_STATE"] = self.tmp
        import payment_verify as pv
        importlib.reload(pv)
        import suite_intake as si
        importlib.reload(si)
        self.pv, self.si = pv, si
        self.fx = Fixture()
        pv.FETCH = self.fx
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), si.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.pv.FETCH = None

    def call(self, method, path, body=None, headers=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json",
                     **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw or b"{}")
            except ValueError:
                return e.code, {"raw": raw.decode("utf-8", "replace")}

    def order_8374(self, pair_id="PAIR-000777", tier="regular",
                   value=REGULAR_MICRO):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair(pair_id, value=value))
        return self.call("POST", "/suite/order", {
            "tier": tier, "contact": CONTACT,
            "payment_proof": {"rail": "8374", "pair_id": pair_id}})

    def assert_sixfield(self, out):
        for k in SIX:
            self.assertIn(k, out)
            self.assertTrue(out[k])

    # -- offer + health --

    def test_offer_serves_prices_of_record(self):
        code, out = self.call("GET", "/offer")
        self.assertEqual(code, 200)
        self.assertEqual(out["schedule"], "PRICE SCHEDULE 01")
        tiers = {t["tier"]: t for t in out["tiers"]}
        self.assertEqual(tiers["regular"]["price_usd"], 150.00)
        self.assertEqual(tiers["student"]["price_usd"], 100.00)
        self.assertTrue(
            tiers["regular"]["first_month_payable_at_order"])

    def test_health(self):
        code, out = self.call("GET", "/health")
        self.assertEqual(code, 200)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["service"], "suite-intake")

    # -- the 402 challenge --

    def test_order_without_proof_issues_402_challenge(self):
        code, out = self.call("POST", "/suite/order",
                              {"tier": "regular", "contact": CONTACT})
        self.assertEqual(code, 402)
        self.assertEqual(out["x402Version"], 1)
        self.assertEqual(out["disposition"], "PAYMENT_REQUIRED")
        rails = {a["rail"]: a for a in out["accepts"]}
        self.assertEqual(rails["8374"]["amount_micro_usdc"],
                         REGULAR_MICRO)
        self.assertEqual(rails["4lph4"]["amount_base_units"],
                         REGULAR_MICRO)
        self.assertEqual(self.si.load_intakes(), [])

    def test_challenge_amount_follows_tier(self):
        code, out = self.call("POST", "/suite/order",
                              {"tier": "student", "contact": CONTACT})
        self.assertEqual(code, 402)
        rails = {a["rail"]: a for a in out["accepts"]}
        self.assertEqual(rails["8374"]["amount_micro_usdc"],
                         STUDENT_MICRO)
        self.assertEqual(out["amount_usd"], 100.00)

    def test_caller_asserted_ref_buys_nothing(self):
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_ref": "I-swear-I-paid"})
        self.assertEqual(code, 422)
        self.assertEqual(out["disposition"], "FAIL_CLOSED")
        self.assertEqual(out["failure_code"],
                         "PAYMENT_PROOF_MALFORMED")
        self.assert_sixfield(out)
        self.assertEqual(self.si.load_intakes(), [])

    # -- proof verification gates --

    def test_unverifiable_proof_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000001"))
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "8374",
                              "pair_id": "PAIR-404404"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["disposition"], "FAIL_CLOSED")
        self.assertEqual(out["failure_code"], "PAYMENT_PAIR_NOT_FOUND")
        self.assert_sixfield(out)
        self.assertEqual(self.si.load_intakes(), [])

    def test_rail_unreachable_fails_closed(self):
        self.fx.down = True
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "8374",
                              "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"],
                         "PAYMENT_EVIDENCE_UNAVAILABLE")
        self.assert_sixfield(out)
        self.assertEqual(self.si.load_intakes(), [])

    def test_unsettled_pair_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777", settled=False))
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "8374",
                              "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_NOT_SETTLED")

    def test_wrong_amount_refused(self):
        code, out = self.order_8374(value=STUDENT_MICRO)  # $100 < $150
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_AMOUNT_SHORT")
        self.assert_sixfield(out)
        self.assertEqual(self.si.load_intakes(), [])
        self.assertEqual(self.si.consumed_proof_keys(), set())

    def test_operator_payer_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777", payer=OPERATOR))
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "8374",
                              "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"],
                         "PAYMENT_PAYER_IS_OPERATOR")

    # -- verified order + replay --

    def test_verified_8374_payment_records_intake(self):
        code, out = self.order_8374()
        self.assertEqual(code, 200)
        self.assertEqual(out["disposition"], "ALLOW")
        receipt = out["receipt"]
        self.assertEqual(receipt["intake_id"], "SUITE-INTAKE-000001")
        self.assertEqual(receipt["tier"], "regular")
        self.assertEqual(receipt["amount_usd"], 150.00)
        self.assertEqual(receipt["payment_evidence"]["rail"], "8374")
        intakes = self.si.load_intakes()
        self.assertEqual(len(intakes), 1)
        self.assertEqual(intakes[0]["contact"], CONTACT)
        self.assertEqual(intakes[0]["payment_proof_key"],
                         "8374:PAIR-000777")
        self.assertEqual(intakes[0]["state"], "INTAKE_RECORDED")
        self.assertEqual(self.si.consumed_proof_keys(),
                         {"8374:PAIR-000777"})

    def test_student_tier_at_student_amount(self):
        code, out = self.order_8374(tier="student",
                                    value=STUDENT_MICRO)
        self.assertEqual(code, 200)
        self.assertEqual(out["receipt"]["amount_usd"], 100.00)

    def test_replayed_proof_rejected(self):
        code, _ = self.order_8374()
        self.assertEqual(code, 200)
        code, out = self.order_8374()
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"],
                         "PROOF_ALREADY_CONSUMED")
        self.assert_sixfield(out)
        self.assertEqual(len(self.si.load_intakes()), 1)

    def test_missing_contact_consumes_nothing(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777"))
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular",
            "payment_proof": {"rail": "8374",
                              "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"],
                         "ORDER_CONTACT_REQUIRED")
        self.assertEqual(self.si.consumed_proof_keys(), set())
        # the same proof still orders once the contact is present
        code, out = self.order_8374()
        self.assertEqual(code, 200)

    def test_4lph4_proof_records_intake(self):
        self.fx.routes["chain4.json"] = chain4_doc()
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "4lph4", "txid": TXID}})
        self.assertEqual(code, 200)
        self.assertEqual(out["receipt"]["payment_evidence"]["rail"],
                         "4lph4")
        self.assertTrue(out["receipt"]["payment_evidence"]
                        ["settlement_corroborated"])
        self.assertEqual(self.si.consumed_proof_keys(),
                         {f"4lph4:{TXID}"})

    def test_4lph4_unknown_txid_fails_closed(self):
        self.fx.routes["chain4.json"] = chain4_doc()
        code, out = self.call("POST", "/suite/order", {
            "tier": "regular", "contact": CONTACT,
            "payment_proof": {"rail": "4lph4", "txid": "b" * 64}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_TXID_NOT_FOUND")
        self.assertEqual(self.si.load_intakes(), [])

    # -- record surface + tier gate --

    def test_intakes_lists_recorded(self):
        code, out = self.call("GET", "/intakes")
        self.assertEqual((code, out["count"]), (200, 0))
        self.order_8374()
        code, out = self.call("GET", "/intakes")
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["intakes"][0]["intake_id"],
                         "SUITE-INTAKE-000001")

    def test_unknown_tier_rejected(self):
        code, out = self.call("POST", "/suite/order", {
            "tier": "platinum", "contact": CONTACT})
        self.assertEqual(code, 400)
        self.assertEqual(self.si.load_intakes(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
