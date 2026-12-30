#!/usr/bin/env python3
"""The receipt record for the socials component.

One receipt per publication, born at creation. Its segment is empty until
posts are made and confirmed: each platform posting appends one segment
{platform, platform_post_id, canonical_url, pair, readback}. A scheduled
post is a receipt with no posted segments; when its posting fires, the
segments land on the SAME receipt and it becomes the most recent post.
Nothing is copied and nothing moves -- every state is computed from the
segments at query time.

Files (in the component state dir):
  receipts.jsonl       one JSON object per receipt
  receipt_chain.jsonl  hash chain over receipts, one entry per receipt
  platforms.json       the platform directory (profile links)
  post_chain.jsonl     the segment-pair chain (minted by the posting code)
"""
import hashlib
import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("SOCIALS_STATE", os.path.join(HERE, "state"))


def _now():
    return datetime.now(timezone.utc).isoformat()


def _path(name):
    return os.path.join(STATE, name)


def _read_jsonl(name):
    out = []
    p = _path(name)
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def load_receipts():
    """Newest first (prepend order): the chain reads head-down."""
    receipts = _read_jsonl("receipts.jsonl")
    receipts.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return receipts


def load_chain():
    return {e.get("receipt_ref"): e for e in _read_jsonl("receipt_chain.jsonl")}


def load_platforms():
    try:
        with open(_path("platforms.json")) as f:
            return json.load(f).get("platforms", [])
    except (OSError, ValueError):
        return []


def segment_state(receipt, seg):
    """Honest states only, computed from the record at query time."""
    if seg.get("state") == "OPEN" or not seg.get("platform_post_id"):
        return "OPEN"
    if receipt.get("content") is None:
        return "NOT_YET_READ_BACK"
    digest = hashlib.sha256(receipt.get("content", "").encode()).hexdigest()
    if digest != receipt.get("content_sha256"):
        return "RECORD_INCONSISTENT"
    rb = seg.get("readback_sha256")
    if not rb:
        return "NOT_YET_READ_BACK"
    return "MATCH" if rb == digest else "MISMATCH"


def receipt_state(receipt):
    segs = receipt.get("segments", [])
    posted = [s for s in segs if s.get("platform_post_id")]
    if not posted:
        return "SCHEDULED"
    states = [segment_state(receipt, s) for s in segs]
    if "OPEN" in states:
        return "SEGMENTS_OPEN"
    if all(s == "MATCH" for s in states):
        return "CONFIRMED"
    return "POSTED"


def _next_ref():
    return f"RCPT-{len(_read_jsonl('receipts.jsonl')) + 1:06d}"


