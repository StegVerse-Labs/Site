#!/usr/bin/env python3
"""Node-local origin for the system-state projection + the EOS card endpoint.

Binds 127.0.0.1 ONLY. No tunnel, no DNS, no external interface.

Routes:
  GET  /                  -> system-state.html (the projection)
  GET  /system-state.json -> the machine-readable twin
  GET  /receipts          -> receipts.html (the receipt chain over every
                             version of the page; /receipts.html also works)
  GET  /health            -> {"status": "ok", ...}
  GET  /eos/readiness     -> probes the governed receiver path (the SV-011
                             sandbox index readable + the ingress folder
                             reachable) and returns ready / not-ready with
                             the exact failed predicate. The EOS card shows
                             this on its face and enables submission only
                             when the receiver is ready (the HIL shape).
  POST /eos/submit        -> {message, fixture?, sha256?} files a Build
                             Lanes Sandbox (SV-011) ingress item + index
                             entry at INGRESS_ACCEPTED and returns the
                             receiver receipt. When the caller supplies the
                             SHA-256 it computed at the act site, the
                             receiver's own computed hash must equal it or
                             the submission fails closed (NON-ALLOW,
                             MESSAGE_HASH_MISMATCH) and nothing is filed.
  GET  /eos/state?ids=..  -> projects those items' states from the sandbox
                             index (an aimed read at exactly those items).
                             The response also carries an estimated
                             deliberation cadence computed from the index
                             (queue depth, cumulative + trailing-24h
                             determinations, the scheduling bound), labeled
                             an estimate, not a promise; the submit receipt
                             carries the same estimate with the new item's
                             position in the standing batch.

Sandbox carriage (the mechanism): this node is the coordinator seat, which
is the sandbox's append writer of record until a Record Keeper is seated.
A submission is carried by the Drive CLI (hatch_gws_cli), one writer at a
time under a lock, following the index write_rule: read current bytes,
modify, write back, verify by readback.
  1. create the item artifact (markdown) in the SV-011 folder;
  2. download SANDBOX__INDEX__CURRENT.json, append the item entry at
     INGRESS_ACCEPTED, upload it back;
  3. read the index back and verify the entry is present.
There is deliberately NO determination route here: determinations are lane
acts, filed on the item record through the lanes' own sandbox carriage.
This endpoint only projects their state.

Stdlib only.
"""

import hashlib
import json
import os
import signal
import subprocess
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(HERE, "system-state.html")
TWIN_PATH = os.path.join(HERE, "system-state.json")
RECEIPTS_PATH = os.path.join(HERE, "receipts.html")
STEGSTATUS_DIR = os.path.join(HERE, "stegstatus", "out")
STEGSTATUS_HTML = os.path.join(STEGSTATUS_DIR, "status.html")
STEGSTATUS_JSON = os.path.join(STEGSTATUS_DIR, "status.json")
STEGSTATUS_PROOF = os.path.join(STEGSTATUS_DIR, "proof.json")
STEGSTATUS_CLI = os.path.join(HERE, "stegstatus", "stegstatus.py")
STEGSTATUS_PENDING = os.path.join(HERE, "stegstatus", "pending.json")


def _stegstatus_cli(*args, timeout=120):
    """Run the StegStatus tool (framework-alone form) and parse its
    JSON stdout. The hub governs admission; the tool owns the
    projection grammar."""
    out = subprocess.run(["python3", STEGSTATUS_CLI, *args],
                         capture_output=True, text=True,
                         timeout=timeout)
    return json.loads(out.stdout)


def _stegstatus_regen():
    try:
        subprocess.run(["python3", STEGSTATUS_CLI, "generate"],
                       capture_output=True, text=True, timeout=300)
    except Exception:
        pass
RECEIPTS_JSONL = os.path.join(HERE, "receipts.jsonl")
PUBLIC_HTML_PATH = os.path.join(HERE, "system-state-public.html")
PUBLIC_TWIN_PATH = os.path.join(HERE, "system-state-public.json")
PUBLIC_HEAD_PATH = os.path.join(HERE, "public-head.json")
VIEW_KEY_PATH = os.path.join(HERE, "view-key.txt")
LEDGER_PATH = os.path.join(HERE, "eos_items.json")
WIDGET_PATH = os.path.join(HERE, "eos-widget.js")
CHAMBERS_PATH = os.path.join(HERE, "chambers.json")

# HIL Gate plans. The figures are the panel proposal the principal
# quoted on 2026-11-28 and directed built to completion ("Let's
# build this" / "Let's finish this build"); they are carried here as
# the product's published terms on that direction. Tier split is the
# build's packaging definition: Chamber = one chamber; Chambers =
# up to five chambers under one subscription. The filing fee binds
# the receipted filing, never the submission (ingress is
# unconditional); fixtures and the house chamber accrue nothing.
PLANS = {
    "house": {"name": "House chamber (SV-011, public)",
              "monthly_usd": 0, "filing_fee_micro": 0,
              "chambers_included": 1},
    "chamber": {"name": "HIL Gate Chamber",
                "monthly_usd": 29, "filing_fee_micro": 100000,
                "chambers_included": 1},
    "chambers": {"name": "HIL Gate Chambers",
                 "monthly_usd": 79, "filing_fee_micro": 100000,
                 "chambers_included": 5},
}

# Continuations carried on every completed receipt: the filed work's
# next governed surfaces, at their prices of record. Doc Escrow has
# no standalone price — it is the custody component Legal Briefs
# binds, so its continuation is the deposit act inside that flow.
CONTINUATIONS = [
    {"id": "legal-briefs", "name": "Legal Briefs",
     "url": "https://legal-briefs.stegverse.com",
     "terms": "$6 claim + $23 service + 1% escrow (prices of record)",
     "note": "Work that becomes a legal matter continues on the "
             "board: a lawyer claims the brief, documents move "
             "under Doc Escrow custody, settlement is receipted."},
    {"id": "doc-escrow", "name": "Doc Escrow",
     "url": "https://legal-briefs.stegverse.com",
     "terms": "no standalone price — custody rides the Legal "
              "Briefs flow",
     "note": "Deposit the underlying documents under escrow "
             "custody, referenced by hash from the filing; the "
             "table holds records, never the assets."},
]

_KNOWN_INDEX_MAX = {}


def _default_chambers():
    return {
        "chambers": {
            "sv-011": {
                "slug": "sv-011",
                "name": RECEIVER["name"],
                "plan": "house",
                "folder_id": SANDBOX_FOLDER,
                "index_id": INDEX_ID,
                "id_prefix": "SANDBOX-EOS-ITEM-",
                "artifact_prefix": "SANDBOX__EOS__ITEM",
                "state": "ACTIVE",
                "created_at": "2026-11-28",
                "filings": 0,
                "fees_accrued_micro": 0,
                "payment_link": None}},
        "payment_links": {"chamber": None, "chambers": None},
        "payment_rail": {
            "provider": "Stripe",
            "status": "RE_AUTHORIZATION_REQUIRED",
            "detail": ("the Stripe connector's OAuth refresh "
                       "failed with reauthorization_required on "
                       "2026-11-28; subscription payment links are "
                       "minted into payment_links above the moment "
                       "the connection is reauthorized. Filing fees "
                       "accrue in the chamber ledger meanwhile and "
                       "are settleable in full when the rail "
                       "returns — accrual does not wait on the "
                       "rail.")}}


