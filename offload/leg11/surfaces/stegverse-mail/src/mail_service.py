#!/usr/bin/env python3
"""StegVerse Mail -- print-and-mail with a receipt pair on every crossing.

Upload a document, choose how it is mailed, see the whole price before
you pay, pay by card, USDC, or USDT -- and every order crossing issues
a matched receipt pair (one half held by the customer, one by the
service) BEFORE any settlement. The disposition resolves first: on
NON-ALLOW nothing is settled, nothing is captured, and the pair is the
proof. Fulfillment transitions (printed / mailed / delivered) are
receipted the same way; the mailed receipt records the induction
facility and the actual USPS postage class purchased.

Routes:
  GET  /                      the order page
  GET  /health                {"status": "ok", "service": "stegverse-mail"}
  GET  /offer                 the pricing / rails offer (offer.json)
  GET  /chain/manifest.json   entries, crossings, pairs, terminal anchor
  GET  /replay                chain replay verdict
  GET  /verify/<crossing_id>  pair state + recompute verdict for a crossing
  POST /quote                 price a document (pages counted server-
                              side); the quote is bound into the order
  POST /order                 the order crossing (issues the pair)
  POST /settle                settlement confirmation for an ALLOW order
  POST /fulfill               fulfillment transition for a settled order
  POST /fulfill/vendor-submit submit a settled order to the print
                              vendor (INTEGRATION__FULFILLMENT__01)
  POST /fulfill/lob-webhook   vendor tracking events, driven through
                              the same /fulfill grammar
  POST /cancel                sender cancellation before induction
  POST /return-confirm        operator record of a return to source
  GET  /terms                 operator, terms, privacy, acceptable use
  GET  /status                human order-status page (uses /verify)
  GET  /proof                 anchor + manifest/replay/export/verifier
  GET  /chain/export.json     every chain entry, for /verify.py
  GET  /verify.py             standalone stdlib chain verifier
  GET  /.well-known/security.txt

Unified-ledger accounting: every ALLOW order records an
itemized obligation (tier price / print-induction cost /
platform amount, at internal resolution) against the Mailed
operations account on the StegCoin ledger (see
ledger_accounting.py), and the order's settlement records
there too. The customer still sees exactly one price; the
ledger moves no money and changes no payment behavior.

Action window: every order response, the stored order record,
and the order view carry the same action_window envelope (see
action_window.py) -- when the submission arrived, the declared
induction cutoff, whether it made today's window, the USPS
business-calendar status, when the carrier next acts if the
window was missed, and, in that case, the courier lane stated
as declared option data. The message is universal: it does
not depend on which door the submission came through.

Stdlib only. Demand-instantiated under systemd socket activation
(LISTEN_FDS), dismissing itself when idle, in the fleet's standing
form. Port via SVMAIL_PORT (default 8805). State under SVMAIL_STATE
(default ./state).
"""

import base64
import hashlib
import html
import json
import os
import re
import socket
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import ChainLog, canonical, entry_hash, sha256_hex

import action_window
import fulfill_vendor
import ledger_accounting

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("SVMAIL_PORT", "8805"))
STATE = os.environ.get("SVMAIL_STATE", os.path.join(HERE, "state"))
ORDERS_DIR = os.path.join(STATE, "orders")
DOCS_DIR = os.path.join(STATE, "documents")
CHAIN_PATH = os.path.join(STATE, "chain.jsonl")
OFFER_PATH = os.path.join(HERE, "offer.json")

