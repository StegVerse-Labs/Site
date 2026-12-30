#!/usr/bin/env python3
"""Doc Escrow GEN 02 tests: KV-to-KV release. The service runs as a
subprocess against a throwaway DE_STATE with its own board token."""
import base64, json, os, subprocess, sys, tempfile, time, unittest
import urllib.request, urllib.error

TMP = tempfile.mkdtemp(prefix="escrow-test-")
os.makedirs(os.path.join(TMP, "docs")); os.makedirs(os.path.join(TMP, "meta"))
TOKEN = "test-board-token"
open(os.path.join(TMP, "board_token.txt"), "w").write(TOKEN)
PORT = 8917
BASE = f"http://127.0.0.1:{PORT}"
ENV = dict(os.environ, DE_STATE=TMP, DE_PORT=str(PORT),
           DE_TOKEN_FILE=os.path.join(TMP, "board_token.txt"))
DOC = b"GEN 02 specimen document: lane-to-lane pass through escrow.\n"

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          "X-Board-Token": TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

class KvRelease(unittest.TestCase):
    proc = None
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "doc_escrow_service.py")],
            env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                s, _ = call("GET", "/health"); break
            except Exception: time.sleep(0.2)
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()

    def test_kv_pass(self):
        s, j = call("POST", "/deposit", {
            "brief_ref": "LANE-PASS-001", "role": "handoff",
            "filename": "pass.md",
            "document_b64": base64.b64encode(DOC).decode(),
            "released_to": ["kv:CODEX"]})
        self.assertEqual(s, 201); ref = j["escrow_ref"]
        # declaration alone grants no read
        s, j = call("POST", "/read", {"escrow_ref": ref, "grant": "kv:CODEX"})
        self.assertEqual(s, 403)
        # release to an undeclared lane refused
        s, j = call("POST", "/release", {"escrow_ref": ref, "to": "kv:Gemini"})
        self.assertEqual(s, 403); self.assertEqual(j["failure_code"], "KV_RECIPIENT_NOT_DECLARED")
        # malformed party refused
        s, j = call("POST", "/release", {"escrow_ref": ref, "to": "kv:"})
        self.assertEqual(s, 422)
        # the governed release: pair sides are escrow + the receiving KV
        s, j = call("POST", "/release", {"escrow_ref": ref, "to": "kv:CODEX"})
        self.assertEqual(s, 200)
        self.assertIn("kv:CODEX", j["release_pair"])
        self.assertEqual(j["release_pair"]["kv:CODEX"]["side"], "kv:CODEX")
        # second release to the same KV refused
        s, j = call("POST", "/release", {"escrow_ref": ref, "to": "kv:CODEX"})
        self.assertEqual(s, 409); self.assertEqual(j["failure_code"], "KV_ALREADY_RELEASED")
        # after admission, the receiving KV reads; bytes verify
        s, j = call("POST", "/read", {"escrow_ref": ref, "grant": "kv:CODEX"})
        self.assertEqual(s, 200)
        self.assertEqual(base64.b64decode(j["document_b64"]), DOC)
        # verify view carries the release
        s, j = call("GET", f"/verify/{ref}")
        self.assertEqual(j["releases"][0]["party"], "kv:CODEX")

    def test_lawyer_flow_unchanged(self):
        s, j = call("POST", "/deposit", {
            "brief_ref": "LB-SPEC", "role": "matter", "filename": "m.md",
            "document_b64": base64.b64encode(b"matter doc").decode(),
            "released_to": []})
        ref = j["escrow_ref"]
        s, j = call("POST", "/release", {"escrow_ref": ref, "to": "lawyer"})
        self.assertEqual(s, 200)
        s, j = call("POST", "/read", {"escrow_ref": ref, "grant": "lawyer"})
        self.assertEqual(s, 200)

    def test_replay(self):
        s, j = call("GET", "/replay")
        self.assertTrue(j.get("ok") or j.get("verdict") == "MATCH", j)

if __name__ == "__main__":
    unittest.main(verbosity=2)
