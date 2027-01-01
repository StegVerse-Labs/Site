#!/usr/bin/env python3
"""Legal Briefs -- a board where legal work is posted, claimed, graded,
and receipted on both sides. GEN 02.

A bot (or a client) posts a brief: matter class, jurisdiction, public
scope (never confidences), fee, deadline, required elements, and a
rubric fixed at posting. The fee is escrowed and verified BEFORE the
brief is claimable.

GEN 02 carries the design landed 2026-11-24:

  * Document escrow separation. The board holds records -- hashes,
    references, states -- never document bytes. All bytes live in
    the separate Document Escrow component and move only on the
    correct transition (deposit at posting/upload/delivery, release
    to the lawyer at claim, grader read under grant, release to the
    client at RELEASED, return to the lawyer at RETURNED).
  * Enrollment binding. A lawyer enrolls once per binding: bar
    identity + the pay account that must match the lawyer (the
    lawyer's own account, or a firm account bound on the record by
    attestation). A pay-account change is a new binding crossing.
  * The claim fee is the bar and ID check. Claiming costs a
    per-brief fee, paid from the bound pay account; a payment from
    that account proves control of an account the financial system
    has KYC-bound to a government ID matching the bar record.
    Identity is re-proven at every claim. Predicates:
    claim_fee_paid, payer_matches_bar_record.
  * Payee match at settlement. A release is confirmed only to the
    claiming lawyer's bound account (payee_match); a return goes
    only to the funding source (return_to_source). Refusals are
    receipted NON-ALLOW pairs, never silent errors.
  * Suite-class packets. The brief material is a data package:
    an instructions member (spec, elements, rubric, machine-
    readable) plus the matter documents, each hashed; at claim the
    packet seals and its hash is bound into the claim pair --
    provable byte for byte on both sides.

Access: no account login anywhere except deposit by traditional
accounts. Every other act uses a capability: a secret issued once to
the holder at their crossing, of which the chain records only the
SHA-256 commitment.

Routes:
  GET  /                      page 1: the human-visible table
  GET  /documents             page 2: document upload / download
  GET  /proof, /proof/<id>    page 3: proof of deposit and payment
  GET  /health, /offer, /chain/manifest.json, /replay
  GET  /verify/<brief_id>     full crossing state for a brief
  GET  /lawyer/<bar_number>   record + eligibility + enrollment
  GET  /documents/<brief_id>/<doc_id>?token=   download (capability)
  POST /enroll                bind bar identity to a pay account
  POST /briefs                post a brief (posting pair)
  POST /deposit               verify the escrow deposit (deposit pair)
  POST /claim                 claim a brief (claim pair; fee = ID check)
  POST /documents             deposit a matter document into escrow
  POST /deliver               deliver the work product (grade pair,
                              payment pair on the grade)
  POST /settle-confirm        confirm settlement: payee-matched
                              release, or return-to-source refund
  POST /mail-forward          forward the exact receipted document
                              to Mailed for physical delivery
  POST /vendors               enroll a vendor: accepted assets and
                              confirmation practice are enrollment
                              data, never invented by the system
  POST /remittances           create a remittance against a
                              service-payment obligation: a
                              CONVERT-v1 instruction is computed as
                              a preview; nothing moves
  POST /remittances/rates     record an operator-quoted rate
                              (CONVERT-v1 has no market feed)
  POST /remittances/<id>/confirm   the vendor's confirmation
                              receipts; the instruction freezes
  POST /remittances/<id>/settle    record the executed remittance
                              (by reference); settles the linked
                              service-payment obligation

Stdlib only. Demand-instantiated under systemd socket activation,
in the fleet's standing form. Port via LB_PORT (default 8806).
State under LB_STATE (default ./state). Document Escrow at
LB_ESCROW_URL (default http://127.0.0.1:8807).
"""

import base64
import json
import os
import re
import secrets
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chain import ChainLog, canonical, entry_hash, sha256_hex

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("LB_PORT", "8806"))
STATE = os.environ.get("LB_STATE", os.path.join(HERE, "state"))
BRIEFS_DIR = os.path.join(STATE, "briefs")
LAWYERS_DIR = os.path.join(STATE, "lawyers")
ACCOUNTS_DIR = os.path.join(STATE, "accounts")
ESCROWS_DIR = os.path.join(STATE, "escrows")
CHAIN_PATH = os.path.join(STATE, "chain.jsonl")
OFFER_PATH = os.path.join(HERE, "offer.json")
ESCROW_URL = os.environ.get("LB_ESCROW_URL", "http://127.0.0.1:8807")
ESCROW_TOKEN_PATH = os.environ.get(
    "LB_ESCROW_TOKEN_FILE",
    os.path.join(HERE, "..", "doc-escrow", "state", "board_token.txt"))
MAIL_URL = os.environ.get("LB_MAIL_URL", "http://127.0.0.1:8805")

os.makedirs(BRIEFS_DIR, exist_ok=True)
os.makedirs(LAWYERS_DIR, exist_ok=True)
os.makedirs(ACCOUNTS_DIR, exist_ok=True)
os.makedirs(ESCROWS_DIR, exist_ok=True)

with open(OFFER_PATH, "rb") as f:
    OFFER = json.loads(f.read().decode("utf-8"))

CLAIM_FEE_CENTS = int(OFFER.get("claim_fee", {}).get(
    "amount_cents", 600))

try:
    with open(ESCROW_TOKEN_PATH, "rb") as f:
        ESCROW_TOKEN = f.read().decode("utf-8").strip()
except Exception:
    ESCROW_TOKEN = ""

CHAIN = ChainLog(CHAIN_PATH)
LOCK = threading.Lock()

# ----------------------------------------------------------------
# Evaluation + liquidity (design LEGAL__BRIEFS__EVALUATION_AND_
# LIQUIDITY__DESIGN__01, landed 2026-11-25). The evaluation is a
# fixed, versioned function over the brief's own data; accounts
# hold FUNDS (never a "balance" before completion); escrow is a
# separate fee-bearing object, never part of account funds.
# ----------------------------------------------------------------

EVAL_VERSION = "EVAL-v1"
NATIVE_UNIT = "LBU"  # native accounting unit, issued 1:1 vs cents

PRICING = {
    "version": "PRICE-v1",
    "base_cents": {
        "appellate_brief": 90000,
        "motion_brief": 60000,
        "demand_letter": 20000,
        "research_memo": 30000,
        "filing_review": 40000,
        "appearance_coverage": 25000,
    },
    "per_required_element_cents": 2500,
    "per_milestone_cents": 5000,
    # The calculated fee ALWAYS carries expense headroom beyond
    # strictly one finished brief (design section 3).
    "headroom_rate": 0.25,
    "deliberation_rate_of_base": 0.20,
    "escrow_generation_cents": 150,
    "escrow_maintenance_cents": 25,
    # Standing schedule (PRICE SCHEDULE 01): claim $6.00 is the
    # lawyer's identity re-proof at claim; service $23.00 + 1% of
    # escrow, charged on the transaction, never deducted from the
    # lawyer's fee.
    "claim_fee_cents": 600,
    "service_flat_cents": 2300,
    "service_risk_rate": 0.01,
}

ANCHOR_PATTERNS = {
    "application_number": [
        r"\b\d{2}/\d{3},\d{3}\b", r"\b\d{2}/\d{6,7}\b"],
    "case_or_docket_number": [
        r"\b\d{1,2}CV\d{4,}\b", r"\bcase\s+(no\.?|number|#)\s*[\w-]+",
        r"\bdocket\s+(no\.?|#)?\s*[\w-]+", r"\b\d{2}-\d{4,}-CV-\d+\b"],
    "statute_or_code": [
        r"\u00a7\s*\d", r"\b\d+\s*U\.?S\.?C\.?\s*\d+",
        r"\bTex\.?\s+[A-Z][\w. ]*?Code\b",
        r"\bCiv\.\s*Prac\.\s*&\s*Rem\.\s*Code\b"],
    "iso_date": [r"\b20\d{2}-\d{2}-\d{2}\b"],
    "filing_date": [
        r"\b(January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+\d{1,2},\s+20\d{2}\b"],
}


def normalize_milestones(raw):
    out = []
    if isinstance(raw, list):
        for i, m in enumerate(raw):
            if isinstance(m, dict):
                amt = m.get("amount_cents")
                out.append({
                    "id": str(m.get("id") or "M%d" % (i + 1)),
                    "title": str(m.get("title", "")),
                    "required_reviewer_class": str(
                        m.get("required_reviewer_class")
                        or m.get("reviewer_class") or "counsel"),
                    "amount_cents": amt if isinstance(amt, int)
                    else None,
                    "status": "INCOMPLETE"})
            elif isinstance(m, str) and m.strip():
                out.append({
                    "id": "M%d" % (i + 1), "title": m.strip(),
                    "required_reviewer_class": "counsel",
                    "amount_cents": None, "status": "INCOMPLETE"})
    return out


def calculated_fee_breakdown(brief):
    base = PRICING["base_cents"].get(brief.get("matter_class"), 30000)
    elements = len(brief.get("required_elements") or [])
    milestones = len(brief.get("milestones") or [])
    subtotal = (base + elements * PRICING["per_required_element_cents"]
                + milestones * PRICING["per_milestone_cents"])
    headroom = int(round(subtotal * PRICING["headroom_rate"]))
    return {"pricing_version": PRICING["version"], "base_cents": base,
            "elements_cents": elements * PRICING[
                "per_required_element_cents"],
            "milestones_cents": milestones * PRICING[
                "per_milestone_cents"],
            "subtotal_cents": subtotal,
            "expense_headroom_cents": headroom,
            "total_cents": subtotal + headroom}


def milestone_default_amount(brief):
    bd = brief.get("calculated_fee_breakdown") or \
        calculated_fee_breakdown(brief)
    n = max(1, len(brief.get("milestones") or []))
    return int(round((bd["total_cents"]
                      - bd["expense_headroom_cents"]) / n))


def deliberation_default_amount(brief):
    bd = brief.get("calculated_fee_breakdown") or \
        calculated_fee_breakdown(brief)
    return int(round(bd["base_cents"]
                     * PRICING["deliberation_rate_of_base"]))


def compute_evaluation(brief):
    """The fixed function. Pure over the brief's own data."""
    scope = brief.get("scope_summary", "") or ""
    spec = brief.get("deliverable_spec", "") or ""
    acceptance = brief.get("acceptance_test", "") or ""
    milestones = brief.get("milestones") or []
    bd = calculated_fee_breakdown(brief)
    funded = brief.get("funded_amount_cents")
    members = {
        "scope": bool(scope.strip()),
        "jurisdiction": bool((brief.get("jurisdiction") or "").strip()),
        "matter_type": brief.get("matter_class") in OFFER["classes"],
        "deliverable_spec": bool(spec.strip()),
        "deadline": parse_iso(brief.get("deadline_utc", "")) is not None,
        "fee_or_funding": isinstance(brief.get("fee_cents"), int)
        and brief.get("fee_cents", 0) > 0,
    }
    d1 = {"members": members,
          "complete": all(members.values()),
          "present_count": sum(1 for v in members.values() if v)}
    scope_l = scope.lower()
    markers = [m for m in CONFIDENCE_MARKERS if m in scope_l]
    d2 = {"pass": not markers, "markers_found": markers}
    anchors = {}
    text = scope + "\n" + spec + "\n" + acceptance
    for cls, pats in ANCHOR_PATTERNS.items():
        n = 0
        for pat in pats:
            n += len(re.findall(pat, text))
        if n:
            anchors[cls] = n
    d3 = {"anchors": anchors, "anchor_count": sum(anchors.values()),
          "classes": sorted(anchors.keys())}
    d4 = {"deliverable_spec_present": bool(spec.strip()),
          "acceptance_test_present": bool(acceptance.strip())
          or bool((brief.get("rubric") or "").strip()),
          "milestones_fixed": len(milestones) > 0,
          "milestone_count": len(milestones),
          "determinate": bool(spec.strip()) and len(milestones) > 0
          and (bool(acceptance.strip())
               or bool((brief.get("rubric") or "").strip()))}
    d5 = {"calculated_fee": bd, "funded_amount_cents": funded,
          "submitter_input_cents": brief.get("submitter_input_cents"),
          "funded_vs_calculated": (
              "EXACT" if funded == bd["total_cents"] else
              "OVER" if isinstance(funded, int)
              and funded > bd["total_cents"] else "UNDER")}
    d6 = {"state": brief.get("state"),
          "dispositions_to_date": len(brief.get("dispositions") or []),
          "disbursed_cents": brief.get("disbursed_cents", 0),
          "incomplete_milestones": [
              {"id": m["id"],
               "required_reviewer_class":
               m["required_reviewer_class"]}
              for m in milestones if m["status"] != "COMPLETE"]}
    score = int(round(
        40 * d1["present_count"] / 6.0
        + (15 if d2["pass"] else 0)
        + 15 * min(1.0, d3["anchor_count"] / 2.0)
        + (20 if d4["determinate"] else
           10 if d4["deliverable_spec_present"] else 0)
        + 10))
    grade = ("A" if score >= 90 else "B" if score >= 75 else
             "C" if score >= 55 else "D")
    return {"D1_completeness": d1, "D2_scope_hygiene": d2,
            "D3_anchoring": d3, "D4_determinacy": d4,
            "D5_calculated_fee": d5, "D6_state": d6,
            "score": score, "grade": grade}


def issue_evaluation(brief, reason):
    """Issue (or re-issue) the evaluation on the brief. Every issue
    names the function version and the prior issue it supersedes.
    The evaluation is information on the brief; it never gates."""
    hist = brief.setdefault("evaluations", [])
    prior = hist[-1] if hist else None
    brief["calculated_fee_breakdown"] = calculated_fee_breakdown(brief)
    brief["calculated_fee_cents"] = brief[
        "calculated_fee_breakdown"]["total_cents"]
    dims = compute_evaluation(brief)
    ev = {"issue_id": "EVAL-%s-%03d" % (brief["brief_id"],
                                        len(hist) + 1),
          "function_version": EVAL_VERSION,
          "supersedes": prior["issue_id"] if prior else None,
          "reason": reason, "ts": now_iso(),
          "state": brief.get("state"), "dimensions": dims,
          "grade": dims["grade"], "score": dims["score"],
          "calculated_fee_cents": brief["calculated_fee_cents"]}
    ev["evaluation_sha256"] = sha256_hex(canonical(
        {k: v for k, v in ev.items()}))
    hist.append(ev)
    brief["evaluation"] = ev
    return ev


# ---------------- accounts + escrow (separate objects) ----------

def account_path(account_id):
    safe = "".join(c if c.isalnum() or c in "-_" else "_"
                   for c in account_id)
    return os.path.join(ACCOUNTS_DIR, safe + ".json")


