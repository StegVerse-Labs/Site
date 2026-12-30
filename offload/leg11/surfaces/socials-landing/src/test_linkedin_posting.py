import hashlib
import json
import os
import sys
import tempfile
import unittest
import urllib.parse

TMP = tempfile.mkdtemp()
os.environ["SOCIALS_STATE"] = TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import linkedin_posting as lp
import socials_landing as sl

FOOTER = "—\nFind StegVerse everywhere:\nX: x.com/StegVerse"
POSTED = {}


def fake_http(method, url, headers=None, data=None, form=None):
    if url.endswith("/release"):
        val = "APPSECRET" if "socials-secret" in data["credential_ref"] else "MEMBERTOKEN"
        return 200, {}, {"disposition": "ALLOW", "value": val}
    if url.endswith("/deposit"):
        assert data["label"] == "linkedin-member-token"
        assert data["value"] == "MEMBERTOKEN"
        return 200, {}, {"disposition": "ALLOW",
                         "credential_ref": "SKAP://ecosystem/linkedin-member-token"}
    if url.endswith("/accessToken"):
        assert form["client_secret"] == "APPSECRET"
        return 200, {}, {"access_token": "MEMBERTOKEN", "expires_in": 5184000}
    if url.endswith("/userinfo"):
        return 200, {}, {"sub": "abc123"}
    if url.endswith("/ugcPosts") and method == "POST":
        POSTED["text"] = data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareCommentary"]["text"]
        POSTED["author"] = data["author"]
        return 201, {"X-RestLi-Id": "urn:li:share:999"}, {"id": "urn:li:share:999"}
    if "/ugcPosts/" in url and method == "GET":
        return 200, {}, {"specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": POSTED["text"]}}}}
    raise AssertionError(f"unexpected call {method} {url}")


class LinkedInPosting(unittest.TestCase):
    def setUp(self):
        lp._http = fake_http
        with open(os.path.join(TMP, "skap_component_token.txt"), "w") as f:
            f.write("component-token")
        with open(os.path.join(TMP, "pending_deposit_code.txt"), "w") as f:
            f.write("entry-code")
        with open(os.path.join(TMP, "standing_terms.json"), "w") as f:
            json.dump({"footer": FOOTER, "terms_version": "TERMS-v1"}, f)
        chain = os.path.join(TMP, "vault_chain.jsonl")
        with open(chain, "w") as f:
            f.write(json.dumps({"kind": "release", "side": "component",
                                "credential_ref": lp.TOKEN_REF,
                                "pair_id": "REL-TEST-1", "hash": "h1"}) + "\n")
        lp.VAULT_CHAIN = chain

    def test_consent_then_post_matches(self):
        url = lp.auth_start()
        state = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["state"][0]
        out = lp.handle_callback("CODE", state)
        self.assertEqual(out["author_urn"], "urn:li:person:abc123")
        self.assertFalse(os.path.exists(os.path.join(TMP, "pending_deposit_code.txt")))
        import receipts as rc
        import importlib
        os.environ["SOCIALS_STATE"] = TMP
        importlib.reload(rc)
        rec = lp.post("The protocol is the bridge.")
        self.assertTrue(rec["content"].endswith(FOOTER))
        self.assertEqual(rec["content_sha256"],
                         hashlib.sha256(rec["content"].encode()).hexdigest())
        self.assertEqual(rec["release_pair"]["pair_id"], "REL-TEST-1")
        self.assertEqual(rec["canonical_url"],
                         "https://www.linkedin.com/feed/update/urn:li:share:999/")
        receipts = rc.load_receipts()
        self.assertEqual(len(receipts), 1)
        segs = [s for s in receipts[0]["segments"]
                if s["platform"] == "linkedin"]
        self.assertEqual(len(segs), 1)
        self.assertEqual(rc.segment_state(receipts[0], segs[0]), "MATCH")
        self.assertEqual(segs[0]["legacy_ref"], rec["post_ref"])

    def test_state_mismatch_rejected(self):
        lp.auth_start()
        with self.assertRaises(RuntimeError):
            lp.handle_callback("CODE", "forged-state")


if __name__ == "__main__":
    unittest.main()
