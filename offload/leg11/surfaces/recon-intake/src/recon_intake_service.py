#!/usr/bin/env python3
"""RECONCILIATION INTAKE -- GEN 02 (2026-11-25).

The front door of the inversion: a documentation package is
submitted through electronic intake, DOCUMENT ESCROW -- the
beholder -- holds the documents themselves (escrow separation:
this module's table holds records -- hashes, references, states --
never the assets), a domain standard grades the escrowed package
element by element, and the dispositioned package hands off to
Legal Briefs, where whichever counsel claims the brief writes it.
Uniform standard, rotating authorship.

GEN 02 adds the DOMAIN REGISTRY. The domain is selected at the top
of the intake; the selection loads that domain's standard -- its
element set, its procedural hook, its settlement shape, its fee
basis. Registered domains: consumer_debt (DISPOSITION-v1),
moving_violations (MVV-v1), patents_ip (PIP-v1). Document Escrow
is not a domain: it beholds every domain's documents. The domain
binds at the RELEASE REQUEST -- a release names the domain where
the document is acted upon, that domain's standard grades the
release, and only an ALLOW moves custody (POST /cases/<ref>/release).

GEN 02 also carries PRICE-DISCOVERY-v1 (owner model, 2026-11-25):
funding is set when the user acts -- the deposit, the cap. The
payout starts intentionally lower and increases periodically; the
increase is a value DERIVED at query time from the record, never a
runtime that mutates prices. The claim (the to-brief handoff)
sells at the derived payout of that moment. The difference between
the deposit and the sold price is split: the repricing actions are
covered first, always; of the remainder the system takes up to
25%, and the submitter is refunded the rest. A payout that reaches
the deposit and stands unclaimed for a full further period is
PRICE_EXHAUSTED -- a receipted NON-ALLOW naming its cure.

Ingress is unconditional: POST /intake refuses nothing. Governance
binds transitions after input: the disposition, the release, the
claim. A package is DOCUMENTED only when every applicable element
is documented AND every document is in escrow with a verified
hash. Anything else is NON-ALLOW with the failing elements named
in the six-field grammar. Re-submission re-issues the disposition;
dispositions form a supersedes chain per case.

Routes:
  GET  /                        the intake page (domain selector)
  GET  /app.js                  the page's script asset
  GET  /domains                 the domain registry
  POST /intake                  submit a documentation package
  GET  /cases/<case_ref>       case state at query time
                                (?at_epoch= projects pricing)
  POST /cases/<ref>/release    domain-graded release from escrow
  POST /cases/<ref>/to-brief   claim: hand the package to Legal
                                Briefs at the derived payout
  GET  /state, /replay, /health, /chain/manifest.json
"""
import base64, hashlib, json, os, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chain import Chain

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("RI_STATE", os.path.join(HERE, "state"))
os.makedirs(STATE, exist_ok=True)
CHAIN = Chain(os.path.join(STATE, "recon_chain.jsonl"))
ESCROW_URL = os.environ.get("RI_ESCROW_URL", "http://127.0.0.1:8807")
BRIEFS_URL = os.environ.get("RI_BRIEFS_URL", "http://127.0.0.1:8806")
TOKEN_PATH = os.environ.get(
    "RI_BOARD_TOKEN_PATH",
    os.path.expanduser("~/workspace/doc-escrow/state/board_token.txt"))
try:
    BOARD_TOKEN = open(TOKEN_PATH).read().strip()
except Exception:
    BOARD_TOKEN = ""
IDLE = int(os.environ.get("RI_IDLE_EXIT_SECONDS", "120"))
LAST = [time.time()]

def now_iso():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")

def now_epoch():
    """The pricing clock. RI_NOW_FILE is a test seam only: when set,
    the epoch is read from that file at query time, so tests advance
    time by writing the file. Production reads the wall clock --
    and only ever READS it: prices are derived, never mutated."""
    f = os.environ.get("RI_NOW_FILE")
    if f:
        try:
            return int(open(f).read().strip())
        except Exception:
            pass
    return int(time.time())

def sha(b): return hashlib.sha256(b).hexdigest()

def escrow_deposit(case_ref, filename, data):
    body = json.dumps({
        "brief_ref": case_ref, "role": "intake", "filename": filename,
        "document_b64": base64.b64encode(data).decode(),
        "released_to": []}).encode()
    req = urllib.request.Request(
        ESCROW_URL + "/deposit", data=body, method="POST", headers={
            "Content-Type": "application/json",
            "X-Board-Token": BOARD_TOKEN})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

def escrow_release(escrow_ref, to):
    body = json.dumps({"escrow_ref": escrow_ref, "to": to}).encode()
    req = urllib.request.Request(
        ESCROW_URL + "/release", data=body, method="POST", headers={
            "Content-Type": "application/json",
            "X-Board-Token": BOARD_TOKEN})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

