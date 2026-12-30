#!/usr/bin/env python3
"""Integration tests: Mailed accounting on the unified
StegCoin ledger (design addendum, 2026-11-25 16:11 CST).

unittest-style (no pytest in the VM). Spins up THROWAWAY
instances of both services on test ports -- the real Legal
Briefs ledger (subprocess, temp LB_STATE) and two Mailed
instances (funded + unfunded operations accounts) -- and
carries orders across the HTTP surface of both.

Run: python3 -m unittest test_ledger_accounting -v
"""
import base64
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
LB_PORT = 8896
MAIL_A_PORT = 8895   # operations account FUNDED
MAIL_B_PORT = 8897   # operations account UNFUNDED (funds 0)
LB = "http://127.0.0.1:%d" % LB_PORT
MAIL_A = "http://127.0.0.1:%d" % MAIL_A_PORT
MAIL_B = "http://127.0.0.1:%d" % MAIL_B_PORT

SENDER = {"name": "Rigel Randolph", "line1": "124 Chattanooga Ct",
          "line2": "", "city": "Belton", "state": "TX",
          "zip": "76513"}
RECIP = {"name": "A. Recipient", "line1": "1 University Way",
         "line2": "", "city": "Lubbock", "state": "TX",
         "zip": "79409"}


def pdf(pages):
    parts = [b"%PDF-1.4\n"]
    for i in range(1, pages + 1):
        parts.append(("%d 0 obj\n<< /Type /Page /Parent 9 0 R >>\n"
                      "endobj\n" % i).encode())
    parts.append(b"trailer\n%%EOF\n")
    return b"".join(parts)


DOC1 = base64.b64encode(pdf(1)).decode()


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


