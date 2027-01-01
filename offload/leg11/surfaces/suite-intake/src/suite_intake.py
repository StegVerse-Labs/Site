#!/usr/bin/env python3
"""Suite intake + collection — the collection half of the
stegverse.com GEN 02 offers surface (PRICE SCHEDULE 01).

stegverse.com sells the Operational Suite, but until this service
there was no way for a buyer to actually take one. This service is
that way:

  GET  /offer       PUBLIC: the machine-readable offer — Operational
                    Suite $150.00/mo regular, $100.00/mo Student
                    Price (PRICE SCHEDULE 01; these prices only).
                    First month payable at order.
  POST /suite/order PUBLIC: x402-gated order. Without a payment
                    proof it answers 402 with the challenge (the two
                    rails and the tier amount). With a proof it
                    verifies server-side against the rails' own
                    chain records (payment_verify.py — the 8374
                    chain export or a 4LPH4 chain read) and, on a
                    verified payment, appends the intake record and
                    consumes the proof forever.
  GET  /intakes     the intake record (count + list).
  GET  /health      liveness.

An order is an INTAKE: payment collects the first month; fulfillment
is the suite build by the Build Lanes against the intake record.
This service holds no keys and moves no money — payments settle on
the existing rails and are only verified here against their chains.

Every failure is FAIL_CLOSED with the exact predicate in the
six-field grammar. A caller-asserted payment reference buys nothing.

Port via SUITE_INTAKE_PORT (default 8816). State dir via
SUITE_INTAKE_STATE. Stdlib only. Demand-instantiated under systemd
socket activation; the instance dismisses itself when idle.
"""
import json
import os
import socket
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import payment_verify as pv

PORT = int(os.environ.get("SUITE_INTAKE_PORT", "8816"))
STATE = os.environ.get("SUITE_INTAKE_STATE",
                       os.path.join(HERE, "state"))
os.makedirs(STATE, exist_ok=True)

SERVICE = "suite-intake"
SCHEDULE = "PRICE SCHEDULE 01"

# The prices of record (PRICE SCHEDULE 01) — these only, never others.
TIERS = {
    "regular": {"tier": "regular", "name": "Operational Suite",
                "price_usd": 150.00},
    "student": {"tier": "student",
                "name": "Operational Suite — Student Price",
                "price_usd": 100.00},
}

_last_hit = [time.time()]


def _read_jsonl(path):
    out = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        continue
    return out


def _state_jsonl(name):
    return _read_jsonl(os.path.join(STATE, name))


def _append_jsonl(name, obj):
    with open(os.path.join(STATE, name), "a") as f:
        f.write(json.dumps(obj) + "\n")


def load_intakes():
    return _state_jsonl("intake.jsonl")


def consumed_proof_keys():
    return {c["proof_key"] for c in _state_jsonl("consumed_proofs.jsonl")}


def offer_doc():
    return {
        "service": SERVICE,
        "offer": "OFFER__SUITE_INTAKE__01",
        "schedule": SCHEDULE,
        "product": "Operational Suite (StegVerse LLC)",
        "tiers": [
            {**TIERS["regular"], "period": "month",
             "first_month_payable_at_order": True},
            {**TIERS["student"], "period": "month",
             "first_month_payable_at_order": True},
        ],
        "terms": {
            "order_is": "an intake — the first month is collected at "
                        "order; fulfillment is the suite build by "
                        "the Build Lanes against the intake record",
            "contact": "the buyer supplies a contact/address string "
                       "at order; it is recorded on the intake",
        },
        "payment": {
            "rails": [
                {"rail": "8374", "network": "eip155:8453",
                 "asset": "USDC",
                 "pay_via": "https://8374.stegverse.org/crossing",
                 "proof": {"payment_proof": {
                     "rail": "8374", "pair_id": "<pair id from the "
                     "crossing receipt>"}}},
                {"rail": "4lph4", "network": "tron",
                 "asset": "USDT-TRC20",
                 "pay_via": "https://4lph4.stegverse.org/offer",
                 "proof": {"payment_proof": {
                     "rail": "4lph4", "txid": "<tron txid of the "
                     "transfer to the receptor>"}}},
            ],
            "order": "POST /suite/order",
            "verification": "server-side against the rails' own "
                            "chain records; a verified proof is "
                            "consumed once and can never record a "
                            "second intake",
        },
        "public_binding": "NOT_PLACED — this origin is node-local; "
                          "the standing predicate stands in the "
                          "README",
    }


