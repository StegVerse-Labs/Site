#!/usr/bin/env python3
"""MailHub -- multi-lane mail submission and dispatch.

One door, many lanes, one receipt. A submitter submits a
delivery request once; the hub computes an offer from every
lane under the action-window contract; DISPATCH-v1 recommends
a lane; dispatch on a performing lane places the real order
with that lane and links the receipts. The customer sees
exactly one price per offer; what the proof tier PROVES is
stated on every offer and receipt, never blurred.

UNCONDITIONAL INGRESS: POST /submit refuses nothing at the
door. Governance answers after input, per lane: each lane's
offer is ALLOW or NON-ALLOW with the reason named, and a lane
that is declared but not integrated says so and states its
contract instead of inventing a price or a window.

DESTINATION-BOUND PAYMENT (the principal's delivery-payment
principle, 2026-11-25 17:10 CST): a delivery is a chain of
receipt-capable crossings -- hub acceptance, lane dispatch,
induction, delivery -- and no delivery is fully paid until
the DESTINATION ACTION (delivery, evidenced at the chosen
proof tier) is reached. The ledger obligation is RECORDED at
dispatch and SETTLED only when the delivery transition
receipts on this chain; every intermediate hop is a receipted
transition pair, so a failure localizes to the segment after
the last good receipt.

Lanes in GEN 01:
  usps     performs DOMESTIC (US) letters via Mailed
           (127.0.0.1:8805). Prices from Mailed's tier
           schedule (offer.json GEN 02, read and named in
           the mapping below).
  courier  DECLARED, NOT INTEGRATED. Always answers
           DECLARED_UNAVAILABLE with its contract stated.

Routes:
  GET  /health                {"status": "ok", "service": "mailhub"}
  GET  /replay                chain replay verdict
  GET  /chain/manifest.json   entries, crossings, pairs, anchor
  GET  /submissions/<id>      submission + offers + dispatch state
  GET  /board.json            all submissions with status
  POST /submit                unconditional ingress; lane offers
  POST /dispatch              {submission_id, lane?} -> DISPATCH-v1
  POST /transition            {submission_id, stage} receipted hop;
                              stage "delivered" is the destination
                              action and settles the obligation

Stdlib only. Demand-instantiated form like the siblings
(LISTEN_FDS socket activation, idle dismissal). Port via
MAILHUB_PORT (default 8808). State under MAILHUB_STATE
(default ./state). Sibling endpoints via MAILHUB_MAIL_URL
(default http://127.0.0.1:8805) and MAILHUB_LEDGER_URL
(default http://127.0.0.1:8806, in ledger_client).
"""

import base64
import json
import os
import socket
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import ChainLog, canonical, entry_hash, sha256_hex

import action_window
import ledger_client

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("MAILHUB_PORT", "8808"))
STATE = os.environ.get("MAILHUB_STATE", os.path.join(HERE, "state"))
SUBMISSIONS_DIR = os.path.join(STATE, "submissions")
CHAIN_PATH = os.path.join(STATE, "chain.jsonl")
ACCOUNT_PATH = os.path.join(STATE, "hub_account.json")
MAIL_URL = os.environ.get("MAILHUB_MAIL_URL", "http://127.0.0.1:8805")

os.makedirs(SUBMISSIONS_DIR, exist_ok=True)

CHAIN = ChainLog(CHAIN_PATH)
LOCK = threading.Lock()
ACCOUNT = ledger_client.HubAccount(ACCOUNT_PATH)

# ----------------------------------------------------------------
# PROOF-v1 -- the proof tiers, as a named versioned schedule.
# Surcharges are the hub's cross-lane proof prices (cents);
# the statement is what the tier PROVES, carried verbatim on
# every offer and receipt.
# ----------------------------------------------------------------
PROOF_VERSION = "PROOF-v1"
PROOF_TIERS = {
    "scan": {
        "surcharge_cents": 0,
        "proves": "piece entered and moved through the carrier "
                  "network (tracking events)",
    },
    "photo": {
        "surcharge_cents": 400,
        "proves": "piece photographed at the delivery door "
                  "(presence at the address, not the "
                  "recipient's hands)",
    },
    "signature": {
        "surcharge_cents": 1100,
        "proves": "a signature captured at handover and "
                  "retained (a hand took the piece)",
    },
    "video": {
        "surcharge_cents": 900,
        "proves": "video of the handover event, retained "
                  "(the exchange itself)",
    },
}

