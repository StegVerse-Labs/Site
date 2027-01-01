#!/usr/bin/env python3
"""Document Escrow -- custody for sensitive packages, held apart from
every table that references them.

The escrow-separation principle (Rigel, 2026-11-24, general form):
the sensitive package is never stored with the table; it is held in
a separate location and released only on the correct transition.
Boards hold records -- hashes, references, states -- never assets.
This component is that separate location for document bytes.

It knows nothing about briefs, grades, or money. It knows deposits,
release states, and reads under grant:

  POST /deposit  {brief_ref, role, filename, document_b64,
                  released_to: [...]} -> {escrow_ref, sha256, bytes}
                  A deposit pair is receipted (board, escrow).
  POST /release  {escrow_ref, to: "lawyer"|"client"|"destroy"|"kv:<LaneID>"}
                  A kv: release moves the document to another principal's
                  KV. It is ALLOW only when the deposit's released_to set
                  names that kv:<LaneID> -- the depositor's instruction is
                  the governance, carried in the deposit record. The pair's
                  second side is the receiving KV itself (release on the
                  escrow side, admission on the KV side, bound by hash).
                  The release transition, receipted as a pair.
                  "destroy" deletes the bytes and receipts the
                  destruction; custody ends.
  POST /read     {escrow_ref, grant: "client"|"lawyer"|"grade"}
                  Bytes are served only if the grant is in the
                  document's released_to set, or the grant is
                  "grade" for a deliverable (custody never moves
                  for grading; the read is receipted as a pair).
  GET  /verify/<escrow_ref>   metadata only -- never bytes.
  GET  /health, /chain/manifest.json, /replay

Every POST carries the board's service token (X-Board-Token).
The GET surface serves records only and is public at
escrow.stegverse.com (determined 2026-12-03): the board holds
records, and any reader can recompute what was held, what was
released to whom, and when -- without ever holding the bytes.
The bytes themselves move only on the token-gated POST doors.

Stdlib only. Demand-instantiated under systemd socket activation.
Port via DE_PORT (default 8807). State under DE_STATE.
"""

import base64
import json
import os
import secrets
import socket
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import ChainLog, canonical, sha256_hex

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("DE_PORT", "8807"))
STATE = os.environ.get("DE_STATE", os.path.join(HERE, "state"))
DOCS_DIR = os.path.join(STATE, "docs")
META_DIR = os.path.join(STATE, "meta")
CHAIN_PATH = os.path.join(STATE, "chain.jsonl")
TOKEN_PATH = os.environ.get(
    "DE_TOKEN_FILE", os.path.join(STATE, "board_token.txt"))

os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(META_DIR, exist_ok=True)

with open(TOKEN_PATH, "rb") as f:
    BOARD_TOKEN = f.read().decode("utf-8").strip()

CHAIN = ChainLog(CHAIN_PATH)
LOCK = threading.Lock()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def meta_path(ref):
    return os.path.join(META_DIR, ref + ".json")