def challenge(tier, price):
    need = int(round(price * 1_000_000))
    return {
        "x402Version": 1,
        "disposition": "PAYMENT_REQUIRED",
        "resource": "POST /suite/order",
        "tier": tier,
        "amount_usd": price,
        "accepts": [
            {"rail": "8374", "scheme": "crossing-pair",
             "network": "eip155:8453", "asset": "USDC",
             "amount_micro_usdc": need,
             "pay_via": "https://8374.stegverse.org/crossing",
             "proof": {"payment_proof": {
                 "rail": "8374", "pair_id": "<pair id from the "
                 "crossing receipt>"}}},
            {"rail": "4lph4", "scheme": "tron-transfer",
             "network": "tron", "asset": "USDT-TRC20",
             "amount_base_units": need,
             "pay_via": "https://4lph4.stegverse.org/offer",
             "proof": {"payment_proof": {
                 "rail": "4lph4", "txid": "<tron txid of the "
                 "transfer to the receptor>"}}},
        ],
        "note": "settle a crossing for at least the tier price, "
                "then re-POST with the payment_proof; proofs are "
                "verified server-side against the rails' chain "
                "records and consumed once",
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, code=200, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(body)

    def do_HEAD(self):
        # HEAD mirrors GET's status and headers with no body.
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def do_GET(self):
        _last_hit[0] = time.time()
        p = urlparse(self.path).path
        try:
            if p == "/health":
                self._send({"status": "ok", "service": SERVICE,
                            "port": PORT})
            elif p == "/offer":
                self._send(offer_doc())
            elif p == "/intakes":
                intakes = load_intakes()
                self._send({"count": len(intakes),
                            "intakes": intakes})
            else:
                self._send({"error": "not found"}, 404)
        except Exception as e:
            self._send({"error": f"{type(e).__name__}: {e}"}, 500)

    def do_POST(self):
        _last_hit[0] = time.time()
        p = urlparse(self.path).path
        if p != "/suite/order":
            self._send({"error": "not found"}, 404)
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            body = {}
        self._order(body)

    def _order(self, body):
        """The public order: an intake is recorded ONLY against a
        payment proof verified server-side against the rails' own
        chain records (payment_verify). A caller-asserted reference
        buys nothing. A verified proof is consumed forever — it can
        never record a second intake."""
        tier = TIERS.get(body.get("tier") or "")
        if tier is None:
            self._send({"error": "unknown tier"}, 400)
            return
        price = tier["price_usd"]
        contact = (body.get("contact") or "").strip()
        if not contact:
            self._send({"disposition": "FAIL_CLOSED", **pv.sixfield(
                "ORDER_CONTACT_REQUIRED",
                "the order carries a buyer-supplied contact/address "
                "string for the intake record",
                "a contact string on the order",
                "POST /suite/order with contact set",
                "re-present the order with the contact; nothing is "
                "verified or consumed without it")}, 422)
            return
        proof = body.get("payment_proof")
        if not proof:
            if body.get("payment_ref"):
                # an asserted reference is an attempted proof, and
                # it buys nothing — fail closed, do not challenge
                self._send({"disposition": "FAIL_CLOSED",
                            **pv.sixfield(
                    "PAYMENT_PROOF_MALFORMED",
                    "payment is proven by a verifiable proof "
                    "(payment_proof naming a rail), never by a "
                    "caller-asserted reference",
                    "a payment_proof of the form {rail, pair_id} "
                    "or {rail, txid}",
                    "POST /suite/order with a well-formed "
                    "payment_proof",
                    "settle a crossing on a named rail and present "
                    "its proof")}, 422)
                return
            self._send(challenge(tier["tier"], price), 402)
            return
        rail = proof.get("rail")
        if rail == "8374":
            ok, res = pv.verify_8374(proof.get("pair_id"), price)
            proof_key = f"8374:{proof.get('pair_id')}"
        elif rail in ("4lph4", "tron"):
            ok, res = pv.verify_4lph4(proof.get("txid"), price)
            proof_key = f"4lph4:{proof.get('txid')}"
        else:
            ok, res = False, pv.sixfield(
                "PAYMENT_PROOF_MALFORMED",
                "the proof names a rail — 8374 with a pair_id, or "
                "4lph4 with a txid",
                "a payment_proof of the form {rail, pair_id} or "
                "{rail, txid}",
                "POST /suite/order with a well-formed payment_proof",
                "settle a crossing on a named rail and present its "
                "proof")
            proof_key = None
        if not ok:
            self._send({"disposition": "FAIL_CLOSED", **res}, 422)
            return
        if proof_key in consumed_proof_keys():
            self._send({"disposition": "FAIL_CLOSED", **pv.sixfield(
                "PROOF_ALREADY_CONSUMED",
                "a payment proof records exactly one intake; this "
                "proof already stands consumed in the record",
                "a fresh, unconsumed payment proof",
                "POST /suite/order with a new crossing's proof",
                "settle a new crossing and present its proof")}, 422)
            return
        now = datetime.now(timezone.utc).isoformat()
        intake_id = f"SUITE-INTAKE-{len(load_intakes()) + 1:06d}"
        record = {"intake_id": intake_id, "tier": tier["tier"],
                  "name": tier["name"], "amount_usd": price,
                  "schedule": SCHEDULE, "contact": contact,
                  "payment_proof_key": proof_key,
                  "payment_evidence": res, "ordered_at": now,
                  "state": "INTAKE_RECORDED"}
        _append_jsonl("intake.jsonl", record)
        _append_jsonl("consumed_proofs.jsonl",
                      {"proof_key": proof_key,
                       "intake_id": intake_id, "consumed_at": now,
                       "evidence": res})
        self._send({
            "disposition": "ALLOW",
            "receipt": {
                "intake_id": intake_id, "tier": tier["tier"],
                "amount_usd": price, "schedule": SCHEDULE,
                "contact": contact, "ordered_at": now,
                "payment_evidence": res,
                "fulfillment": "intake recorded — fulfillment is "
                               "the suite build by the Build Lanes "
                               "against this intake record"}})


def idle_watch():
    while True:
        time.sleep(30)
        if time.time() - _last_hit[0] > 240:
            os._exit(0)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler,
                              bind_and_activate=False)
    if os.environ.get("LISTEN_FDS"):
        srv.socket = socket.socket(fileno=3)
        srv.server_address = srv.socket.getsockname()
    else:
        srv.server_bind()
        srv.server_activate()
    threading.Thread(target=idle_watch, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
