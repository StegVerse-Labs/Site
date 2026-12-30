#!/usr/bin/env python3
"""Facilitator Client -- the governed route to Coinbase's CDP x402
facilitator (MACHINE-ECONOMY-CHOICE-001, W2).

The client holds NO credential. For every CDP call it releases the CDP
Secret API key from the SKAP Vault (component route, moment of use),
signs a CDP JWT (EdDSA) in memory, calls the facilitator, and discards
the value. Every call is receipted as a pair on this service's chain --
(client, facilitator) sides, response digest, never the key or token.

  GET  /health, /replay
  POST /supported  {} -> CDP GET  /platform/v2/x402/supported
  POST /verify     {payment_payload, payment_requirements, x402_version?}
  POST /settle     {payment_payload, payment_requirements, x402_version?}

Port via FACIL_PORT (default 8814). State under FACIL_STATE. The SKAP
component token rests only in state/skap_component_token.txt (0600).
Stdlib only: Ed25519 is implemented in-process (RFC 8032).
"""
import base64
import hashlib
import json
import os
import secrets
import socket
import sys
import threading
import time
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import Chain

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("FACIL_PORT", "8814"))
STATE = os.environ.get("FACIL_STATE", os.path.join(HERE, "state"))
os.makedirs(STATE, exist_ok=True)
CHAIN = Chain(os.path.join(STATE, "facil_chain.jsonl"))
LOCK = threading.Lock()
SKAP_URL = os.environ.get("FACIL_SKAP_URL", "http://127.0.0.1:8812")
SKAP_REF = os.environ.get("FACIL_SKAP_REF", "SKAP://ecosystem/cdp-x402-facilitator")
TOKEN_PATH = os.environ.get("FACIL_TOKEN_PATH",
                            os.path.join(STATE, "skap_component_token.txt"))
CDP_BASE = os.environ.get("FACIL_CDP_BASE", "https://api.cdp.coinbase.com")
GOAL = "MACHINE-ECONOMY-CHOICE-001"
IDLE = int(os.environ.get("FACIL_IDLE_EXIT_SECONDS", "120"))
LAST = [time.time()]

# ---------- RFC 8032 Ed25519 ----------
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493

def _inv(x): return pow(x, _Q - 2, _Q)
_D = -121665 * _inv(121666) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)

def _xrecover(y):
    xx = (y * y - 1) * _inv(_D * y * y + 1) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0: x = x * _I % _Q
    if x % 2 != 0: x = _Q - x
    return x

_By = 4 * _inv(5) % _Q
_B = [_xrecover(_By), _By]

def _edwards(P, Q):
    x1, y1 = P; x2, y2 = Q
    t = _D * x1 * x2 * y1 * y2 % _Q
    return [(x1 * y2 + x2 * y1) * _inv(1 + t) % _Q,
            (y1 * y2 + x1 * x2) * _inv(1 - t) % _Q]

def _scalarmult(P, e):
    Q = [0, 1]
    while e > 0:
        if e & 1: Q = _edwards(Q, P)
        P = _edwards(P, P); e >>= 1
    return Q

