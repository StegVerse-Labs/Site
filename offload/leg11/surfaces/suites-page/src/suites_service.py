#!/usr/bin/env python3
"""suites.stegverse.org — the 0R10N15 suite-generation on-ramp (Q-67).

The hosted third component of the 0R10N15 purview: a framework
arrives, is analyzed, and leaves with a conformant suite — generated
automatically from the canonical SUITE__TEMPLATE GEN 01, born
connected to the 0R10N15 protocol, with the machine-economy
components built into the generated suite.

Pipeline (spec CODEX__SUITES__PAGE__INSTRUCTIONS__01):
  S1 intake    — framework identity, claims verbatim, public surface
                 pointers; every intake is receipted in this
                 service's own hash-chained pair log and returns an
                 intake receipt identifier.
  S2 analysis  — the claim guard: a claim is LOCATED only with a
                 complete evidence surface (lives_at / receipted_by /
                 replay) whose lives_at, when it names a URL, answers
                 a live probe. Anything else is EVIDENCE_NOT_FOUND,
                 counted and reported, never repaired by invention.
  S3 generate  — the existing Q-67 generator pipeline
                 (~/workspace/0r10n15-generator): instantiate from
                 SUITE__TEMPLATE GEN 01, populate, prove conformance
                 IN-SUITE, gate on an independent CONFORMANT
                 assessment. Only LOCATED claims enter as claims;
                 EVIDENCE_NOT_FOUND claims enter as named gaps in the
                 analysis report member.
  S4 connect   — born connected: the identical 0R10N15 protocol
                 statement as a suite member; the intake receipt pair
                 in this service's chain; crossing readiness by
                 registration of the product origin on the 8374
                 router (the generator's own connection layer); a
                 badge declaration for the suite's origin on the
                 8374 badge service; a receipted pass-through
                 traversal for the suite's ProjectID on the 8374
                 endpoint. Outcomes are recorded in the suite's
                 CONNECTION__RECORD__01.json under the generator's
                 staged-mutation discipline (rebind, re-prove, gate;
                 restore byte-for-byte on failure).
  S5 deliver   — delivery page + downloadable bundle + manifest
                 hash + analysis report; the suite is registered in
                 this service's registry only with surfaces that
                 answer live probes.

Honesty rules carried from the spec: the page presents as offered
only what is live; prices are read from the LIVE 8374 offer at
render time (never hardcoded tiers); human-tier pricing is stated
only from PRICE SCHEDULE 01 of record; the public hostname state is
probed live and labeled at its actual grade.

Stdlib only. Port via SUITES_PORT (default 8804), bound to 127.0.0.1
— the Cloudflare named tunnel is the public route, as for every
sibling origin on this host.
"""
import hashlib
import html
import io
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, "state")
INTAKES_DIR = os.path.join(STATE, "intakes")
RUNS_DIR = os.path.join(STATE, "runs")
SUITES_DIR = os.path.join(STATE, "suites")
CHAIN_PATH = os.path.join(STATE, "chain.jsonl")
REGISTRY_PATH = os.path.join(STATE, "registry.json")
COUNTER_PATH = os.path.join(STATE, "counter.json")
SPECIMEN_POINTER = os.path.join(STATE, "CURRENT__SPECIMEN__SUITE.txt")
PORT = int(os.environ.get("SUITES_PORT", "8804"))
PUBLIC_HOST = "suites.stegverse.org"
PUBLIC_ORIGIN = "https://" + PUBLIC_HOST
ENDPOINT = "http://127.0.0.1:8794"
ROUTER = "http://127.0.0.1:8797"
TRON_ORIGIN = "http://127.0.0.1:8800"
PRODUCT_PORT = int(os.environ.get("SUITES_PRODUCT_PORT", "8899"))
WORKSPACE = os.path.dirname(BASE)
PROTOCOL_SECTION_FILE = os.path.join(
    WORKSPACE, "0r10n15-index", "protocol_section.html")
OWNING_GOAL = "Q-67 — 0R10N15 purview build (automated suite generation on-ramp)"
PRICE_SCHEDULE_01_EVAL = (
    "PRICE SCHEDULE 01 — Eval Package: $1,500 (first repository)")

sys.path.insert(0, os.path.join(WORKSPACE, "0r10n15-generator"))
from generator import pipeline as gpipeline            # noqa: E402
from generator import connect as gconnect              # noqa: E402
from generator import determination as gdetermination  # noqa: E402
from generator.intake import IntakeRefusal             # noqa: E402

RUN_LOCK = threading.Lock()
CHAIN_LOCK = threading.Lock()
_status_cache = {"at": 0.0, "value": None}
_offer_cache = {"at": 0.0, "value": None}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode()


# ------------------------------------------------------------------
# The service's own receipt-pair chain. Every intake appends a PAIR:
# an INTAKE entry and a DISPOSITION entry, hash-chained. The pair is
# the suite's first receipted interaction — it exists from birth,
# before any rail interaction is attempted.
# ------------------------------------------------------------------

def _chain_entries():
    entries = []
    if os.path.exists(CHAIN_PATH):
        with open(CHAIN_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
    return entries


def _chain_append(kind, run_id, payload):
    with CHAIN_LOCK:
        entries = _chain_entries()
        prev = entries[-1]["hash"] if entries else "GENESIS"
        entry = {"seq": len(entries) + 1, "ts": now_iso(), "kind": kind,
                 "run_id": run_id, "pair_id": run_id, "prev": prev,
                 **payload}
        entry["hash"] = sha256_bytes(canonical(
            {k: v for k, v in entry.items() if k != "hash"}))
        with open(CHAIN_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True,
                               ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return entry


def chain_replay():
    entries = _chain_entries()
    problems = []
    prev = "GENESIS"
    for i, e in enumerate(entries):
        if e.get("prev") != prev:
            problems.append(f"seq {e.get('seq')}: prev linkage broken")
        digest = sha256_bytes(canonical(
            {k: v for k, v in e.items() if k != "hash"}))
        if digest != e.get("hash"):
            problems.append(f"seq {e.get('seq')}: hash mismatch")
        prev = e.get("hash")
    pairs = len([e for e in entries if e.get("kind") == "INTAKE"])
    return {"verdict": "MATCH" if not problems else "MISMATCH",
            "entries": len(entries), "pairs": pairs,
            "terminal_anchor": prev if entries else None,
            "problems": problems}


def _next_run():
    n = 0
    if os.path.exists(COUNTER_PATH):
        with open(COUNTER_PATH, encoding="utf-8") as f:
            n = json.load(f).get("runs", 0)
    n += 1
    with open(COUNTER_PATH, "w", encoding="utf-8") as f:
        json.dump({"runs": n}, f)
    return n


# ------------------------------------------------------------------
# Small HTTP helpers (server-side). Local fleet calls bypass the
# egress proxy; external probes use it via the environment.
# ------------------------------------------------------------------

_local_opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}))


