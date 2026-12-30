#!/usr/bin/env python3
"""Receipt Mailer -- gate-bound email custody for service receipts.

A service that sells the $1.00 email option never holds the
submitter's address in its own records. It opens a HOLD here:
the address rests in this component's spool, bound to a gate
reference (the transaction it serves). Notifications fire at
the transaction's receipted transitions. When the transaction
completes, the final notification is sent and the address is
DESTROYED -- the destruction itself a chain entry naming the
gate that released it. A transaction that closes without
completing destroys the address at its closing instead. The
address never outlives its transaction, in any outcome.

The chain carries only the address's SHA-256 -- never the
address. Message bodies spool only while a delivery is
PENDING; a sent body is destroyed with the send.

Delivery transport: SMTP. REQUIREMENT (the owner, 2026-11-25):
email transport is SKAP-custody transport. The ecosystem holds
zero credentials (standing since 2026-10-29; all ecosystem
security material lives in the ecosystem SKAP Vault inside the
KV, under TV/TVC authority) -- so the sending credential is
NEVER stored here or in any component. state/smtp.json carries
routing data only {host, port, user, from_addr, starttls,
credential_ref}, where credential_ref names the vault entry.
At send time the value is obtained through the governed
release route (SKAP_RELEASE_URL) and held in memory only for
that send. A config carrying a raw password is out-of-custody
by definition: the mailer refuses it and records the delivery
OUT_OF_CUSTODY. With no release route configured, every
delivery stands PENDING -- receipted as pending, never claimed
sent -- and POST /flush retries all pending deliveries once a
route exists.
"""
import hashlib
import json
import os
import secrets
import smtplib
import threading
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import Chain

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("RM_PORT", "8811"))
STATE = os.environ.get("RM_STATE", os.path.join(HERE, "state"))
HOLDS_PATH = os.path.join(STATE, "holds.json")
PENDING_DIR = os.path.join(STATE, "pending")
CHAIN_PATH = os.path.join(STATE, "notify_chain.jsonl")
TOKEN_PATH = os.environ.get(
    "RM_TOKEN_PATH", os.path.join(STATE, "token.txt"))
SMTP_PATH = os.environ.get(
    "RM_SMTP_FILE", os.path.join(STATE, "smtp.json"))

os.makedirs(STATE, exist_ok=True)
os.makedirs(PENDING_DIR, exist_ok=True)
if not os.path.exists(TOKEN_PATH):
    with open(TOKEN_PATH, "w") as f:
        f.write(secrets.token_hex(24))
with open(TOKEN_PATH) as f:
    TOKEN = f.read().strip()

CHAIN = Chain(CHAIN_PATH)
LOCK = threading.Lock()
LAST = [time.time()]


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_holds():
    if not os.path.exists(HOLDS_PATH):
        return {}
    with open(HOLDS_PATH) as f:
        return json.load(f)


def save_holds(holds):
    tmp = HOLDS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(holds, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, HOLDS_PATH)


def pending_path(did):
    return os.path.join(PENDING_DIR, did + ".json")


def spool_body(did, stage, subject, body):
    p = pending_path(did)
    items = []
    if os.path.exists(p):
        with open(p) as f:
            items = json.load(f)
    items.append({"stage": stage, "subject": subject, "body": body})
    with open(p, "w") as f:
        json.dump(items, f)


def drop_body(did, stage):
    p = pending_path(did)
    if not os.path.exists(p):
        return
    with open(p) as f:
        items = json.load(f)
    items = [i for i in items if i["stage"] != stage]
    if items:
        with open(p, "w") as f:
            json.dump(items, f)
    else:
        os.remove(p)


def smtp_config():
    if not os.path.exists(SMTP_PATH):
        return None
    with open(SMTP_PATH) as f:
        return json.load(f)


