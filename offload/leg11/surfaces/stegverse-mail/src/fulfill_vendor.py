#!/usr/bin/env python3
"""Mailed -> print-and-mail vendor fulfillment (Lob).

The missing back half of Mailed (INTEGRATION__FULFILLMENT__01):
until now a settled order advanced only when a human reported
each stage through POST /fulfill. This module is the vendor
client that makes a settled order actually reach USPS: it
submits the order's document to Lob's Letters API, and maps
Lob's certified-mail tracking events back onto Mailed's
fulfillment stages. The glue in mail_service.py records every
resulting fact through the EXISTING /fulfill transition
grammar -- this module never touches the chain or the order
records itself.

Vendor facts (Lob API, verified against the official OpenAPI
spec and Help Center on 2026-11-27; see
INTEGRATION__FULFILLMENT__01.md):
  - POST /v1/letters creates a letter from an uploaded PDF
    (multipart/form-data), HTTP Basic auth, API key as username.
  - extra_service=certified_return_receipt requests USPS
    Certified Mail WITH an Electronic Return Receipt (a digital
    copy of the recipient's signature -- electronic, not the
    paper green card). extra_service=certified is Certified
    without the receipt.
  - The letter object carries the USPS tracking_number
    immediately upon creation (a dummy number in test mode).
  - Certified tracking arrives as webhook events
    letter.certified.mailed / .in_transit / .in_local_area /
    .processed_for_delivery / .delivered (live mode only; test
    mailpieces receive no tracking events). Webhook payloads are
    {id: evt_..., reference_id: ltr_..., event_type: {id: ...},
    body: <letter object>}; deliveries are HMAC-signed
    (Lob-Signature over "<timestamp>.<body>").
  - Test keys are prefixed test_, live keys live_; the base URL
    is the same. Test letters are never printed or mailed.

Config (environment; the integration is DISABLED unless a key
is configured -- no key, no vendor calls, orders rest at
RECEIVED exactly as before):
  SVMAIL_LOB_API_KEY        the Lob secret API key
  SVMAIL_LOB_API_URL        default https://api.lob.com/v1
  SVMAIL_LOB_WEBHOOK_SECRET optional; when set, webhook
                            signatures are enforced
"""

import base64
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request
import uuid

API_KEY = os.environ.get("SVMAIL_LOB_API_KEY", "")
API_URL = os.environ.get("SVMAIL_LOB_API_URL",
                         "https://api.lob.com/v1").rstrip("/")
WEBHOOK_SECRET = os.environ.get("SVMAIL_LOB_WEBHOOK_SECRET", "")
VENDOR = "lob"
TIMEOUT = 20.0

# Mailed mail_class -> (Lob mail_type, Lob extra_service).
# flat_tracked is deliberately absent: Lob letters travel in a
# window envelope (folded; a flat envelope only above 6 sheets),
# which is not Mailed's "rigid mailer, never folded" promise --
# the adapter refuses the class visibly rather than silently
# downgrading the service the customer bought.
CLASS_MAP = {
    "letter": ("usps_first_class", None),
    "certified": ("usps_first_class", "certified"),
    "certified_rr": ("usps_first_class", "certified_return_receipt"),
}

# The actual USPS postage class purchased, per Mailed class --
# the string the mailed transition records (the /fulfill
# grammar's postage_class fact).
POSTAGE_CLASS = {
    "letter": "USPS First Class",
    "certified": "USPS Certified Mail",
    "certified_rr": "USPS Certified Mail + Electronic Return Receipt",
}

# Webhook event id -> the fulfillment stage the event attests.
# The certified.* family is what certified_rr/certified orders
# receive; the plain letter.* family covers the letter class.
# in_transit / in_local_area / processed_for_delivery are USPS
# scans: each one proves the piece was printed AND inducted, so
# each maps to MAILED even when the edition-gated .mailed event
# never fires.
EVENT_STAGE = {
    "letter.certified.mailed": "MAILED",
    "letter.mailed": "MAILED",
    "letter.certified.in_transit": "MAILED",
    "letter.in_transit": "MAILED",
    "letter.certified.in_local_area": "MAILED",
    "letter.in_local_area": "MAILED",
    "letter.certified.processed_for_delivery": "MAILED",
    "letter.processed_for_delivery": "MAILED",
    "letter.certified.delivered": "DELIVERED",
    "letter.delivered": "DELIVERED",
}