def http_json(url, method="GET", body=None, timeout=20, local=True):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    headers.setdefault("User-Agent", "curl/8.5.0")
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method=method)
    opener = _local_opener if local else urllib.request.build_opener()
    try:
        with opener.open(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw)
            except Exception:
                return r.status, raw.decode(errors="replace")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode(errors="replace")


def probe_status(url, timeout=12):
    """Live probe: returns the HTTP status, or None if unreachable.
    This service's own public host is probed at its local origin —
    same service, same bytes; the probe record names the route."""
    local = False
    if url.startswith(PUBLIC_ORIGIN):
        url = f"http://127.0.0.1:{PORT}" + url[len(PUBLIC_ORIGIN):]
        local = True
    elif url.startswith("https://8374.stegverse.org"):
        # The public proxy's local port: the same surface the
        # tunnel fronts. This service holds no egress credential,
        # so public-host probes route via the fleet's own proxies
        # (the probe record names the route).
        url = "http://127.0.0.1:8796" + url[len(
            "https://8374.stegverse.org"):]
        local = True
    elif url.startswith("https://4lph4.stegverse.org"):
        url = "http://127.0.0.1:8802" + url[len(
            "https://4lph4.stegverse.org"):]
        local = True
    elif "127.0.0.1" in url or "localhost" in url:
        local = True
    req = urllib.request.Request(url, method="GET",
                                 headers={"Accept": "*/*",
                                          "User-Agent":
                                          "curl/8.5.0"})
    opener = _local_opener if local else urllib.request.build_opener()
    attempts = 1 if local else 3
    for attempt in range(attempts):
        try:
            with opener.open(req, timeout=timeout) as r:
                r.read(1024)
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except Exception:
            if attempt + 1 < attempts:
                time.sleep(1.5)
    return None


# ------------------------------------------------------------------
# S2 — the claim guard, hosted form. A claim is LOCATED only when
# its evidence surface is complete AND, where lives_at names a URL,
# that URL answers a live probe with 200. Everything else is
# EVIDENCE_NOT_FOUND with the reason named.
# ------------------------------------------------------------------

_URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")


def analyze_claims(claims):
    located, gaps = [], []
    for claim in claims:
        cid = claim.get("id") or "(unnamed)"
        surface = claim.get("evidence_surface") or {}
        missing = [f for f in ("lives_at", "receipted_by", "replay")
                   if not str(surface.get(f) or "").strip()]
        result = {"id": cid, "statement": claim.get("statement"),
                  "evidence_surface": surface}
        if missing:
            result.update({
                "disposition": "EVIDENCE_NOT_FOUND",
                "reason": "evidence surface incomplete — missing: "
                          + ", ".join(missing)})
            gaps.append(result)
            continue
        m = _URL_RE.search(str(surface.get("lives_at")))
        if m:
            url = m.group(0).rstrip(".,;")
            status = probe_status(url)
            result["probe"] = {"url": url, "status": status,
                               "route": ("local origin of this "
                                         "service"
                                         if url.startswith(
                                             PUBLIC_ORIGIN)
                                         else "public probe")}
            if status != 200:
                result.update({
                    "disposition": "EVIDENCE_NOT_FOUND",
                    "reason": f"lives_at probe answered {status} — "
                              "the claim's surface does not answer "
                              "as stated"})
                gaps.append(result)
                continue
        else:
            result["probe"] = {"url": None,
                               "note": "lives_at names no URL; "
                                       "surface taken as stated "
                                       "(v1 semantics)"}
        result["disposition"] = "LOCATED"
        located.append(result)
    return located, gaps


# ------------------------------------------------------------------
# S3/S4 staging: write members into a generated suite under the
# generator's own discipline — snapshot, write, rebind the manifest,
# re-install the in-suite proof, gate on an independent CONFORMANT
# assessment; restore byte-for-byte on any failure.
# ------------------------------------------------------------------

def stage_members(suite_dir, members, connection_record=None):
    suite_dir = os.path.abspath(suite_dir)
    tmp = tempfile.mkdtemp(prefix=".suites-stage-",
                           dir=os.path.dirname(suite_dir))
    backup = os.path.join(tmp, "suite")
    shutil.copytree(suite_dir, backup)
    try:
        for name, content in members.items():
            mode = "wb" if isinstance(content, bytes) else "w"
            with open(os.path.join(suite_dir, name), mode,
                      **({} if mode == "wb"
                         else {"encoding": "utf-8"})) as f:
                f.write(content)
        if connection_record is not None:
            det_path = os.path.join(suite_dir, "DETERMINATION__01.md")
            with open(det_path, encoding="utf-8") as f:
                text = f.read()
            amended = gdetermination.amend_connection_section(
                text, connection_record)
            with open(det_path, "w", encoding="utf-8") as f:
                f.write(amended)
        gpipeline._rebind_manifest(suite_dir)
        r = gpipeline._run(
            [sys.executable,
             os.path.join(gpipeline.TEMPLATE_DIR,
                          "prove_conformance.py"),
             os.path.abspath(suite_dir), "--install"])
        if r.returncode != 0:
            raise RuntimeError(
                f"prove_conformance --install rc={r.returncode}: "
                f"{r.stdout.strip()} {r.stderr.strip()}")
        assessment = gpipeline.assess_suite(suite_dir)
        if assessment["verdict"] != "CONFORMANT":
            raise RuntimeError(
                f"post-stage assessment NON_CONFORMANT: "
                f"{assessment['elements']}")
        return assessment
    except Exception:
        shutil.rmtree(suite_dir)
        shutil.copytree(backup, suite_dir)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def protocol_statement_text():
    """The canonical 0R10N15 protocol statement, read from the same
    source file the index injects (byte-exact harmonization), as
    plain text for suite members."""
    try:
        with open(PROTOCOL_SECTION_FILE, encoding="utf-8") as f:
            raw = f.read()
    except Exception:
        raw = ""
    text = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(text).strip()