# ----------------------------------------------------------------
# THE DOMAIN REGISTRY. A domain is a standard for acting on
# documents: an element set, a procedural hook, a settlement shape,
# a fee basis. The beholder (Document Escrow) is not in this
# registry -- it holds every domain's documents, domain-agnostic.
# ----------------------------------------------------------------
DOMAINS = {
    "consumer_debt": {
        "label": "Consumer Debt — Reconciliation",
        "standard": "DISPOSITION-v1",
        "hook": "the case's own procedure: exemption hearing, "
                "discovery, bill of review",
        "settlement_shape": "reconciliation demand; vacatur of "
                            "undocumented enforcement",
        "fee_basis": "calculated fee (PRICE-v1 form) or submitter-set; "
                     "price discovery optional",
        "release_party": "lawyer",
        "elements": ["E1_chain_of_title", "E2_original_agreement",
                     "E3_balance_reconciliation", "E4_service_record",
                     "E5_judgment_enforcement", "E6_exemption_process"]},
    "moving_violations": {
        "label": "Moving Vehicle Violations",
        "standard": "MVV-v1",
        "hook": "the state's burden at trial, with discovery as the "
                "intake demand",
        "settlement_shape": "the customary reduction: moving "
                            "violation negotiated to non-moving",
        "fee_basis": "jurisdiction-priced flat; price discovery "
                     "optional",
        "release_party": "lawyer",
        "elements": ["T1_citation_sufficiency",
                     "T2_device_calibration_chain",
                     "T3_operator_certification", "T4_limit_basis"]},
    "patents_ip": {
        "label": "Patents and IP Review",
        "standard": "PIP-v1",
        "hook": "statutory clocks: bar dates, response periods, "
                "maintenance windows",
        "settlement_shape": "prosecution and conversion review by "
                            "registered counsel",
        "fee_basis": "calculated fee (PRICE-v1); price discovery "
                     "optional, starting near expected clearing",
        "release_party": "lawyer",
        "elements": ["P1_assignment_chain", "P2_as_filed_integrity",
                     "P3_filing_receipt", "P4_priority_claim",
                     "P5_disclosure_record", "P6_maintenance_state"]},
}

def custody_of(pkg):
    custody_docs = pkg.get("documents", [])
    escrowed = sum(1 for d in custody_docs if d.get("escrow_ref"))
    return {"documents": len(custody_docs), "escrowed": escrowed,
            "complete": escrowed == len(custody_docs)}

def grade(pkg, domain=None):
    """Dispatch to the domain's standard. Mechanical grading over
    the declared package + custody standing.
    Returns (elements, custody)."""
    domain = domain or pkg.get("domain") or "consumer_debt"
    if domain == "moving_violations":
        return grade_mvv(pkg), custody_of(pkg)
    if domain == "patents_ip":
        return grade_pip(pkg), custody_of(pkg)
    return grade_consumer_debt(pkg), custody_of(pkg)

def grade_consumer_debt(pkg):
    """DISPOSITION-v1: mechanical grading over the declared package
    + custody standing. Returns (elements, custody)."""
    docs = {d["kind"]: d for d in pkg.get("documents", [])}
    stage = pkg.get("stage", "pre_judgment")
    el = {}
    # E1 chain of title: links must connect, first assignor is the
    # original creditor, last assignee is the plaintiff.
    cot = pkg.get("chain_of_title") or []
    if not cot:
        el["E1_chain_of_title"] = ("MISSING", "no chain of title submitted")
    else:
        break_at = None
        if cot[0].get("assignor") != pkg.get("original_creditor"):
            break_at = "first assignor is not the original creditor"
        for a, b in zip(cot, cot[1:]):
            if a.get("assignee") != b.get("assignor"):
                break_at = "link break: %s != %s" % (
                    a.get("assignee"), b.get("assignor"))
        if cot[-1].get("assignee") != pkg.get("plaintiff"):
            break_at = "last assignee is not the plaintiff"
        el["E1_chain_of_title"] = (
            ("DEFECTIVE", break_at) if break_at else
            ("DOCUMENTED", "%d links, connected" % len(cot)))
    # E2 original agreement.
    el["E2_original_agreement"] = (
        ("DOCUMENTED", "escrowed") if "original_agreement" in docs else
        ("MISSING", "no original agreement document"))
    # E3 balance reconciliation: itemized entries must sum to the
    # claimed amount, and the ledger document must be present.
    entries = pkg.get("ledger_entries") or []
    claimed = pkg.get("claimed_amount_cents")
    if "account_ledger" not in docs or not entries:
        el["E3_balance_reconciliation"] = (
            "MISSING", "no itemized account ledger")
    else:
        total = sum(int(e.get("amount_cents", 0)) for e in entries)
        el["E3_balance_reconciliation"] = (
            ("DOCUMENTED", "itemization sums to claimed amount")
            if total == claimed else
            ("DEFECTIVE", "itemization sums to %d, claimed %d, delta %d"
             % (total, claimed, total - claimed)))
    # E4 service record.
    sr = pkg.get("service_record") or {}
    if "service_record" in docs or sr.get("served") is True:
        el["E4_service_record"] = ("DOCUMENTED", "service evidenced")
    elif sr.get("served") is False:
        el["E4_service_record"] = ("DEFECTIVE", "service recorded as not effected")
    else:
        el["E4_service_record"] = ("MISSING", "no service record")
    # E5/E6 bind only at enforcement stage.
    if stage == "enforcement":
        ja = pkg.get("judgment_amount_cents")
        if "judgment" not in docs or "enforcement_order" not in docs:
            el["E5_judgment_enforcement"] = (
                "MISSING", "judgment and/or enforcement order not submitted")
        elif ja is not None and claimed is not None and ja != claimed:
            el["E5_judgment_enforcement"] = (
                "DEFECTIVE", "judgment amount %d != claimed %d" % (ja, claimed))
        else:
            el["E5_judgment_enforcement"] = (
                "DOCUMENTED", "judgment + enforcement order escrowed")
        el["E6_exemption_process"] = (
            ("DOCUMENTED", "exemption process evidenced")
            if pkg.get("exemption_process_evidence") else
            ("MISSING", "no evidence the debtor was given an exemption process"))
    return el