STAGE_ORDER = ["RECEIVED", "PRINTED", "MAILED", "DELIVERED"]


class VendorError(Exception):
    """A vendor-side failure. The order stays where it was; the
    error text is recorded on the order record, never hidden."""


def enabled():
    return bool(API_KEY)


def test_mode():
    return API_KEY.startswith("test_")


def supports(mail_class):
    return mail_class in CLASS_MAP


def _auth_header():
    raw = (API_KEY + ":").encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")


def _request(method, path, body=None, content_type=None,
             extra_headers=None):
    headers = {"Authorization": _auth_header(),
               "Accept": "application/json"}
    if content_type:
        headers["Content-Type"] = content_type
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(API_URL + path, data=body,
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, json.loads(
                resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            payload = {}
        err = (payload.get("error") or {})
        msg = err.get("message") or "lob_http_%d" % e.code
        raise VendorError("lob rejected the request (%d): %s"
                          % (e.code, msg))
    except VendorError:
        raise
    except Exception as e:
        raise VendorError("lob_unreachable: %s" % type(e).__name__)


def _lob_address(addr):
    return {
        "name": str(addr.get("name", "")),
        "address_line1": str(addr.get("line1", "")),
        "address_line2": str(addr.get("line2", "") or ""),
        "address_city": str(addr.get("city", "")),
        "address_state": str(addr.get("state", "")),
        "address_zip": str(addr.get("zip", "")),
        "address_country": "US",
    }


def build_letter_form(order, doc_bytes):
    """The Lob letter-creation form for one Mailed order:
    (fields, files) for a multipart/form-data POST /v1/letters.
    Pure -- the request shape is assertable without any HTTP.
    Raises VendorError for a class Lob cannot serve as sold."""
    mail_class = order["mail_class"]
    if mail_class not in CLASS_MAP:
        raise VendorError(
            "vendor %s does not serve mail_class %s as sold; "
            "the order rests at RECEIVED for another route"
            % (VENDOR, mail_class))
    mail_type, extra_service = CLASS_MAP[mail_class]
    fields = {
        "description": "Mailed order " + order["crossing_id"],
        "mail_type": mail_type,
        "color": "false",
        "double_sided": "true",
        "use_type": "operational",
        "metadata[crossing_id]": order["crossing_id"],
    }
    if extra_service:
        fields["extra_service"] = extra_service
    for prefix, addr in (("to", order["recipient"]),
                         ("from", order["sender"])):
        for k, v in _lob_address(addr).items():
            fields["%s[%s]" % (prefix, k)] = v
    files = {"file": (order.get("document_name") or "document.pdf",
                      doc_bytes, "application/pdf")}
    return fields, files


def _encode_multipart(fields, files):
    boundary = "svmail-" + uuid.uuid4().hex
    out = []
    for name, value in fields.items():
        out.append(("--" + boundary + "\r\n"
                    'Content-Disposition: form-data; name="%s"\r\n'
                    "\r\n%s\r\n" % (name, value)).encode("utf-8"))
    for name, (filename, data, ctype) in files.items():
        out.append(("--" + boundary + "\r\n"
                    'Content-Disposition: form-data; name="%s"; '
                    'filename="%s"\r\n'
                    "Content-Type: %s\r\n\r\n"
                    % (name, filename, ctype)).encode("utf-8"))
        out.append(data)
        out.append(b"\r\n")
    out.append(("--" + boundary + "--\r\n").encode("utf-8"))
    return b"".join(out), "multipart/form-data; boundary=" + boundary


def submit_order(order, doc_bytes):
    """Create the vendor letter for a settled order. Returns the
    submission block stored on the order record. Raises
    VendorError on any failure -- the caller records the failure
    on the order and the order does not advance."""
    if not enabled():
        raise VendorError("vendor integration is not configured "
                          "(SVMAIL_LOB_API_KEY is unset)")
    fields, files = build_letter_form(order, doc_bytes)
    body, content_type = _encode_multipart(fields, files)
    # Lob's Idempotency-Key: one crossing, one letter, however
    # many times the submission is attempted.
    code, letter = _request(
        "POST", "/letters", body=body, content_type=content_type,
        extra_headers={"Idempotency-Key": order["crossing_id"]})
    if code not in (200, 201) or not letter.get("id"):
        raise VendorError("lob returned no letter id (http %s)"
                          % code)
    return {
        "vendor": VENDOR,
        "status": "submitted",
        "letter_id": letter["id"],
        "tracking_number": letter.get("tracking_number"),
        "expected_delivery_date": letter.get(
            "expected_delivery_date"),
        "send_date": letter.get("send_date"),
        "mail_type": letter.get("mail_type"),
        "extra_service": letter.get("extra_service"),
        "test_mode": test_mode(),
    }


def fetch_letter(letter_id):
    """GET the current letter object (the polling fallback for
    the webhook path; its tracking_events carry the same facts
    the events carry)."""
    code, letter = _request("GET", "/letters/" + letter_id)
    if code != 200:
        raise VendorError("lob letter fetch failed (http %s)"
                          % code)
    return letter


def stage_plan(current_stage, event_type_id):
    """The /fulfill stages an event still has to land, in
    grammar order. An event attests its stage; every earlier
    stage it implies lands first (a delivered piece was printed
    and mailed before it was delivered). Events at or behind the
    current stage plan nothing -- replays are no-ops."""
    target = EVENT_STAGE.get(event_type_id)
    if target is None or current_stage not in STAGE_ORDER:
        return []
    cur = STAGE_ORDER.index(current_stage)
    want = STAGE_ORDER.index(target)
    if want <= cur:
        return []
    return STAGE_ORDER[cur + 1:want + 1]


def event_facts(order, event):
    """The mailed-transition facts an event's letter body
    carries: the USPS tracking number, the induction facility
    as the vendor reports it, and the actual postage class
    purchased for this order's mail class."""
    letter = event.get("body") or {}
    tracking = letter.get("tracking_number") \
        or (order.get("vendor_fulfillment") or {}).get(
            "tracking_number")
    location = None
    for te in letter.get("tracking_events") or []:
        if str(te.get("name", "")).lower() == "mailed":
            location = te.get("location")
    if location:
        facility = "USPS induction via Lob -- " + str(location)
    else:
        facility = ("USPS induction via Lob Print Delivery "
                    "Network (facility not itemized by vendor)")
    return {
        "tracking": tracking,
        "induction_facility": facility,
        "postage_class": POSTAGE_CLASS[order["mail_class"]],
    }


def verify_webhook_signature(headers, raw_body):
    """Lob signs deliveries with HMAC-SHA256 over
    "<timestamp>.<body>", the hex digest in the Lob-Signature
    header and the timestamp in Lob-Signature-Timestamp.
    Enforced only when SVMAIL_LOB_WEBHOOK_SECRET is configured;
    without a secret there is nothing to verify against and the
    handler still only ever acts on events that name a letter
    this service submitted."""
    if not WEBHOOK_SECRET:
        return True
    ts = headers.get("Lob-Signature-Timestamp") \
        or headers.get("lob-signature-timestamp")
    sig = headers.get("Lob-Signature") \
        or headers.get("lob-signature")
    if not ts or not sig:
        return False
    signed = str(ts).encode("utf-8") + b"." + raw_body
    expect = hmac.new(WEBHOOK_SECRET.encode("utf-8"), signed,
                      hashlib.sha256).hexdigest()
    return hmac.compare_digest(expect, str(sig).strip())
