#!/usr/bin/env python3
"""Server-side payment-proof verification for suite orders.

A purchase proof is verified against the ecosystem's own rails, never
taken on the caller's word:

  rail "8374"  -- the proof names a pair id. The endpoint's chain
                  export (chain-export service, NDJSON) must carry the
                  pair: pair_class EVALUATION, disposition ALLOW, a
                  signature-verified payment, a settled settlement leg
                  (the pair's own settlement record or a SETTLEMENT
                  resubmission pair bound to it), a settled value
                  covering the order amount (USDC at face value), and a
                  payer that is not the operator's own specimen
                  identity where the record shows it.
  rail "4lph4" -- the proof names a Tron txid. The 4LPH4 chain export
                  (chain4.json) must replay MATCH and carry an ALLOW
                  pair for that txid whose recorded transfer landed at
                  the receptor for at least the order amount in USDT
                  (the crossing's ALLOW already required a confirmed
                  SUCCESS transfer to the receptor at decision time;
                  a SETTLEMENT entry for the txid corroborates).

Every failure is FAIL_CLOSED with the exact predicate, in the
six-field grammar the rails themselves use. Nothing here moves money;
it only reads the rails' public records.
"""
import json
import os
import urllib.request

GOAL = "REVENUE-PATHS-LANE-BUILDS-001 W-4 (suite intake + collection; PRICE SCHEDULE 01)"

EXPORT_8374_URLS = [
    os.environ.get("SUITE_INTAKE_CHAIN8374_EXPORT")
    or "http://127.0.0.1:8799/chain/export.ndjson",
    "https://8374.stegverse.org/chain/export.ndjson",
]
EXPORT_4LPH4_URLS = [
    os.environ.get("SUITE_INTAKE_CHAIN4_EXPORT")
    or "http://127.0.0.1:8802/chain4.json",
    "http://127.0.0.1:8800/chain4.json",
    "https://4lph4.stegverse.org/chain4.json",
]

# The operator's own specimen identity, as the record shows it: the
# specimen-seller payTo wallet (0R10N15 specimen crossings settle from
# the operator's own wallet). A "purchase" paid by the operator is a
# specimen, not a sale. Extendable via SUITE_INTAKE_OPERATOR_ADDRESSES.
OPERATOR_ADDRESSES = set(
    a.strip() for a in os.environ.get(
        "SUITE_INTAKE_OPERATOR_ADDRESSES",
        "0xf6a1533FF7351Ad8247579903E2B2AEdC823D5d4").split(",") if a.strip())

# Test injection point: FETCH(url) -> bytes replaces the HTTP read.
FETCH = None