def load_chambers():
    try:
        with open(CHAMBERS_PATH) as f:
            data = json.load(f)
        if isinstance(data, dict) and "chambers" in data:
            return data
    except Exception:
        pass
    return _default_chambers()


def save_chambers(data):
    tmp = CHAMBERS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, CHAMBERS_PATH)


def get_chamber(slug):
    ch = load_chambers()["chambers"].get(slug or "sv-011")
    return ch


def fee_block(chamber, fixture):
    plan = PLANS.get(chamber.get("plan", "house"), PLANS["house"])
    if fixture:
        return {"amount_usd": "0.00", "status": "FIXTURE_NO_CHARGE"}
    if not plan["filing_fee_micro"]:
        return {"amount_usd": "0.00",
                "status": "HOUSE_CHAMBER_NO_CHARGE"}
    return {"amount_usd": "0.10", "status": "ACCRUED_TO_CHAMBER",
            "accrued_micro": plan["filing_fee_micro"],
            "settlement": "accrued to the chamber account; settled "
                          "against the chamber subscription"}
CLI = "/opt/hatch/bin/hatch_gws_cli"
SANDBOX_FOLDER = "1f2yOXsTdnnWhjs6B9eUg24g6yvNKmIHK"
INDEX_ID = "1Rohb4E-RGg9Drhg2SCCKYqYeonqqtdAl"
RECEIVER = {"name": "SV-011 — Build Lanes Sandbox (determination chamber)",
            "folder_id": SANDBOX_FOLDER,
            "index_id": INDEX_ID,
            "index_name": "SANDBOX__INDEX__CURRENT.json",
            "append_writer": "Claude lane (coordinator) — until a Record "
                             "Keeper is seated"}
PORT = 8820
CT = ZoneInfo("America/Chicago")
LOCK = threading.Lock()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_ledger():
    try:
        with open(LEDGER_PATH) as f:
            return json.load(f)
    except Exception:
        return {"items": []}


def save_ledger(led):
    tmp = LEDGER_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(led, f, indent=1)
    os.replace(tmp, LEDGER_PATH)


def cli(*args, timeout=180):
    """Run the Drive CLI; return parsed stdout JSON (retrieved_at stripped).

    The CLI runs in its own process group and a timeout kills the WHOLE
    group: the CLI is a wrapper, and killing only the wrapper leaves the
    worker running as an orphan that clogs the carriage queue (three
    orphaned index reads accumulated on 2026-11-28 that way)."""
    p = subprocess.Popen([CLI] + list(args), stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True,
                         stdin=subprocess.DEVNULL,
                         start_new_session=True)
    try:
        stdout, stderr = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        except Exception:
            pass
        p.wait()
        raise
    if p.returncode != 0:
        raise RuntimeError(f"drive CLI failed: {stderr.strip()[:300]}")
    out = stdout.strip()
    start = out.find("{")
    if start < 0:
        raise RuntimeError(f"drive CLI returned no JSON: {out[:200]}")
    d = json.loads(out[start:])
    if isinstance(d, dict):
        d.pop("retrieved_at", None)
    return d


def read_index(timeout=240, index_id=None):
    return cli("drive", "files", "get", "--params",
               json.dumps({"fileId": index_id or INDEX_ID,
                           "alt": "media"}),
               timeout=timeout)


def write_index(index, index_id=None):
    iid = index_id or INDEX_ID
    tmp = os.path.join(HERE, f".index-upload-{iid[:8]}.json")
    with open(tmp, "w") as f:
        json.dump(index, f, indent=1)
    try:
        return cli("drive", "files", "update", "--params",
                   json.dumps({"fileId": iid}), "--upload", tmp,
                   timeout=240)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def next_item_number(index, ledger):
    n = 0
    for it in index.get("items", []):
        iid = it.get("item_id", "")
        if iid.startswith("SANDBOX-EOS-ITEM-"):
            try:
                n = max(n, int(iid.rsplit("-", 1)[1]))
            except ValueError:
                pass
    for it in ledger.get("items", []):
        try:
            n = max(n, int(it["item_id"].rsplit("-", 1)[1]))
        except Exception:
            pass
    return n + 1


class HashMismatch(Exception):
    """The hash computed at the act site does not equal the receiver's
    own computed hash of the message. Fail closed: nothing is filed."""
    def __init__(self, client_sha, receiver_sha):
        super().__init__("message hash mismatch")
        self.body = {
            "disposition": "NON-ALLOW",
            "failure_code": "MESSAGE_HASH_MISMATCH",
            "failed_predicate": ("the receiver's computed SHA-256 of the "
                                 "message equals the hash computed at the "
                                 "act site"),
            "required_evidence_or_repair": (
                "resubmit the exact message bytes whose hash was computed "
                "at the act site"),
            "retry_entrypoint": "POST /eos/submit with the corrected hash",
            "owning_goal": "SV-011",
            "next_attempt": "caller correction",
            "client_sha256": client_sha,
            "receiver_sha256": receiver_sha}


class ChamberUnknown(Exception):
    """The named chamber does not exist or is not ACTIVE."""
    def __init__(self, slug):
        super().__init__(f"chamber unknown: {slug}")
        self.body = {
            "disposition": "NON-ALLOW",
            "failure_code": "CHAMBER_NOT_FOUND",
            "failed_predicate": ("the named chamber exists in the "
                                 "chamber registry and is ACTIVE"),
            "required_evidence_or_repair": (
                "submit to an ACTIVE chamber slug from "
                "GET /eos/chambers, or provision the chamber first"),
            "retry_entrypoint": "GET /eos/chambers",
            "owning_goal": "HIL-GATE",
            "next_attempt": "caller correction",
            "chamber": slug}