os.makedirs(ORDERS_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

with open(OFFER_PATH, "rb") as f:
    OFFER = json.loads(f.read().decode("utf-8"))

CHAIN = ChainLog(CHAIN_PATH)
LOCK = threading.Lock()

QUOTES_DIR = os.path.join(STATE, "quotes")
os.makedirs(QUOTES_DIR, exist_ok=True)
QUOTE_TTL_SECONDS = 600
IDEM_PATH = os.path.join(STATE, "idempotency.json")
DENYLIST_PATH = os.path.join(STATE, "denylist.json")


def load_quote(quote_id):
    if not quote_id or not all(c.isalnum() or c in "-_"
                               for c in quote_id):
        return None
    p = os.path.join(QUOTES_DIR, quote_id + ".json")
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_quote(quote):
    p = os.path.join(QUOTES_DIR, quote["quote_id"] + ".json")
    with open(p, "wb") as f:
        f.write(canonical(quote))


def load_denylist():
    if not os.path.exists(DENYLIST_PATH):
        return []
    with open(DENYLIST_PATH, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def load_idem():
    if not os.path.exists(IDEM_PATH):
        return {}
    with open(IDEM_PATH, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_idem(idx):
    tmp = IDEM_PATH + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(idx))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, IDEM_PATH)


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def count_pages(doc_bytes, filename):
    """Estimate-grade page count. PDFs: count page objects; text: 1."""
    if doc_bytes[:4] == b"%PDF":
        n = len(re.findall(rb"/Type\s*/Page(?![s\w])", doc_bytes))
        return n if n > 0 else 1
    if filename.lower().endswith((".txt", ".md")):
        return 1
    return 1


def addr_complete(a):
    if not isinstance(a, dict):
        return False
    for k in ("name", "line1", "city", "state", "zip"):
        if not str(a.get(k, "")).strip():
            return False
    return True


def price_for(mail_class, pages):
    c = OFFER["classes"][mail_class]
    extra = max(0, pages - c["included_pages"])
    return c["base_cents"] + extra * c["extra_page_cents"]


def order_path(crossing_id):
    return os.path.join(ORDERS_DIR, crossing_id + ".json")


def load_order(crossing_id):
    p = order_path(crossing_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_order(order):
    p = order_path(order["crossing_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(order))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def crossing_state(crossing_id):
    """Recompute a crossing's full state from the chain + order record."""
    order = load_order(crossing_id)
    if order is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == crossing_id]
    order_entries = [e for e in entries if e.get("kind") == "order_pair"]
    sides = {e["side"]: e for e in order_entries}
    transitions = [e for e in entries if e.get("kind") == "transition"]

    # Fulfillment facts (induction facility, postage class) are
    # recorded on the mailed transition entries; an order record
    # may also carry them. Read-side derivation only: what the
    # record holds is what the public pages may show, and a field
    # the record does not hold stays absent -- never defaulted.
    def _fulfillment_field(name):
        value = order.get(name)
        for t in transitions:
            if t.get("transition") == "mailed" and t.get(name):
                value = t[name]
        return value

    # Pair verification: recompute each stored order entry's hash.
    pair_ok = len(order_entries) == 2
    for e in order_entries:
        body = {k: v for k, v in e.items() if k != "hash"}
        if entry_hash(body) != e["hash"]:
            pair_ok = False
    ok, div = CHAIN.verify()
    return {
        "crossing_id": crossing_id,
        "disposition": order["disposition"],
        "failed_predicate": order["failed_predicate"],
        "mail_class": order["mail_class"],
        "pages": order["pages"],
        "document_sha256": order["document_sha256"],
        "price_cents": order["price_cents"],
        "rail": order["rail"],
        "quote_id": order.get("quote_id"),
        "settlement_state": order["settlement_state"],
        "fulfillment_stage": order["fulfillment_stage"],
        "tracking": order.get("tracking"),
        "induction_facility": _fulfillment_field("induction_facility"),
        "postage_class": _fulfillment_field("postage_class"),
        "email_fee_cents": order.get("email_fee_cents", 0),
        "email_notifications": bool(order.get("notify_delivery_id")),
        "ledger_accounting": order.get("ledger_accounting"),
        "vendor_fulfillment": order.get("vendor_fulfillment"),
        "action_window": order.get("action_window"),
        "pair": {
            "customer": sides.get("customer"),
            "service": sides.get("service"),
            "complete": len(order_entries) == 2,
            "hashes_recompute": pair_ok,
        },
        "transitions": transitions,
        "chain_verdict": "MATCH" if ok else "MISMATCH",
        "terminal_anchor": CHAIN.head_hash(),
    }


RM_URL = os.environ.get("RM_URL", "http://127.0.0.1:8811")
RM_TOKEN_PATH = os.environ.get(
    "RM_TOKEN_PATH",
    os.path.expanduser("~/workspace/receipt-mailer/state/token.txt"))
EMAIL_FEE_CENTS = 100


def _valid_email(addr):
    if not addr or len(addr) > 254 or " " in addr:
        return False
    if addr.count("@") != 1:
        return False
    local, dom = addr.split("@")
    return bool(local) and "." in dom and not dom.startswith(".")


def notify_call(path, payload):
    """Best-effort call to the Receipt Mailer. The mailer holds
    the address, bound to the transaction's gate; this service
    never stores it. A mailer failure never blocks the
    transaction -- the notification entry records the state
    honestly (PENDING / UNREACHABLE / FAILED)."""
    import urllib.request
    try:
        with open(RM_TOKEN_PATH) as f:
            tok = f.read().strip()
        req = urllib.request.Request(
            RM_URL + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "X-Notify-Token": tok}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e), "state": "UNREACHABLE"}


def _notify_entry(crossing_id, stage, state, email_sha=None):
    nf = {"kind": "notification", "crossing_id": crossing_id,
          "ts": now_iso(), "stage": stage, "delivery_state": state}
    if email_sha:
        nf["email_sha256"] = email_sha
    CHAIN.append(dict(nf, side="service"))
    CHAIN.append(dict(nf, side="customer"))


def do_quote(body):
    """Price a document before any order exists. The server counts
    the pages; the returned quote is bound into the order crossing,
    so the total a customer accepts is the total the pair records."""
    doc_b64 = body.get("document_b64") or ""
    filename = str(body.get("document_name", "document.pdf"))
    mail_class = str(body.get("mail_class", ""))
    rail = str(body.get("rail", ""))
    doc_bytes = b""
    doc_error = None
    try:
        doc_bytes = base64.b64decode(doc_b64, validate=True) \
            if doc_b64 else b""
    except Exception:
        doc_error = "document_not_decodable"
    pages = count_pages(doc_bytes, filename) \
        if doc_bytes and not doc_error else 0
    checks = [
        ("document_present", bool(doc_bytes) and not doc_error),
        ("document_within_cap",
         len(doc_bytes) <= OFFER["document_cap_bytes"]),
        ("pages_within_cap", 0 < pages <= OFFER["hard_page_cap"]),
        ("mail_class_valid", mail_class in OFFER["classes"]),
        ("rail_valid", rail in OFFER["rails"]),
    ]
    failed = [name for name, ok in checks if not ok]
    if failed:
        return 422, {"error": "document cannot be priced",
                     "failed_predicates": failed}
    price = price_for(mail_class, pages)
    doc_sha = sha256_hex(doc_bytes)
    issued = int(time.time())
    quote_id = "Q-" + sha256_hex(canonical({
        "doc": doc_sha, "pages": pages, "class": mail_class,
        "rail": rail, "price": price, "exp": issued + QUOTE_TTL_SECONDS,
    }))[:16].upper()
    quote = {
        "quote_id": quote_id,
        "document_sha256": doc_sha,
        "pages": pages,
        "mail_class": mail_class,
        "rail": rail,
        "price_cents": price,
        "issued_ts": issued,
        "expires_ts": issued + QUOTE_TTL_SECONDS,
    }
    with LOCK:
        save_quote(quote)
    return 200, {
        "quote_id": quote_id,
        "pages": pages,
        "price_cents": price,
        "mail_class": mail_class,
        "rail": rail,
        "expires_in_seconds": QUOTE_TTL_SECONDS,
        "network_cost": OFFER["rails"][rail].get("network_cost", ""),
        "document_sha256": doc_sha,
    }


def do_order(body):
    """The order crossing. Disposition resolves BEFORE settlement."""
    doc_b64 = body.get("document_b64") or ""
    filename = str(body.get("document_name", "document.pdf"))
    sender = body.get("sender")
    recipient = body.get("recipient")
    mail_class = str(body.get("mail_class", ""))
    rail = str(body.get("rail", ""))
    quote_id = str(body.get("quote_id", ""))
    idem_key = str(body.get("idempotency_key", ""))

    doc_bytes = b""
    doc_error = None
    try:
        doc_bytes = base64.b64decode(doc_b64, validate=True) if doc_b64 else b""
    except Exception:
        doc_error = "document_not_decodable"

    pages = count_pages(doc_bytes, filename) if doc_bytes and not doc_error else 0
    doc_sha = sha256_hex(doc_bytes) if doc_bytes else None
    request_hash = sha256_hex(canonical({
        "doc": doc_sha, "sender": sender, "recipient": recipient,
        "class": mail_class, "rail": rail, "quote": quote_id}))
    quote = load_quote(quote_id) if quote_id else None
    quote_ok = bool(quote) and \
        quote["document_sha256"] == doc_sha and \
        quote["mail_class"] == mail_class and \
        quote["rail"] == rail and \
        quote["pages"] == pages and \
        mail_class in OFFER["classes"] and \
        quote["price_cents"] == price_for(mail_class, pages) and \
        quote["expires_ts"] >= int(time.time())

    # Admissibility conjuncts, evaluated in a fixed order. The first
    # failed predicate names the NON-ALLOW; all failures are recorded.
    checks = [
        ("document_present", bool(doc_bytes) and not doc_error),
        ("document_within_cap",
         len(doc_bytes) <= OFFER["document_cap_bytes"]),
        ("pages_within_cap", 0 < pages <= OFFER["hard_page_cap"]),
        ("sender_complete", addr_complete(sender)),
        ("recipient_complete", addr_complete(recipient)),
        ("acceptable_use_accepted",
         body.get("aup_accepted") is True),
        ("mail_class_valid", mail_class in OFFER["classes"]),
        ("rail_valid", rail in OFFER["rails"]),
        ("quote_bound", quote_ok),
    ]
    failed = [name for name, ok in checks if not ok]
    disposition = "ALLOW" if not failed else "NON-ALLOW"
    failed_predicate = failed[0] if failed else None
    price_cents = price_for(mail_class, pages) if not failed else None
    # The email option: $1.00, ALLOW orders only (a refused order
    # has no way to take money, the fee included). The address
    # itself is forwarded to the Receipt Mailer at placement and
    # never stored here -- only its hash and the delivery id.
    notify_email = str(body.get("notify_email", "") or "").strip()
    email_opt = bool(not failed) and _valid_email(notify_email)
    if email_opt:
        price_cents += EMAIL_FEE_CENTS

    # The universal action-window envelope: computed once, at
    # submission, and carried identically by the response, the
    # stored order record, and the order view -- including on a
    # NON-ALLOW, whose submitter is owed the same message.
    window = action_window.current_action_window()

    with LOCK:
        if idem_key:
            idx = load_idem()
            if idem_key in idx:
                ent = idx[idem_key]
                if ent["request_hash"] == request_hash:
                    replay = dict(ent["response"])
                    replay["idempotent_replay"] = True
                    return 200, replay
                return 409, {
                    "error": "idempotency_key already used for a "
                             "different order",
                    "failed_predicate": "idempotency_conflict"}
        seq_hint = len(CHAIN)
        crossing_id = "SVM-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "doc": doc_sha, "ts": now_iso(), "seq": seq_hint,
                "recipient_zip": (recipient or {}).get("zip"),
            }))[:8].upper())
        order = {
            "crossing_id": crossing_id,
            "ts": now_iso(),
            "document_name": filename,
            "document_sha256": doc_sha,
            "document_bytes": len(doc_bytes),
            "pages": pages,
            "sender": sender,
            "recipient": recipient,
            "mail_class": mail_class,
            "rail": rail,
            "price_cents": price_cents,
            "disposition": disposition,
            "failed_predicate": failed_predicate,
            "failed_predicates": failed,
            "quote_id": quote_id or None,
            "idempotency_key": idem_key or None,
            "settlement_state": "NONE" if failed else "AWAITING_SETTLEMENT",
            "fulfillment_stage": "NONE" if failed else "RECEIVED",
            "email_fee_cents": EMAIL_FEE_CENTS if email_opt else 0,
            "tracking": None,
            "action_window": window,
        }
        order_hash = sha256_hex(canonical(
            {k: v for k, v in order.items()}))
        pair_fields = {
            "kind": "order_pair",
            "crossing_id": crossing_id,
            "ts": order["ts"],
            "disposition": disposition,
            "failed_predicate": failed_predicate,
            "order_hash": order_hash,
            "document_sha256": doc_sha,
            "pages": pages,
            "mail_class": mail_class,
            "price_cents": price_cents,
            "email_fee_cents": EMAIL_FEE_CENTS if email_opt else 0,
            "rail": rail,
        }
        customer = CHAIN.append(dict(pair_fields, side="customer"))
        service = CHAIN.append(dict(pair_fields, side="service"))
        if doc_bytes and not failed:
            with open(os.path.join(DOCS_DIR, crossing_id + ".bin"),
                      "wb") as f:
                f.write(doc_bytes)
        save_order(order)

    # Unified-ledger accounting (one payment system): an ALLOW
    # order is a cost-bearing event -- record its itemized
    # obligation against the Mailed operations account on the
    # StegCoin ledger. Best-effort: the outcome rides the order
    # record either way; the order itself is never altered by
    # an accounting failure.
    ledger_block = None
    if not failed:
        ledger_block = ledger_accounting.record_obligation(
            crossing_id, mail_class, pages,
            OFFER["classes"][mail_class]["included_pages"],
            price_cents - (EMAIL_FEE_CENTS if email_opt else 0))
        with LOCK:
            stored = load_order(crossing_id)
            if stored is not None:
                stored["ledger_accounting"] = ledger_block
                save_order(stored)

    resp = {
        "crossing_id": crossing_id,
        "disposition": disposition,
        "failed_predicate": failed_predicate,
        "price_cents": price_cents,
        "settlement_state": order["settlement_state"],
        "receipt_pair": {"customer": customer, "service": service},
        "ledger_accounting": ledger_block,
        "action_window": window,
    }
    if idem_key:
        idx = load_idem()
        idx[idem_key] = {"request_hash": request_hash,
                         "response": resp}
        save_idem(idx)
    if not failed:
        rail_offer = OFFER["rails"][rail]
        resp["settlement_instructions"] = {
            "rail": rail,
            "label": rail_offer["label"],
            "amount_cents": price_cents,
            "currency": rail_offer["currency"],
            "pay_to": rail_offer.get("pay_to"),
            "network": rail_offer.get("network"),
            "note": rail_offer["settlement"],
        }
    if email_opt:
        # Open the gate-bound hold: the submission notification
        # goes to the submitter's permanent source now; the
        # address rests with the mailer until this transaction
        # completes, and is destroyed at that gate. The order's
        # own segment gains the notification entry -- the segment
        # maintains the notification of every status change.
        si = resp.get("settlement_instructions") or {}
        text = ("Your Mailed order " + crossing_id + " is placed.\n"
                "Total: $" + ("%.2f" % (price_cents / 100.0)) +
                " (including the $1.00 email notification fee)\n"
                "Pay: " + str(si.get("amount_cents", price_cents)) +
                " " + str(si.get("currency", "")) + " to " +
                str(si.get("pay_to", "")) + " (" +
                str(si.get("label", "")) + ")\n"
                "Receipt pair:\ncustomer half " + customer["hash"] +
                "\nservice half " + service["hash"] +
                "\nDocument SHA-256: " + str(doc_sha) +
                "\nVerify in the chain: "
                "https://mailed.stegverse.com/chain/" + crossing_id +
                "\nYou will be emailed at each status change, and "
                "a final notice when the transaction completes. "
                "This address is then destroyed.")
        r = notify_call("/holds", {
            "to": notify_email, "gate_ref": crossing_id,
            "subject": "Your Mailed receipt -- " + crossing_id,
            "body": text})
        did = r.get("delivery_id")
        nstate = r.get("state", "UNREACHABLE")
        with LOCK:
            stored = load_order(crossing_id)
            if stored is not None:
                stored["notify_delivery_id"] = did
                save_order(stored)
            if did:
                _notify_entry(crossing_id, "submission", nstate,
                              sha256_hex(notify_email.encode("utf-8")))
        resp["email_notification"] = {
            "delivery_id": did, "email_fee_cents": EMAIL_FEE_CENTS,
            "submission_state": nstate}
    return (201 if not failed else 422), resp