def load_meta(ref):
    p = meta_path(ref)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_meta(meta):
    p = meta_path(meta["escrow_ref"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(meta))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def append_pair(fields, side_a, side_b):
    a = CHAIN.append(dict(fields, side=side_a))
    b = CHAIN.append(dict(fields, side=side_b))
    return a, b


def do_deposit(body):
    brief_ref = str(body.get("brief_ref", ""))
    role = str(body.get("role", "matter"))
    filename = str(body.get("filename", "document.bin"))
    released_to = body.get("released_to") or []
    try:
        data = base64.b64decode(body.get("document_b64", ""),
                                validate=True)
    except Exception:
        return 422, {"error": "document not decodable"}
    if not data:
        return 422, {"error": "empty document"}
    sha = sha256_hex(data)
    with LOCK:
        ref = "ESC-%s" % sha[:12].upper()
        base = ref
        n = 1
        while os.path.exists(meta_path(ref)):
            n += 1
            ref = "%s-%d" % (base, n)
        with open(os.path.join(DOCS_DIR, ref + ".bin"), "wb") as f:
            f.write(data)
        meta = {"escrow_ref": ref, "brief_ref": brief_ref,
                "role": role, "filename": filename, "sha256": sha,
                "bytes": len(data), "released_to": list(released_to),
                "destroyed": False, "deposited_ts": now_iso(),
                "encrypted_delivery":
                    bool(body.get("encrypted_delivery"))}
        fields = {"kind": "deposit_pair", "crossing_id": ref,
                  "ts": meta["deposited_ts"], "brief_ref": brief_ref,
                  "role": role, "sha256": sha, "bytes": len(data),
                  "released_to": list(released_to),
                  "encrypted_delivery":
                      bool(body.get("encrypted_delivery"))}
        a, b = append_pair(fields, "board", "escrow")
        save_meta(meta)
    return 201, {"escrow_ref": ref, "sha256": sha,
                 "bytes": len(data),
                 "deposit_pair": {"board": a, "escrow": b}}


def do_release(body):
    ref = str(body.get("escrow_ref", ""))
    to = str(body.get("to", ""))
    is_kv = to.startswith("kv:") and len(to) > 3 and \
        all(c.isalnum() or c in "-_" for c in to[3:])
    is_key = len(to) == 46 and to.startswith("key:0x") and \
        all(c in "0123456789abcdef" for c in to[6:].lower())
    if is_key:
        to = "key:0x" + to[6:].lower()
    if to not in ("lawyer", "client", "destroy") and not is_kv \
            and not is_key:
        return 422, {"error": "to must be lawyer, client, destroy, "
                              "kv:<LaneID>, or key:0x<address>",
                     "failure_code": "RELEASE_PARTY_FORM"}
    with LOCK:
        meta = load_meta(ref)
        if meta is None:
            return 404, {"error": "unknown escrow_ref"}
        if meta["destroyed"]:
            return 409, {"error": "custody already ended (destroyed)"}
        destroyed = False
        if to == "destroy":
            fp = os.path.join(DOCS_DIR, ref + ".bin")
            if os.path.exists(fp):
                os.remove(fp)
            meta["destroyed"] = True
            meta["released_to"] = []
            destroyed = True
            fields = {"kind": "release_pair", "crossing_id": ref,
                      "ts": now_iso(), "brief_ref": meta["brief_ref"],
                      "role": meta["role"], "sha256": meta["sha256"],
                      "released_to_party": to, "destroyed": destroyed}
            a, b = append_pair(fields, "escrow", "board")
            save_meta(meta)
            return 200, {"escrow_ref": ref, "released_to": meta["released_to"],
                         "destroyed": destroyed,
                         "release_pair": {"escrow": a, "board": b}}
        if is_kv:
            # KV-to-KV release: graded against the depositor's instruction
            # in the deposit record. The party must be a declared recipient;
            # the release itself is the admission transition for that KV.
            if to not in meta["released_to"]:
                return 403, {"error": "lane KV is not a declared recipient of this deposit",
                             "failure_code": "KV_RECIPIENT_NOT_DECLARED",
                             "released_to": meta["released_to"]}
            releases = meta.setdefault("releases", [])
            if any(r["party"] == to for r in releases):
                return 409, {"error": "already released to this KV",
                             "failure_code": "KV_ALREADY_RELEASED"}
            releases.append({"party": to, "ts": now_iso()})
            fields = {"kind": "release_pair", "crossing_id": ref,
                      "ts": now_iso(), "brief_ref": meta["brief_ref"],
                      "role": meta["role"], "sha256": meta["sha256"],
                      "released_to_party": to, "destroyed": False,
                      "release_class": "kv"}
            a, b = append_pair(fields, "escrow", to)
            save_meta(meta)
            return 200, {"escrow_ref": ref, "released_to": meta["released_to"],
                         "releases": releases, "destroyed": False,
                         "release_pair": {"escrow": a, to: b}}
        if is_key:
            # Key-holder release (landed 2026-12-10, the escrow
            # ordering form's test instance): the package is
            # released to whoever holds the private key behind
            # the named address. The release is the admission
            # transition; the gated package page confirms the
            # key against this record and serves the bytes.
            releases = meta.setdefault("releases", [])
            if any(r["party"] == to for r in releases):
                return 409, {"error": "already released to this key",
                             "failure_code": "KEY_ALREADY_RELEASED"}
            releases.append({"party": to, "ts": now_iso(),
                             "release_class": "key"})
            fields = {"kind": "release_pair", "crossing_id": ref,
                      "ts": now_iso(), "brief_ref": meta["brief_ref"],
                      "role": meta["role"], "sha256": meta["sha256"],
                      "released_to_party": to, "destroyed": False,
                      "release_class": "key"}
            a, b = append_pair(fields, "escrow", "board")
            save_meta(meta)
            return 200, {"escrow_ref": ref,
                         "released_to": meta["released_to"],
                         "releases": releases, "destroyed": False,
                         "release_pair": {"escrow": a, "board": b}}
        if to not in meta["released_to"]:
            meta["released_to"].append(to)
        fields = {"kind": "release_pair", "crossing_id": ref,
                  "ts": now_iso(), "brief_ref": meta["brief_ref"],
                  "role": meta["role"], "sha256": meta["sha256"],
                  "released_to_party": to, "destroyed": destroyed}
        a, b = append_pair(fields, "escrow", "board")
        save_meta(meta)
    return 200, {"escrow_ref": ref, "released_to": meta["released_to"],
                 "destroyed": destroyed,
                 "release_pair": {"escrow": a, "board": b}}


def do_read(body):
    ref = str(body.get("escrow_ref", ""))
    grant = str(body.get("grant", ""))
    with LOCK:
        meta = load_meta(ref)
        if meta is None:
            return 404, {"error": "unknown escrow_ref"}
        if meta["destroyed"]:
            return 410, {"error": "custody ended; bytes destroyed"}
        kv_released = grant.startswith("kv:") and any(
            r["party"] == grant for r in meta.get("releases", []))
        # A kv: party sits in released_to as a DECLARATION from deposit
        # time; declaration alone grants no read -- the release transition
        # is the admission, and only a completed kv release opens the read.
        allowed = (grant in meta["released_to"]
                   and not grant.startswith("kv:")) or kv_released or (
            grant == "grade" and meta["role"] == "deliverable")
        if not allowed:
            return 403, {"error": "grant not in released_to",
                         "released_to": meta["released_to"]}
        fp = os.path.join(DOCS_DIR, ref + ".bin")
        with open(fp, "rb") as f:
            data = f.read()
        if sha256_hex(data) != meta["sha256"]:
            return 500, {"error": "custody hash mismatch"}
        fields = {"kind": "read_pair", "crossing_id": ref,
                  "ts": now_iso(), "brief_ref": meta["brief_ref"],
                  "role": meta["role"], "sha256": meta["sha256"],
                  "grant": grant}
        append_pair(fields, "escrow", "board")
    return 200, {"escrow_ref": ref, "sha256": meta["sha256"],
                 "document_b64": base64.b64encode(data).decode()}


# --- Orders (landed 2026-12-10, the escrow ordering form) ---------
# An order prices a package on the rail the escrow is set on:
# $1.00 USDC/USDT, $1.50 fiat (the fiat premium is the card
# rail's fixed fee, on the face). A credit may cover the price
# (the Tim examination instance: $1.00 USDC credit, no cost
# under testing). The order is receipted on the escrow chain
# and binds the delivery URL the confirmed key holder is
# sent to.
RAIL_PRICES = {"USDC": 1000000, "USDT": 1000000, "FIAT": 1500000}


def money(micro, rail):
    label = rail if rail in ("USDC", "USDT") else "USD (fiat)"
    return "$%.2f %s" % (micro / 1000000.0, label)


def latest_order(brief_ref, party=None):
    found = None
    for e in CHAIN.entries():
        if e.get("kind") != "order_pair":
            continue
        if e.get("brief_ref") != brief_ref:
            continue
        if party is not None and e.get("party") != party:
            continue
        found = e
    return found


def do_order(body):
    brief_ref = str(body.get("brief_ref", ""))
    party = str(body.get("party", ""))
    rail = str(body.get("rail", "")).upper()
    delivery_url = str(body.get("delivery_url", ""))
    try:
        credit = int(body.get("credit_micro", 0))
    except Exception:
        return 422, {"error": "credit_micro must be an integer",
                     "failure_code": "ORDER_CREDIT_FORM"}
    if rail not in RAIL_PRICES:
        return 422, {"error": "rail must be USDC, USDT, or FIAT",
                     "failure_code": "ORDER_RAIL_FORM"}
    if not (len(party) == 46 and party.startswith("key:0x")):
        return 422, {"error": "party must be key:0x<address>",
                     "failure_code": "ORDER_PARTY_FORM"}
    price = RAIL_PRICES[rail]
    if credit < 0 or credit > price:
        return 422, {"error": "credit_micro out of range",
                     "failure_code": "ORDER_CREDIT_RANGE"}
    with LOCK:
        metas = [m for m in all_metas()
                 if m.get("brief_ref") == brief_ref]
        if not metas:
            return 404, {"error": "unknown brief_ref"}
        if not any(any(r.get("party") == party
                       for r in m.get("releases", []))
                   for m in metas):
            return 403, {"error": "no key release stands for "
                                  "this party on this brief",
                         "failure_code": "ORDER_WITHOUT_RELEASE"}
        fields = {"kind": "order_pair", "crossing_id": brief_ref,
                  "ts": now_iso(), "brief_ref": brief_ref,
                  "party": party, "rail": rail,
                  "price_micro": price, "credit_micro": credit,
                  "due_micro": price - credit,
                  "delivery_url": delivery_url,
                  "credit_basis": str(body.get("credit_basis", "")),
                  "specimen": bool(body.get("specimen"))}
        a, b = append_pair(fields, "escrow", "board")
    return 200, {"brief_ref": brief_ref, "party": party,
                 "rail": rail, "price": money(price, rail),
                 "credit": money(credit, rail),
                 "due": money(price - credit, rail),
                 "delivery_url": delivery_url,
                 "order_pair": {"escrow": a, "board": b}}


# --- Payments (landed 2026-12-11, Build A: the settled purchase) --
# An order with a due is settled by a verified transfer on the
# rail's chain, never by assertion: the buyer presents the
# transaction hash, the service reads the receipt itself, and a
# payment_pair binds the order to the transfer (buyer, receiving
# address, amount, block) on this chain. Delivery to a party whose
# latest order carries an unsettled due is refused
# (ORDER_UNSETTLED). A credited order (due 0) is settled by its
# credit, whose basis stands on the order pair's face.
ESCROW_PAYTO = "0x7721ab66161e60fcca59cce2a86817cbdd9b16be"
BASE_USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
BASE_RPCS = ["https://mainnet.base.org",
             "https://base-rpc.publicnode.com"]
_TRANSFER_TOPIC = None


def _transfer_topic():
    global _TRANSFER_TOPIC
    if _TRANSFER_TOPIC is None:
        _TRANSFER_TOPIC = "0x" + keccak256(
            b"Transfer(address,address,uint256)").hex()
    return _TRANSFER_TOPIC


def _proxy_candidates():
    """Egress CONNECT proxy candidates, discovered at call time and
    never stored (the fleet pattern, per the endpoint's settlement
    transport): this process's env, then a /proc scan for a live
    process carrying the proxy env, then the bare proxy address.
    Direct egress on this node is intercepted (TLS
    WRONG_VERSION_NUMBER), so a direct attempt stands last."""
    out = []
    for k in ("https_proxy", "HTTPS_PROXY", "http_proxy",
              "HTTP_PROXY"):
        v = os.environ.get(k)
        if v and "hatch-egress-proxy" in v and v not in out:
            out.append(v)
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open("/proc/%s/environ" % pid, "rb") as f:
                    env = f.read().decode(errors="replace")
                for kv in env.split("\0"):
                    key, _, val = kv.partition("=")
                    if key in ("https_proxy", "HTTPS_PROXY") \
                            and "hatch-egress-proxy" in val \
                            and val not in out:
                        out.append(val)
            except OSError:
                continue
    except OSError:
        pass
    out.append("http://hatch-egress-proxy:3128")
    return out


def _base_rpc(method, params):
    import urllib.request as _u
    body = json.dumps({"jsonrpc": "2.0", "id": 1,
                       "method": method,
                       "params": params}).encode()
    openers = []
    for p in _proxy_candidates():
        openers.append(_u.build_opener(
            _u.ProxyHandler({"http": p, "https": p})))
    openers.append(_u.build_opener())
    last = None
    for url in BASE_RPCS:
        for opener in openers:
            try:
                req = _u.Request(url, data=body, headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Mozilla/5.0 (doc-escrow verify)"})
                with opener.open(req, timeout=25) as r:
                    out = json.loads(r.read().decode())
                if "result" in out:
                    return out["result"]
                if "error" in out:
                    raise ValueError("PAYMENT_RPC_ERROR: %s"
                                     % out["error"])
                last = "empty response"
            except ValueError:
                raise
            except Exception as exc:
                last = exc
    raise ValueError("PAYMENT_RPC_UNREACHABLE: %s" % last)


def verify_usdc_transfer(tx_hash, from_address):
    """Read the receipt for tx_hash on Base and return the USDC
    Transfer to the escrow receiving address sent by from_address,
    or raise ValueError carrying a named failure code."""
    receipt = _base_rpc("eth_getTransactionReceipt", [tx_hash])
    if not receipt:
        raise ValueError("PAYMENT_TX_NOT_FOUND")
    if receipt.get("status") != "0x1":
        raise ValueError("PAYMENT_TX_FAILED")
    topic = _transfer_topic()
    for log in receipt.get("logs", []):
        if str(log.get("address", "")).lower() != BASE_USDC:
            continue
        topics = log.get("topics", [])
        if len(topics) < 3 or topics[0].lower() != topic:
            continue
        frm = "0x" + topics[1][-40:].lower()
        to = "0x" + topics[2][-40:].lower()
        if frm != from_address.lower() or to != ESCROW_PAYTO:
            continue
        return {"value_micro": int(log["data"], 16),
                "block": int(receipt["blockNumber"], 16),
                "from": frm, "to": to}
    raise ValueError("PAYMENT_TRANSFER_NOT_FOUND")


def payments_for(brief_ref, party):
    return [e for e in CHAIN.entries()
            if e.get("kind") == "payment_pair"
            and e.get("brief_ref") == brief_ref
            and e.get("party") == party]


def order_settlement(brief_ref, party):
    order = latest_order(brief_ref, party)
    if order is None:
        return None
    due = int(order.get("due_micro", 0))
    out = {"due_micro": due, "settled": False, "basis": None,
           "payment_tx": None}
    if due <= 0:
        out["settled"] = True
        out["basis"] = "credit"
        return out
    for p in payments_for(brief_ref, party):
        if int(p.get("value_micro", 0)) >= due:
            out["settled"] = True
            out["basis"] = "payment"
            out["payment_tx"] = p.get("tx_hash")
            return out
    return out


def do_pay(brief_ref, key, presented):
    """The payment claim (Build A, 2026-12-11): the buyer presents
    its key and the hash of its transfer; the service verifies the
    transfer against the chain itself and receipts the settlement.
    A transfer settles one order, once."""
    try:
        address = key_address(key)
    except Exception:
        return 403, {"error": "unreadable key"}
    party = "key:" + address
    if not key_holds(brief_ref, address):
        return 403, {"error": "that key does not hold a release "
                              "for this package"}
    tx_hash = str(presented.get("tx_hash", "")).lower()
    if not (len(tx_hash) == 66 and tx_hash.startswith("0x")
            and all(c in "0123456789abcdef" for c in tx_hash[2:])):
        return 422, {"error": "tx_hash must be 0x<64 hex>",
                     "failure_code": "PAYMENT_TX_FORM"}
    with LOCK:
        order = latest_order(brief_ref, party)
        if order is None:
            return 404, {"error": "no order stands for this party",
                         "failure_code": "PAYMENT_NO_ORDER"}
        due = int(order.get("due_micro", 0))
        if due <= 0:
            return 422, {"error": "the standing order carries no "
                                  "due; it is settled by its credit",
                         "failure_code": "PAYMENT_NO_DUE"}
        if any(e.get("tx_hash") == tx_hash
               for e in CHAIN.entries()
               if e.get("kind") == "payment_pair"):
            return 409, {"error": "that transfer already settles "
                                  "an order on this chain",
                         "failure_code": "PAYMENT_TX_USED"}
        try:
            t = verify_usdc_transfer(tx_hash, address)
        except ValueError as exc:
            return 422, {"error": "transfer not verified",
                         "failure_code": str(exc)}
        if t["value_micro"] < due:
            return 422, {"error": "transfer of %s does not cover "
                                  "the due of %s"
                                  % (money(t["value_micro"], "USDC"),
                                     money(due, "USDC")),
                         "failure_code": "PAYMENT_SHORT"}
        fields = {"kind": "payment_pair", "crossing_id": brief_ref,
                  "ts": now_iso(), "brief_ref": brief_ref,
                  "party": party, "rail": "USDC",
                  "order_hash": order.get("hash"),
                  "tx_hash": tx_hash, "from": t["from"],
                  "to": t["to"], "value_micro": t["value_micro"],
                  "due_micro": due, "block": t["block"],
                  "specimen": bool(presented.get("specimen"))}
        a, b = append_pair(fields, "escrow", "board")
    return 200, {"brief_ref": brief_ref, "party": party,
                 "settled": True, "basis": "payment",
                 "tx_hash": tx_hash,
                 "value": money(t["value_micro"], "USDC"),
                 "payment_pair": {"escrow": a, "board": b}}


# --- Booklets (landed 2026-12-11, Build B: the encrypted form) ----
# A brief deposited with encrypted_delivery is served, to a
# confirmed key holder, as a booklet: a self-contained file carrying
# the document encrypted to that holder's key (ECDH secp256k1,
# HKDF-SHA256, ChaCha20 + HMAC-SHA256, construction stegverse-
# booklet/1) together with the record it verifies itself against.
# Generation happens at key confirmation -- the one moment the
# service sees the private key and can derive the public point the
# ECDH needs. The download then serves the booklet's bytes; the
# read is receipted with the booklet's own digest, so the record
# shows exactly which issued file left the escrow.
BOOKLET_DIR = os.path.join(STATE, "booklets")
ANCHOR_CHAIN_URL = "https://eos.stegverse.org/anchor/chain"


def _hkdf(ikm, salt, info, length):
    prk = _hmac.new(salt, ikm, _hashlib.sha256).digest()
    out, t, i = b"", b"", 1
    while len(out) < length:
        t = _hmac.new(prk, t + info + bytes([i]),
                      _hashlib.sha256).digest()
        out += t
        i += 1
    return out[:length]


def _rotl32(v, c):
    return ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF


def _quarter(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 7)


def _chacha20(key, nonce, counter, data):
    import struct as _st
    state = list(_st.unpack("<4I", b"expand 32-byte k") +
                 _st.unpack("<8I", key) + (counter,) +
                 _st.unpack("<3I", nonce))
    out = bytearray()
    ctr = counter
    for off in range(0, len(data), 64):
        initial = state[:]
        initial[12] = ctr
        s = initial[:]
        for _ in range(10):
            _quarter(s, 0, 4, 8, 12)
            _quarter(s, 1, 5, 9, 13)
            _quarter(s, 2, 6, 10, 14)
            _quarter(s, 3, 7, 11, 15)
            _quarter(s, 0, 5, 10, 15)
            _quarter(s, 1, 6, 11, 12)
            _quarter(s, 2, 7, 8, 13)
            _quarter(s, 3, 4, 9, 14)
        block = _st.pack("<16I", *[((s[i] + initial[i]) & 0xFFFFFFFF)
                                   for i in range(16)])
        chunk = data[off:off + 64]
        out += bytes(x ^ y for x, y in zip(chunk, block))
        ctr += 1
    return bytes(out)


def _http_get_json(url):
    import urllib.request as _u
    openers = []
    for p in _proxy_candidates():
        openers.append(_u.build_opener(
            _u.ProxyHandler({"http": p, "https": p})))
    openers.append(_u.build_opener())
    last = None
    # Large responses truncate intermittently on this node's
    # egress (the standing IncompleteRead failure class), so the
    # fetch retries across openers before it reports failure.
    for _attempt in range(4):
        for opener in openers:
            try:
                req = _u.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (doc-escrow booklet)"})
                with opener.open(req, timeout=25) as r:
                    return json.loads(r.read().decode())
            except Exception as exc:
                last = exc
    raise ValueError("fetch failed: %s" % last)


def booklet_path(ref, address):
    return os.path.join(BOOKLET_DIR, "%s__%s.booklet.py"
                        % (ref, address))


def generate_booklet(meta, priv_hex):
    """Issue the booklet for one file to the holder of priv_hex.
    Returns (path, booklet_sha256). Idempotent in effect: a fresh
    ephemeral key per issue, the file replaced atomically."""
    address = key_address(priv_hex)
    party = "key:" + address
    priv = int(priv_hex.lower().removeprefix("0x"), 16)
    pub_point = _ec_mul(priv, _EC_G)
    with open(os.path.join(DOCS_DIR, meta["escrow_ref"] + ".bin"),
              "rb") as f:
        data = f.read()
    eph_priv = secrets.randbelow(_EC_N - 1) + 1
    eph_pub = _ec_mul(eph_priv, _EC_G)
    shared = _ec_mul(eph_priv, pub_point)
    nonce = secrets.token_bytes(12)
    keys = _hkdf(shared[0].to_bytes(32, "big"), nonce,
                 b"stegverse-booklet/1", 64)
    ct = _chacha20(keys[:32], nonce, 0, data)
    tag = _hmac.new(keys[32:], eph_pub[0].to_bytes(32, "big") +
                    eph_pub[1].to_bytes(32, "big") + nonce + ct,
                    _hashlib.sha256).hexdigest()
    entries = CHAIN.entries()
    brief_ref = meta["brief_ref"]
    notes = [e for e in entries
             if e.get("kind") == "segment_note_pair"
             and e.get("brief_ref") == brief_ref
             and e.get("side") == "escrow"]
    closes = []
    seqs = {n.get("anchor_seq") for n in notes
            if n.get("anchor_seq") is not None}
    if seqs:
        pool = None
        try:
            # The fleet's own pattern for this hop: the anchor
            # chain is a local record, read through its own
            # module -- the same door the segment closer uses.
            # The public HTTPS face is the fallback, never the
            # primary (this node's egress truncates and
            # intercepts; the record is already here).
            import importlib.util as _ilu
            _spec = _ilu.spec_from_file_location(
                "anchor_chain",
                "/home/hatch/workspace/anchor-service/"
                "anchor_chain.py")
            _ac = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_ac)
            pool = _ac._read_all()
        except Exception:
            chain_doc = _http_get_json(ANCHOR_CHAIN_URL)
            pool = chain_doc["entries"] \
                if isinstance(chain_doc, dict) else chain_doc
        for e in pool:
            if e.get("seq") in seqs:
                closes.append({
                    "seq": e["seq"], "prev": e.get("prev"),
                    "hash": e.get("hash"),
                    "digest": (e.get("payload") or {}).get(
                        "digest")})
        if {c["seq"] for c in closes} != seqs:
            raise ValueError(
                "anchor closes unavailable for seqs %s"
                % sorted(seqs))
    payload = {
        "format": "stegverse-booklet/1",
        "brief_ref": brief_ref,
        "escrow_ref": meta["escrow_ref"],
        "filename": meta["filename"],
        "sha256": meta["sha256"],
        "bytes": meta["bytes"],
        "issued_to": party,
        "ephemeral_pub": {"x": "%064x" % eph_pub[0],
                          "y": "%064x" % eph_pub[1]},
        "nonce": nonce.hex(),
        "ciphertext": ct.hex(),
        "tag": tag,
        "record": {
            "file_entries": [e for e in entries
                             if e.get("crossing_id")
                             == meta["escrow_ref"]],
            "order_entries": [e for e in entries
                              if e.get("brief_ref") == brief_ref
                              and e.get("kind") in
                              ("order_pair", "payment_pair")
                              and e.get("party") == party],
            "segment_notes": notes,
            "anchor_closes": closes}}
    with open(os.path.join(HERE, "booklet_template.py"),
              "r", encoding="utf-8") as f:
        template = f.read()
    blob = base64.b64encode(
        json.dumps(payload).encode("utf-8")).decode()
    text = template.replace("__PAYLOAD_B64__", blob)
    os.makedirs(BOOKLET_DIR, exist_ok=True)
    path = booklet_path(meta["escrow_ref"], address)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    return path, sha256_hex(text.encode("utf-8"))


# --- Segment notes and the walk-completion transition -------------
# A segment_note_pair records, on this chain, a segment close that
# stands on the anchor chain: it carries the tiling state (the
# span the close sealed) the next close builds on. The first note
# for TEMPORAL-STANDING-EXAM-2026-12-10 records the hand-fired
# close at anchor seq 68; every later close is noted by the
# completion transition itself.
def last_segment_note(brief_ref):
    found = None
    for e in CHAIN.entries():
        if e.get("kind") == "segment_note_pair" and \
                e.get("brief_ref") == brief_ref:
            found = e
    return found


def do_segment_note(body):
    fields = {"kind": "segment_note_pair",
              "crossing_id": str(body.get("brief_ref", "")),
              "ts": now_iso(),
              "brief_ref": str(body.get("brief_ref", "")),
              "anchor_seq": body.get("anchor_seq"),
              "anchor_hash": str(body.get("anchor_hash", "")),
              "span_first": body.get("span_first"),
              "span_last": body.get("span_last"),
              "segment_head": str(body.get("segment_head", ""))}
    with LOCK:
        a, b = append_pair(fields, "escrow", "board")
    return 200, {"noted": True, "pair": {"escrow": a, "board": b}}


def do_complete(brief_ref, key, presented):
    """The walk-completion transition (landed 2026-12-10 late):
    the key holder's terminal act. The holder presents its key
    and, optionally, its recompute (the bundle digest it computed,
    a short verdict line). The service receipts the completion,
    then issues the segment close on the anchor service AS THE
    WALK'S OWN RESULT -- no human performs a closing act, and no
    watcher or clock is involved: the close is the terminal
    transition of the walk itself. The close seals the accounting
    (the span whole and recomputable); it does not validate the
    walker's findings, which stand on the completion pair's face
    as presented."""
    import subprocess as _sp
    try:
        address = key_address(key)
    except Exception:
        return 403, {"error": "unreadable key"}
    party = "key:" + address
    if not key_holds(brief_ref, address):
        return 403, {"error": "that key does not hold a release "
                              "for this package"}
    with LOCK:
        entries = CHAIN.entries()
        note = last_segment_note(brief_ref)
        if note is not None:
            prev_last = int(note["span_last"])
        else:
            seqs = [e["seq"] for e in entries
                    if e.get("brief_ref") == brief_ref]
            prev_last = (min(seqs) - 1) if seqs else 0
        reads = [e for e in entries
                 if e.get("kind") == "read_pair"
                 and e.get("brief_ref") == brief_ref
                 and e.get("grant") == party
                 and e["seq"] > prev_last]
        if not reads:
            return 422, {"error": "no walk stands for this key "
                                  "since the last segment close",
                         "failure_code": "WALK_EMPTY"}
        bundle_meta = next(
            (m for m in package_metas(brief_ref)
             if m["filename"] == "bundle.json"), None)
        presented_digest = str(
            presented.get("bundle_sha256", "")).lower()
        digest_match = None
        if presented_digest and bundle_meta:
            digest_match = presented_digest == bundle_meta["sha256"]
        fields = {"kind": "completion_pair",
                  "crossing_id": brief_ref, "ts": now_iso(),
                  "brief_ref": brief_ref, "party": party,
                  "walker_bundle_sha256": presented_digest or None,
                  "walker_digest_match": digest_match,
                  "walker_verdict": str(
                      presented.get("verdict", ""))[:500] or None}
        a, b = append_pair(fields, "escrow", "board")
        span_first = prev_last + 1
        span_last = b["seq"]
        head = CHAIN.head_hash()
        segment_id = "escrow-delivery/" + brief_ref
        purpose = ("Delivery episode segment closed by the walk "
                   "of %s: the holder's accesses and terminal "
                   "recompute, sealed as the walk's own result."
                   % party)
        closer = os.path.join(HERE, "segment_close.py")
        try:
            proc = _sp.run(
                [sys.executable, closer, segment_id, head,
                 str(span_first), str(span_last), purpose],
                capture_output=True, text=True, timeout=180)
            close = json.loads(proc.stdout.strip().splitlines()[-1])
        except Exception as exc:
            close = {"ok": False, "error": "closer failed: %s"
                     % type(exc).__name__}
        note_fields = {"kind": "segment_note_pair",
                       "crossing_id": brief_ref, "ts": now_iso(),
                       "brief_ref": brief_ref,
                       "anchor_seq": close.get("seq"),
                       "anchor_hash": close.get("hash", ""),
                       "span_first": span_first,
                       "span_last": span_last,
                       "segment_head": head,
                       "close_error": None if close.get("ok")
                       else str(close)[:300]}
        append_pair(note_fields, "escrow", "board")
    return 200, {"brief_ref": brief_ref, "party": party,
                 "reads_in_walk": len(reads) // 2,
                 "walker_digest_match": digest_match,
                 "segment": {"segment_id": segment_id,
                             "span_first": span_first,
                             "span_last": span_last,
                             "head": head,
                             "anchor_close": close}}


# --- Key-gated package delivery (landed 2026-12-10) ----------------
# The escrow ordering form's test instance: a package deposited
# under one brief_ref is released to a key holder (do_release,
# party key:0x<address>); the package page confirms a presented
# private key against the release record and only then serves
# the bytes. Without the key, the surface serves the record
# only -- the same records-only face as every other GET here.
import hashlib as _hashlib
import hmac as _hmac
from urllib.parse import parse_qs as _parse_qs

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


def package_metas(brief_ref):
    return [m for m in all_metas()
            if m.get("brief_ref") == brief_ref
            and not m.get("destroyed")]


def key_holds(brief_ref, address):
    party = "key:" + address
    return [m for m in package_metas(brief_ref)
            if any(r.get("party") == party
                   for r in m.get("releases", []))]


def package_token(brief_ref, ref, address):
    bt = BOARD_TOKEN.encode() if isinstance(BOARD_TOKEN, str) \
        else BOARD_TOKEN
    msg = ("%s|%s|%s" % (brief_ref, ref, address)).encode()
    return _hmac.new(bt, msg, _hashlib.sha256).hexdigest()


def package_json(brief_ref, metas, order=None):
    st = order_settlement(brief_ref, order["party"]) \
        if order else None
    return {"brief_ref": brief_ref,
            "files": [{"escrow_ref": m["escrow_ref"],
                       "filename": m["filename"],
                       "bytes": m["bytes"],
                       "sha256": m["sha256"],
                       "record": "/chain/" + m["escrow_ref"]}
                      for m in metas],
            "order": ({"rail": order["rail"],
                       "price_micro": order["price_micro"],
                       "credit_micro": order["credit_micro"],
                       "due_micro": order["due_micro"],
                       "delivery_url": order.get("delivery_url"),
                       "settled": st["settled"] if st else None,
                       "settlement_basis":
                           st["basis"] if st else None,
                       "payment_tx":
                           st["payment_tx"] if st else None}
                      if order else None)}


def package_gate_page(brief_ref, error=None):
    metas = package_metas(brief_ref)
    if not metas:
        return None
    rows = "".join(
        "<tr><td>%s</td><td>%s bytes</td><td><code>%s</code></td>"
        "<td><a href=\"/chain/%s\">record</a></td></tr>"
        % (_e(m["filename"]), m["bytes"], m["sha256"],
           m["escrow_ref"]) for m in metas)
    err = ("<p><strong>%s</strong></p>" % _e(error)) if error else ""
    order = latest_order(brief_ref)
    price_line = ""
    if order:
        price_line = (
            "<p>Price: <strong>%s</strong> on the %s rail. "
            "Credit: <strong>%s</strong>. "
            "Due: <strong>%s</strong>.</p>"
            % (money(order["price_micro"], order["rail"]),
               _e(order["rail"]),
               money(order["credit_micro"], order["rail"]),
               money(order["due_micro"], order["rail"])))
    body = (
        "<h1>Escrow package</h1>"
        "<p>Brief <code>%s</code>. This package is held in "
        "Document Escrow and released to a key holder. The "
        "record below is public; the files are served only on "
        "confirmation of the private key this package was "
        "released to.</p>"
        "%s"
        "<table><tr><th>File</th><th>Size</th><th>SHA-256</th>"
        "<th>Escrow record</th></tr>%s</table>"
        "%s"
        "<form method=\"POST\" action=\"/package/%s\">"
        "<p><label>Private key<br>"
        "<input name=\"key\" size=\"72\" autocomplete=\"off\">"
        "</label></p>"
        "<p><button type=\"submit\">Confirm key</button></p>"
        "</form>"
        "<p>Without the key there is nothing further here: a "
        "copy is obtained through the escrow, on the record "
        "above — an order on the rail named above, and delivery "
        "on a settled order: settled by the credit standing on "
        "the order's face, or by a payment the escrow verifies "
        "against the chain itself.</p>"
        % (_e(brief_ref), price_line, rows, err, _e(brief_ref)))
    return _shell("Escrow package — key required", body)


def package_page(brief_ref, address):
    metas = key_holds(brief_ref, address)
    rows = "".join(
        "<tr><td><a href=\"/package/%s/get/%s?a=%s&t=%s\">%s</a>"
        "</td><td>%s bytes</td><td><code>%s</code></td></tr>"
        % (_e(brief_ref), m["escrow_ref"], address,
           package_token(brief_ref, m["escrow_ref"], address),
           _e(m["filename"]), m["bytes"], m["sha256"])
        for m in metas)
    order = latest_order(brief_ref, "key:" + address)
    order_block = ""
    if order:
        order_block = (
            "<p>Order — price <strong>%s</strong> (%s rail); "
            "credit <strong>%s</strong>; due "
            "<strong>%s</strong>.</p>"
            % (money(order["price_micro"], order["rail"]),
               _e(order["rail"]),
               money(order["credit_micro"], order["rail"]),
               money(order["due_micro"], order["rail"])))
        st = order_settlement(brief_ref, "key:" + address)
        if st is not None:
            if st["settled"] and st["basis"] == "payment":
                order_block += (
                    "<p>Settled by verified payment — transaction "
                    "<code>%s</code>.</p>" % _e(st["payment_tx"]))
            elif st["settled"]:
                order_block += (
                    "<p>Settled by the credit standing on the "
                    "order's face.</p>")
            else:
                order_block += (
                    "<p><strong>UNSETTLED</strong> — delivery is "
                    "refused until the due is paid and claimed "
                    "on this page's record.</p>")
        if order.get("delivery_url"):
            order_block += (
                "<p><strong><a href=\"%s\">Continue to the "
                "package page</a></strong> — the instructions "
                "and files are displayed there.</p>"
                % _e(order["delivery_url"]))
    body = (
        "<h1>Escrow package — released</h1>"
        "<p>Brief <code>%s</code>. Key confirmed for "
        "<code>%s</code>; the release stands on this escrow's "
        "chain. Each download below is receipted as a read "
        "against the key.</p>"
        "%s"
        "<table><tr><th>File</th><th>Size</th><th>SHA-256</th>"
        "</tr>%s</table>"
        "<p>Verify what you download: compute its SHA-256 and "
        "compare it with the digest on the file's escrow "
        "record and with the anchor entry for this package. "
        "The bundle's records cite the receipt numbers and "
        "transactions its claims stand on.</p>"
        % (_e(brief_ref), address, order_block, rows))
    return _shell("Escrow package — released", body)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            data = json.dumps(body, indent=2,
                              sort_keys=True).encode("utf-8")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json_body(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _authorized(self):
        presented = self.headers.get("X-Board-Token", "")
        return secrets.compare_digest(presented, BOARD_TOKEN)


    API_DOC = {
        "service": "doc-escrow",
        "description": "Custody for filing packages. The sensitive "
                       "package is held here, never with the table: "
                       "deposit and release are receipted pairs on "
                       "the escrow chain, and a package is released "
                       "only on the transition its deposit names. "
                       "Every POST requires the board token header. "
                       "This document describes shapes only; no "
                       "deposited document ever appears in it.",
        "endpoints": [
            {"method": "POST", "path": "/deposit",
             "body": {"brief_ref": "the matter the package belongs to",
                      "role": "the document's role in the package",
                      "filename": "string",
                      "document_b64": "the document, base64",
                      "released_to": "the release instructions of "
                                     "record, e.g. [client]"},
             "returns": "the escrow reference, ESC-<hash>"},
            {"method": "POST", "path": "/release",
             "body": {"escrow_ref": "an ESC- reference",
                      "to": "lawyer | client | destroy | kv:<LaneID>; "
                            "a kv: release is allowed only when the "
                            "deposit names that target"},
             "effect": "releases the package on its named transition"},
            {"method": "POST", "path": "/read",
             "body": {"escrow_ref": "an ESC- reference",
                      "grant": "the release grant under which the "
                               "read is made"}},
            {"method": "GET", "path": "/verify/<escrow_ref>",
             "returns": "the deposit's standing against the chain"},
            {"method": "GET", "path": "/chain/manifest.json",
             "returns": "the escrow chain manifest"},
            {"method": "GET", "path": "/replay",
             "returns": "the escrow chain's verdict at query time"},
        ],
    }

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/api", "/api.json"):
            self._send(200, self.API_DOC)
            return
        if path == "/health":
            self._send(200, {"status": "ok", "service": "doc-escrow"})
            return
        # The GET surface serves records only: the board and chain
        # pages, per-reference metadata, the chain manifest, and
        # the replay verdict. No GET route serves document bytes,
        # so no token gates it; this is the public face determined
        # 2026-12-03 (escrow.stegverse.com). Custody stays behind
        # the board token on the POST doors (do_POST, unchanged).
        if (path == "/" or path == "/chain" or
                (path.startswith("/chain/") and
                 path != "/chain/manifest.json")):
            if path == "/":
                pg = escrow_index_page()
            elif path == "/chain":
                pg = escrow_chain_page()
            else:
                pg = escrow_doc_page(path[len("/chain/"):])
            if pg is None:
                self._send(404, {"error": "unknown escrow_ref"})
            else:
                self._send(200, pg, "text/html; charset=utf-8")
            return
        if path == "/chain/manifest.json":
            entries = CHAIN.entries()
            self._send(200, {"service": "doc-escrow",
                             "entries": len(entries),
                             "pairs": len(entries) // 2,
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/replay":
            ok, div = CHAIN.verify()
            self._send(200, {"verdict": "MATCH" if ok else "MISMATCH",
                             "divergence": div, "entries": len(CHAIN),
                             "pairs": len(CHAIN) // 2,
                             "terminal_anchor": CHAIN.head_hash()})
        elif path.startswith("/verify/"):
            meta = load_meta(path[len("/verify/"):])
            if meta is None:
                self._send(404, {"error": "unknown escrow_ref"})
            else:
                self._send(200, meta)
        elif path.startswith("/package/"):
            parts = path.strip("/").split("/")
            if len(parts) == 2:
                if "application/json" in self.headers.get(
                        "Accept", ""):
                    metas = package_metas(parts[1])
                    if not metas:
                        self._send(404,
                                   {"error": "unknown brief_ref"})
                    else:
                        out = package_json(
                            parts[1], metas,
                            latest_order(parts[1]))
                        out["key_required"] = True
                        self._send(200, out)
                    return
                pg = package_gate_page(parts[1])
                if pg is None:
                    self._send(404, {"error": "unknown brief_ref"})
                else:
                    self._send(200, pg, "text/html; charset=utf-8")
            elif len(parts) == 4 and parts[2] == "get":
                self._package_download(parts[1], parts[3])
            else:
                self._send(404, {"error": "not found"})
        else:
            self._send(404, {"error": "not found"})

    def _package_download(self, brief_ref, ref):
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query)
        address = (q.get("a") or [""])[0].strip().lower()
        token = (q.get("t") or [""])[0]
        meta = load_meta(ref)
        ok = meta is not None \
            and meta.get("brief_ref") == brief_ref \
            and not meta.get("destroyed") \
            and _hmac.compare_digest(
                token, package_token(brief_ref, ref, address)) \
            and any(r.get("party") == "key:" + address
                    for r in meta.get("releases", []))
        if not ok:
            self._send(403, {"error": "key confirmation required"})
            return
        settlement = order_settlement(brief_ref, "key:" + address)
        if settlement is not None and not settlement["settled"]:
            self._send(403, {"error": "the standing order for this "
                                      "key is unsettled",
                             "failure_code": "ORDER_UNSETTLED",
                             "due_micro": settlement["due_micro"]})
            return
        if meta.get("encrypted_delivery"):
            bp = booklet_path(ref, address)
            if not os.path.exists(bp):
                self._send(409, {
                    "error": "booklet not generated; confirm the "
                             "key on the package page first",
                    "failure_code": "BOOKLET_NOT_GENERATED"})
                return
            with open(bp, "rb") as f:
                data = f.read()
            with LOCK:
                fields = {"kind": "read_pair", "crossing_id": ref,
                          "ts": now_iso(), "brief_ref": brief_ref,
                          "role": meta["role"],
                          "sha256": meta["sha256"],
                          "served_as": "booklet",
                          "booklet_sha256": sha256_hex(data),
                          "grant": "key:" + address}
                append_pair(fields, "escrow", "board")
            self.send_response(200)
            self.send_header("Content-Type", "text/x-python")
            self.send_header(
                "Content-Disposition",
                "attachment; filename=\"%s\""
                % (meta["filename"] + ".booklet.py"))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        fp = os.path.join(DOCS_DIR, ref + ".bin")
        with open(fp, "rb") as f:
            data = f.read()
        if sha256_hex(data) != meta["sha256"]:
            self._send(500, {"error": "custody hash mismatch"})
            return
        with LOCK:
            fields = {"kind": "read_pair", "crossing_id": ref,
                      "ts": now_iso(), "brief_ref": brief_ref,
                      "role": meta["role"], "sha256": meta["sha256"],
                      "grant": "key:" + address}
            append_pair(fields, "escrow", "board")
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition",
                         "attachment; filename=\"%s\""
                         % meta["filename"])
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _package_complete(self, brief_ref):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b""
        text = raw.decode("utf-8", "replace").strip()
        presented = {}
        if text.startswith("{"):
            try:
                presented = json.loads(text)
            except Exception:
                presented = {}
            key = str(presented.get("key", ""))
        else:
            form = _parse_qs(text)
            key = (form.get("key") or [""])[0]
            presented = {"bundle_sha256":
                         (form.get("bundle_sha256") or [""])[0],
                         "verdict":
                         (form.get("verdict") or [""])[0]}
        code, resp = do_complete(brief_ref, key, presented)
        self._send(code, resp)

    def _package_pay(self, brief_ref):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b""
        text = raw.decode("utf-8", "replace").strip()
        presented = {}
        if text.startswith("{"):
            try:
                presented = json.loads(text)
            except Exception:
                presented = {}
            key = str(presented.get("key", ""))
        else:
            form = _parse_qs(text)
            key = (form.get("key") or [""])[0]
            presented = {"tx_hash":
                         (form.get("tx_hash") or [""])[0],
                         "specimen":
                         (form.get("specimen") or [""])[0]}
        code, resp = do_pay(brief_ref, key, presented)
        self._send(code, resp)

    def _package_confirm(self, brief_ref):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b""
        text = raw.decode("utf-8", "replace").strip()
        if text.startswith("{"):
            try:
                key = str(json.loads(text).get("key", ""))
            except Exception:
                key = ""
        else:
            form = _parse_qs(text)
            key = (form.get("key") or [""])[0]
        try:
            address = key_address(key)
        except Exception:
            address = None
        wants_json = "application/json" in self.headers.get(
            "Accept", "")
        if address is None or not key_holds(brief_ref, address):
            if wants_json:
                self._send(403, {"error": "that key does not hold "
                                          "a release for this "
                                          "package"})
                return
            pg = package_gate_page(
                brief_ref,
                "That key does not hold a release for this "
                "package.")
            if pg is None:
                self._send(404, {"error": "unknown brief_ref"})
            else:
                self._send(403, pg, "text/html; charset=utf-8")
            return
        held = key_holds(brief_ref, address)
        booklets = {}
        for m in held:
            if m.get("encrypted_delivery"):
                try:
                    _, bsha = generate_booklet(m, key.strip())
                    booklets[m["escrow_ref"]] = bsha
                except Exception as exc:
                    booklets[m["escrow_ref"]] = \
                        "ERROR: %s" % exc
        if wants_json:
            metas = held
            out = package_json(
                brief_ref, metas,
                latest_order(brief_ref, "key:" + address))
            out["released_to"] = "key:" + address
            if booklets:
                out["booklets"] = booklets
            for f in out["files"]:
                f["download"] = (
                    "/package/%s/get/%s?a=%s&t=%s"
                    % (brief_ref, f["escrow_ref"], address,
                       package_token(brief_ref, f["escrow_ref"],
                                     address)))
            self._send(200, out)
            return
        self._send(200, package_page(brief_ref, address),
                   "text/html; charset=utf-8")

    def do_POST(self):
        if self.path.startswith("/package/"):
            # The key-confirmation door: the presented private
            # key is the credential here, not the board token.
            parts = self.path.strip("/").split("/")
            if len(parts) == 2:
                self._package_confirm(parts[1])
            elif len(parts) == 3 and parts[2] == "complete":
                self._package_complete(parts[1])
            elif len(parts) == 3 and parts[2] == "pay":
                self._package_pay(parts[1])
            else:
                self._send(404, {"error": "not found"})
            return
        if not self._authorized():
            self._send(403, {"error": "board token required"})
            return
        body = self._json_body()
        routes = {"/deposit": do_deposit, "/release": do_release,
                  "/read": do_read, "/order": do_order,
                  "/segment-note": do_segment_note}
        fn = routes.get(self.path)
        if fn is None:
            self._send(404, {"error": "not found"})
            return
        code, resp = fn(body)
        self._send(code, resp)


import html as _htmlmod


def _e(s):
    return _htmlmod.escape(str(s if s is not None else ""), quote=True)


_PAGE_CSS = ("<style>body{font-family:Georgia,serif;margin:2rem auto;"
             "max-width:64rem;padding:0 1rem;color:#1a1a1a}"
             "table{border-collapse:collapse;width:100%}"
             "td,th{border-bottom:1px solid #ccc;padding:.3rem .5rem;"
             "text-align:left;font-size:.92rem;vertical-align:top}"
             "code{font-size:.8rem;word-break:break-all}"
             "a{color:#14532d}</style>")


def _shell(title, body):
    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, "
            "initial-scale=1'><title>" + _e(title) + "</title>" +
            _PAGE_CSS + "</head><body>" + body + "</body></html>")


def all_metas():
    out = []
    for fn in sorted(os.listdir(META_DIR)):
        if fn.endswith(".json"):
            m = load_meta(fn[:-len(".json")])
            if m:
                out.append(m)
    return out


def doc_state(m):
    if m.get("destroyed"):
        return "DESTROYED"
    if m.get("released_to"):
        return "RELEASED to " + ", ".join(m["released_to"])
    return "HELD"


def escrow_index_page():
    ok, div = CHAIN.verify()
    rows = ""
    for m in all_metas():
        rows += ("<tr><td><a href='/chain/" + _e(m["escrow_ref"]) +
                 "'>" + _e(m["escrow_ref"]) + "</a></td><td>" +
                 _e(m["brief_ref"]) + "</td><td>" + _e(m["role"]) +
                 "</td><td>" + _e(m["filename"]) +
                 "</td><td><code>" + _e(m["sha256"][:16]) +
                 "&hellip;</code></td><td>" + str(m["bytes"]) +
                 "</td><td>" + _e(doc_state(m)) + "</td><td>" +
                 _e(m["deposited_ts"]) + "</td></tr>")
    body = ("<h1>Document Escrow -- the beholder</h1>"
            "<p>Every document held, and its path. The complete "
            "chain: <a href='/chain'>all entries</a> &middot; "
            "verdict <b>" + ("MATCH" if ok else "MISMATCH") +
            "</b> &middot; anchor <code>" + _e(CHAIN.head_hash()) +
            "</code> &middot; " + str(len(CHAIN)) + " entries.</p>"
            "<table><tr><th>Document</th><th>For</th><th>Role</th>"
            "<th>File</th><th>SHA-256</th><th>Bytes</th><th>State</th>"
            "<th>Deposited</th></tr>" + rows + "</table>")
    return _shell("Document Escrow", body)


def _entry_rows(entries):
    rows = ""
    for e in entries:
        rows += ("<tr><td>" + str(e.get("seq")) + "</td><td>" +
                 _e(e.get("kind")) + "</td><td><a href='/chain/" +
                 _e(e.get("crossing_id")) + "'>" +
                 _e(e.get("crossing_id")) + "</a></td><td>" +
                 _e(e.get("side")) + "</td><td>" + _e(e.get("ts")) +
                 "</td><td><code>" + _e(e.get("hash")) +
                 "</code></td><td><code>" + _e(e.get("prev")) +
                 "</code></td></tr>")
    return rows


def escrow_chain_page():
    ok, div = CHAIN.verify()
    body = ("<h1>Escrow receipt chain -- complete</h1>"
            "<p><a href='/'>All documents</a> &middot; verdict <b>" +
            ("MATCH" if ok else "MISMATCH") + "</b> &middot; anchor "
            "<code>" + _e(CHAIN.head_hash()) + "</code></p>"
            "<table><tr><th>Seq</th><th>Kind</th><th>Document</th>"
            "<th>Side</th><th>Time</th><th>Hash</th><th>Prev</th>"
            "</tr>" + _entry_rows(CHAIN.entries()) + "</table>")
    return _shell("Escrow chain", body)


def escrow_doc_page(ref):
    m = load_meta(ref)
    if m is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == ref]
    body = ("<h1>" + _e(ref) + "</h1>"
            "<p><a href='/'>All documents</a> &middot; "
            "<a href='/chain'>Complete chain</a></p>"
            "<p>For <b>" + _e(m["brief_ref"]) + "</b> &middot; role " +
            _e(m["role"]) + " &middot; file " + _e(m["filename"]) +
            " &middot; " + str(m["bytes"]) + " bytes &middot; state "
            "<b>" + _e(doc_state(m)) + "</b><br>SHA-256 <code>" +
            _e(m["sha256"]) + "</code></p>"
            "<h2>This document's path</h2>"
            "<table><tr><th>Seq</th><th>Kind</th><th>Document</th>"
            "<th>Side</th><th>Time</th><th>Hash</th><th>Prev</th>"
            "</tr>" + _entry_rows(entries) + "</table>")
    return _shell("Escrow -- " + ref, body)


class IdleHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    idle_timeout = 120.0

    def __init__(self, addr, handler, bind_and_activate=True):
        super().__init__(addr, handler,
                         bind_and_activate=bind_and_activate)
        self.last_activity = time.monotonic()

    def get_request(self):
        while True:
            self.socket.settimeout(max(
                1.0, self.idle_timeout -
                (time.monotonic() - self.last_activity)))
            try:
                req = super().get_request()
            except socket.timeout:
                if time.monotonic() - self.last_activity >= \
                        self.idle_timeout:
                    raise TimeoutError("idle") from None
                continue
            self.last_activity = time.monotonic()
            return req

    def process_request(self, request, client_address):
        self.last_activity = time.monotonic()
        try:
            super().process_request(request, client_address)
        finally:
            self.last_activity = time.monotonic()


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
        srv = IdleHTTPServer(None, Handler, bind_and_activate=False)
        srv.socket = sock
        srv.server_address = sock.getsockname()
    else:
        srv = IdleHTTPServer(("127.0.0.1", PORT), Handler)
    try:
        srv.serve_forever()
    except TimeoutError:
        pass


if __name__ == "__main__":
    main()