def grade_mvv(pkg):
    """MVV-v1: the citation standard. The E1 analog is the device
    calibration chain -- a literal chain, graded link by link."""
    docs = {d["kind"]: d for d in pkg.get("documents", [])}
    cit = pkg.get("citation") or {}
    el = {}
    # T1 citation sufficiency.
    if "citation" not in docs:
        el["T1_citation_sufficiency"] = ("MISSING", "no citation document")
    elif not cit.get("offense") or not cit.get("cited_at"):
        el["T1_citation_sufficiency"] = (
            "DEFECTIVE", "citation lacks offense and/or cited_at")
    else:
        el["T1_citation_sufficiency"] = (
            "DOCUMENTED", "%s, %s" % (cit["offense"], cit["cited_at"]))
    # T2 device calibration chain: a calibration record for the
    # citing device, dated on or before the citation.
    records = pkg.get("calibration_records") or []
    if "calibration_log" not in docs or not records:
        el["T2_device_calibration_chain"] = (
            "MISSING", "no calibration log submitted")
    else:
        dev = cit.get("device_id")
        match = [r for r in records
                 if r.get("device_id") == dev
                 and str(r.get("calibrated_on", "")) <= str(cit.get("cited_at", ""))]
        el["T2_device_calibration_chain"] = (
            ("DOCUMENTED", "device %s calibrated %s, before the citation"
             % (dev, match[0].get("calibrated_on"))) if match else
            ("DEFECTIVE", "no calibration record for the citing device "
                          "%s on or before the citation" % dev))
    # T3 operator certification.
    el["T3_operator_certification"] = (
        ("DOCUMENTED", "escrowed") if "operator_certification" in docs else
        ("MISSING", "no operator certification document"))
    # T4 the limit's basis: an escrowed basis document, or a
    # declared statutory / survey basis.
    if "limit_basis" in docs:
        el["T4_limit_basis"] = ("DOCUMENTED", "basis document escrowed")
    elif pkg.get("limit_basis") in ("statutory", "survey"):
        el["T4_limit_basis"] = (
            "DOCUMENTED", "declared basis: %s" % pkg["limit_basis"])
    else:
        el["T4_limit_basis"] = (
            "MISSING", "no engineering or statutory basis for the limit")
    return el

def grade_pip(pkg):
    """PIP-v1: the patents / IP standard. Its chain of title is the
    original one: the assignment chain, inventor to owner."""
    docs = {d["kind"]: d for d in pkg.get("documents", [])}
    stage = pkg.get("stage", "prosecution")
    el = {}
    # P1 assignment chain.
    cot = pkg.get("chain_of_assignments") or []
    if not cot:
        el["P1_assignment_chain"] = ("MISSING", "no assignment chain submitted")
    else:
        break_at = None
        if cot[0].get("assignor") != pkg.get("inventor"):
            break_at = "first assignor is not the inventor"
        for a, b in zip(cot, cot[1:]):
            if a.get("assignee") != b.get("assignor"):
                break_at = "link break: %s != %s" % (
                    a.get("assignee"), b.get("assignor"))
        if cot[-1].get("assignee") != pkg.get("owner"):
            break_at = "last assignee is not the current owner"
        el["P1_assignment_chain"] = (
            ("DEFECTIVE", break_at) if break_at else
            ("DOCUMENTED", "%d links, connected" % len(cot)))
    # P2 as-filed integrity.
    el["P2_as_filed_integrity"] = (
        ("DOCUMENTED", "escrowed") if "application_as_filed" in docs else
        ("MISSING", "no as-filed application document"))
    # P3 filing receipt.
    el["P3_filing_receipt"] = (
        ("DOCUMENTED", "escrowed") if "filing_receipt" in docs else
        ("MISSING", "no filing receipt document"))
    # P4 priority claim.
    if pkg.get("priority_claimed"):
        el["P4_priority_claim"] = (
            ("DOCUMENTED", "priority document escrowed")
            if "priority_document" in docs else
            ("MISSING", "priority claimed but no priority document"))
    else:
        el["P4_priority_claim"] = ("DOCUMENTED", "no priority claimed")
    # P5 disclosure record.
    el["P5_disclosure_record"] = (
        ("DOCUMENTED", "escrowed") if "disclosure_record" in docs else
        ("MISSING", "no disclosure record document"))
    # P6 maintenance state binds only at maintenance stage.
    if stage == "maintenance":
        el["P6_maintenance_state"] = (
            ("DOCUMENTED", "escrowed") if "maintenance_record" in docs else
            ("MISSING", "no maintenance record at maintenance stage"))
    else:
        el["P6_maintenance_state"] = (
            "DOCUMENTED", "not at maintenance stage")
    return el

