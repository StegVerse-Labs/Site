#!/usr/bin/env python3
"""SPECIMEN product origin for the suite generated through the
suites on-ramp's hosted specimen run.

This is the generated specimen product's own x402 seller service —
the origin the 8374 router crawls, probes, and registers (Q-67
connection layer, hosted form). It stands in for what a real
generated product's origin would be: the product, reachable,
stating its own paid terms.

One paid resource: POST /determination-check — the product's
determination evidence check. Unpaid requests get the standard
x402 v1 402 challenge; a request carrying a cryptographically
valid EIP-3009 authorization to this product's payTo for exactly
the stated price is served the determination summary (the suite's
claims and their evidence surfaces, read from the suite the
product was generated as — the suite dir is read per-request from
state/CURRENT__SPECIMEN__SUITE.txt, so the product follows the
latest hosted specimen suite).

SPECIMEN throughout: the framework, its owner, and this service
are fictional/insider specimens proving the Q-67 connection layer
on the hosted on-ramp. The payTo is a specimen address generated
for this product (state/specimen_product_key.json, specimen-only);
any buyer in its history is an insider specimen buyer — never a
customer.

Env: SUITES_PRODUCT_PORT (default 8899).
"""
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))), "router-8374"))
import x402kit  # the rail's own x402 toolkit (vendored by the router)

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, "state")
PORT = int(os.environ.get("SUITES_PRODUCT_PORT", "8899"))
PRICE = 500  # micro-USDC — the specimen resource's stated price
RESOURCE_PATH = "/determination-check"

STATS = {"requests": 0, "paid_requests": 0, "challenges": 0,
         "served": 0}
LOCK = threading.Lock()

# Consumed payment nonces are REPLAY PROTECTION, not session state:
# they persist in the state directory so that no restart — a crash, a
# VM replacement, or (from 2026-11-22) this component's demand
# instantiation cycle — can ever resurrect a spent nonce as unspent.
# Before this, the set lived only in process memory and every
# residency restart silently emptied it.
NONCES_FILE = os.path.join(STATE, "specimen_product_nonces.json")