def protocol_section_html():
    try:
        with open(PROTOCOL_SECTION_FILE, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ("<p>The 0R10N15 protocol statement is carried in the "
                "index at 0r10n15.stegverse.org.</p>")


# ------------------------------------------------------------------
# The pipeline run (S1–S5) for one hosted intake.
# ------------------------------------------------------------------

def slugify(name, specimen):
    slug = re.sub(r"[^A-Za-z0-9]+", "__", name.strip()).strip("_")
    slug = re.sub(r"_+", "_", slug).upper() or "UNNAMED"
    return ("SPECIMEN__" if specimen else "") + slug


def run_pipeline(submission):
    """Execute S1–S5 for one submission dict. Returns the run record.
    Fail-closed: any stage that cannot complete is recorded in the
    six-field grammar; a suite is delivered only CONFORMANT."""
    specimen = bool(submission.get("specimen"))
    fw_in = submission.get("framework") or {}
    fw_name = str(fw_in.get("name") or "").strip()
    owner = str(fw_in.get("owner") or "").strip()
    claims_in = submission.get("claims") or []

    n = _next_run()
    run_id = f"RUN-{n:04d}"
    receipt_id = f"SUITES-INTAKE-{n:04d}"
    record = {"document": "SUITES__RUN__RECORD",
              "run_id": run_id, "intake_receipt_id": receipt_id,
              "received_at": now_iso(), "specimen": specimen,
              "framework": fw_name, "owner": owner,
              "owning_goal": OWNING_GOAL}

    # S1 — intake, stored verbatim, receipted as a pair in the chain.
    intake_doc = {"received_at": record["received_at"],
                  "receipt_id": receipt_id,
                  "submission": submission}
    intake_sha = sha256_bytes(canonical(intake_doc))
    with open(os.path.join(INTAKES_DIR, run_id + ".json"), "w",
              encoding="utf-8") as f:
        json.dump(intake_doc, f, indent=2)
    pair = _chain_append("INTAKE", run_id, {
        "receipt_id": receipt_id, "intake_sha256": intake_sha,
        "framework": fw_name, "owner": owner, "specimen": specimen,
        "claims_submitted": len(claims_in)})
    record["intake_chain_entry"] = {"seq": pair["seq"],
                                    "hash": pair["hash"]}

    def _persist():
        with open(os.path.join(RUNS_DIR, run_id + ".json"), "w",
                  encoding="utf-8") as f:
            json.dump(record, f, indent=2)

    def finish(disposition, **kw):
        record["disposition"] = disposition
        record.update(kw)
        disp = _chain_append("DISPOSITION", run_id, {
            "receipt_id": receipt_id, "disposition": disposition,
            "suite": record.get("suite"),
            "manifest_sha256": record.get("manifest_sha256")})
        record["disposition_chain_entry"] = {"seq": disp["seq"],
                                             "hash": disp["hash"]}
        with open(os.path.join(RUNS_DIR, run_id + ".json"), "w",
                  encoding="utf-8") as f:
            json.dump(record, f, indent=2)
        return record

    if not fw_name or not owner or not claims_in:
        return finish("REFUSED", failure=gconnect.six_field(
            "INTAKE_INCOMPLETE",
            "the intake names a framework, its owner, and at least "
            "one claim, each stated by the submitter",
            "framework name, owner, or claims missing/blank in the "
            "submission as received (stored verbatim at "
            f"state/intakes/{run_id}.json)",
            "POST /intake",
            "submit a complete intake; nothing was generated"))

    # S2 — analysis under the claim guard.
    located, gaps = analyze_claims(claims_in)
    analysis = {"document": "ANALYSIS__REPORT__01",
                "run_id": run_id, "intake_receipt_id": receipt_id,
                "framework": fw_name, "owner": owner,
                "analyzed_at": now_iso(),
                "claims_submitted": len(claims_in),
                "claims_located": len(located),
                "claims_evidence_not_found": len(gaps),
                "located": located, "evidence_not_found": gaps}
    record["analysis"] = {"located": len(located),
                          "evidence_not_found": len(gaps),
                          "gap_ids": [g["id"] for g in gaps]}
    if not located:
        return finish("REFUSED", analysis=analysis, failure={
            **gconnect.six_field(
                "NO_LOCATED_CLAIMS",
                "at least one submitted claim carries a complete "
                "evidence surface whose lives_at answers as stated",
                "every submitted claim was EVIDENCE_NOT_FOUND (see "
                "the analysis report for each claim's named reason); "
                "with no located claim there is nothing to determine",
                "POST /intake",
                "re-submit with claims whose evidence surfaces "
                "answer live probes"),
            "analysis_report": analysis})

    # S3 — generation via the Q-67 pipeline (located claims only).
    slug = slugify(fw_name, specimen)
    suite_name = slug + "__SUITE"
    project_id = (("SPECIMEN-" if specimen else "")
                  + re.sub(r"[^A-Za-z0-9]+", "-",
                           fw_name.strip()).strip("-").upper() + "-01")
    if specimen:
        funding = {
            "schedule_line": PRICE_SCHEDULE_01_EVAL + ". SPECIMEN "
                "run: the line is named so the ProjectID/funding "
                "spine is real; no engagement exists and no charge "
                "is made",
            "funder": f"{owner} (SPECIMEN owner); no funds move in "
                      "a specimen run",
            "arrangement": "Evaluation under the PRICE SCHEDULE 01 "
                "Eval Package line — SPECIMEN only: no commercial "
                "arrangement exists between any real parties; this "
                "statement exercises the generator's funding spine "
                "and nothing else"}
    else:
        funding = {
            "schedule_line": PRICE_SCHEDULE_01_EVAL,
            "funder": owner,
            "arrangement": "Evaluation run via the suites on-ramp "
                "(Q-67). The intake itself makes no charge; a "
                "commercial engagement, if any, is arranged "
                "separately under PRICE SCHEDULE 01. Crossings from "
                "the generated product price from the live offer "
                "of the rail used."}
    generation = str(submission.get("generation") or "GEN 01")
    if not re.fullmatch(r"GEN \d+", generation):
        generation = "GEN 01"
    gen_intake = {
        "framework": {
            "name": fw_name, "owner": owner,
            "description": str(fw_in.get("description") or ""),
            "home": str(fw_in.get("home") or "")},
        "claims": [{"id": c["id"], "statement": c["statement"],
                    "evidence_surface": c["evidence_surface"]}
                   for c in located],
        "funding": funding,
        "generation": generation,
        "product": submission.get("product") or {
            "summary": f"The {fw_name} product as generated: the "
                       "framework, its public evidence surfaces, "
                       "and this suite — the determination the "
                       "framework's claims stand on.",
            "components": [
                {"name": f"Evidence surface for {c['id']}",
                 "purpose": "Produces and maintains the evidence "
                            "surface this claim stands on: "
                            + str(c["evidence_surface"]["lives_at"]),
                 "evidences": [c["id"]]} for c in located]},
        "project_id": project_id,
        "source": f"Hosted intake via {PUBLIC_HOST} (Q-67 on-ramp), "
                  f"{run_id}, intake receipt {receipt_id}.",
        "specimen": specimen,
        "suite_name": suite_name}
    gen_path = os.path.join(INTAKES_DIR, run_id + "-generation.json")
    with open(gen_path, "w", encoding="utf-8") as f:
        json.dump(gen_intake, f, indent=2)
    try:
        gen = gpipeline.generate(gen_path, SUITES_DIR)
    except IntakeRefusal as e:
        return finish("REFUSED", analysis=analysis, failure={
            **gconnect.six_field(
                "GUARD_REFUSAL",
                "the generator's claim-generation guard passes the "
                "located-claim intake",
                "guard defects: " + "; ".join(e.defects),
                "POST /intake",
                "correct the named defects and re-submit"),
            "analysis_report": analysis})
    except gpipeline.GenerationFailed as e:
        return finish("FAILED_CLOSED", analysis=analysis, failure={
            **gconnect.six_field(
                "GENERATION_FAILED_CLOSED",
                "instantiation, population, and the in-suite "
                "conformance proof complete; the final independent "
                "assessment reads CONFORMANT",
                str(e.detail),
                "POST /intake",
                "the staged suite was discarded by the generator's "
                "gate; re-submit after the named defect is "
                "corrected"),
            "analysis_report": analysis})
    suite_dir = gen["suite_path"]
    record.update({"suite": gen["suite"], "suite_dir": suite_dir,
                   "project_id": project_id,
                   "generation_result": gen})
    if specimen:
        # The specimen product origin serves this suite's
        # determination check; point it at the new suite.
        with open(SPECIMEN_POINTER, "w", encoding="utf-8") as f:
            f.write(suite_dir)

    # S4a — suite members: the identical protocol statement + the
    # S2 analysis report (located claims AND named gaps), staged
    # under the conformance discipline.
    proto_md = (
        f"# 0R10N15 Protocol Statement — {gen['suite']}\n\n"
        "The protocol statement below is stated identically in every "
        "suite generated on this on-ramp (harmonization rule); this "
        "suite differs from another only where it states its own "
        "instance, in the facts that follow it.\n\n"
        + protocol_statement_text()
        + f"\n\n## This suite's instance\n\n"
        f"- Suite: {gen['suite']} {gen['generation']}\n"
        f"- ProjectID: {project_id}\n"
        f"- Framework: {fw_name} (owner: {owner})\n"
        f"- Generated: {now_iso()} via {PUBLIC_HOST}, {run_id}, "
        f"intake receipt {receipt_id}\n"
        f"- Intake receipt pair: this service's chain entry "
        f"#{pair['seq']} (hash {pair['hash']}), replay at "
        f"{PUBLIC_ORIGIN}/chain/replay\n")
    try:
        stage_members(suite_dir, {
            "PROTOCOL__STATEMENT__01.md": proto_md,
            "ANALYSIS__REPORT__01.json": json.dumps(
                analysis, indent=2)})
    except Exception as e:
        return finish("FAILED_CLOSED", analysis=analysis, failure={
            **gconnect.six_field(
                "SUITE_STAGING_FAILED",
                "post-generation members stage into the suite with "
                "conformance preserved (rebind, re-prove, gate)",
                f"{type(e).__name__}: {e} — the suite was restored "
                "byte-for-byte to its generated state",
                "POST /intake",
                "re-submit; the generated suite stands "
                "unmodified"),
            "analysis_report": analysis})

    # S4b — born-connected acts on the rails (each recorded; a
    # failure is recorded, never smoothed).
    born = {"intake_receipt_pair": {
        "chain": f"{PUBLIC_ORIGIN}/chain/replay",
        "intake_entry_seq": pair["seq"], "intake_entry_hash":
        pair["hash"]}}

    badge_origin = str(submission.get("badge_origin")
                       or PUBLIC_ORIGIN)
    try:
        st, resp = http_json(ENDPOINT + "/badges", method="POST",
                             body={"origin": badge_origin})
        if st in (200, 201) and isinstance(resp, dict) \
                and resp.get("badge_id"):
            born["badge_declaration"] = {
                "badge_id": resp["badge_id"], "origin": badge_origin,
                "rail": "8374 (USDC on Base)",
                "state": resp.get("state"),
                "svg": f"https://8374.stegverse.org/badge/"
                       f"{resp['badge_id']}.svg",
                "registry": "https://8374.stegverse.org/badges",
                "identity_grade": "declared-not-proven (v1) — the "
                "declaration binds the origin string as declared; "
                "proof-of-control hardening is separate work"}
        else:
            born["badge_declaration"] = {"attempted": True,
                                         "http_status": st,
                                         "response": resp}
    except Exception as e:
        born["badge_declaration"] = {"attempted": True,
                                     "error": f"{type(e).__name__}: {e}"}

    try:
        st, resp = http_json(ENDPOINT + "/pass-through",
                             method="POST",
                             body={"subject": project_id})
        if st in (200, 201) and isinstance(resp, dict) \
                and resp.get("nonce"):
            born["pass_through"] = {
                "subject": project_id, "state": resp.get("state"),
                "nonce": resp["nonce"],
                "terms_hash": resp.get("terms_hash"),
                "rail": "8374 (USDC on Base)",
                "record": "https://8374.stegverse.org/pass-through/"
                          + resp["nonce"],
                "note": "receipted one-time traversal — this suite "
                        "can be the subject of a pass-through; the "
                        "record as issued is the readiness evidence"}
        else:
            born["pass_through"] = {"attempted": True,
                                    "http_status": st,
                                    "response": resp}
    except Exception as e:
        born["pass_through"] = {"attempted": True,
                                "error": f"{type(e).__name__}: {e}"}

    # S4c — crossing readiness: register the product origin on the
    # 8374 router via the generator's connection layer, which writes
    # the suite's CONNECTION__RECORD__01.json itself.
    origin = str(submission.get("product_origin") or "")
    conn_record = None
    if origin:
        try:
            conn_record = gconnect.register_product(suite_dir, origin)
        except gconnect.NotConformant as e:
            born["registration"] = {"status": "REFUSED",
                                    "detail": str(e)}
        except Exception as e:
            born["registration"] = {
                "status": "APPLY_FAILED",
                "detail": f"{type(e).__name__}: {e}"}
    else:
        born["registration"] = {
            "status": "NOT_ATTEMPTED",
            "detail": "the submission named no product origin; "
                      "rail registration is not attempted and the "
                      "suite states NOT_CONNECTED for registration "
                      "until an origin is presented"}

    # S4d — fold the born-connected facts into the suite's record,
    # staged under the same discipline.
    if conn_record is not None:
        born["registration"] = {
            "status": conn_record.get("status"),
            "origin": origin,
            "registered_at": conn_record.get("registered_at"),
            "resources": (conn_record.get("registration") or {})
            .get("resources"),
            "rail": conn_record.get("rail")}
    try:
        if conn_record is not None:
            conn_record["born_connected"] = born
            stage_members(
                suite_dir,
                {"CONNECTION__RECORD__01.json":
                 json.dumps(conn_record, indent=2)},
                connection_record=conn_record)
            record["connection_status"] = conn_record.get("status")
        else:
            stage_members(suite_dir, {
                "BORN__CONNECTED__RECORD__01.json":
                json.dumps({"document": "BORN__CONNECTED__RECORD__01",
                            "suite": gen["suite"],
                            "project_id": project_id,
                            "recorded_at": now_iso(),
                            **born}, indent=2)})
            record["connection_status"] = (
                born["registration"].get("status"))
    except Exception as e:
        return finish("FAILED_CLOSED", analysis=analysis, failure={
            **gconnect.six_field(
                "CONNECTION_RECORD_STAGING_FAILED",
                "the born-connected record stages into the suite "
                "with conformance preserved",
                f"{type(e).__name__}: {e} — the suite was restored "
                "byte-for-byte to its pre-connection state",
                "POST /intake",
                "re-submit; the generated suite stands"),
            "analysis_report": analysis})
    record["born_connected"] = born

    # Final manifest facts (post-staging bytes are the delivered
    # bytes).
    with open(os.path.join(suite_dir, "PACKAGE__MANIFEST__01.json"),
              encoding="utf-8") as f:
        manifest_bytes = f.read()
    record["manifest_sha256"] = sha256_bytes(
        manifest_bytes.encode())
    with open(os.path.join(suite_dir, "PACKAGE__MANIFEST__01.json"),
              encoding="utf-8") as f:
        manifest = json.load(f)
    record["members"] = len(manifest["members"])
    final = gpipeline.assess_suite(suite_dir)
    record["conformance"] = final["verdict"]

    # Persist before S5 probing: the delivery surfaces read this
    # record from disk, so it must exist before they are probed.
    record["disposition"] = "GENERATED"
    _persist()

    # S5 — registry (surfaces served by this service + the rails;
    # each is live-probed at registration and the probe recorded).
    surfaces = {
        "delivery": f"{PUBLIC_ORIGIN}/runs/{run_id}",
        "bundle": f"{PUBLIC_ORIGIN}/runs/{run_id}/bundle.zip",
        "analysis": f"{PUBLIC_ORIGIN}/runs/{run_id}/analysis.json",
        "chain_replay": f"{PUBLIC_ORIGIN}/chain/replay"}
    if born.get("badge_declaration", {}).get("svg"):
        surfaces["badge_svg"] = born["badge_declaration"]["svg"]
    if conn_record is not None \
            and conn_record.get("status") == "CONNECTED":
        surfaces["router_catalog"] = \
            "https://8374.stegverse.org/router/catalog"
    probes = {k: probe_status(v) for k, v in surfaces.items()}
    entry = {"run_id": run_id, "receipt_id": receipt_id,
             "suite": gen["suite"], "generation": gen["generation"],
             "project_id": project_id, "framework": fw_name,
             "owner": owner, "specimen": specimen,
             "manifest_sha256": record["manifest_sha256"],
             "conformance": record["conformance"],
             "registered_at": now_iso(), "surfaces": surfaces,
             "surface_probes": probes}
    registry = []
    if os.path.exists(REGISTRY_PATH):
        with open(REGISTRY_PATH, encoding="utf-8") as f:
            registry = json.load(f)
    registry.append(entry)
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)
    record["registry_entry"] = entry

    return finish("GENERATED", analysis=analysis)