def disposition_for(pkg, elements, custody, domain=None):
    domain = domain or pkg.get("domain") or "consumer_debt"
    standard = (DOMAINS.get(domain) or DOMAINS["consumer_debt"])["standard"]
    failing = [k for k, (s, _) in elements.items() if s != "DOCUMENTED"]
    documented = not failing and custody["complete"]
    six = None
    if not documented:
        preds = list(failing)
        if not custody["complete"]:
            preds.append("custody_incomplete")
        six = {
            "rule": "%s: a package is DOCUMENTED only when every "
                    "applicable element is documented from escrowed "
                    "evidence" % standard,
            "subject": pkg.get("case_ref"),
            "predicate_failed": preds,
            "evidence": "intake package as escrowed; grading is "
                        "mechanical over the package alone",
            "cure": "submit the named elements through intake; the "
                    "disposition re-issues on receipt",
            "scope": "any submitter; custody in Document Escrow; "
                     "legal sufficiency is counsel's, on the brief"}
    return {"state": "DOCUMENTED" if documented else "NON-ALLOW",
            "domain": domain,
            "elements": {k: {"status": s, "detail": d}
                         for k, (s, d) in elements.items()},
            "custody": custody, "six_field": six,
            "rule_version": standard}

# ----------------------------------------------------------------
# PRICE-DISCOVERY-v1. The deposit is set when the user acts. The
# payout is DERIVED at query time -- start + step * whole periods
# elapsed, capped at the deposit. Nothing runs, nothing mutates.
# ----------------------------------------------------------------
def price_projection(pricing, at_epoch):
    if not pricing:
        return None
    try:
        dep = int(pricing["deposit_cents"]); start = int(pricing["start_cents"])
        step = int(pricing["step_cents"]); period = int(pricing["period_seconds"])
        set_epoch = int(pricing["set_epoch"])
    except Exception:
        return {"state": "INVALID",
                "detail": "pricing requires deposit_cents, start_cents, "
                          "step_cents, period_seconds"}
    if dep <= 0 or start < 0 or start > dep or step <= 0 or period <= 0:
        return {"state": "INVALID",
                "detail": "require 0 <= start <= deposit, step > 0, period > 0"}
    elapsed = max(0, int(at_epoch) - set_epoch)
    steps = elapsed // period
    payout = min(dep, start + steps * step)
    if payout < dep:
        state = "RISING"
    else:
        import math
        cap_step = int(math.ceil((dep - start) / float(step))) if step else 0
        cap_time = set_epoch + cap_step * period
        state = ("PRICE_EXHAUSTED" if int(at_epoch) >= cap_time + period
                 else "AT_CAP")
    return {"rule_version": "PRICE-DISCOVERY-v1", "state": state,
            "deposit_cents": dep, "start_cents": start,
            "step_cents": step, "period_seconds": period,
            "set_epoch": set_epoch, "at_epoch": int(at_epoch),
            "steps_taken": steps, "payout_now_cents": payout}

def split_at_claim(pricing, proj):
    """The split of (deposit - sold price): repricing actions are
    covered first, always; of the remainder the system takes up to
    25%; the submitter is refunded the rest."""
    surplus = proj["deposit_cents"] - proj["payout_now_cents"]
    per_step = int(pricing.get("repricing_cost_cents", 15))
    repricing = min(surplus, proj["steps_taken"] * per_step)
    remainder = surplus - repricing
    system = (remainder * 25) // 100
    return {"deposit_cents": proj["deposit_cents"],
            "sold_price_cents": proj["payout_now_cents"],
            "surplus_cents": surplus,
            "repricing_costs_cents": repricing,
            "system_share_cents": system,
            "submitter_refund_cents": remainder - system,
            "steps_taken": proj["steps_taken"]}