def do_settle(body):
    crossing_id = str(body.get("crossing_id", ""))
    rail_ref = str(body.get("rail_ref", ""))
    with LOCK:
        order = load_order(crossing_id)
        if order is None:
            return 404, {"error": "unknown crossing"}
        if order["disposition"] != "ALLOW":
            # The provable no-settlement path: a NON-ALLOW order has
            # no settlement surface at all.
            return 409, {
                "error": "no settlement surface on a NON-ALLOW order",
                "disposition": order["disposition"],
                "failed_predicate": order["failed_predicate"],
                "settlement_state": "NONE",
            }
        if order["settlement_state"] == "SETTLED":
            return 409, {"error": "already settled",
                         "settlement_state": "SETTLED"}
        payer = str(body.get("payer_address", "")).strip()
        if order["rail"] in ("usdc", "usdt") and payer and \
                payer in load_denylist():
            return 422, {
                "error": "paying address is on the service's "
                         "sanctions denylist",
                "failed_predicate": "payer_sanctions_screen",
                "settlement_state": order["settlement_state"]}
        if not rail_ref:
            return 422, {"error": "rail_ref required"}
        order["settlement_state"] = "SETTLED"
        order["rail_ref_hash"] = sha256_hex(rail_ref.encode("utf-8"))
        if payer:
            order["payer_address_hash"] = sha256_hex(
                payer.encode("utf-8"))
        fields = {
            "kind": "transition",
            "crossing_id": crossing_id,
            "ts": now_iso(),
            "transition": "settled",
            "rail": order["rail"],
            "rail_ref_hash": order["rail_ref_hash"],
            "price_cents": order["price_cents"],
        }
        a = CHAIN.append(dict(fields, side="service"))
        b = CHAIN.append(dict(fields, side="customer"))
        save_order(order)
    # The edge settlement has happened on Mailed's own rails;
    # record the obligation's settlement on the unified ledger
    # (the ledger entry is the internal fact; no money moves
    # there). Best-effort, outcome recorded on the order.
    ledger_settle = ledger_accounting.record_settled(
        crossing_id, rail_ref)
    with LOCK:
        stored = load_order(crossing_id)
        if stored is not None:
            la = dict(stored.get("ledger_accounting") or {})
            la["settlement"] = ledger_settle
            stored["ledger_accounting"] = la
            save_order(stored)
    notify_block = None
    stored = load_order(crossing_id)
    if stored is not None and stored.get("notify_delivery_id"):
        did = stored["notify_delivery_id"]
        text = ("Your Mailed order " + crossing_id + " is funded.\n"
                "Payment recorded on rail " + stored["rail"] +
                " -- total $" +
                ("%.2f" % (stored["price_cents"] / 100.0)) + ".\n"
                "Verify in the chain: "
                "https://mailed.stegverse.com/chain/" + crossing_id)
        r = notify_call("/holds/%s/notify" % did, {
            "stage": "funded",
            "subject": "Funded -- Mailed order " + crossing_id,
            "body": text})
        nstate = r.get("state", "UNREACHABLE")
        with LOCK:
            _notify_entry(crossing_id, "funded", nstate)
        notify_block = {"delivery_id": did, "stage": "funded",
                        "state": nstate}
    # Vendor fulfillment (INTEGRATION__FULFILLMENT__01): a
    # settled order is submitted to the print-and-mail vendor
    # when the integration is enabled. Best-effort, exactly
    # like the ledger accounting above: the settlement stands
    # whatever the vendor does, and the outcome -- submitted
    # or failed, with the reason -- is recorded on the order.
    vendor_block = None
    if fulfill_vendor.enabled():
        vendor_block = submit_to_vendor(crossing_id)
    return 200, {"crossing_id": crossing_id,
                 "settlement_state": "SETTLED",
                 "ledger_accounting": ledger_settle,
                 "email_notification": notify_block,
                 "vendor_fulfillment": vendor_block,
                 "transition_pair": {"service": a, "customer": b}}


def do_cancel(body):
    """Sender cancellation before induction. The capability is the
    document hash from the customer's own receipt pair: only the
    person holding the pair can cancel. A settled order goes to
    RETURN_PENDING; the return itself is recorded by
    /return-confirm when the funds are back at their source."""
    crossing_id = str(body.get("crossing_id", ""))
    doc_sha = str(body.get("document_sha256", ""))
    with LOCK:
        order = load_order(crossing_id)
        if order is None:
            return 404, {"error": "unknown crossing"}
        if order["disposition"] != "ALLOW":
            return 409, {"error": "only an ALLOW order can be "
                                  "cancelled",
                         "disposition": order["disposition"]}
        if doc_sha != order["document_sha256"]:
            return 403, {"error": "document_sha256 from your receipt "
                                  "pair is the cancellation capability"}
        if order["fulfillment_stage"] != "RECEIVED" or \
                order["settlement_state"] not in (
                    "AWAITING_SETTLEMENT", "SETTLED"):
            return 409, {
                "error": "cancellation is available only before "
                         "induction",
                "fulfillment_stage": order["fulfillment_stage"],
                "settlement_state": order["settlement_state"]}
        was = order["settlement_state"]
        order["settlement_state"] = \
            "RETURN_PENDING" if was == "SETTLED" else "CLOSED"
        order["fulfillment_stage"] = "CANCELLED"
        fields = {
            "kind": "transition",
            "crossing_id": crossing_id,
            "ts": now_iso(),
            "transition": "cancelled",
            "settlement_state": order["settlement_state"],
        }
        a = CHAIN.append(dict(fields, side="service"))
        b = CHAIN.append(dict(fields, side="customer"))
        save_order(order)
    # A cancelled transaction closes without completing: the
    # held address is destroyed at the closing, never kept.
    stored = load_order(crossing_id)
    if stored is not None and stored.get("notify_delivery_id"):
        notify_call("/holds/%s/cancel" % stored["notify_delivery_id"],
                    {})
        with LOCK:
            _notify_entry(crossing_id, "closed", "DESTROYED")
    return 200, {"crossing_id": crossing_id,
                 "settlement_state": order["settlement_state"],
                 "fulfillment_stage": "CANCELLED",
                 "transition_pair": {"service": a, "customer": b}}


def do_return_confirm(body):
    """Operator record that a cancelled order's payment went back
    to its source (the return-to-source rule)."""
    crossing_id = str(body.get("crossing_id", ""))
    rail_ref = str(body.get("rail_ref", ""))
    with LOCK:
        order = load_order(crossing_id)
        if order is None:
            return 404, {"error": "unknown crossing"}
        if order["settlement_state"] != "RETURN_PENDING":
            return 409, {"error": "order is not awaiting a return",
                         "settlement_state": order["settlement_state"]}
        if not rail_ref:
            return 422, {"error": "rail_ref of the return required"}
        order["settlement_state"] = "RETURNED"
        order["return_ref_hash"] = sha256_hex(
            rail_ref.encode("utf-8"))
        fields = {
            "kind": "transition",
            "crossing_id": crossing_id,
            "ts": now_iso(),
            "transition": "returned",
            "rail": order["rail"],
            "rail_ref_hash": order["return_ref_hash"],
            "price_cents": order["price_cents"],
        }
        a = CHAIN.append(dict(fields, side="service"))
        b = CHAIN.append(dict(fields, side="customer"))
        doc = os.path.join(DOCS_DIR, crossing_id + ".bin")
        if os.path.exists(doc):
            os.remove(doc)
        order["document_deleted"] = True
        save_order(order)
    return 200, {"crossing_id": crossing_id,
                 "settlement_state": "RETURNED",
                 "transition_pair": {"service": a, "customer": b}}