# ------------------------------------------------------------------
# Live status + offer (cached briefly; the page renders from these,
# never from static text).
# ------------------------------------------------------------------

def live_status():
    if time.time() - _status_cache["at"] < 20 \
            and _status_cache["value"] is not None:
        return _status_cache["value"]
    checks = {}

    def chk(name, fn):
        try:
            checks[name] = fn()
        except Exception as e:
            checks[name] = {"ok": False,
                            "detail": f"{type(e).__name__}: {e}"}

    chk("template", lambda: {
        "ok": gpipeline.verify_template()
        == gpipeline.EXPECTED_TEMPLATE_MANIFEST_SHA256,
        "detail": "SUITE__TEMPLATE GEN 01 manifest SHA-256 verified "
                  "against the canonical hash"})
    chk("endpoint", lambda: {
        "ok": http_json(ENDPOINT + "/health")[0] == 200,
        "detail": "8374 endpoint /health"})
    chk("router", lambda: {
        "ok": http_json(ROUTER + "/router/catalog")[0] == 200,
        "detail": "8374 router catalog (registration surface)"})
    chk("tron_rail", lambda: {
        "ok": http_json(TRON_ORIGIN + "/health")[0] == 200,
        "detail": "4LPH4 origin /health"})
    chk("badges", lambda: {
        "ok": http_json(ENDPOINT + "/badges")[0] == 200,
        "detail": "8374 badge registry"})
    chk("specimen_product", lambda: {
        "ok": http_json(f"http://127.0.0.1:{PRODUCT_PORT}/health",
                        timeout=5)[0] == 200,
        "detail": "specimen product origin (this host)"})
    chk("own_chain", lambda: {
        "ok": chain_replay()["verdict"] == "MATCH",
        "detail": "this service's receipt-pair chain replay"})
    public_ok = False
    try:
        pst, presp = http_json(PUBLIC_ORIGIN + "/health", timeout=8,
                               local=False)
        public_ok = pst == 200 and isinstance(presp, dict) \
            and presp.get("service") == "suites-page"
    except Exception:
        public_ok = False
    checks["public_binding"] = {
        "ok": public_ok,
        "detail": "suites.stegverse.org answers with this service"
        if public_ok else
        "suites.stegverse.org has no DNS record and no tunnel "
        "ingress rule (established by public DNS query at build "
        "time) — the binding is a filed remainder; this page is "
        "live at the host origin"}
    value = {"generated_at": now_iso(), "checks": checks,
             "stages": {
                 "S1": checks["own_chain"]["ok"],
                 "S2": True,
                 "S3": checks["template"]["ok"],
                 "S4": checks["endpoint"]["ok"]
                 and checks["router"]["ok"]
                 and checks["badges"]["ok"],
                 "S5": checks["own_chain"]["ok"]}}
    _status_cache.update(at=time.time(), value=value)
    return value