def release_credential(ref):
    """The governed release route: the SKAP Vault releases the
    named credential's value for this one use, under TV/TVC
    authority, receipted on the vault's side. Returns the value,
    or None when no release route is configured -- the delivery
    then stands PENDING on the correct thing."""
    url = os.environ.get("SKAP_RELEASE_URL")
    if not url or not ref:
        return None
    import urllib.request
    req = urllib.request.Request(
        url, data=json.dumps({"credential_ref": ref}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8")).get("value")


def send_email(to, subject, body):
    """Returns SENT, PENDING when no transport is configured or
    the vault release route is absent, or OUT_OF_CUSTODY when
    the config carries a raw credential (refused by design).
    A transport failure raises; the caller records it."""
    cfg = smtp_config()
    if cfg is None:
        return "PENDING"
    if cfg.get("password"):
        return "OUT_OF_CUSTODY"
    password = release_credential(cfg.get("credential_ref"))
    if not password:
        return "PENDING"
    msg = EmailMessage()
    msg["From"] = cfg["from_addr"]
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if cfg.get("starttls", True):
        s = smtplib.SMTP(cfg["host"], int(cfg["port"]), timeout=30)
        s.starttls()
    else:
        s = smtplib.SMTP_SSL(cfg["host"], int(cfg["port"]), timeout=30)
    try:
        s.login(cfg["user"], password)
        s.send_message(msg)
    finally:
        s.quit()
    return "SENT"


def valid_email(addr):
    if not addr or len(addr) > 254 or " " in addr:
        return False
    if addr.count("@") != 1:
        return False
    local, dom = addr.split("@")
    return bool(local) and "." in dom and not dom.startswith(".")


def _deliver(did, hold, stage, subject, body):
    """One notification attempt. Records the chain entry and the
    body's fate: destroyed on SENT, spooled on PENDING."""
    try:
        state = send_email(hold["to"], subject, body)
    except Exception as e:
        state = "FAILED"
        spool_body(did, stage, subject, body)
        CHAIN.append({"kind": "notification", "delivery_id": did,
                      "gate_ref": hold["gate_ref"], "stage": stage,
                      "state": state, "error": str(e)[:200],
                      "ts": now_iso()})
        return state
    if state == "SENT":
        drop_body(did, stage)
    else:
        spool_body(did, stage, subject, body)
    CHAIN.append({"kind": "notification", "delivery_id": did,
                  "gate_ref": hold["gate_ref"], "stage": stage,
                  "state": state, "ts": now_iso()})
    return state


def do_hold(body):
    to = str(body.get("to", "")).strip()
    gate_ref = str(body.get("gate_ref", ""))
    subject = str(body.get("subject", "Your receipt"))
    text = str(body.get("body", ""))
    stage = str(body.get("stage", "submission"))
    if not valid_email(to):
        return 422, {"error": "a valid email address is required"}
    if not gate_ref:
        return 422, {"error": "gate_ref is required"}
    did = "NTF-" + hashlib.sha256(
        (to + "|" + gate_ref + "|" + now_iso()).encode()
    ).hexdigest()[:12].upper()
    with LOCK:
        holds = load_holds()
        hold = {"to": to, "gate_ref": gate_ref,
                "email_sha256": hashlib.sha256(
                    to.encode()).hexdigest(),
                "created_ts": now_iso(), "stages": {}}
        holds[did] = hold
        save_holds(holds)
        CHAIN.append({"kind": "hold", "delivery_id": did,
                      "gate_ref": gate_ref,
                      "email_sha256": hold["email_sha256"],
                      "ts": now_iso()})
        state = _deliver(did, hold, stage, subject, text)
        hold["stages"][stage] = state
        save_holds(holds)
    return 201, {"delivery_id": did, "gate_ref": gate_ref,
                 "stage": stage, "state": state}


def do_notify(did, body):
    stage = str(body.get("stage", "status"))
    subject = str(body.get("subject", "Your receipt -- update"))
    text = str(body.get("body", ""))
    with LOCK:
        holds = load_holds()
        hold = holds.get(did)
        if hold is None:
            return 404, {"error": "unknown or destroyed hold"}
        state = _deliver(did, hold, stage, subject, text)
        hold["stages"][stage] = state
        save_holds(holds)
    return 200, {"delivery_id": did, "stage": stage, "state": state}


def _destroy(did, hold, reason):
    holds = load_holds()
    holds.pop(did, None)
    save_holds(holds)
    p = pending_path(did)
    if os.path.exists(p):
        os.remove(p)
    CHAIN.append({"kind": "address_destroyed", "delivery_id": did,
                  "gate_ref": hold["gate_ref"],
                  "email_sha256": hold["email_sha256"],
                  "reason": reason, "ts": now_iso()})


def do_complete(did, body):
    subject = str(body.get("subject", "Your receipt -- complete"))
    text = str(body.get("body", ""))
    with LOCK:
        holds = load_holds()
        hold = holds.get(did)
        if hold is None:
            return 404, {"error": "unknown or destroyed hold"}
        state = _deliver(did, hold, "complete", subject, text)
        _destroy(did, hold, "gate_complete")
    return 200, {"delivery_id": did, "stage": "complete",
                 "state": state, "address_destroyed": True}


def do_destroy(did, body):
    """Destroy without a further send: for a transaction whose
    gate is the very act that opened the hold (e.g. an account
    deposit -- the funded receipt already sent IS the complete
    notification)."""
    reason = str((body or {}).get("reason", "gate_complete"))
    with LOCK:
        holds = load_holds()
        hold = holds.get(did)
        if hold is None:
            return 404, {"error": "unknown or destroyed hold"}
        _destroy(did, hold, reason)
    return 200, {"delivery_id": did, "address_destroyed": True}


def do_cancel(did):
    with LOCK:
        holds = load_holds()
        hold = holds.get(did)
        if hold is None:
            return 404, {"error": "unknown or destroyed hold"}
        _destroy(did, hold, "transaction_closed")
    return 200, {"delivery_id": did, "address_destroyed": True}


def do_flush():
    sent = 0
    retried = 0
    with LOCK:
        holds = load_holds()
        for did, hold in list(holds.items()):
            p = pending_path(did)
            if not os.path.exists(p):
                continue
            with open(p) as f:
                items = json.load(f)
            for item in items:
                retried += 1
                state = _deliver(did, hold, item["stage"],
                                 item["subject"], item["body"])
                if state == "SENT":
                    sent += 1
                    hold["stages"][item["stage"]] = "SENT"
            save_holds(holds)
    return 200, {"retried": retried, "sent": sent}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, obj, ctype="application/json"):
        if isinstance(obj, (dict, list)):
            data = json.dumps(obj, indent=1, sort_keys=True).encode()
        else:
            data = str(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorized(self):
        presented = self.headers.get("X-Notify-Token", "")
        return secrets.compare_digest(presented, TOKEN)

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n == 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        LAST[0] = time.time()
        p = self.path.split("?")[0]
        if p == "/health":
            self._send(200, {"status": "ok",
                             "service": "receipt-mailer",
                             "transport": "smtp" if smtp_config()
                             else "pending-only"})
        elif p == "/replay":
            self._send(200, CHAIN.replay())
        elif p.startswith("/holds/"):
            did = p[len("/holds/"):]
            hold = load_holds().get(did)
            if hold is None:
                self._send(404, {"error": "unknown or destroyed hold"})
            else:
                self._send(200, {"delivery_id": did,
                                 "gate_ref": hold["gate_ref"],
                                 "held": True,
                                 "stages": hold["stages"],
                                 "email_sha256": hold["email_sha256"]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        LAST[0] = time.time()
        if not self._authorized():
            self._send(403, {"error": "notify token required"})
            return
        p = self.path.split("?")[0]
        body = self._json_body()
        if p == "/holds":
            code, r = do_hold(body)
        elif p == "/flush":
            code, r = do_flush()
        elif p.startswith("/holds/") and p.endswith("/notify"):
            code, r = do_notify(p.split("/")[2], body)
        elif p.startswith("/holds/") and p.endswith("/complete"):
            code, r = do_complete(p.split("/")[2], body)
        elif p.startswith("/holds/") and p.endswith("/cancel"):
            code, r = do_cancel(p.split("/")[2])
        elif p.startswith("/holds/") and p.endswith("/destroy"):
            code, r = do_destroy(p.split("/")[2], body)
        else:
            code, r = 404, {"error": "not found"}
        self._send(code, r)


def idle_watch():
    while True:
        time.sleep(10)
        if time.time() - LAST[0] > 120:
            os._exit(0)


if __name__ == "__main__":
    threading.Thread(target=idle_watch, daemon=True).start()
    if os.environ.get("LISTEN_FDS"):
        import socket
        s = socket.socket(fileno=3)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H,
                                  bind_and_activate=False)
        srv.socket = s
        srv.server_address = s.getsockname()
        srv.serve_forever()
    else:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
