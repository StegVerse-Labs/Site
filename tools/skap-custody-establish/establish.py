#!/usr/bin/env python3
"""SKAP custody-chain establishment — StegVerse-Labs/Site.

The custody form of the SKAP custody receipt chain is the
projection: skap/custody/projection/export.ndjson in this
repository. The projection enters the repository from the host
tree's verified fold, cross-checked against the Ecosystem KV
custody projection (SKAP__CUSTODY__PROJECTION__01, Drive id and
hashes in the establishment log's genesis line).

Any state change of the published chain data (skap/custody/data/)
is a transition. This tool is the establishment act for that
transition:

  check mode (default, what the dispatcher runs on push and on
  pull_request): recompute the projection and the published
  export. Every receipt's hash must recompute from its stated
  body — the one check the chain never accounts away — and the
  published manifest must agree with the published export
  (receipt count, type census, terminal anchor, export bytes,
  and the per-segment size/SHA-256 details recomputed from the
  published lines). Establishment holds iff the published chain
  either equals the projection (AT_HEAD) or strictly extends it
  (EXTENDS: the projection stands as an exact line prefix of the
  published export, the extension's first receipt links from the
  projection head, and no structural anomaly stands beyond the
  projection's own span that the projection does not carry).
  Anything else is DIVERGED and exits 1.

  --write mode (whoever prepares a republication): after a
  passing check, advance the projection to the published state
  and append the establishment receipt to
  skap/custody/projection/ESTABLISHMENT__LOG.jsonl. The same PR
  then carries the published data, the advanced projection, and
  the receipt; the dispatcher's green check-mode run on that PR
  is the workflow act that establishes the new state from the
  projection.

Derivation is the chain's own published rule
(skap-custody-chain-rules/1): receipt.hash = SHA-256(
canonical(body)), body = the receipt without its hash field;
canonical = JSON with sorted keys and separators (',',':'),
ensure_ascii=true, UTF-8 encoded; receipt.prev is the previous
receipt's hash, and the first receipt's prev is 64 zero hex
digits. Full verification is the chain's own verifier
(skap/custody/data/verifier.py); this tool's anomaly census is
the extension discipline only and claims nothing beyond it.

Born at DOOR__CONVERSION__08 build step 4 (the SKAP custody
chain's receipt form), 2026-12-25, in the skap-establishment
form. Establishment only: this loop publishes and establishes
the custody chain's record; the governed retrieval that writes
its receipts converts under the same record's staged form.

Claim carriage (cured 2026-12-25, DOOR__CONVERSION__08 step 7):
--write requires --claim-branch and --claim-pair. The batch's
registered work claim (data/session-work-claims.d/, the Site
repository's pre-work claim gate) is created by work_claim.py in
the same act, before the PR opens; a write without it is
refused. Check mode is unchanged.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
PROJ = os.path.join(ROOT, "skap", "custody", "projection",
                    "export.ndjson")
LOG = os.path.join(ROOT, "skap", "custody", "projection",
                   "ESTABLISHMENT__LOG.jsonl")
DATA = os.path.join(ROOT, "skap", "custody", "data", "export.ndjson")
MANIFEST = os.path.join(ROOT, "skap", "custody", "data",
                        "manifest.json")
GENESIS = "0" * 64
BODY_KEYS = ("seq", "ts", "type", "actor", "subject", "details",
             "prev")


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode()


def receipt_hash(receipt):
    body = {k: receipt[k] for k in BODY_KEYS if k in receipt}
    return hashlib.sha256(canonical(body)).hexdigest()


def analyze(lines):
    """Return (state, error). state: receipts, census, head,
    anomalies as a list of (position, kind, detail) tuples."""
    census = {}
    anomalies = []
    prev = GENESIS
    for pos, line in enumerate(lines, start=1):
        r = json.loads(line)
        if receipt_hash(r) != r.get("hash"):
            return None, f"receipt at position {pos}: hash does " \
                         "not recompute"
        if r["seq"] != pos:
            anomalies.append((pos, "seq_gap", f"stored {r['seq']}"))
        if r["prev"] != prev:
            anomalies.append((pos, "prev_break", r["prev"][:16]))
        census[r["type"]] = census.get(r["type"], 0) + 1
        prev = r["hash"]
    return {"receipts": len(lines), "census": census, "head": prev,
            "anomalies": sorted(anomalies)}, None


def manifest_agrees(lines, manifest_path=None):
    man = json.load(open(manifest_path or MANIFEST))
    state, err = analyze(lines)
    if err:
        return False, err
    if man["receipts"] != state["receipts"]:
        return False, "manifest receipts disagree with the export"
    if man["terminal_anchor"] != state["head"]:
        return False, "manifest terminal anchor disagrees"
    if man["census"] != state["census"]:
        return False, "manifest census disagrees with the export"
    blob = ("\n".join(lines) + "\n").encode()
    if man["export_bytes"] != len(blob):
        return False, "manifest export_bytes disagree"
    pos = 0
    for d in man["segment_details"]:
        chunk = lines[pos:pos + d["entries"]]
        seg = ("\n".join(chunk) + "\n").encode()
        if hashlib.sha256(seg).hexdigest() != d["sha256"] \
                or len(seg) != d["bytes"]:
            return False, f"manifest segment {d['name']} disagrees"
        pos += d["entries"]
    if pos != len(lines):
        return False, "manifest segments do not cover the export"
    return True, "manifest agrees with the published export"


def load_lines(path):
    return [l for l in open(path).read().splitlines() if l.strip()]


def check_chain(label, proj_path, data_path, manifest_path=None):
    """The chain's establishment check: the published state must
    descend from the custody projection. A chain with no
    projection file yet stands at the empty projection (0
    receipts, genesis): its first publication establishes from
    genesis."""
    proj_lines = load_lines(proj_path) if os.path.exists(proj_path) \
        else []
    data_lines = load_lines(data_path)
    proj, err = analyze(proj_lines)
    if err:
        print(f"[{label}] PROJECTION FAIL:", err)
        return 1, None, None, None
    data, err = analyze(data_lines)
    if err:
        print(f"[{label}] PUBLISHED FAIL:", err)
        return 1, None, None, None
    ok, why = manifest_agrees(data_lines, manifest_path)
    if not ok:
        print(f"[{label}] MANIFEST FAIL:", why)
        return 1, None, None, None
    print(f"[{label}] projection: {proj['receipts']} receipts, "
          f"head {proj['head']}")
    print(f"[{label}] published:  {data['receipts']} receipts, "
          f"head {data['head']}")
    if data_lines == proj_lines:
        print(f"[{label}] AT_HEAD: published state equals the "
              "custody projection")
        return 0, "AT_HEAD", proj, data
    if len(data_lines) > len(proj_lines) \
            and data_lines[:len(proj_lines)] == proj_lines:
        span = [a for a in data["anomalies"]
                if 0 < a[0] <= len(proj_lines)]
        beyond = [a for a in data["anomalies"] if a[0] > len(proj_lines)]
        proj_pos = [a for a in proj["anomalies"] if a[0] > 0]
        first_ext = json.loads(data_lines[len(proj_lines)])
        if span == proj_pos and not beyond \
                and first_ext["prev"] == proj["head"]:
            print(f"[{label}] EXTENDS: published state strictly "
                  "extends the projection, no new structural anomaly")
            return 0, "EXTENDS", proj, data
    print(f"[{label}] DIVERGED: published state does not descend "
          "from the projection")
    return 1, None, None, None


def check():
    code, verdict, _p, _d = check_chain("skap-custody", PROJ, DATA,
                                        MANIFEST)
    return code, verdict


def _next_seq():
    if os.path.exists(LOG):
        return len([l for l in open(LOG).read().splitlines()
                    if l.strip()]) + 1
    return 1


def _append_receipt(verdict, proj, data):
    receipt = {"seq": _next_seq(),
               "at": datetime.now(timezone.utc).strftime(
                   "%Y-%m-%dT%H:%M:%SZ"),
               "kind": "ESTABLISHMENT", "verdict": verdict,
               "chain": "skap-custody",
               "projection_receipts_before": proj["receipts"],
               "projection_head_before": proj["head"],
               "published_receipts": data["receipts"],
               "published_head": data["head"]}
    with open(LOG, "a") as f:
        f.write(json.dumps(receipt, sort_keys=True) + "\n")
    return receipt["seq"]


def _flag(flag):
    argv = sys.argv
    return argv[argv.index(flag) + 1] if flag in argv else None


def _ensure_work_claim():
    """The establishment batch's registered work claim, created
    by work_claim.py in the same act as the write. Returns False
    (failing the write closed) if it cannot be ensured."""
    import work_claim
    try:
        status, cid = work_claim.ensure_establishment_claim(
            ROOT, sys.argv)
    except AssertionError as exc:
        print("WRITE REFUSED: work claim not ensured:", exc)
        return False
    print(f"[skap-custody] work claim {cid}: {status}")
    return True


def main():
    if "--write" in sys.argv:
        if not _flag("--claim-branch") or not _flag("--claim-pair"):
            print("WRITE REFUSED: --claim-branch and "
                  "--claim-pair are required — an establishment "
                  "act may not ship without its registered work "
                  "claim (work_claim.py)")
            return 1
        code, verdict, proj, data = check_chain(
            "skap-custody", PROJ, DATA, MANIFEST)
        if code != 0:
            print("WRITE REFUSED: check does not pass")
            return 1
        if verdict == "EXTENDS":
            seq = _append_receipt(verdict, proj, data)
            os.makedirs(os.path.dirname(PROJ), exist_ok=True)
            with open(PROJ, "w") as f:
                f.write("\n".join(load_lines(DATA)) + "\n")
            print(f"ESTABLISHED [skap-custody]: projection "
                  f"advanced, receipt seq {seq} appended to "
                  "ESTABLISHMENT__LOG.jsonl")
        else:
            print("[skap-custody] AT_HEAD: projection stands")
        return 0 if _ensure_work_claim() else 1
    code, _ = check()
    return code


if __name__ == "__main__":
    sys.exit(main())
