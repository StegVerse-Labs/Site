# stegverse-booklet/1 -- an encrypted delivery that verifies itself.
#
# This file was issued by Document Escrow (escrow.stegverse.com) to
# one key holder. It carries one document, encrypted to that key:
#   - ECDH on secp256k1 (an ephemeral key pair per issue; the shared
#     secret never leaves either side),
#   - HKDF-SHA256 key derivation (info "stegverse-booklet/1"),
#   - ChaCha20 encryption with an HMAC-SHA256 tag (encrypt-then-MAC).
# Open it with the private key it was issued to:
#     python3 this-file.booklet.py <private-key-hex>
#     BOOKLET_KEY=<private-key-hex> python3 this-file.booklet.py
#     python3 this-file.booklet.py <private-key-hex> --out copy.md
# On opening, the booklet recomputes, from the record it carries:
#   1. the key's binding (the tag verifies only for the issued key),
#   2. the document's SHA-256 against the escrow record,
#   3. every carried escrow entry's hash (canonical-JSON SHA-256),
#      and the deposit entry's binding to this document,
#   4. the anchor closes the escrow's segment notes name, checked
#      hash-for-hash between the two chains' records.
# What it does NOT do: replay the full escrow chain (the subset it
# carries cannot check linkage across entries it does not hold) --
# that replay lives at the escrow's own chain face. Without the key
# there is nothing further here: a copy is obtained through the
# escrow, on the record this booklet names.
import base64
import hashlib
import hmac as _hmac
import json
import os
import struct
import sys

PAYLOAD = json.loads(base64.b64decode("__PAYLOAD_B64__").decode("utf-8"))

# --- secp256k1 -----------------------------------------------------
_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
      0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def _add(p, q):
    if p is None:
        return q
    if q is None:
        return p
    if p[0] == q[0] and (p[1] + q[1]) % _P == 0:
        return None
    if p == q:
        l = (3 * p[0] * p[0]) * pow(2 * p[1], _P - 2, _P) % _P
    else:
        l = (q[1] - p[1]) * pow(q[0] - p[0], _P - 2, _P) % _P
    x = (l * l - p[0] - q[0]) % _P
    return (x, (l * (p[0] - x) - p[1]) % _P)


def _mul(k, p):
    r = None
    while k:
        if k & 1:
            r = _add(r, p)
        p = _add(p, p)
        k >>= 1
    return r


# --- Keccak-256 (address derivation only) ---------------------------
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
       0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
       0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
       0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_R = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
      [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]


def _keccak_f(a):
    for rc in _RC:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20]
             for x in range(5)]
        d = [c[(x - 1) % 5] ^ (((c[(x + 1) % 5] << 1) |
               (c[(x + 1) % 5] >> 63)) & 0xFFFFFFFFFFFFFFFF)
             for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = \
                    ((a[x + 5 * y] << _R[x][y]) |
                     (a[x + 5 * y] >> (64 - _R[x][y]))) \
                    & 0xFFFFFFFFFFFFFFFF if _R[x][y] else a[x + 5 * y]
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] = b[x + 5 * y] ^ \
                    ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
        a[0] ^= rc
    return a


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
        a = _keccak_f(a)
    out = b"".join(a[i].to_bytes(8, "little") for i in range(4))
    return out[:32]


def key_address(priv):
    x, y = _mul(priv, _G)
    return "0x" + keccak256(
        x.to_bytes(32, "big") + y.to_bytes(32, "big"))[-20:].hex()


# --- HKDF-SHA256 / ChaCha20 -----------------------------------------
def hkdf(ikm, salt, info, length):
    prk = _hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, i = b"", b"", 1
    while len(out) < length:
        t = _hmac.new(prk, t + info + bytes([i]),
                      hashlib.sha256).digest()
        out += t
        i += 1
    return out[:length]


def _rotl(v, c):
    return ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF


def _quarter(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl(s[b] ^ s[c], 7)


def chacha20(key, nonce, counter, data):
    const = b"expand 32-byte k"
    state = list(struct.unpack("<4I", const) +
                 struct.unpack("<8I", key) + (counter,) +
                 struct.unpack("<3I", nonce))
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
        block = struct.pack(
            "<16I", *[((s[i] + initial[i]) & 0xFFFFFFFF)
                      for i in range(16)])
        chunk = data[off:off + 64]
        out += bytes(a ^ b for a, b in zip(chunk, block))
        ctr += 1
    return bytes(out)


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def entry_hash(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(canonical(body)).hexdigest()


def direction():
    print("This booklet opens only for the key it was issued to "
          "(%s)." % PAYLOAD["issued_to"])
    print("Without that key there is nothing further here. Your own "
          "copy is obtained through the escrow, on this record:")
    print("  https://escrow.stegverse.com/package/%s"
          % PAYLOAD["brief_ref"])
    print("  escrow record: %s  sha256: %s"
          % (PAYLOAD["escrow_ref"], PAYLOAD["sha256"]))


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out_path = None
    if "--out" in argv:
        out_path = argv[argv.index("--out") + 1]
    key_hex = (args[0] if args else
               os.environ.get("BOOKLET_KEY", "")).strip().lower()
    if key_hex.startswith("0x"):
        key_hex = key_hex[2:]
    if len(key_hex) != 64 or \
            any(c not in "0123456789abcdef" for c in key_hex):
        direction()
        return 2
    priv = int(key_hex, 16)
    derived = key_address(priv)
    eph = (int(PAYLOAD["ephemeral_pub"]["x"], 16),
           int(PAYLOAD["ephemeral_pub"]["y"], 16))
    shared = _mul(priv, eph)
    nonce = bytes.fromhex(PAYLOAD["nonce"])
    keys = hkdf(shared[0].to_bytes(32, "big"), nonce,
                b"stegverse-booklet/1", 64)
    ct = bytes.fromhex(PAYLOAD["ciphertext"])
    mac_data = (bytes.fromhex(PAYLOAD["ephemeral_pub"]["x"]) +
                bytes.fromhex(PAYLOAD["ephemeral_pub"]["y"]) +
                nonce + ct)
    tag = _hmac.new(keys[32:], mac_data, hashlib.sha256).hexdigest()
    if not _hmac.compare_digest(tag, PAYLOAD["tag"]):
        print("That key does not open this booklet (derived %s; "
              "issued to %s)." % (derived, PAYLOAD["issued_to"]))
        direction()
        return 2
    plain = chacha20(keys[:32], nonce, 0, ct)
    checks = []
    digest = hashlib.sha256(plain).hexdigest()
    checks.append(("document sha256 vs escrow record",
                   digest == PAYLOAD["sha256"]))
    rec = PAYLOAD["record"]
    ent_ok = all(entry_hash(e) == e["hash"]
                 for e in rec["file_entries"] + rec["order_entries"])
    checks.append(("carried escrow entries recompute", ent_ok))
    dep = [e for e in rec["file_entries"]
           if e.get("kind") == "deposit_pair"]
    checks.append(("deposit entry binds this document",
                   bool(dep) and
                   dep[0].get("sha256") == PAYLOAD["sha256"]))
    notes = {n["anchor_seq"]: n["anchor_hash"]
             for n in rec["segment_notes"]
             if n.get("anchor_seq") is not None}
    closes = {c["seq"]: c for c in rec["anchor_closes"]}
    anch_ok = all(seq in closes and
                  closes[seq]["hash"] == h
                  for seq, h in notes.items())
    checks.append(("anchor closes match the segment notes (%d)"
                   % len(notes), anch_ok))
    for name, ok in checks:
        print("%-46s %s" % (name, "MATCH" if ok else "MISMATCH"))
    if not all(ok for _, ok in checks):
        print("VERDICT: the record this booklet carries does not "
              "recompute. Do not rely on the contents.")
        return 3
    print("VERDICT: opened for %s; every carried check recomputes."
          % derived)
    if out_path:
        with open(out_path, "wb") as f:
            f.write(plain)
        print("written: %s (%d bytes)" % (out_path, len(plain)))
    else:
        sys.stdout.write(plain.decode("utf-8", "replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