def _load_nonces():
    try:
        with open(NONCES_FILE, encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()


def _save_nonces():
    tmp = NONCES_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(sorted(NONCES), f)
    os.replace(tmp, NONCES_FILE)


NONCES = _load_nonces()


def _payto():
    with open(os.path.join(STATE, "specimen_product_key.json"),
              encoding="utf-8") as f:
        return json.load(f)["address"]


def _suite_dir():
    try:
        with open(os.path.join(STATE, "CURRENT__SPECIMEN__SUITE.txt"),
                  encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _claims():
    try:
        with open(os.path.join(_suite_dir(),
                               "INTAKE__RECORD__01.json"),
                  encoding="utf-8") as f:
            intake = json.load(f)
        return intake.get("claims") or [], intake.get("framework") or {}
    except Exception:
        return [], {}


def challenge(origin):
    return {"x402Version": 1,
            "error": "payment required",
            "accepts": [{"scheme": x402kit.SCHEME,
                         "network": x402kit.NETWORK,
                         "asset": x402kit.USDC_BASE,
                         "payTo": _payto(),
                         "maxAmountRequired": str(PRICE),
                         "resource": origin + RESOURCE_PATH,
                         "mimeType": "application/json",
                         "description": "SPECIMEN — hosted "
                                        "specimen product "
                                        "determination evidence "
                                        "check (insider specimen "
                                        "resource; not a customer "
                                        "offer)"}]}


def paid_payload(payer):
    claims, fw = _claims()
    return {"resource": "specimen-determination-check",
            "specimen": True,
            "note": "INSIDER SPECIMEN — the generated specimen "
                    "product's paid determination evidence check",
            "product": fw.get("name"),
            "suite": os.path.basename(_suite_dir().rstrip("/")),
            "claims": [{"id": c.get("id"),
                        "statement": c.get("statement"),
                        "evidence_surface": c.get("evidence_surface")}
                       for c in claims],
            "paid": True, "amount_micro_usdc": PRICE,
            "payer": payer}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj, sort_keys=True).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _origin(self):
        return f"http://127.0.0.1:{PORT}"

    def do_GET(self):
        if self.path == "/.well-known/x402":
            self._send(200, {"version": 1,
                             "resources": [self._origin()
                                           + RESOURCE_PATH]})
        elif self.path == "/openapi.json":
            self._send(200, {
                "openapi": "3.0.0",
                "info": {"title": "Hosted specimen product "
                                  "(SPECIMEN)",
                         "version": "1"},
                "paths": {RESOURCE_PATH: {"post": {
                    "x-payment-info": {
                        "price_micro_usdc": PRICE,
                        "asset": x402kit.USDC_BASE,
                        "network": x402kit.NETWORK,
                        "payTo": _payto()},
                    "responses": {"200": {"description":
                                          "the determination "
                                          "evidence check"},
                                  "402": {"description":
                                          "payment required"}}}}}})
        elif self.path == "/stats":
            with LOCK:
                self._send(200, dict(STATS))
        elif self.path == "/health":
            self._send(200, {"status": "ok",
                             "service": "suites-specimen-product",
                             "specimen": True, "payTo": _payto(),
                             "price_micro_usdc": PRICE,
                             "resource": RESOURCE_PATH,
                             "suite": os.path.basename(
                                 _suite_dir().rstrip("/"))})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != RESOURCE_PATH:
            self._send(404, {"error": "not found"})
            return
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        with LOCK:
            STATS["requests"] += 1
        hdr = self.headers.get("PAYMENT-SIGNATURE") \
            or self.headers.get("X-PAYMENT")
        if not hdr:
            with LOCK:
                STATS["challenges"] += 1
            self._send(402, challenge(self._origin()))
            return
        with LOCK:
            STATS["paid_requests"] += 1
        payload = x402kit.decode_payment_header(hdr)
        if payload is None:
            self._send(400, {"error": "PAYMENT_PAYLOAD_MALFORMED"})
            return
        try:
            ev = x402kit.verify_authorization(
                payload, _payto(), PRICE, int(time.time()))
        except x402kit.VerifyFail as e:
            self._send(403, {"error": e.code,
                             "failed_predicate": e.predicate})
            return
        with LOCK:
            if ev["nonce"] in NONCES:
                self._send(403, {"error": "PAYMENT_NONCE_REUSED"})
                return
            NONCES.add(ev["nonce"])
            _save_nonces()
            STATS["served"] += 1
        self._send(200, paid_payload(ev["from"]))


class StampedServer(ThreadingHTTPServer):
    """Server that stamps every act it serves and counts in-flight acts.

    In demand-instantiated mode the idle watchdog reads these stamps:
    the instance dismisses itself only when no act is in flight and
    none has arrived for the idle window. Durable state (the key, the
    consumed-nonce set) lives in the state directory; this process is
    a projection of that record, born by an act and dismissed by the
    absence of one.
    """

    daemon_threads = True
    last_activity = 0.0
    busy = 0

    def process_request(self, request, client_address):
        self.last_activity = time.time()
        self.busy += 1
        try:
            super().process_request(request, client_address)
        except Exception:
            self.busy -= 1
            raise

    def shutdown_request(self, request):
        self.last_activity = time.time()
        self.busy = max(0, self.busy - 1)
        super().shutdown_request(request)


def _idle_watchdog(server, idle_secs):
    while True:
        time.sleep(2)
        if server.busy == 0 and \
                time.time() - server.last_activity > idle_secs:
            print("suites-specimen-product idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    idle_secs = int(os.environ.get(
        "SUITES_PRODUCT_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        # Demand instantiation: systemd holds the listening socket and
        # started this process BECAUSE an act arrived on it.
        srv = StampedServer(("127.0.0.1", PORT), Handler,
                            bind_and_activate=False)
        srv.socket = socket.socket(fileno=3)
        srv.server_address = srv.socket.getsockname()
        srv.last_activity = time.time()
        print(f"suites specimen product instantiated by an act on "
              f"{srv.server_address} payTo={_payto()} price={PRICE} "
              f"resource={RESOURCE_PATH}", flush=True)
    else:
        srv = StampedServer(("127.0.0.1", PORT), Handler)
        srv.last_activity = time.time()
        print(f"suites specimen product on 127.0.0.1:{PORT} "
              f"payTo={_payto()} price={PRICE} "
              f"resource={RESOURCE_PATH}", flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(srv, idle_secs), daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