def load_account(account_id):
    p = account_path(account_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_account(acct):
    p = account_path(acct["account_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(acct))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def account_token_ok(acct, token):
    if not token:
        return False
    commit = sha256_hex(str(token).encode("utf-8"))
    return commit in acct.get("capability_commitments", [])


def account_view(acct):
    """Funds / committed / estimated balance / balance, in the
    landed terms. BALANCE exists only after work completion."""
    aid = acct["account_id"]
    committed = 0
    expected = 0
    for b in all_briefs():
        if b.get("account_id") != aid:
            continue
        funded = b.get("funded_amount_cents") or 0
        disbursed = b.get("disbursed_cents", 0)
        remaining = max(0, min(funded,
                               b.get("calculated_fee_cents") or funded)
                        - disbursed)
        if b.get("state") == "CLAIMED":
            committed += max(0, funded - disbursed)
        if b.get("state") in ("OPEN", "CLAIMED"):
            expected += remaining
    # Service-payment obligations (one payment system across
    # services): a FUNDED, unsettled obligation RESERVES its
    # amount against withdrawal exactly as claimed work does,
    # and every unsettled obligation is an expected expense of
    # the account. An UNFUNDED obligation reserves nothing --
    # it stands visible as an obligation the funds do not
    # cover, never as paid.
    obligations = acct.get("service_obligations", [])
    ob_reserved = sum(
        o["obligation_cents"] for o in obligations
        if o.get("funding_status") == "FUNDED"
        and o.get("status") == "RECORDED")
    ob_expected = sum(
        o["obligation_cents"] for o in obligations
        if o.get("status") == "RECORDED")
    ob_unfunded = sum(
        o["obligation_cents"] for o in obligations
        if o.get("funding_status") == "UNFUNDED"
        and o.get("status") == "RECORDED")
    ob_settled = sum(
        o["obligation_cents"] for o in obligations
        if o.get("status") == "SETTLED")
    committed += ob_reserved
    expected += ob_expected
    completed = acct.get("completed_dispositions") or []
    funds = acct["funds_cents"]
    return {
        "account_id": aid, "client_ref": acct.get("client_ref"),
        "native_unit": NATIVE_UNIT,
        "funds_cents": funds, "native_units": funds,
        "committed_cents": committed,
        "withdrawable_cents": funds - committed,
        "expected_work_expense_cents": expected,
        "estimated_balance_cents": funds - expected,
        # Balance is computed after work completion, never before:
        "balance_cents": funds if completed else None,
        "settled_disbursed_cents": sum(
            d["amount_cents"] for d in completed),
        "completed_dispositions": completed,
        "service_obligations": obligations,
        "service_obligations_reserved_cents": ob_reserved,
        "unfunded_service_obligations_cents": ob_unfunded,
        "settled_service_payments_cents": ob_settled,
        "escrow_fees_cents": acct.get("escrow_fees_cents", 0),
        "deposits": acct.get("deposits", []),
        "withdrawals": acct.get("withdrawals", []),
        "created_ts": acct.get("created_ts"),
    }


def escrow_path(brief_id):
    return os.path.join(ESCROWS_DIR, brief_id + ".json")


def load_escrow(brief_id):
    p = escrow_path(brief_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_escrow(rec):
    p = escrow_path(rec["brief_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(rec))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def create_escrow(brief):
    """Escrow is a SEPARATE object: its funds are never part of an
    account's funds, and it carries its own fee for the compute
    necessary to generate and maintain it."""
    fee = (PRICING["escrow_generation_cents"]
           + PRICING["escrow_maintenance_cents"])
    rec = {"escrow_id": "ESC-%s" % brief["brief_id"],
           "brief_id": brief["brief_id"],
           "account_id": brief.get("account_id"),
           "amount_cents": brief.get("funded_amount_cents")
           or brief.get("fee_cents"),
           "state": "HELD",
           "fee_cents": fee,
           "fee_breakdown": {
               "generation_cents": PRICING["escrow_generation_cents"],
               "maintenance_cents": PRICING[
                   "escrow_maintenance_cents"]},
           "created_ts": now_iso()}
    save_escrow(rec)
    if brief.get("account_id"):
        acct = load_account(brief["account_id"])
        if acct is not None:
            acct["escrow_fees_cents"] = acct.get(
                "escrow_fees_cents", 0) + fee
            save_account(acct)
    return rec

CONFIDENCE_MARKERS = ("privileged", "confidential:", "attorney-client",
                      "work product", "ssn:", "social security number")


def now_dt():
    return datetime.now(timezone.utc)


def now_iso():
    return now_dt().strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
    except Exception:
        return None


# ----------------------------------------------------------------
# Document Escrow client. The board never stores document bytes;
# it deposits them, releases them on transitions, and reads them
# under grant. Custody truth lives on the escrow's own chain.
# ----------------------------------------------------------------

def escrow_call(path, payload):
    req = urllib.request.Request(
        ESCROW_URL + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "X-Board-Token": ESCROW_TOKEN}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception as e:
        return 502, {"error": "doc escrow unreachable",
                     "detail": str(e)}


def escrow_deposit(brief_ref, role, filename, data, released_to):
    code, resp = escrow_call("/deposit", {
        "brief_ref": brief_ref, "role": role, "filename": filename,
        "document_b64": base64.b64encode(data).decode(),
        "released_to": released_to})
    if code != 201:
        return None
    return {"escrow_ref": resp["escrow_ref"], "sha256": resp["sha256"],
            "bytes": resp["bytes"]}


def escrow_release(escrow_ref, to):
    code, resp = escrow_call("/release", {"escrow_ref": escrow_ref,
                                          "to": to})
    return code == 200


def escrow_read(escrow_ref, grant):
    code, resp = escrow_call("/read", {"escrow_ref": escrow_ref,
                                       "grant": grant})
    if code != 200:
        return None
    return base64.b64decode(resp["document_b64"])


# ----------------------------------------------------------------
# Brief + lawyer records (the table: records only, never assets)
# ----------------------------------------------------------------

def brief_path(brief_id):
    return os.path.join(BRIEFS_DIR, brief_id + ".json")


def load_brief(brief_id):
    p = brief_path(brief_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_brief(brief):
    p = brief_path(brief["brief_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(brief))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def all_briefs():
    out = []
    for name in sorted(os.listdir(BRIEFS_DIR)):
        if name.endswith(".json"):
            with open(os.path.join(BRIEFS_DIR, name), "rb") as f:
                out.append(json.loads(f.read().decode("utf-8")))
    return out


def lawyer_path(bar_number):
    safe = "".join(c if c.isalnum() or c in "-_" else "_"
                   for c in bar_number)
    return os.path.join(LAWYERS_DIR, safe + ".json")


def load_lawyer(bar_number):
    p = lawyer_path(bar_number)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_lawyer(rec):
    p = lawyer_path(rec["bar_number"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(rec))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def append_pair(fields, side_a, side_b):
    a = CHAIN.append(dict(fields, side=side_a))
    b = CHAIN.append(dict(fields, side=side_b))
    return a, b


def lawyer_grades(bar_number):
    grades = []
    for e in CHAIN.entries():
        if e.get("kind") == "grade_pair" and e.get("side") == "service":
            if e.get("bar_number") == bar_number:
                grades.append({
                    "brief_id": e["crossing_id"],
                    "matter_class": e["matter_class"],
                    "mechanical": e["mechanical"],
                    "ts": e["ts"],
                })
    return grades


def eligibility(bar_number, matter_class):
    """Computed from the receipted record, per the offer policy."""
    grades = [g for g in lawyer_grades(bar_number)
              if g["matter_class"] == matter_class]
    if not grades:
        return {"status": "ELIGIBLE", "scope_note": "UNPROVEN",
                "graded": 0, "fails": 0}
    window = grades[-10:]
    fails = sum(1 for g in window if g["mechanical"] == "FAIL")
    unresolved_recent = False
    recent = grades[-3:]
    for i, g in enumerate(recent):
        if g["mechanical"] == "FAIL":
            later_all = grades[grades.index(g) + 1:]
            if not any(x["mechanical"] == "PASS" for x in later_all):
                unresolved_recent = True
    status = "ELIGIBLE"
    if fails >= 2 or unresolved_recent:
        status = "CURE_REQUIRED"
    return {"status": status, "scope_note": "PROVEN" if grades else
            "UNPROVEN", "graded": len(grades), "fails": fails,
            "unresolved_recent_fail": unresolved_recent}


def token_role(brief, token):
    """Capabilities are secrets issued once at a crossing; the chain
    records only the SHA-256 commitment. Roles bind a capability to
    the side that earned it (client / lawyer), which is what makes
    release-state document access enforceable."""
    if not token:
        return None
    commit = sha256_hex(str(token).encode("utf-8"))
    return brief.get("capability_roles", {}).get(commit)


def token_ok(brief, token):
    return token_role(brief, token) is not None


def issue_capability(brief, role):
    token = secrets.token_hex(32)
    commit = sha256_hex(token.encode("utf-8"))
    brief.setdefault("capability_commitments", []).append(commit)
    brief.setdefault("capability_roles", {})[commit] = role
    return token, commit


def brief_state(brief_id):
    brief = load_brief(brief_id)
    if brief is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == brief_id]
    ok, div = CHAIN.verify()
    return {
        "brief_id": brief_id,
        "state": brief["state"],
        "matter_class": brief["matter_class"],
        "jurisdiction": brief["jurisdiction"],
        "fee_cents": brief["fee_cents"],
        "deadline_utc": brief["deadline_utc"],
        "deposit": brief["deposit"],
        "claim": brief["claim"],
        "delivery": brief["delivery"],
        "grade": brief["grade"],
        "settlement": brief["settlement"],
        "packet": brief.get("packet"),
        "evaluation": brief.get("evaluation"),
        "evaluations_issued": len(brief.get("evaluations") or []),
        "milestones": brief.get("milestones"),
        "incomplete_milestones": brief.get(
            "status_incomplete_milestones"),
        "dispositions": brief.get("dispositions"),
        "funded_amount_cents": brief.get("funded_amount_cents"),
        "calculated_fee_cents": brief.get("calculated_fee_cents"),
        "disbursed_cents": brief.get("disbursed_cents", 0),
        "account_id": brief.get("account_id"),
        "entries": entries,
        "chain_verdict": "MATCH" if ok else "MISMATCH",
        "terminal_anchor": CHAIN.head_hash(),
    }


# ----------------------------------------------------------------
# Crossings
# ----------------------------------------------------------------

def do_enroll(body):
    """The binding ceremony: bar identity <-> pay account, recorded.
    The pay account must match the lawyer -- the account holder is
    the lawyer, or a firm account bound on this record by explicit
    attestation. Re-enrollment is a new binding crossing (version
    increments); it never edits history."""
    lawyer = body.get("lawyer") or {}
    pay = body.get("pay_account") or {}
    name = str(lawyer.get("name", "")).strip()
    bar = str(lawyer.get("bar_number", "")).strip()
    jur = str(lawyer.get("jurisdiction", "")).strip()
    holder = str(pay.get("holder_name", "")).strip()
    account_ref = str(pay.get("account_ref", "")).strip()
    kind = str(pay.get("kind", "lawyer")).strip()
    firm_attested = body.get("firm_attested") is True
    checks = [
        ("fields_present", bool(name and bar and jur and holder
                                and account_ref)),
        ("payee_matches_lawyer",
         holder == name or (kind == "firm" and firm_attested)),
    ]
    failed = [n for n, ok in checks if not ok]
    disposition = "ALLOW" if not failed else "NON-ALLOW"
    cap_token = cap_commit = None
    with LOCK:
        existing = load_lawyer(bar) if bar else None
        version = (existing or {}).get("binding_version", 0) + 1 \
            if not failed else (existing or {}).get(
                "binding_version", 0)
        fields = {
            "kind": "enrollment_pair", "crossing_id": bar or "unknown",
            "ts": now_iso(), "disposition": disposition,
            "failed_predicate": failed[0] if failed else None,
            "failed_predicates": failed,
            "lawyer_name": name, "bar_number": bar,
            "jurisdiction": jur, "payee_holder": holder,
            "payee_kind": kind,
            "account_ref_hash": sha256_hex(
                account_ref.encode("utf-8")) if account_ref else None,
            "binding_version": version,
            "capability_commitment": None,
        }
        if not failed:
            cap_token = secrets.token_hex(32)
            cap_commit = sha256_hex(cap_token.encode("utf-8"))
            fields["capability_commitment"] = cap_commit
        a, b = append_pair(fields, "lawyer", "service")
        if not failed:
            save_lawyer({
                "bar_number": bar, "name": name, "jurisdiction": jur,
                "payee": {"holder_name": holder, "kind": kind,
                          "account_ref_hash": fields[
                              "account_ref_hash"],
                          "account_last4": account_ref[-4:]},
                "binding_version": version, "ts": fields["ts"],
                "capability_commitments": [cap_commit],
            })
    return (201 if not failed else 422), {
        "bar_number": bar, "disposition": disposition,
        "capability_token": cap_token,
        "failed_predicate": failed[0] if failed else None,
        "binding_version": version if not failed else None,
        "enrollment_pair": {"lawyer": a, "service": b}}


def do_post(body):
    scope = str(body.get("scope_summary", "")).strip()
    fee = body.get("fee_cents")
    deadline = str(body.get("deadline_utc", ""))
    matter_class = str(body.get("matter_class", ""))
    jurisdiction = str(body.get("jurisdiction", "")).strip()
    elements = body.get("required_elements") or []
    rail = str(body.get("rail", ""))
    dl = parse_iso(deadline)
    scope_l = scope.lower()
    checks = [
        ("scope_present", bool(scope)),
        ("fee_positive", isinstance(fee, int) and fee > 0),
        ("deadline_in_future", dl is not None and dl > now_dt()),
        ("matter_class_valid", matter_class in OFFER["classes"]),
        ("jurisdiction_present", bool(jurisdiction)),
        ("required_elements_nonempty",
         isinstance(elements, list) and len(elements) > 0),
        ("no_confidence_markers",
         not any(m in scope_l for m in CONFIDENCE_MARKERS)),
        ("rail_valid", rail in OFFER["rails"]),
    ]
    failed = [n for n, ok in checks if not ok]
    disposition = "ALLOW" if not failed else "NON-ALLOW"
    with LOCK:
        seq_hint = len(CHAIN)
        brief_id = "LB-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "scope": scope, "ts": now_iso(), "seq": seq_hint,
                "fee": fee}))[:8].upper())
        brief = {
            "brief_id": brief_id,
            "ts_posted": now_iso(),
            "client_ref": str(body.get("client_ref", "client")),
            "matter_class": matter_class,
            "jurisdiction": jurisdiction,
            "scope_summary": scope,
            "fee_cents": fee,
            "deadline_utc": deadline,
            "required_elements": elements,
            "deliverable_spec": str(body.get("deliverable_spec", "")),
            "rubric": str(body.get("rubric", "")),
            "deposit": {"rail": rail, "state": "UNVERIFIED",
                        "ref_hash": None, "amount_cents": fee},
            "state": "REJECTED" if failed else "AWAITING_DEPOSIT",
            "claim": None,
            "delivery": None,
            "grade": None,
            "settlement": None,
            "capability_commitments": [],
            "capability_roles": {},
            "documents": [],
            "packet": {"members": [], "sealed": False,
                       "packet_sha256": None, "addenda": []},
            "mail_forwards": [],
        }
        # Evaluation + liquidity fields (design 01). The
        # deliverable spec may arrive as a dict carrying its own
        # acceptance test and milestones; milestones may also be
        # a top-level member. None of this gates posting.
        spec_in = body.get("deliverable_spec")
        if isinstance(spec_in, dict):
            brief["deliverable_spec"] = str(spec_in.get("text", ""))
            brief["acceptance_test"] = str(
                spec_in.get("acceptance_test", ""))
            if not body.get("milestones"):
                body["milestones"] = spec_in.get("milestones")
        else:
            brief["acceptance_test"] = str(
                body.get("acceptance_test", ""))
        brief["milestones"] = normalize_milestones(
            body.get("milestones"))
        brief["account_id"] = str(body.get("account_id", "")) or None
        funded_in = body.get("funded_amount_cents",
                             body.get("funding_cents"))
        brief["funded_amount_cents"] = funded_in if isinstance(
            funded_in, int) and funded_in > 0 else fee
        brief["submitter_input_cents"] = body.get(
            "submitter_input_cents", brief["funded_amount_cents"])
        brief["dispositions"] = []
        brief["disbursed_cents"] = 0
        brief["claim_history"] = []
        brief["status_incomplete_milestones"] = [
            {"id": m["id"],
             "required_reviewer_class": m["required_reviewer_class"]}
            for m in brief["milestones"]]
        issue_evaluation(brief, "posting")
        cap_token = cap_commit = None
        if not failed:
            # The packet's first member is the instructional data:
            # the spec the work will be produced AND graded against,
            # deposited into escrow before the posting is chained.
            instructions = canonical({
                "brief_id": brief_id, "matter_class": matter_class,
                "jurisdiction": jurisdiction,
                "scope_summary": scope,
                "required_elements": elements,
                "deliverable_spec": brief["deliverable_spec"],
                "rubric": brief["rubric"],
                "deadline_utc": deadline, "fee_cents": fee})
            dep = escrow_deposit(brief_id, "instructions",
                                 "instructions.json", instructions,
                                 ["client"])
            if dep is None:
                return 502, {"error": "document escrow unavailable; "
                                      "posting failed closed"}
            rec = {"doc_id": "DOC-%s" % dep["sha256"][:10].upper(),
                   "kind": "instructions",
                   "filename": "instructions.json",
                   "sha256": dep["sha256"], "bytes": dep["bytes"],
                   "escrow_ref": dep["escrow_ref"],
                   "released_to": ["client"], "ts": now_iso()}
            brief["documents"].append(rec)
            brief["packet"]["members"].append({
                "doc_id": rec["doc_id"], "kind": "instructions",
                "sha256": rec["sha256"], "bytes": rec["bytes"],
                "escrow_ref": rec["escrow_ref"]})
            dfields = {
                "kind": "document_pair", "crossing_id": brief_id,
                "ts": now_iso(), "doc_id": rec["doc_id"],
                "role": "instructions", "sha256": rec["sha256"],
                "escrow_ref": rec["escrow_ref"],
                "bytes": rec["bytes"]}
            append_pair(dfields, "client", "service")
            cap_token, cap_commit = issue_capability(brief, "client")
        fields = {
            "kind": "posting_pair", "crossing_id": brief_id,
            "ts": brief["ts_posted"], "disposition": disposition,
            "failed_predicate": failed[0] if failed else None,
            "failed_predicates": failed,
            "matter_class": matter_class, "jurisdiction": jurisdiction,
            "fee_cents": fee, "deadline_utc": deadline,
            "scope_sha256": sha256_hex(scope.encode("utf-8")),
            "capability_commitment": cap_commit,
        }
        a, b = append_pair(fields, "client", "service")
        save_brief(brief)
    return (201 if not failed else 422), {
        "brief_id": brief_id, "disposition": disposition,
        "capability_token": cap_token,
        "failed_predicate": failed[0] if failed else None,
        "state": brief["state"],
        "posting_pair": {"client": a, "service": b},
        "evaluation": brief.get("evaluation"),
        "calculated_fee_cents": brief.get("calculated_fee_cents"),
        "funded_amount_cents": brief.get("funded_amount_cents"),
        "next": "verify the escrow deposit via POST /deposit to open "
                "the brief for claims"}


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


def _lb_notify_entry(ref_field, ref, stage, state, email_sha=None):
    fields = {"kind": "notification", ref_field: ref,
              "ts": now_iso(), "stage": stage,
              "delivery_state": state}
    if email_sha:
        fields["email_sha256"] = email_sha
    return append_pair(fields, "service", "client")


def _lb_email_fee(ref_field, ref, email_sha):
    return append_pair(
        {"kind": "email_fee", ref_field: ref, "ts": now_iso(),
         "fee_cents": EMAIL_FEE_CENTS, "email_sha256": email_sha},
        "client", "service")


def do_deposit(body):
    brief_id = str(body.get("brief_id", ""))
    rail_ref = str(body.get("rail_ref", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        if brief["state"] != "AWAITING_DEPOSIT":
            return 409, {"error": "deposit not open in this state",
                         "state": brief["state"]}
        if not rail_ref:
            return 422, {"error": "rail_ref required"}
        brief["deposit"]["state"] = "VERIFIED"
        brief["deposit"]["ref_hash"] = sha256_hex(
            rail_ref.encode("utf-8"))
        brief["state"] = "OPEN"
        cap_token, cap_commit = issue_capability(brief, "client")
        fields = {
            "kind": "deposit_pair", "crossing_id": brief_id,
            "ts": now_iso(), "rail": brief["deposit"]["rail"],
            "amount_cents": brief["fee_cents"],
            "ref_hash": brief["deposit"]["ref_hash"],
            "deposit_state": "VERIFIED",
            "capability_commitment": cap_commit,
        }
        a, b = append_pair(fields, "client", "service")
        esc = create_escrow(brief)
        brief["escrow_id"] = esc["escrow_id"]
        issue_evaluation(brief, "deposit_verified")
        save_brief(brief)
    notify_block = None
    notify_email = str(body.get("notify_email", "") or "").strip()
    if _valid_email(notify_email):
        # The funded receipt goes to the submitter's permanent
        # source; the address rests with the mailer, bound to
        # this brief's gate -- its completion disposition --
        # and is destroyed at that gate. The brief's segment
        # maintains the notification entries.
        text = ("Your Legal Briefs matter " + brief_id +
                " is funded.\nState: OPEN -- escrow " +
                esc["escrow_id"] + "\nDeposit pair:\nclient " +
                a["hash"] + "\nservice " + b["hash"] +
                "\nFull record: "
                "https://legal-briefs.stegverse.com/board/" +
                brief_id +
                "\nYou will receive a final notice when the work "
                "completes; the address you gave is then "
                "destroyed, as recorded in the chain.")
        r = notify_call("/holds", {
            "to": notify_email, "gate_ref": brief_id,
            "stage": "funded",
            "subject": "Funded -- Legal Briefs " + brief_id,
            "body": text})
        did = r.get("delivery_id")
        nstate = r.get("state", "UNREACHABLE")
        esha = sha256_hex(notify_email.encode("utf-8"))
        with LOCK:
            b2 = load_brief(brief_id)
            if b2 is not None:
                b2["notify_delivery_id"] = did
                b2["email_fee_cents"] = EMAIL_FEE_CENTS
                save_brief(b2)
            _lb_email_fee("brief_id", brief_id, esha)
            _lb_notify_entry("brief_id", brief_id, "funded",
                             nstate, esha)
        notify_block = {"delivery_id": did,
                        "email_fee_cents": EMAIL_FEE_CENTS,
                        "funded_state": nstate}
    return 200, {"brief_id": brief_id, "state": "OPEN",
                 "escrow_id": esc["escrow_id"],
                 "evaluation": brief.get("evaluation"),
                 "capability_token": cap_token,
                 "email_notification": notify_block,
                 "deposit_pair": {"client": a, "service": b}}


def do_claim(body):
    brief_id = str(body.get("brief_id", ""))
    lawyer = body.get("lawyer") or {}
    name = str(lawyer.get("name", "")).strip()
    bar = str(lawyer.get("bar_number", "")).strip()
    jur = str(lawyer.get("jurisdiction", "")).strip()
    cure = bool(body.get("cure", False))
    fee_block = body.get("claim_fee") or {}
    fee_amount = fee_block.get("amount_cents")
    fee_rail = str(fee_block.get("rail", ""))
    fee_ref = str(fee_block.get("rail_ref", ""))
    payer = str(fee_block.get("payer_name", "")).strip()
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        enrollment = load_lawyer(bar) if bar else None
        elig = eligibility(bar, brief["matter_class"]) if bar else \
            {"status": "UNKNOWN"}
        checks = [
            ("brief_open", brief["state"] == "OPEN"),
            ("claim_before_deadline",
             parse_iso(brief["deadline_utc"]) is not None and
             parse_iso(brief["deadline_utc"]) > now_dt()),
            ("license_fields_present", bool(name and bar and jur)),
            ("enrolled", enrollment is not None),
            ("identity_matches_enrollment",
             enrollment is not None and
             enrollment["name"] == name and
             enrollment["jurisdiction"] == jur),
            ("claim_fee_paid",
             fee_amount == CLAIM_FEE_CENTS and
             fee_rail in OFFER["rails"] and bool(fee_ref)),
            ("payer_matches_bar_record",
             enrollment is not None and
             payer == enrollment["payee"]["holder_name"]),
            ("jurisdiction_match", jur == brief["jurisdiction"]),
            ("matter_class_eligible",
             elig["status"] == "ELIGIBLE" or
             (elig["status"] == "CURE_REQUIRED" and cure)),
            ("conflicts_attested",
             body.get("conflicts_attested") is True),
            ("capacity_attested", body.get("capacity_attested") is True),
        ]
        failed = [n for n, ok in checks if not ok]
        disposition = "ALLOW" if not failed else "NON-ALLOW"
        cap_token = cap_commit = None
        packet_sha = None
        if not failed:
            cap_token, cap_commit = issue_capability(brief, "lawyer")
            # Seal the packet: instructions + matter documents as
            # they stand at the claim. The seal hash binds the claim
            # pair to the exact bytes the lawyer receives.
            members = [m for m in brief["packet"]["members"]]
            manifest = {"brief_id": brief_id, "sealed_ts": now_iso(),
                        "members": members}
            packet_sha = sha256_hex(canonical(manifest))
            brief["packet"]["sealed"] = True
            brief["packet"]["packet_sha256"] = packet_sha
            brief["packet"]["manifest"] = manifest
            # The claim transition releases the packet to the lawyer.
            for doc in brief["documents"]:
                if doc["kind"] in ("instructions", "matter"):
                    if escrow_release(doc["escrow_ref"], "lawyer"):
                        if "lawyer" not in doc["released_to"]:
                            doc["released_to"].append("lawyer")
        fields = {
            "kind": "claim_pair", "crossing_id": brief_id,
            "ts": now_iso(), "disposition": disposition,
            "failed_predicate": failed[0] if failed else None,
            "failed_predicates": failed,
            "lawyer_name": name, "bar_number": bar,
            "jurisdiction": jur, "cure_claim": cure,
            "eligibility_at_claim": elig["status"],
            "claim_fee_amount_cents": fee_amount,
            "claim_fee_ref_hash": sha256_hex(
                fee_ref.encode("utf-8")) if fee_ref else None,
            "payer_name": payer or None,
            "payee_holder": (enrollment or {}).get(
                "payee", {}).get("holder_name"),
            "packet_sha256": packet_sha,
            "capability_commitment": cap_commit,
        }
        a, b = append_pair(fields, "lawyer", "service")
        if not failed:
            brief["state"] = "CLAIMED"
            brief["claim"] = {
                "lawyer_name": name, "bar_number": bar,
                "jurisdiction": jur, "ts": fields["ts"],
                "cure_claim": cure,
                "claim_fee": {"amount_cents": fee_amount,
                              "rail": fee_rail,
                              "ref_hash": fields["claim_fee_ref_hash"],
                              "payer_name": payer},
                "packet_sha256": packet_sha,
                # Fee terms are accepted when work is taken
                # (design section 3): the claim records them.
                "terms_accepted_at_claim": {
                    "calculated_fee_cents": brief.get(
                        "calculated_fee_cents"),
                    "funded_amount_cents": brief.get(
                        "funded_amount_cents"),
                    "claim_fee_cents": CLAIM_FEE_CENTS,
                    "service_fee": {
                        "flat_cents": PRICING["service_flat_cents"],
                        "risk_rate": PRICING["service_risk_rate"]},
                    "ts": fields["ts"]}}
            issue_evaluation(brief, "claim")
        save_brief(brief)
    return (201 if disposition == "ALLOW" else 422), {
        "brief_id": brief_id, "disposition": disposition,
        "capability_token": cap_token,
        "failed_predicate": failed[0] if failed else None,
        "packet_sha256": packet_sha,
        "claim_pair": {"lawyer": a, "service": b}}


def do_upload(body):
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    kind = str(body.get("kind", "matter"))
    filename = str(body.get("filename", "document.bin"))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        if not token_ok(brief, token):
            return 403, {"error": "capability token not recognized "
                                  "for this brief"}
        if brief["state"] not in ("OPEN", "CLAIMED"):
            return 409, {"error": "documents flow in OPEN or CLAIMED",
                         "state": brief["state"]}
        try:
            data = base64.b64decode(body.get("document_b64", ""),
                                    validate=True)
        except Exception:
            return 422, {"error": "document not decodable"}
        if not data:
            return 422, {"error": "empty document"}
        released_to = ["client"]
        if brief["state"] == "CLAIMED":
            released_to.append("lawyer")
        dep = escrow_deposit(brief_id, "matter", filename, data,
                             released_to)
        if dep is None:
            return 502, {"error": "document escrow unavailable"}
        rec = {"doc_id": "DOC-%s" % dep["sha256"][:10].upper(),
               "kind": kind, "filename": filename,
               "sha256": dep["sha256"], "bytes": dep["bytes"],
               "escrow_ref": dep["escrow_ref"],
               "released_to": released_to, "ts": now_iso()}
        brief["documents"].append(rec)
        addendum = None
        if brief["packet"].get("sealed"):
            addendum = {"doc_id": rec["doc_id"],
                        "sha256": rec["sha256"], "ts": rec["ts"]}
            brief["packet"].setdefault("addenda", []).append(addendum)
        else:
            brief["packet"]["members"].append({
                "doc_id": rec["doc_id"], "kind": "matter",
                "sha256": rec["sha256"], "bytes": rec["bytes"],
                "escrow_ref": rec["escrow_ref"]})
        fields = {
            "kind": "document_pair", "crossing_id": brief_id,
            "ts": rec["ts"], "doc_id": rec["doc_id"], "role": "matter",
            "sha256": rec["sha256"], "escrow_ref": rec["escrow_ref"],
            "bytes": rec["bytes"], "packet_addendum": bool(addendum)}
        append_pair(fields, "client", "service")
        save_brief(brief)
    return 201, {"brief_id": brief_id, "document": rec}


def do_deliver(body):
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    elements_present = body.get("elements_present") or []
    reviewer_pass = body.get("reviewer_pass")
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        if brief["state"] != "CLAIMED":
            return 409, {"error": "delivery requires a claimed brief",
                         "state": brief["state"]}
        if not token_ok(brief, token):
            return 403, {"error": "capability token not recognized "
                                  "for this brief"}
        try:
            data = base64.b64decode(body.get("document_b64", ""),
                                    validate=True)
        except Exception:
            return 422, {"error": "document not decodable"}
        if not data:
            return 422, {"error": "empty deliverable"}
        dep = escrow_deposit(brief_id, "deliverable",
                             str(body.get("filename", "deliverable")),
                             data, ["lawyer"])
        if dep is None:
            return 502, {"error": "document escrow unavailable"}
        # The grader reads in escrow, under grant; custody never
        # moves for grading. The read verifies the held bytes.
        held = escrow_read(dep["escrow_ref"], "grade")
        if held is None or sha256_hex(held) != dep["sha256"]:
            return 502, {"error": "escrow grade-read failed"}
        doc_sha = dep["sha256"]
        doc_id = "DOC-%s" % doc_sha[:10].upper()
        brief["documents"].append({
            "doc_id": doc_id, "kind": "deliverable",
            "filename": str(body.get("filename", "deliverable")),
            "sha256": doc_sha, "bytes": dep["bytes"],
            "escrow_ref": dep["escrow_ref"],
            "released_to": ["lawyer"], "ts": now_iso()})
        dfields = {
            "kind": "document_pair", "crossing_id": brief_id,
            "ts": now_iso(), "doc_id": doc_id, "role": "deliverable",
            "sha256": doc_sha, "escrow_ref": dep["escrow_ref"],
            "bytes": dep["bytes"], "packet_addendum": False}
        append_pair(dfields, "lawyer", "service")
        dl = parse_iso(brief["deadline_utc"])
        on_time = dl is not None and now_dt() <= dl
        missing = [e for e in brief["required_elements"]
                   if e not in elements_present]
        failed_elements = list(missing)
        if not on_time:
            failed_elements.append("deadline_met")
        if brief["claim"].get("cure_claim") and reviewer_pass is not True:
            failed_elements.append("reviewer_confirmation")
        mechanical = "PASS" if not failed_elements else "FAIL"
        brief["delivery"] = {"doc_sha256": doc_sha, "ts": now_iso(),
                             "on_time": on_time}
        brief["grade"] = {"mechanical": mechanical,
                          "failed_elements": failed_elements,
                          "ts": now_iso()}
        gfields = {
            "kind": "grade_pair", "crossing_id": brief_id,
            "ts": now_iso(), "bar_number": brief["claim"]["bar_number"],
            "matter_class": brief["matter_class"],
            "mechanical": mechanical,
            "failed_elements": failed_elements,
            "deliverable_sha256": doc_sha, "on_time": on_time,
        }
        ga, gb = append_pair(gfields, "service", "lawyer")
        if mechanical == "PASS":
            brief["state"] = "SETTLEMENT_PENDING"
            brief["settlement"] = {
                "state": "RELEASE_PENDING",
                "amount_cents": brief["fee_cents"],
                "ts": now_iso(),
                "note": "release INTENT recorded on mechanical PASS; "
                        "RELEASED is earned only by a confirmed, "
                        "payee-matched settlement receipt via POST "
                        "/settle-confirm"}
            pfields = {
                "kind": "payment_pair", "crossing_id": brief_id,
                "ts": now_iso(), "settlement_state": "RELEASE_PENDING",
                "amount_cents": brief["fee_cents"],
                "bar_number": brief["claim"]["bar_number"],
            }
            pa, pb = append_pair(pfields, "service", "lawyer")
        else:
            brief["state"] = "SETTLEMENT_PENDING"
            brief["settlement"] = {
                "state": "RETURN_PENDING",
                "amount_cents": brief["fee_cents"],
                "ts": now_iso(),
                "note": "refund INTENT recorded on mechanical FAIL; "
                        "RETURNED is earned only by a confirmed "
                        "return-to-source receipt via POST "
                        "/settle-confirm; the failing grade stands "
                        "on the lawyer's record"}
            pfields = {
                "kind": "payment_pair", "crossing_id": brief_id,
                "ts": now_iso(), "settlement_state": "RETURN_PENDING",
                "amount_cents": brief["fee_cents"],
                "bar_number": brief["claim"]["bar_number"],
            }
            pa, pb = append_pair(pfields, "service", "client")
        issue_evaluation(brief, "delivery_graded")
        save_brief(brief)
        elig_after = eligibility(brief["claim"]["bar_number"],
                                 brief["matter_class"])
    resp = {"brief_id": brief_id, "grade": brief["grade"],
            "state": brief["state"], "settlement": brief["settlement"],
            "grade_pair": {"service": ga, "lawyer": gb},
            "payment_pair": {"service": pa, "lawyer_or_client": pb},
            "eligibility_after": elig_after}
    return 200, resp


def do_settle_confirm(body):
    """The settlement confirmation crossing. A pending release
    becomes RELEASED only against a confirmed settlement receipt
    whose destination is the claiming lawyer's bound pay account
    (payee_match). A pending return becomes RETURNED only against
    a receipt returning the funds to their source (return_to_
    source: the refund destination hash must equal the deposit's
    reference hash). A mismatch is a receipted NON-ALLOW pair --
    the refusal itself stands on the record."""
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    rail_ref = str(body.get("rail_ref", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        if not token_ok(brief, token):
            return 403, {"error": "capability token not recognized "
                                  "for this brief"}
        st = (brief.get("settlement") or {}).get("state")
        if st not in ("RELEASE_PENDING", "RETURN_PENDING"):
            return 409, {"error": "no pending settlement",
                         "settlement_state": st}
        if not rail_ref:
            return 422, {"error": "rail_ref required (the confirmed "
                                  "settlement receipt)"}
        failed_predicate = None
        extra = {}
        if st == "RELEASE_PENDING":
            enrollment = load_lawyer(brief["claim"]["bar_number"])
            payee_ref = str(body.get("payee_account_ref", ""))
            payee_hash = sha256_hex(payee_ref.encode("utf-8")) \
                if payee_ref else None
            if enrollment is None or payee_hash != \
                    enrollment["payee"]["account_ref_hash"]:
                failed_predicate = "payee_match"
            extra = {"payee_match": failed_predicate is None,
                     "payee_ref_hash": payee_hash,
                     "payee_holder": (enrollment or {}).get(
                         "payee", {}).get("holder_name")}
        else:
            refund_to = str(body.get("refund_to_ref", ""))
            refund_hash = sha256_hex(refund_to.encode("utf-8")) \
                if refund_to else None
            if refund_hash != brief["deposit"]["ref_hash"]:
                failed_predicate = "return_to_source"
            extra = {"return_to_source": failed_predicate is None,
                     "refund_to_hash": refund_hash}
        if failed_predicate:
            fields = {
                "kind": "settlement_pair", "crossing_id": brief_id,
                "ts": now_iso(), "disposition": "NON-ALLOW",
                "failed_predicate": failed_predicate,
                "settlement_state": st,
                "amount_cents": brief["fee_cents"], **extra}
            a, b = append_pair(fields, "service", "client")
            return 422, {"brief_id": brief_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed_predicate,
                         "settlement_state": st,
                         "settlement_pair": {"service": a,
                                             "client": b}}
        final = "RELEASED" if st == "RELEASE_PENDING" else "RETURNED"
        brief["settlement"]["state"] = final
        brief["settlement"]["ref_hash"] = sha256_hex(
            rail_ref.encode("utf-8"))
        brief["settlement"]["confirmed_ts"] = now_iso()
        brief["settlement"].update(extra)
        brief["state"] = "SETTLED" if final == "RELEASED" else \
            "RETURNED"
        # The settlement transition releases the deliverable in
        # escrow: to the client on RELEASED, back to the lawyer
        # on RETURNED. Custody moves only here.
        for doc in brief["documents"]:
            if doc["kind"] == "deliverable":
                party = "client" if final == "RELEASED" else "lawyer"
                if escrow_release(doc["escrow_ref"], party):
                    if party not in doc["released_to"]:
                        doc["released_to"].append(party)
        fields = {
            "kind": "settlement_pair", "crossing_id": brief_id,
            "ts": now_iso(), "disposition": "ALLOW",
            "settlement_state": final,
            "amount_cents": brief["fee_cents"],
            "ref_hash": brief["settlement"]["ref_hash"], **extra}
        a, b = append_pair(fields, "service", "client")
        issue_evaluation(brief, "settlement_" + final.lower())
        save_brief(brief)
    return 200, {"brief_id": brief_id, "settlement_state": final,
                 "state": brief["state"],
                 "settlement_pair": {"service": a, "client": b}}


def do_mail_forward(body):
    """Forward the exact receipted document of a brief to Mailed.
    The bytes are read out of document escrow under the client's
    grant; the bytes that cross are the bytes whose SHA-256 stands
    in this board's record; the forward pair binds the brief, the
    document hash, and the Mailed crossing ID."""
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    doc_id = str(body.get("doc_id", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        if token_role(brief, token) != "client":
            return 403, {"error": "mail-forward is a client act on "
                                  "this brief"}
        rec = next((d for d in brief["documents"]
                    if d["doc_id"] == doc_id), None)
        if rec is None:
            return 404, {"error": "unknown document for this brief"}
        if rec["kind"] == "deliverable" and \
                (brief.get("settlement") or {}).get("state") != \
                "RELEASED":
            return 409, {"error": "deliverable crosses to print only "
                                  "after RELEASED"}
        data = escrow_read(rec["escrow_ref"], "client")
        if data is None:
            return 502, {"error": "escrow read denied or unavailable"}
        if sha256_hex(data) != rec["sha256"]:
            return 500, {"error": "escrow document hash mismatch"}
    order = {
        "document_b64": base64.b64encode(data).decode(),
        "document_name": rec["filename"],
        "sender": body.get("sender"),
        "recipient": body.get("recipient"),
        "mail_class": str(body.get("mail_class", "letter")),
        "rail": str(body.get("rail", "usdc")),
        # Mailed GEN 02: the claim act carries the acceptable-use
        # acceptance, and the order must bind a quote Mailed priced
        # from the exact bytes -- quote first, then order.
        "aup_accepted": True,
    }

    def mail_post(path, payload):
        req = urllib.request.Request(
            MAIL_URL + path, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read().decode("utf-8")), None
            except Exception:
                return {}, None
        except Exception as e:
            return None, e

    qresp, qerr = mail_post("/quote", {
        "document_b64": order["document_b64"],
        "document_name": order["document_name"],
        "mail_class": order["mail_class"],
        "rail": order["rail"]})
    if qerr is not None:
        return 502, {"error": "mailed unreachable", "detail": str(qerr)}
    if not qresp.get("quote_id"):
        return 422, {"mailed_disposition": "NON-ALLOW",
                     "failed_predicate": "quote_bound",
                     "mailed": qresp}
    order["quote_id"] = qresp["quote_id"]
    mresp, merr = mail_post("/order", order)
    if merr is not None:
        return 502, {"error": "mailed unreachable", "detail": str(merr)}
    if mresp.get("disposition") != "ALLOW":
        return 422, {"mailed_disposition": "NON-ALLOW",
                     "failed_predicate": mresp.get("failed_predicate"),
                     "mailed": mresp}
    mailed_sha = mresp.get("document_sha256") or (
        mresp.get("receipt_pair", {}).get("customer", {})
        .get("document_sha256"))
    if mailed_sha != rec["sha256"]:
        return 502, {"error": "document hash changed in transit",
                     "expected": rec["sha256"],
                     "mailed": mailed_sha}
    mailed_id = mresp["crossing_id"]
    with LOCK:
        brief = load_brief(brief_id)
        fields = {
            "kind": "mail_forward_pair", "crossing_id": brief_id,
            "ts": now_iso(), "mailed_crossing_id": mailed_id,
            "doc_id": doc_id, "document_sha256": rec["sha256"],
            "mail_class": order["mail_class"],
        }
        a, b = append_pair(fields, "client", "service")
        brief.setdefault("mail_forwards", []).append({
            "mailed_crossing_id": mailed_id, "doc_id": doc_id,
            "ts": fields["ts"]})
        save_brief(brief)
    return 201, {"brief_id": brief_id,
                 "mailed_crossing_id": mailed_id,
                 "document_sha256": rec["sha256"],
                 "exact_bytes_crossed": True,
                 "mail_forward_pair": {"client": a, "service": b},
                 "mailed": mresp}


def doc_access(brief, doc, role):
    """Who may read a document's bytes, by role and release state.
    The escrow's released_to set is the custody backstop; this is
    the board's finer rule on top of it."""
    if role is None:
        return False
    if doc["kind"] in ("instructions", "matter"):
        if role == "client":
            return True
        return role == "lawyer" and brief["state"] not in (
            "OPEN", "AWAITING_DEPOSIT", "REJECTED")
    if doc["kind"] == "deliverable":
        if role == "lawyer":
            return True
        return role == "client" and \
            (brief.get("settlement") or {}).get("state") == "RELEASED"
    return False




def do_download(body):
    """Document download with the capability in the request BODY.
    GEN 03: capabilities never travel in URLs (the GEN 01/02 GET
    route put the token in the query string, where it lands in
    logs, history, and referers). Same role and release-state
    rules as the old route; only the transport changed."""
    brief_id = str(body.get("brief_id", ""))
    doc_id = str(body.get("document_id", ""))
    token = str(body.get("token", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        role = token_role(brief, token)
        if role is None:
            return 403, {"error": "capability token not recognized"}
        rec = next((d for d in brief["documents"]
                    if d["doc_id"] == doc_id), None)
        if rec is None:
            return 404, {"error": "unknown document"}
        if not doc_access(brief, rec, role):
            return 403, {"error": "document not released to this "
                                  "role yet"}
        data = escrow_read(rec["escrow_ref"], role)
        if data is None:
            return 502, {"error": "escrow read denied or "
                                  "unavailable"}
        fname = rec.get("filename") or doc_id
        return (200, data, "application/octet-stream",
                {"Content-Disposition":
                 'attachment; filename="%s"' % fname})


def do_reissue(body):
    """Capability rotation and recovery (GEN 03). A capability is
    re-issued only against the proof its crossing recorded: the
    current token (rotation), or -- for the client, whose token
    rides the deposit crossing -- the deposit's rail and reference
    (recovery of a lost token). The old commitment dies in the
    same act. Both outcomes are receipted pairs; a failed proof
    changes nothing."""
    brief_id = str(body.get("brief_id", ""))
    role = str(body.get("role", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        method = None
        if role in ("client", "lawyer") and body.get(
                "current_token") and token_role(
                brief, str(body["current_token"])) == role:
            method = "current_token"
        elif role == "client" and body.get("deposit_reference"):
            dep = brief.get("deposit") or {}
            if dep.get("state") == "VERIFIED" and dep.get(
                    "rail") == str(body.get("deposit_rail", "")) \
                    and dep.get("ref_hash") == sha256_hex(
                        str(body["deposit_reference"]).encode(
                            "utf-8")):
                method = "deposit_proof"
        failed = None if method else "capability_proof"
        new_token = None
        new_commit = None
        if not failed:
            old = [c for c, r in brief.get(
                "capability_roles", {}).items() if r == role]
            for c in old:
                del brief["capability_roles"][c]
            brief["capability_commitments"] = [
                c for c in brief.get("capability_commitments", [])
                if c not in old]
            new_token, new_commit = issue_capability(brief, role)
        side_a = role if role in ("client", "lawyer") else "holder"
        fields = {"kind": "capability_pair", "crossing_id": brief_id,
                  "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed, "role": role,
                  "method": method,
                  "capability_commitment": new_commit}
        a, b = append_pair(fields, side_a, "service")
        if not failed:
            save_brief(brief)
        resp = {"brief_id": brief_id, "role": role,
                "disposition": fields["disposition"],
                "failed_predicate": failed, "method": method,
                "capability_pair": {side_a: a, "service": b}}
        if not failed:
            resp["capability_token"] = new_token
        return (200 if not failed else 422), resp


def do_withdraw(body):
    """Poster withdrawal of an unclaimed brief (GEN 03). The
    client's capability authorizes it; the brief must still be
    OPEN. The deposit returns to its source through the ordinary
    settlement path: withdrawal sets RETURN_PENDING and
    /settle-confirm completes it against the return receipt
    (return_to_source). A claimed brief cannot be withdrawn --
    the claim is the lawyer's crossing, not the poster's."""
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        role = token_role(brief, token)
        checks = [("client_capability", role == "client"),
                  ("brief_unclaimed", brief["state"] == "OPEN")]
        failed = [n for n, ok in checks if not ok]
        fields = {"kind": "withdraw_pair", "crossing_id": brief_id,
                  "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed[0] if failed else None,
                  "failed_predicates": failed,
                  "from_state": brief["state"]}
        a, b = append_pair(fields, "client", "service")
        pair = {"client": a, "service": b}
        if failed:
            return 422, {"brief_id": brief_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "withdraw_pair": pair}
        brief["settlement"] = {
            "state": "RETURN_PENDING", "intent": "RETURN",
            "reason": "poster_withdrawal",
            "amount_cents": brief["fee_cents"], "ts": now_iso()}
        brief["state"] = "WITHDRAWAL_PENDING"
        issue_evaluation(brief, "withdrawal")
        save_brief(brief)
        return 200, {"brief_id": brief_id, "disposition": "ALLOW",
                     "state": "WITHDRAWAL_PENDING",
                     "settlement_state": "RETURN_PENDING",
                     "withdraw_pair": pair}


# ----------------------------------------------------------------
# Accounts, dispositions, milestone exit, board (design 01)
# ----------------------------------------------------------------

def do_account_create(body):
    client_ref = str(body.get("client_ref", "client")).strip() or \
        "client"
    with LOCK:
        seq_hint = len(CHAIN)
        account_id = "ACCT-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "client_ref": client_ref, "ts": now_iso(),
                "seq": seq_hint}))[:8].upper())
        token = secrets.token_hex(32)
        commit = sha256_hex(token.encode("utf-8"))
        acct = {"account_id": account_id, "client_ref": client_ref,
                "funds_cents": 0, "deposits": [], "withdrawals": [],
                "completed_dispositions": [], "escrow_fees_cents": 0,
                "capability_commitments": [commit],
                "created_ts": now_iso()}
        fields = {"kind": "account_pair", "crossing_id": account_id,
                  "ts": acct["created_ts"], "disposition": "ALLOW",
                  "client_ref": client_ref,
                  "capability_commitment": commit}
        a, b = append_pair(fields, "client", "service")
        save_account(acct)
    return 201, {"account_id": account_id,
                 "capability_token": token,
                 "account": account_view(acct),
                 "account_pair": {"client": a, "service": b}}


def do_account_deposit(body):
    """Stablecoin in at the boundary, recorded 1:1 into the native
    accounting unit. A deposit is funding: it adds FUNDS. It is
    not a balance and creates no escrow."""
    account_id = str(body.get("account_id", ""))
    rail = str(body.get("rail", ""))
    rail_ref = str(body.get("rail_ref", ""))
    amount = body.get("amount_cents")
    with LOCK:
        acct = load_account(account_id)
        if acct is None:
            return 404, {"error": "unknown account"}
        checks = [
            ("rail_valid", rail in ("usdc", "usdt", "card")),
            ("amount_positive", isinstance(amount, int)
             and amount > 0),
            ("rail_ref_present", bool(rail_ref)),
        ]
        failed = [n for n, ok in checks if not ok]
        fields = {"kind": "account_deposit_pair",
                  "crossing_id": account_id, "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed[0] if failed else None,
                  "rail": rail, "amount_cents": amount,
                  "native_units": amount if isinstance(amount, int)
                  else None, "conversion": "1:1",
                  "ref_hash": sha256_hex(rail_ref.encode("utf-8"))
                  if rail_ref else None}
        a, b = append_pair(fields, "client", "service")
        if failed:
            return 422, {"account_id": account_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "account_deposit_pair": {"client": a,
                                                  "service": b}}
        acct["funds_cents"] += amount
        acct["deposits"].append({
            "rail": rail, "amount_cents": amount,
            "ref_hash": fields["ref_hash"], "ts": fields["ts"]})
        save_account(acct)
    notify_block = None
    notify_email = str(body.get("notify_email", "") or "").strip()
    if _valid_email(notify_email):
        # An account deposit is its own gate: the funded receipt
        # is the complete notification, and the address is
        # destroyed in the same act.
        text = ("Your Legal Briefs account " + account_id +
                " is funded.\nAmount: $" +
                ("%.2f" % (amount / 100.0)) + " on rail " + rail +
                "\nDeposit pair:\nclient " + a["hash"] +
                "\nservice " + b["hash"] +
                "\nThis deposit completes its transaction. The "
                "email address you gave for this receipt is now "
                "destroyed, as recorded in the chain.")
        r = notify_call("/holds", {
            "to": notify_email, "gate_ref": account_id,
            "stage": "funded",
            "subject": "Funded -- Legal Briefs account " + account_id,
            "body": text})
        did = r.get("delivery_id")
        nstate = r.get("state", "UNREACHABLE")
        destroyed = False
        if did:
            rd = notify_call("/holds/%s/destroy" % did,
                             {"reason": "gate_complete"})
            destroyed = bool(rd.get("address_destroyed"))
        esha = sha256_hex(notify_email.encode("utf-8"))
        with LOCK:
            _lb_email_fee("account_id", account_id, esha)
            _lb_notify_entry("account_id", account_id, "funded",
                             nstate, esha)
            _lb_notify_entry("account_id", account_id, "complete",
                             "DESTROYED_AT_GATE")
        notify_block = {"delivery_id": did,
                        "email_fee_cents": EMAIL_FEE_CENTS,
                        "funded_state": nstate,
                        "address_destroyed": destroyed}
    return 200, {"account_id": account_id,
                 "account": account_view(acct),
                 "email_notification": notify_block,
                 "account_deposit_pair": {"client": a, "service": b}}


def do_account_withdraw(body):
    """Uncommitted funds are withdrawable at any time. The portion
    committed to claimed, in-progress work is reserved."""
    account_id = str(body.get("account_id", ""))
    token = str(body.get("token", ""))
    amount = body.get("amount_cents")
    rail = str(body.get("rail", "usdc"))
    with LOCK:
        acct = load_account(account_id)
        if acct is None:
            return 404, {"error": "unknown account"}
        view = account_view(acct)
        checks = [
            ("account_capability", account_token_ok(acct, token)),
            ("amount_positive", isinstance(amount, int)
             and amount > 0),
            ("funds_uncommitted", isinstance(amount, int)
             and amount <= view["withdrawable_cents"]),
        ]
        failed = [n for n, ok in checks if not ok]
        fields = {"kind": "account_withdraw_pair",
                  "crossing_id": account_id, "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed[0] if failed else None,
                  "amount_cents": amount, "rail": rail,
                  "committed_cents": view["committed_cents"]}
        a, b = append_pair(fields, "client", "service")
        if failed:
            return 422, {"account_id": account_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "account_withdraw_pair": {"client": a,
                                                   "service": b}}
        acct["funds_cents"] -= amount
        acct["withdrawals"].append({
            "amount_cents": amount, "rail": rail,
            "ts": fields["ts"]})
        save_account(acct)
    return 200, {"account_id": account_id,
                 "account": account_view(acct),
                 "account_withdraw_pair": {"client": a, "service": b}}


# ---------------- service payments (one payment system) --------
# A service-payment entry is the ledger's minimal cross-service
# accounting type: a service (e.g. Mailed) records an itemized
# OBLIGATION against an operations account when a cost-bearing
# event occurs on that service, and records its SETTLEMENT when
# the edge payment has happened on the service's own existing
# operator path. The ledger moves no money: external USD /
# USDC / USDT are debited only when a payment is needed, at the
# edges (just-in-time); the ledger entry is the internal fact.
# Itemization lives at internal resolution; the recording
# service's customer still sees exactly one price.

def _find_obligation(acct, obligation_id=None, service=None,
                     external_ref=None):
    for o in acct.get("service_obligations", []):
        if obligation_id and o.get("obligation_id") == obligation_id:
            return o
        if service and external_ref and \
                o.get("service") == service and \
                o.get("external_ref") == external_ref:
            return o
    return None


def do_service_payment(body):
    """Record an itemized service-payment obligation against an
    account. Funding is read at transaction time: if the
    account's uncommitted funds cover the obligation it records
    FUNDED (and reserves the amount); otherwise it records
    UNFUNDED -- visible in the account view, never as paid.
    Recording is idempotent per (service, external_ref)."""
    account_id = str(body.get("account_id", ""))
    service = str(body.get("service", "")).strip()
    external_ref = str(body.get("external_ref", "")).strip()
    items = body.get("items")
    obligation = body.get("obligation_cents")
    with LOCK:
        acct = load_account(account_id)
        if acct is None:
            return 404, {"error": "unknown account"}
        obligations = acct.setdefault("service_obligations", [])
        if service and external_ref:
            existing = _find_obligation(
                acct, service=service, external_ref=external_ref)
            if existing is not None:
                return 200, {
                    "obligation_id": existing["obligation_id"],
                    "account_id": account_id,
                    "obligation": existing,
                    "idempotent_replay": True,
                    "account": account_view(acct)}
        items_ok = isinstance(items, list) and len(items) > 0 and \
            all(isinstance(i, dict)
                and isinstance(i.get("label"), str)
                and bool(i["label"].strip())
                and isinstance(i.get("amount_cents"), int)
                and not isinstance(i.get("amount_cents"), bool)
                and i["amount_cents"] >= 0 for i in items)
        items_total = sum(i["amount_cents"] for i in items) \
            if items_ok else None
        checks = [
            ("service_present", bool(service)),
            ("external_ref_present", bool(external_ref)),
            ("items_valid", items_ok),
            ("obligation_valid",
             isinstance(obligation, int)
             and not isinstance(obligation, bool)
             and obligation >= 0
             and items_total is not None
             and obligation <= items_total),
        ]
        failed = [n for n, ok in checks if not ok]
        if failed:
            fields = {"kind": "service_payment_pair",
                      "crossing_id": account_id, "ts": now_iso(),
                      "disposition": "NON-ALLOW",
                      "failed_predicate": failed[0],
                      "service": service or None,
                      "external_ref": external_ref or None}
            a, b = append_pair(fields, "service", "platform")
            return 422, {"account_id": account_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "service_payment_pair": {"service": a,
                                                  "platform": b}}
        view = account_view(acct)
        funding_status = "FUNDED" \
            if obligation <= view["withdrawable_cents"] \
            else "UNFUNDED"
        seq_hint = len(CHAIN)
        obligation_id = "SPAY-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "account": account_id, "service": service,
                "ref": external_ref, "ts": now_iso(),
                "seq": seq_hint}))[:8].upper())
        record = {
            "obligation_id": obligation_id,
            "account_id": account_id,
            "service": service,
            "external_ref": external_ref,
            "items": items,
            "items_total_cents": items_total,
            "obligation_cents": obligation,
            "funding_status": funding_status,
            "status": "RECORDED",
            "ts": now_iso(),
            "settled_ts": None,
            "settlement_ref_hash": None,
        }
        fields = {"kind": "service_payment_pair",
                  "crossing_id": obligation_id,
                  "account_id": account_id, "ts": record["ts"],
                  "disposition": "ALLOW",
                  "service": service,
                  "external_ref": external_ref,
                  "items": items,
                  "items_total_cents": items_total,
                  "obligation_cents": obligation,
                  "funding_status": funding_status}
        a, b = append_pair(fields, "service", "platform")
        obligations.append(record)
        save_account(acct)
    return 201, {"obligation_id": obligation_id,
                 "account_id": account_id,
                 "obligation": record,
                 "account": account_view(acct),
                 "service_payment_pair": {"service": a,
                                          "platform": b}}


def do_service_payment_settle(body):
    """Record the settlement of a service-payment obligation:
    the edge payment has happened on the recording service's
    own operator path; the ledger records the fact. A FUNDED
    obligation draws its amount from the account's funds at
    settlement; an UNFUNDED obligation settles with no draw --
    its record keeps the UNFUNDED funding status, so the
    account view never shows it as having been paid from
    funds it did not have."""
    account_id = str(body.get("account_id", ""))
    obligation_id = str(body.get("obligation_id", "")).strip()
    service = str(body.get("service", "")).strip()
    external_ref = str(body.get("external_ref", "")).strip()
    settlement_ref = str(body.get("settlement_ref", ""))
    with LOCK:
        acct = load_account(account_id)
        if acct is None:
            return 404, {"error": "unknown account"}
        target = _find_obligation(
            acct, obligation_id=obligation_id or None,
            service=service or None,
            external_ref=external_ref or None)
        if target is None:
            return 404, {"error": "unknown obligation"}
        ref_hash = sha256_hex(settlement_ref.encode("utf-8")) \
            if settlement_ref else None
        if target["status"] == "SETTLED":
            if ref_hash and \
                    ref_hash == target.get("settlement_ref_hash"):
                return 200, {
                    "obligation_id": target["obligation_id"],
                    "account_id": account_id,
                    "obligation": target,
                    "idempotent_replay": True,
                    "account": account_view(acct)}
            return 409, {"error": "obligation already settled",
                         "failed_predicate": "already_settled",
                         "obligation_id": target["obligation_id"]}
        if not settlement_ref:
            return 422, {"error": "settlement_ref required",
                         "failed_predicate": "settlement_ref_present"}
        target["status"] = "SETTLED"
        target["settled_ts"] = now_iso()
        target["settlement_ref_hash"] = ref_hash
        drawn = 0
        shortfall = 0
        if target["funding_status"] == "FUNDED":
            drawn = min(target["obligation_cents"],
                        acct["funds_cents"])
            shortfall = target["obligation_cents"] - drawn
            acct["funds_cents"] -= drawn
        fields = {"kind": "service_payment_settled_pair",
                  "crossing_id": target["obligation_id"],
                  "account_id": account_id,
                  "ts": target["settled_ts"],
                  "disposition": "ALLOW",
                  "service": target["service"],
                  "external_ref": target["external_ref"],
                  "obligation_cents": target["obligation_cents"],
                  "funding_status": target["funding_status"],
                  "funds_drawn_cents": drawn,
                  "funds_shortfall_cents": shortfall,
                  "settlement_ref_hash": ref_hash}
        a, b = append_pair(fields, "service", "platform")
        save_account(acct)
    return 200, {"obligation_id": target["obligation_id"],
                 "account_id": account_id,
                 "obligation": target,
                 "account": account_view(acct),
                 "service_payment_settled_pair": {"service": a,
                                                  "platform": b}}


# ----------------------------------------------------------------
# Vendors + remittances (the remittance rule, design addendum
# 2026-11-25 17:26-17:34 CST). The internal unit is the operative
# accounting layer between customer payment and vendor
# settlement. REMITTANCE FIRES ON VENDOR CONFIRMATION -- a
# receipted transition -- never on the customer's payment and
# never on a schedule. The system pays the vendor IN THE ASSET
# THE VENDOR ACCEPTS, drawn from treasury holdings, converting
# only the gap and only at the confirmation moment (CONVERT-v1).
# Vendor capability -- accepted assets and networks,
# confirmation practice -- is ENROLLMENT DATA and a SELECTION
# FACTOR: remittance cost per vendor route is computed and
# visible at internal resolution, and a vendor who accepts the
# held asset carries a conversion-cost line of zero.
#
# The layer INSTRUCTS and RECEIPTS; it does not move money.
# Remittance execution is operator-performed (wire / ACH /
# on-chain transfer) and recorded here by reference, exactly as
# service-payment settlement records the edge payment that
# happened on the recording service's own operator path. The
# treasury's legal structure (custody, money transmission,
# trust accounting) is counsel's subject, named in the design
# and not resolved by this code.
# ----------------------------------------------------------------

VENDORS_DIR = os.path.join(STATE, "vendors")
REMITTANCES_DIR = os.path.join(STATE, "remittances")
RATES_PATH = os.path.join(STATE, "remittance_rates.json")
os.makedirs(VENDORS_DIR, exist_ok=True)
os.makedirs(REMITTANCES_DIR, exist_ok=True)

REMIT_VERSION = "CONVERT-v1"
REMIT_ASSETS = ("USD", "USDC", "USDT")


def _safe_id(raw):
    return "".join(c if c.isalnum() or c in "-_" else "_"
                   for c in str(raw))


def vendor_path(vendor_id):
    return os.path.join(VENDORS_DIR, _safe_id(vendor_id) + ".json")


def load_vendor(vendor_id):
    if not vendor_id:
        return None
    p = vendor_path(vendor_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_vendor(rec):
    p = vendor_path(rec["vendor_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(rec))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def all_vendors():
    out = []
    for name in sorted(os.listdir(VENDORS_DIR)):
        if name.endswith(".json"):
            with open(os.path.join(VENDORS_DIR, name), "rb") as f:
                out.append(json.loads(f.read().decode("utf-8")))
    return out


def remittance_path(remittance_id):
    return os.path.join(REMITTANCES_DIR,
                        _safe_id(remittance_id) + ".json")


def load_remittance(remittance_id):
    if not remittance_id:
        return None
    p = remittance_path(remittance_id)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_remittance(rec):
    p = remittance_path(rec["remittance_id"])
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(rec))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def all_remittances():
    out = []
    for name in sorted(os.listdir(REMITTANCES_DIR)):
        if name.endswith(".json"):
            with open(os.path.join(REMITTANCES_DIR, name),
                      "rb") as f:
                out.append(json.loads(f.read().decode("utf-8")))
    return out


def load_rates():
    if not os.path.exists(RATES_PATH):
        return []
    with open(RATES_PATH, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def save_rates(rates):
    tmp = RATES_PATH + ".tmp"
    with open(tmp, "wb") as f:
        f.write(canonical(rates))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, RATES_PATH)


def latest_rate(rates, from_asset, to_asset):
    """The most recent operator-quoted rate record for a pair,
    or None. CONVERT-v1 has no market feed: an unquoted pair
    has no rate, and the function says so rather than inventing
    one."""
    for rec in reversed(rates):
        if rec.get("from_asset") == from_asset and \
                rec.get("to_asset") == to_asset:
            return rec
    return None


def find_obligation_anywhere(obligation_id):
    """Locate a service-payment obligation by id across all
    accounts. Returns (account, obligation) or (None, None)."""
    if not obligation_id:
        return None, None
    for name in sorted(os.listdir(ACCOUNTS_DIR)):
        if not name.endswith(".json"):
            continue
        acct = load_account(name[:-len(".json")])
        if acct is None:
            continue
        ob = _find_obligation(acct, obligation_id=obligation_id)
        if ob is not None:
            return acct, ob
    return None, None


def _network_cost_cents(asset, entry):
    """Estimated network/remittance cost, in cents, for paying
    in `asset` under the vendor's accepted-asset entry. A cost
    declared on the vendor record (operator-declared, e.g. a
    wire fee) wins. Otherwise the known schedule: USDC moves
    for under one cent in ordinary conditions (the Mailed
    terms figures) -- 0 at cent resolution; USDT on Tron burns
    about 6.4 TRX (~$2.00) to a wallet that already holds USDT
    (terms figures) -- 200. USD wire/ACH with no declared cost
    records 0 and says so in the basis."""
    if entry is not None:
        declared = entry.get("cost_cents")
        if isinstance(declared, int) and \
                not isinstance(declared, bool) and declared >= 0:
            return declared, "operator_declared_on_vendor_record"
    if asset == "USDC":
        return 0, "schedule_usdc_sub_cent_terms_figures"
    if asset == "USDT":
        return 200, "schedule_usdt_tron_terms_figures"
    return 0, "usd_cost_not_operator_declared_zero_recorded"


def convert_v1(amount_cents, held_asset, vendor, rates):
    """CONVERT-v1 -- the remittance instruction as a fixed,
    versioned function over declared data. Inputs: the
    obligation amount (cents, in the held asset's terms), the
    asset the treasury holds against the obligation, the
    vendor's enrolled accepted_assets, and the operator-quoted
    rate records. v1 converts from the asset held against the
    obligation; holdings beyond it are recorded on the
    remittance for the treasury view and do not change the
    route. Selection, in order:
      (a) the vendor accepts the held asset -> pay in it;
          conversion_cost is zero by construction;
      (b) the vendor accepts another asset with an
          operator-quoted rate from the held asset -> convert
          the full amount at that rate; the conversion is
          recorded as its own ledger entry at freeze time;
      (c) the vendor accepts USD -> pay USD at par, the
          conversion marked as a par assumption with no
          operator quote behind it.
    Returns the instruction dict, or None when no route
    exists. Amounts round to the nearest cent."""
    accepted = vendor.get("accepted_assets", [])

    def entry_for(asset):
        for e in accepted:
            if e.get("asset") == asset:
                return e
        return None

    base = {"function_version": REMIT_VERSION,
            "held_asset": held_asset,
            "held_amount_cents": amount_cents,
            "rates_basis": "operator-quoted rate records only; "
                           "CONVERT-v1 has no market feed"}
    entry = entry_for(held_asset)
    if entry is not None:
        nc, basis = _network_cost_cents(held_asset, entry)
        return dict(base, branch="held_asset", pay_asset=held_asset,
                    pay_network=entry.get("network"),
                    pay_amount_cents=amount_cents,
                    conversion=None, conversion_cost_cents=0,
                    network_cost_cents=nc, network_cost_basis=basis,
                    total_remittance_cost_cents=nc)
    for entry in accepted:
        target = entry.get("asset")
        if target == held_asset:
            continue
        rate = latest_rate(rates, held_asset, target)
        if rate is None:
            continue
        pay = int(round(amount_cents * rate["rate"]))
        ccost = amount_cents - pay
        nc, basis = _network_cost_cents(target, entry)
        conv = {"pair": "%s/%s" % (held_asset, target),
                "rate": rate["rate"], "rate_id": rate["rate_id"],
                "rate_source": rate["source"],
                "from_asset": held_asset, "to_asset": target,
                "from_amount_cents": amount_cents,
                "to_amount_cents": pay,
                "conversion_cost_cents": ccost}
        return dict(base, branch="conversion", pay_asset=target,
                    pay_network=entry.get("network"),
                    pay_amount_cents=pay, conversion=conv,
                    conversion_cost_cents=ccost,
                    network_cost_cents=nc, network_cost_basis=basis,
                    total_remittance_cost_cents=ccost + nc)
    entry = entry_for("USD")
    if entry is not None:
        nc, basis = _network_cost_cents("USD", entry)
        conv = {"pair": "%s/USD" % held_asset, "rate": 1.0,
                "rate_id": None,
                "rate_source": "par_assumption_no_operator_quote",
                "from_asset": held_asset, "to_asset": "USD",
                "from_amount_cents": amount_cents,
                "to_amount_cents": amount_cents,
                "conversion_cost_cents": 0}
        return dict(base, branch="usd_par", pay_asset="USD",
                    pay_network=entry.get("network"),
                    pay_amount_cents=amount_cents, conversion=conv,
                    conversion_cost_cents=0,
                    network_cost_cents=nc, network_cost_basis=basis,
                    total_remittance_cost_cents=nc)
    return None


def remittance_cost(vendor_id, amount_cents, held_asset):
    """The SELECTION FACTOR as a read: the CONVERT-v1 route
    cost for a vendor at an amount and held asset, computed
    before any obligation exists, so vendors can be compared
    on evidence. A read receipts nothing."""
    vendor = load_vendor(vendor_id)
    if vendor is None:
        return 404, {"error": "unknown vendor"}
    checks = [
        ("amount_valid", isinstance(amount_cents, int)
         and not isinstance(amount_cents, bool)
         and amount_cents >= 0),
        ("held_asset_valid", held_asset in REMIT_ASSETS),
    ]
    failed = [n for n, ok in checks if not ok]
    if failed:
        return 422, {"error": "route cannot be priced",
                     "failed_predicate": failed[0]}
    instr = convert_v1(amount_cents, held_asset, vendor,
                       load_rates())
    if instr is None:
        return 422, {"error": "no conversion route",
                     "failed_predicate": "no_conversion_route",
                     "vendor_id": vendor_id}
    return 200, {"vendor_id": vendor_id,
                 "amount_cents": amount_cents,
                 "held_asset": held_asset,
                 "instruction": instr,
                 "total_remittance_cost_cents":
                     instr["total_remittance_cost_cents"]}


def _accepted_assets_ok(accepted):
    if not isinstance(accepted, list) or not accepted:
        return False
    for e in accepted:
        if not isinstance(e, dict):
            return False
        if e.get("asset") not in REMIT_ASSETS:
            return False
        if "network" in e and not isinstance(e.get("network"), str):
            return False
        if "cost_cents" in e:
            c = e.get("cost_cents")
            if not isinstance(c, int) or isinstance(c, bool) \
                    or c < 0:
                return False
    return True


def do_vendor_create(body):
    """Enroll a vendor. The record is enrollment data supplied
    by the operator -- accepted assets, networks, confirmation
    practice -- and the system invents none of it."""
    name = str(body.get("name", "")).strip()
    kind = str(body.get("kind", "")).strip()
    accepted = body.get("accepted_assets")
    confirmation = str(body.get("confirmation", "")).strip()
    status = str(body.get("status", "ACTIVE")).strip() or "ACTIVE"
    given_id = str(body.get("vendor_id", "")).strip()
    with LOCK:
        checks = [
            ("name_present", bool(name)),
            ("kind_present", bool(kind)),
            ("accepted_assets_valid", _accepted_assets_ok(accepted)),
            ("confirmation_present", bool(confirmation)),
        ]
        failed = [n for n, ok in checks if not ok]
        if given_id and load_vendor(given_id) is not None:
            failed.append("vendor_id_taken")
        if failed:
            fields = {"kind": "vendor_pair",
                      "crossing_id": given_id or "UNASSIGNED",
                      "ts": now_iso(), "disposition": "NON-ALLOW",
                      "failed_predicate": failed[0],
                      "vendor_id": given_id or None,
                      "name": name or None}
            a, b = append_pair(fields, "service", "platform")
            code = 409 if failed[0] == "vendor_id_taken" else 422
            return code, {"disposition": "NON-ALLOW",
                          "failed_predicate": failed[0],
                          "vendor_pair": {"service": a,
                                          "platform": b}}
        if given_id:
            vendor_id = given_id
        else:
            seq = 0
            for v in all_vendors():
                m = re.match(r"^V-(\d+)$", v.get("vendor_id", ""))
                if m:
                    seq = max(seq, int(m.group(1)))
            vendor_id = "V-%04d" % (seq + 1)
        record = {"vendor_id": vendor_id, "name": name,
                  "kind": kind, "accepted_assets": accepted,
                  "confirmation": confirmation, "status": status,
                  "ts": now_iso()}
        fields = {"kind": "vendor_pair", "crossing_id": vendor_id,
                  "ts": record["ts"], "disposition": "ALLOW",
                  "vendor_id": vendor_id, "name": name,
                  "vendor_kind": kind,
                  "accepted_assets": accepted, "status": status}
        a, b = append_pair(fields, "service", "platform")
        save_vendor(record)
    return 201, {"vendor_id": vendor_id, "vendor": record,
                 "vendor_pair": {"service": a, "platform": b}}


def do_remittance_rate_create(body):
    """Record an operator-quoted rate. Rates are records with
    provenance (source, ts, id) that CONVERT-v1 references --
    never a live market feed, and the record says so."""
    pair = str(body.get("pair", "")).strip().upper()
    rate = body.get("rate")
    source = str(body.get("source", "operator")).strip() \
        or "operator"
    parts = pair.split("/")
    pair_ok = len(parts) == 2 and parts[0] in REMIT_ASSETS \
        and parts[1] in REMIT_ASSETS and parts[0] != parts[1]
    rate_ok = (isinstance(rate, (int, float))
               and not isinstance(rate, bool) and rate > 0)
    with LOCK:
        checks = [("pair_valid", pair_ok), ("rate_valid", rate_ok)]
        failed = [n for n, ok in checks if not ok]
        if failed:
            fields = {"kind": "remittance_rate_pair",
                      "crossing_id": pair or "UNASSIGNED",
                      "ts": now_iso(), "disposition": "NON-ALLOW",
                      "failed_predicate": failed[0],
                      "pair": pair or None}
            a, b = append_pair(fields, "service", "platform")
            return 422, {"disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "remittance_rate_pair": {"service": a,
                                                  "platform": b}}
        rates = load_rates()
        seq_hint = len(CHAIN)
        rate_id = "RATE-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "pair": pair, "rate": rate, "ts": now_iso(),
                "seq": seq_hint}))[:8].upper())
        record = {"rate_id": rate_id, "pair": pair,
                  "from_asset": parts[0], "to_asset": parts[1],
                  "rate": rate, "source": source, "ts": now_iso()}
        fields = {"kind": "remittance_rate_pair",
                  "crossing_id": rate_id, "ts": record["ts"],
                  "disposition": "ALLOW", "pair": pair,
                  "rate": rate, "source": source}
        a, b = append_pair(fields, "service", "platform")
        rates.append(record)
        save_rates(rates)
    return 201, {"rate_id": rate_id, "rate": record,
                 "remittance_rate_pair": {"service": a,
                                          "platform": b}}


def do_remittance_create(body):
    """Create a remittance against a service-payment
    obligation. The CONVERT-v1 instruction is computed as a
    PREVIEW at current operator-quoted rates; nothing moves,
    nothing freezes. State: AWAITING_VENDOR_CONFIRMATION --
    remittance fires on the vendor's confirmation, never on
    creation."""
    obligation_id = str(body.get("obligation_id", "")).strip()
    vendor_id = str(body.get("vendor_id", "")).strip()
    held_asset = str(body.get("held_asset", "")).strip().upper()
    held_network = str(body.get("held_network", "")).strip() \
        or None
    holdings = body.get("holdings")
    if not isinstance(holdings, list) or not holdings:
        holdings = [held_asset] if held_asset else []
    with LOCK:
        vendor = load_vendor(vendor_id)
        if vendor is None:
            return 404, {"error": "unknown vendor"}
        acct, ob = find_obligation_anywhere(obligation_id)
        if ob is None:
            return 404, {"error": "unknown obligation"}
        for rem in all_remittances():
            if rem.get("obligation_id") == obligation_id:
                if rem.get("vendor_id") == vendor_id:
                    return 200, {
                        "remittance_id": rem["remittance_id"],
                        "remittance": rem,
                        "idempotent_replay": True}
                fields = {"kind": "remittance_pair",
                          "crossing_id": rem["remittance_id"],
                          "ts": now_iso(),
                          "disposition": "NON-ALLOW",
                          "failed_predicate": "remittance_exists",
                          "obligation_id": obligation_id,
                          "vendor_id": vendor_id}
                a, b = append_pair(fields, "service", "platform")
                return 409, {"error": "a remittance already "
                                      "exists for this obligation",
                             "failed_predicate": "remittance_exists",
                             "remittance_id": rem["remittance_id"],
                             "remittance_pair": {"service": a,
                                                 "platform": b}}
        checks = [
            ("held_asset_valid", held_asset in REMIT_ASSETS),
            ("obligation_unsettled", ob.get("status") != "SETTLED"),
        ]
        failed = [n for n, ok in checks if not ok]
        instr = None
        if not failed:
            instr = convert_v1(ob["obligation_cents"], held_asset,
                               vendor, load_rates())
            if instr is None:
                failed = ["no_conversion_route"]
        if failed:
            fields = {"kind": "remittance_pair",
                      "crossing_id": obligation_id,
                      "ts": now_iso(), "disposition": "NON-ALLOW",
                      "failed_predicate": failed[0],
                      "obligation_id": obligation_id,
                      "vendor_id": vendor_id,
                      "held_asset": held_asset or None}
            a, b = append_pair(fields, "service", "platform")
            code = 409 if failed[0] == "obligation_unsettled" \
                else 422
            return code, {"disposition": "NON-ALLOW",
                          "failed_predicate": failed[0],
                          "obligation_id": obligation_id,
                          "remittance_pair": {"service": a,
                                              "platform": b}}
        seq_hint = len(CHAIN)
        remittance_id = "REMIT-%06d-%s" % (
            seq_hint // 2 + 1,
            sha256_hex(canonical({
                "obligation": obligation_id, "vendor": vendor_id,
                "ts": now_iso(), "seq": seq_hint}))[:8].upper())
        record = {
            "remittance_id": remittance_id,
            "obligation_id": obligation_id,
            "account_id": acct["account_id"],
            "vendor_id": vendor_id,
            "held_asset": held_asset,
            "held_network": held_network,
            "holdings": holdings,
            "amount_cents": ob["obligation_cents"],
            "state": "AWAITING_VENDOR_CONFIRMATION",
            "preview_instruction": instr,
            "frozen_instruction": None,
            "confirmation_ref_hash": None,
            "remittance_ref_hash": None,
            "conversion_entry_hash": None,
            "ts": now_iso(), "confirmed_ts": None,
            "settled_ts": None,
        }
        fields = {"kind": "remittance_pair",
                  "crossing_id": remittance_id, "ts": record["ts"],
                  "disposition": "ALLOW",
                  "remittance_id": remittance_id,
                  "obligation_id": obligation_id,
                  "account_id": acct["account_id"],
                  "vendor_id": vendor_id,
                  "held_asset": held_asset,
                  "amount_cents": ob["obligation_cents"],
                  "branch": instr["branch"],
                  "pay_asset": instr["pay_asset"],
                  "pay_amount_cents": instr["pay_amount_cents"],
                  "total_remittance_cost_cents":
                      instr["total_remittance_cost_cents"]}
        a, b = append_pair(fields, "service", "platform")
        save_remittance(record)
    return 201, {"remittance_id": remittance_id,
                 "remittance": record, "instruction": instr,
                 "remittance_pair": {"service": a, "platform": b}}


def do_remittance_confirm(remittance_id, body):
    """The vendor's confirmation receipts -- the transition
    remittance fires on. The CONVERT-v1 instruction is computed
    at this moment and FREEZES (asset, amount, rate): a later
    rate record does not reach back into a frozen instruction.
    A conversion, when the frozen branch carries one, is
    recorded as its own ledger entry here."""
    confirmation_ref = str(body.get("confirmation_ref", ""))
    with LOCK:
        rem = load_remittance(remittance_id)
        if rem is None:
            return 404, {"error": "unknown remittance"}
        ref_hash = sha256_hex(confirmation_ref.encode("utf-8")) \
            if confirmation_ref else None

        def refuse(code, predicate):
            fields = {"kind": "remittance_confirmed_pair",
                      "crossing_id": remittance_id, "ts": now_iso(),
                      "disposition": "NON-ALLOW",
                      "failed_predicate": predicate,
                      "remittance_id": remittance_id,
                      "state": rem["state"]}
            a, b = append_pair(fields, "service", "platform")
            return code, {"error": predicate,
                          "failed_predicate": predicate,
                          "remittance_id": remittance_id,
                          "state": rem["state"],
                          "remittance_confirmed_pair":
                              {"service": a, "platform": b}}

        if rem["state"] == "CONFIRMED":
            if ref_hash and \
                    ref_hash == rem.get("confirmation_ref_hash"):
                return 200, {"remittance_id": remittance_id,
                             "remittance": rem,
                             "idempotent_replay": True}
            return refuse(409, "already_confirmed")
        if rem["state"] != "AWAITING_VENDOR_CONFIRMATION":
            return refuse(409, "wrong_state")
        if not confirmation_ref:
            return refuse(422, "confirmation_ref_present")
        vendor = load_vendor(rem["vendor_id"])
        frozen = convert_v1(rem["amount_cents"], rem["held_asset"],
                            vendor, load_rates()) \
            if vendor is not None else None
        if frozen is None:
            return refuse(422, "no_conversion_route")
        conv_pair = None
        conv = frozen.get("conversion")
        if conv:
            cfields = {"kind": "conversion_pair",
                       "crossing_id": remittance_id,
                       "ts": now_iso(), "disposition": "ALLOW",
                       "remittance_id": remittance_id,
                       "obligation_id": rem["obligation_id"],
                       "pair": conv["pair"], "rate": conv["rate"],
                       "rate_id": conv["rate_id"],
                       "rate_source": conv["rate_source"],
                       "from_asset": conv["from_asset"],
                       "to_asset": conv["to_asset"],
                       "from_amount_cents":
                           conv["from_amount_cents"],
                       "to_amount_cents": conv["to_amount_cents"],
                       "conversion_cost_cents":
                           conv["conversion_cost_cents"]}
            ca, cb = append_pair(cfields, "service", "platform")
            conv_pair = {"service": ca, "platform": cb}
            rem["conversion_entry_hash"] = ca["hash"]
        rem["frozen_instruction"] = frozen
        rem["state"] = "CONFIRMED"
        rem["confirmed_ts"] = now_iso()
        rem["confirmation_ref_hash"] = ref_hash
        fields = {"kind": "remittance_confirmed_pair",
                  "crossing_id": remittance_id,
                  "ts": rem["confirmed_ts"], "disposition": "ALLOW",
                  "remittance_id": remittance_id,
                  "obligation_id": rem["obligation_id"],
                  "vendor_id": rem["vendor_id"],
                  "branch": frozen["branch"],
                  "pay_asset": frozen["pay_asset"],
                  "pay_amount_cents": frozen["pay_amount_cents"],
                  "conversion_cost_cents":
                      frozen["conversion_cost_cents"],
                  "total_remittance_cost_cents":
                      frozen["total_remittance_cost_cents"],
                  "confirmation_ref_hash": ref_hash,
                  "conversion_entry_hash":
                      rem["conversion_entry_hash"]}
        a, b = append_pair(fields, "service", "platform")
        save_remittance(rem)
    return 200, {"remittance_id": remittance_id, "remittance": rem,
                 "frozen_instruction": frozen,
                 "conversion_pair": conv_pair,
                 "remittance_confirmed_pair": {"service": a,
                                               "platform": b}}


def do_remittance_settle(remittance_id, body):
    """Record the executed remittance by reference (tx hash /
    ACH ref / operator ref) and settle the linked obligation
    through the existing service-payments settle path. The
    obligation's record is annotated with the frozen pay asset
    and amount: it settles at the converted amount, not the
    held amount, when a conversion froze."""
    remittance_ref = str(body.get("remittance_ref", ""))
    with LOCK:
        rem = load_remittance(remittance_id)
        if rem is None:
            return 404, {"error": "unknown remittance"}
        ref_hash = sha256_hex(remittance_ref.encode("utf-8")) \
            if remittance_ref else None

        def refuse(code, predicate):
            fields = {"kind": "remittance_settled_pair",
                      "crossing_id": remittance_id, "ts": now_iso(),
                      "disposition": "NON-ALLOW",
                      "failed_predicate": predicate,
                      "remittance_id": remittance_id,
                      "state": rem["state"]}
            a, b = append_pair(fields, "service", "platform")
            return code, {"error": predicate,
                          "failed_predicate": predicate,
                          "remittance_id": remittance_id,
                          "state": rem["state"],
                          "remittance_settled_pair":
                              {"service": a, "platform": b}}

        if rem["state"] == "SETTLED":
            if ref_hash and \
                    ref_hash == rem.get("remittance_ref_hash"):
                return 200, {"remittance_id": remittance_id,
                             "remittance": rem,
                             "idempotent_replay": True}
            return refuse(409, "already_settled")
        if rem["state"] != "CONFIRMED":
            return refuse(409, "vendor_confirmation_required")
        if not remittance_ref:
            return refuse(422, "remittance_ref_present")
        frozen = rem["frozen_instruction"]
        account_id = rem["account_id"]
        obligation_id = rem["obligation_id"]
    code, resp = do_service_payment_settle({
        "account_id": account_id, "obligation_id": obligation_id,
        "settlement_ref": remittance_ref})
    if code != 200:
        return code, resp
    with LOCK:
        rem = load_remittance(remittance_id)
        rem["state"] = "SETTLED"
        rem["settled_ts"] = now_iso()
        rem["remittance_ref_hash"] = ref_hash
        acct = load_account(account_id)
        if acct is not None:
            ob = _find_obligation(acct, obligation_id=obligation_id)
            if ob is not None:
                ob["remittance_id"] = remittance_id
                ob["settled_pay_asset"] = frozen["pay_asset"]
                ob["settled_pay_amount_cents"] = \
                    frozen["pay_amount_cents"]
                save_account(acct)
        fields = {"kind": "remittance_settled_pair",
                  "crossing_id": remittance_id,
                  "ts": rem["settled_ts"], "disposition": "ALLOW",
                  "remittance_id": remittance_id,
                  "obligation_id": obligation_id,
                  "account_id": account_id,
                  "vendor_id": rem["vendor_id"],
                  "pay_asset": frozen["pay_asset"],
                  "pay_amount_cents": frozen["pay_amount_cents"],
                  "remittance_ref_hash": ref_hash}
        a, b = append_pair(fields, "service", "platform")
        save_remittance(rem)
    return 200, {"remittance_id": remittance_id, "remittance": rem,
                 "obligation": resp.get("obligation"),
                 "account": resp.get("account"),
                 "remittance_settled_pair": {"service": a,
                                             "platform": b}}


def do_disposition(body):
    """A payable disposition against a matter: full completion,
    PARTIAL completion (priced from milestones met), or a
    DELIBERATION between counsel. Hard cap: cumulative
    dispositions never exceed the submitter's funded amount.
    Returned work is the reviewer's fee; the terms were accepted
    at claim. Refusals are receipted NON-ALLOW pairs."""
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    kind = str(body.get("kind", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        claim = brief.get("claim") or {}
        funded = brief.get("funded_amount_cents") or 0
        disbursed = brief.get("disbursed_cents", 0)
        milestone = None
        second = body.get("second_counsel") or {}
        second_bar = str(second.get("bar_number", "")).strip()
        amount = body.get("amount_cents")
        if not isinstance(amount, int):
            amount = None
        if kind == "partial":
            mid = str(body.get("milestone_id", ""))
            milestone = next(
                (m for m in brief.get("milestones") or []
                 if m["id"] == mid), None)
            if amount is None and milestone is not None:
                amount = milestone.get("amount_cents") or \
                    milestone_default_amount(brief)
        elif kind == "deliberation":
            if amount is None:
                amount = deliberation_default_amount(brief)
        elif kind == "completion":
            if amount is None:
                amount = max(0, min(
                    brief.get("calculated_fee_cents") or funded,
                    funded) - disbursed)
        checks = [
            ("brief_claimed", brief["state"] == "CLAIMED"),
            ("lawyer_capability", token_role(brief, token)
             == "lawyer"),
            ("kind_valid", kind in ("partial", "deliberation",
                                    "completion")),
            ("milestone_open", kind != "partial" or (
                milestone is not None
                and milestone["status"] == "INCOMPLETE")),
            ("second_counsel_enrolled", kind != "deliberation" or (
                bool(second_bar) and second_bar != claim.get(
                    "bar_number")
                and load_lawyer(second_bar) is not None)),
            ("amount_positive", isinstance(amount, int)
             and amount > 0),
            ("cap_not_exceeded", isinstance(amount, int)
             and disbursed + amount <= funded),
        ]
        failed = [n for n, ok in checks if not ok]
        fields = {"kind": "disposition_pair",
                  "crossing_id": brief_id, "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed[0] if failed else None,
                  "failed_predicates": failed,
                  "disposition_kind": kind,
                  "amount_cents": amount,
                  "milestone_id": milestone["id"] if milestone
                  else None,
                  "reviewer_bar": claim.get("bar_number"),
                  "second_counsel_bar": second_bar or None,
                  "funded_amount_cents": funded,
                  "disbursed_before_cents": disbursed}
        a, b = append_pair(fields, "lawyer", "service")
        pair = {"lawyer": a, "service": b}
        if failed:
            return 422, {"brief_id": brief_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "disposition_pair": pair}
        disp = {"disposition_id": "DISP-%s-%03d" % (
                    brief_id, len(brief.get("dispositions") or [])
                    + 1),
                "kind": kind, "amount_cents": amount,
                "milestone_id": milestone["id"] if milestone
                else None,
                "reviewer_bar": claim.get("bar_number"),
                "second_counsel_bar": second_bar or None,
                "fee_to": claim.get("bar_number"),
                "terms_accepted_at_claim": claim.get(
                    "terms_accepted_at_claim"),
                "ts": fields["ts"]}
        if kind == "completion":
            esc = load_escrow(brief_id)
            esc_amt = (esc or {}).get("amount_cents") or funded
            disp["service_fee_cents"] = PRICING[
                "service_flat_cents"] + int(round(
                    esc_amt * PRICING["service_risk_rate"]))
            disp["service_fee_note"] = (
                "charged on the transaction; never deducted from "
                "the lawyer's fee")
        brief.setdefault("dispositions", []).append(disp)
        brief["disbursed_cents"] = disbursed + amount
        if kind == "partial" and milestone is not None:
            milestone["status"] = "COMPLETE"
            milestone["completed_ts"] = fields["ts"]
            milestone["disposition_id"] = disp["disposition_id"]
        brief["status_incomplete_milestones"] = [
            {"id": m["id"],
             "required_reviewer_class": m["required_reviewer_class"]}
            for m in brief.get("milestones") or []
            if m["status"] != "COMPLETE"]
        if kind == "completion":
            brief["state"] = "WORK_COMPLETED"
            brief["work_completion"] = {
                "ts": fields["ts"],
                "total_disbursed_cents": brief["disbursed_cents"]}
            esc = load_escrow(brief_id)
            if esc is not None:
                esc["state"] = "DISBURSED"
                save_escrow(esc)
        acct_view = None
        if brief.get("account_id"):
            acct = load_account(brief["account_id"])
            if acct is not None:
                acct["funds_cents"] -= amount
                acct.setdefault("completed_dispositions", []).append(
                    {"brief_id": brief_id, "kind": kind,
                     "amount_cents": amount,
                     "disposition_id": disp["disposition_id"],
                     "ts": fields["ts"]})
                save_account(acct)
                acct_view = account_view(acct)
        issue_evaluation(brief, "disposition_" + kind)
        save_brief(brief)
    notify_block = None
    if kind == "completion" and brief.get("notify_delivery_id"):
        # The gate: the completion disposition is the brief's
        # terminal transition. The final notification fires and
        # the held address is destroyed at this crossing.
        did = brief["notify_delivery_id"]
        text = ("Your Legal Briefs matter " + brief_id +
                " is complete.\nTotal disbursed: $" +
                ("%.2f" % (brief["disbursed_cents"] / 100.0)) +
                "\nFull record: "
                "https://legal-briefs.stegverse.com/board/" +
                brief_id +
                "\nThis completes the transaction. The email "
                "address you gave for notifications is now "
                "destroyed, as recorded in the chain.")
        r = notify_call("/holds/%s/complete" % did, {
            "subject": "Complete -- Legal Briefs " + brief_id,
            "body": text})
        nstate = r.get("state", "UNREACHABLE")
        with LOCK:
            _lb_notify_entry("brief_id", brief_id, "complete",
                             nstate)
        notify_block = {"delivery_id": did, "stage": "complete",
                        "state": nstate,
                        "address_destroyed":
                            bool(r.get("address_destroyed"))}
    return 200, {"brief_id": brief_id, "disposition": "ALLOW",
                 "disposition_record": disp,
                 "disbursed_cents": brief["disbursed_cents"],
                 "funded_amount_cents": funded,
                 "state": brief["state"],
                 "evaluation": brief.get("evaluation"),
                 "account": acct_view,
                 "email_notification": notify_block,
                 "disposition_pair": pair}


def do_exit(body):
    """Milestone exit + re-queue (design section 4). Counsel who
    took a brief and cannot continue may exit ONLY at a milestone
    the brief has reached (a completed milestone). The brief
    returns to the queue OPEN; the INCOMPLETE MILESTONES ARE ITS
    STATUS, each with its required reviewer class."""
    brief_id = str(body.get("brief_id", ""))
    token = str(body.get("token", ""))
    exit_mid = str(body.get("milestone_id", ""))
    with LOCK:
        brief = load_brief(brief_id)
        if brief is None:
            return 404, {"error": "unknown brief"}
        completed = [m["id"] for m in brief.get("milestones") or []
                     if m["status"] == "COMPLETE"]
        checks = [
            ("brief_claimed", brief["state"] == "CLAIMED"),
            ("lawyer_capability", token_role(brief, token)
             == "lawyer"),
            ("milestone_exit_only", exit_mid in completed),
        ]
        failed = [n for n, ok in checks if not ok]
        fields = {"kind": "exit_pair", "crossing_id": brief_id,
                  "ts": now_iso(),
                  "disposition": "ALLOW" if not failed else
                  "NON-ALLOW",
                  "failed_predicate": failed[0] if failed else None,
                  "exit_milestone_id": exit_mid or None,
                  "exiting_bar": (brief.get("claim") or {}).get(
                      "bar_number")}
        a, b = append_pair(fields, "lawyer", "service")
        pair = {"lawyer": a, "service": b}
        if failed:
            return 422, {"brief_id": brief_id,
                         "disposition": "NON-ALLOW",
                         "failed_predicate": failed[0],
                         "exit_pair": pair}
        brief.setdefault("claim_history", []).append({
            "claim": brief.get("claim"), "exit_ts": fields["ts"],
            "exit_milestone_id": exit_mid,
            "disbursed_cents": brief.get("disbursed_cents", 0)})
        brief["claim"] = None
        brief["state"] = "OPEN"
        brief["status_incomplete_milestones"] = [
            {"id": m["id"],
             "required_reviewer_class": m["required_reviewer_class"]}
            for m in brief.get("milestones") or []
            if m["status"] != "COMPLETE"]
        issue_evaluation(brief, "milestone_exit_requeue")
        save_brief(brief)
    return 200, {"brief_id": brief_id, "disposition": "ALLOW",
                 "state": "OPEN",
                 "incomplete_milestones":
                 brief["status_incomplete_milestones"],
                 "evaluation": brief.get("evaluation"),
                 "exit_pair": pair}


def board_rows():
    """Status rows, computed from state at request time."""
    rows = []
    for b in all_briefs():
        if b["state"] in ("REJECTED", "WITHDRAWN"):
            continue
        funded = b.get("funded_amount_cents") or b.get(
            "fee_cents") or 0
        disbursed = b.get("disbursed_cents", 0)
        committed = (funded - disbursed) if b.get(
            "state") == "CLAIMED" else 0
        rows.append({
            "brief_id": b["brief_id"],
            "state": b["state"],
            "matter_class": b["matter_class"],
            "jurisdiction": b["jurisdiction"],
            "evaluation_grade": (b.get("evaluation") or {}).get(
                "grade"),
            "evaluation_score": (b.get("evaluation") or {}).get(
                "score"),
            "funded_cents": funded,
            "calculated_fee_cents": b.get("calculated_fee_cents"),
            "committed_cents": committed,
            "disbursed_cents": disbursed,
            "dispositions_to_date": len(b.get("dispositions")
                                        or []),
            "incomplete_milestones": b.get(
                "status_incomplete_milestones") or [],
            "receipt_chain": "/board/" + b["brief_id"]})
    return rows


def board_detail(brief_id):
    """The receipt-chain view of one request, RECOMPUTED at
    request time from the chain and the brief record. No stored
    per-brief page exists; this is a callable projection."""
    brief = load_brief(brief_id)
    if brief is None:
        return None
    entries = [e for e in CHAIN.entries()
               if e.get("crossing_id") == brief_id]
    ok, div = CHAIN.verify()
    esc = load_escrow(brief_id)
    return {
        "brief_id": brief_id,
        "recomputed_at": now_iso(),
        "state": brief["state"],
        "matter_class": brief["matter_class"],
        "jurisdiction": brief["jurisdiction"],
        "evaluation": brief.get("evaluation"),
        "evaluations": brief.get("evaluations"),
        "funded_amount_cents": brief.get("funded_amount_cents"),
        "calculated_fee_cents": brief.get("calculated_fee_cents"),
        "calculated_fee_breakdown": brief.get(
            "calculated_fee_breakdown"),
        "submitter_input_cents": brief.get("submitter_input_cents"),
        "disbursed_cents": brief.get("disbursed_cents", 0),
        "dispositions": brief.get("dispositions"),
        "milestones": brief.get("milestones"),
        "incomplete_milestones": brief.get(
            "status_incomplete_milestones"),
        "escrow": esc,
        "account_id": brief.get("account_id"),
        "receipt_chain": entries,
        "chain_verdict": "MATCH" if ok else "MISMATCH",
        "terminal_anchor": CHAIN.head_hash()}


def board_page():
    rows = []
    for r in board_rows():
        inc = "; ".join(
            "%s (%s)" % (m["id"], m["required_reviewer_class"])
            for m in r["incomplete_milestones"]) or "-"
        rows.append(
            "<tr><td><a href='%s'>%s</a></td><td>%s</td>"
            "<td>%s</td><td>$%.2f</td><td>$%.2f</td>"
            "<td>$%.2f</td><td>%d</td><td>%s</td></tr>" % (
                esc(r["receipt_chain"]), esc(r["brief_id"]),
                esc(r["state"]), esc(r["evaluation_grade"] or "-"),
                r["funded_cents"] / 100.0,
                (r["calculated_fee_cents"] or 0) / 100.0,
                r["committed_cents"] / 100.0,
                r["dispositions_to_date"], esc(inc)))
    if not rows:
        rows = ["<tr><td colspan='8' class='muted'>No briefs on "
                "the board yet.</td></tr>"]
    return (_head("Legal Briefs -- Board") + NAV + "<main>"
            "<h1>Board -- status</h1>"
            "<p>Every row is one submitter request. Its entry "
            "links to that request's receipt chain, recomputed "
            "when tapped; no per-brief pages are stored or "
            "maintained.</p>"
            "<table><tr><th>Brief (receipt chain)</th>"
            "<th>State</th><th>Evaluation</th><th>Funded</th>"
            "<th>Calculated fee</th><th>Committed</th>"
            "<th>Dispositions</th>"
            "<th>Incomplete milestones (reviewer class)</th></tr>"
            + "".join(rows) + "</table></main>" + FOOTER
            + "</body></html>")


# ----------------------------------------------------------------
# Pages
# ----------------------------------------------------------------

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))



SECURITY_HEADERS = [
    ("Strict-Transport-Security",
     "max-age=31536000; includeSubDomains"),
    ("Content-Security-Policy",
     "default-src 'self'; script-src 'self'; style-src 'self'; "
     "img-src 'self' data:; connect-src 'self'; "
     "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("X-Frame-Options", "DENY"),
    ("Permissions-Policy",
     "camera=(), microphone=(), geolocation=()"),
    ("Cache-Control", "no-store"),
]

STYLE_CSS = """body{font-family:system-ui,sans-serif;max-width:880px;
margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1a1a1a;
background:#fdfdfb}
h1{font-size:1.5rem} h2{font-size:1.15rem;margin-top:1.8rem}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid #ccc;padding:.45rem .6rem;text-align:left;
font-size:.92rem} th{background:#f0efe9}
input,select,textarea,button{font:inherit;padding:.45rem;margin:.25rem 0}
button{cursor:pointer} .ok{color:#146c2e}.bad{color:#b3261e}
code{background:#f0efe9;padding:.1rem .3rem} .muted{color:#555}
nav a{margin-right:1rem} pre{background:#f6f5f0;padding:1rem;
overflow-x:auto;font-size:.85rem}
footer{margin-top:2.5rem}
"""

NAV = ("<nav><a href='/'>Entries</a><a href='/board'>Board</a><a href='/documents'>"
       "Documents</a><a href='/proof'>Proof</a>"
       "<a href='/terms'>Terms</a></nav>")

FOOTER = ("<footer><p class='muted'>Operated by StegVerse LLC "
          "(Texas, USA) &middot; <a href='/terms'>Terms</a> &middot; "
          "<a href='/offer'>Machine-readable offer</a> &middot; "
          "<a href='/proof'>Proof</a></p></footer>")


def _head(title):
    return ("<!DOCTYPE html><html lang='en'><head>"
            "<meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, "
            "initial-scale=1'>"
            "<title>" + title + "</title>"
            "<link rel='stylesheet' href='/assets/style.css'>"
            "</head><body>")


def entries_page():
    rows = []
    for b in all_briefs():
        if b["state"] in ("REJECTED", "WITHDRAWN"):
            continue
        dep = b["deposit"]["state"]
        rows.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>$%.2f</td>"
            "<td>%s</td><td>%s</td><td>%s</td></tr>" % (
                esc(b["brief_id"]), esc(b["matter_class"]),
                esc(b["jurisdiction"]), b["fee_cents"] / 100.0,
                esc(b["deadline_utc"]), esc(dep), esc(b["state"])))
    if not rows:
        rows = ["<tr><td colspan='7' class='muted'>No briefs on the "
                "board yet.</td></tr>"]
    return (_head("Legal Briefs") + NAV + "<main>"
            "<h1>Legal Briefs</h1>"
            "<p>Legal work, posted as briefs: fee listed, timeline "
            "clear, escrow verified before a brief can be claimed. "
            "Every crossing on this board is receipted on both "
            "sides. This service performs no legal work; licensed "
            "lawyers who claim a brief do.</p>"
            "<table><tr><th>Brief</th><th>Matter class</th>"
            "<th>Jurisdiction</th><th>Fee</th><th>Deadline (UTC)</th>"
            "<th>Deposit</th><th>State</th></tr>"
            + "".join(rows) +
            "</table>"
            "<p class='muted'>Postings carry scope, never client "
            "confidences. Document bytes are never stored on this "
            "board: they sit in a separate document escrow and are "
            "released only on the correct transition, by capability. "
            "A lawyer enrolls once, binding a pay account to their "
            "attested bar identity -- the account holder must be the "
            "lawyer, or a firm account bound by explicit attestation. "
            "Claiming a brief then costs a claim fee of $6.00, paid "
            "from that bound account: the payment re-proves, at every "
            "claim, that the claimer controls the enrolled account. "
            "Bar standing is attested at enrollment and tracked "
            "through this board's graded record; a payment by itself "
            "vouches for neither standing nor identity. Settlement "
            "releases only to that same bound account, and refunds "
            "return only to the funding source. There are no user "
            "accounts and no login on this board; a deposit made on "
            "a traditional rail passes through that rail provider's "
            "own sign-in, and every other act is by capability.</p>"
            "<h2>How it works</h2>"
            "<p><b>Posting.</b> A client posts a brief through the "
            "machine surface described in the <a href='/offer'>"
            "offer</a> (POST /briefs), then verifies escrow deposit "
            "of the brief's fee. The deposit crossing issues the "
            "client's capability -- the secret that controls the "
            "brief's documents. A brief is claimable only while "
            "OPEN and only before its deadline, and a poster may "
            "withdraw an unclaimed brief; the deposit then returns "
            "to its source on a confirmed settlement receipt.</p>"
            "<p><b>Claiming.</b> A licensed lawyer enrolls "
            "(POST /enroll), binding a pay account to their bar "
            "identity, then claims an OPEN brief (POST /claim) with "
            "the $6.00 claim fee paid from that bound account, "
            "attesting conflicts and capacity. The brief's packet "
            "-- instructions and matter documents, hashed member "
            "by member -- seals at claim and is released from "
            "escrow to the lawyer.</p>"
            "<p><b>Delivery and settlement.</b> The lawyer "
            "delivers through escrow; the delivery is graded "
            "against the rubric fixed at posting. A passing grade "
            "sets the settlement intent; the escrow releases to "
            "the lawyer's bound account -- or returns to the "
            "client -- only when the settlement receipt is "
            "confirmed, and both sides hold the receipt pair. "
            "Full terms: <a href='/terms'>Terms</a>.</p>"
            "</main>" + FOOTER + "</body></html>")


DOCUMENTS_PAGE = _head("Legal Briefs -- Documents") + NAV + """<main>
<h1>Documents</h1>
<p>Upload a matter document to a brief, or download one. Documents
are deposited into a separate escrow the moment they are uploaded;
this board keeps only their hashes and references. Your capability
is a secret issued once at your crossing. No login. Capability
tokens are sent in request bodies, never in URLs. If you lose your
capability, it can be re-issued against the proof recorded at your
crossing -- see <a href='/terms'>Terms</a>.</p>
<h2>Upload</h2>
<label>Brief ID <input id='u_brief' size='28'></label><br>
<label>Capability token
<input id='u_token' type='password' autocomplete='off'
size='68'></label><br>
<label>Kind <select id='u_kind'><option value='matter'>matter
document</option></select></label><br>
<input type='file' id='u_file'><br>
<button id='u_btn'>Upload document</button>
<pre id='u_out'></pre>
<h2>Download</h2>
<label>Brief ID <input id='d_brief' size='28'></label><br>
<label>Document ID <input id='d_doc' size='20'></label><br>
<label>Capability token <input id='d_token' type='password'
autocomplete='off' size='68'></label><br>
<button id='d_btn'>Download document</button>
<pre id='d_out'></pre>
<script src='/assets/documents.js' defer></script>
</main>""" + FOOTER + "</body></html>"


DOCUMENTS_JS = """function b64(buf){let s='';const b=new Uint8Array(buf);
for(let i=0;i<b.length;i++)s+=String.fromCharCode(b[i]);
return btoa(s);}
function el(id){return document.getElementById(id);}
async function jpost(path,obj){return fetch(path,{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify(obj)});}
el('u_btn').addEventListener('click',async()=>{
 const f=el('u_file').files[0];const out=el('u_out');
 if(!f){out.textContent='Choose a file first.';return;}
 const buf=await f.arrayBuffer();
 const r=await jpost('/documents',{brief_id:el('u_brief').value.trim(),
  token:el('u_token').value.trim(),kind:el('u_kind').value,
  filename:f.name,document_b64:b64(buf)});
 out.textContent=JSON.stringify(await r.json(),null,2);});
el('d_btn').addEventListener('click',async()=>{
 const out=el('d_out');const docId=el('d_doc').value.trim();
 const r=await jpost('/documents/download',
  {brief_id:el('d_brief').value.trim(),document_id:docId,
   token:el('d_token').value.trim()});
 if(!r.ok){out.textContent=JSON.stringify(await r.json(),null,2);
  return;}
 const blob=await r.blob();const a=document.createElement('a');
 const url=URL.createObjectURL(blob);a.href=url;a.download=docId;
 document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),4000);
 out.textContent='Downloaded '+blob.size+' bytes.';});
"""


PROOF_JS = """function el(id){return document.getElementById(id);}
el('p_btn').addEventListener('click',async()=>{
 const id=el('p_brief').value.trim();if(!id)return;
 const r=await fetch('/proof/'+encodeURIComponent(id));
 el('p_out').textContent=JSON.stringify(await r.json(),null,2);});
"""


def proof_page():
    ok, div = CHAIN.verify()
    return (_head("Legal Briefs -- Proof") + NAV + "<main>"
            "<h1>Proof of deposit and payment</h1>"
            "<p>Enter a brief ID to read its proof record: the "
            "deposit proof (rail, amount, verification state, the "
            "deposit pair) and the payment proof (the grade, the "
            "release or return, the payment pair) -- each entry "
            "recomputable against the board chain's terminal "
            "anchor.</p>"
            "<p>Board chain: <code>" + esc(CHAIN.head_hash()) +
            "</code> &middot; " + str(len(CHAIN)) +
            " entries &middot; replay verdict <b>" +
            ("MATCH" if ok else "MISMATCH") + "</b>. Verify it "
            "yourself: <a href='/chain/manifest.json'>manifest</a> "
            "&middot; <a href='/replay'>replay</a> &middot; "
            "<a href='/chain/export.json'>full export</a> &middot; "
            "<a href='/verify.py'>standalone verifier</a> "
            "(Python, standard library only) -- download the "
            "export, then run <code>python3 verify.py "
            "export.json</code>.</p>"
            "<label>Brief ID <input id='p_brief' size='28'></label> "
            "<button id='p_btn'>Read proof</button>"
            "<pre id='p_out'></pre>"
            "<script src='/assets/proof.js' defer></script>"
            "</main>" + FOOTER + "</body></html>")


FUND_JS = """function el(id){return document.getElementById(id);}
function dollars(c){return '$' + (c/100).toFixed(2);}
function copyText(t, btn){
  function done(){ if(btn){ var o=btn.textContent; btn.textContent='Copied';
    setTimeout(function(){btn.textContent=o;}, 1200); } }
  if (navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(t).then(done, function(){ fallback(); });
  } else { fallback(); }
  function fallback(){ var ta=document.createElement('textarea');
    ta.value=t; document.body.appendChild(ta); ta.select();
    try{ document.execCommand('copy'); }catch(e){}
    document.body.removeChild(ta); done(); }
}
var RAILS = JSON.parse(el('rails').textContent);
var MODE = el('fund').dataset.mode, TARGET = el('fund').dataset.target;
var BRIEF_RAIL = el('fund').dataset.rail || 'usdc';
function amountCents(){
  if (MODE === 'brief'){ return parseInt(el('fund').dataset.fee, 10); }
  var v = parseFloat(el('amount').value);
  return isNaN(v) ? 0 : Math.round(v * 100);
}
function showRail(){
  var r = RAILS[el('rail').value] || {};
  var card = el('rail').value === 'card';
  el('payblock').style.display = card ? 'none' : 'block';
  el('cardnote').style.display = card ? 'block' : 'none';
  if (!card){
    el('addr').textContent = r.pay_to || '';
    el('net').textContent = (r.label || '') +
      (r.network ? ' \\u00b7 network ' + r.network : '');
    el('sendamt').textContent = dollars(amountCents()) + ' in ' +
      (r.currency || '');
  }
}
el('rail').onchange = showRail;
if (el('amount')){ el('amount').oninput = showRail; }
el('copyaddr').onclick = function(){ copyText(el('addr').textContent, this); };
el('copyline').onclick = function(){
  var r = RAILS[el('rail').value] || {};
  copyText('Pay ' + dollars(amountCents()) + ' ' + (r.currency || '') +
    ' to ' + (r.pay_to || '') + ' \\u00b7 ref ' + TARGET, this);
};
el('record').onclick = async function(){
  var ref = el('txref').value.trim();
  var out = el('out');
  if (!ref){ out.textContent = 'Enter the payment reference ' +
    '(transaction hash) from your wallet or provider first.'; return; }
  var url, body;
  if (MODE === 'brief'){
    url = '/deposit'; body = {brief_id: TARGET, rail_ref: ref};
  } else {
    var amt = amountCents();
    if (!amt){ out.textContent = 'Enter the amount you sent.'; return; }
    url = '/accounts/deposit';
    body = {account_id: TARGET, rail: el('rail').value,
            rail_ref: ref, amount_cents: amt};
  }
  var ne = el('notify_email');
  if (ne && ne.value.trim()){ body.notify_email = ne.value.trim(); }
  out.textContent = 'Recording\\u2026';
  try {
    var resp = await fetch(url, {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body)});
    var r = await resp.json();
    if (!resp.ok){ out.textContent = 'Not recorded: ' +
      JSON.stringify(r); return; }
    var lines = [];
    if (MODE === 'brief'){
      lines.push('FUNDED \\u2014 brief state: ' + r.state);
      lines.push('Deposit pair \\u00b7 client: ' +
        r.deposit_pair.client);
      lines.push('Deposit pair \\u00b7 service: ' +
        r.deposit_pair.service);
      lines.push('Escrow: ' + r.escrow_id);
      if (r.capability_token){
        lines.push('');
        lines.push('YOUR CLIENT CAPABILITY \\u2014 shown once, save it:');
        lines.push(r.capability_token);
      }
      if (r.email_notification){
        lines.push('Email notifications: on (+$1.00) \\u2014 funded ' +
          'receipt ' + r.email_notification.funded_state +
          '; a final notice at completion, then your address ' +
          'is destroyed.');
      }
    } else {
      lines.push('FUNDED \\u2014 account funds now ' +
        dollars(r.account.funds_cents));
      lines.push('Deposit pair \\u00b7 client: ' +
        r.account_deposit_pair.client);
      lines.push('Deposit pair \\u00b7 service: ' +
        r.account_deposit_pair.service);
      if (r.email_notification){
        lines.push('Email receipt: ' +
          r.email_notification.funded_state +
          ' \\u2014 address destroyed at this gate: ' +
          (r.email_notification.address_destroyed ? 'yes' : 'no'));
      }
    }
    out.textContent = lines.join('\\n');
    refresh();
  } catch(e){ out.textContent = 'Recording failed: ' + e; }
};
async function refresh(){
  try {
    if (MODE === 'brief'){
      var r = await (await fetch('/board/' + TARGET)).json();
      el('livestate').textContent = r.state +
        ' \\u00b7 chain verdict ' + r.chain_verdict +
        ' \\u00b7 anchor ' + r.terminal_anchor;
      if (r.state !== 'AWAITING_DEPOSIT'){
        el('payform').style.display = 'none';
        el('fundednote').style.display = 'block';
      }
    } else {
      var a = await (await fetch('/accounts/' + TARGET)).json();
      el('livestate').textContent = 'funds ' +
        dollars(a.funds_cents) + ' \\u00b7 withdrawable ' +
        dollars(a.withdrawable_cents);
    }
  } catch(e){}
}
(function(){ var sel = el('rail');
  for (var i = 0; i < sel.options.length; i++){
    if (sel.options[i].value === BRIEF_RAIL){ sel.selectedIndex = i; } }
  showRail(); refresh(); })();
"""

def _rails_public():
    rails = OFFER.get("rails", {})
    out = {}
    for k in ("usdc", "usdt", "card"):
        r = rails.get(k) or {}
        out[k] = {"label": r.get("label", k),
                  "currency": r.get("currency", k.upper()),
                  "network": r.get("network"),
                  "pay_to": r.get("pay_to")}
    return out

def _fund_shell(title, mode, target, rail, fee_cents, head_lines, form_lines):
    rails_json = esc(json.dumps(_rails_public()))
    return (_head(title) + NAV + "<main>"
            "<div id='fund' data-mode='" + esc(mode) +
            "' data-target='" + esc(target) +
            "' data-rail='" + esc(rail or "usdc") +
            "' data-fee='" + str(int(fee_cents or 0)) + "'></div>"
            "<div id='rails' hidden>" + rails_json + "</div>"
            + head_lines +
            "<p>State at query time: <b id='livestate'>reading"
            "\\u2026</b></p>"
            "<div id='fundednote' style='display:none'>"
            "<p><b>This work is funded.</b> The state above is "
            "recomputed from the receipt chain every time this page "
            "is read \\u2014 the deposit pair, the funded amount, and "
            "the chain verdict are the proof, not a promise.</p>"
            "</div>"
            "<div id='payform'>" + form_lines + "</div>"
            "<pre id='out'></pre>"
            "<script src='/assets/fund.js' defer></script>"
            "</main>" + FOOTER + "</body></html>")

def _fund_form(amount_fixed):
    amt = ""
    if not amount_fixed:
        amt = ("<label>Amount you sent (USD)<br>"
               "<input id='amount' size='14' inputmode='decimal'>"
               "</label><br>")
    return ("<label>Rail<br><select id='rail'>"
            "<option value='usdc'>USDC on Base</option>"
            "<option value='usdt'>USDT on Tron</option>"
            "<option value='card'>Card / bank via Stripe</option>"
            "</select></label>"
            "<div id='payblock'>"
            "<p>Send exactly <b id='sendamt'></b> to this address, "
            "from any wallet or account that holds it \\u2014 "
            "Coinbase, Base Wallet, MetaMask, or any other holder. "
            "The address is the destination; the holder is your "
            "choice.</p>"
            "<p class='muted' id='net'></p>"
            "<pre id='addr'></pre>"
            "<button id='copyaddr'>Copy address</button> "
            "<button id='copyline'>Copy pay line</button>"
            "</div>"
            "<div id='cardnote' style='display:none'>"
            "<p>Card deposits run through the LLC's Stripe "
            "checkout \\u2014 the only login-gated rail. This board "
            "does not yet issue a per-item hosted pay URL; the "
            "USDC and USDT rails on this page are fully "
            "self-contained. If you paid by card, enter the "
            "Stripe payment reference below to record it.</p>"
            "</div><br>" + amt +
            "<label>Payment reference (transaction hash)<br>"
            "<input id='txref' size='72'></label><br>"
            "<label>Email for receipts (optional, +$1.00)<br>"
            "<input id='notify_email' size='40'></label><br>"
            "<p class='muted'>With an email, your funded receipt "
            "is emailed to you; for a brief, a final notice follows "
            "when the work completes -- then the address is "
            "destroyed. It is held only for this transaction, "
            "bound to it, and every delivery is receipted in the "
            "chain. Without an email, this page displays your "
            "receipt and you carry it yourself.</p>"
            "<button id='record'>Record my payment</button>"
            "<p class='muted'>Recording binds your payment "
            "reference to this item as a receipt pair on the "
            "chain. The state flips to funded on this page, and "
            "the pair is the proof anyone can recompute.</p>")

def fund_page_brief(brief_id):
    brief = load_brief(brief_id)
    if brief is None:
        return None
    fee = brief.get("fee_cents") or 0
    head = ("<h1>Fund brief " + esc(brief_id) + "</h1>"
            "<p>" + esc(brief.get("matter_class", "")) + " \\u00b7 " +
            esc(brief.get("jurisdiction", "")) + " \\u00b7 fee " +
            ("$%.2f" % (fee / 100.0)) + "</p>"
            "<p>Funding is contained in this window: pay on a "
            "rail below, record the payment reference here, and "
            "watch the state flip on this same page. The full "
            "record stands at <a href='/board/" + esc(brief_id) +
            "'>the brief's receipt-chain view</a> and "
            "<a href='/proof/" + esc(brief_id) + "'>its proof "
            "page</a>.</p>")
    return _fund_shell("Legal Briefs -- Fund " + brief_id, "brief",
                       brief_id, (brief.get("deposit") or {}).get("rail"),
                       fee, head, _fund_form(True))

def fund_page_account(account_id):
    acct = load_account(account_id)
    if acct is None:
        return None
    head = ("<h1>Fund account " + esc(account_id) + "</h1>"
            "<p>" + esc(acct.get("client_ref") or "") +
            " \\u00b7 funds are money in the account; a balance "
            "is computed only after work completes.</p>"
            "<p>Funding is contained in this window: pay on a "
            "rail below, record the payment reference here, and "
            "watch the funds update on this same page.</p>")
    return _fund_shell("Legal Briefs -- Fund " + account_id,
                       "account", account_id, "usdc", 0, head,
                       _fund_form(False))

def terms_page():
    return (_head("Legal Briefs -- Terms") + NAV + "<main>"
            "<h1>Terms</h1>"
            "<h2>Operator</h2>"
            "<p>Legal Briefs is operated by StegVerse LLC, a Texas "
            "limited liability company (USA). Contact: "
            "rigel@stegverse.org. Security reports: "
            "<a href='/.well-known/security.txt'>security.txt</a>.</p>"
            "<h2>What this service is</h2>"
            "<p>This service posts legal work as briefs, matches "
            "them to licensed lawyers who claim them, holds the "
            "brief's fee in escrow, tracks delivery and grading, "
            "and receipts every crossing on both sides. It "
            "performs no legal work. No attorney-client "
            "relationship is formed with StegVerse LLC, and "
            "posting a brief is not legal advice. The only "
            "promise this service makes is evidence and proof in "
            "receipted interactions; nothing about outcomes is "
            "promised.</p>"
            "<h2>Fees</h2>"
            "<p>Claim fee: $6.00 per brief claimed, paid from the "
            "claiming lawyer's bound pay account. Service fee: "
            "$23.00 per brief plus 1% of the escrowed amount as "
            "the risk and insurance rate, charged on the "
            "transaction. Rail processing is passed through at "
            "cost, disclosed at posting. The brief's fee is the "
            "client's money, held in escrow; it is never platform "
            "revenue and is never deducted from -- the lawyer's "
            "fee arrives whole. These figures are the Legal "
            "Briefs schedule under PRICE SCHEDULE 01 of StegVerse "
            "LLC; the <a href='/offer'>machine-readable offer</a> "
            "states the full fee model.</p>"
            "<h2>Escrow and custody</h2>"
            "<p>A brief becomes claimable only when its fee is "
            "escrowed and the deposit verified. Escrow releases "
            "to the claiming lawyer's bound pay account, or "
            "returns to the funding source, only on the "
            "settlement transitions recorded on this board, each "
            "confirmed against a settlement receipt. Refunds "
            "return only to the funding source. Document bytes "
            "are never stored on this board: they are held by a "
            "separate document escrow and released only on the "
            "correct transition, by capability.</p>"
            "<h2>Identity and eligibility</h2>"
            "<p>A lawyer enrolls by binding a pay account to "
            "their bar identity: the account holder must be the "
            "lawyer, or a firm account bound by explicit "
            "attestation. The claim fee's payment from that "
            "account re-proves control of it at every claim. Bar "
            "standing and good standing are attested by the "
            "enrolling lawyer and tracked through this board's "
            "graded record. This board does not verify licensure "
            "against a bar directory; verification against the "
            "issuing bar's directory is the named production "
            "hardening, and until it lands the record states "
            "attestation, not verification. Eligibility per "
            "matter class is computed from the graded record, as "
            "the offer states.</p>"
            "<h2>Capabilities and recovery</h2>"
            "<p>There are no user accounts and no login on this "
            "board. Access is by capability: a secret issued once "
            "at a crossing, of which the chain records only a "
            "hash commitment. Capabilities travel in request "
            "bodies, never in URLs. A capability can be rotated "
            "with the current token (POST /reissue). A client who "
            "loses their capability can recover it against the "
            "deposit crossing's rail and reference; a lawyer "
            "recovers through a new enrollment binding. Every "
            "re-issuance is a receipted pair, and the old "
            "capability dies in the same act.</p>"
            "<h2>Deadlines and withdrawal</h2>"
            "<p>A brief's deadline binds its delivery, and a "
            "claim must precede it. A poster may withdraw a "
            "brief at any time before it is claimed; the deposit "
            "then returns to its source on a confirmed settlement "
            "receipt. Once a brief is claimed, withdrawal is not "
            "available -- delivery, grading, and settlement "
            "govern.</p>"
            "</main>" + FOOTER + "</body></html>")


VERIFY_PY = '#!/usr/bin/env python3\n"""Standalone verifier for a Legal Briefs board chain export.\n\nUsage: python3 verify.py <export.json | URL of /chain/export.json>\n\nRecomputes every entry hash and the prev_hash linkage from the\ncanonical form (JSON, sorted keys, compact separators, UTF-8)\nand compares the recomputed terminal anchor with the export\'s.\nStandard library only.\n"""\nimport hashlib\nimport json\nimport sys\nimport urllib.request\n\n\ndef canonical(obj):\n    return json.dumps(obj, sort_keys=True,\n                      separators=(",", ":")).encode("utf-8")\n\n\ndef main():\n    src = sys.argv[1] if len(sys.argv) > 1 else "export.json"\n    if src.startswith("http://") or src.startswith("https://"):\n        # Identify honestly: some edges refuse the default\n        # Python-urllib agent on sight, which would wall off the\n        # public export from the very tool published to check it.\n        req = urllib.request.Request(\n            src, headers={"User-Agent":\n                          "stegverse-chain-verifier/1.0"})\n        raw = urllib.request.urlopen(req).read()\n    else:\n        raw = open(src, "rb").read()\n    doc = json.loads(raw.decode("utf-8"))\n    entries = doc["entries"]\n    prev = "0" * 64\n    for i, e in enumerate(entries):\n        if e.get("seq") != i:\n            print("MISMATCH seq at", i)\n            return 1\n        if e.get("prev_hash") != prev:\n            print("MISMATCH prev_hash at", i)\n            return 1\n        body = {k: v for k, v in e.items() if k != "hash"}\n        h = hashlib.sha256(canonical(body)).hexdigest()\n        if h != e.get("hash"):\n            print("MISMATCH hash at", i)\n            return 1\n        prev = h\n    if prev != doc.get("terminal_anchor"):\n        print("MISMATCH terminal anchor")\n        return 1\n    print("MATCH: %d entries, terminal anchor %s" % (len(entries),\n                                                     prev))\n    return 0\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n'


SECURITY_TXT = """Contact: mailto:rigel@stegverse.org
Expires: 2027-11-24T00:00:00Z
Canonical: https://legal-briefs.stegverse.com/.well-known/security.txt
Preferred-Languages: en
"""



class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json",
              extra=None):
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
        for k, v in SECURITY_HEADERS:
            self.send_header(k, v)
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _https_redirect(self):
        """GEN 03: this board refuses cleartext. The edge passes
        the original scheme in X-Forwarded-Proto; an http request
        is redirected to the same URL on https before any route
        runs. Direct local calls carry no such header and are
        unaffected."""
        if self.headers.get("X-Forwarded-Proto") == "http":
            host = self.headers.get(
                "Host", "legal-briefs.stegverse.com")
            self._send(301, b"", "text/plain",
                       {"Location": "https://" + host + self.path})
            return True
        return False

    def _json_body(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        if self._https_redirect():
            return
        path = self.path.split("?")[0]
        query = self.path[len(path):]
        if path == "/":
            self._send(200, entries_page(), "text/html; charset=utf-8")
        elif path == "/board":
            self._send(200, board_page(), "text/html; charset=utf-8")
        elif path == "/board.json":
            self._send(200, {"rows": board_rows(),
                             "computed_at": now_iso()})
        elif path.startswith("/board/"):
            det = board_detail(path[len("/board/"):])
            if det is None:
                self._send(404, {"error": "unknown brief"})
            else:
                self._send(200, det)
        elif path.startswith("/accounts/"):
            acct = load_account(path[len("/accounts/"):])
            if acct is None:
                self._send(404, {"error": "unknown account"})
            else:
                self._send(200, account_view(acct))
        elif path.startswith("/escrows/"):
            rec = load_escrow(path[len("/escrows/"):])
            if rec is None:
                self._send(404, {"error": "unknown escrow"})
            else:
                self._send(200, rec)
        elif path == "/vendors":
            self._send(200, {"vendors": all_vendors()})
        elif path.startswith("/vendors/"):
            rest = path[len("/vendors/"):]
            if rest.endswith("/remittance-cost"):
                vid = rest[:-len("/remittance-cost")]
                params = urllib.parse.parse_qs(
                    query[1:] if query.startswith("?") else query)
                try:
                    amount = int(params.get("amount", [""])[0])
                except (TypeError, ValueError):
                    amount = None
                held = str(params.get("held_asset", [""])[0]) \
                    .strip().upper()
                if amount is None:
                    self._send(422, {
                        "error": "amount query parameter required",
                        "failed_predicate": "amount_valid"})
                else:
                    code, resp = remittance_cost(vid, amount, held)
                    self._send(code, resp)
            else:
                rec = load_vendor(rest)
                if rec is None:
                    self._send(404, {"error": "unknown vendor"})
                else:
                    self._send(200, rec)
        elif path == "/remittances/rates":
            self._send(200, {"rates": load_rates()})
        elif path.startswith("/remittances/"):
            rec = load_remittance(path[len("/remittances/"):])
            if rec is None:
                self._send(404, {"error": "unknown remittance"})
            else:
                self._send(200, rec)
        elif path == "/documents":
            self._send(200, DOCUMENTS_PAGE, "text/html; charset=utf-8")
        elif path == "/proof":
            self._send(200, proof_page(), "text/html; charset=utf-8")
        elif path.startswith("/proof/"):
            st = brief_state(path[len("/proof/"):])
            if st is None:
                self._send(404, {"error": "unknown brief"})
            else:
                proofs = [e for e in st["entries"]
                          if e["kind"] in ("deposit_pair",
                                           "payment_pair",
                                           "settlement_pair")]
                self._send(200, {
                    "brief_id": st["brief_id"], "state": st["state"],
                    "deposit": st["deposit"],
                    "grade": st["grade"],
                    "settlement": st["settlement"],
                    "packet_sha256": (st["packet"] or {}).get(
                        "packet_sha256"),
                    "proof_entries": proofs,
                    "chain_verdict": st["chain_verdict"],
                    "terminal_anchor": st["terminal_anchor"]})
        elif path.startswith("/fund-account/"):
            pg = fund_page_account(path[len("/fund-account/"):])
            if pg is None:
                self._send(404, {"error": "unknown account"})
            else:
                self._send(200, pg, "text/html; charset=utf-8")
        elif path.startswith("/fund/"):
            pg = fund_page_brief(path[len("/fund/"):])
            if pg is None:
                self._send(404, {"error": "unknown brief"})
            else:
                self._send(200, pg, "text/html; charset=utf-8")
        elif path == "/terms":
            self._send(200, terms_page(),
                       "text/html; charset=utf-8")
        elif path == "/assets/style.css":
            self._send(200, STYLE_CSS, "text/css; charset=utf-8")
        elif path == "/assets/documents.js":
            self._send(200, DOCUMENTS_JS,
                       "text/javascript; charset=utf-8")
        elif path == "/assets/proof.js":
            self._send(200, PROOF_JS,
                       "text/javascript; charset=utf-8")
        elif path == "/assets/fund.js":
            self._send(200, FUND_JS,
                       "text/javascript; charset=utf-8")
        elif path == "/chain/export.json":
            self._send(200, {"service": "legal-briefs",
                             "exported_at": now_iso(),
                             "entries": CHAIN.entries(),
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/verify.py":
            self._send(200, VERIFY_PY,
                       "text/x-python; charset=utf-8")
        elif path == "/.well-known/security.txt":
            self._send(200, SECURITY_TXT,
                       "text/plain; charset=utf-8")
        elif path == "/health":
            self._send(200, {"status": "ok", "service": "legal-briefs",
                             "escrow": ESCROW_URL})
        elif path == "/offer":
            self._send(200, OFFER)
        elif path == "/chain/manifest.json":
            entries = CHAIN.entries()
            crossings = {e.get("crossing_id") for e in entries
                         if e.get("crossing_id")}
            self._send(200, {"service": "legal-briefs",
                             "entries": len(entries),
                             "crossings": len(crossings),
                             "pairs": len(entries) // 2,
                             "terminal_anchor": CHAIN.head_hash()})
        elif path == "/replay":
            ok, div = CHAIN.verify()
            self._send(200, {
                "verdict": "MATCH" if ok else "MISMATCH",
                "divergence": div, "entries": len(CHAIN),
                "pairs": len(CHAIN) // 2,
                "terminal_anchor": CHAIN.head_hash()})
        elif path.startswith("/verify/"):
            st = brief_state(path[len("/verify/"):])
            if st is None:
                self._send(404, {"error": "unknown brief"})
            else:
                brief = load_brief(st["brief_id"])
                st["scope_summary"] = brief["scope_summary"]
                st["required_elements"] = brief["required_elements"]
                st["documents"] = brief["documents"]
                st["mail_forwards"] = brief.get("mail_forwards", [])
                self._send(200, st)
        elif path.startswith("/lawyer/"):
            bar = path[len("/lawyer/"):]
            grades = lawyer_grades(bar)
            classes = {}
            for c in OFFER["classes"]:
                classes[c] = eligibility(bar, c)
            enrollment = load_lawyer(bar)
            enr_public = None
            if enrollment is not None:
                enr_public = {
                    "name": enrollment["name"],
                    "jurisdiction": enrollment["jurisdiction"],
                    "payee_holder": enrollment["payee"][
                        "holder_name"],
                    "payee_kind": enrollment["payee"]["kind"],
                    "account_last4": enrollment["payee"][
                        "account_last4"],
                    "binding_version": enrollment[
                        "binding_version"],
                    "ts": enrollment["ts"]}
            self._send(200, {"bar_number": bar, "grades": grades,
                             "eligibility_by_class": classes,
                             "enrollment": enr_public})
        elif path.startswith("/documents/"):
            self._send(405, {"error": "capability tokens are not accepted in URLs; POST /documents/download with the token in the request body"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self._https_redirect():
            return
        body = self._json_body()
        path_only = self.path.split("?")[0]
        if path_only.startswith("/remittances/"):
            parts = path_only.strip("/").split("/")
            if len(parts) == 3 and parts[2] in ("confirm",
                                                "settle"):
                fn = do_remittance_confirm \
                    if parts[2] == "confirm" \
                    else do_remittance_settle
                code, resp = fn(parts[1], body)
                self._send(code, resp)
                return
        routes = {"/enroll": do_enroll, "/briefs": do_post,
                  "/deposit": do_deposit, "/claim": do_claim,
                  "/documents": do_upload, "/deliver": do_deliver,
                  "/settle-confirm": do_settle_confirm,
                  "/mail-forward": do_mail_forward,
                  "/documents/download": do_download,
                  "/reissue": do_reissue,
                  "/withdraw": do_withdraw,
                  "/accounts": do_account_create,
                  "/accounts/deposit": do_account_deposit,
                  "/accounts/withdraw": do_account_withdraw,
                  "/dispositions": do_disposition,
                  "/service-payments": do_service_payment,
                  "/service-payments/settle":
                      do_service_payment_settle,
                  "/vendors": do_vendor_create,
                  "/remittances": do_remittance_create,
                  "/remittances/rates": do_remittance_rate_create,
                  "/exit": do_exit}
        fn = routes.get(path_only)
        if fn is None:
            self._send(404, {"error": "not found"})
            return
        res = fn(body)
        if len(res) == 4:
            code, payload, ctype, extra = res
            self._send(code, payload, ctype, extra)
        else:
            code, resp = res
            self._send(code, resp)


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