def do_fulfill(body):
    crossing_id = str(body.get("crossing_id", ""))
    stage = str(body.get("stage", ""))
    with LOCK:
        order = load_order(crossing_id)
        if order is None:
            return 404, {"error": "unknown crossing"}
        if order["settlement_state"] != "SETTLED":
            return 409, {"error": "fulfillment requires a settled order",
                         "settlement_state": order["settlement_state"]}
        order_seq = ["RECEIVED", "PRINTED", "MAILED", "DELIVERED"]
        want = {"printed": "PRINTED", "mailed": "MAILED",
                "delivered": "DELIVERED"}.get(stage)
        if want is None:
            return 422, {"error": "stage must be printed|mailed|delivered"}
        cur = order_seq.index(order["fulfillment_stage"])
        if order_seq.index(want) != cur + 1:
            return 409, {"error": "transitions land in order",
                         "fulfillment_stage": order["fulfillment_stage"],
                         "requested": want}
        fields = {
            "kind": "transition",
            "crossing_id": crossing_id,
            "ts": now_iso(),
            "transition": stage,
        }
        if stage == "mailed":
            tracking = str(body.get("tracking", "")).strip()
            facility = str(body.get("induction_facility", "")).strip()
            pclass = str(body.get("postage_class", "")).strip()
            if not (tracking and facility and pclass):
                return 422, {
                    "error": "mailed requires tracking, "
                             "induction_facility, postage_class"}
            fields["tracking"] = tracking
            fields["induction_facility"] = facility
            fields["postage_class"] = pclass
            order["tracking"] = tracking
        order["fulfillment_stage"] = want
        a = CHAIN.append(dict(fields, side="service"))
        b = CHAIN.append(dict(fields, side="customer"))
        if stage == "delivered":
            doc = os.path.join(DOCS_DIR, crossing_id + ".bin")
            if os.path.exists(doc):
                os.remove(doc)
            order["document_deleted"] = True
        save_order(order)
    notify_block = None
    if stage == "delivered":
        # The gate: delivery is the transaction's terminal
        # transition. The final notification fires, and the
        # held address is destroyed at this crossing.
        stored = load_order(crossing_id)
        if stored is not None and stored.get("notify_delivery_id"):
            did = stored["notify_delivery_id"]
            text = ("Your Mailed order " + crossing_id +
                    " is delivered.\nTracking: " +
                    str(stored.get("tracking")) +
                    "\nVerify in the chain: "
                    "https://mailed.stegverse.com/chain/" +
                    crossing_id +
                    "\nThis completes the transaction. The email "
                    "address you gave for notifications is now "
                    "destroyed, as recorded in the chain.")
            r = notify_call("/holds/%s/complete" % did, {
                "subject": "Delivered -- Mailed order " + crossing_id,
                "body": text})
            nstate = r.get("state", "UNREACHABLE")
            with LOCK:
                _notify_entry(crossing_id, "complete", nstate)
            notify_block = {"delivery_id": did, "stage": "complete",
                            "state": nstate,
                            "address_destroyed":
                                bool(r.get("address_destroyed"))}
    return 200, {"crossing_id": crossing_id,
                 "fulfillment_stage": want,
                 "email_notification": notify_block,
                 "transition_pair": {"service": a, "customer": b}}


# ----------------------------------------------------------------
# Vendor fulfillment glue (INTEGRATION__FULFILLMENT__01). The
# vendor client lives in fulfill_vendor.py; everything it
# learns is recorded HERE, through the same surfaces a human
# operator's report travels: the order record for submission
# state, and do_fulfill for every stage transition -- so the
# receipt chain records vendor facts exactly as it records a
# human report today, with no second grammar.

def _record_vendor_block(crossing_id, block):
    with LOCK:
        stored = load_order(crossing_id)
        if stored is not None:
            stored["vendor_fulfillment"] = block
            save_order(stored)
    return block


def submit_to_vendor(crossing_id):
    """Submit one settled order to the vendor. Idempotent: an
    order already submitted returns its recorded block. Any
    failure is recorded on the order record and returned --
    the order stays at its current stage, never advanced on
    a failure, and the failure is visible on the order view."""
    order = load_order(crossing_id)
    if order is None:
        return {"vendor": fulfill_vendor.VENDOR,
                "status": "failed",
                "error": "unknown crossing"}
    prior = order.get("vendor_fulfillment") or {}
    if prior.get("status") == "submitted" and prior.get("letter_id"):
        return prior
    if order["settlement_state"] != "SETTLED":
        block = {"vendor": fulfill_vendor.VENDOR,
                 "status": "failed",
                 "error": "vendor submission requires a settled "
                          "order",
                 "settlement_state": order["settlement_state"]}
        return _record_vendor_block(crossing_id, block)
    doc_path = os.path.join(DOCS_DIR, crossing_id + ".bin")
    if not os.path.exists(doc_path):
        block = {"vendor": fulfill_vendor.VENDOR,
                 "status": "failed",
                 "error": "document_missing"}
        return _record_vendor_block(crossing_id, block)
    with open(doc_path, "rb") as f:
        doc_bytes = f.read()
    try:
        block = fulfill_vendor.submit_order(order, doc_bytes)
    except fulfill_vendor.VendorError as e:
        block = {"vendor": fulfill_vendor.VENDOR,
                 "status": "failed", "error": str(e)}
    block["updated_ts"] = now_iso()
    return _record_vendor_block(crossing_id, block)


def do_vendor_submit(body):
    """Operator (re)submission of a settled order -- the retry
    path for a failed submission and the deliberate path for
    an order that settled before the integration was enabled.
    Nothing is ever submitted implicitly for such orders."""
    crossing_id = str(body.get("crossing_id", ""))
    if not fulfill_vendor.enabled():
        return 404, {"error": "vendor fulfillment integration "
                              "is not enabled"}
    if load_order(crossing_id) is None:
        return 404, {"error": "unknown crossing"}
    block = submit_to_vendor(crossing_id)
    return (200 if block.get("status") == "submitted" else 502), {
        "crossing_id": crossing_id, "vendor_fulfillment": block}


def apply_vendor_event(crossing_id, event):
    """Drive one vendor tracking event through the /fulfill
    grammar, in order, one stage at a time. Returns the
    order's fulfillment stage afterwards. An event that
    attests nothing new is a no-op; a mailed step whose
    letter body carries no tracking number cannot land (the
    grammar requires the fact) and the refusal is recorded
    on the order's vendor block instead of being forced."""
    event_type = (event.get("event_type") or {}).get("id", "")
    order = load_order(crossing_id)
    if order is None:
        return None
    plan = fulfill_vendor.stage_plan(order["fulfillment_stage"],
                                     event_type)
    note = None
    for stage in plan:
        body = {"crossing_id": crossing_id,
                "stage": stage.lower()}
        if stage == "MAILED":
            facts = fulfill_vendor.event_facts(order, event)
            if not facts["tracking"]:
                note = ("mailed event carried no tracking "
                        "number; transition not recorded")
                break
            body.update(facts)
        status, resp = do_fulfill(body)
        if status != 200:
            note = "fulfill %s refused: %s" % (
                stage.lower(), resp.get("error"))
            break
        order = load_order(crossing_id)
    with LOCK:
        stored = load_order(crossing_id)
        if stored is not None:
            block = dict(stored.get("vendor_fulfillment") or {})
            block["last_event"] = event_type
            block["last_event_ts"] = now_iso()
            if note:
                block["last_event_note"] = note
            stored["vendor_fulfillment"] = block
            save_order(stored)
    return order["fulfillment_stage"] if order else None


def _order_for_event(event):
    """Resolve a vendor event to a crossing: the metadata
    stamped at submission first, the vendor letter id
    (the event's reference_id) second."""
    letter = event.get("body") or {}
    meta = letter.get("metadata") or {}
    cid = meta.get("crossing_id")
    if cid and load_order(cid) is not None:
        return cid
    ref = event.get("reference_id") or letter.get("id")
    if ref:
        for name in sorted(os.listdir(ORDERS_DIR)):
            if not name.endswith(".json"):
                continue
            o = load_order(name[:-len(".json")])
            if o and (o.get("vendor_fulfillment") or {}).get(
                    "letter_id") == ref:
                return o["crossing_id"]
    return None


def do_lob_webhook(raw, headers):
    """POST /fulfill/lob-webhook. A 2xx is the vendor's
    delivery contract: unmatched or unstageable events are
    acknowledged as such, never retried into existence and
    never allowed to force a transition."""
    if not fulfill_vendor.enabled():
        return 404, {"error": "vendor fulfillment integration "
                              "is not enabled"}
    if not fulfill_vendor.verify_webhook_signature(headers, raw):
        return 401, {"error": "webhook signature verification "
                              "failed"}
    try:
        event = json.loads(raw.decode("utf-8"))
    except Exception:
        return 400, {"error": "bad json"}
    cid = _order_for_event(event)
    if cid is None:
        return 200, {"received": True, "matched": False}
    stage = apply_vendor_event(cid, event)
    return 200, {"received": True, "matched": True,
                 "crossing_id": cid,
                 "fulfillment_stage": stage}