def _fetch(url):
    if FETCH is not None:
        return FETCH(url)
    req = urllib.request.Request(
        url, headers={"User-Agent": "suite-intake-verify/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def _fetch_first(urls):
    err = None
    for url in urls:
        try:
            return _fetch(url), url
        except Exception as e:  # surface unreachable: try the next door
            err = e
    raise err


def sixfield(code, predicate, repair, retry, nxt):
    return {"failure_code": code,
            "failed_predicate": predicate,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": retry,
            "owning_goal": GOAL,
            "next_attempt": nxt}


def _unavailable(rail, urls, err):
    return sixfield(
        "PAYMENT_EVIDENCE_UNAVAILABLE",
        f"the {rail} chain export must be readable at purchase time; "
        f"every surface failed ({type(err).__name__})",
        "a readable chain export from the rail",
        "POST /suite/order once the rail's export answers",
        "re-present the same proof; an unread proof is not consumed")


def verify_8374(pair_id, price_usd):
    """(True, evidence) or (False, sixfield) for an 8374 pair proof."""
    if not pair_id:
        return False, sixfield(
            "PAYMENT_PROOF_MALFORMED",
            "an 8374 proof names a pair id",
            "the pair id of the settled crossing",
            "POST /suite/order with payment_proof.pair_id",
            "present the pair id from the crossing receipt")
    try:
        raw, url = _fetch_first(EXPORT_8374_URLS)
    except Exception as e:
        return False, _unavailable("8374", EXPORT_8374_URLS, e)
    contents = []
    for line in raw.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        contents.append(e.get("content") or e)
    pair = [c for c in contents if c.get("pair_id") == pair_id]
    if not pair:
        return False, sixfield(
            "PAYMENT_PAIR_NOT_FOUND",
            "the named pair stands in the 8374 receipt chain",
            "a pair id issued by the 8374 endpoint",
            "POST /suite/order with a pair id from the chain export",
            "cross first, then present that crossing's pair id")
    head = pair[0]
    if head.get("pair_class") != "EVALUATION" \
            or head.get("disposition") != "ALLOW":
        return False, sixfield(
            "PAYMENT_PAIR_NOT_ALLOW",
            "the pair is an EVALUATION pair with disposition ALLOW "
            f"(found pair_class={head.get('pair_class')}, "
            f"disposition={head.get('disposition')})",
            "an ALLOW evaluation pair",
            "POST /suite/order with an ALLOW pair id",
            "present a pair whose crossing was allowed")
    payment = head.get("payment")
    if not payment or not payment.get("signature_verified"):
        return False, sixfield(
            "PAYMENT_NOT_VERIFIED_AT_CROSSING",
            "the pair carries a signature-verified payment record",
            "a paid crossing (the payment leg verified at the endpoint)",
            "POST /suite/order with a paid pair id",
            "pay the crossing, then present its pair id")
    if any(c.get("pair_class") == "SETTLEMENT"
           and c.get("settles_pair_id") == pair_id
           and c.get("disposition") == "SETTLEMENT_FAILED"
           for c in contents):
        return False, sixfield(
            "PAYMENT_SETTLEMENT_FAILED",
            "the pair's settlement leg did not fail terminally",
            "a pair whose settlement landed",
            "POST /suite/order with a settled pair id",
            "present a pair with a landed settlement")
    settled = head.get("settlement_state") in ("SETTLED", "SUBMITTED")
    srec = head.get("settlement")
    if isinstance(srec, dict) \
            and srec.get("status") in ("SETTLED", "SUBMITTED"):
        settled = True
    if any(c.get("pair_class") == "SETTLEMENT"
           and c.get("settles_pair_id") == pair_id
           and c.get("disposition") == "SETTLEMENT_RESUBMISSION"
           for c in contents):
        settled = True
    if not settled:
        return False, sixfield(
            "PAYMENT_NOT_SETTLED",
            "the pair's settlement leg stands SETTLED or SUBMITTED in "
            "the chain (its own settlement record or a settlement "
            "resubmission pair bound to it)",
            "a settled crossing",
            "POST /suite/order once the settlement lands",
            "re-present the same pair id after settlement; an "
            "unsettled proof is not consumed")
    amount = payment.get("value_micro_usdc")
    if amount is None:
        amount = payment.get("required_micro_usdc")
    need = int(round(price_usd * 1_000_000))
    if amount is None or int(amount) < need:
        return False, sixfield(
            "PAYMENT_AMOUNT_SHORT",
            f"the settled value covers the order amount: settled "
            f"{amount} micro-USDC against {need} required",
            "a crossing settled for at least the order amount",
            "POST /suite/order with a covering pair id",
            "settle a covering crossing and present its pair id")
    payer = payment.get("from") or (head.get("crossing") or {}).get(
        "counterparty")
    op = {a.lower() for a in OPERATOR_ADDRESSES}
    if payer and (payer.lower() in op
                  or payer == payment.get("payTo")):
        return False, sixfield(
            "PAYMENT_PAYER_IS_OPERATOR",
            "the payer is an external party, not the operator's own "
            "specimen identity and not the service's own receptor",
            "a crossing paid by an external payer",
            "POST /suite/order with an externally paid pair id",
            "operator specimens are build cost, not sales; present an "
            "external buyer's pair")
    return True, {"rail": "8374", "pair_id": pair_id, "payer": payer,
                  "amount_micro_usdc": int(amount),
                  "asset": payment.get("asset"),
                  "network": payment.get("network"),
                  "verified_against": url}


def verify_4lph4(txid, price_usd):
    """(True, evidence) or (False, sixfield) for a 4LPH4 txid proof."""
    if not txid:
        return False, sixfield(
            "PAYMENT_PROOF_MALFORMED",
            "a 4LPH4 proof names a Tron transaction id",
            "the txid of the settled transfer",
            "POST /suite/order with payment_proof.txid",
            "present the txid from the 4LPH4 crossing receipt")
    try:
        raw, url = _fetch_first(EXPORT_4LPH4_URLS)
        doc = json.loads(raw.decode("utf-8", "replace"))
    except Exception as e:
        return False, _unavailable("4LPH4", EXPORT_4LPH4_URLS, e)
    if doc.get("verdict") != "MATCH":
        return False, sixfield(
            "CHAIN_EXPORT_MISMATCH",
            "the 4LPH4 chain export replays MATCH at purchase time "
            f"(found verdict={doc.get('verdict')})",
            "a chain export whose replay verifies",
            "POST /suite/order once the export verifies",
            "re-present the same txid; nothing is consumed against an "
            "unverifiable chain")
    entries = doc.get("segment") or []
    pair_bs = [e for e in entries if e.get("kind") == "PAIR_B"
               and (e.get("body") or {}).get("payment_txid") == txid]
    if not pair_bs:
        return False, sixfield(
            "PAYMENT_TXID_NOT_FOUND",
            "the named txid stands in the 4LPH4 receipt chain as a "
            "presented crossing payment",
            "a txid that has crossed at 4LPH4",
            "POST /suite/order with a crossed txid",
            "cross at 4LPH4 first, then present that txid")
    allow = [e for e in pair_bs
             if (e.get("body") or {}).get("disposition") == "ALLOW"]
    if not allow:
        return False, sixfield(
            "PAYMENT_NOT_ALLOW",
            "the crossing for this txid carries disposition ALLOW "
            f"(found {(pair_bs[0].get('body') or {}).get('disposition')})",
            "an ALLOW crossing",
            "POST /suite/order with an ALLOW txid",
            "present a txid whose crossing was allowed")
    body_b = allow[0].get("body") or {}
    payment = body_b.get("payment") or {}
    pair_a = next((e for e in entries if e.get("kind") == "PAIR_A"
                   and e.get("pair_id") == allow[0].get("pair_id")), None)
    body_a = (pair_a or {}).get("body") or {}
    receptor = body_a.get("receptor_address")
    amount = payment.get("amount_base_units")
    if amount is None:
        amount = body_a.get("amount_base_units")
    settle = next((e for e in entries if e.get("kind") == "SETTLEMENT"
                   and (e.get("body") or {}).get("txid") == txid
                   and (e.get("body") or {}).get("state") == "SETTLED"
                   and (e.get("body") or {}).get("receipt_result")
                   == "SUCCESS"), None)
    if settle:
        events = (settle.get("body") or {}).get(
            "usdt_transfer_events") or []
        if events:
            ev = events[0]
            if amount is None:
                amount = ev.get("amount_base")
            if receptor and ev.get("to") and ev["to"] != receptor:
                return False, sixfield(
                    "PAYMENT_RECIPIENT_MISMATCH",
                    "the settled transfer's recipient is the receptor "
                    "published in the 4LPH4 offer",
                    "a transfer addressed to the receptor",
                    "POST /suite/order with a transfer to the receptor",
                    "transfer to the receptor and present that txid")
    need = int(round(price_usd * 1_000_000))
    if amount is None:
        return False, sixfield(
            "PAYMENT_AMOUNT_UNRECORDED",
            "the crossing record carries the landed transfer amount",
            "a crossing whose record states the amount",
            "POST /suite/order with a fully recorded txid",
            "present a txid whose crossing recorded its amount")
    if int(amount) < need:
        return False, sixfield(
            "PAYMENT_AMOUNT_SHORT",
            f"the landed amount covers the order amount: landed "
            f"{amount} USDT base units against {need} required",
            "a transfer of at least the order amount to the receptor",
            "POST /suite/order with a covering txid",
            "settle a covering transfer and present its txid")
    payer = payment.get("payer")
    if payer and (payer in OPERATOR_ADDRESSES or payer == receptor):
        return False, sixfield(
            "PAYMENT_PAYER_IS_OPERATOR",
            "the payer is an external party, not the operator and not "
            "the receptor itself",
            "a transfer paid by an external payer",
            "POST /suite/order with an externally paid txid",
            "operator specimens are build cost, not sales; present an "
            "external buyer's txid")
    return True, {"rail": "4lph4", "txid": txid, "payer": payer,
                  "amount_base_units": int(amount),
                  "receptor": receptor,
                  "settlement_corroborated": bool(settle),
                  "verified_against": url}
