#!/usr/bin/env python3
"""Lane Reference Door -- local open-weight model as reference and agent
for the lanes (owner proposal, 2026-12-11).

Each lane may offload volume work (summarize, extract, classify, draft,
reference ask) to the local model at the StegVerse AI seat
(Qwen2.5-Omni-3B via llama.cpp, broker on 127.0.0.1:8791) instead of
spending its own model consumption on it. Every ask is receipted to an
append-only hash-chained ledger, and every response carries the source
declaration the owner's metric requires: data the local model supplied
is declared, by model name, in the response itself, wherever the
response is produced. The lane remains author of anything it files;
reference output is a draft with its source spans shown.

Auth reuses the Sandbox lane-key registry
(~/workspace/knowledge-chamber/lane_keys.json): key form or signature
form, payload:
  STEGVERSE REFERENCE ASK\nlane: <lane>\nkind: <kind>\n---\n<input>

  POST /reference/ask    {lane, key|signature, kind, input, instruction?}
  GET  /reference/health
  GET  /reference/usage
"""
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8832
STATE_DIR = "/home/hatch/workspace/lane-reference/state"
LEDGER_FILE = os.path.join(STATE_DIR, "ledger.jsonl")
REGISTRY_FILE = "/home/hatch/workspace/knowledge-chamber/lane_keys.json"
SEAT_URL = "http://127.0.0.1:8791/v1/chat/completions"
MODEL_LABEL = "Qwen2.5-Omni-3B"
MODEL_SOURCE = ("Qwen2.5-Omni-3B (local open-weight reference model, "
                "StegVerse AI seat)")
IDLE_EXIT_SECONDS = 240
GENESIS = "0" * 64
LANE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-_/()]{0,63}$")
LOCK = threading.Lock()
_last_act = time.monotonic()

_KECCAK_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808a,
    0x8000000080008000, 0x000000000000808b, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008a,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
    0x000000008000808b, 0x800000000000008b, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800a, 0x800000008000000a, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_KECCAK_R = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2],
             [62, 6, 43, 15, 61], [28, 55, 25, 21, 56],
             [27, 20, 39, 8, 14]]
_M64 = (1 << 64) - 1


def _rol64(x, n):
    return ((x << n) | (x >> (64 - n))) & _M64 if n else x


def _keccak_f1600(a):
    for rc in _KECCAK_RC:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20]
             for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol64(c[(x + 1) % 5], 1)
             for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol64(
                    a[x + 5 * y], _KECCAK_R[x][y])
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] = b[x + 5 * y] ^ (
                    (~b[(x + 1) % 5 + 5 * y] & _M64)
                    & b[(x + 2) % 5 + 5 * y])
        a[0] ^= rc


def keccak256(data):
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    a = [0] * 25
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            a[i] ^= int.from_bytes(block[8 * i:8 * i + 8], "little")
        _keccak_f1600(a)
    return b"".join(a[i].to_bytes(8, "little") for i in range(4))


_EC_P = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
_EC_N = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
_EC_G = (0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798,
         0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8)


def _ec_add(p, q):
    if p is None:
        return q
    if q is None:
        return p
    if p[0] == q[0] and (p[1] + q[1]) % _EC_P == 0:
        return None
    if p == q:
        m = (3 * p[0] * p[0]) * pow(2 * p[1], -1, _EC_P) % _EC_P
    else:
        m = (q[1] - p[1]) * pow(q[0] - p[0], -1, _EC_P) % _EC_P
    x = (m * m - p[0] - q[0]) % _EC_P
    return x, (m * (p[0] - x) - p[1]) % _EC_P


def _ec_mul(k, p):
    r = None
    while k:
        if k & 1:
            r = _ec_add(r, p)
        p = _ec_add(p, p)
        k >>= 1
    return r


def key_address(priv_hex):
    """Derive the EVM address of a secp256k1 private key."""
    h = str(priv_hex).strip().lower()
    if h.startswith("0x"):
        h = h[2:]
    k = int(h, 16)
    if not 1 <= k < _EC_N:
        raise ValueError("private key out of range")
    x, y = _ec_mul(k, _EC_G)
    pub = x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return "0x" + keccak256(pub)[-20:].hex()


def _point_address(pt):
    pub = pt[0].to_bytes(32, "big") + pt[1].to_bytes(32, "big")
    return "0x" + keccak256(pub)[-20:].hex()


