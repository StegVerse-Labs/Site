#!/usr/bin/env python3
"""Fixture tests for Socials Landing -- the receipt-chain model.
Run standalone: python3 test_socials_landing.py"""
import hashlib
import importlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def fresh_state():
    tmp = tempfile.mkdtemp()
    os.environ["SOCIALS_STATE"] = tmp
    import receipts as rc
    importlib.reload(rc)
    import socials_landing as sl
    importlib.reload(sl)
    return tmp, rc, sl


CONTENT = "Evidence, not authority. The record is the product."
DIGEST = hashlib.sha256(CONTENT.encode()).hexdigest()


def posted_segment(platform, readback, legacy="POST-000001-TEST"):
    return {"platform": platform, "state": "POSTED", "legacy_ref": legacy,
            "platform_post_id": "TESTID",
            "canonical_url": f"https://example.test/{platform}/TESTID",
            "posted_at": "2026-11-26T18:00:00+00:00",
            "pair": {"pair_id": "PST-1", "act": "post", "hash": "a" * 64},
            "release_pair": {"pair_id": "REL-1"},
            "readback_sha256": readback,
            "readback_at": "2026-11-26T18:01:00+00:00",
            "compute_cost": None,
            "provenance": None}


class TestReceiptModel(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()

    def test_most_recent_card_and_match(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse",
                                   intended_platforms=["threads"])
        self.rc.add_segment(r["receipt_ref"], posted_segment("threads", DIGEST))
        page = self.sl.landing_html()
        self.assertIn(CONTENT, page)
        self.assertIn(f"/receipts#{r['receipt_ref']}", page)
        self.assertIn("MATCH", page)
        self.assertIn("Most recent post", page)

    def test_scheduled_receipt_becomes_most_recent(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse",
                                   scheduled_for="2999-01-01T00:00:00+00:00",
                                   intended_platforms=["threads"])
        self.assertEqual(self.rc.receipt_state(r), "SCHEDULED")
        page = self.sl.landing_html()
        self.assertIn("Next scheduled post", page)
        self.assertIn(CONTENT, page)
        # the posting fires: the segment lands on the SAME receipt
        self.rc.add_segment(r["receipt_ref"], posted_segment("threads", DIGEST))
        r2 = self.rc.load_receipts()[0]
        self.assertNotEqual(self.rc.receipt_state(r2), "SCHEDULED")
        page = self.sl.landing_html()
        self.assertIn("Most recent post", page)
        self.assertIn(f"/receipts#{r['receipt_ref']}", page)

    def test_segment_states(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse")
        self.assertEqual(self.rc.segment_state(
            r, posted_segment("linkedin", "0" * 64)), "MISMATCH")
        self.assertEqual(self.rc.segment_state(
            r, posted_segment("linkedin", None)), "NOT_YET_READ_BACK")
        self.assertEqual(self.rc.segment_state(
            r, {"platform": "x", "state": "OPEN", "platform_post_id": None}),
            "OPEN")

    def test_receipts_page_platform_filter(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse")
        self.rc.add_segment(r["receipt_ref"], posted_segment("threads", DIGEST))
        idx = self.sl.receipts_html("threads")
        self.assertIn(r["receipt_ref"], idx)
        self.assertIn("https://example.test/threads/TESTID", idx)
        idx2 = self.sl.receipts_html("discord")
        self.assertNotIn("https://example.test/threads/TESTID", idx2)

    def test_receipt_page_reconstruction(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse")
        self.rc.add_segment(r["receipt_ref"], posted_segment("threads", DIGEST))
        body, code = self.sl.receipt_html(r["receipt_ref"])
        self.assertEqual(code, 200)
        self.assertIn(DIGEST, body)
        self.assertIn("Chain hash", body)
        body, code = self.sl.receipt_html("RCPT-999999")
        self.assertEqual(code, 404)

    def test_legacy_alias_resolves(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse")
        self.rc.add_segment(r["receipt_ref"], posted_segment("threads", DIGEST))
        self.assertEqual(self.sl.find_receipt_by_legacy("POST-000001-TEST"),
                         r["receipt_ref"])
        self.assertIsNone(self.sl.find_receipt_by_legacy("NOPE"))

    def test_empty_state_is_truthful(self):
        page = self.sl.landing_html()
        self.assertIn("No post stands in the record yet", page)
        idx = self.sl.receipts_html()
        self.assertIn("No receipts stand in the chain yet", idx)


class TestScheduleAndStanding(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()
        pricing = {"expiry_days": 90,
                   "introductory": {"tier": "I0", "posts_per_month": 3,
                                    "price_usd": 0.0},
                   "packs": [{"tier": "I1", "posts": 5,
                              "rate_usd_per_post": 0.50}],
                   "developer": {"minimum_purchase_usd": 500,
                                 "rate_usd_per_event": 0.15}}
        with open(os.path.join(self.tmp, "price_schedule.json"), "w") as f:
            json.dump(pricing, f)

    def test_escrowed_creation_hides_body(self):
        funding = self.rc.fund_next()
        self.assertEqual(funding, {"source": "I0"})
        r = self.rc.create_escrowed_receipt(
            "A secret until its moment.", "TERMS-v1", "StegVerse",
            "2999-01-01T00:00:00+00:00", ["linkedin"], "holder", funding)
        self.assertIsNone(r["content"])
        self.assertEqual(r["escrow"]["state"], "ESCROWED")
        pkg = json.load(open(os.path.join(
            self.tmp, "escrow", r["receipt_ref"] + ".json")))
        self.assertEqual(pkg["content"], "A secret until its moment.")
        page = self.sl.landing_html()
        self.assertIn("Body in escrow custody", page)
        self.assertNotIn("A secret until its moment.", page)

    def test_two_paths_and_fifo(self):
        # burn the I0 allowance: 3 creations this month
        for i in range(3):
            self.rc.create_escrowed_receipt(
                f"post {i}", "TERMS-v1", "StegVerse",
                "2999-01-01T00:00:00+00:00", ["linkedin"], "holder",
                self.rc.fund_next())
        self.assertIsNone(self.rc.fund_next())  # purchase_required path
        lot = self.rc.record_purchase("pack", 5, 0.50, 2.50, "PAY-TEST-1")
        st = self.rc.holder_standing()
        # the three reservations drew on I0, not the lot: it stands at 5
        self.assertEqual(st["lot_balance"], 5)
        nxt = self.rc.fund_next()
        self.assertEqual(nxt["lot_id"], lot["lot_id"])

    def test_debit_lands_at_posting(self):
        lot = self.rc.record_purchase("pack", 5, 0.50, 2.50, "PAY-TEST-2")
        funding = {"source": "lot", "lot_id": lot["lot_id"],
                   "rate_usd": 0.50}
        r = self.rc.create_escrowed_receipt(
            CONTENT, "TERMS-v1", "StegVerse", "2999-01-01T00:00:00+00:00",
            ["threads"], "holder", funding)
        st = self.rc.holder_standing()
        self.assertEqual(len(st["reservations"]), 1)
        self.assertEqual(st["lot_balance"], 4)
        self.rc.add_segment(r["receipt_ref"],
                            posted_segment("threads", DIGEST))
        r2 = self.rc.load_receipts()[0]
        self.assertIn("debit", r2["funding"])
        st = self.rc.holder_standing()
        self.assertEqual(len(st["debits"]), 1)
        self.assertEqual(st["lot_balance"], 4)

    def test_expired_lot_does_not_count(self):
        lot = {"lot_id": "LOT-000001", "kind": "pack", "posts": 5,
               "rate_usd": 0.5, "amount_usd": 2.5, "payment_ref": "OLD",
               "holder_name": None, "purchased_at": "2020-01-01T00:00:00+00:00",
               "expires_at": "2020-04-01T00:00:00+00:00"}
        with open(os.path.join(self.tmp, "purchases.jsonl"), "w") as f:
            f.write(json.dumps(lot) + "\n")
        st = self.rc.holder_standing()
        self.assertEqual(st["lot_balance"], 0)


class TestEscrowRelease(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()
        pricing = {"expiry_days": 90,
                   "introductory": {"tier": "I0", "posts_per_month": 3,
                                    "price_usd": 0.0},
                   "packs": [], "developer": {}}
        with open(os.path.join(self.tmp, "price_schedule.json"), "w") as f:
            json.dump(pricing, f)

    def _escrowed(self, content="Release me.", when="2000-01-01T00:00:00+00:00",
                  media=None):
        return self.rc.create_escrowed_receipt(
            content, "TERMS-v1", "StegVerse", when, ["threads"], "holder",
            {"source": "I0"}, media=media)

    def test_release_verifies_and_restores(self):
        r = self._escrowed()
        outcomes = self.rc.release_due()
        self.assertEqual(outcomes[0]["outcome"], "RELEASED")
        self.assertEqual(outcomes[0]["grade"], "CONFIRMED_AND_VERIFIED")
        after = self.rc.load_receipts()[0]
        self.assertEqual(after["content"], "Release me.")
        self.assertEqual(after["escrow"]["state"], "RELEASED")
        acts = [e["act"] for e in self.rc._read_jsonl("receipt_chain.jsonl")]
        self.assertIn("release", acts)

    def test_not_due_stands(self):
        self._escrowed(when="2999-01-01T00:00:00+00:00")
        self.assertEqual(self.rc.release_due(), [])
        self.assertIsNone(self.rc.load_receipts()[0]["content"])

    def test_tampered_package_is_discrepancy_not_release(self):
        r = self._escrowed()
        pkg_path = os.path.join(self.tmp, "escrow",
                                r["receipt_ref"] + ".json")
        pkg = json.load(open(pkg_path))
        pkg["content"] = "Forged content."
        json.dump(pkg, open(pkg_path, "w"))
        outcomes = self.rc.release_due()
        self.assertEqual(outcomes[0]["outcome"], "DISCREPANCY")
        after = self.rc.load_receipts()[0]
        self.assertIsNone(after["content"])
        self.assertEqual(after["escrow"]["state"], "DISCREPANCY")

    def test_media_packet_verified_at_release(self):
        import hashlib as h
        blob = b"\x89PNG fake image bytes"
        media = [{"name": "pic.png", "sha256": h.sha256(blob).hexdigest(),
                  "kind": "image",
                  "data_b64": __import__("base64").b64encode(blob).decode()}]
        r = self._escrowed(media=media)
        self.assertEqual(r["media_manifest"][0]["name"], "pic.png")
        outcomes = self.rc.release_due()
        self.assertEqual(outcomes[0]["outcome"], "RELEASED")
        # tamper the deposited bytes: a second receipt goes discrepancy
        r2 = self._escrowed(content="Second.", media=media)
        with open(self.rc._media_path(r2["receipt_ref"], "pic.png"),
                  "wb") as f:
            f.write(b"different bytes")
        outcomes = self.rc.release_due()
        self.assertEqual(outcomes[0]["outcome"], "DISCREPANCY")
        self.assertIn("media hash mismatch: pic.png",
                      outcomes[0]["problems"])


class TestProjectionRevocation(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()

    def test_revoke_is_a_state_transition(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse",
                                   intended_platforms=["threads"])
        self.assertEqual(self.rc.projection_state(r), "ACTIVE")
        proj = self.rc.revoke_projection(r["receipt_ref"])
        self.assertEqual(proj["state"], "REVOKED")
        after = self.rc.load_receipts()[0]
        self.assertEqual(self.rc.projection_state(after), "REVOKED")
        acts = [e["act"] for e in self.rc._read_jsonl("receipt_chain.jsonl")]
        self.assertIn("projection_revoked", acts)
        self.assertIsNone(self.rc.revoke_projection("RCPT-999999"))


class TestLicenseDeletion(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()

    def test_license_term_and_deletion_accountability(self):
        # a license already lapsed (granted for exactly -1 days)
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse",
                                   intended_platforms=["threads"],
                                   license_days=-1)
        self.assertIn("exactly -1 days", r["license"]["term"])
        self.rc.add_segment(r["receipt_ref"],
                            posted_segment("threads", DIGEST))
        due = self.rc.deletion_due()
        self.assertEqual(len(due), 1)
        self.assertEqual(due[0]["platform"], "threads")
        self.assertIn("LAPSED", self.sl.license_state(
            self.rc.load_receipts()[0]))
        # the platform performs: the deletion is recorded, due clears
        self.rc.record_deletion(r["receipt_ref"], "threads", "DEL-test",
                                verified=True)
        self.assertEqual(self.rc.deletion_due(), [])
        seg = self.rc.load_receipts()[0]["segments"][0]
        self.assertTrue(seg["deletion"]["verified"])
        acts = [e["act"] for e in self.rc._read_jsonl("receipt_chain.jsonl")]
        self.assertIn("deletion", acts)

    def test_current_license_not_due(self):
        r = self.rc.create_receipt(CONTENT, "TERMS-v1", "StegVerse",
                                   intended_platforms=["threads"],
                                   license_days=90)
        self.rc.add_segment(r["receipt_ref"],
                            posted_segment("threads", DIGEST))
        self.assertEqual(self.rc.deletion_due(), [])
        self.assertIn("current", self.sl.license_state(
            self.rc.load_receipts()[0]))


class TestMediaPacket(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()
        import media_packet as mp
        self.mp = mp
        self.img = os.path.join(self.tmp, "a.png")
        with open(self.img, "wb") as f:
            f.write(b"\x89PNG bytes")
        self.chain = os.path.join(self.tmp, "media_chain.jsonl")

    def test_packet_forms_at_projection(self):
        pr = self.mp.project(self.img, self.chain)
        self.assertEqual(pr["chain_entry"]["act"], "projection")
        self.assertEqual(pr["member"]["kind"], "image")
        man = self.mp.packetize([self.img],
                                os.path.join(self.tmp, "packets"), self.chain)
        v = self.mp.verify(os.path.join(self.tmp, "packets",
                                        man["packet_id"]), self.chain)
        self.assertEqual(v["verdict"], "MATCH")
        with open(os.path.join(self.tmp, "packets", man["packet_id"],
                               "a.png"), "wb") as f:
            f.write(b"forged")
        v2 = self.mp.verify(os.path.join(self.tmp, "packets",
                                         man["packet_id"]), self.chain)
        self.assertEqual(v2["verdict"], "MISMATCH")


class TestNamespace(unittest.TestCase):
    def setUp(self):
        self.tmp, self.rc, self.sl = fresh_state()
        import namespace as ns
        self.ns = ns
        ns.STATE = self.tmp
        seed = {"label": "gemini", "hostname": "gemini.stegverse.ai",
                "presentation": "Gemini", "key": "Gemini", "kind": "lane",
                "seat_holder": "", "relationship": "rel",
                "status": "PENDING_BINDING", "added_by": "seed",
                "added_at": "2026-11-27T00:00:00+00:00"}
        with open(os.path.join(self.tmp, "members.jsonl"), "w") as f:
            f.write(json.dumps(seed) + "\n")

    def test_member_page_and_directory_render(self):
        m = self.ns.find_member("gemini")
        page = self.sl.member_page(m)
        self.assertIn("gemini.stegverse.ai", page)
        d = self.sl.directory_page()
        self.assertIn("Add a member", d)
        self.assertIn("gemini.stegverse.ai", d)

    def test_add_member_and_duplicate_guard(self):
        out = self.ns.add_member("New Lane", "NewLane", "lane")
        self.assertEqual(out["disposition"], "ALLOW")
        self.assertEqual(out["member"]["hostname"], "newlane.stegverse.ai")
        self.assertEqual(out["member"]["status"], "PENDING_BINDING")
        dup = self.ns.add_member("Gemini", "Gemini", "lane")
        self.assertEqual(dup["disposition"], "NON-ALLOW")
        self.assertEqual(dup["existing"]["label"], "gemini")
        chain = self.ns._path("member_chain.jsonl")
        entries = [json.loads(l) for l in open(chain)]
        self.assertEqual(entries[-1]["act"], "member_added")


if __name__ == "__main__":
    unittest.main(verbosity=2)