def _carry_submission(message, chamber, item_id, num, fixture, sha):
    """The carriage half of a submission: read the chamber index,
    create the artifact in the chamber folder, verify it by
    readback, append the index entry, verify by readback. Runs in
    the background thread spawned by submit_async; returns the
    completed receipt dict. Raises on any failed predicate."""
    folder = chamber["folder_id"]
    index_id = chamber["index_id"]
    house = chamber["slug"] == "sv-011"
    index = read_index(index_id=index_id)
    _note_index_max(chamber, index)
    existing = [i for i in index.get("items", [])
                if i.get("item_id") == item_id]
    if existing:
        ref = existing[0].get("artifact_ref") or {}
        if ref.get("message_sha256") == sha:
            return _receipt_from_index(chamber, existing[0])
        raise RuntimeError(f"item id collision at {item_id}")
    opened = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    title = " ".join(message.split())[:110]
    artifact_name = f"{chamber['artifact_prefix']}__{num:03d}.md"
    body = (
            f"# {artifact_name}\n\n"
            f"- item_id: {item_id}\n"
            + (f"- channel: EOS card on the system-state projection hub "
               f"(node-local page, this node)\n"
               f"- submitter: EOS — the EcOSystem Chat (via the hub's EOS card)\n"
               if house else
               f"- channel: HIL Gate hash-confirmed intake "
               f"(chamber {chamber['slug']})\n"
               f"- submitter: chamber {chamber['slug']} — "
               f"{chamber['name']}\n")
            + f"- addressed_to: EOS / Build Lanes deliberation\n"
            f"- state: INGRESS_ACCEPTED\n"
            f"- append_writer: Claude lane (coordinator) — until a Record "
            f"Keeper is seated\n"
            + ("- FIXTURE: this item is a fixture-grade round-trip "
               "demonstration, not a real question to the lanes.\n"
               if fixture else "")
            + f"- message_sha256: {sha}\n\n"
            f"## Message\n\n{message}\n\n"
            f"## Deliberation\n\nReviewed in batches at lane entry: a lane "
            f"entering the sandbox takes the standing batch (all items at "
            f"INGRESS_ACCEPTED, oldest first), records its batch claim on "
            f"each item's index entry, deliberates each, and files each "
            f"determination on the item's index entry.\n")
    tmp = os.path.join(HERE, f".eos-item-{chamber['slug']}-{num:03d}.md")
    with open(tmp, "w") as f:
        f.write(body)
    try:
        created = cli("drive", "files", "create", "--json",
                      json.dumps({"name": artifact_name,
                                  "parents": [folder]}),
                      "--upload", tmp, timeout=240)
    finally:
        os.remove(tmp)
    art_id = created.get("id")
    # verify placement + stored size via folder list readback
    listing = cli("drive", "files", "list", "--params", json.dumps({
        "q": f"'{folder}' in parents and name = '{artifact_name}'",
        "fields": "files(id,name,size,md5Checksum,parents)"}),
        timeout=240)
    files = listing.get("files", [])
    if not files:
        raise RuntimeError("item artifact not found on readback")
    art = files[0]
    art_id = art["id"]
    entry = {
        "item_id": item_id,
        "title": ("[FIXTURE] " if fixture else "") +
                 ("EOS card submission: " if house else
                  "HIL Gate filing: ") + title,
        "submitter": ("EOS — the EcOSystem Chat (system-state hub "
                      "EOS card)" if house else
                      f"HIL Gate chamber {chamber['slug']}"),
        "addressed_to": "EOS / Build Lanes deliberation",
        "opened": opened,
        "submitted_at": now_iso(),
        "state": "INGRESS_ACCEPTED",
        "five_stage_state": "INGRESS_ACCEPTED",
        "response_class": "INSTANT",
        "batch_claim": None,
        "artifact": artifact_name,
        "artifact_ref": {"drive_id": art_id,
                         "bytes": int(art.get("size", 0)),
                         "md5": art.get("md5Checksum"),
                         "message_sha256": sha},
        "append_writer": "Claude lane (coordinator) — until a Record "
                         "Keeper is seated",
        "responses": {},
        "determination": None,
        "fixture": bool(fixture),
        "chamber": chamber["slug"],
        "note": "Ingress is unconditional: filed by the hub endpoint "
                "without gating; governance binds the deliberation. "
                "BATCH REVIEW: submissions accumulate at INGRESS_ACCEPTED; "
                "a lane entering the sandbox takes the standing batch "
                "(all standing items, oldest first) by recording a batch "
                "claim on each item (batch_claim {lane, claimed_at, "
                "batch_id}, state -> CLAIMED), deliberates each, and "
                "files each determination on the item's index entry "
                "(determination {...}, state -> DELIBERATED).",
    }
    index.setdefault("items", []).append(entry)
    write_index(index, index_id=index_id)
    back = read_index(index_id=index_id)
    _note_index_max(chamber, back)
    found = [i for i in back.get("items", [])
             if i.get("item_id") == item_id]
    if not found:
        raise RuntimeError("index readback does not carry the new entry")
    receiver = RECEIVER if house else {
        "name": chamber["name"], "folder_id": folder,
        "index_id": index_id,
        "append_writer": "Claude lane (coordinator) — until a Record "
                         "Keeper is seated"}
    receipt = {"item_id": item_id, "state": "INGRESS_ACCEPTED",
               "chamber": chamber["slug"],
               "artifact": artifact_name, "artifact_drive_id": art_id,
               "artifact_bytes": int(art.get("size", 0)),
               "artifact_md5": art.get("md5Checksum"),
               "message_sha256": sha,
               "receiver": receiver,
               "submitted_at": now_iso(), "fixture": bool(fixture),
               "fee": fee_block(chamber, fixture),
               "continuations": CONTINUATIONS,
               "fence": ("Ingress accepted at the receiver. This "
                         "receipt proves filing only — not review and "
                         "not a determination; deliberation is a "
                         "separate lifecycle predicate, projected in "
                         "the output window from the receiver's "
                         "record.")}
    if house:
        receipt["cadence"] = cadence_from_index(back,
                                                focus_item_id=item_id)
    return receipt


def _note_index_max(chamber, index):
    n = _KNOWN_INDEX_MAX.get(chamber["slug"], 0)
    prefix = chamber["id_prefix"]
    for it in index.get("items", []):
        iid = str(it.get("item_id", ""))
        if iid.startswith(prefix):
            try:
                n = max(n, int(iid[len(prefix):]))
            except ValueError:
                pass
    _KNOWN_INDEX_MAX[chamber["slug"]] = n


def _receipt_from_index(chamber, entry):
    ref = entry.get("artifact_ref") or {}
    receiver = RECEIVER if chamber["slug"] == "sv-011" else {
        "name": chamber["name"], "folder_id": chamber["folder_id"],
        "index_id": chamber["index_id"],
        "append_writer": "Claude lane (coordinator) — until a Record "
                         "Keeper is seated"}
    return {"item_id": entry["item_id"], "state": "INGRESS_ACCEPTED",
            "chamber": chamber["slug"],
            "artifact": entry.get("artifact"),
            "artifact_drive_id": ref.get("drive_id"),
            "artifact_bytes": ref.get("bytes"),
            "artifact_md5": ref.get("md5"),
            "message_sha256": ref.get("message_sha256"),
            "receiver": receiver,
            "submitted_at": entry.get("submitted_at"),
            "fixture": bool(entry.get("fixture")),
            "fee": fee_block(chamber, bool(entry.get("fixture"))),
            "continuations": CONTINUATIONS,
            "fence": ("Ingress accepted at the receiver. This receipt "
                      "proves filing only — not review and not a "
                      "determination.")}