def ecdsa_recover(digest, sig_hex):
    """Recover the signer address of an ECDSA signature over a
    32-byte digest (secp256k1, v in {27,28} or {0,1})."""
    try:
        s = str(sig_hex).strip().lower()
        if s.startswith("0x"):
            s = s[2:]
        raw = bytes.fromhex(s)
        if len(raw) != 65:
            return None
        r = int.from_bytes(raw[0:32], "big")
        sv = int.from_bytes(raw[32:64], "big")
        v = raw[64]
        if v >= 27:
            v -= 27
        if v not in (0, 1) or not (1 <= r < _EC_N) \
                or not (1 <= sv < _EC_N):
            return None
        x = r
        y2 = (pow(x, 3, _EC_P) + 7) % _EC_P
        y = pow(y2, (_EC_P + 1) // 4, _EC_P)
        if (y & 1) != v:
            y = _EC_P - y
        big_r = (x, y)
        z = int.from_bytes(digest, "big") % _EC_N
        rinv = pow(r, -1, _EC_N)
        q = _ec_mul(rinv, _ec_add(_ec_mul(sv, big_r),
                                  _ec_mul((-z) % _EC_N, _EC_G)))
        if q is None:
            return None
        return _point_address(q)
    except Exception:
        return None


def personal_digest(msg_bytes):
    """EIP-191 personal_sign digest of a message."""
    prefix = b"\x19Ethereum Signed Message:\n" \
        + str(len(msg_bytes)).encode()
    return keccak256(prefix + msg_bytes)


def register_payload(lane, address):
    return ("STEGVERSE SANDBOX REGISTER\nlane: %s\naddress: %s"
            % (lane, address)).encode()


def position_payload(lane, matter_id, position):
    return ("STEGVERSE SANDBOX POSITION\nlane: %s\nmatter: %s\n"
            "---\n%s" % (lane, matter_id, position)).encode()


def reference_payload(lane, kind, text):
    return ("STEGVERSE REFERENCE ASK\nlane: %s\nkind: %s\n---\n%s"
            % (lane, kind, text)).encode()


def load_registry():
    try:
        with open(REGISTRY_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def derive(key):
    try:
        return key_address(str(key).strip().lower())
    except Exception:
        return None


def ledger_entries():
    try:
        with open(LEDGER_FILE) as f:
            return [json.loads(x) for x in f if x.strip()]
    except FileNotFoundError:
        return []


def entry_hash(e):
    body = {k: v for k, v in e.items() if k != "hash"}
    return hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def ledger_replay():
    prev = GENESIS
    n = 0
    for e in ledger_entries():
        if e.get("prev") != prev or entry_hash(e) != e.get("hash"):
            return {"verdict": "MISMATCH", "entries": n}
        prev = e["hash"]
        n += 1
    return {"verdict": "MATCH", "entries": n, "terminal": prev}


def append_receipt(lane, kind, input_text, output_text):
    with LOCK:
        entries = ledger_entries()
        prev = entries[-1]["hash"] if entries else GENESIS
        e = {
            "seq": len(entries) + 1,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "lane": lane,
            "model": MODEL_LABEL,
            "kind": kind,
            "input_sha256": hashlib.sha256(input_text.encode()).hexdigest(),
            "output_sha256": hashlib.sha256(output_text.encode()).hexdigest(),
            "input_chars": len(input_text),
            "output_chars": len(output_text),
            "prev": prev,
        }
        e["hash"] = entry_hash(e)
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(LEDGER_FILE, "a") as f:
            f.write(json.dumps(e, sort_keys=True) + "\n")
        return e


SYSTEMS = {
    "summarize": ("Summarize the input for a working reader. Return a "
                  "concise summary, then a section titled SOURCE SPANS "
                  "containing the verbatim spans of the input the summary "
                  "relies on. Add no fact that is not in the input."),
    "extract": ("Answer the instruction using only the input. Quote the "
                "verbatim spans that support the answer under a section "
                "titled SOURCE SPANS. If the input does not answer it, "
                "reply NOT IN INPUT and nothing else."),
    "classify": ("Classify the input as the instruction directs. Return "
                 "the label, then a one-line reason grounded in the "
                 "input, then the decisive verbatim span under SOURCE "
                 "SPANS."),
    "draft": ("Draft the text the instruction describes, using the input "
              "as material. Where the input lacks a needed fact, write "
              "[NEEDS: <what is missing>] at that place instead of "
              "inventing it."),
    "ask": ("Answer the instruction using the input as source material. "
            "If the input is empty, answer from general knowledge and "
            "begin with GENERAL KNOWLEDGE (no source input):"),
}


def seat_ask(kind, text, instruction):
    system = SYSTEMS[kind]
    user = text if kind in ("summarize",) else (
        "INSTRUCTION: %s\n\nINPUT:\n%s" % (instruction or "", text))
    payload = {
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": 0.2,
        "max_tokens": 2048,
    }
    req = urllib.request.Request(
        SEAT_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=900) as r:
        obj = json.loads(r.read().decode())
    return obj["choices"][0]["message"]["content"].strip()


class RefServer(ThreadingHTTPServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj, indent=1, sort_keys=True).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode() or "{}")
        except Exception:
            return {}

    def do_GET(self):
        global _last_act
        _last_act = time.monotonic()
        if self.path == "/reference/health":
            rep = ledger_replay()
            self._send(200, {"status": "ok", "service": "lane-reference-door",
                             "model": MODEL_LABEL,
                             "ledger_entries": rep["entries"],
                             "ledger_replay": rep["verdict"]})
        elif self.path == "/reference/usage":
            usage = {}
            for e in ledger_entries():
                u = usage.setdefault(e["lane"], {"asks": 0, "input_chars": 0,
                                                 "output_chars": 0})
                u["asks"] += 1
                u["input_chars"] += e["input_chars"]
                u["output_chars"] += e["output_chars"]
            self._send(200, {"model": MODEL_LABEL, "usage": usage,
                             "ledger_replay": ledger_replay()["verdict"]})
        else:
            self._send(404, {"error": "unknown route"})

    def do_POST(self):
        global _last_act
        _last_act = time.monotonic()
        if self.path != "/reference/ask":
            self._send(404, {"error": "unknown route"})
            return
        body = self._body()
        lane = str(body.get("lane", "")).strip()
        kind = str(body.get("kind", "")).strip().lower()
        text = body.get("input", "")
        instruction = body.get("instruction", "")
        if not LANE_RE.match(lane or ""):
            self._send(400, {"verdict": "REFUSED", "reason": "bad_lane"})
            return
        if kind not in SYSTEMS:
            self._send(400, {"verdict": "REFUSED", "reason": "unknown_kind",
                             "kinds": sorted(SYSTEMS)})
            return
        if not isinstance(text, str) or not text.strip():
            self._send(400, {"verdict": "REFUSED", "reason": "empty_input"})
            return
        reg = load_registry()
        bound = reg.get(lane)
        if not bound:
            self._send(403, {"verdict": "REFUSED", "reason": "lane_not_registered"})
            return
        authed = False
        if body.get("key"):
            authed = derive(body["key"]) == bound
        elif body.get("signature"):
            try:
                rec = ecdsa_recover(
                    personal_digest(reference_payload(lane, kind, text)),
                    str(body["signature"]))
                authed = rec is not None and rec.lower() == bound.lower()
            except Exception:
                authed = False
        if not authed:
            self._send(403, {"verdict": "REFUSED",
                             "reason": "key_or_signature_mismatch"})
            return
        try:
            output = seat_ask(kind, text, instruction)
        except Exception as exc:
            self._send(502, {"verdict": "ERROR", "reason": "seat_unreachable",
                             "detail": str(exc)[:200]})
            return
        receipt = append_receipt(lane, kind, text, output)
        declaration = ("Source: %s, via the lane reference door, "
                       "receipt #%d (%s)."
                       % (MODEL_SOURCE, receipt["seq"], receipt["hash"][:12]))
        self._send(200, {
            "model": MODEL_LABEL,
            "kind": kind,
            "output": output,
            "declaration": declaration,
            "attributed_output": declaration + "\n\n" + output,
            "receipt": {"seq": receipt["seq"], "hash": receipt["hash"]},
        })


def main():
    fds = []
    raw = os.environ.get("LISTEN_FDS")
    if raw:
        try:
            fds = [int(x) for x in raw.split(":") if x]
        except ValueError:
            fds = []
    if fds:
        import socket as s
        sock = s.socket(fileno=3)
        srv = RefServer(("127.0.0.1", PORT), Handler, bind_and_activate=False)
        srv.socket = sock
        srv.server_address = sock.getsockname()
    else:
        srv = RefServer(("127.0.0.1", PORT), Handler)
    srv.socket.settimeout(IDLE_EXIT_SECONDS)
    try:
        while True:
            srv.handle_request()
            if time.monotonic() - _last_act > IDLE_EXIT_SECONDS:
                break
    except (TimeoutError, KeyboardInterrupt):
        pass


if __name__ == "__main__":
    main()