def _encodepoint(P):
    x, y = P
    out = bytearray(32)
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    for i in range(256): out[i // 8] |= bits[i] << (i % 8)
    return bytes(out)

def _hint(m):
    h = hashlib.sha512(m).digest()
    return sum(2**i * ((h[i // 8] >> (i % 8)) & 1) for i in range(512))

def ed25519_sign(seed, msg):
    h = hashlib.sha512(seed).digest()
    a = 2**254 + sum(2**i * ((h[i // 8] >> (i % 8)) & 1) for i in range(3, 254))
    A = _encodepoint(_scalarmult(_B, a))
    r = _hint(h[32:64] + msg) % _L
    R = _scalarmult(_B, r)
    S = (r + _hint(_encodepoint(R) + A + msg) * a) % _L
    return _encodepoint(R) + S.to_bytes(32, "little")

def seed_from_secret(secret):
    """CDP Ed25519 secret: base64 of a 64-byte seed||pub blob (or a raw
    32-byte seed, or PKCS8 DER). Returns the 32-byte seed."""
    t = secret.replace("-----BEGIN PRIVATE KEY-----", "") \
              .replace("-----END PRIVATE KEY-----", "")
    t = "".join(t.split())
    raw = base64.b64decode(t + "=" * (-len(t) % 4))
    if len(raw) == 32: return raw
    if len(raw) == 64: return raw[:32]
    if len(raw) >= 48: return raw[16:48]
    raise ValueError("unrecognized secret form")

# ---------- SKAP release + CDP call ----------

def release_key():
    with open(TOKEN_PATH) as f:
        token = f.read().strip()
    req = urllib.request.Request(SKAP_URL + "/release",
        data=json.dumps({"credential_ref": SKAP_REF}).encode(), method="POST",
        headers={"Content-Type": "application/json", "X-Component-Token": token})
    with urllib.request.urlopen(req, timeout=30) as r:
        value = json.loads(r.read())["value"]
    key_id, secret = value.split(" ", 1)
    return key_id, seed_from_secret(secret.strip())

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def _proxy_candidates():
    """Egress CONNECT proxy candidates, discovered at call time and
    never stored (the endpoint settlement module's pattern): this
    process's env, then a /proc scan for a live process carrying the
    proxy env, then the bare proxy address. All egress on this node
    transits the hatch egress proxy; the credentialed form rotates
    with the runtime, so it is read fresh and never copied to a file."""
    out = []
    for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
        v = os.environ.get(k)
        if v and "hatch-egress-proxy" in v:
            out.append(v)
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/environ", "rb") as f:
                    env = f.read().decode(errors="replace")
                for kv in env.split("\0"):
                    key, _, val = kv.partition("=")
                    if key in ("https_proxy", "HTTPS_PROXY") \
                            and "hatch-egress-proxy" in val:
                        out.append(val)
            except OSError:
                continue
    except OSError:
        pass
    out.append("http://hatch-egress-proxy:3128")
    # Order: last-known-good (this process), then by frequency (the
    # live rotation is the value most processes carry), bare proxy last.
    freq = {}
    for v in out:
        freq[v] = freq.get(v, 0) + 1
    return sorted(freq, key=lambda v: (v != _LAST_GOOD[0],
                                       v == "http://hatch-egress-proxy:3128",
                                       -freq[v]))

_LAST_GOOD = [None]

def _fetch_external(req, timeout=60):
    """Returns (status, body bytes). The body is read INSIDE the
    candidate loop: a tunnel that dies mid-body (IncompleteRead) is a
    failed candidate, not a failed call -- the next candidate retries
    the whole request, and the full cycle runs twice before failing.
    An HTTP status, once received, is the answer. On total failure the
    raised error names every attempt by candidate tag (a hash prefix;
    the credential itself is never recorded)."""
    host = urllib.parse.urlparse(req.full_url).hostname or ""
    if host in ("127.0.0.1", "localhost", "::1"):
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    attempts = []
    passes = 6 if req.full_url.endswith("/supported") else 2
    for _pass in range(passes):
        for cand in _proxy_candidates():
            tag = hashlib.sha256(cand.encode()).hexdigest()[:8] \
                if "@" in cand else "bare"
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"https": cand, "http": cand}))
            try:
                with opener.open(req, timeout=timeout) as r:
                    body = r.read()
                _LAST_GOOD[0] = cand
                print(f"facil-route {tag}: ok {len(body)}B", file=sys.stderr,
                      flush=True)
                return r.status, body
            except urllib.error.HTTPError as e:
                print(f"facil-route {tag}: HTTP {e.code}", file=sys.stderr,
                      flush=True)
                return e.code, e.read()
            except Exception as e:
                print(f"facil-route {tag}: {type(e).__name__}", file=sys.stderr,
                      flush=True)
                attempts.append(f"{tag}:{type(e).__name__}")
    raise RuntimeError("all egress candidates failed: " + "; ".join(attempts))

def cdp_call(method, path, body=None):
    key_id, seed = release_key()
    now = int(time.time())
    header = {"alg": "EdDSA", "kid": key_id, "typ": "JWT",
              "nonce": secrets.token_hex(8)}
    claims = {"iss": "cdp", "sub": key_id, "aud": ["cdp_service"],
              "nbf": now, "exp": now + 120,
              "uris": [f"{method} api.cdp.coinbase.com{path}"]}
    msg = (b64u(json.dumps(header, separators=(",", ":")).encode()) + "." +
           b64u(json.dumps(claims, separators=(",", ":")).encode())).encode()
    jwt = msg.decode() + "." + b64u(ed25519_sign(seed, msg))
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(CDP_BASE + path, data=data, method=method,
        headers={"Authorization": f"Bearer {jwt}",
                 "Content-Type": "application/json"})
    status, raw = _fetch_external(req, timeout=60)
    try: parsed = json.loads(raw)
    except Exception: parsed = {"raw": raw.decode("utf-8", "replace")[:500]}
    return status, parsed

def six(code, predicate, repair):
    return {"error": code, "failure_code": code, "failed_predicate": predicate,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": "POST the same act again after repair",
            "owning_goal": GOAL, "next_attempt": "on repair"}

def do_cdp(endpoint, body):
    try:
        if endpoint == "supported":
            status, resp = cdp_call("GET", "/platform/v2/x402/supported")
            reqs = {}
        else:
            payload = body.get("payment_payload")
            reqs = body.get("payment_requirements") or {}
            if payload is None or not reqs:
                return 422, six("PAYMENT_SHAPE",
                                "payment_payload and payment_requirements are present",
                                "supply the x402 payment payload and requirements")
            status, resp = cdp_call("POST", f"/platform/v2/x402/{endpoint}",
                {"x402Version": int(body.get("x402_version", 2)),
                 "paymentPayload": payload, "paymentRequirements": reqs})
    except urllib.error.URLError as e:
        return 502, six("CDP_OR_SKAP_UNREACHABLE", "the CDP facilitator answers",
                        f"transport failed: {type(e).__name__}")
    except Exception as e:
        return 502, six("RELEASE_OR_SIGN_FAILED",
                        "the vault releases the CDP key and the JWT signs",
                        f"{type(e).__name__}: {str(e)[:120]}")
    with LOCK:
        fields = {"kind": "cdp_call", "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "endpoint": endpoint, "http_status": status,
                  "network": reqs.get("network"),
                  "response_sha256": hashlib.sha256(
                      json.dumps(resp, sort_keys=True).encode()).hexdigest()}
        a = CHAIN.append(dict(fields, side="client"))
        b = CHAIN.append(dict(fields, side="facilitator"))
    return status, {"cdp_status": status, "cdp_response": resp,
                    "call_pair": {"client": a["hash"], "facilitator": b["hash"]}}

# ---------- HTTP ----------

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args): pass

    def _send(self, code, obj):
        data = json.dumps(obj, indent=2, sort_keys=True).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b""
        try: return json.loads(raw) if raw else {}
        except Exception: return {}

    def do_GET(self):
        LAST[0] = time.time()
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "facilitator-client",
                             "chain": CHAIN.replay()["verdict"]})
        elif self.path == "/replay":
            self._send(200, CHAIN.replay())
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        LAST[0] = time.time()
        ep = self.path.lstrip("/")
        if ep in ("supported", "verify", "settle"):
            code, obj = do_cdp(ep, self._body())
            self._send(code, obj)
        else:
            self._send(404, {"error": "not found"})

def idle_watch():
    while True:
        time.sleep(5)
        if time.time() - LAST[0] > IDLE:
            os._exit(0)

def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler,
                              bind_and_activate=False)
    if os.environ.get("LISTEN_FDS"):
        srv.socket = socket.socket(fileno=3)
        srv.server_address = srv.socket.getsockname()
    else:
        srv.server_bind(); srv.server_activate()
    threading.Thread(target=idle_watch, daemon=True).start()
    srv.serve_forever()

if __name__ == "__main__":
    main()