class TestLedgerAccounting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mail-ledger-test-")
        cls.procs = []
        env = dict(os.environ)
        env.update({"LB_PORT": str(LB_PORT),
                    "LB_STATE": os.path.join(cls.tmp, "lb-state")})
        env.pop("LISTEN_FDS", None)
        cls.procs.append(subprocess.Popen(
            [sys.executable,
             os.path.join(LB_DIR, "legal_briefs_service.py")],
            cwd=LB_DIR, env=env, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL))
        if not wait_health(LB, "legal-briefs"):
            raise RuntimeError("ledger instance did not come up")
        # Funded operations account A; unfunded account B.
        code, r = req(LB, "POST", "/accounts",
                      {"client_ref": "StegVerse LLC"})
        assert code == 201, r
        cls.acct_a = r["account_id"]
        code, r = req(LB, "POST", "/accounts/deposit", {
            "account_id": cls.acct_a, "rail": "usdc",
            "rail_ref": "test-deposit-1", "amount_cents": 100000})
        assert code == 200, r
        code, r = req(LB, "POST", "/accounts",
                      {"client_ref": "StegVerse LLC"})
        assert code == 201, r
        cls.acct_b = r["account_id"]
        for port, acct, name in ((MAIL_A_PORT, cls.acct_a, "a"),
                                 (MAIL_B_PORT, cls.acct_b, "b")):
            env = dict(os.environ)
            env.update({
                "SVMAIL_PORT": str(port),
                "SVMAIL_STATE": os.path.join(
                    cls.tmp, "mail-state-" + name),
                "SVMAIL_LEDGER_URL": LB,
                "SVMAIL_LEDGER_ACCOUNT": acct})
            env.pop("LISTEN_FDS", None)
            cls.procs.append(subprocess.Popen(
                [sys.executable,
                 os.path.join(HERE, "mail_service.py")],
                cwd=HERE, env=env, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL))
            base = "http://127.0.0.1:%d" % port
            if not wait_health(base, "stegverse-mail"):
                raise RuntimeError(
                    "mail instance %s did not come up" % name)

    @classmethod
    def tearDownClass(cls):
        for p in cls.procs:
            p.terminate()
        for p in cls.procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()

    # -- helpers ---------------------------------------------------
    def place_order(self, base, rail="card"):
        code, q = req(base, "POST", "/quote", {
            "document_b64": DOC1, "document_name": "notice.pdf",
            "mail_class": "letter", "rail": rail})
        self.assertEqual(code, 200, q)
        code, r = req(base, "POST", "/order", {
            "document_b64": DOC1, "document_name": "notice.pdf",
            "sender": SENDER, "recipient": RECIP,
            "mail_class": "letter", "rail": rail,
            "quote_id": q["quote_id"], "aup_accepted": True})
        self.assertEqual(code, 201, r)
        return r

    def obligation_for(self, acct, crossing_id):
        code, view = req(LB, "GET", "/accounts/" + acct)
        self.assertEqual(code, 200, view)
        for o in view["service_obligations"]:
            if o["external_ref"] == crossing_id:
                return view, o
        return view, None

    # -- tests -----------------------------------------------------
    def account_view(self, acct):
        code, view = req(LB, "GET", "/accounts/" + acct)
        self.assertEqual(code, 200, view)
        return view

    def test_order_records_itemized_obligation(self):
        before = self.account_view(self.acct_a)
        reserved0 = before["service_obligations_reserved_cents"]
        funds0 = before["funds_cents"]
        r = self.place_order(MAIL_A)
        self.assertEqual(r["price_cents"], 300)
        la = r["ledger_accounting"]
        self.assertEqual(la["status"], "recorded")
        self.assertEqual(la["funding_status"], "FUNDED")
        view, ob = self.obligation_for(self.acct_a,
                                       r["crossing_id"])
        self.assertIsNotNone(ob)
        self.assertEqual(ob["service"], "stegverse-mail")
        self.assertEqual(ob["items"], [
            {"label": "tier_price", "amount_cents": 300},
            {"label": "print_induction_cost",
             "amount_cents": 190},
            {"label": "platform_amount", "amount_cents": 110}])
        self.assertEqual(ob["obligation_cents"], 190)
        self.assertEqual(ob["status"], "RECORDED")
        # Reserved, not yet drawn.
        self.assertEqual(view["funds_cents"], funds0)
        self.assertEqual(
            view["service_obligations_reserved_cents"],
            reserved0 + 190)

    def test_settlement_entry_draws_funded_obligation(self):
        before = self.account_view(self.acct_a)
        settled0 = before["settled_service_payments_cents"]
        funds0 = before["funds_cents"]
        r = self.place_order(MAIL_A)
        cid = r["crossing_id"]
        code, s = req(MAIL_A, "POST", "/settle", {
            "crossing_id": cid, "rail_ref": "specimen-card-ref"})
        self.assertEqual(code, 200, s)
        self.assertEqual(s["settlement_state"], "SETTLED")
        self.assertEqual(s["ledger_accounting"]["status"],
                         "recorded")
        view, ob = self.obligation_for(self.acct_a, cid)
        self.assertIsNotNone(ob)
        self.assertEqual(ob["status"], "SETTLED")
        self.assertEqual(view["settled_service_payments_cents"],
                         settled0 + 190)
        self.assertEqual(view["funds_cents"], funds0 - 190)

    def test_unfunded_obligation_visible_never_paid(self):
        r = self.place_order(MAIL_B)
        # External behavior unchanged: the order is ALLOW at the
        # same one price even though the ops account is empty.
        self.assertEqual(r["disposition"], "ALLOW")
        self.assertEqual(r["price_cents"], 300)
        self.assertEqual(r["ledger_accounting"]["status"],
                         "recorded")
        self.assertEqual(r["ledger_accounting"]["funding_status"],
                         "UNFUNDED")
        view, ob = self.obligation_for(self.acct_b,
                                       r["crossing_id"])
        self.assertIsNotNone(ob)
        self.assertEqual(ob["funding_status"], "UNFUNDED")
        self.assertEqual(ob["status"], "RECORDED")  # not settled
        self.assertEqual(view["funds_cents"], 0)
        self.assertEqual(
            view["unfunded_service_obligations_cents"], 190)
        self.assertEqual(view["settled_service_payments_cents"],
                         0)

    def test_customer_view_remains_one_price(self):
        code, offer = req(MAIL_A, "GET", "/offer")
        self.assertEqual(code, 200)
        letter = offer["classes"]["letter"]
        self.assertEqual(letter["base_cents"], 300)
        self.assertNotIn("print_induction_cost", letter)
        self.assertNotIn("cost", letter)
        r = self.place_order(MAIL_A)
        self.assertEqual(r["price_cents"], 300)
        self.assertNotIn("items", r)
        code, st = req(MAIL_A, "GET", "/verify/" + r["crossing_id"])
        self.assertEqual(code, 200, st)
        self.assertEqual(st["price_cents"], 300)


if __name__ == "__main__":
    unittest.main()