def _file_submission(message, chamber, item_id, num, fixture, sha,
                     stub_ts):
    """Background carriage for one accepted submission. On success
    the ledger entry becomes the completed receipt and the filing
    fee accrues to the chamber; on failure it becomes a
    FAILED_CLOSED entry carrying the six-field disposition. The
    submission itself was already accepted unconditionally — this
    thread carries it to the chamber record, and its state is
    readable at /eos/state throughout."""
    try:
        receipt = _carry_submission(message, chamber, item_id, num,
                                    fixture, sha)
        with LOCK:
            ledger = load_ledger()
            for e in ledger.get("items", []):
                if e.get("item_id") == item_id:
                    e.update(receipt)
                    break
            save_ledger(ledger)
            fb = receipt.get("fee") or {}
            if fb.get("status") == "ACCRUED_TO_CHAMBER":
                data = load_chambers()
                ch = data["chambers"].get(chamber["slug"])
                if ch is not None:
                    ch["filings"] = int(ch.get("filings", 0)) + 1
                    ch["fees_accrued_micro"] = int(
                        ch.get("fees_accrued_micro", 0)) + int(
                        fb.get("accrued_micro", 0))
                    save_chambers(data)
    except Exception as e:
        with LOCK:
            ledger = load_ledger()
            for ent in ledger.get("items", []):
                if ent.get("item_id") == item_id:
                    ent["state"] = "FAILED_CLOSED"
                    ent["failure"] = {
                        "disposition": "NON-ALLOW",
                        "failure_code": "FILING_CARRIAGE_FAILED",
                        "failed_predicate": (
                            "the accepted submission is carried to "
                            "the chamber record and verified by "
                            "readback"),
                        "required_evidence_or_repair": (
                            f"carriage restored; last error: "
                            f"{type(e).__name__}: {str(e)[:200]}"),
                        "retry_entrypoint": "POST /eos/submit",
                        "owning_goal": "HIL-GATE",
                        "next_attempt": "resubmit the same message; "
                                        "its hash identifies it"}
                    break
            save_ledger(ledger)


def submit_async(message, fixture=False, client_sha256=None,
                 chamber_slug="sv-011"):
    """Accept one submission and return its filing stub immediately.

    The hash verdict is computed locally at the receiver — a
    mismatch fails closed in milliseconds, before any carriage. On
    acceptance the item id is allocated from the hub ledger (the
    hub is the only writer of chamber item ids), a FILING entry is
    persisted, and the carriage runs in a background thread; the
    completed receipt lands at GET /eos/state?ids=<item_id>. The
    response is the state-transition form: acceptance now, the
    receipt as a readable state transition, never a held
    connection."""
    sha = hashlib.sha256(message.encode("utf-8")).hexdigest()
    if client_sha256 and client_sha256.lower() != sha:
        raise HashMismatch(client_sha256.lower(), sha)
    chamber = get_chamber(chamber_slug)
    if not chamber or chamber.get("state") != "ACTIVE":
        raise ChamberUnknown(chamber_slug)
    prefix = chamber["id_prefix"]
    with LOCK:
        ledger = load_ledger()
        n = _KNOWN_INDEX_MAX.get(chamber["slug"], 0)
        for e in ledger.get("items", []):
            iid = str(e.get("item_id", ""))
            if iid.startswith(prefix):
                try:
                    n = max(n, int(iid[len(prefix):]))
                except ValueError:
                    pass
        num = n + 1
        item_id = f"{prefix}{num:03d}"
        stub_ts = now_iso()
        ledger.setdefault("items", []).append({
            "item_id": item_id, "state": "FILING",
            "chamber": chamber["slug"], "message_sha256": sha,
            "fixture": bool(fixture), "submitted_at": stub_ts,
            "fee": fee_block(chamber, fixture)})
        save_ledger(ledger)
    threading.Thread(target=_file_submission,
                     args=(message, chamber, item_id, num,
                           bool(fixture), sha, stub_ts),
                     daemon=True).start()
    receiver = RECEIVER if chamber["slug"] == "sv-011" else {
        "name": chamber["name"], "folder_id": chamber["folder_id"],
        "index_id": chamber["index_id"],
        "append_writer": "Claude lane (coordinator) — until a Record "
                         "Keeper is seated"}
    return {"item_id": item_id, "state": "FILING",
            "chamber": chamber["slug"],
            "message_sha256": sha, "receiver": receiver,
            "submitted_at": stub_ts, "fixture": bool(fixture),
            "fee": fee_block(chamber, fixture),
            "state_url": f"/eos/state?ids={item_id}",
            "fence": ("Hash confirmed at the receiver and the "
                      "submission accepted unconditionally; the "
                      "filing is being carried to the chamber "
                      "record. The completed receipt — artifact id, "
                      "bytes, MD5 — lands at state_url when the "
                      "carriage verifies by readback.")}


