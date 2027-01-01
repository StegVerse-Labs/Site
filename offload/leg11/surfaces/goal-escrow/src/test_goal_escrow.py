#!/usr/bin/env python3
"""Goal Escrow GEN 01 tests: import against a throwaway GOALESC_STATE,
serve on a test port, exercise the full loop + fail-closed rules."""
import importlib, json, os, sys, tempfile, threading, unittest, urllib.request, urllib.error

TMP = tempfile.mkdtemp(prefix="goalesc-test-")
os.environ["GOALESC_STATE"] = TMP
os.environ["GOALESC_PORT"] = "8913"
os.environ["GOALESC_IDLE_EXIT_SECONDS"] = "3600"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goal_escrow as svc
importlib.reload(svc)

BASE = "http://127.0.0.1:8913"

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

class GoalEscrow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 8913), svc.H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    def test_01_register(self):
        s, j = call("POST", "/participants", {"participant_id": "lane-claude", "display": "Claude lane"})
        self.assertEqual(s, 200); self.assertIn("genesis_pair", j)
        s, j = call("POST", "/participants", {"participant_id": "lane-codex", "display": "Codex lane"})
        self.assertEqual(s, 200)
        s, j = call("POST", "/participants", {"participant_id": "lane-claude"})
        self.assertEqual(s, 409); self.assertEqual(j["failure_code"], "PARTICIPANT_EXISTS")

    def test_02_open_goal(self):
        s, j = call("POST", "/goals", {"owner": "ghost", "title": "x", "acceptance_test": "y"})
        self.assertEqual(s, 403)
        s, j = call("POST", "/goals", {"owner": "lane-claude", "title": "No test"})
        self.assertEqual(s, 422); self.assertEqual(j["failure_code"], "ACCEPTANCE_TEST_MISSING")
        s, j = call("POST", "/goals", {"owner": "lane-claude",
                                       "title": "Specimen goal",
                                       "acceptance_test": "evidence hash matches the filed record"})
        self.assertEqual(s, 200); self.assertTrue(j["goal_id"].startswith("GOAL-"))
        type(self).gid = j["goal_id"]

    def test_03_deposits_pool(self):
        gid = type(self).gid
        s, j = call("POST", f"/goals/{gid}/deposit", {"depositor": "ghost", "amount_cents": 100})
        self.assertEqual(s, 403)
        s, j = call("POST", f"/goals/{gid}/deposit", {"depositor": "lane-claude", "amount_cents": 5000})
        self.assertEqual(s, 200); self.assertEqual(j["funded_cents"], 5000)
        s, j = call("POST", f"/goals/{gid}/deposit", {"depositor": "lane-codex", "amount_cents": 2500})
        self.assertEqual(s, 200); self.assertEqual(j["funded_cents"], 7500)
        s, j = call("POST", f"/goals/{gid}/deposit", {"depositor": "lane-claude", "amount_cents": -5})
        self.assertEqual(s, 422)

    def test_04_claim_cap(self):
        gid = type(self).gid
        s, j = call("POST", f"/goals/{gid}/claim", {"claimant": "lane-codex", "amount_cents": 9000,
                                                    "work_statement": "do it"})
        self.assertEqual(s, 409); self.assertEqual(j["failure_code"], "CLAIM_EXCEEDS_REMAINING")
        s, j = call("POST", f"/goals/{gid}/claim", {"claimant": "lane-codex", "amount_cents": 6000,
                                                    "work_statement": "verify the record"})
        self.assertEqual(s, 200); type(self).cid = j["claim_id"]
        s, j = call("POST", f"/goals/{gid}/claim", {"claimant": "lane-claude", "amount_cents": 2000,
                                                    "work_statement": "more"})
        self.assertEqual(s, 409)  # 6000 reserved; only 1500 remains

    def test_05_discharge_and_verify(self):
        cid = type(self).cid
        s, j = call("POST", f"/claims/{cid}/discharge", {"claimant": "lane-claude", "evidence": "x"})
        self.assertEqual(s, 403); self.assertEqual(j["failure_code"], "NOT_THE_CLAIMANT")
        s, j = call("POST", f"/claims/{cid}/discharge", {"claimant": "lane-codex",
                                                         "evidence": {"record_md5": "abc123"}})
        self.assertEqual(s, 200); self.assertEqual(j["state"], "DISCHARGE_SUBMITTED")
        s, j = call("POST", f"/claims/{cid}/verify", {"verifier": "lane-codex", "verdict": "ALLOW"})
        self.assertEqual(s, 403); self.assertEqual(j["failure_code"], "SELF_VERIFY")
        s, j = call("POST", f"/claims/{cid}/verify", {"verifier": "lane-claude", "verdict": "ALLOW"})
        self.assertEqual(s, 200); self.assertEqual(j["state"], "PAID")
        self.assertIn("disburse_pair", j)
        s, j = call("GET", "/participants/lane-codex")
        self.assertEqual(j["received_cents"], 6000)
        s, j = call("GET", f"/goals/{type(self).gid}")
        self.assertEqual(j["disbursed_cents"], 6000)
        self.assertEqual(j["remaining_cents"], 1500)

    def test_06_nonallow_returns_claim_to_open(self):
        s, j = call("POST", "/goals", {"owner": "lane-codex", "title": "Second goal",
                                       "acceptance_test": "t"})
        gid2 = j["goal_id"]; type(self).gid2 = gid2
        call("POST", f"/goals/{gid2}/deposit", {"depositor": "lane-codex", "amount_cents": 1000})
        s, j = call("POST", f"/goals/{gid2}/claim", {"claimant": "lane-claude", "amount_cents": 400,
                                                     "work_statement": "w"})
        cid2 = j["claim_id"]; type(self).cid2 = cid2
        call("POST", f"/claims/{cid2}/discharge", {"claimant": "lane-claude", "evidence": "thin"})
        s, j = call("POST", f"/claims/{cid2}/verify", {"verifier": "lane-codex", "verdict": "NON-ALLOW",
                                                       "note": "evidence does not meet the test"})
        self.assertEqual(s, 200); self.assertEqual(j["state"], "OPEN")

    def test_07_close_returns_prorata(self):
        gid = type(self).gid
        s, j = call("POST", f"/goals/{gid}/close", {"by": "lane-codex"})
        self.assertEqual(s, 403); self.assertEqual(j["failure_code"], "NOT_THE_OWNER")
        s, j = call("POST", f"/goals/{type(self).gid2}/close", {"by": "lane-codex"})
        self.assertEqual(s, 409); self.assertEqual(j["failure_code"], "OPEN_CLAIMS")
        s, j = call("POST", f"/goals/{gid}/close", {"by": "lane-claude"})
        self.assertEqual(s, 200); self.assertEqual(j["state"], "CLOSED")
        rets = {r["depositor"]: r["amount_cents"] for r in j["returns"]}
        self.assertEqual(rets, {"lane-claude": 1000, "lane-codex": 500})

    def test_08_replay(self):
        s, j = call("GET", "/replay")
        self.assertEqual(j["verdict"], "MATCH")
        s, j = call("GET", "/health")
        self.assertEqual(j["chain"], "MATCH")

if __name__ == "__main__":
    unittest.main(verbosity=2)
