#!/usr/bin/env python3
"""Facilitator Client tests: the Ed25519 signer against the RFC 8032
vector, the secret-form parser, and the service end-to-end against stub
SKAP + stub CDP servers (the live CDP proof is the build specimen)."""
import base64, json, os, subprocess, sys, tempfile, threading, time, unittest
import urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facilitator_client as fc

RFC_SEED = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
RFC_SIG = bytes.fromhex(
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
    "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")

class Signer(unittest.TestCase):
    def test_rfc8032_vector(self):
        self.assertEqual(fc.ed25519_sign(RFC_SEED, b""), RFC_SIG)

    def test_seed_forms(self):
        blob = base64.b64encode(RFC_SEED + b"\x00" * 32).decode()
        self.assertEqual(fc.seed_from_secret(blob), RFC_SEED)
        self.assertEqual(fc.seed_from_secret(base64.b64encode(RFC_SEED).decode()),
                         RFC_SEED)

# ---- stubs ----
SEEN = {}
class StubSKAP(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0")); self.rfile.read(n)
        assert self.headers.get("X-Component-Token") == "stub-token"
        blob = base64.b64encode(RFC_SEED + b"\x00" * 32).decode()
        body = json.dumps({"value": f"test-key-id {blob}"}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

class StubCDP(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _reply(self):
        SEEN[self.path] = self.headers.get("Authorization", "")
        body = json.dumps({"kinds": [], "stub": True}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self): self._reply()
    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0")); self.rfile.read(n)
        self._reply()

TMP = tempfile.mkdtemp(prefix="facil-test-")
open(os.path.join(TMP, "skap_component_token.txt"), "w").write("stub-token")
PORT = 8914
BASE = f"http://127.0.0.1:{PORT}"

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

class Service(unittest.TestCase):
    proc = None; skap = None; cdp = None
    @classmethod
    def setUpClass(cls):
        cls.skap = ThreadingHTTPServer(("127.0.0.1", 8921), StubSKAP)
        cls.cdp = ThreadingHTTPServer(("127.0.0.1", 8922), StubCDP)
        threading.Thread(target=cls.skap.serve_forever, daemon=True).start()
        threading.Thread(target=cls.cdp.serve_forever, daemon=True).start()
        env = dict(os.environ, FACIL_STATE=TMP, FACIL_PORT=str(PORT),
                   FACIL_SKAP_URL="http://127.0.0.1:8921",
                   FACIL_CDP_BASE="http://127.0.0.1:8922",
                   FACIL_TOKEN_PATH=os.path.join(TMP, "skap_component_token.txt"),
                   FACIL_IDLE_EXIT_SECONDS="600")
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "facilitator_client.py")],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                s, _ = call("GET", "/health"); break
            except Exception: time.sleep(0.2)
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.skap.shutdown(); cls.cdp.shutdown()

    def test_supported_signs_and_receipts(self):
        s, j = call("POST", "/supported", {})
        self.assertEqual(s, 200)
        self.assertTrue(SEEN["/platform/v2/x402/supported"].startswith("Bearer "))
        self.assertIn("client", j["call_pair"])
        s, j = call("GET", "/replay")
        self.assertEqual(j["verdict"], "MATCH"); self.assertEqual(j["entries"], 2)

    def test_verify_shape_guard(self):
        s, j = call("POST", "/verify", {})
        self.assertEqual(s, 422); self.assertEqual(j["failure_code"], "PAYMENT_SHAPE")
        s, j = call("POST", "/verify", {"payment_payload": {"x": 1},
                                        "payment_requirements": {"network": "base-sepolia"}})
        self.assertEqual(s, 200)

if __name__ == "__main__":
    unittest.main(verbosity=2)