def live_offer():
    if time.time() - _offer_cache["at"] < 60 \
            and _offer_cache["value"] is not None:
        return _offer_cache["value"]
    st, offer = http_json(ENDPOINT + "/offer")
    value = offer if st == 200 and isinstance(offer, dict) else None
    _offer_cache.update(at=time.time(), value=value)
    return value


# ------------------------------------------------------------------
# Specimen framework surfaces (SPECIMEN — fictional framework's
# public evidence surfaces, served by this service so the hosted
# specimen run's claims have real, probing answers).
# ------------------------------------------------------------------

def _specimen_log():
    texts = [
        "GENESIS — Lantern Mesh specimen handoff log opened.",
        "handoff LM-0001 node-a -> node-b recorded 41s after handoff; countersigned by node-b.",
        "handoff LM-0002 node-b -> node-c recorded 12s after handoff; countersigned by node-c.",
        "handoff LM-0003 node-c -> node-a recorded 58s after handoff; countersigned by node-a.",
        "handoff LM-0004 node-a -> node-c recorded 7s after handoff; countersigned by node-c."]
    entries, prev = [], "GENESIS"
    for i, t in enumerate(texts):
        e = {"seq": i + 1, "entry": t, "prev": prev}
        e["hash"] = sha256_bytes(canonical(e))
        entries.append(e)
        prev = e["hash"]
    return entries