CASES = {}
def rebuild():
    CASES.clear()
    for e in CHAIN.entries:
        if e["kind"] == "intake":
            c = CASES.setdefault(e["case_ref"],
                                 {"case_ref": e["case_ref"], "intakes": [],
                                  "handoff": None, "releases": []})
            c["intakes"].append(e)
        elif e["kind"] == "disposition":
            CASES[e["case_ref"]]["current_disposition"] = e["disposition"]
            CASES[e["case_ref"]]["current_disposition_hash"] = e["hash"]
        elif e["kind"] == "handoff":
            CASES[e["case_ref"]]["handoff"] = e["handoff"]
        elif e["kind"] == "release":
            CASES[e["case_ref"]].setdefault("releases", []).append(e)
        elif e["kind"] == "price_settlement":
            CASES[e["case_ref"]]["price_settlement"] = e["settlement"]
rebuild()

def do_intake(body):
    pkg = dict(body)
    case_ref = str(pkg.get("case_ref", "")).strip()
    if not case_ref:
        return 422, {"error": "case_ref required (ingress is "
                              "unconditional; identity is not optional)"}
    docs_out = []
    custody_error = None
    for d in pkg.get("documents", []):
        rec = {"kind": d.get("kind", "other"),
               "filename": d.get("filename", "document.bin"),
               "sha256": None, "escrow_ref": None, "bytes": None}
        b64 = d.get("document_b64")
        if b64:
            try:
                data = base64.b64decode(b64, validate=True)
            except Exception:
                custody_error = "document not decodable: %s" % rec["filename"]
                rec["custody"] = "UNDECODABLE"
                docs_out.append(rec)
                continue
            rec["sha256"] = sha(data)
            rec["bytes"] = len(data)
            try:
                dep = escrow_deposit(case_ref, rec["filename"], data)
                if dep.get("sha256") != rec["sha256"]:
                    rec["custody"] = "HASH_MISMATCH"
                    custody_error = "escrow hash mismatch: %s" % rec["filename"]
                else:
                    rec["escrow_ref"] = dep.get("escrow_ref")
                    rec["custody"] = "ESCROWED"
            except Exception as ex:
                rec["custody"] = "PENDING"
                custody_error = "escrow unreachable: %s" % type(ex).__name__
        else:
            rec["sha256"] = d.get("sha256")
            rec["custody"] = "DECLARED_ONLY"
        docs_out.append(rec)
    pkg["documents"] = docs_out
    domain_note = None
    if pkg.get("domain") and pkg["domain"] not in DOMAINS:
        domain_note = ("unknown domain '%s' graded under DISPOSITION-v1"
                       % pkg["domain"])
        pkg["domain_requested"] = pkg["domain"]
        pkg["domain"] = "consumer_debt"
    pkg.setdefault("domain", "consumer_debt")
    if isinstance(pkg.get("pricing"), dict):
        pkg["pricing"] = dict(pkg["pricing"])
        pkg["pricing"]["set_epoch"] = now_epoch()
        pkg["pricing"].setdefault("repricing_cost_cents", 15)
    elements, custody = grade(pkg)
    if custody_error:
        custody["error"] = custody_error
    disp = disposition_for(pkg, elements, custody)
    if domain_note:
        disp["domain_note"] = domain_note
    pr = price_projection(pkg.get("pricing"), now_epoch())
    if pr:
        disp["pricing"] = pr
    intake_id = "RI-%s" % sha((case_ref + now_iso()).encode())[:10].upper()
    e1 = CHAIN.append({"kind": "intake", "ts": now_iso(),
                       "intake_id": intake_id, "case_ref": case_ref,
                       "package": pkg})
    e2 = CHAIN.append({"kind": "disposition", "ts": now_iso(),
                       "intake_id": intake_id, "case_ref": case_ref,
                       "disposition": disp,
                       "supersedes": (CASES.get(case_ref) or {}).get(
                           "current_disposition_hash")})
    rebuild()
    return 201, {"intake_id": intake_id, "case_ref": case_ref,
                 "receipt_pair": {"intake": e1["hash"],
                                  "disposition": e2["hash"]},
                 "disposition": disp}