# ----------------------------------------------------------------
# The usps lane's price schedule: Mailed's classes, read from
# stegverse-mail/offer.json (GEN 02) and named here. The hub
# composes one-page letters, within every class's included
# pages, so the class base price is the class price.
#   letter        300   First-Class letter, NO tracking
#   certified    1100   Certified Mail with tracking number
#   certified_rr 1400   Certified + signed return receipt
#   flat_tracked 1500   flat & tracked (not a letter class)
# Proof mapping (truthful, never blurred): a tier maps to the
# cheapest Mailed class that can actually produce its proof.
#   scan      -> certified     (tracking events exist)
#   signature -> certified_rr  (a signature is captured and
#                              the return receipt retained)
#   photo     -> NON-ALLOW     (USPS produces no photo)
#   video     -> NON-ALLOW     (USPS produces no video)
# The plain letter class performs NO tier: it has no tracking,
# so even scan would be a false statement on it.
# ----------------------------------------------------------------
MAILED_CLASSES = {
    "letter": {"base_cents": 300, "tracking": False,
               "label": "Letter -- USPS First-Class, standard "
                        "envelope"},
    "certified": {"base_cents": 1100, "tracking": True,
                  "label": "USPS Certified Mail with tracking "
                           "number"},
    "certified_rr": {"base_cents": 1400, "tracking": True,
                     "label": "USPS Certified Mail with tracking "
                              "+ signed return receipt"},
    "flat_tracked": {"base_cents": 1500, "tracking": True,
                     "label": "Flat & tracked -- rigid mailer, "
                              "free tracking number"},
}
USPS_PROOF_TO_CLASS = {"scan": "certified",
                       "signature": "certified_rr"}
BASE_CARRIAGE_CLASS = "letter"

# The courier lane's contract, stated as declared data (the
# same text the action-window envelope carries). The lane is
# DECLARED, NOT INTEGRATED: it never returns a price or an
# action window, because none can be promised.
COURIER_CONTRACT = {
    "availability": action_window.COURIER_ALTERNATIVE["availability"],
    "pricing": action_window.COURIER_ALTERNATIVE["pricing"],
    "selection": action_window.COURIER_ALTERNATIVE["selection"],
    "signature": action_window.COURIER_ALTERNATIVE["signature"],
    "legal_standing":
        action_window.COURIER_ALTERNATIVE["legal_standing"],
}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def submission_path(submission_id):
    return os.path.join(SUBMISSIONS_DIR, submission_id + ".json")