def _chain_append(receipt):
    chain = _read_jsonl("receipt_chain.jsonl")
    prev = chain[-1]["hash"] if chain else "GENESIS"
    entry = {"seq": len(chain) + 1, "act": "receipt",
             "receipt_ref": receipt["receipt_ref"],
             "content_sha256": receipt["content_sha256"],
             "created_at": receipt["created_at"], "prev": prev}
    entry["hash"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with open(_path("receipt_chain.jsonl"), "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def create_receipt(content, terms_version, holder, scheduled_for=None,
                   intended_platforms=None, license_days=None):
    receipt = {
        "receipt_ref": _next_ref(),
        "content": content,
        "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "terms_version": terms_version, "holder": holder,
        "created_at": _now(), "scheduled_for": scheduled_for,
        "license": ({"granted_at": _now(),
                     "expires_at": _plus_days(_now(), license_days),
                     "term": f"material may be used for exactly {license_days} days; deletion is a consequence of acceptance of the upload"}
                    if license_days else None),
        "segments": [{"platform": p, "state": "OPEN", "platform_post_id": None,
                      "canonical_url": None, "posted_at": None, "pair": None,
                      "release_pair": None, "readback_sha256": None,
                      "readback_at": None, "legacy_ref": None,
                      "compute_cost": None}
                     for p in (intended_platforms or [])],
    }
    with open(_path("receipts.jsonl"), "a") as f:
        f.write(json.dumps(receipt) + "\n")
    _chain_append(receipt)
    return receipt


def find_receipt_for_posting(content_sha256, platform):
    """The receipt a posting act belongs to: same content, and its segment
    for this platform not yet posted. A scheduled receipt matches here --
    the posting transitions THAT receipt."""
    for r in load_receipts():
        if r.get("content_sha256") != content_sha256:
            continue
        for s in r.get("segments", []):
            if s.get("platform") == platform and not s.get("platform_post_id"):
                return r
        if not any(s.get("platform") == platform for s in r.get("segments", [])):
            return r
    return None


def add_segment(receipt_ref, segment):
    receipts = _read_jsonl("receipts.jsonl")
    for r in receipts:
        if r.get("receipt_ref") != receipt_ref:
            continue
        segs = [s for s in r.get("segments", [])
                if s.get("platform") != segment.get("platform")]
        segs.append(segment)
        # stable platform order: linkedin, facebook, discord, x, then others
        order = {"linkedin": 0, "facebook": 1, "discord": 2, "x": 3}
        segs.sort(key=lambda s: order.get(s.get("platform"), 9))
        r["segments"] = segs
        # the debit lands at the time of the post: the first posted
        # segment converts this receipt's funding reservation to a debit
        fnd = r.get("funding") or {}
        if fnd and not fnd.get("debit") and any(
                s.get("platform_post_id") for s in segs):
            fnd["debit"] = {"at": _now(), "source": fnd.get("source"),
                            "lot_id": fnd.get("lot_id"),
                            "rate_usd": fnd.get("rate_usd")}
            r["funding"] = fnd
        with open(_path("receipts.jsonl"), "w") as f:
            for x in receipts:
                f.write(json.dumps(x) + "\n")
        return r
    raise KeyError(f"no receipt {receipt_ref}")


# ---- pricing, purchases, standing (SOCIALS-PRICE-01) ----

def load_pricing():
    with open(_path("price_schedule.json")) as f:
        return json.load(f)


def load_purchases():
    return _read_jsonl("purchases.jsonl")


def _plus_days(iso, days):
    from datetime import timedelta
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (t + timedelta(days=days)).isoformat()


def record_purchase(kind, posts, rate_usd, amount_usd, payment_ref,
                    holder_name=None):
    pricing = load_pricing()
    now = _now()
    lot = {"lot_id": f"LOT-{len(load_purchases()) + 1:06d}", "kind": kind,
           "posts": posts, "rate_usd": rate_usd, "amount_usd": amount_usd,
           "payment_ref": payment_ref, "holder_name": holder_name,
           "purchased_at": now,
           "expires_at": _plus_days(now, pricing.get("expiry_days", 90))}
    with open(_path("purchases.jsonl"), "a") as f:
        f.write(json.dumps(lot) + "\n")
    return lot


def _month_key(iso):
    return (iso or "")[:7]


def holder_standing(now=None):
    """Standing is computed from the record at query time, never stored:
    unexpired purchase lots (FIFO) + the I0 monthly allowance, minus
    debits (funded receipts that posted) and reservations (funded
    receipts scheduled, not yet posted)."""
    now = now or _now()
    pricing = load_pricing()
    lots = []
    for lot in load_purchases():
        if lot["expires_at"] > now:
            lots.append(dict(lot, remaining=lot["posts"]))
    lots.sort(key=lambda l: l["purchased_at"])
    debits, reservations = [], []
    i0_used = 0
    for r in load_receipts():
        fnd = r.get("funding") or {}
        if not fnd:
            continue
        posted = any(s.get("platform_post_id") for s in r.get("segments", []))
        if fnd.get("source") == "I0":
            if _month_key(r.get("created_at")) == _month_key(now):
                i0_used += 1
            continue
        entry = {"receipt_ref": r["receipt_ref"], "lot_id": fnd.get("lot_id")}
        (debits if posted else reservations).append(entry)
    for e in debits + reservations:
        for lot in lots:
            if lot["lot_id"] == e["lot_id"] and lot["remaining"] > 0:
                lot["remaining"] -= 1
                break
    i0_limit = pricing["introductory"]["posts_per_month"]
    return {"lots": lots,
            "lot_balance": sum(l["remaining"] for l in lots),
            "i0_remaining": max(0, i0_limit - i0_used),
            "debits": debits, "reservations": reservations}


def fund_next(now=None):
    """The funding source for the next creation act, or None: the I0
    allowance first (it lapses monthly), then the oldest unexpired lot."""
    st = holder_standing(now)
    if st["i0_remaining"] > 0:
        return {"source": "I0"}
    for lot in st["lots"]:
        if lot["remaining"] > 0:
            return {"source": "lot", "lot_id": lot["lot_id"],
                    "rate_usd": lot["rate_usd"]}
    return None


def create_escrowed_receipt(content, terms_version, holder, scheduled_for,
                            platforms, creator, funding, raw_text=None,
                            media=None, license_days=None):
    """A scheduled post: the receipt is born at creation, its package
    (body + media manifest) deposited in escrow custody. The public
    record carries the hash, the schedule, and the state -- not the body."""
    receipt = {
        "receipt_ref": _next_ref(),
        "content": None,
        "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "terms_version": terms_version, "holder": holder,
        "created_at": _now(), "scheduled_for": scheduled_for,
        "creator": creator, "funding": funding,
        "escrow": {"deposit_ref": None, "deposited_at": _now(),
                   "release_at": scheduled_for, "state": "ESCROWED",
                   "release": None},
        "license": ({"granted_at": _now(),
                     "expires_at": _plus_days(_now(), license_days),
                     "term": f"material may be used for exactly {license_days} days; deletion is a consequence of acceptance of the upload"}
                    if license_days else None),
        "segments": [{"platform": p, "state": "OPEN", "platform_post_id": None,
                      "canonical_url": None, "posted_at": None, "pair": None,
                      "release_pair": None, "readback_sha256": None,
                      "readback_at": None, "legacy_ref": None,
                      "compute_cost": None} for p in platforms],
    }
    esc_dir = os.path.join(STATE, "escrow")
    os.makedirs(esc_dir, exist_ok=True)
    manifest = []
    for m in (media or []):
        manifest.append({"name": m["name"], "sha256": m["sha256"],
                         "kind": m.get("kind", "file")})
    receipt["media_manifest"] = manifest
    pkg = {"receipt_ref": receipt["receipt_ref"], "content": content,
           "raw_text": raw_text if raw_text is not None else content,
           "platforms": platforms, "creator": creator, "media": manifest,
           "deposited_at": receipt["escrow"]["deposited_at"]}
    for m in (media or []):
        if m.get("data_b64"):
            import base64
            mdir = os.path.join(esc_dir, receipt["receipt_ref"] + ".media")
            os.makedirs(mdir, exist_ok=True)
            with open(os.path.join(mdir, m["name"]), "wb") as f:
                f.write(base64.b64decode(m["data_b64"]))
    pkg_path = os.path.join(esc_dir, receipt["receipt_ref"] + ".json")
    with open(pkg_path, "w") as f:
        json.dump(pkg, f)
    receipt["escrow"]["deposit_ref"] = f"ESCROW://socials/{receipt['receipt_ref']}"
    with open(_path("receipts.jsonl"), "a") as f:
        f.write(json.dumps(receipt) + "\n")
    _chain_append(receipt)
    return receipt


# ---- escrow release ----

def _chain_append_event(receipt, act):
    chain = _read_jsonl("receipt_chain.jsonl")
    prev = chain[-1]["hash"] if chain else "GENESIS"
    entry = {"seq": len(chain) + 1, "act": act,
             "receipt_ref": receipt["receipt_ref"],
             "content_sha256": receipt["content_sha256"],
             "created_at": _now(), "prev": prev}
    entry["hash"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with open(_path("receipt_chain.jsonl"), "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def _rewrite_receipt(updated):
    rows = load_receipts()
    rows = [updated if r["receipt_ref"] == updated["receipt_ref"] else r
            for r in rows]
    rows.sort(key=lambda r: r["receipt_ref"])
    with open(_path("receipts.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _escrow_pkg_path(receipt_ref):
    return os.path.join(STATE, "escrow", receipt_ref + ".json")


def _media_path(receipt_ref, name):
    return os.path.join(STATE, "escrow", receipt_ref + ".media", name)


def release_due(now=None, poster=None):
    """The release act: for every escrowed receipt whose time condition
    has arrived, verify the deposited package against the creation hash
    (content + every media member). A package that verifies is RELEASED
    at grade CONFIRMED_AND_VERIFIED and its content restored to the
    public record; a package that fails is a DISCREPANCY, never a
    release. The poster, when given, fires the mounted platforms --
    demand-instantiated by this act, never by a timer."""
    now = now or _now()
    outcomes = []
    for r in load_receipts():
        esc = r.get("escrow") or {}
        if esc.get("state") != "ESCROWED":
            continue
        if (esc.get("release_at") or "9999") > now:
            continue
        ref = r["receipt_ref"]
        try:
            with open(_escrow_pkg_path(ref)) as f:
                pkg = json.load(f)
        except OSError:
            pkg = None
        problems = []
        if pkg is None:
            problems.append("escrow package missing")
        else:
            if hashlib.sha256(pkg.get("content", "").encode()).hexdigest() \
                    != r["content_sha256"]:
                problems.append("content hash mismatch")
            for m in pkg.get("media", []):
                p = _media_path(ref, m["name"])
                if not os.path.exists(p):
                    problems.append(f"media member missing: {m['name']}")
                else:
                    with open(p, "rb") as f:
                        if hashlib.sha256(f.read()).hexdigest() != m["sha256"]:
                            problems.append(f"media hash mismatch: {m['name']}")
        if problems:
            esc["state"] = "DISCREPANCY"
            esc["release"] = {"at": now, "grade": None,
                              "discrepancy": problems}
            r["escrow"] = esc
            _rewrite_receipt(r)
            _chain_append_event(r, "release_discrepancy")
            outcomes.append({"receipt_ref": ref, "outcome": "DISCREPANCY",
                             "problems": problems})
            continue
        r["content"] = pkg["content"]
        pair = "REL-" + hashlib.sha256(
            (ref + r["content_sha256"] + now).encode()).hexdigest()[:12]
        esc["state"] = "RELEASED"
        esc["release"] = {"at": now, "grade": "CONFIRMED_AND_VERIFIED",
                          "pair": pair}
        r["escrow"] = esc
        _rewrite_receipt(r)
        _chain_append_event(r, "release")
        fired, fire_errors = [], []
        if poster:
            try:
                fired = poster(r, pkg) or []
            except Exception as e:
                fire_errors.append(str(e))
        outcomes.append({"receipt_ref": ref, "outcome": "RELEASED",
                         "grade": "CONFIRMED_AND_VERIFIED", "pair": pair,
                         "fired": fired, "fire_errors": fire_errors})
    return outcomes


def revoke_projection(receipt_ref, by="holder"):
    """Revocation is a state transition on the holder's side: the
    projection stops serving, and every surface rendering by reference
    goes dark. It binds exactly where custody never transferred --
    surfaces fed by the projection. Platform-uploaded copies are
    governed by the platform (deletion there is a separate, receipted
    request, not this act)."""
    for r in load_receipts():
        if r["receipt_ref"] == receipt_ref:
            now = _now()
            pair = "RVK-" + hashlib.sha256(
                (receipt_ref + now).encode()).hexdigest()[:12]
            r["projection"] = {"state": "REVOKED", "at": now, "by": by,
                               "pair": pair}
            _rewrite_receipt(r)
            _chain_append_event(r, "projection_revoked")
            return r["projection"]
    return None


def projection_state(receipt):
    return (receipt.get("projection") or {}).get("state", "ACTIVE")


# ---- license terms and deletion accountability ----

def deletion_due(now=None):
    """Posted segments whose license has lapsed: deletion is due as a
    consequence of the original upload's term, not as a new request.
    The chain holds the accountability either way -- a platform that
    performs shows its deletion pair; one that does not stands in
    recorded non-performance."""
    now = now or _now()
    due = []
    for r in load_receipts():
        lic = r.get("license") or {}
        if not lic.get("expires_at") or lic["expires_at"] > now:
            continue
        for s in r.get("segments", []):
            if s.get("platform_post_id") and not s.get("deletion"):
                due.append({"receipt_ref": r["receipt_ref"],
                            "platform": s["platform"],
                            "platform_post_id": s["platform_post_id"],
                            "license_expires_at": lic["expires_at"]})
    return due


def record_deletion(receipt_ref, platform, deletion_pair, verified=False):
    """Record a performed deletion against its segment: the pair, and
    whether a readback verified the post is gone."""
    for r in load_receipts():
        if r["receipt_ref"] != receipt_ref:
            continue
        for s in r.get("segments", []):
            if s["platform"] == platform:
                s["deletion"] = {"at": _now(), "pair": deletion_pair,
                                 "verified": verified}
        _rewrite_receipt(r)
        _chain_append_event(r, "deletion")
        return r
    return None