def do_release(case_ref, body):
    """RELEASE-v1: the domain binds at the release request. The
    request names the domain where the document is acted upon;
    that domain's standard re-grades the package; only an ALLOW
    moves custody, and every outcome is receipted."""
    c = CASES.get(case_ref)
    if not c or not c.get("intakes"):
        return 404, {"error": "no intake for this case"}
    domain = body.get("domain") or (c["intakes"][-1]["package"].get("domain"))
    if domain not in DOMAINS:
        return 422, {"error": "unknown domain: %s" % domain}
    to = body.get("to") or DOMAINS[domain]["release_party"]
    latest = c["intakes"][-1]["package"]
    elements, custody = grade(latest, domain)
    disp = disposition_for(latest, elements, custody, domain)
    if disp["state"] != "DOCUMENTED":
        rel = {"state": "NON-ALLOW", "domain": domain, "to": to,
               "ts": now_iso(), "six_field": disp["six_field"],
               "rule_version": "RELEASE-v1"}
        CHAIN.append({"kind": "release", "ts": now_iso(),
                      "case_ref": case_ref, "release": rel})
        rebuild()
        return 409, rel
    released, failed = [], None
    for d in latest.get("documents", []):
        if not d.get("escrow_ref"):
            continue
        try:
            r = escrow_release(d["escrow_ref"], to)
            released.append({"escrow_ref": d["escrow_ref"],
                             "kind": d.get("kind"), "to": to,
                             "release_pair": r.get("release_pair")})
        except Exception as ex:
            failed = "escrow release failed for %s: %s" % (
                d["escrow_ref"], type(ex).__name__)
            break
    rel = {"state": "PENDING" if failed else "RELEASED",
           "domain": domain, "to": to, "ts": now_iso(),
           "released": released, "failed_predicate": failed,
           "grading_standard": DOMAINS[domain]["standard"],
           "rule_version": "RELEASE-v1"}
    CHAIN.append({"kind": "release", "ts": now_iso(),
                  "case_ref": case_ref, "release": rel})
    rebuild()
    return (202 if failed else 200), rel