VERIFY_PY = '#!/usr/bin/env python3\n"""Standalone verifier for a Legal Briefs board chain export.\n\nUsage: python3 verify.py <export.json | URL of /chain/export.json>\n\nRecomputes every entry hash and the prev_hash linkage from the\ncanonical form (JSON, sorted keys, compact separators, UTF-8)\nand compares the recomputed terminal anchor with the export\'s.\nStandard library only.\n"""\nimport hashlib\nimport json\nimport sys\nimport urllib.request\n\n\ndef canonical(obj):\n    return json.dumps(obj, sort_keys=True,\n                      separators=(",", ":")).encode("utf-8")\n\n\ndef main():\n    src = sys.argv[1] if len(sys.argv) > 1 else "export.json"\n    if src.startswith("http://") or src.startswith("https://"):\n        # Identify honestly: some edges refuse the default\n        # Python-urllib agent on sight, which would wall off the\n        # public export from the very tool published to check it.\n        req = urllib.request.Request(\n            src, headers={"User-Agent":\n                          "stegverse-chain-verifier/1.0"})\n        raw = urllib.request.urlopen(req).read()\n    else:\n        raw = open(src, "rb").read()\n    doc = json.loads(raw.decode("utf-8"))\n    entries = doc["entries"]\n    prev = "0" * 64\n    for i, e in enumerate(entries):\n        if e.get("seq") != i:\n            print("MISMATCH seq at", i)\n            return 1\n        if e.get("prev_hash") != prev:\n            print("MISMATCH prev_hash at", i)\n            return 1\n        body = {k: v for k, v in e.items() if k != "hash"}\n        h = hashlib.sha256(canonical(body)).hexdigest()\n        if h != e.get("hash"):\n            print("MISMATCH hash at", i)\n            return 1\n        prev = h\n    if prev != doc.get("terminal_anchor"):\n        print("MISMATCH terminal anchor")\n        return 1\n    print("MATCH: %d entries, terminal anchor %s" % (len(entries),\n                                                     prev))\n    return 0\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n'

CSS_TEXT = """
body{font-family:Georgia,serif;max-width:44rem;margin:2rem auto;
padding:0 1rem;color:#1a1a1a;background:#fdfcf9}
h1{font-size:1.6rem} .sub{color:#444}
fieldset{border:1px solid #bbb;border-radius:.5rem;margin:1rem 0}
legend{font-weight:bold;padding:0 .4rem}
label{display:block;margin:.45rem 0 .15rem;font-size:.92rem}
input,select{width:100%;padding:.45rem;font-size:1rem;box-sizing:border-box}
input[type=checkbox]{width:auto}
.row{display:flex;gap:.6rem}.row>div{flex:1}
button{background:#14532d;color:#fff;border:0;border-radius:.5rem;
padding:.7rem 1.2rem;font-size:1.05rem;cursor:pointer}
button:disabled{background:#888;cursor:wait}
.price{font-size:1.25rem;font-weight:bold}
pre{background:#111;color:#d6ffd6;padding:1rem;border-radius:.5rem;
overflow:auto;font-size:.8rem;white-space:pre-wrap}
.note{font-size:.9rem;color:#444}
footer{margin-top:2rem;border-top:1px solid #ccc;padding-top:.6rem}
"""

JS_TEXT = r"""
let OFFER=null, DOCB64=null, DOCNAME="", QUOTE=null, READSEQ=0, IDEM=null;
const $=id=>document.getElementById(id);
const frb=$('findreceipt');
if(frb)frb.addEventListener('click',()=>{location.href='/chain';});
window.addEventListener('pageshow',()=>{
 const o=$('out');
 if(!o||!o.textContent){
  const cl=$('chainlink');if(cl)cl.style.display='none';
  const cb=$('copybtn');if(cb)cb.style.display='none';
  const rt=$('returning');if(rt)rt.style.display='block';}});
fetch('/offer').then(r=>r.json()).then(o=>{OFFER=o;const sel=$('cls');
 Object.keys(o.classes).forEach(k=>{const c=o.classes[k];
  const op=document.createElement('option');op.value=k;
  op.textContent=c.label+' -- from $'+(c.base_cents/100).toFixed(2);
  sel.appendChild(op);});
 showRailNote();}).catch(()=>{$('price').textContent=
 'The price list could not be loaded. Reload the page to try again.';});
function showRailNote(){if(!OFFER)return;
 const r=OFFER.rails[$('rail').value];
 $('railnote').textContent=r.network_cost||'';}
$('rail').addEventListener('change',()=>{showRailNote();requestQuote();});
$('cls').addEventListener('change',requestQuote);
$('doc').addEventListener('change',e=>{
 const file=e.target.files[0];if(!file)return;
 const seq=++READSEQ;DOCB64=null;DOCNAME=file.name;QUOTE=null;IDEM=null;
 $('submit').disabled=true;$('price').textContent='Reading your file...';
 if(file.size>7500000){$('price').textContent=
  'That file is over the 7.5 MB limit.';return;}
 const rd=new FileReader();
 rd.onload=()=>{if(seq!==READSEQ)return;
  DOCB64=rd.result.split(',')[1];requestQuote();};
 rd.readAsDataURL(file);});
async function requestQuote(){
 if(!DOCB64||!OFFER)return;QUOTE=null;$('submit').disabled=true;
 $('price').textContent='Counting pages and pricing...';
 try{
  const r=await fetch('/quote',{method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify({document_b64:DOCB64,document_name:DOCNAME,
    mail_class:$('cls').value,rail:$('rail').value})});
  const j=await r.json();
  if(!r.ok){$('price').textContent='This document cannot be mailed: '+
   (j.failed_predicates||[j.error]).join(', ');return;}
  QUOTE=j;
  $('price').textContent='$'+(j.price_cents/100).toFixed(2)+' for '+
   j.pages+' page'+(j.pages==1?'':'s')+', postage included';
  $('submit').disabled=false;
 }catch(err){$('price').textContent=
  'Pricing failed -- check your connection, then reselect the file.';}
}
function addr(p){return {name:$(p+'_name').value,
 line1:$(p+'_line1').value,line2:$(p+'_line2').value||'',
 city:$(p+'_city').value,state:$(p+'_state').value,
 zip:$(p+'_zip').value};}
async function idemKey(){
 const material=JSON.stringify({d:DOCB64,s:addr('s'),r:addr('r'),
  c:$('cls').value,rail:$('rail').value,q:QUOTE.quote_id});
 const h=await crypto.subtle.digest('SHA-256',
  new TextEncoder().encode(material));
 return 'idem-'+[...new Uint8Array(h)].map(
  b=>b.toString(16).padStart(2,'0')).join('');}
$('f').addEventListener('submit',async e=>{
 e.preventDefault();
 if(!QUOTE){requestQuote();return;}
 if(!$('aup').checked){$('out').style.display='block';
  $('out').textContent='Please accept the terms and acceptable-use '+
   'rules first -- they are what make a refusal receipt meaningful.';
  return;}
 const btn=$('submit');btn.disabled=true;
 const out=$('out');out.style.display='block';
 out.textContent='Placing your order...';
 if(!IDEM)IDEM=await idemKey();
 const body={document_b64:DOCB64,document_name:DOCNAME,
  sender:addr('s'),recipient:addr('r'),
  mail_class:$('cls').value,rail:$('rail').value,
  quote_id:QUOTE.quote_id,aup_accepted:true,idempotency_key:IDEM};
 const ne=$('notify_email');
 if(ne&&ne.value.trim())body.notify_email=ne.value.trim();
 try{
  const r=await fetch('/order',{method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify(body)});
  const j=await r.json();
  if(j.disposition==='ALLOW'){
   const si=j.settlement_instructions||{};
   const cust=j.receipt_pair.customer, svc=j.receipt_pair.service;
   const payLine='$'+(si.amount_cents/100).toFixed(2)+' '+si.currency+
    (si.pay_to?(' to '+si.pay_to+' ('+si.label+')'):
     ' via '+si.label);
   out.textContent='Order placed. Your order number is '+
    j.crossing_id+'.\nTotal: $'+(j.price_cents/100).toFixed(2)+
    ' -- pay '+payLine+'.\n'+
    'Keep your order number: you can check this order at any time '+
    'on the Order status page.\nYour receipt pair:\n'+
    'customer half '+cust.hash+'\nservice half '+svc.hash+
    (j.email_notification?('\nEmail notifications: on (+$1.00) '+
     '-- submission '+j.email_notification.submission_state+
     '; a final notice at completion, then your address is '+
     'destroyed.'):'');
   const ds=$('docstate');
   if(ds&&cust.document_sha256){
    ds.textContent='Uploaded \u2713 -- '+DOCNAME+' -- SHA-256 '+
     cust.document_sha256+' -- this hash is sealed in your receipt '+
     'pair: it proves these are the exact bytes that will be mailed.';
   }
   const cl=$('chainlink'), cla=$('chainlinka');
   if(cl&&cla){cla.href='/chain/'+j.crossing_id;
    cl.style.display='block';}
   const rt=$('returning');if(rt)rt.style.display='none';
   const cb=$('copybtn');
   if(cb){cb.style.display='inline-block';
    cb.onclick=async ()=>{
     const text='Mailed order '+j.crossing_id+'\n'+
      'Total: $'+(j.price_cents/100).toFixed(2)+' -- pay '+payLine+'\n'+
      'Receipt pair:\ncustomer half '+cust.hash+'\n'+
      'service half '+svc.hash+'\n'+
      'Document SHA-256: '+(cust.document_sha256||'')+'\n'+
      'Verify in the chain: '+location.origin+'/chain/'+j.crossing_id;
     try{await navigator.clipboard.writeText(text);}
     catch(e){const ta=document.createElement('textarea');
      ta.value=text;document.body.appendChild(ta);ta.select();
      document.execCommand('copy');ta.remove();}
     cb.textContent='Copied \u2713';setTimeout(()=>{
      cb.textContent='Copy receipt pair';},2000);};
   }
  }else{
   out.textContent='The order was refused before any payment: '+
    (j.failed_predicate||'see below')+'. Nothing was charged, '+
    'and the refusal itself is receipted.\n'+
    JSON.stringify(j,null,1);
   btn.disabled=false;
  }
 }catch(err){out.textContent='The order request did not complete '+
  '-- nothing was charged. Press the button to retry: the same '+
  'order cannot be created twice.';btn.disabled=false;}
});
"""