def load_submission(submission_id):
    if not submission_id or not all(
            c.isalnum() or c in "-_" for c in submission_id):
        return None
    p = submission_path(submission_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_submission(sub):
    p = submission_path(sub["submission_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(sub))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def append_pair(fields):
    a = CHAIN.append(dict(fields, side="customer"))
    b = CHAIN.append(dict(fields, side="service"))
    return a, b


# ----------------------------------------------------------------
# Lane offers
# ----------------------------------------------------------------

def _price_breakdown(proof_tier, mail_class):
    """The composition rule, stated on the offer (PROOF-v1 /
    CLASS): on the usps lane the customer price is the
    performing class's base price -- the class schedule
    already prices the proof, so the PROOF-v1 surcharge is
    NOT stacked on top (no double count). PROOF-v1 was
    calibrated on the postal delta: letter base 300 +
    signature surcharge 1100 = certified_rr base 1400,
    exactly. For scan, the certified class's delta over the
    letter base (800) is the carrier's own tracking charge,
    embodied in the class, not a hub surcharge (PROOF-v1
    scan is +0). On lanes with no class schedule (courier,
    future lanes), price would compose as base carriage +
    PROOF-v1 surcharge."""
    cls = MAILED_CLASSES[mail_class]
    base = MAILED_CLASSES[BASE_CARRIAGE_CLASS]["base_cents"]
    surcharge = PROOF_TIERS[proof_tier]["surcharge_cents"]
    return {
        "rule": "PROOF-v1/CLASS",
        "base_carriage_cents": base,
        "base_carriage_class": BASE_CARRIAGE_CLASS,
        "proof_tier": proof_tier,
        "proof_v1_surcharge_cents": surcharge,
        "performing_class": mail_class,
        "performing_class_base_cents": cls["base_cents"],
        "carrier_class_delta_cents": cls["base_cents"] - base,
        "price_cents": cls["base_cents"],
        "note": "price is the performing class price; the "
                "PROOF-v1 surcharge is not stacked on the "
                "postal lane (no double count)",
    }


def usps_offer(sub, moment):
    tier = sub.get("proof_tier")
    offer = {"lane": "usps", "proof_tier": tier,
             "proof_statement":
             PROOF_TIERS.get(tier, {}).get("proves")}
    recipient = sub.get("recipient") or {}
    country = str(recipient.get("country", "")).strip().upper()
    piece = sub.get("piece") or {}
    if tier not in PROOF_TIERS:
        offer.update({"status": "NON-ALLOW",
                      "performable": False,
                      "failed_predicate": "proof_tier_unknown",
                      "reason": "unknown proof tier %r" % (tier,)})
        return offer
    if country != "US":
        offer.update({
            "status": "NON-ALLOW", "performable": False,
            "failed_predicate": "destination_not_performed",
            "reason": "no performing lane for destination yet "
                      "(the usps lane performs US domestic "
                      "only)"})
        return offer
    if piece.get("type") != "letter":
        offer.update({
            "status": "NON-ALLOW", "performable": False,
            "failed_predicate": "piece_type_not_performed",
            "reason": "Mailed performs letters; no parcel lane "
                      "yet"})
        return offer
    mail_class = USPS_PROOF_TO_CLASS.get(tier)
    if mail_class is None:
        offer.update({
            "status": "NON-ALLOW", "performable": False,
            "failed_predicate": "proof_tier_not_performable",
            "reason": "USPS cannot produce a %s proof; no lane "
                      "performs this tier yet" % tier})
        return offer
    window = action_window.compute_action_window(moment)
    offer.update({
        "status": "ALLOW", "performable": True,
        "mail_class": mail_class,
        "mail_class_label": MAILED_CLASSES[mail_class]["label"],
        "price_cents": MAILED_CLASSES[mail_class]["base_cents"],
        "price_breakdown": _price_breakdown(tier, mail_class),
        "action_window": window,
        "expected_action_date":
            window["next_open_window"]["date"],
    })
    return offer


def courier_offer(sub):
    """The courier lane, declared and not integrated: always
    DECLARED_UNAVAILABLE, contract stated, no price and no
    action window -- no fabricated capability."""
    tier = sub.get("proof_tier")
    return {
        "lane": "courier",
        "status": "DECLARED_UNAVAILABLE",
        "performable": False,
        "proof_tier": tier,
        "proof_statement":
            PROOF_TIERS.get(tier, {}).get("proves"),
        "contract": dict(COURIER_CONTRACT),
        "note": "declared lane, not integrated: no price and "
                "no action window are stated, because none "
                "can be promised",
    }


def compute_offers(sub, moment=None):
    moment = moment or action_window.now_local()
    return [usps_offer(sub, moment), courier_offer(sub)]


# ----------------------------------------------------------------
# DISPATCH-v1 -- rank ALLOW offers by (1) proof tier
# performable, (2) earliest expected action, (3) lowest price.
# ----------------------------------------------------------------
DISPATCH_VERSION = "DISPATCH-v1"


def dispatch_rank(offers):
    allow = [o for o in offers if o.get("status") == "ALLOW"]
    return sorted(allow, key=lambda o: (
        0 if o.get("performable") else 1,
        o.get("expected_action_date", "9999-12-31"),
        o.get("price_cents", 1 << 62)))


def recommended_lane(offers):
    ranked = dispatch_rank(offers)
    return ranked[0]["lane"] if ranked else None


# ----------------------------------------------------------------
# The Mailed lane client (quote -> order, Mailed's own shape)
# ----------------------------------------------------------------

def _http_json(method, url, body=None, timeout=10.0):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(
                resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(
                e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return None, {"error": "lane_unreachable: %s"
                      % type(e).__name__}


def _mailed_address(person):
    """Hub address {line1, line2, city, state, zip} (or a free
    string) -> Mailed's address fields. A string becomes
    line1; Mailed's own completeness predicates judge the
    result, and their verdict passes through truthfully."""
    addr = (person or {}).get("address")
    if isinstance(addr, dict):
        return {"name": (person or {}).get("name", ""),
                "line1": addr.get("line1", ""),
                "line2": addr.get("line2", ""),
                "city": addr.get("city", ""),
                "state": addr.get("state", ""),
                "zip": addr.get("zip", "")}
    return {"name": (person or {}).get("name", ""),
            "line1": addr or "", "line2": "", "city": "",
            "state": "", "zip": ""}


def compose_document(sub):
    """The hub's letter: the submission carries no document
    payload in GEN 01, so the piece Mailed prints is this
    composed manifest letter (one page of text)."""
    sender = sub.get("sender") or {}
    recipient = sub.get("recipient") or {}
    lines = [
        "MailHub delivery -- submission %s" % sub["submission_id"],
        "",
        "From: %s" % (sender.get("name") or ""),
        "To: %s" % (recipient.get("name") or ""),
        "Destination country: %s" % (recipient.get("country")
                                     or ""),
        "Piece: %s, %s oz" % ((sub.get("piece") or {}).get("type"),
                              (sub.get("piece") or {}).get(
                                  "weight_oz")),
        "Proof tier: %s -- %s" % (
            sub.get("proof_tier"),
            PROOF_TIERS.get(sub.get("proof_tier"), {}).get(
                "proves", "")),
        "",
        "Purpose: %s" % (sub.get("purpose") or "(not stated)"),
        "",
        "This letter is the composed document of a MailHub "
        "submission: the hub's GEN 01 submission carries no "
        "document payload, and this manifest is the piece. "
        "Its delivery, evidenced at the proof tier above, is "
        "the destination action the submission pays for.",
    ]
    return "\n".join(lines)


def place_mailed_order(sub, offer):
    """Quote, then order, on Mailed. Returns (ok, block) --
    the block links the hub receipt to the Mailed crossing."""
    doc_text = compose_document(sub)
    doc_b64 = base64.b64encode(
        doc_text.encode("utf-8")).decode("ascii")
    mail_class = offer["mail_class"]
    code, q = _http_json("POST", MAIL_URL + "/quote", {
        "document_b64": doc_b64,
        "document_name": "mailhub-%s.txt" % sub["submission_id"],
        "mail_class": mail_class, "rail": "card"})
    if code != 200 or not q.get("quote_id"):
        return False, {"lane": "usps",
                       "failed_predicate":
                           (q.get("failed_predicates") or
                            ["quote_failed"])[0]
                           if isinstance(
                               q.get("failed_predicates"), list)
                           else "quote_failed",
                       "mailed_response": q}
    code, r = _http_json("POST", MAIL_URL + "/order", {
        "document_b64": doc_b64,
        "document_name": "mailhub-%s.txt" % sub["submission_id"],
        "sender": _mailed_address(sub.get("sender")),
        "recipient": _mailed_address(sub.get("recipient")),
        "mail_class": mail_class, "rail": "card",
        "quote_id": q["quote_id"], "aup_accepted": True,
        "idempotency_key": "mailhub-" + sub["submission_id"]})
    if code == 201 and r.get("disposition") == "ALLOW":
        return True, {
            "lane": "usps",
            "mailed_order_id": r["crossing_id"],
            "mailed_receipt_pair": r.get("receipt_pair"),
            "mailed_price_cents": r.get("price_cents"),
            "action_window": r.get("action_window"),
        }
    return False, {"lane": "usps",
                   "mailed_order_id": r.get("crossing_id"),
                   "failed_predicate": r.get("failed_predicate")
                   or "mailed_order_failed",
                   "mailed_response": r}


# ----------------------------------------------------------------
# Crossings
# ----------------------------------------------------------------

def do_submit(body):
    """Unconditional ingress: the submission is receipted and
    the lane offers computed. Nothing is refused at the door;
    governance answers in the offers, per lane."""
    sub_req = {
        "sender": body.get("sender"),
        "recipient": body.get("recipient"),
        "piece": body.get("piece"),
        "proof_tier": str(body.get("proof_tier", "")).strip()
        or None,
        "purpose": body.get("purpose"),
    }
    offers = compute_offers(sub_req)
    rec_lane = recommended_lane(offers)
    with LOCK:
        seq_hint = len(CHAIN)
        submission_id = "MH-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "req": sub_req, "ts": now_iso(),
                "seq": seq_hint}))[:8].upper())
        sub = dict(sub_req)
        sub.update({
            "submission_id": submission_id,
            "ts": now_iso(),
            "status": "RECEIVED",
            "payment_state": "NONE",
            "offers": offers,
            "recommended_lane": rec_lane,
            "dispatch": None,
            "ledger_accounting": None,
        })
        request_hash = sha256_hex(canonical(sub_req))
        fields = {
            "kind": "submission_pair",
            "crossing_id": submission_id,
            "ts": sub["ts"],
            "disposition": "RECEIVED",
            "request_hash": request_hash,
            "proof_tier": sub_req["proof_tier"],
            "proof_version": PROOF_VERSION,
            "dispatch_version": DISPATCH_VERSION,
            "recommended_lane": rec_lane,
        }
        a, b = append_pair(fields)
        save_submission(sub)
    return 201, {
        "submission_id": submission_id,
        "status": "RECEIVED",
        "proof_tier": sub_req["proof_tier"],
        "proof_statement": PROOF_TIERS.get(
            sub_req["proof_tier"], {}).get("proves"),
        "offers": offers,
        "recommended_lane": rec_lane,
        "dispatch_rule": DISPATCH_VERSION,
        "receipt_pair": {"customer": a, "service": b},
    }


def do_dispatch(body):
    """Dispatch on DISPATCH-v1's recommendation, or on a named
    lane if that lane's offer is ALLOW. Every dispatch --
    ALLOW or NON-ALLOW -- is a receipted pair on this chain.
    An ALLOW dispatch RECORDS the ledger obligation; it does
    NOT settle it (DESTINATION-BOUND PAYMENT)."""
    submission_id = str(body.get("submission_id", ""))
    want_lane = str(body.get("lane", "")).strip() or None
    with LOCK:
        sub = load_submission(submission_id)
        if sub is None:
            return 404, {"error": "unknown submission"}
        if sub["status"] != "RECEIVED":
            return 409, {"error": "submission already dispatched",
                         "status": sub["status"],
                         "dispatch": sub.get("dispatch")}
        offers = {o["lane"]: o for o in sub["offers"]}
        lane = want_lane or sub.get("recommended_lane")
        offer = offers.get(lane) if lane else None
        fields = {
            "kind": "dispatch_pair",
            "crossing_id": submission_id,
            "ts": now_iso(),
            "dispatch_rule": DISPATCH_VERSION,
            "requested_lane": want_lane,
            "lane": lane,
        }
        if offer is None or offer.get("status") != "ALLOW":
            failed = "no_performable_lane" if lane is None else \
                (offer.get("failed_predicate")
                 or "lane_not_allow")
            fields.update({"disposition": "NON-ALLOW",
                           "failed_predicate": failed})
            a, b = append_pair(fields)
            sub["dispatch"] = {
                "disposition": "NON-ALLOW",
                "failed_predicate": failed, "lane": lane,
                "ts": fields["ts"],
                "receipt_pair": {"customer": a, "service": b}}
            save_submission(sub)
            return 422, {"submission_id": submission_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed,
                         "lane": lane,
                         "receipt_pair": {"customer": a,
                                          "service": b}}
        # ALLOW offer on a performing lane. The lane order is
        # placed OUTSIDE the lock (it is a network act); the
        # pair is appended after, recording its outcome.
    ok, link = place_mailed_order(sub, offer)
    with LOCK:
        sub = load_submission(submission_id)
        fields.update({
            "mail_class": offer.get("mail_class"),
            "price_cents": offer.get("price_cents"),
            "proof_tier": sub["proof_tier"],
        })
        if not ok:
            fields.update({
                "disposition": "NON-ALLOW",
                "failed_predicate": link.get("failed_predicate"),
                "mailed_order_id": link.get("mailed_order_id")})
            a, b = append_pair(fields)
            sub["dispatch"] = {
                "disposition": "NON-ALLOW",
                "failed_predicate": link.get("failed_predicate"),
                "lane": lane, "ts": fields["ts"],
                "mailed": link,
                "receipt_pair": {"customer": a, "service": b}}
            save_submission(sub)
            return 422, {"submission_id": submission_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate":
                             link.get("failed_predicate"),
                         "lane": lane, "mailed": link,
                         "receipt_pair": {"customer": a,
                                          "service": b}}
        fields.update({
            "disposition": "ALLOW",
            "mailed_order_id": link["mailed_order_id"]})
        a, b = append_pair(fields)
        sub["status"] = "DISPATCHED"
        sub["payment_state"] = "AWAITING_DESTINATION_ACTION"
        sub["dispatch"] = {
            "disposition": "ALLOW", "lane": lane,
            "ts": fields["ts"],
            "mail_class": offer.get("mail_class"),
            "price_cents": offer.get("price_cents"),
            "mailed": link,
            "receipt_pair": {"customer": a, "service": b}}
        save_submission(sub)
    # DESTINATION-BOUND PAYMENT, first half: the obligation is
    # RECORDED at dispatch. Settlement waits for the delivery
    # transition (do_transition, stage "delivered").
    ledger_block = ledger_client.record_obligation(
        ACCOUNT, submission_id, lane, offer.get("mail_class"),
        sub["proof_tier"], offer.get("price_cents"))
    with LOCK:
        sub = load_submission(submission_id)
        sub["ledger_accounting"] = ledger_block
        save_submission(sub)
    return 201, {"submission_id": submission_id,
                 "disposition": "ALLOW", "lane": lane,
                 "status": sub["status"],
                 "payment_state": sub["payment_state"],
                 "mailed_order_id": link["mailed_order_id"],
                 "action_window": link.get("action_window"),
                 "ledger_accounting": ledger_block,
                 "receipt_pair": {"customer": a, "service": b}}


def do_transition(body):
    """A receipted hop on the delivery chain: inducted, then
    delivered. "delivered" is the DESTINATION ACTION: it is
    the only transition that settles the ledger obligation
    (DESTINATION-BOUND PAYMENT). Hops land in order, like
    Mailed's fulfillment transitions; a failure anywhere
    localizes to the segment after the last good receipt."""
    submission_id = str(body.get("submission_id", ""))
    stage = str(body.get("stage", ""))
    want = {"inducted": "INDUCTED",
            "delivered": "DELIVERED"}.get(stage)
    if want is None:
        return 422, {"error": "stage must be inducted|delivered"}
    with LOCK:
        sub = load_submission(submission_id)
        if sub is None:
            return 404, {"error": "unknown submission"}
        order_seq = ["RECEIVED", "DISPATCHED", "INDUCTED",
                     "DELIVERED"]
        if sub["status"] not in ("DISPATCHED", "INDUCTED"):
            return 409, {"error": "transitions require a "
                                  "dispatched submission",
                         "status": sub["status"]}
        cur = order_seq.index(sub["status"])
        if order_seq.index(want) != cur + 1:
            return 409, {"error": "transitions land in order",
                         "status": sub["status"],
                         "requested": want}
        fields = {
            "kind": "transition",
            "crossing_id": submission_id,
            "ts": now_iso(),
            "transition": stage,
            "proof_tier": sub["proof_tier"],
            "proof_statement": PROOF_TIERS.get(
                sub["proof_tier"], {}).get("proves"),
        }
        if stage == "delivered":
            fields["destination_action"] = True
        a, b = append_pair(fields)
        sub["status"] = want
        save_submission(sub)
    settle_block = None
    if stage == "delivered":
        # DESTINATION-BOUND PAYMENT, second half: only now --
        # the destination action receipted, its service-side
        # hash the settlement reference -- does the obligation
        # settle on the ledger.
        settle_block = ledger_client.record_settled(
            ACCOUNT, submission_id, b["hash"])
        with LOCK:
            sub = load_submission(submission_id)
            la = dict(sub.get("ledger_accounting") or {})
            la["settlement"] = settle_block
            sub["ledger_accounting"] = la
            if settle_block.get("status") == "recorded":
                sub["payment_state"] = "SETTLED"
            save_submission(sub)
    return 200, {"submission_id": submission_id,
                 "status": want,
                 "payment_state": sub["payment_state"],
                 "ledger_settlement": settle_block,
                 "transition_pair": {"customer": a, "service": b}}


def submission_state(submission_id):
    sub = load_submission(submission_id)
    if sub is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == submission_id]
    ok, div = CHAIN.verify()
    view = dict(sub)
    view["transitions"] = [e for e in entries
                           if e.get("kind") == "transition"]
    view["chain_verdict"] = "MATCH" if ok else "MISMATCH"
    view["terminal_anchor"] = CHAIN.head_hash()
    return view