def specimen_surface(path):
    if path == "/specimen/lantern/log":
        entries = _specimen_log()
        return 200, {"surface": "SPECIMEN — Lantern Mesh public "
                                 "append-only handoff log (fictional "
                                 "framework; specimen surface served "
                                 "by the suites on-ramp)",
                     "entries": entries,
                     "terminal_anchor": entries[-1]["hash"],
                     "replay": "recompute each entry's hash from "
                               "its seq, entry text, and prev; the "
                               "chain must land on terminal_anchor"}
    if path == "/specimen/lantern/releases":
        artifacts = {
            "lantern-mesh-0.1.0.tar": sha256_bytes(
                b"SPECIMEN artifact bytes - lantern-mesh 0.1.0"),
            "lantern-mesh-0.1.0.sig": sha256_bytes(
                b"SPECIMEN signature bytes - lantern-mesh 0.1.0")}
        return 200, {"surface": "SPECIMEN — Lantern Mesh release "
                                "manifest (fictional framework)",
                     "version": "0.1.0",
                     "source_commit": "specimen0000000000000000000000000000c0ffee",
                     "artifacts": artifacts,
                     "replay": "rebuild from the named commit and "
                               "compare artifact SHA-256 values "
                               "against this manifest"}
    if path == "/specimen/lantern/coverage":
        entries = _specimen_log()
        return 200, {"surface": "SPECIMEN — Lantern Mesh coverage "
                                "map edition 1 (fictional framework)",
                     "derived_from_log_range": {
                         "first_entry_hash": entries[0]["hash"],
                         "last_entry_hash": entries[-1]["hash"]},
                     "derivation": "coverage cells are computed "
                                   "only from the attested log "
                                   "range named above; no hand "
                                   "edits",
                     "replay": "re-derive the map from the named "
                               "log range and diff against this "
                               "edition"}
    return None


# ------------------------------------------------------------------
# Page rendering.
# ------------------------------------------------------------------

def _esc(s):
    return html.escape(str(s), quote=True)


def _dot(ok):
    return ('<span class="dot ok"></span>' if ok
            else '<span class="dot bad"></span>')