STATUS_JS = r"""
const $=id=>document.getElementById(id);
$('go').addEventListener('click',async ()=>{
 const cid=$('cid').value.trim();const out=$('out');
 if(!cid){out.textContent='Enter an order number first.';return;}
 out.textContent='Looking up '+cid+'...';
 try{
  const r=await fetch('/verify/'+encodeURIComponent(cid));
  const j=await r.json();
  if(!r.ok){out.textContent='No order with that number was found.';return;}
  const lines=['Order '+j.crossing_id,
   'Result of the order check: '+j.disposition+
    (j.failed_predicate?(' ('+j.failed_predicate+')'):''),
   'Mail class: '+j.mail_class+' -- '+j.pages+' page(s) -- $'+
    (j.price_cents/100).toFixed(2)+' -- rail: '+j.rail,
   'Payment: '+j.settlement_state,
   'Fulfillment: '+j.fulfillment_stage+
    (j.tracking?(' -- tracking '+j.tracking):'')+
    (j.induction_facility?(' -- inducted at '+j.induction_facility):'')+
    (j.postage_class?(' -- '+j.postage_class):''),
   'Document SHA-256: '+(j.document_sha256||''),
   'Receipt pair -- customer half: '+
    (j.pair&&j.pair.customer?j.pair.customer.hash:''),
   'Receipt pair -- service half: '+
    (j.pair&&j.pair.service?j.pair.service.hash:''),
   'Receipt pair complete: '+(j.pair.complete?'yes':'no')+
    ' -- hashes recompute: '+(j.pair.hashes_recompute?'MATCH':'FAIL'),
   'Chain verdict: '+j.chain_verdict];
  out.textContent=lines.join('\n');
  const cl=$('chainlink'),cla=$('chainlinka');
  if(cl&&cla){cla.href='/chain/'+j.crossing_id;
   cl.style.display='block';}
  const cb=$('copybtn');
  if(cb){cb.style.display='inline-block';
   cb.onclick=async ()=>{
    const text='Mailed order '+j.crossing_id+'\n'+
     'Receipt pair:\ncustomer half '+
     (j.pair&&j.pair.customer?j.pair.customer.hash:'')+'\n'+
     'service half '+
     (j.pair&&j.pair.service?j.pair.service.hash:'')+'\n'+
     'Document SHA-256: '+(j.document_sha256||'')+'\n'+
     'Verify in the chain: '+location.origin+'/chain/'+j.crossing_id;
    try{await navigator.clipboard.writeText(text);}
    catch(e){const ta=document.createElement('textarea');
     ta.value=text;document.body.appendChild(ta);ta.select();
     document.execCommand('copy');ta.remove();}
    cb.textContent='Copied \u2713';setTimeout(()=>{
     cb.textContent='Copy receipt pair';},2000);};}
 }catch(err){out.textContent='The lookup failed -- try again.';}
});
const rgo=$('rgo');
if(rgo)rgo.addEventListener('click',()=>{
 const h=$('rhash').value.trim();
 if(!h){$('out').textContent='Paste a receipt hash first.';return;}
 location.href='/receipt/'+encodeURIComponent(h);});
"""

SECURITY_TXT = (
    "Contact: mailto:rigel@stegverse.org\n"
    "Expires: 2027-11-24T00:00:00.000Z\n"
    "Preferred-Languages: en\n")


def mail_page():
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- print &amp; mail, receipted on both sides</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Mailed</h1>
<p class="sub">Upload a document. We print it and mail it to any U.S.
address. You see the full price -- counted from your actual
document -- before you pay, and every order comes with a
<strong>matched pair of receipts</strong>, one half yours, one half
ours, issued <em>before</em> any money moves. If an order is
refused, nothing is charged, and the receipt pair says exactly
why.</p>

<form id="f">
<fieldset><legend>Document</legend>
<label for="doc">File (PDF or text, up to 7.5 MB, 100 pages)</label>
<input type="file" id="doc" accept=".pdf,.txt,.md" required>
<p class="note" id="docstate" role="status"></p>
</fieldset>
<fieldset><legend>From (your address)</legend>
<label for="s_name">Full name</label><input id="s_name" required>
<div class="row"><div><label for="s_line1">Address line 1</label>
<input id="s_line1" required></div>
<div><label for="s_line2">Address line 2 (optional)</label>
<input id="s_line2"></div></div>
<div class="row"><div><label for="s_city">City</label>
<input id="s_city" required></div>
<div><label for="s_state">State</label><input id="s_state" required></div>
<div><label for="s_zip">ZIP</label><input id="s_zip" required></div></div>
</fieldset>
<fieldset><legend>To (the recipient)</legend>
<label for="r_name">Full name</label><input id="r_name" required>
<div class="row"><div><label for="r_line1">Address line 1</label>
<input id="r_line1" required></div>
<div><label for="r_line2">Address line 2 (optional)</label>
<input id="r_line2"></div></div>
<div class="row"><div><label for="r_city">City</label>
<input id="r_city" required></div>
<div><label for="r_state">State</label><input id="r_state" required></div>
<div><label for="r_zip">ZIP</label><input id="r_zip" required></div></div>
</fieldset>
<fieldset><legend>How it is mailed &amp; how you pay</legend>
<label for="cls">Mail class</label><select id="cls"></select>
<label for="rail">Payment rail</label><select id="rail">
<option value="card">Card (Stripe)</option>
<option value="usdc">USDC on Base</option>
<option value="usdt">USDT on Tron</option></select>
<p class="note" id="railnote"></p>
<p>Price: <span class="price" id="price" aria-live="polite">choose
your document to see the full price</span></p>
<label>Email for receipts (optional, +$1.00)<br>
<input type="email" id="notify_email" size="40" autocomplete="email"></label>
<p class="note">With an email, your submission and funded receipts
are emailed to you at each status change, with a final notice when
the transaction completes -- then the address is destroyed. It is
held only for this transaction, bound to it; every delivery is
receipted in this order's chain segment. Without an email, this
page displays your receipt and you carry it yourself to check
status later.</p>
<label><input type="checkbox" id="aup"> I accept the
<a href="/terms">terms and acceptable-use rules</a> -- no
threatening, harassing, fraudulent or deceptive mail, and nothing
that imitates a government, court, bank or official notice.</label>
<button type="submit" id="submit" disabled>Place the order</button>
</fieldset>
</form>
<p class="note">How an order works: your document is checked first
and the receipt pair is issued; only then do payment instructions
appear. A refused order has no way to take your money -- the pair
names the exact reason. Your document is used only to print and
mail your order; it is deleted when the order finishes, and its
SHA-256 stays in the receipt pair as evidence of what was mailed.
You can cancel any time before your order is printed and inducted:
see the <a href="/terms">terms</a>.</p>
<p class="note"><a href="/status">Order status</a> --
<a href="/proof">Proof and verification</a> --
<a href="/chain">Receipt chain</a> --
<a href="/terms">Terms, privacy &amp; acceptable use</a></p>
<p id="returning"><button type="button" id="findreceipt">Returning? Find your receipt</button></p>
<pre id="out" style="display:none" aria-live="polite"></pre>
<p id="chainlink" style="display:none"><a id="chainlinka" href="#">Verify this order in the receipt chain</a></p>
<p><button id="copybtn" type="button" style="display:none">Copy receipt pair</button></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
<script src="/assets/mail.js"></script>
</body></html>
"""


def terms_page():
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- terms, privacy &amp; acceptable use</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Terms, privacy &amp; acceptable use</h1>
<p><strong>Operator.</strong> Mailed is operated by StegVerse LLC,
a Texas limited liability company, United States. Contact:
rigel@stegverse.org. Mailed prints documents and mails them to
U.S. addresses. It is a print-and-mail service, not a postal
carrier and not a law firm.</p>

<h2>Prices and payment</h2>
<p>Prices are the classes and per-page rates in the machine offer
at /offer (filed as PRICE SCHEDULE 01, Addendum 02). The price you
accept is the price in your quote: the server counts your actual
document's pages, and the quote is bound into your order -- the
total in the receipt pair is the total you accepted. Payment is
taken only after your order passes its checks; a refused order is
never charged.</p>
<p><strong>Network fees are yours, and the quote says so before
you commit.</strong> If you pay in USDC on Base, your wallet pays
the Base network fee -- under one cent in ordinary conditions. If
you pay in USDT on Tron, your wallet pays the Tron network fee:
with no staked or rented energy, a USDT transfer burns about
6.4 TRX (about $2.00) to a wallet that already holds USDT, and
about 13 TRX (about $4.05) to a wallet that never has (Tron chain
parameters, November 2026); with staked or rented energy there is
no burn. Mailed's price never includes a network fee. For small
orders, card or USDC avoids the Tron burn entirely, and the order
page shows each rail's cost before you choose. Card payments carry
no network fee.</p>
<p><strong>Unsolicited transfers.</strong> The payment addresses
in the offer are published so machines can find them. A transfer
sent to one of those addresses outside an order is not an order,
creates no obligation, and is not refunded automatically --
contact the operator with the transaction reference.</p>

<h2>Acceptable use</h2>
<p>You may not use Mailed to send threatening, harassing,
fraudulent or deceptive mail, and you may not send documents that
imitate a government, court, bank, tax or other official notice.
Accepting these rules is part of placing an order, and the
acceptance is recorded in the order's receipt pair. The sender of
every order is identified through their payment. For orders paid
in USDC or USDT, the paying address is also screened at payment
time against the service's sanctions denylist; a listed address
cannot settle an order. Card payments are screened by Stripe.
Reported abuse is answered with refusal of further orders.</p>

<h2>Your document and your addresses</h2>
<p>Your document is used only to print and mail your order --
never sold, never used for advertising, never used to train AI.
The file is deleted when your order reaches its final state
(delivered, or returned after a cancellation). Its SHA-256 stays
in the receipt pair as evidence of what was mailed; note that a
hash can confirm a guessed document, so treat the pair as you
would a receipt that names what you sent.</p>
<p>Your name and address and the recipient's are kept in the
order record for as long as the service keeps its business
records: they are what fulfillment works from, and the receipt
chain they belong to is the evidence both sides hold. Payment
references are stored as hashes, not raw identifiers. Nothing in
the order record is sold or shared except with the print and
postal providers an order needs to be fulfilled.</p>

<h2>Fulfillment, cancellation, refunds</h2>
<p>Orders are routed electronically to a print and induction
point local or regional to the recipient's ZIP. The mailed
receipt records the induction facility and the actual USPS
postage class purchased. <strong>Mailed is in early
operation:</strong> induction capacity is being brought online
route by route, so an order may rest in the RECEIVED state after
payment until its route is served. Until your order has been
printed and inducted, you may cancel it: contact the operator
with your order number and the document hash from your receipt
pair (that hash is the cancellation capability -- only the person
holding the pair can cancel), and your payment is returned in
full to the account or address it came from. After
induction, postage and printing are spent and cannot be refunded;
the tracking record is your evidence. Delivery itself is by the
U.S. Postal Service and is not guaranteed by Mailed.</p>
<p><a href="/">Back to the order page</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
</body></html>
"""