def board():
    subs = []
    if os.path.isdir(SUBMISSIONS_DIR):
        for name in sorted(os.listdir(SUBMISSIONS_DIR)):
            if name.endswith(".json"):
                with open(os.path.join(
                        SUBMISSIONS_DIR, name), "rb") as f:
                    subs.append(json.loads(
                        f.read().decode("utf-8")))
    subs.sort(key=lambda s: s.get("ts", ""))
    return {"service": "mailhub",
            "submissions": [{
                "submission_id": s["submission_id"],
                "ts": s.get("ts"),
                "status": s.get("status"),
                "payment_state": s.get("payment_state"),
                "proof_tier": s.get("proof_tier"),
                "destination_country":
                    (s.get("recipient") or {}).get("country"),
                "recommended_lane": s.get("recommended_lane"),
                "dispatch_lane": (s.get("dispatch") or {}).get(
                    "lane"),
                "dispatch_disposition":
                    (s.get("dispatch") or {}).get("disposition"),
            } for s in subs]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    SECURITY_HEADERS = [
        ("Strict-Transport-Security",
         "max-age=31536000; includeSubDomains"),
        ("Content-Security-Policy",
         "default-src 'self'; script-src 'self'; style-src 'self'; "
         "img-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
         "form-action 'self'"),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Frame-Options", "DENY"),
        ("Permissions-Policy", "camera=(), microphone=(), "
                               "geolocation=()"),
        ("Cache-Control", "no-store"),
    ]

    def _send(self, status, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, indent=1).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in self.SECURITY_HEADERS:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


    API_DOC = {
        "service": "mailhub",
        "description": "The Mailed service: physical mail as a chain "
                       "of receipted transitions. No delivery is fully "
                       "paid until the destination action is reached; "
                       "any failure is detectable up to the last "
                       "receipt. Standing derives from the chain at "
                       "query time.",
        "endpoints": [
            {"method": "POST", "path": "/submit",
             "effect": "submits a piece into the chain; the act names "
                       "the piece, the parties, and the destination "
                       "action its payment binds to"},
            {"method": "POST", "path": "/dispatch",
             "effect": "receipts the dispatch transition of a piece"},
            {"method": "POST", "path": "/transition",
             "effect": "receipts a further transition of a piece, up "
                       "to the destination action that completes it"},
            {"method": "GET", "path": "/board.json",
             "returns": "the board standing: pieces and their states, "
                        "derived at query time"},
            {"method": "GET", "path": "/chain/manifest.json",
             "returns": "the mailhub chain manifest"},
            {"method": "GET", "path": "/replay",
             "returns": "the mailhub chain's verdict at query time"},
        ],
    }

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/api", "/api.json"):
            self._send(200, self.API_DOC)
            return
        if path == "/health":
            self._send(200, {"status": "ok", "service": "mailhub",
                             "entries": len(CHAIN),
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/replay":
            self._send(200, CHAIN.replay())
        elif path == "/chain/manifest.json":
            r = CHAIN.replay()
            self._send(200, {"service": "mailhub",
                             "entries": r["entries"],
                             "crossings": r["crossings"],
                             "pairs": r["complete_pairs"],
                             "terminal_anchor": r["terminal_anchor"]})
        elif path == "/board.json":
            self._send(200, board())
        elif path.startswith("/submissions/"):
            st = submission_state(path[len("/submissions/"):])
            if st is None:
                self._send(404, {"error": "unknown submission"})
            else:
                self._send(200, st)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n) if n else b"{}"
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send(400, {"error": "bad json"})
            return
        routes = {"/submit": do_submit,
                  "/dispatch": do_dispatch,
                  "/transition": do_transition}
        fn = routes.get(path)
        if fn is None:
            self._send(404, {"error": "not found"})
            return
        status, resp = fn(body)
        self._send(status, resp)


class StampedServer(ThreadingHTTPServer):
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
            print("mailhub idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown,
                             daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    idle_secs = int(os.environ.get(
        "MAILHUB_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        server = StampedServer(("127.0.0.1", PORT), Handler,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print("mailhub instantiated by an act on %s"
              % (server.server_address,), flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), Handler)
        server.last_activity = time.time()
        print("mailhub listening on 127.0.0.1:%d" % PORT,
              flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs),
                         daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
