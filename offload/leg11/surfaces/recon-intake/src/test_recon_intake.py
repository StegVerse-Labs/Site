import base64, hashlib, json, os, subprocess, sys, tempfile, threading, time
import unittest, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))

RELEASES = []

class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, code, obj):
        d = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Length", str(len(d)))
        self.end_headers(); self.wfile.write(d)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/deposit":
            data = base64.b64decode(body["document_b64"])
            sha = hashlib.sha256(data).hexdigest()
            self._j(201, {"escrow_ref": "ESC-" + sha[:12].upper(),
                          "sha256": sha, "bytes": len(data)})
        elif self.path == "/release":
            RELEASES.append(body)
            self._j(200, {"escrow_ref": body["escrow_ref"],
                          "released_to": [body["to"]], "destroyed": False,
                          "release_pair": {"escrow": "e" * 64,
                                           "board": "b" * 64}})
        elif self.path == "/briefs":
            self._j(201, {"brief_id": "LB-000099-TEST", "state": "AWAITING_DEPOSIT"})
        else:
            self._j(404, {})

def mvv_pkg(case="MVV-1"):
    return {"case_ref": case, "domain": "moving_violations",
            "submitted_by": "specimen",
            "citation": {"offense": "speeding 62 in 45", "cited_at": "2026-11-01",
                         "device_id": "LIDAR-7", "limit_mph": 45, "cited_mph": 62},
            "calibration_records": [
                {"device_id": "LIDAR-7", "calibrated_on": "2026-10-15"}],
            "limit_basis": "survey",
            "documents": [doc("citation", "citation"),
                          doc("calibration_log", "cal log"),
                          doc("operator_certification", "cert")]}

def pip_pkg(case="PIP-1"):
    return {"case_ref": case, "domain": "patents_ip",
            "submitted_by": "specimen", "inventor": "R. Randolph",
            "owner": "StegVerse LLC", "priority_claimed": True,
            "stage": "prosecution",
            "chain_of_assignments": [
                {"assignor": "R. Randolph", "assignee": "StegVerse LLC"}],
            "documents": [doc("application_as_filed", "spec"),
                          doc("filing_receipt", "receipt"),
                          doc("priority_document", "priority"),
                          doc("disclosure_record", "disclosure")]}

def doc(kind, text):
    return {"kind": kind, "filename": kind + ".txt",
            "document_b64": base64.b64encode(text.encode()).decode()}