def status_page():
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- order status</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Order status</h1>
<p class="sub">Enter the order number from your receipt pair. You
will see the order's result, its payment and fulfillment state,
and whether its receipt pair still recomputes exactly.</p>
<label for="cid">Order number</label>
<input id="cid" placeholder="SVM-000001-XXXXXXXX">
<button id="go" type="button">Look it up</button>
<pre id="out" aria-live="polite"></pre>
<p id="chainlink" style="display:none"><a id="chainlinka" href="#">Verify this order in the receipt chain</a></p>
<p><button id="copybtn" type="button" style="display:none">Copy receipt pair</button></p>
<h2>Find an order by its receipt</h2>
<p class="sub">Paste either half of a receipt pair -- the full
64-character hash -- and go straight to that order's place in
the chain.</p>
<label for="rhash">Receipt hash</label>
<input id="rhash" placeholder="full receipt hash (64 hex characters)">
<button id="rgo" type="button">Find by receipt</button>
<p class="note"><a href="/">Order page</a> --
<a href="/proof">Proof and verification</a> --
<a href="/chain">Receipt chain</a> --
<a href="/terms">Terms</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
<script src="/assets/status.js"></script>
</body></html>
"""


def proof_page():
    r = CHAIN.replay()
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- proof</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Proof</h1>
<p>Every order on this board issues a matched pair of receipts --
one half for the customer, one for the service -- linked into a
chain anyone can recompute. The chain's current terminal anchor
is:</p>
<p><code>%s</code></p>
<p>Entries: %d -- complete pairs: %d -- replay verdict: %s</p>
<ul>
<li><a href="/chain">Receipt chain</a> -- every entry in the
chain, each order linked to its segment; any receipt hash can be
looked up from the <a href="/status">order status page</a></li>
<li><a href="/chain/manifest.json">Chain manifest</a> -- counts
and the terminal anchor</li>
<li><a href="/replay">Replay</a> -- the service recomputes its own
chain and reports the verdict</li>
<li><a href="/chain/export.json">Full chain export</a> -- every
entry, for independent verification</li>
<li><a href="/verify.py">Standalone verifier</a> -- a small
Python program (standard library only). Run
<code>python3 verify.py /chain/export.json</code> -- or against
the full URL -- and it recomputes every hash and link and prints
MATCH or the first divergence.</li>
</ul>
<p class="note">The anchor above is the live head of the chain at
the moment this page was served; the export and the verifier let
you check it without trusting this page.</p>
<p><a href="/">Back to the order page</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
</body></html>
""" % (r["terminal_anchor"], r["entries"], r["complete_pairs"],
       r.get("verdict", ""))


def _esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _entry_label(e):
    if e.get("kind") == "transition":
        return "transition / " + str(e.get("transition"))
    return str(e.get("kind"))


def chain_page():
    """The complete receipt chain, readable at query time: every
    entry in order, each crossing linked to its segment, each
    receipt hash linked to its lookup. The replay verdict and the
    terminal anchor are recomputed as the page is served."""
    r = CHAIN.replay()
    rows = []
    for e in CHAIN.entries():
        cid = e.get("crossing_id") or ""
        rows.append(
            '<tr id="seq-%d"><td>%d</td><td>%s</td><td>%s</td>'
            '<td><a href="/chain/%s">%s</a></td><td>%s</td>'
            '<td><a href="/receipt/%s"><code>%s...</code></a></td>'
            "</tr>" % (
                e["seq"], e["seq"], _esc(e.get("ts")),
                _esc(_entry_label(e)), _esc(cid), _esc(cid),
                _esc(e.get("side")),
                _esc(e["hash"]), _esc(e["hash"][:16])))
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- receipt chain</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Receipt chain</h1>
<p class="sub">Every order and every transition on this service,
in the order they were appended. Each entry's hash covers the
entry and the hash before it, so any change anywhere rewrites
every hash after it -- and the replay below recomputes the whole
chain as this page is served.</p>
<p>Entries: %d -- complete pairs: %d -- replay verdict:
<strong>%s</strong><br>Terminal anchor: <code>%s</code></p>
<form action="/receipt" method="get">
<label for="h">Find by receipt hash</label>
<input id="h" name="h" size="68"
 placeholder="full receipt hash (64 hex characters)">