def _parse_ts(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
    except Exception:
        try:
            return datetime.strptime(s, "%Y-%m-%d").replace(
                tzinfo=timezone.utc)
        except Exception:
            return None


def _parse_any_ts(s):
    t = _parse_ts(s)
    if t:
        return t
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except Exception:
        return None


CADENCE_BOUND = {
    "first_review_within_hours": 1,
    "deliberated_response_within_hours": 2,
    "text": ("batch review at lane entry; first review within the hour, "
             "deliberated response within two hours — a property of lane "
             "scheduling")}


def cadence_from_index(index, focus_item_id=None):
    """Estimated EOS deliberation cadence, computed from the sandbox
    index: standing queue depth, cumulative determinations, the
    trailing-24h determination count, and the standing scheduling
    bound. The estimate is labeled as what it is — an estimate from
    measured cadence, not a promise. Where the measured record is too
    thin (fewer than 3 determinations ever), it says so and the
    scheduling bound is the estimate basis."""
    now = datetime.now(timezone.utc)
    eos_items = [i for i in index.get("items", [])
                 if str(i.get("item_id", "")).startswith("SANDBOX-EOS-ITEM-")]
    standing = [i for i in eos_items
                if i.get("state") == "INGRESS_ACCEPTED"
                and not i.get("determination")]
    standing.sort(key=lambda i: (str(i.get("submitted_at")
                                     or i.get("opened") or ""),
                                 str(i.get("item_id"))))
    deliberated = [i for i in eos_items if i.get("determination")]
    det_24h = 0
    for i in deliberated:
        ts = _parse_any_ts((i.get("determination") or {}).get("date"))
        if ts and (now - ts).total_seconds() <= 86400:
            det_24h += 1
    position = None
    if focus_item_id:
        for n, i in enumerate(standing):
            if i.get("item_id") == focus_item_id:
                position = n + 1
                break
    bound_window = ("first review within the hour, deliberated response "
                    "within two hours (the scheduling bound)")
    if len(deliberated) < 3:
        basis = ("scheduling bound — measured data insufficient "
                 f"({len(deliberated)} determination(s) on record, "
                 "fewer than 3)")
        window = bound_window
        sufficient = False
    elif det_24h > 0:
        rate = det_24h / 24.0  # determinations per hour, trailing 24h
        depth = position if position is not None else len(standing)
        basis = (f"measured rate — {det_24h} determination(s) in the "
                 "trailing 24h")
        sufficient = True
        if depth <= 0:
            window = "the standing batch is empty — next lane entry"
        else:
            window = (f"≈{depth / rate:.1f}h to deliberation at the "
                      f"measured rate for queue depth {depth}")
    else:
        basis = ("scheduling bound — no determinations in the trailing "
                 "24h to measure a current rate from")
        window = bound_window
        sufficient = True
    return {"awaiting": len(standing),
            "deliberated_total": len(deliberated),
            "determinations_24h": det_24h,
            "position": position,
            "bound": CADENCE_BOUND,
            "estimate": {"window": window, "basis": basis,
                         "sufficient_data": sufficient,
                         "label": ("estimate from measured cadence, "
                                   "not a promise")},
            "computed_at": now_iso()}


def project_state(ids):
    ledger = load_ledger()
    led_by_id = {i["item_id"]: i for i in ledger.get("items", [])}
    chambers = load_chambers()["chambers"]

    def chamber_of(iid):
        return (led_by_id.get(iid) or {}).get("chamber") or "sv-011"

    indexes = {}

    def index_for(slug):
        if slug not in indexes:
            ch = chambers.get(slug)
            indexes[slug] = (read_index(index_id=ch["index_id"])
                             if ch else {"items": []})
        return indexes[slug]

    index = index_for("sv-011")
    by_chamber = {}
    for iid in ids:
        slug = chamber_of(iid)
        if slug not in by_chamber:
            by_chamber[slug] = {i.get("item_id"): i
                                for i in index_for(slug).get("items", [])}
    now = datetime.now(timezone.utc)
    out = []
    for iid in ids:
        slug = chamber_of(iid)
        it = by_chamber.get(slug, {}).get(iid)
        if it is None:
            e = led_by_id.get(iid)
            if e and e.get("state") in ("FILING", "FAILED_CLOSED"):
                ts = _parse_ts(e.get("submitted_at"))
                row = {"item_id": iid, "stage": e["state"],
                       "chamber": slug,
                       "fixture": bool(e.get("fixture")),
                       "submitted_at": e.get("submitted_at"),
                       "age_seconds": (int((now - ts).total_seconds())
                                       if ts else None),
                       "message_sha256": e.get("message_sha256"),
                       "fee": e.get("fee"),
                       "continuations": CONTINUATIONS}
                if e.get("failure"):
                    row["failure"] = e["failure"]
                out.append(row)
            else:
                out.append({"item_id": iid,
                            "state": "NOT_FOUND_IN_INDEX"})
            continue
        det = it.get("determination")
        responses = it.get("responses") or {}
        claimed_by = []
        if isinstance(responses, dict):
            claimed_by = [k for k, v in responses.items()
                          if isinstance(v, dict)
                          and v.get("state") not in (None, "OUTSTANDING",
                                                     "NOT_SITTING")]
        elif isinstance(responses, list):
            claimed_by = [r.get("lane") for r in responses if r.get("lane")]
        claim = it.get("batch_claim") or {}
        if claim.get("lane") and claim["lane"] not in claimed_by:
            claimed_by.append(claim["lane"])
        state = it.get("state", "")
        if det:
            stage = "DELIBERATED"
        elif claimed_by or "CLAIM" in state:
            stage = "CLAIMED"
        elif state == "INGRESS_ACCEPTED":
            stage = "INGRESS_ACCEPTED"
        else:
            stage = state or "UNKNOWN"
        submitted = it.get("submitted_at") or \
            led_by_id.get(iid, {}).get("submitted_at")
        ts = _parse_ts(submitted) or _parse_ts(it.get("opened"))
        row = {"item_id": iid, "stage": stage, "index_state": state,
               "claimed_by": claimed_by, "fixture": bool(it.get("fixture")),
               "submitted_at": submitted,
               "age_seconds": (int((now - ts).total_seconds())
                               if ts else None),
               "batch_id": claim.get("batch_id"),
               "chamber": slug}
        ref = it.get("artifact_ref") or {}
        if ref.get("drive_id"):
            row["receipt"] = {
                "artifact": it.get("artifact"),
                "artifact_drive_id": ref.get("drive_id"),
                "artifact_bytes": ref.get("bytes"),
                "artifact_md5": ref.get("md5"),
                "message_sha256": ref.get("message_sha256")}
        row["fee"] = (led_by_id.get(iid) or {}).get("fee") or \
            fee_block(chambers.get(slug) or {"plan": "house"},
                      bool(it.get("fixture")))
        row["continuations"] = CONTINUATIONS
        if det:
            row["determination"] = {
                "text": det.get("adopted_text") or det.get("text") or "",
                "disposition": det.get("disposition"),
                "determined_by": det.get("determined_by"),
                "date": det.get("date")}
        out.append(row)
    # batch aggregates over ALL EOS-card items in the index
    eos_items = [i for i in index.get("items", [])
                 if str(i.get("item_id", "")).startswith("SANDBOX-EOS-ITEM-")]
    standing = [i for i in eos_items
                if i.get("state") == "INGRESS_ACCEPTED"
                and not i.get("determination")]
    standing.sort(key=lambda i: i.get("submitted_at") or i.get("opened", ""))
    oldest_age = None
    if standing:
        first = standing[0]
        ts = _parse_ts(first.get("submitted_at")) or \
            _parse_ts(led_by_id.get(first.get("item_id"), {})
                      .get("submitted_at")) or \
            _parse_ts(first.get("opened"))
        if ts:
            oldest_age = int((now - ts).total_seconds())
    last_review = None
    for i in eos_items:
        events = []
        c = i.get("batch_claim") or {}
        if c.get("claimed_at"):
            events.append((c["claimed_at"], c.get("lane")))
        d = i.get("determination") or {}
        if d.get("date"):
            events.append((d["date"], d.get("determined_by")))
        for at, lane in events:
            if last_review is None or str(at) > str(last_review["at"]):
                last_review = {"at": at, "lane": lane,
                               "item_id": i.get("item_id")}
    batch = {"standing_items": len(standing),
             "oldest_standing_age_seconds": oldest_age,
             "last_batch_review": last_review}
    return {"read_at": now_iso(), "items": out, "batch": batch,
            "cadence": cadence_from_index(index)}


_READINESS_STATE = {"value": None, "probing": False}
_READINESS_LOCK = threading.Lock()
READINESS_REFRESH_SECONDS = 120
# Carriage latency from a non-session (service) context arrives in
# ~20 s quanta (measured 2026-11-28: index read ~20 s, folder list
# ~44 s from this service, vs ~1 s from an interactive shell; the
# platform's own guidance is that subprocess timeouts must exceed
# approval-carriage latency, 120 s starved a waiting call on
# 2026-11-11). The probe bound is therefore 150 s per call, the two
# calls run concurrently, and a timed-out call is retried once — a
# probe always lands a verdict, never silence and never a spurious
# not-ready from a bound set for a different caller's latency.
READINESS_PROBE_TIMEOUT = 150


def _probe_call(fn):
    """Run one probe carriage call; on timeout, retry once with a
    fresh process (a retry typically lands in a single latency
    quantum where the first attempt needed two)."""
    try:
        return fn()
    except subprocess.TimeoutExpired:
        return fn()


def _probe_receiver():
    """One bounded probe of the governed receiver path: the SV-011
    index must read back and the ingress folder must answer a listing.
    The two calls run concurrently, each bounded at
    READINESS_PROBE_TIMEOUT seconds with one retry, so a probe always
    lands a verdict — ready, or not-ready with the exact failed
    predicate in the six-field grammar — never silence."""
    import time
    t0 = time.time()
    try:
        results = {}

        def _get_index():
            results["index"] = _probe_call(
                lambda: read_index(timeout=READINESS_PROBE_TIMEOUT))

        def _list_folder():
            results["listing"] = _probe_call(lambda: cli(
                "drive", "files", "list", "--params", json.dumps({
                    "q": f"'{SANDBOX_FOLDER}' in parents",
                    "fields": "files(id)", "pageSize": 1}),
                timeout=READINESS_PROBE_TIMEOUT))

        threads = [threading.Thread(target=_get_index, daemon=True),
                   threading.Thread(target=_list_folder, daemon=True)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=READINESS_PROBE_TIMEOUT * 2 + 30)
        if "index" not in results:
            raise RuntimeError("SV-011 index read did not complete "
                               "inside the probe bound (two attempts)")
        if "listing" not in results:
            raise RuntimeError("ingress folder listing did not "
                               "complete inside the probe bound "
                               "(two attempts)")
        index = results["index"]
        _note_index_max(get_chamber("sv-011"), index)
        items = index.get("items", [])
        listing = results["listing"]
        if "files" not in listing:
            raise RuntimeError("ingress folder listing carried no files "
                               "field")
        return {"ready": True, "receiver": RECEIVER,
                "checked_at": now_iso(),
                "probe_ms": int((time.time() - t0) * 1000),
                "index_items": len(items),
                "standing_eos_items": len(
                    [i for i in items
                     if str(i.get("item_id", "")).startswith(
                         "SANDBOX-EOS-ITEM-")
                     and i.get("state") == "INGRESS_ACCEPTED"
                     and not i.get("determination")])}
    except Exception as e:
        return {"ready": False, "receiver": RECEIVER,
                "checked_at": now_iso(),
                "probe_ms": int((time.time() - t0) * 1000),
                "failure": {
                    "disposition": "NON-ALLOW",
                    "failure_code": "RECEIVER_NOT_READY",
                    "failed_predicate": ("the governed receiver path "
                                         "answers: the SV-011 index "
                                         "reads back and the ingress "
                                         "folder lists"),
                    "required_evidence_or_repair": (
                        "the Drive carriage to the SV-011 sandbox "
                        "restored; last error: "
                        f"{type(e).__name__}: {str(e)[:200]}"),
                    "retry_entrypoint": "GET /eos/readiness",
                    "owning_goal": "SV-011",
                    "next_attempt": "retry after the carriage is "
                                    "repaired"}}


def _refresh_readiness():
    with _READINESS_LOCK:
        if _READINESS_STATE["probing"]:
            return
        _READINESS_STATE["probing"] = True
    try:
        _READINESS_STATE["value"] = _probe_receiver()
    finally:
        with _READINESS_LOCK:
            _READINESS_STATE["probing"] = False


def _readiness_warmer():
    """DISABLED 2026-12-03 by the principal's direct order. This loop
    probed the Sandbox index on Drive every READINESS_REFRESH_SECONDS
    and every probe fired a pair of connector approval cards on the
    principal's phone. Wall-clock polling of a governed surface is
    non-conformant; readiness is computed on demand only, when the
    /eos/readiness endpoint is actually called. Do not re-enable."""
    return


def receiver_readiness(force=False):
    """Return the maintained readiness state, immediately. checked_at
    and probe_age_seconds ride along so the card shows the probe's age
    honestly. Before the first probe lands, the state is a stated
    not-ready (READINESS_PROBE_PENDING), not a wait. force=1 schedules
    an out-of-cadence refresh and still returns at once."""
    if force:
        threading.Thread(target=_refresh_readiness, daemon=True).start()
    value = _READINESS_STATE["value"]
    if value is None:
        return {"ready": False, "receiver": RECEIVER,
                "checked_at": now_iso(), "probe_ms": None,
                "probe_age_seconds": None,
                "failure": {
                    "disposition": "NON-ALLOW",
                    "failure_code": "READINESS_PROBE_PENDING",
                    "failed_predicate": ("a completed receiver probe is "
                                         "on record"),
                    "required_evidence_or_repair": (
                        "the hub readiness warmer completes its first "
                        "probe of the SV-011 receiver path"),
                    "retry_entrypoint": "GET /eos/readiness",
                    "owning_goal": "SV-011",
                    "next_attempt": "seconds — the warmer probes on a "
                                    "120 s cadence"}}
    value = dict(value)
    try:
        checked = datetime.fromisoformat(
            str(value.get("checked_at", "")).replace("Z", "+00:00"))
        value["probe_age_seconds"] = int(
            (datetime.now(timezone.utc) - checked).total_seconds())
    except Exception:
        value["probe_age_seconds"] = None
    return value


def intake_api_descriptor():
    """The hash-confirmed intake product, machine-readable (v2: the
    completed HIL Gate build). Submission is free (ingress is
    unconditional — governance binds after input); the fee binds
    the receipted filing on paid chamber plans and accrues to the
    chamber account. Submission is asynchronous: POST returns 202
    with the item id the moment the hash verdict lands; the
    completed receipt is a state transition readable at
    /eos/state."""
    data = load_chambers()
    rail = data.get("payment_rail") or {}
    links = data.get("payment_links") or {}
    return {
        "product": "Hash-confirmed intake (HIL Gate)",
        "version": "v2",
        "receiver": RECEIVER,
        "deliverable": ("a receipted filing: item id, the receiver-"
                        "confirmed SHA-256 of the exact message bytes, "
                        "and the filed artifact's stored Drive id, "
                        "bytes and MD5"),
        "hash_rule": ("SHA-256 over the exact UTF-8 message bytes, "
                      "computed at the act site and sent as `sha256`; "
                      "the receiver recomputes it locally and fails "
                      "closed (HTTP 422, MESSAGE_HASH_MISMATCH, "
                      "immediately) before any write when the two "
                      "differ"),
        "endpoints": {
            "readiness": "GET /eos/readiness",
            "submit": "POST /eos/submit {message, sha256?, fixture?, "
                      "chamber?} -> 202 {item_id, state: FILING, "
                      "message_sha256, fee, state_url}; the completed "
                      "receipt lands at state_url",
            "state": "GET /eos/state?ids=<item_id>,... -> per-item "
                     "stage (FILING / INGRESS_ACCEPTED / CLAIMED / "
                     "DELIBERATED / FAILED_CLOSED), receipt block, "
                     "fee block, continuations",
            "chambers": "GET /eos/chambers",
            "widget": "GET /eos/widget.js",
            "api": "GET /eos/api.json",
        },
        "embed": ('<script src="https://hub.stegverse.org/eos/'
                  'widget.js" async></script> — add '
                  'data-chamber="<slug>" for a customer chamber'),
        "terms": {
            "submission": "free — ingress is unconditional",
            "filing_fee": ("$0.10 per receipted filing on paid "
                           "chamber plans, accrued to the chamber "
                           "account and settled against the "
                           "subscription; fixtures and the house "
                           "chamber accrue nothing"),
            "plans": {
                "chamber": {"monthly_usd": 29,
                            "chambers_included": 1,
                            "payment_link": links.get("chamber")},
                "chambers": {"monthly_usd": 79,
                             "chambers_included": 5,
                             "payment_link": links.get("chambers")}},
            "payment_rail": rail,
            "provenance": ("figures are the panel proposal the "
                           "principal quoted on 2026-11-28 and "
                           "directed built to completion"),
        },
        "continuations": CONTINUATIONS,
        "fence": ("Ingress accepted proves filing only — not review "
                  "and not a determination."),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    # The projected shell lives on https://stegverse.org; its fetches
    # (twin, receipt head, document, EOS card) are cross-origin, so the
    # projection routes carry that exact origin. Other routes keep the
    # permissive header they have always carried.
    CORS_ORIGIN = "https://stegverse.org"
    CORS_PATHS = ("/", "/system-state.html", "/system-state.json",
                  "/receipts", "/receipts.html", "/projection/head",
                  "/eos/state", "/eos/submit", "/eos/readiness")

    # The intake API is public by design: it is the embeddable
    # product surface (any origin may embed the widget or call the
    # API — ingress is unconditional and no credentials ride these
    # routes), so its routes answer CORS with "*". The projection
    # routes stay pinned to the stegverse.org shell.
    PUBLIC_API_PATHS = ("/eos/submit", "/eos/readiness", "/eos/state",
                        "/eos/widget.js", "/eos/api.json", "/eos/api",
                        "/eos/chambers")

    def _acao(self):
        p = urlparse(self.path).path
        if p in self.PUBLIC_API_PATHS:
            return "*"
        if p in self.CORS_PATHS or \
                self.headers.get("Origin") == self.CORS_ORIGIN:
            return self.CORS_ORIGIN
        return "*"

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", self._acao())
        self.send_header("Vary", "Origin")
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self._acao())
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Vary", "Origin")
        self.end_headers()

    def do_HEAD(self):
        # HEAD mirrors GET's status and headers with no body
        # (RFC 9110 9.3.2): _send still computes Content-Length
        # and the CORS headers from the body; only the write is
        # suppressed (see the _head_only guard in _send).
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def do_GET(self):
        p = urlparse(self.path)
        try:
            # View split (option A, landed 2026-11-28): unauthenticated
            # callers receive the public view (verdict, surface
            # inventory, chain anchors). The full projection requires
            # the view key, presented as the X-Hub-View-Key header or
            # the ?key= query parameter. The key lives only in
            # view-key.txt beside this file (0600); it is never served.
            view_key = None
            try:
                with open(VIEW_KEY_PATH) as f:
                    view_key = f.read().strip() or None
            except Exception:
                view_key = None
            presented = (self.headers.get("X-Hub-View-Key")
                         or (parse_qs(p.query).get("key") or [""])[0])
            full_view = bool(view_key) and presented == view_key
            if p.path == "/health":
                self._send(200, {"status": "ok", "service": "system-state",
                                 "port": PORT})
            elif p.path in ("/", "/system-state.html"):
                with open(HTML_PATH if full_view else PUBLIC_HTML_PATH,
                          "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif p.path == "/system-state.json":
                with open(TWIN_PATH if full_view else PUBLIC_TWIN_PATH,
                          "rb") as f:
                    self._send(200, f.read())
            elif p.path == "/system-state.public.json":
                with open(PUBLIC_TWIN_PATH, "rb") as f:
                    self._send(200, f.read())
            elif p.path == "/projection/public-head":
                with open(PUBLIC_HEAD_PATH, "rb") as f:
                    self._send(200, f.read())
            elif p.path == "/full":
                if not full_view:
                    self._send(403, {"error": "full view requires standing"})
                else:
                    with open(HTML_PATH, "rb") as f:
                        self._send(200, f.read(), "text/html; charset=utf-8")
            elif p.path == "/full.json":
                if not full_view:
                    self._send(403, {"error": "full view requires standing"})
                else:
                    with open(TWIN_PATH, "rb") as f:
                        self._send(200, f.read())
            elif p.path == "/projection/head":
                # The receipt head: the tail of the append-only chain.
                # The projected shell recomputes the twin's canonical
                # hash and renders only on equality with state_hash.
                head = {"seq": None, "state_hash": None,
                        "receipt_hash": None, "verdict": None,
                        "generated_at": None}
                with open(RECEIPTS_JSONL, "rb") as f:
                    f.seek(0, os.SEEK_END)
                    pos = f.tell()
                    tail = b""
                    while pos > 0 and b"\n" not in tail[:-1]:
                        step = min(8192, pos)
                        pos -= step
                        f.seek(pos)
                        tail = f.read(step) + tail
                    lines = [ln for ln in tail.split(b"\n") if ln.strip()]
                if lines:
                    r = json.loads(lines[-1])
                    head = {"seq": r.get("seq"),
                            "state_hash": r.get("state_hash"),
                            "receipt_hash": r.get("receipt_hash"),
                            "verdict": r.get("verdict"),
                            "generated_at": r.get("generated_at")}
                self._send(200, head)
            elif p.path in ("/receipts", "/receipts.html"):
                with open(RECEIPTS_PATH, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif p.path in ("/status", "/status.html"):
                # StegStatus reference instance (build #3, landed
                # 2026-11-28): the product's own projection of
                # StegVerse's public surfaces — public readings only.
                with open(STEGSTATUS_HTML, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif p.path == "/status.json":
                with open(STEGSTATUS_JSON, "rb") as f:
                    self._send(200, f.read())
            elif p.path == "/status/proof":
                with open(STEGSTATUS_PROOF, "rb") as f:
                    self._send(200, f.read())
            elif p.path == "/status/pending":
                # Scanned locations awaiting the governed admission
                # step. Scan records are readings of public
                # surfaces; the list is public like the page.
                try:
                    with open(STEGSTATUS_PENDING, "rb") as f:
                        self._send(200, f.read())
                except OSError:
                    self._send(200, {})
            elif p.path == "/eos/readiness":
                force = parse_qs(p.query).get("force", [""])[0] == "1"
                self._send(200, receiver_readiness(force=force))
            elif p.path == "/eos/state":
                ids = parse_qs(p.query).get("ids", [""])[0]
                ids = [i.strip() for i in ids.split(",") if i.strip()]
                if not ids:
                    led = load_ledger()
                    ids = [i["item_id"] for i in led.get("items", [])]
                self._send(200, project_state(ids))
            elif p.path == "/eos/chambers":
                data = load_chambers()
                pub = []
                for slug, ch in data["chambers"].items():
                    plan = PLANS.get(ch.get("plan", "house"),
                                     PLANS["house"])
                    pub.append({
                        "slug": slug, "name": ch["name"],
                        "plan": ch.get("plan", "house"),
                        "plan_name": plan["name"],
                        "monthly_usd": plan["monthly_usd"],
                        "filing_fee_usd": (
                            plan["filing_fee_micro"] / 1e6),
                        "state": ch.get("state"),
                        "payment_link": ch.get("payment_link") or
                        data.get("payment_links", {}).get(
                            ch.get("plan"))})
                self._send(200, {"chambers": pub,
                                 "payment_rail": data.get(
                                     "payment_rail")})
            elif p.path == "/eos/widget.js":
                with open(WIDGET_PATH, "rb") as f:
                    self._send(200, f.read(),
                               "application/javascript; charset=utf-8")
            elif p.path == "/eos/api.json":
                self._send(200, intake_api_descriptor())
            elif p.path == "/eos/api":
                d = intake_api_descriptor()
                rows = "".join(
                    f"<tr><td>{k}</td><td>{v}</td></tr>"
                    for k, v in d["endpoints"].items())
                page = (
                    "<!doctype html><meta charset=utf-8><title>"
                    "Hash-confirmed intake — API</title>"
                    "<style>body{font:15px/1.6 system-ui;max-width:"
                    "760px;margin:40px auto;padding:0 16px}"
                    "table{border-collapse:collapse}td{border:1px "
                    "solid #8885;padding:6px 10px;vertical-align:top}"
                    "code{word-break:break-all}</style>"
                    f"<h1>{d['product']}</h1>"
                    f"<p>{d['deliverable']}.</p>"
                    f"<p><b>Hash rule.</b> {d['hash_rule']}.</p>"
                    f"<table>{rows}</table>"
                    f"<p><b>Embed.</b> <code>{d['embed']}</code></p>"
                    f"<p><b>Terms.</b> Submission: "
                    f"{d['terms']['submission']}. Filing fee: "
                    f"{d['terms']['filing_fee']}. Plans: Chamber "
                    f"${d['terms']['plans']['chamber']['monthly_usd']}"
                    f"/mo (1 chamber), Chambers "
                    f"${d['terms']['plans']['chambers']['monthly_usd']}"
                    f"/mo (up to 5 chambers).</p>"
                    f"<p>{d['fence']}</p>")
                self._send(200, page, "text/html; charset=utf-8")
            elif p.path == "/eos/embed-demo":
                page = (
                    "<!doctype html><meta charset=utf-8><title>"
                    "Intake widget — embed demo</title>"
                    "<style>body{font:15px/1.6 Georgia,serif;"
                    "max-width:760px;margin:40px auto;padding:0 16px;"
                    "background:#faf7f0;color:#222}</style>"
                    "<h1>A host page</h1><p>This page is not the "
                    "hub. It carries one script tag, and the intake "
                    "form below is the widget rendering inside it — "
                    "the same form any site can embed.</p>"
                    '<script src="/eos/widget.js" async></script>'
                    "<p>Filed items enter the SV-011 Sandbox at "
                    "INGRESS_ACCEPTED for lane deliberation.</p>")
                self._send(200, page, "text/html; charset=utf-8")
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        p = urlparse(self.path)
        try:
            if p.path == "/status/submit":
                # Ingress is unconditional (the structure
                # principle): anyone may submit a location; it is
                # scanned and held as a pending candidate. Nothing
                # enters the projection here.
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n) or b"{}")
                url = (data.get("url") or "").strip()
                if not url:
                    self._send(400, {"error": "url is empty"})
                    return
                self._send(200, _stegstatus_cli("scan", url))
            elif p.path == "/status/scan":
                # The scan button: classify every standing
                # candidate not yet admitted. Still ingress —
                # admission is the separate governed step.
                n = int(self.headers.get("Content-Length", 0))
                self.rfile.read(n)
                self._send(200, _stegstatus_cli("candidates",
                                                timeout=240))
            elif p.path == "/status/admit":
                # The governed transition: admission binds after
                # input, under the hub's standing view key.
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n) or b"{}")
                url = (data.get("url") or "").strip()
                try:
                    with open(VIEW_KEY_PATH) as f:
                        view_key = f.read().strip()
                except Exception:
                    view_key = None
                presented = self.headers.get("X-Hub-View-Key") or ""
                if not view_key or presented != view_key:
                    self._send(403, {
                        "disposition": "NON-ALLOW",
                        "failure_code": "ADMISSION_KEY_REQUIRED",
                        "detail": "admission is governed by the "
                                  "hub view key; scanning stays "
                                  "open, admission does not"})
                    return
                result = _stegstatus_cli("admit", url)
                if result.get("disposition") == "ALLOW":
                    threading.Thread(target=_stegstatus_regen,
                                     daemon=True).start()
                    result["projection"] = ("joins at the next "
                                            "generation (running "
                                            "now)")
                self._send(200, result)
            elif p.path == "/eos/submit":
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n) or b"{}")
                msg = (data.get("message") or "").strip()
                if not msg:
                    self._send(400, {"error": "message is empty"})
                    return
                try:
                    stub = submit_async(
                        msg, fixture=bool(data.get("fixture")),
                        client_sha256=data.get("sha256"),
                        chamber_slug=data.get("chamber") or "sv-011")
                except HashMismatch as hm:
                    self._send(422, hm.body)
                    return
                except ChamberUnknown as cu:
                    self._send(404, cu.body)
                    return
                self._send(202, stub)
            else:
                self._send(404, {"error": "not found"})
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    # Readiness warmer removed 2026-12-03 (see _readiness_warmer).
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
