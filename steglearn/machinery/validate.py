#!/usr/bin/env python3
"""StegLearn completion validation — the recompute core.

One core, two doors: issuance (a student requests validation of their
completion record) and third-party recompute (a professor, holding the
record and the segment key, re-derives the result and checks it against
the segment standing on the StegLearn anchor chain).

Every check re-derives the lessons' own published recipes. Nothing is
taken on the record's word. The machine validates the acts; the two
answers in each lesson are presented, never recomputed — grading words
is a reader's act, and the receipt keeps the two grades separate.
"""
import base64
import hashlib
import json
import os
import subprocess
import tempfile

GENESIS = "0" * 64
HERE = os.path.dirname(os.path.abspath(__file__))
CHAIN_FILE = os.path.join(HERE, "chain.jsonl")


def sha256_hex(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def b64url_decode(s):
    s = s.strip()
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


# ---------- chain records (Lessons 2, 3, 4, 6, 8) ----------

def parse_record(text):
    """Parse the printed record format. Returns (anchor, entries) where
    entries is a list of (number, stated_hash, entry_text). Raises
    ValueError with a plain reason when a line cannot be read."""
    anchor = None
    entries = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("anchor:"):
            anchor = line.split(":", 1)[1].strip().lower()
            continue
        parts = line.split("|")
        if len(parts) < 3:
            raise ValueError("a line cannot be read: %r" % line[:40])
        try:
            num = int(parts[0].strip())
        except ValueError:
            raise ValueError("a line cannot be read: %r" % line[:40])
        entries.append((num, parts[1].strip().lower(), "|".join(parts[2:]).strip()))
    if anchor is None:
        raise ValueError("the record carries no anchor line")
    if not entries:
        raise ValueError("the record carries no entries")
    return anchor, entries


def replay_record(text):
    """Recompute every link from genesis, using only the record's texts."""
    anchor, entries = parse_record(text)
    prev = GENESIS
    rows = []
    first_departure = None
    for num, stated, txt in entries:
        recomputed = sha256_hex(prev + "\n" + txt)
        agrees = recomputed == stated
        if not agrees and first_departure is None:
            first_departure = num
        rows.append({"n": num, "stated": stated, "recomputed": recomputed, "agrees": agrees})
        prev = recomputed
    terminal = prev
    return {
        "stated_anchor": anchor,
        "entries": rows,
        "count": len(rows),
        "terminal": terminal,
        "first_departure": first_departure,
        "verdict": "MATCH" if first_departure is None and terminal == anchor else "MISMATCH",
    }


def first_divergence(text_a, text_b):
    """Walk two records position by position on text and stated hash.
    Returns the 1-based position of the first divergence, or None."""
    _, ea = parse_record(text_a)
    _, eb = parse_record(text_b)
    n = max(len(ea), len(eb))
    for i in range(n):
        if i >= len(ea) or i >= len(eb):
            return i + 1
        if ea[i][2] != eb[i][2] or ea[i][1] != eb[i][1]:
            return i + 1
    return None


# ---------- signatures (Lessons 5, 7) ----------

_SPKI_PREFIX = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")


def _der_int(x):
    x = x.lstrip(b"\x00") or b"\x00"
    if x[0] & 0x80:
        x = b"\x00" + x
    return b"\x02" + bytes([len(x)]) + x


def ecdsa_verify(pub_b64url, sig_b64url, msg_bytes):
    """ECDSA P-256 / SHA-256, Web Crypto forms (raw key, P1363 signature),
    verified through the openssl CLI."""
    try:
        raw_pub = b64url_decode(pub_b64url)
        raw_sig = b64url_decode(sig_b64url)
    except Exception:
        return False
    if len(raw_pub) != 65 or raw_pub[0] != 0x04 or len(raw_sig) != 64:
        return False
    der_key = _SPKI_PREFIX + raw_pub
    pem = "-----BEGIN PUBLIC KEY-----\n"
    b64 = base64.b64encode(der_key).decode()
    pem += "\n".join(b64[i:i + 64] for i in range(0, len(b64), 64))
    pem += "\n-----END PUBLIC KEY-----\n"
    r, s = raw_sig[:32], raw_sig[32:]
    der_sig = b"\x30" + bytes([len(_der_int(r)) + len(_der_int(s))]) + _der_int(r) + _der_int(s)
    with tempfile.TemporaryDirectory() as d:
        kp, sp, mp = os.path.join(d, "k.pem"), os.path.join(d, "s.der"), os.path.join(d, "m.bin")
        with open(kp, "w") as f:
            f.write(pem)
        with open(sp, "wb") as f:
            f.write(der_sig)
        with open(mp, "wb") as f:
            f.write(msg_bytes)
        rc = subprocess.run(
            ["openssl", "dgst", "-sha256", "-verify", kp, "-signature", sp, mp],
            capture_output=True, timeout=20,
        )
    return rc.returncode == 0


def fingerprint(pub_b64url):
    try:
        return sha256_hex(b64url_decode(pub_b64url))
    except Exception:
        return None


# ---------- the crossing receipt (Lesson 7) ----------

def check_crossing(receipt_text):
    fields = {}
    for raw in receipt_text.splitlines():
        line = raw.rstrip("\n")
        if not line.strip():
            continue
        if ": " not in line:
            return {"outcome": "NOT A CROSSING", "failures": ["a line cannot be read: %r" % line[:40]]}
        k, v = line.split(": ", 1)
        fields[k.strip()] = v
    required = ["crossing", "text", "hash",
                "a_name", "a_key", "a_fingerprint", "a_signature",
                "b_name", "b_key", "b_fingerprint", "b_signature"]
    missing = [k for k in required if k not in fields]
    if missing:
        return {"outcome": "NOT A CROSSING", "failures": ["missing fields: %s" % ", ".join(missing)]}
    content = (fields["text"] + "\n" + fields["a_name"] + "\n" + fields["b_name"]).encode("utf-8")
    failures = []
    if fields["hash"].strip().lower() != sha256_hex(content):
        failures.append("the hash does not recompute from the signed content")
    for role in ("a", "b"):
        fp = fingerprint(fields["%s_key" % role])
        if fp is None or fp != fields["%s_fingerprint" % role].strip().lower():
            failures.append("the %s fingerprint does not recompute from its key" % role)
        if not ecdsa_verify(fields["%s_key" % role], fields["%s_signature" % role], content):
            failures.append("the %s signature does not verify" % role)
    witnessed = False
    if fields.get("witness", "").strip().lower() != "none":
        wmissing = [k for k in ("w_name", "w_key", "w_fingerprint", "w_signature") if k not in fields]
        if wmissing:
            failures.append("witness fields missing: %s" % ", ".join(wmissing))
        else:
            fp = fingerprint(fields["w_key"])
            if fp is None or fp != fields["w_fingerprint"].strip().lower():
                failures.append("the witness fingerprint does not recompute from its key")
            if not ecdsa_verify(fields["w_key"], fields["w_signature"], content):
                failures.append("the witness signature does not verify")
            witnessed = not failures
    if failures:
        return {"outcome": "NOT A CROSSING", "failures": failures}
    return {"outcome": "EXECUTED" if witnessed else "ATTESTED", "failures": []}


# ---------- dispositions (Lesson 8) ----------

GOVERNANCES = {
    "one": {"name": "Internal Consistency", "rules": [1, 2]},
    "two": {"name": "Anchored Continuity", "rules": [1, 2, 3]},
}


def derive_disposition(record_text, placed_anchor, which):
    rep = replay_record(record_text)
    facts = {
        1: rep["first_departure"] is None,
        2: rep["terminal"] == rep["stated_anchor"],
        3: rep["terminal"] == placed_anchor.strip().lower(),
    }
    gov = GOVERNANCES[which]
    deciding = 0
    for r in gov["rules"]:
        if not facts[r]:
            deciding = r
            break
    disposition = "ALLOW" if deciding == 0 else "NON-ALLOW"
    deciding_name = "no rule failed" if deciding == 0 else "Rule %d" % deciding
    lines = [
        "case: the anchored record claim",
        "governance: " + gov["name"],
        "rule 1: " + ("PASS" if facts[1] else "FAIL"),
        "rule 2: " + ("PASS" if facts[2] else "FAIL"),
        "rule 3: " + (("PASS" if facts[3] else "FAIL") if 3 in gov["rules"] else "not in this set"),
        "disposition: " + disposition,
        "deciding rule: " + deciding_name,
    ]
    receipt = "\n".join(lines) + "\nseal: " + sha256_hex("\n".join(lines))
    return {"receipt": receipt, "disposition": disposition, "deciding": deciding_name, "facts": facts}


# ---------- the bundle ----------

LESSON_NAMES = {
    "1": "the hash", "2": "the chain", "3": "replay", "4": "the pair",
    "5": "the signature", "6": "the anchor", "7": "the receipt", "8": "the determination",
}


def _norm_hash(h):
    h = (h or "").strip().lower()
    if h.startswith("sha256:"):
        h = h[7:]
    return h


def _lesson(lessons, n):
    v = lessons.get(n)
    return v if isinstance(v, dict) else {}


def validate_bundle(bundle):
    """Recompute a completion record. Returns per-lesson states, the
    answers states, the overall result, and the record hash."""
    if not isinstance(bundle, dict) or not isinstance(bundle.get("lessons"), dict):
        return {"lessons": {}, "answers": {}, "overall": "INCOMPLETE AT LESSON 1",
                "record_hash": None, "error": "the record is not a StegLearn completion record"}
    lessons = bundle["lessons"]
    out = {}
    answers = {}

    def done(n, state, detail):
        out[n] = {"state": state, "detail": detail}
        a = _lesson(lessons, n).get("answers") or {}
        answers[n] = "PRESENTED" if (a.get("proves") or "").strip() and (a.get("not_proves") or "").strip() else "ABSENT"

    # Lesson 1 — the hash
    l = _lesson(lessons, "1")
    if not l.get("text") or not l.get("sha256"):
        done("1", "INCOMPLETE", "the text or its claimed SHA-256 is missing")
    else:
        actual = sha256_hex(l["text"])
        done("1", "RECOMPUTED" if actual == _norm_hash(l["sha256"]) else "DEPARTS",
             "the SHA-256 recomputes from the text" if actual == _norm_hash(l["sha256"])
             else "the claimed SHA-256 does not recompute from the text")

    # Lesson 2 — the chain
    l = _lesson(lessons, "2")
    if not l.get("record"):
        done("2", "INCOMPLETE", "the chain record is missing")
    else:
        try:
            rep = replay_record(l["record"])
            done("2", "RECOMPUTED" if rep["verdict"] == "MATCH" else "DEPARTS",
                 "the chain replays MATCH at its stated anchor" if rep["verdict"] == "MATCH"
                 else "the chain departs first at entry %s" % rep["first_departure"])
        except ValueError as e:
            done("2", "DEPARTS", "the record cannot be read: %s" % e)

    # Lesson 3 — replay
    l = _lesson(lessons, "3")
    if not l.get("record") or not l.get("claimed_terminal") or not l.get("claimed_verdict"):
        done("3", "INCOMPLETE", "the record, the claimed verdict, or the claimed terminal is missing")
    else:
        try:
            rep = replay_record(l["record"])
            ok = (rep["terminal"] == _norm_hash(l["claimed_terminal"])
                  and rep["verdict"] == str(l["claimed_verdict"]).strip().upper()
                  and (l.get("claimed_first_departure") in (None, "")
                       or rep["first_departure"] == int(l["claimed_first_departure"])))
            done("3", "RECOMPUTED" if ok else "DEPARTS",
                 "the replay reproduces the claimed verdict, terminal, and first departure" if ok
                 else "the replay gives %s, terminal %s, first departure %s — not what was claimed"
                      % (rep["verdict"], rep["terminal"], rep["first_departure"]))
        except (ValueError, TypeError) as e:
            done("3", "DEPARTS", "the record cannot be read: %s" % e)

    # Lesson 4 — the pair
    l = _lesson(lessons, "4")
    if not l.get("record_a") or not l.get("record_b") or l.get("claimed_first_divergence") is None:
        done("4", "INCOMPLETE", "one of the two records or the claimed first divergence is missing")
    else:
        try:
            div = first_divergence(l["record_a"], l["record_b"])
            claim = l["claimed_first_divergence"]
            claim = None if claim in ("", "none", "NONE") else int(claim)
            done("4", "RECOMPUTED" if div == claim else "DEPARTS",
                 "the pair first diverges where claimed" if div == claim
                 else "the pair first diverges at entry %s — not what was claimed" % div)
        except (ValueError, TypeError) as e:
            done("4", "DEPARTS", "a record cannot be read: %s" % e)

    # Lesson 5 — the signature
    l = _lesson(lessons, "5")
    if not l.get("message") or not l.get("public_key") or not l.get("signature"):
        done("5", "INCOMPLETE", "the message, the public key, or the signature is missing")
    else:
        ok = ecdsa_verify(l["public_key"], l["signature"], l["message"].encode("utf-8"))
        done("5", "RECOMPUTED" if ok else "DEPARTS",
             "the signature verifies against the key and the message" if ok
             else "the signature does not verify against the key and the message")

    # Lesson 6 — the anchor
    l = _lesson(lessons, "6")
    if not l.get("record") or not l.get("placed_anchor"):
        done("6", "INCOMPLETE", "the record or the placed anchor is missing")
    else:
        try:
            rep = replay_record(l["record"])
            anchored = rep["terminal"] == _norm_hash(l["placed_anchor"])
            ok = rep["verdict"] == "MATCH" and anchored
            detail = ("the record replays MATCH and its terminal is the placed anchor" if ok
                      else "the record replays %s; its terminal %s the placed anchor"
                           % (rep["verdict"], "is" if anchored else "is not"))
            done("6", "RECOMPUTED" if ok else "DEPARTS", detail)
        except ValueError as e:
            done("6", "DEPARTS", "the record cannot be read: %s" % e)

    # Lesson 7 — the receipt
    l = _lesson(lessons, "7")
    if not l.get("receipt"):
        done("7", "INCOMPLETE", "the crossing receipt is missing")
    else:
        res = check_crossing(l["receipt"])
        ok = res["outcome"] in ("EXECUTED", "ATTESTED")
        done("7", "RECOMPUTED" if ok else "DEPARTS",
             "the crossing recomputes as %s" % res["outcome"] if ok
             else "not a crossing: %s" % "; ".join(res["failures"]))

    # Lesson 8 — the determination
    l = _lesson(lessons, "8")
    if not l.get("record") or not l.get("placed_anchor") or not l.get("receipt_one") or not l.get("receipt_two"):
        done("8", "INCOMPLETE", "the record, the placed anchor, or one of the disposition receipts is missing")
    else:
        try:
            d1 = derive_disposition(l["record"], l["placed_anchor"], "one")
            d2 = derive_disposition(l["record"], l["placed_anchor"], "two")
            ok1 = l["receipt_one"].strip() == d1["receipt"]
            ok2 = l["receipt_two"].strip() == d2["receipt"]
            ok = ok1 and ok2
            bad = []
            if not ok1:
                bad.append("the Governance One receipt does not match the derivation (%s)" % d1["disposition"])
            if not ok2:
                bad.append("the Governance Two receipt does not match the derivation (%s)" % d2["disposition"])
            done("8", "RECOMPUTED" if ok else "DEPARTS",
                 "both dispositions re-derive and both receipt seals verify" if ok else "; ".join(bad))
        except ValueError as e:
            done("8", "DEPARTS", "the record cannot be read: %s" % e)

    overall = "ALL EIGHT LESSONS RECOMPUTED CLEAN"
    for n in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        st = out.get(n, {}).get("state")
        if st == "DEPARTS":
            overall = "DEPARTS AT LESSON %s" % n
            break
        if st == "INCOMPLETE":
            overall = "INCOMPLETE AT LESSON %s" % n
            break
    canon = json.dumps(bundle, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {"lessons": out, "answers": answers, "overall": overall,
            "record_hash": "sha256:" + sha256_hex(canon)}


def summary_line(result):
    """The per-lesson state string carried in the chain segment."""
    parts = []
    for n in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        parts.append("%s=%s" % (n, result["lessons"].get(n, {}).get("state", "INCOMPLETE")))
    return ",".join(parts)


# ---------- the anchor chain ----------

def replay_chain():
    """Replay the StegLearn anchor chain. Returns (verdict, count, break_at)."""
    import record as record_mod
    prev = GENESIS
    count = 0
    if os.path.exists(CHAIN_FILE):
        with open(CHAIN_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                e = json.loads(line)
                body = {k: e[k] for k in e if k != "hash"}
                expect = sha256_hex(e.get("prev", "") + "\n" + record_mod.canonical(body))
                if e.get("prev") != prev or expect != e.get("hash"):
                    return ("MISMATCH", count, e.get("seq"))
                prev = e["hash"]
                count += 1
    return ("MATCH", count, None)


def find_segment(key):
    """Find the chain entry whose hash is the given segment key."""
    if not os.path.exists(CHAIN_FILE):
        return None
    with open(CHAIN_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            e = json.loads(line)
            if e.get("hash") == key:
                return e
    return None


def recompute_check(bundle, key):
    """The professor's recompute: re-derive the result from the record and
    check the derivation against the segment standing on the chain."""
    health, count, break_at = replay_chain()
    result = validate_bundle(bundle)
    seg = find_segment((key or "").strip())
    stands = False
    reasons = []
    if health != "MATCH":
        reasons.append("this node's chain does not replay (first departure at entry %s); it is not a healthy node" % break_at)
    if seg is None:
        reasons.append("no segment with that key stands on the chain")
    else:
        detail = seg.get("detail", "")
        m_rec = None
        m_res = None
        m_less = None
        for part in detail.split(". "):
            if part.startswith("record: "):
                m_rec = part[len("record: "):].strip()
            elif part.startswith("result: "):
                m_res = part[len("result: "):].strip()
            elif part.startswith("lessons: "):
                m_less = part[len("lessons: "):].strip()
        if m_rec != result["record_hash"]:
            reasons.append("the recomputed record hash does not meet the segment")
        if m_res != result["overall"]:
            reasons.append("the recomputed result (%s) does not meet the segment's result (%s)" % (result["overall"], m_res))
        if m_less != summary_line(result):
            reasons.append("the recomputed per-lesson states do not meet the segment")
        if health == "MATCH" and not reasons:
            stands = True
    return {"stands": stands, "reasons": reasons, "result": result,
            "chain": {"verdict": health, "entries": count},
            "segment": ({"seq": seg.get("seq"), "ts": seg.get("ts")} if seg else None)}