<button type="submit">Find</button>
</form>
<table>
<tr><th>seq</th><th>time</th><th>entry</th><th>order</th>
<th>side</th><th>receipt hash</th></tr>
%s
</table>
<p class="note"><a href="/proof">Proof and verification</a> --
<a href="/chain/export.json">Full chain export (JSON)</a> --
<a href="/status">Order status</a> -- <a href="/">Order page</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
</body></html>
""" % (r["entries"], r["complete_pairs"], r.get("verdict", ""),
       _esc(r["terminal_anchor"]), "\n".join(rows))


def segment_page(crossing_id):
    """One order's segment of the chain: where its entries sit in
    the complete chain, and where the transaction stands in its
    milestones. Milestones derive from the order's own receipted
    transitions -- a milestone with no transition is shown as
    standing open, never as done."""
    st = crossing_state(crossing_id)
    if st is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == crossing_id]
    all_entries = CHAIN.entries()
    total = len(all_entries)
    seqs = [e["seq"] for e in entries]
    trans = {}
    for t in st["transitions"]:
        trans.setdefault(t.get("transition"), t)
    pair_c = (st["pair"].get("customer") or {})
    steps = []

    def step(label, when, done):
        steps.append((label, when, done))

    step("Order placed -- receipt pair issued",
         pair_c.get("ts") or "", True)
    if "settled" in trans:
        step("Payment settled", trans["settled"].get("ts"), True)
    elif st["settlement_state"] == "AWAITING_SETTLEMENT":
        step("Payment settled", "awaiting payment", False)
    elif st["settlement_state"] in ("RETURN_PENDING", "RETURNED"):
        step("Payment settled", st["settlement_state"], True)
    else:
        step("Payment settled", st["settlement_state"], False)
    for name, label in (("printed", "Printed"),
                        ("mailed", "Mailed -- inducted at USPS"),
                        ("delivered", "Delivered")):
        if name in trans:
            extra = ""
            if name == "mailed":
                bits = []
                if trans[name].get("tracking"):
                    bits.append(
                        "tracking " + str(trans[name]["tracking"]))
                if trans[name].get("induction_facility"):
                    bits.append("inducted at " + str(
                        trans[name]["induction_facility"]))
                if trans[name].get("postage_class"):
                    bits.append(str(trans[name]["postage_class"]))
                if bits:
                    extra = " -- " + " -- ".join(bits)
            step(label, str(trans[name].get("ts")) + extra, True)
        else:
            step(label, "standing open", False)
    if "cancelled" in trans:
        step("Cancelled", trans["cancelled"].get("ts"), True)
    if "returned" in trans:
        step("Payment returned to source",
             trans["returned"].get("ts"), True)
    steps_html = "\n".join(
        "<li>%s -- %s</li>" % (
            _esc(label),
            ("done, " + _esc(when)) if done else _esc(when))
        for label, when, done in steps)
    rows = []
    for e in entries:
        rows.append(
            '<tr id="seq-%d"><td>%d</td><td>%s</td><td>%s</td>'
            "<td>%s</td><td><code>%s</code></td>"
            "<td><code>%s</code></td></tr>" % (
                e["seq"], e["seq"], _esc(e.get("ts")),
                _esc(_entry_label(e)), _esc(e.get("side")),
                _esc(e.get("prev_hash")), _esc(e["hash"])))
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- chain segment %s</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>Order %s -- its place in the chain</h1>
<p>Result: %s -- %s -- %d page(s) -- $%.2f -- rail %s<br>
Payment: %s -- Fulfillment: %s%s%s%s<br>
Document SHA-256: <code>%s</code> (sealed in the receipt pair
below; it proves the exact bytes accepted for mailing)</p>
<h2>Milestones</h2>
<ol>
%s
</ol>
<h2>Segment</h2>
<p>Entries %s of %d in the complete chain. Each entry's hash
covers the entry and the hash before it; the segment joins the
chain on both sides, so it cannot be lifted out or reordered
without breaking the links around it.</p>
<table>
<tr><th>seq</th><th>time</th><th>entry</th><th>side</th>
<th>previous hash</th><th>receipt hash</th></tr>
%s
</table>
<p>Receipt pair complete: %s -- hashes recompute: %s<br>
Whole-chain verdict at this reading: %s -- terminal anchor:
<code>%s</code></p>
<p class="note"><a href="/chain">The complete receipt chain</a> --
<a href="/status">Order status</a> --
<a href="/verify/%s">This segment as JSON</a> --
<a href="/proof">Proof and verification</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
</body></html>
""" % (
        _esc(crossing_id), _esc(crossing_id), _esc(st["disposition"]),
        _esc(st["mail_class"]), st["pages"], st["price_cents"] / 100.0,
        _esc(st["rail"]), _esc(st["settlement_state"]),
        _esc(st["fulfillment_stage"]),
        (" -- tracking " + _esc(st["tracking"])) if st.get("tracking")
        else "",
        (" -- inducted at " + _esc(st["induction_facility"]))
        if st.get("induction_facility") else "",
        (" -- " + _esc(st["postage_class"]))
        if st.get("postage_class") else "",
        _esc(st["document_sha256"]), steps_html,
        ("%d-%d" % (min(seqs), max(seqs))) if seqs else "none",
        total, "\n".join(rows),
        "yes" if st["pair"]["complete"] else "no",
        "MATCH" if st["pair"]["hashes_recompute"] else "FAIL",
        _esc(st["chain_verdict"]), _esc(st["terminal_anchor"]),
        _esc(crossing_id))


def receipt_response(h):
    """Resolve one receipt hash to its place in the chain. Returns
    ('redirect', url) or ('page', status, html). A hash that is not
    in the chain gets a verdict page: it is not a receipt this
    chain issued."""
    h = (h or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", h):
        return ("page", 400, _receipt_msg(
            "That is not a receipt hash",
            "A receipt hash is the full 64-character hash of one "
            "half of a receipt pair. Paste the complete hash."))
    for e in CHAIN.entries():
        if e.get("hash") == h:
            return ("redirect", "/chain/%s#seq-%d" % (
                e.get("crossing_id"), e["seq"]))
    return ("page", 404, _receipt_msg(
        "That receipt is not in this chain",
        "The chain was searched end to end at this reading "
        "(verdict %s, terminal anchor %s) and holds no entry with "
        "that hash. A receipt this service issued is always in "
        "its chain." % (CHAIN.replay().get("verdict", ""),
                        CHAIN.head_hash())))


def _receipt_msg(title, body):
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mailed -- receipt lookup</title>
<link rel="stylesheet" href="/assets/mail.css"></head><body>
<main>
<h1>%s</h1>
<p>%s</p>
<p class="note"><a href="/chain">The complete receipt chain</a> --
<a href="/status">Order status</a> -- <a href="/">Order page</a></p>
</main>
<footer class="note">Mailed is a service of StegVerse LLC, Texas,
USA. Contact: rigel@stegverse.org</footer>
</body></html>
""" % (_esc(title), _esc(body))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    # The eight-lane review (2026-11-24): this form collects
    # names, street addresses and documents, and shipped with no
    # transport discipline at all. The header set now rides every
    # response; the strict CSP (scripts and styles only from this
    # service's own assets) also removes third-party script
    # execution from the order page.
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

    def _https_redirect(self):
        if self.headers.get("X-Forwarded-Proto") == "http":
            host = self.headers.get("Host", "mailed.stegverse.com")
            code = 301 if self.command == "GET" else 308
            self.send_response(code)
            self.send_header("Location",
                             "https://" + host + self.path)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True
        return False

    def do_GET(self):
        if self._https_redirect():
            return
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, mail_page(), "text/html; charset=utf-8")
        elif path == "/assets/mail.css":
            self._send(200, CSS_TEXT, "text/css; charset=utf-8")
        elif path == "/assets/mail.js":
            self._send(200, JS_TEXT,
                       "text/javascript; charset=utf-8")
        elif path == "/assets/status.js":
            self._send(200, STATUS_JS,
                       "text/javascript; charset=utf-8")
        elif path == "/terms":
            self._send(200, terms_page(), "text/html; charset=utf-8")
        elif path == "/status":
            self._send(200, status_page(),
                       "text/html; charset=utf-8")
        elif path == "/proof":
            self._send(200, proof_page(), "text/html; charset=utf-8")
        elif path == "/chain/export.json":
            self._send(200, {"service": "stegverse-mail",
                             "entries": CHAIN.entries(),
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/verify.py":
            self._send(200, VERIFY_PY,
                       "text/x-python; charset=utf-8")
        elif path == "/.well-known/security.txt":
            self._send(200, SECURITY_TXT,
                       "text/plain; charset=utf-8")
        elif path == "/health":
            self._send(200, {"status": "ok", "service": "stegverse-mail",
                             "entries": len(CHAIN),
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/offer":
            with open(OFFER_PATH, "rb") as f:
                self._send(200, f.read())
        elif path == "/chain/manifest.json":
            r = CHAIN.replay()
            self._send(200, {"service": "stegverse-mail",
                             "entries": r["entries"],
                             "crossings": r["crossings"],
                             "pairs": r["complete_pairs"],
                             "terminal_anchor": r["terminal_anchor"]})
        elif path == "/replay":
            self._send(200, CHAIN.replay())
        elif path == "/chain":
            self._send(200, chain_page(), "text/html; charset=utf-8")
        elif path == "/receipt":
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            kind, *rest = receipt_response((q.get("h") or [""])[0])
            if kind == "redirect":
                self.send_response(302)
                self.send_header("Location", rest[0])
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self._send(rest[0], rest[1], "text/html; charset=utf-8")
        elif path.startswith("/receipt/"):
            kind, *rest = receipt_response(path[len("/receipt/"):])
            if kind == "redirect":
                self.send_response(302)
                self.send_header("Location", rest[0])
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self._send(rest[0], rest[1], "text/html; charset=utf-8")
        elif path.startswith("/chain/"):
            cid = path[len("/chain/"):]
            page = segment_page(cid)
            if page is None:
                self._send(404, {"error": "unknown crossing"})
            else:
                self._send(200, page, "text/html; charset=utf-8")
        elif path.startswith("/verify/"):
            cid = path[len("/verify/"):]
            st = crossing_state(cid)
            if st is None:
                self._send(404, {"error": "unknown crossing"})
            else:
                self._send(200, st)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self._https_redirect():
            return
        path = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n) if n else b"{}"
        except Exception:
            self._send(400, {"error": "bad json"})
            return
        if path == "/fulfill/lob-webhook":
            # The signature covers the raw body; this route is
            # handled before the generic JSON parse on purpose.
            status, resp = do_lob_webhook(raw, self.headers)
            self._send(status, resp)
            return
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send(400, {"error": "bad json"})
            return
        if path == "/quote":
            status, resp = do_quote(body)
            self._send(status, resp)
        elif path == "/order":
            status, resp = do_order(body)
            self._send(status, resp)
        elif path == "/cancel":
            status, resp = do_cancel(body)
            self._send(status, resp)
        elif path == "/return-confirm":
            status, resp = do_return_confirm(body)
            self._send(status, resp)
        elif path == "/settle":
            status, resp = do_settle(body)
            self._send(status, resp)
        elif path == "/fulfill":
            status, resp = do_fulfill(body)
            self._send(status, resp)
        elif path == "/fulfill/vendor-submit":
            status, resp = do_vendor_submit(body)
            self._send(status, resp)
        else:
            self._send(404, {"error": "not found"})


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
            print("stegverse-mail idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    idle_secs = int(os.environ.get("SVMAIL_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        server = StampedServer(("127.0.0.1", PORT), Handler,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print("stegverse-mail instantiated by an act on %s"
              % (server.server_address,), flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), Handler)
        server.last_activity = time.time()
        print("stegverse-mail listening on 127.0.0.1:%d" % PORT,
              flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
