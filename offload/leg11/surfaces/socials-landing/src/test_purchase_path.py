#!/usr/bin/env python3
"""Tests for the public purchase path: verified payment proofs,
one-pack-per-proof, pack-token spending, I5 refusal, pricing page.
Chain reads are mocked at purchase_verify.FETCH — no live rails, no
real funds, no platform posts (the poster is stubbed).
Run standalone: python3 test_purchase_path.py"""
import hashlib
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


def eval_pair(pair_id, value=2_500_000, payer=BUYER, settled=True):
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


def chain4_doc(txid=TXID, amount=2_500_000, payer="TBuyerAddress"):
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
    """purchase_verify.FETCH replacement keyed by URL substring."""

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


class TestPurchasePath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["SOCIALS_STATE"] = self.tmp
        pricing = {
            "schedule": "SOCIALS-PRICE-01", "expiry_days": 90,
            "counting_rule": "one publication counts once",
            "platform_rules_term": "subject to platform rules",
            "introductory": {"tier": "I0", "name": "Introductory",
                             "posts_per_month": 0, "price_usd": 0.0},
            "packs": [
                {"tier": "I1", "name": "Illustrative", "posts": 5,
                 "rate_usd_per_post": 0.50},
                {"tier": "I2", "name": "Illustrious", "posts": 20,
                 "rate_usd_per_post": 0.45}],
            "developer": {"tier": "I5", "name": "Industrial",
                          "minimum_purchase_usd": 500, "window_days": 90,
                          "rate_usd_per_event": 0.15,
                          "rate_floor_usd_per_event": 0.10}}
        with open(os.path.join(self.tmp, "price_schedule.json"), "w") as f:
            json.dump(pricing, f)
        with open(os.path.join(self.tmp, "standing_terms.json"), "w") as f:
            json.dump({"terms_version": "TERMS-v1",
                       "footer": "— via StegVerse Socials"}, f)
        with open(os.path.join(self.tmp, "posting_token.txt"), "w") as f:
            f.write("OPERATOR-TOKEN")
        import receipts as rc
        importlib.reload(rc)
        import purchase_verify as pv
        importlib.reload(pv)
        import socials_landing as sl
        importlib.reload(sl)
        self.rc, self.pv, self.sl = rc, pv, sl
        self.fx = Fixture()
        pv.FETCH = self.fx
        # never post to a platform from a test
        sl._poster = lambda receipt, pkg: []
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), sl.Handler)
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

    def buy_i1_8374(self, pair_id="PAIR-000777"):
        self.fx.routes["export.ndjson"] = ndjson(eval_pair(pair_id))
        return self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": pair_id}})

    # -- proof verification gates --

    def test_unverifiable_proof_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000001"))
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": "PAIR-404404"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["disposition"], "FAIL_CLOSED")
        self.assertEqual(out["failure_code"], "PAYMENT_PAIR_NOT_FOUND")
        self.assertEqual(self.rc.load_purchases(), [])

    def test_rail_unreachable_fails_closed(self):
        self.fx.down = True
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"],
                         "PAYMENT_EVIDENCE_UNAVAILABLE")
        self.assertEqual(self.rc.load_purchases(), [])

    def test_unsettled_pair_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777", settled=False))
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_NOT_SETTLED")

    def test_amount_short_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777", value=1_000_000))  # $1.00 < $2.50
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_AMOUNT_SHORT")

    def test_operator_payer_fails_closed(self):
        self.fx.routes["export.ndjson"] = ndjson(
            eval_pair("PAIR-000777", payer=OPERATOR))
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "8374", "pair_id": "PAIR-000777"}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_PAYER_IS_OPERATOR")

    def test_caller_asserted_ref_buys_nothing(self):
        code, out = self.call("POST", "/purchase", {
            "tier": "I1", "payment_ref": "I-swear-I-paid"})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_PROOF_MALFORMED")
        self.assertEqual(self.rc.load_purchases(), [])

    # -- verified purchase + replay --

    def test_verified_proof_mints_exactly_one_pack(self):
        code, out = self.buy_i1_8374()
        self.assertEqual(code, 200)
        self.assertEqual(out["disposition"], "ALLOW")
        self.assertEqual(out["pack"]["posts"], 5)
        self.assertTrue(out["pack_token"])
        packs = self.sl.load_packs()
        self.assertEqual(len(packs), 1)
        # only the hash is stored, never the token
        self.assertNotIn(out["pack_token"], json.dumps(packs))
        self.assertEqual(
            packs[0]["token_sha256"],
            hashlib.sha256(out["pack_token"].encode()).hexdigest())
        self.assertEqual(len(self.rc.load_purchases()), 1)

    def test_replayed_proof_rejected(self):
        code, _ = self.buy_i1_8374()
        self.assertEqual(code, 200)
        code, out = self.buy_i1_8374()
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PROOF_ALREADY_CONSUMED")
        self.assertEqual(len(self.sl.load_packs()), 1)
        self.assertEqual(len(self.rc.load_purchases()), 1)

    def test_4lph4_proof_mints_pack(self):
        self.fx.routes["chain4.json"] = chain4_doc()
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "4lph4", "txid": TXID}})
        self.assertEqual(code, 200)
        self.assertEqual(out["payment_evidence"]["rail"], "4lph4")
        self.assertTrue(out["payment_evidence"]
                        ["settlement_corroborated"])

    def test_4lph4_unknown_txid_fails_closed(self):
        self.fx.routes["chain4.json"] = chain4_doc()
        code, out = self.call("POST", "/purchase", {
            "tier": "I1",
            "payment_proof": {"rail": "4lph4", "txid": "b" * 64}})
        self.assertEqual(code, 422)
        self.assertEqual(out["failure_code"], "PAYMENT_TXID_NOT_FOUND")

    # -- pack token spending --

    def test_pack_token_spends_and_decrements(self):
        _, out = self.buy_i1_8374()
        token = out["pack_token"]
        code, res = self.call("POST", "/post-pack",
                              {"text": "A buyer's first post."},
                              {"X-Pack-Token": token})
        self.assertEqual(code, 200)
        self.assertEqual(res["disposition"], "ALLOW")
        self.assertEqual(res["credits_remaining"], 4)
        pack = self.sl.load_packs()[0]
        self.assertEqual(self.sl.pack_remaining(pack), 4)
        receipt = self.rc.load_receipts()[0]
        self.assertEqual(receipt["receipt_ref"], res["receipt_ref"])
        self.assertEqual(receipt["funding"]["source"], "pack")
        # a bad token spends nothing
        code, res = self.call("POST", "/post-pack",
                              {"text": "forged"},
                              {"X-Pack-Token": "not-a-token"})
        self.assertEqual(code, 403)
        self.assertEqual(res["failure_code"], "PACK_TOKEN_INVALID")
        self.assertEqual(self.sl.pack_remaining(pack), 4)

    # -- I5 + I0 are not self-serve --

    def test_i5_refused_self_serve(self):
        for body in ({"tier": "I5"}, {"kind": "developer",
                                      "amount_usd": 500}):
            code, out = self.call("POST", "/purchase", body)
            self.assertEqual(code, 422)
            self.assertEqual(out["disposition"], "NON-ALLOW")
            self.assertEqual(out["failure_code"], "I5_NOT_SELF_SERVE")
        self.assertEqual(self.rc.load_purchases(), [])

    # -- pricing surface + 402 pointer --

    def test_pricing_page_serves_schedule(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/pricing")
        with urllib.request.urlopen(req, timeout=10) as r:
            page = r.read().decode()
        self.assertIn("SOCIALS-PRICE-01", page)
        self.assertIn("I1", page)
        self.assertIn("$2.50", page)
        self.assertIn("by arrangement only", page)

    def test_schedule_402_points_at_live_pricing(self):
        # fixture standing: I0 allowance is 0/month, no lots -> 402
        code, out = self.call("POST", "/schedule", {
            "text": "queued", "scheduled_for": "2999-01-01T00:00:00+00:00"},
            {"X-Posting-Token": "OPERATOR-TOKEN"})
        self.assertEqual(code, 402)
        self.assertEqual(out["pricing"],
                         "https://socials.stegverse.com/pricing")

    def test_operator_routes_still_gated(self):
        code, out = self.call("POST", "/schedule", {
            "text": "x", "scheduled_for": "2999-01-01T00:00:00+00:00"})
        self.assertEqual(code, 403)
        self.assertEqual(out["error"], "posting token required")


if __name__ == "__main__":
    unittest.main(verbosity=2)
