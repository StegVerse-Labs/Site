#!/usr/bin/env python3
"""Prepare a SKAP custody-chain republication from a staged
custody projection.

Extension of the establishment tooling for DOOR__CONVERSION__08
build step 4 (the custody-chain receipt form): the establishment
input is a staged custody projection
(skap-custody/staged-custody-projection/v1) issued by the staged
writer beside the signing service — the governed retrieval's
receipts collected in a staged run instead of appended to the
host tree's Receipts files. This script verifies the projection
under the chain's own rule (every staged receipt's hash
recomputes from its body; the run chains from the projection's
stated base head; the base is the published fold in
skap/custody/data/; the staged sequence numbers continue the
published fold), appends its receipts to
skap/custody/data/export.ndjson in the stored line form
(json.dumps sort_keys, default separators — the form the
projection's lines carry), and recomputes
skap/custody/data/manifest.json (receipt count, type census,
terminal anchor, export bytes, per-segment size/SHA-256 over
500-receipt segments). It writes data files only: the
establishment act itself is establish.py (check, then --write),
exactly as for every prior republication.

Claim carriage (cured 2026-12-25, DOOR__CONVERSION__08 step 7):
with --claim-branch and --claim-pair, the batch's registered
work claim is created by work_claim.py in this same act, before
the PR opens — see that module.

Usage: prepare_from_projection.py <projection.json>
    [--claim-branch B --claim-pair PAIR-000NNN]
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "skap", "custody", "data", "export.ndjson")
MANIFEST = os.path.join(ROOT, "skap", "custody", "data",
                        "manifest.json")
SEGMENT_MAX = 500
GENESIS = "0" * 64
BODY_KEYS = ("seq", "ts", "type", "actor", "subject", "details",
             "prev")


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode()


def receipt_hash(receipt):
    body = {k: receipt[k] for k in BODY_KEYS if k in receipt}
    return hashlib.sha256(canonical(body)).hexdigest()


def line_form(receipt):
    return json.dumps(receipt, sort_keys=True, ensure_ascii=True)


def main():
    proj = json.load(open(sys.argv[1]))
    assert proj["schema"] == \
        "skap-custody/staged-custody-projection/v1", proj["schema"]
    assert proj["chain"] == "skap-custody", proj["chain"]
    lines = [l for l in open(DATA).read().splitlines() if l.strip()]
    census = {}
    prev = GENESIS
    for pos, line in enumerate(lines, start=1):
        r = json.loads(line)
        assert r["seq"] == pos, f"published receipt {pos}: seq gap"
        assert r["prev"] == prev, \
            f"published receipt {pos}: prev break"
        assert receipt_hash(r) == r["hash"], \
            f"published receipt {pos}: hash does not recompute"
        prev = r["hash"]
        census[r["type"]] = census.get(r["type"], 0) + 1
    base = proj["base"]
    assert base["receipts"] == len(lines), \
        f"projection base receipts {base['receipts']} != {len(lines)}"
    assert proj["base_head"] == prev, \
        f"projection base {proj['base_head']} != published head {prev}"
    new_lines = []
    for rec in proj["staged_records"]:
        assert rec["seq"] == len(lines) + len(new_lines) + 1, \
            f"staged receipt seq {rec['seq']} does not continue " \
            "the fold"
        assert rec["prev"] == prev, \
            f"staged receipt {rec['seq']}: prev break"
        assert receipt_hash(rec) == rec["hash"], \
            f"staged receipt {rec['seq']}: hash does not recompute"
        prev = rec["hash"]
        census[rec["type"]] = census.get(rec["type"], 0) + 1
        new_lines.append(line_form(rec))
    assert prev == proj["staged_head"], "staged head mismatch"
    assert proj["record_hashes"] == \
        [json.loads(l)["hash"] for l in new_lines], \
        "record_hashes disagree with the staged records"
    assert proj["staged_count"] == len(new_lines)
    all_lines = lines + new_lines

    man = json.load(open(MANIFEST))
    nseg = (len(all_lines) + SEGMENT_MAX - 1) // SEGMENT_MAX
    names = [f"segment-{i + 1:04d}.jsonl" for i in range(nseg)]
    details = []
    for idx, name in enumerate(names):
        chunk = all_lines[idx * SEGMENT_MAX:(idx + 1) * SEGMENT_MAX]
        seg = ("\n".join(chunk) + "\n").encode()
        details.append({"name": name, "entries": len(chunk),
                        "bytes": len(seg),
                        "sha256": hashlib.sha256(seg).hexdigest(),
                        "torn_tail_bytes": 0})
    blob = ("\n".join(all_lines) + "\n").encode()
    man["segments"] = names
    man["segment_details"] = details
    man["export_bytes"] = len(blob)
    man["generated_at"] = datetime.now(timezone.utc).isoformat()
    man["receipts"] = len(all_lines)
    man["census"] = census
    man["terminal_anchor"] = prev
    man["torn_tail_bytes"] = 0
    with open(DATA, "w") as f:
        f.write("\n".join(all_lines) + "\n")
    with open(MANIFEST, "w") as f:
        json.dump(man, f, indent=1, ensure_ascii=True)
        f.write("\n")
    print(f"prepared: {len(lines)} -> {len(all_lines)} receipts, "
          f"head {prev}")
    if "--claim-branch" in sys.argv:
        import work_claim
        status, cid = work_claim.ensure_establishment_claim(
            ROOT, sys.argv)
        print(f"work claim {cid}: {status}")


if __name__ == "__main__":
    main()
