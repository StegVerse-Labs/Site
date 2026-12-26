#!/usr/bin/env python3
"""Prepare a SKAP signing-chain republication from a staged
custody projection.

Extension of the establishment tooling for DOOR__CONVERSION__08
build step 2 (Sub-leg A, the staged writer): the establishment
input is a staged custody projection
(skap-signing/staged-custody-projection/v1) issued by the staged
writer beside the signing service, not the service's own segment
append. This script verifies the projection under the chain's own
digest rule (every record's hash recomputes from its
(prev, content); the run chains from the projection's stated
base head; the base is the published fold in skap/data/; the
pair id is the fold-derived next pair number), appends its
records to skap/data/export.ndjson in the stored line form
(json.dumps sort_keys, default separators — the form the
service's writer writes), and recomputes skap/data/manifest.json
(entries, pairs, terminal anchor, export bytes, per-segment
size/SHA-256 over 500-entry segments). It writes data files
only: the establishment act itself is establish.py (check, then
--write), exactly as for every prior republication.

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
DATA = os.path.join(ROOT, "skap", "data", "export.ndjson")
MANIFEST = os.path.join(ROOT, "skap", "data", "manifest.json")
SEGMENT_MAX = 500


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode()


def digest(prev, content):
    return hashlib.sha256(prev.encode() + canonical(content)).hexdigest()


def line_form(entry):
    return json.dumps(entry, sort_keys=True, ensure_ascii=True)


def main():
    proj = json.load(open(sys.argv[1]))
    assert proj["schema"] == \
        "skap-signing/staged-custody-projection/v1", proj["schema"]
    assert proj["chain"] == "skap-signing", proj["chain"]
    lines = [l for l in open(DATA).read().splitlines() if l.strip()]
    pairs = set()
    prev = "GENESIS"
    for pos, line in enumerate(lines, start=1):
        e = json.loads(line)
        assert e["i"] == pos, f"published entry {pos}: index gap"
        assert e["prev"] == prev, f"published entry {pos}: prev break"
        assert digest(e["prev"], e["content"]) == e["hash"], \
            f"published entry {pos}: hash does not recompute"
        prev = e["hash"]
        pid = e["content"].get("pair_id")
        if pid is not None:
            pairs.add(pid)
    base = proj["base"]
    assert base["entries"] == len(lines), \
        f"projection base entries {base['entries']} != {len(lines)}"
    assert base["pairs"] == len(pairs), "projection base pairs disagree"
    assert proj["base_head"] == prev, \
        f"projection base {proj['base_head']} != published head {prev}"
    derived = f"PAIR-{max(int(p[5:]) for p in pairs) + 1:06d}"
    assert proj["pair_id"] == derived, \
        f"projection pair {proj['pair_id']} != fold-derived {derived}"
    new_lines = []
    for rec in proj["staged_records"]:
        assert rec["prev"] == prev, f"record {rec['i']} prev break"
        assert digest(rec["prev"], rec["content"]) == rec["hash"], \
            f"record {rec['i']} hash does not recompute"
        prev = rec["hash"]
        pairs.add(rec["content"]["pair_id"])
        new_lines.append(line_form(rec))
    assert prev == proj["staged_head"], "staged head mismatch"
    assert proj["record_hashes"] == \
        [json.loads(l)["hash"] for l in new_lines], \
        "record_hashes disagree with the staged records"
    all_lines = lines + new_lines

    man = json.load(open(MANIFEST))
    details = []
    for idx, name in enumerate(man["segments"]):
        chunk = all_lines[idx * SEGMENT_MAX:(idx + 1) * SEGMENT_MAX]
        seg = ("\n".join(chunk) + "\n").encode()
        details.append({"name": name, "entries": len(chunk),
                        "bytes": len(seg),
                        "sha256": hashlib.sha256(seg).hexdigest(),
                        "torn_tail_bytes": 0})
    blob = ("\n".join(all_lines) + "\n").encode()
    man["segment_details"] = details
    man["export_bytes"] = len(blob)
    man["generated_at"] = datetime.now(timezone.utc).isoformat()
    man["entries"] = len(all_lines)
    man["pairs"] = len(pairs)
    man["terminal_anchor"] = prev
    man["torn_tail_bytes"] = 0
    with open(DATA, "w") as f:
        f.write("\n".join(all_lines) + "\n")
    with open(MANIFEST, "w") as f:
        json.dump(man, f, indent=1, ensure_ascii=True)
        f.write("\n")
    print(f"prepared: {len(lines)} -> {len(all_lines)} entries, "
          f"{len(pairs)} pairs, head {prev}")
    if "--claim-branch" in sys.argv:
        import work_claim
        status, cid = work_claim.ensure_establishment_claim(
            ROOT, sys.argv)
        print(f"work claim {cid}: {status}")


if __name__ == "__main__":
    main()
