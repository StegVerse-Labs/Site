#!/usr/bin/env python3
"""MailHub GEN 01 tests: unconditional ingress, lane offers
under the action-window contract, PROOF-v1 composition,
DISPATCH-v1, and DESTINATION-BOUND PAYMENT end to end.

unittest-style (no pytest in the VM). Spins up THROWAWAY
instances of all three services on test ports -- the Legal
Briefs ledger, Mailed, and the hub -- in the sibling pattern
(test_ledger_accounting.py), and carries submissions across
the HTTP surfaces. The live services are never touched.

Run: python3 -m unittest test_mailhub -v
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LB_DIR = os.path.join(HERE, "..", "legal-briefs")
MAIL_DIR = os.path.join(HERE, "..", "stegverse-mail")
LB_PORT = 8892
MAIL_PORT = 8893
HUB_PORT = 8894
LB = "http://127.0.0.1:%d" % LB_PORT
MAIL = "http://127.0.0.1:%d" % MAIL_PORT
HUB = "http://127.0.0.1:%d" % HUB_PORT

SENDER = {"name": "Rigel Randolph",
          "address": {"line1": "124 Chattanooga Ct", "line2": "",
                      "city": "Belton", "state": "TX",
                      "zip": "76513"},
          "country": "US"}
RECIP_US = {"name": "A. Recipient",
            "address": {"line1": "1 University Way", "line2": "",
                        "city": "Lubbock", "state": "TX",
                        "zip": "79409"},
            "country": "US"}
RECIP_CA = {"name": "C. Recipient",
            "address": {"line1": "1 King St W", "line2": "",
                        "city": "Toronto", "state": "ON",
                        "zip": "M5H 1A1"},
            "country": "CA"}


def req(base, method, path, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request(base + path, data=data,
                               headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status, json.loads(
                resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def wait_health(base, service, tries=75):
    for _ in range(tries):
        try:
            code, r = req(base, "GET", "/health")
            if code == 200 and r.get("service") == service:
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def submit(recipient, tier, piece_type="letter"):
    return req(HUB, "POST", "/submit", {
        "sender": SENDER, "recipient": recipient,
        "piece": {"type": piece_type, "weight_oz": 1},
        "proof_tier": tier, "purpose": "test submission"})


def offer(resp, lane):
    return [o for o in resp["offers"] if o["lane"] == lane][0]


def hub_obligation(account_id, submission_id):
    code, view = req(LB, "GET", "/accounts/" + account_id)
    assert code == 200, view
    for o in view.get("service_obligations", []):
        if o.get("service") == "mailhub" and \
                o.get("external_ref") == submission_id:
            return o
    return None


class TestMailHub(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mailhub-test-")
        cls.procs = []

        def launch(argv, cwd, env_extra):
            env = dict(os.environ)
            env.update(env_extra)
            env.pop("LISTEN_FDS", None)
            p = subprocess.Popen(argv, cwd=cwd, env=env,
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            cls.procs.append(p)
            return p

        launch([sys.executable,
                os.path.join(LB_DIR, "legal_briefs_service.py")],
               LB_DIR, {"LB_PORT": str(LB_PORT),
                        "LB_STATE": os.path.join(cls.tmp,
                                                 "lb-state")})
        if not wait_health(LB, "legal-briefs"):
            raise RuntimeError("ledger instance did not come up")
        # Mailed's own operations account on the throwaway
        # ledger (its accounting is best-effort either way).
        code, r = req(LB, "POST", "/accounts",
                      {"client_ref": "StegVerse LLC"})
        assert code == 201, r
        mail_acct = r["account_id"]
        launch([sys.executable,
                os.path.join(MAIL_DIR, "mail_service.py")],
               MAIL_DIR, {"SVMAIL_PORT": str(MAIL_PORT),
                          "SVMAIL_STATE": os.path.join(
                              cls.tmp, "mail-state"),
                          "SVMAIL_LEDGER_URL": LB,
                          "SVMAIL_LEDGER_ACCOUNT": mail_acct})
        if not wait_health(MAIL, "stegverse-mail"):
            raise RuntimeError("mail instance did not come up")
        launch([sys.executable,
                os.path.join(HERE, "mailhub_service.py")],
               HERE, {"MAILHUB_PORT": str(HUB_PORT),
                      "MAILHUB_STATE": os.path.join(
                          cls.tmp, "hub-state"),
                      "MAILHUB_MAIL_URL": MAIL,
                      "MAILHUB_LEDGER_URL": LB})
        if not wait_health(HUB, "mailhub"):
            raise RuntimeError("hub instance did not come up")

    @classmethod
    def tearDownClass(cls):
        for p in cls.procs:
            p.terminate()
        for p in cls.procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()

    # -- ingress + offers -------------------------------------

    def test_international_ingress_offers(self):
        code, r = submit(RECIP_CA, "scan")
        self.assertEqual(code, 201)  # nothing refused at the door
        usps = offer(r, "usps")
        self.assertEqual(usps["status"], "NON-ALLOW")
        self.assertEqual(usps["failed_predicate"],
                         "destination_not_performed")
        self.assertIn("no performing lane for destination yet",
                      usps["reason"])
        courier = offer(r, "courier")
        self.assertEqual(courier["status"],
                         "DECLARED_UNAVAILABLE")
        self.assertNotIn("price_cents", courier)
        self.assertNotIn("action_window", courier)
        self.assertIn("certified mail",
                      courier["contract"]["legal_standing"])
        self.assertIsNone(r["recommended_lane"])

    def test_domestic_scan_allow_with_action_window(self):
        code, r = submit(RECIP_US, "scan")
        self.assertEqual(code, 201)
        usps = offer(r, "usps")
        self.assertEqual(usps["status"], "ALLOW")
        self.assertEqual(usps["mail_class"], "certified")
        self.assertEqual(usps["price_cents"], 1100)
        self.assertIn("tracking", usps["proof_statement"])
        w = usps["action_window"]
        for k in ("submitted_at", "cutoff_local", "made_cutoff",
                  "expected_action", "next_open_window"):
            self.assertIn(k, w)
        self.assertEqual(r["recommended_lane"], "usps")

    def test_domestic_signature_composition(self):
        code, r = submit(RECIP_US, "signature")
        self.assertEqual(code, 201)
        usps = offer(r, "usps")
        self.assertEqual(usps["status"], "ALLOW")
        self.assertEqual(usps["mail_class"], "certified_rr")
        self.assertEqual(usps["price_cents"], 1400)
        bd = usps["price_breakdown"]
        # PROOF-v1 calibration identity: letter base 300 +
        # signature surcharge 1100 = certified_rr base 1400.
        self.assertEqual(bd["base_carriage_cents"], 300)
        self.assertEqual(bd["proof_v1_surcharge_cents"], 1100)
        self.assertEqual(
            bd["base_carriage_cents"]
            + bd["proof_v1_surcharge_cents"],
            bd["performing_class_base_cents"])
        self.assertEqual(bd["price_cents"], 1400)
        self.assertIn("a hand took the piece",
                      usps["proof_statement"])

    def test_domestic_photo_no_performable_lane(self):
        code, r = submit(RECIP_US, "photo")
        self.assertEqual(code, 201)
        usps = offer(r, "usps")
        self.assertEqual(usps["status"], "NON-ALLOW")
        self.assertEqual(usps["failed_predicate"],
                         "proof_tier_not_performable")
        sid = r["submission_id"]
        code, d = req(HUB, "POST", "/dispatch",
                      {"submission_id": sid})
        self.assertEqual(code, 422)
        self.assertEqual(d["disposition"], "NON-ALLOW")
        self.assertEqual(d["failed_predicate"],
                         "no_performable_lane")
        code, view = req(HUB, "GET", "/submissions/" + sid)
        self.assertEqual(code, 200)
        self.assertEqual(view["dispatch"]["disposition"],
                         "NON-ALLOW")
        self.assertEqual(view["status"], "RECEIVED")

    def test_parcel_not_performed_by_usps(self):
        code, r = submit(RECIP_US, "scan", piece_type="parcel")
        self.assertEqual(code, 201)
        usps = offer(r, "usps")
        self.assertEqual(usps["status"], "NON-ALLOW")
        self.assertEqual(usps["failed_predicate"],
                         "piece_type_not_performed")

    # -- dispatch + destination-bound payment ------------------

    def test_dispatch_end_to_end_destination_bound(self):
        code, r = submit(RECIP_US, "signature")
        sid = r["submission_id"]
        code, d = req(HUB, "POST", "/dispatch",
                      {"submission_id": sid})
        self.assertEqual(code, 201, d)
        self.assertEqual(d["disposition"], "ALLOW")
        self.assertEqual(d["lane"], "usps")
        self.assertTrue(d["mailed_order_id"].startswith("SVM-"))
        # The Mailed order is real, on the lane's own surface.
        code, mv = req(MAIL, "GET",
                       "/verify/" + d["mailed_order_id"])
        self.assertEqual(code, 200)
        self.assertEqual(mv["disposition"], "ALLOW")
        self.assertEqual(mv["mail_class"], "certified_rr")
        # Obligation RECORDED at dispatch -- and NOT settled:
        # payment binds to the destination action, not here.
        code, view = req(HUB, "GET", "/submissions/" + sid)
        self.assertEqual(view["status"], "DISPATCHED")
        self.assertEqual(view["payment_state"],
                         "AWAITING_DESTINATION_ACTION")
        la = view["ledger_accounting"]
        self.assertEqual(la["status"], "recorded")
        self.assertEqual(la["funding_status"], "UNFUNDED")
        acct_id = la["account_id"]
        ob = hub_obligation(acct_id, sid)
        self.assertIsNotNone(ob)
        self.assertEqual(ob["status"], "RECORDED")
        self.assertEqual(ob["funding_status"], "UNFUNDED")
        self.assertEqual(ob["obligation_cents"],
                         la["obligation_cents"])
        labels = {i["label"]: i["amount_cents"]
                  for i in ob["items"]}
        self.assertEqual(labels["customer_price"], 1400)
        self.assertEqual(labels["lane_cost"], 1090)
        self.assertEqual(labels["proof_cost"], 75)
        self.assertEqual(labels["platform_amount"], 235)
        # Delivery cannot receipt before induction.
        code, t = req(HUB, "POST", "/transition",
                      {"submission_id": sid, "stage": "delivered"})
        self.assertEqual(code, 409)
        # Induction receipts; the obligation is STILL not
        # settled -- an intermediate hop settles nothing.
        code, t = req(HUB, "POST", "/transition",
                      {"submission_id": sid, "stage": "inducted"})
        self.assertEqual(code, 200, t)
        ob = hub_obligation(acct_id, sid)
        self.assertEqual(ob["status"], "RECORDED")
        # The destination action: only now does payment settle.
        code, t = req(HUB, "POST", "/transition",
                      {"submission_id": sid, "stage": "delivered"})
        self.assertEqual(code, 200, t)
        self.assertEqual(t["payment_state"], "SETTLED")
        self.assertEqual(t["ledger_settlement"]["status"],
                         "recorded")
        ob = hub_obligation(acct_id, sid)
        self.assertEqual(ob["status"], "SETTLED")
        code, view = req(HUB, "GET", "/submissions/" + sid)
        self.assertEqual(view["status"], "DELIVERED")
        self.assertEqual(view["payment_state"], "SETTLED")
        stages = [e["transition"] for e in view["transitions"]
                  if e.get("side") == "service"]
        self.assertEqual(stages, ["inducted", "delivered"])

    def test_dispatch_named_lane_courier_refused(self):
        code, r = submit(RECIP_US, "scan")
        sid = r["submission_id"]
        code, d = req(HUB, "POST", "/dispatch",
                      {"submission_id": sid, "lane": "courier"})
        self.assertEqual(code, 422)
        self.assertEqual(d["disposition"], "NON-ALLOW")

    def test_replay_match(self):
        code, r = req(HUB, "GET", "/replay")
        self.assertEqual(code, 200)
        self.assertEqual(r["verdict"], "MATCH")
        self.assertGreater(r["entries"], 0)
        self.assertEqual(r["crossings"], r["complete_pairs"])

    def test_board(self):
        code, s = submit(RECIP_US, "scan")
        self.assertEqual(code, 201)
        code, r = req(HUB, "GET", "/board.json")
        self.assertEqual(code, 200)
        ids = [x["submission_id"] for x in r["submissions"]]
        self.assertIn(s["submission_id"], ids)
        for s in r["submissions"]:
            self.assertIn("payment_state", s)
            self.assertIn("status", s)


if __name__ == "__main__":
    unittest.main()