def complete_pkg(case="CASE-1", claimed=551415):
    return {"case_ref": case, "plaintiff": "PCA Acquisitions V, LLC",
            "original_creditor": "Original Bank", "claimed_amount_cents": claimed,
            "judgment_amount_cents": claimed, "stage": "enforcement",
            "submitted_by": "specimen",
            "chain_of_title": [
                {"assignor": "Original Bank", "assignee": "Mid Buyer"},
                {"assignor": "Mid Buyer", "assignee": "PCA Acquisitions V, LLC"}],
            "ledger_entries": [{"label": "principal", "amount_cents": claimed - 1000},
                               {"label": "fees", "amount_cents": 1000}],
            "service_record": {"served": True, "method": "personal"},
            "exemption_process_evidence": True,
            "documents": [doc("original_agreement", "agreement"),
                          doc("account_ledger", "ledger"),
                          doc("judgment", "judgment"),
                          doc("enforcement_order", "turnover order")]}

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stub = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.stub.serve_forever, daemon=True).start()
        sport = cls.stub.server_address[1]
        cls.tmp = tempfile.mkdtemp()
        env = dict(os.environ, RI_STATE=cls.tmp, RI_PORT="0",
                   RI_ESCROW_URL="http://127.0.0.1:%d" % sport,
                   RI_BRIEFS_URL="http://127.0.0.1:%d" % sport,
                   RI_NOW_FILE=os.path.join(cls.tmp, "now.txt"),
                   RI_IDLE_EXIT_SECONDS="0")
        # grab a free port for the service itself
        import socket; s = socket.socket(); s.bind(("127.0.0.1", 0))
        cls.port = s.getsockname()[1]; s.close()
        env["RI_PORT"] = str(cls.port)
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "recon_intake_service.py")], env=env)
        for _ in range(50):
            try:
                cls.call("GET", "/health"); break
            except Exception: time.sleep(0.1)
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.stub.shutdown()
    @classmethod
    def call(cls, method, path, body=None):
        req = urllib.request.Request(
            "http://127.0.0.1:%d%s" % (cls.port, path), method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_01_empty_package_non_allow(self):
        code, r = self.call("POST", "/intake", {
            "case_ref": "CASE-EMPTY", "plaintiff": "LVNV Funding LLC",
            "original_creditor": "Bank", "claimed_amount_cents": 403605,
            "stage": "enforcement", "documents": []})
        self.assertEqual(code, 201)
        d = r["disposition"]
        self.assertEqual(d["state"], "NON-ALLOW")
        self.assertEqual(d["elements"]["E1_chain_of_title"]["status"], "MISSING")
        self.assertEqual(d["elements"]["E6_exemption_process"]["status"], "MISSING")
        self.assertIn("E3_balance_reconciliation", d["six_field"]["predicate_failed"])

    def test_02_complete_package_documented(self):
        code, r = self.call("POST", "/intake", complete_pkg())
        self.assertEqual(code, 201)
        d = r["disposition"]
        self.assertEqual(d["state"], "DOCUMENTED", json.dumps(d, indent=1))
        self.assertTrue(d["custody"]["complete"])
        self.assertEqual(d["custody"]["escrowed"], 4)

    def test_03_broken_chain_defective(self):
        p = complete_pkg("CASE-BREAK")
        p["chain_of_title"][1]["assignor"] = "Someone Else"
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(r["disposition"]["elements"]["E1_chain_of_title"]["status"],
                         "DEFECTIVE")
        self.assertEqual(r["disposition"]["state"], "NON-ALLOW")

    def test_04_arithmetic_defective(self):
        p = complete_pkg("CASE-MATH")
        p["ledger_entries"][1]["amount_cents"] = 999
        code, r = self.call("POST", "/intake", p)
        e3 = r["disposition"]["elements"]["E3_balance_reconciliation"]
        self.assertEqual(e3["status"], "DEFECTIVE")
        self.assertIn("delta -1", e3["detail"])

    def test_05_declared_only_caps_at_non_allow(self):
        p = complete_pkg("CASE-DECLARED")
        for d in p["documents"]:
            d.pop("document_b64"); d["sha256"] = "ab" * 32
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(r["disposition"]["state"], "NON-ALLOW")
        self.assertIn("custody_incomplete",
                      r["disposition"]["six_field"]["predicate_failed"])

    def test_06_to_brief_handoff(self):
        code, r = self.call("POST", "/cases/CASE-1/to-brief",
                            {"fee_cents": 87500, "jurisdiction": "Texas JP"})
        self.assertEqual(code, 201)
        self.assertEqual(r["state"], "SUBMITTED")
        self.assertEqual(r["brief_id"], "LB-000099-TEST")

    def test_07_domains_registry(self):
        code, r = self.call("GET", "/domains")
        self.assertEqual(code, 200)
        self.assertEqual(r["moving_violations"]["standard"], "MVV-v1")
        self.assertEqual(r["patents_ip"]["standard"], "PIP-v1")
        with urllib.request.urlopen(
                "http://127.0.0.1:%d/" % self.port, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn(b"domain", resp.read().lower())

    def test_08_mvv_complete_documented(self):
        code, r = self.call("POST", "/intake", mvv_pkg())
        self.assertEqual(code, 201)
        d = r["disposition"]
        self.assertEqual(d["state"], "DOCUMENTED", json.dumps(d, indent=1))
        self.assertEqual(d["rule_version"], "MVV-v1")

    def test_09_mvv_broken_calibration_chain(self):
        p = mvv_pkg("MVV-BREAK")
        p["calibration_records"][0]["device_id"] = "LIDAR-9"
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(
            r["disposition"]["elements"]["T2_device_calibration_chain"]["status"],
            "DEFECTIVE")
        self.assertEqual(r["disposition"]["state"], "NON-ALLOW")

    def test_10_pip_complete_and_broken(self):
        code, r = self.call("POST", "/intake", pip_pkg())
        self.assertEqual(r["disposition"]["state"], "DOCUMENTED",
                         json.dumps(r["disposition"], indent=1))
        p = pip_pkg("PIP-BREAK")
        p["chain_of_assignments"][0]["assignor"] = "Someone Else"
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(
            r["disposition"]["elements"]["P1_assignment_chain"]["status"],
            "DEFECTIVE")

    def test_11_release_allow_and_non_allow(self):
        n0 = len(RELEASES)
        code, r = self.call("POST", "/cases/MVV-1/release",
                            {"domain": "moving_violations"})
        self.assertEqual(code, 200)
        self.assertEqual(r["state"], "RELEASED")
        self.assertEqual(len(r["released"]), 3)
        self.assertEqual(len(RELEASES), n0 + 3)
        code, r = self.call("POST", "/cases/CASE-EMPTY/release",
                            {"domain": "consumer_debt"})
        self.assertEqual(code, 409)
        self.assertEqual(r["state"], "NON-ALLOW")
        self.assertIn("six_field", r)
        self.assertEqual(len(RELEASES), n0 + 3)

    def test_12_pricing_projection(self):
        # pricing clock seam: the test class writes the epoch file
        epoch_file = os.path.join(self.tmp, "now.txt")
        with open(epoch_file, "w") as f: f.write("1700000000")
        p = complete_pkg("CASE-PRICE")
        p["pricing"] = {"deposit_cents": 10000, "start_cents": 4000,
                        "step_cents": 1000, "period_seconds": 60}
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(code, 201)
        pr = r["disposition"]["pricing"]
        self.assertEqual(pr["payout_now_cents"], 4000)
        self.assertEqual(pr["state"], "RISING")
        code, r = self.call("GET", "/cases/CASE-PRICE?at_epoch=1700000120")
        self.assertEqual(r["pricing"]["payout_now_cents"], 6000)
        self.assertEqual(r["pricing"]["steps_taken"], 2)
        code, r = self.call("GET", "/cases/CASE-PRICE?at_epoch=1700000360")
        self.assertEqual(r["pricing"]["payout_now_cents"], 10000)
        self.assertEqual(r["pricing"]["state"], "AT_CAP")
        code, r = self.call("GET", "/cases/CASE-PRICE?at_epoch=1700000420")
        self.assertEqual(r["pricing"]["state"], "PRICE_EXHAUSTED")

    def test_13_pricing_claim_split(self):
        p = complete_pkg("CASE-CLAIM")
        p["pricing"] = {"deposit_cents": 10000, "start_cents": 5000,
                        "step_cents": 100, "period_seconds": 3600,
                        "repricing_cost_cents": 15}
        code, r = self.call("POST", "/intake", p)
        self.assertEqual(code, 201)
        code, r = self.call("POST", "/cases/CASE-CLAIM/to-brief",
                            {"jurisdiction": "Texas JP"})
        self.assertEqual(code, 201)
        s = r["price_settlement"]
        self.assertEqual(s["sold_price_cents"], 5000)
        self.assertEqual(s["surplus_cents"], 5000)
        self.assertEqual(s["repricing_costs_cents"], 0)
        self.assertEqual(s["system_share_cents"], 1250)
        self.assertEqual(s["submitter_refund_cents"], 3750)

    def test_14_replay_match(self):
        code, r = self.call("GET", "/replay")
        self.assertEqual(r["verdict"], "MATCH")

    def test_15_chain_page_all_and_filtered(self):
        import urllib.request as u

        def get(path):
            with u.urlopen("http://127.0.0.1:%d%s" % (self.port, path),
                           timeout=10) as r:
                return r.read().decode()

        self.call("POST", "/intake", complete_pkg("CP-DEBT"))
        self.call("POST", "/intake", mvv_pkg("CP-MVV"))
        all_html = get("/chain")
        self.assertIn("CP-DEBT", all_html)
        self.assertIn("CP-MVV", all_html)
        self.assertIn("MATCH", all_html)
        mvv_html = get("/chain?domain=moving_violations")
        self.assertIn("CP-MVV", mvv_html)
        self.assertNotIn("CP-DEBT", mvv_html)
        debt_html = get("/chain?domain=consumer_debt")
        self.assertIn("CP-DEBT", debt_html)
        self.assertNotIn("CP-MVV", debt_html)


if __name__ == "__main__":
    unittest.main(verbosity=1)