def do_to_brief(case_ref, body):
    c = CASES.get(case_ref)
    if not c or not c.get("intakes"):
        return 404, {"error": "no intake for this case"}
    disp = c.get("current_disposition") or {}
    failing = [k for k, v in (disp.get("elements") or {}).items()
               if v["status"] != "DOCUMENTED"]
    latest = c["intakes"][-1]["package"]
    # PRICE-DISCOVERY-v1: when the case carries pricing, the
    # handoff is the claim -- it sells at the derived payout of
    # this moment, and the split is recorded on the chain.
    pricing = latest.get("pricing")
    settlement = None
    if pricing:
        proj = price_projection(pricing, now_epoch())
        if proj["state"] == "INVALID":
            return 422, {"rule": "PRICE-DISCOVERY-v1",
                         "subject": case_ref,
                         "predicate_failed": ["pricing_invalid"],
                         "evidence": proj["detail"],
                         "cure": "re-intake with valid pricing",
                         "scope": "the claim does not fire"}
        if proj["state"] == "PRICE_EXHAUSTED":
            return 409, {"rule": "PRICE-DISCOVERY-v1: the payout rose "
                                 "to the deposit and stood unclaimed "
                                 "for a full further period",
                         "subject": case_ref,
                         "predicate_failed": ["price_exhausted"],
                         "evidence": proj,
                         "cure": "re-intake with a raised deposit or "
                                 "a narrowed scope; the payout "
                                 "re-derives from the new set time",
                         "scope": "the claim does not fire"}
        settlement = split_at_claim(pricing, proj)
        body = dict(body)
        body["fee_cents"] = settlement["sold_price_cents"]
    scope = ("Validity review of a dispositioned documentation package. "
             "Case %s; plaintiff %s; stage %s; intake disposition %s. "
             "Failing elements: %s. Counsel to disposition each failing "
             "element: cure by documented submission, or carry it into "
             "the case's own procedure (exemption hearing, discovery, "
             "bill of review) as a receipted NON-ALLOW."
             % (case_ref, latest.get("plaintiff"), latest.get("stage"),
                disp.get("state"), ", ".join(failing) or "none"))
    payload = {
        "client_ref": "StegVerse LLC (ecosystem referrer)",
        "matter_class": body.get("matter_class", "filing_review"),
        "jurisdiction": body.get("jurisdiction", "Texas JP"),
        "scope_summary": scope,
        "fee_cents": int(body.get("fee_cents", 0)),
        "deadline_utc": body.get("deadline_utc", "2027-03-01T00:00:00Z"),
        "required_elements": failing or ["complete_documentation_record"],
        "deliverable_spec": {
            "acceptance_test": "A counsel disposition per failing "
                               "element, filed against the intake "
                               "disposition hash.",
            "milestones": [
                {"id": "M1", "title": "Validity memorandum against the "
                                      "disposition record"},
                {"id": "M2", "title": "Relief route determination "
                                      "(exemption / vacatur / validation)"},
                {"id": "M3", "title": "Reconciliation demand issued to "
                                      "the plaintiff"}]},
        "rail": "usdc"}
    if payload["fee_cents"] <= 0:
        return 422, {"error": "fee_cents required: the module does not "
                              "price legal work; the submitter sets the "
                              "brief's fee"}
    try:
        req = urllib.request.Request(
            BRIEFS_URL + "/briefs",
            data=json.dumps(payload).encode(), method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            resp = json.loads(r.read().decode())
        handoff = {"state": "SUBMITTED", "brief_id": resp.get("brief_id"),
                   "brief_state": resp.get("state"), "ts": now_iso(),
                   "disposition_hash": c.get("current_disposition_hash")}
    except Exception as ex:
        handoff = {"state": "PENDING", "ts": now_iso(),
                   "failed_predicate": "legal_briefs_unreachable: %s"
                                       % type(ex).__name__,
                   "disposition_hash": c.get("current_disposition_hash")}
    CHAIN.append({"kind": "handoff", "ts": now_iso(),
                  "case_ref": case_ref, "handoff": handoff})
    response = handoff
    if settlement is not None:
        settlement = dict(settlement)
        settlement["brief_id"] = handoff.get("brief_id")
        settlement["handoff_state"] = handoff["state"]
        settlement["ts"] = now_iso()
        CHAIN.append({"kind": "price_settlement", "ts": now_iso(),
                      "case_ref": case_ref, "settlement": settlement})
        response = dict(handoff)
        response["price_settlement"] = settlement
    rebuild()
    return (201 if handoff["state"] == "SUBMITTED" else 202), response

PAGE_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Reconciliation Intake</title>
<style>
body{font-family:system-ui,sans-serif;max-width:880px;margin:2rem auto;
padding:0 1rem;background:#0d1117;color:#e6edf3}
select,textarea,input,button{background:#161b22;color:#e6edf3;
border:1px solid #30363d;border-radius:6px;padding:.5rem}
textarea{width:100%;height:220px;font-family:ui-monospace,monospace}
button{cursor:pointer}pre{white-space:pre-wrap;word-break:break-all;
background:#161b22;padding:1rem;border-radius:6px}
.mut{color:#8b949e}
</style></head><body>
<h1>Reconciliation Intake</h1>
<p class="mut">Type of legal disposition required. The selection loads
the domain's standard: its element set, its hook, its settlement
shape, its fee basis. Documents reside with Document Escrow, the
beholder; the domain binds at the release request.</p>
<label>Domain<br><select id="domain"></select></label>
<div id="elements" class="mut" style="margin:.6rem 0"></div>
<label>Package (JSON)<br><textarea id="pkg">{
 "case_ref": "CASE-1",
 "submitted_by": ""
}</textarea></label><br>
<button id="go">Submit through intake</button>
<pre id="out"></pre>
<label>Case lookup<br><input id="ref" size="40"></label>
<button id="look">Read state</button>
<pre id="cout"></pre>
<script src="/app.js"></script>
</body></html>"""

APP_JS = """
let DOMAINS = {};
async function load(){
  DOMAINS = await (await fetch('/domains')).json();
  const sel = document.getElementById('domain');
  for (const k of Object.keys(DOMAINS)){
    const o = document.createElement('option');
    o.value = k; o.textContent = DOMAINS[k].label + ' (' +
      DOMAINS[k].standard + ')';
    sel.appendChild(o);
  }
  show();
}
function show(){
  const d = DOMAINS[document.getElementById('domain').value];
  document.getElementById('elements').textContent =
    'Elements: ' + d.elements.join(', ') + ' | Hook: ' + d.hook +
    ' | Settlement: ' + d.settlement_shape + ' | Fee: ' + d.fee_basis;
}
document.getElementById('domain').onchange = show;
document.getElementById('go').onclick = async () => {
  let pkg;
  try { pkg = JSON.parse(document.getElementById('pkg').value); }
  catch(e){ document.getElementById('out').textContent = 'bad JSON: ' + e; return; }
  pkg.domain = document.getElementById('domain').value;
  const r = await fetch('/intake', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify(pkg)});
  document.getElementById('out').textContent =
    JSON.stringify(await r.json(), null, 1);
};
document.getElementById('look').onclick = async () => {
  const ref = document.getElementById('ref').value.trim();
  const r = await fetch('/cases/' + encodeURIComponent(ref));
  document.getElementById('cout').textContent =
    JSON.stringify(await r.json(), null, 1);
};
load();
"""

def _chain_entries():
    out = []
    try:
        with open(CHAIN.path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    except FileNotFoundError:
        pass
    return out


def chain_page(domain=None):
    import html as _h

    def e(s):
        return _h.escape(str(s if s is not None else ""), quote=True)

    r = CHAIN.replay()
    dom_by_case = {}
    for ref, c in CASES.items():
        d = (c.get("domain") or
             (c.get("current_disposition") or {}).get("domain") or
             "consumer_debt")
        dom_by_case[ref] = d
    entries = _chain_entries()
    shown = [x for x in entries
             if domain is None or
             dom_by_case.get(x.get("case_ref")) == domain]
    links = "<a href='/chain'>all domains</a>" + "".join(
        " &middot; <a href='/chain?domain=%s'>%s</a>"
        % (k, e(DOMAINS[k]["label"])) for k in DOMAINS)
    rows = ""
    for i, x in enumerate(entries):
        if domain is not None and \
                dom_by_case.get(x.get("case_ref")) != domain:
            continue
        rows += ("<tr><td>" + str(x.get("seq", i)) + "</td><td>" +
                 e(x.get("kind")) + "</td><td>" +
                 e(x.get("case_ref")) + "</td><td>" +
                 e(DOMAINS.get(
                     dom_by_case.get(x.get("case_ref")), {})
                     .get("label", "")) + "</td><td><code>" +
                 e(x.get("hash")) + "</code></td></tr>")
    title = ("Receipt chain" if domain is None else
             "Receipt chain -- " + DOMAINS[domain]["label"])
    body = ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, "
            "initial-scale=1'><title>" + e(title) + "</title>"
            "<style>body{font-family:Georgia,serif;margin:2rem auto;"
            "max-width:64rem;padding:0 1rem;color:#1a1a1a}"
            "table{border-collapse:collapse;width:100%}"
            "td,th{border-bottom:1px solid #ccc;padding:.3rem .5rem;"
            "text-align:left;font-size:.92rem;vertical-align:top}"
            "code{font-size:.8rem;word-break:break-all}"
            "a{color:#14532d}</style></head><body>"
            "<h1>" + e(title) + "</h1>"
            "<p><a href='/'>Intake</a> &middot; " + links + "</p>"
            "<p>Verdict <b>" + e(r.get("verdict")) +
            "</b> &middot; anchor <code>" +
            e(r.get("terminal_anchor")) + "</code> &middot; " +
            str(len(shown)) + " of " + str(len(entries)) +
            " entries shown. A domain's chain page is a filtered "
            "read of the one chain -- the filter is a view, never "
            "a separate record.</p>"
            "<table><tr><th>Seq</th><th>Kind</th><th>Case</th>"
            "<th>Domain</th><th>Hash</th></tr>" + rows +
            "</table></body></html>")
    return body


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        data = json.dumps(obj, indent=1).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def _send_text(self, code, text, ctype):
        data = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        LAST[0] = time.time()
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path)
        p = u.path
        q = parse_qs(u.query)
        if p == "/":
            self._send_text(200, PAGE_HTML, "text/html; charset=utf-8")
        elif p == "/app.js":
            self._send_text(200, APP_JS, "application/javascript")
        elif p == "/domains":
            self._send(200, DOMAINS)
        elif p == "/health":
            self._send(200, {"status": "ok", "service": "recon-intake"})
        elif p == "/replay":
            self._send(200, CHAIN.replay())
        elif p == "/chain":
            dom = (q.get("domain") or [None])[0]
            if dom is not None and dom not in DOMAINS:
                self._send(404, {"error": "unknown domain"})
            else:
                self._send_text(200, chain_page(dom),
                                "text/html; charset=utf-8")
        elif p == "/chain/manifest.json":
            r = CHAIN.replay()
            self._send(200, {"entries": r.get("entries"),
                             "terminal_anchor": r.get("terminal_anchor"),
                             "verdict": r.get("verdict")})
        elif p == "/state":
            self._send(200, {"cases": len(CASES),
                             "documented": sum(
                                 1 for c in CASES.values()
                                 if (c.get("current_disposition") or {})
                                 .get("state") == "DOCUMENTED"),
                             "chain": CHAIN.replay()})
        elif p.startswith("/cases/"):
            c = CASES.get(p[len("/cases/"):])
            if not c:
                self._send(404, {"error": "not found"})
            else:
                view = dict(c)
                latest = (c.get("intakes") or [{}])[-1].get("package") or {}
                at = q.get("at_epoch", [None])[0]
                proj = price_projection(
                    latest.get("pricing"),
                    int(at) if at else now_epoch())
                if proj:
                    view["pricing"] = proj
                self._send(200, view)
        else:
            self._send(404, {"error": "not found"})
    def do_POST(self):
        LAST[0] = time.time()
        try:
            body = json.loads(self.rfile.read(
                int(self.headers.get("Content-Length", 0))) or b"{}")
        except Exception:
            return self._send(400, {"error": "bad json"})
        p = self.path.split("?")[0]
        if p == "/intake":
            code, obj = do_intake(body)
        elif p.startswith("/cases/") and p.endswith("/to-brief"):
            code, obj = do_to_brief(p[len("/cases/"):-len("/to-brief")], body)
        elif p.startswith("/cases/") and p.endswith("/release"):
            code, obj = do_release(p[len("/cases/"):-len("/release")], body)
        else:
            code, obj = 404, {"error": "not found"}
        self._send(code, obj)

def idle_watch():
    while True:
        time.sleep(10)
        if IDLE and time.time() - LAST[0] > IDLE:
            os._exit(0)

if __name__ == "__main__":
    threading.Thread(target=idle_watch, daemon=True).start()
    if os.environ.get("LISTEN_FDS"):
        import socket
        s = socket.socket(fileno=3)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H, bind_and_activate=False)
        srv.socket = s
        srv.server_address = s.getsockname()
        srv.serve_forever()
    else:
        ThreadingHTTPServer(("127.0.0.1", int(
            os.environ.get("RI_PORT", "8810"))), H).serve_forever()