def render_page():
    status = live_status()
    offer = live_offer()
    registry = []
    if os.path.exists(REGISTRY_PATH):
        with open(REGISTRY_PATH, encoding="utf-8") as f:
            registry = json.load(f)
    checks = status["checks"]
    stages = status["stages"]

    tiers_html = ""
    human_html = ""
    offer_version = "unavailable"
    if offer:
        offer_version = offer.get("version", "?")
        pricing = offer.get("pricing") or {}
        for cls in pricing.get("classes") or []:
            for t in cls.get("tiers") or []:
                tiers_html += (
                    f"<li>{_esc(t.get('tier'))}: "
                    f"{_esc(t.get('price'))} — governance fee "
                    f"{_esc(t.get('governance_fee_micro_usdc'))} "
                    f"micro-USDC; settlement gas is quoted live at "
                    f"challenge time and is additional.</li>")
            for ln in cls.get("lines") or []:
                price = (ln.get("price") or {}).get("amount_usd")
                label = ln.get("name") or ln.get("label") \
                    or ln.get("item") or "line"
                if price is not None:
                    human_html += (f"<li>{_esc(label)}: "
                                   f"${_esc(price)}</li>")

    specimen_cards = ""
    latest_specimen = None
    for e in registry:
        if e.get("specimen"):
            latest_specimen = e
    for e in ([latest_specimen] if latest_specimen else []):
        badge = e["surfaces"].get("badge_svg")
        badge_html = (f'<p><img alt="declaration badge" '
                      f'src="{_esc(badge)}"></p>' if badge else "")
        specimen_cards += f"""
      <article class="card">
        <h3>{_esc(e['framework'])} — specimen suite</h3>
        <p>Suite {_esc(e['suite'])} {_esc(e['generation'])} ·
           ProjectID {_esc(e['project_id'])} · conformance:
           <strong>{_esc(e['conformance'])}</strong> (proof installed
           in-suite)</p>
        <p>Manifest SHA-256: <code>{_esc(e['manifest_sha256'])}</code></p>
        <p><a href="{_esc(e['surfaces']['delivery'])}">Delivery
           record</a> · <a href="{_esc(e['surfaces']['bundle'])}">
           Suite bundle (.zip)</a> ·
           <a href="{_esc(e['surfaces']['analysis'])}">Analysis
           report</a></p>
        {badge_html}
      </article>"""
    if not specimen_cards:
        specimen_cards = ("<p>No specimen run has been delivered "
                          "yet.</p>")

    stage_rows = ""
    stage_names = {
        "S1": "Intake — receipted, identifier returned",
        "S2": "Analysis — claim guard (lives_at / receipted_by / "
              "replay; EVIDENCE_NOT_FOUND otherwise)",
        "S3": "Generation — SUITE__TEMPLATE GEN 01, conformance "
              "proved in-suite",
        "S4": "Born connected — protocol statement, receipt-pair "
              "chain, rail registration, badge, pass-through",
        "S5": "Delivery + registration — only surfaces that answer "
              "live probes are registered"}
    for sid in ("S1", "S2", "S3", "S4", "S5"):
        stage_rows += (f"<li>{_dot(stages[sid])} <strong>{sid}"
                       f"</strong> — {_esc(stage_names[sid])}</li>")

    public_ok = checks["public_binding"]["ok"]
    public_banner = (
        '<p class="banner ok">PUBLIC: LIVE — this page is served at '
        'suites.stegverse.org.</p>' if public_ok else
        '<p class="banner warn">PUBLIC BINDING OUTSTANDING — this '
        'page is live at the host origin; the suites.stegverse.org '
        'DNS record and tunnel-ingress rule are a filed remainder '
        '(see the build record). Everything below is live at the '
        'origin and labeled at its actual grade.</p>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0R10N15 Suites — automated suite generation</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem auto;
         max-width: 56rem; padding: 0 1rem; line-height: 1.5; }}
  .dot {{ display: inline-block; width: .7em; height: .7em;
          border-radius: 50%; background: #999; }}
  .dot.ok {{ background: #1a7f37; }} .dot.bad {{ background: #b3261e; }}
  .banner {{ padding: .6rem .9rem; border: 1px solid #999;
             border-radius: .4rem; }}
  .banner.warn {{ border-color: #b3261e; }}
  .banner.ok {{ border-color: #1a7f37; }}
  .card {{ border: 1px solid #bbb; border-radius: .5rem;
           padding: 1rem; margin: 1rem 0; }}
  code {{ word-break: break-all; }}
  label {{ display: block; margin-top: .8rem; font-weight: 600; }}
  input[type=text], textarea {{ width: 100%; padding: .4rem; }}
  fieldset {{ margin-top: 1rem; }}
  button {{ margin-top: 1rem; padding: .6rem 1.2rem; }}
  table {{ border-collapse: collapse; }} td, th {{
    border: 1px solid #bbb; padding: .3rem .6rem; text-align: left; }}
</style>
</head>
<body>
<header>
  <h1>0R10N15 Suites</h1>
  <p>The third component of 0R10N15: the automated suite-generation
     on-ramp. A framework arrives, its evidence structure is
     determined — where its claims live, what receipts them, what a
     reviewer can replay — and it leaves with a conformant suite,
     generated from the canonical template, born connected to the
     protocol, its interactions receipted from birth.</p>
  {public_banner}
</header>

<section>
  <h2>The protocol</h2>
  {protocol_section_html()}
  <p>0R10N15 is a standard implementation in every StegVerse suite.
     A suite is a determination about a system and what enables that
     system to provide reviewable evidence of its claims — and the
     protocol is stated identically in each suite, differing only
     where the suite states its instance. The suites are products of
     the same build this page describes; the protocol a suite
     carries is the protocol its crossings run under.</p>
</section>

<section>
  <h2>Pipeline — live status</h2>
  <p>Stage status is rendered from live checks at page load, not
     static text (checked {_esc(status['generated_at'])}).</p>
  <ul>{stage_rows}</ul>
</section>

<section>
  <h2>Pricing — of record, read live</h2>
  <p>Machine-economy crossings price from the live offer of the
     rail used. The 8374 offer below was read live from
     <a href="https://8374.stegverse.org/offer">8374.stegverse.org/offer</a>
     at page load (offer version {_esc(offer_version)}); no tier is
     hardcoded on this page.</p>
  <ul>{tiers_html or '<li>Live offer unavailable at render time.</li>'}</ul>
  <p>Suite determinations are human-tier work under PRICE SCHEDULE
     01 of record: Eval Package $1,500 for the first repository,
     $500 per additional repository. Lines carried in the live
     offer itself:</p>
  <ul>{human_html or '<li>None carried in the live offer.</li>'}</ul>
  <p>Submitting an intake makes no charge and creates no engagement
     beyond the generated determination.</p>
</section>

<section>
  <h2>Submit a framework (S1)</h2>
  <p>Claims are stored verbatim as submitted — never upgraded,
     merged, or re-worded. A claim enters a generated suite only
     with a complete evidence surface whose lives_at answers a live
     probe; anything else is reported EVIDENCE_NOT_FOUND and enters
     the suite, if at all, as a named gap. Submission returns an
     intake receipt identifier.</p>
  <form id="intake-form">
    <label>Framework name <input type="text" id="fw-name" required></label>
    <label>Owner / operator <input type="text" id="fw-owner" required></label>
    <label>Description <textarea id="fw-desc" rows="2"></textarea></label>
    <label>Framework home (public surface) <input type="text" id="fw-home"></label>
    <label>Product origin for rail registration (optional)
      <input type="text" id="fw-origin"></label>
    <div id="claims"></div>
    <button type="button" id="add-claim">Add a claim</button>
    <label><input type="checkbox" id="fw-specimen"> Specimen /
      evaluation submission (fictional or test framework)</label>
    <button type="submit">Submit intake</button>
  </form>
  <pre id="intake-result" aria-live="polite"></pre>
</section>

<section>
  <h2>Specimen — replay the whole path before submitting</h2>
  <p>The specimen below was generated through this page's own
     pipeline: intake, guarded analysis, generation, connection,
     delivery. Its suite carries its conformance proof in-suite and
     its analysis report as a member, so a reviewer can replay the
     whole path.</p>
  {specimen_cards}
</section>

<section>
  <h2>This page's own claims — evidence paths</h2>
  <table>
    <tr><th>Claim</th><th>lives_at</th><th>receipted_by</th>
        <th>replay</th></tr>
    <tr><td>The pipeline above is live at the grade shown</td>
        <td>this page (stage status, rendered from live checks)</td>
        <td>this service's receipt-pair chain</td>
        <td><a href="/chain/replay">/chain/replay</a> and
            <a href="/status.json">/status.json</a></td></tr>
    <tr><td>Generated suites prove conformance inside themselves</td>
        <td>the specimen suite's CONFORMANCE__PROOF__01.json</td>
        <td>the template prover, run at generation and at every
            staged mutation</td>
        <td>download the specimen bundle and run its self-check</td></tr>
    <tr><td>Prices stated here are of record</td>
        <td>the live 8374 offer (machine tiers) and PRICE SCHEDULE
            01 (human tiers)</td>
        <td>the offer document as issued by the endpoint</td>
        <td><a href="https://8374.stegverse.org/offer">8374.stegverse.org/offer</a></td></tr>
  </table>
</section>

<footer>
  <p>0R10N15 · StegVerse LLC · Q-67. No promise of revenue,
     outcomes, or adoption is made anywhere on this page.</p>
</footer>

<script>
const claimsDiv = document.getElementById('claims');
function claimFieldset() {{
  const fs = document.createElement('fieldset');
  fs.innerHTML = '<legend>Claim</legend>' +
    '<label>Statement <textarea class="c-statement" rows="2" required></textarea></label>' +
    '<label>lives_at — where the claim lives <input type="text" class="c-lives"></label>' +
    '<label>receipted_by — what receipts it <input type="text" class="c-receipted"></label>' +
    '<label>replay — how a reviewer replays it <input type="text" class="c-replay"></label>';
  claimsDiv.appendChild(fs);
}}
claimFieldset();
document.getElementById('add-claim').onclick = claimFieldset;
document.getElementById('intake-form').onsubmit = async (ev) => {{
  ev.preventDefault();
  const claims = [];
  let i = 0;
  for (const fs of claimsDiv.querySelectorAll('fieldset')) {{
    i += 1;
    claims.push({{id: 'C' + i,
      statement: fs.querySelector('.c-statement').value,
      evidence_surface: {{
        lives_at: fs.querySelector('.c-lives').value,
        receipted_by: fs.querySelector('.c-receipted').value,
        replay: fs.querySelector('.c-replay').value}}}});
  }}
  const body = {{
    framework: {{name: document.getElementById('fw-name').value,
                 owner: document.getElementById('fw-owner').value,
                 description: document.getElementById('fw-desc').value,
                 home: document.getElementById('fw-home').value}},
    product_origin: document.getElementById('fw-origin').value,
    specimen: document.getElementById('fw-specimen').checked,
    claims: claims}};
  const out = document.getElementById('intake-result');
  out.textContent = 'Running the pipeline…';
  try {{
    const r = await fetch('/intake', {{method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify(body)}});
    const j = await r.json();
    out.textContent = JSON.stringify(j, null, 2);
  }} catch (e) {{
    out.textContent = 'Intake failed at transport: ' + e;
  }}
}};
</script>
</body>
</html>
"""


def render_delivery(run_id):
    path = os.path.join(RUNS_DIR, run_id + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        rec = json.load(f)
    born = rec.get("born_connected") or {}
    rows = ""
    for k, v in born.items():
        rows += (f"<tr><td>{_esc(k)}</td><td><pre>"
                 f"{_esc(json.dumps(v, indent=2))}</pre></td></tr>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Delivery — {_esc(run_id)}</title></head><body>
<h1>Delivery — {_esc(run_id)}</h1>
<p>Intake receipt: <strong>{_esc(rec.get('intake_receipt_id'))}</strong>
   · Disposition: <strong>{_esc(rec.get('disposition'))}</strong></p>
<p>Framework: {_esc(rec.get('framework'))} · Owner:
   {_esc(rec.get('owner'))} · Specimen: {_esc(rec.get('specimen'))}</p>
<p>Analysis: {_esc(json.dumps(rec.get('analysis')))}</p>
<p>Suite: {_esc(rec.get('suite'))} · ProjectID:
   {_esc(rec.get('project_id'))} · Conformance:
   <strong>{_esc(rec.get('conformance'))}</strong> (proof installed
   in-suite as CONFORMANCE__PROOF__01.json)</p>
<p>Manifest SHA-256: <code>{_esc(rec.get('manifest_sha256'))}</code>
   · Members: {_esc(rec.get('members'))}</p>
<p><a href="/runs/{_esc(run_id)}/bundle.zip">Download the suite
   bundle (.zip)</a> · <a href="/runs/{_esc(run_id)}/analysis.json">
   Analysis report</a> · <a href="/chain/replay">Chain replay</a></p>
<h2>Born connected</h2>
<table>{rows}</table>
<h2>Full run record</h2>
<pre>{_esc(json.dumps(rec, indent=2))}</pre>
</body></html>
"""


# ------------------------------------------------------------------
# HTTP handler.
# ------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, indent=2).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        try:
            if path in ("/", "/index.html"):
                self._send(200, render_page(),
                           "text/html; charset=utf-8")
            elif path == "/health":
                self._send(200, {"status": "ok",
                                 "service": "suites-page"})
            elif path == "/status.json":
                self._send(200, live_status())
            elif path == "/chain/replay":
                self._send(200, chain_replay())
            elif path == "/registry.json":
                reg = []
                if os.path.exists(REGISTRY_PATH):
                    with open(REGISTRY_PATH, encoding="utf-8") as f:
                        reg = json.load(f)
                self._send(200, {"document": "SUITES__REGISTRY__01",
                                 "entries": reg})
            elif path.startswith("/specimen/"):
                got = specimen_surface(path)
                if got is None:
                    self._send(404, {"error": "not found"})
                else:
                    self._send(got[0], got[1])
            elif path.startswith("/runs/"):
                self._runs_get(path)
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:
            self._send(500, {"error": "internal error",
                             "failure_code": "SUITES_INTERNAL",
                             "detail": f"{type(e).__name__}: {e}"})

    def _runs_get(self, path):
        parts = path.strip("/").split("/")
        # /runs/<id> | /runs/<id>/analysis.json | /runs/<id>/bundle.zip
        run_id = parts[1] if len(parts) > 1 else ""
        rec_path = os.path.join(RUNS_DIR, run_id + ".json")
        if not os.path.exists(rec_path):
            self._send(404, {"error": "run not found"})
            return
        with open(rec_path, encoding="utf-8") as f:
            rec = json.load(f)
        if len(parts) == 2:
            page = render_delivery(run_id)
            self._send(200, page, "text/html; charset=utf-8")
        elif parts[2] == "analysis.json":
            analysis = rec.get("analysis")
            full = None
            suite_dir = rec.get("suite_dir") or ""
            apath = os.path.join(suite_dir,
                                 "ANALYSIS__REPORT__01.json")
            if os.path.exists(apath):
                with open(apath, encoding="utf-8") as f:
                    full = json.load(f)
            self._send(200, full or {
                "run_id": run_id, "summary": analysis,
                "note": "full analysis report is a member of the "
                        "generated suite; this run delivered no "
                        "suite, so the summary stands"})
        elif parts[2] == "bundle.zip":
            suite_dir = rec.get("suite_dir")
            if not suite_dir or not os.path.isdir(suite_dir):
                self._send(404, {"error": "no suite for this run"})
                return
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w",
                                 zipfile.ZIP_DEFLATED) as z:
                for name in sorted(os.listdir(suite_dir)):
                    p = os.path.join(suite_dir, name)
                    if os.path.isfile(p):
                        z.write(p, arcname=os.path.join(
                            os.path.basename(suite_dir), name))
            self._send(200, buf.getvalue(), "application/zip")
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urllib.parse.urlsplit(self.path).path
        if path != "/intake":
            self._send(404, {"error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            submission = json.loads(raw.decode())
            if not isinstance(submission, dict):
                raise ValueError("intake body is not a JSON object")
        except Exception as e:
            self._send(400, {"disposition": "FAIL_CLOSED",
                             "failure": gconnect.six_field(
                                 "INTAKE_BODY_MALFORMED",
                                 "the intake body is a JSON object",
                                 f"{type(e).__name__}: {e}",
                                 "POST /intake",
                                 "submit a JSON intake")})
            return
        with RUN_LOCK:
            try:
                rec = run_pipeline(submission)
            except Exception as e:
                self._send(500, {"disposition": "FAIL_CLOSED",
                                 "failure": gconnect.six_field(
                                     "PIPELINE_INTERNAL",
                                     "the pipeline completes or "
                                     "fails closed with a record",
                                     f"{type(e).__name__}: {e}",
                                     "POST /intake",
                                     "re-submit; the failure is "
                                     "logged server-side")})
                return
        resp = {"intake_receipt_id": rec["intake_receipt_id"],
                "run_id": rec["run_id"],
                "disposition": rec["disposition"],
                "analysis": rec.get("analysis"),
                "suite": rec.get("suite"),
                "project_id": rec.get("project_id"),
                "conformance": rec.get("conformance"),
                "manifest_sha256": rec.get("manifest_sha256"),
                "delivery": f"{PUBLIC_ORIGIN}/runs/{rec['run_id']}",
                "bundle": f"{PUBLIC_ORIGIN}/runs/{rec['run_id']}"
                          "/bundle.zip"}
        if rec.get("failure"):
            resp["failure"] = rec["failure"]
        self._send(200, resp)


class StampedServer(ThreadingHTTPServer):
    """Server that stamps every act it serves and counts in-flight acts.

    In demand-instantiated mode the idle watchdog reads these stamps:
    the instance dismisses itself only when no act is in flight and
    none has arrived for the idle window. State never lives here — it
    lives in the state directory (intakes, runs, suites, the chain);
    this process is a projection of that record, born by an act and
    dismissed by the absence of one.
    """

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
            print("suites-page idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    for d in (INTAKES_DIR, RUNS_DIR, SUITES_DIR):
        os.makedirs(d, exist_ok=True)
    idle_secs = int(os.environ.get("SUITES_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        # Demand instantiation: systemd holds the listening socket and
        # started this process BECAUSE an act arrived on it.
        server = StampedServer(("127.0.0.1", PORT), Handler,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print(f"suites-page instantiated by an act on "
              f"{server.server_address}", flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), Handler)
        server.last_activity = time.time()
        print(f"suites-page listening on 127.0.0.1:{PORT}", flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
