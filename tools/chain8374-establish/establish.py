#!/usr/bin/env python3
"""Chain-8374 establishment — StegVerse-Labs/Site.

The custody form of the 8374 endpoint receipt chain is the
projection: chain8374/projection/export.ndjson in this repository,
byte-identical to the Ecosystem KV custody projection
(CHAIN__8374__PROJECTION__01, Drive id and hashes in the
establishment log's genesis line).

Any state change of the published chain data (chain8374/data/) is a
transition. This tool is the establishment act for that transition:

  check mode (default, what the dispatcher runs on push and on
  pull_request): recompute the projection and the published export.
  Every entry's hash must recompute from its stated (prev, content)
  — the one check the chain never accounts away — and the published
  manifest must agree with the published export (entries, pairs,
  terminal anchor, export bytes, and the per-segment size/SHA-256
  details recomputed from the published lines). Establishment holds
  iff the published chain either equals the projection (AT_HEAD) or
  strictly extends it (EXTENDS: the projection stands as an exact
  line prefix of the published export, the extension's first entry
  links from the projection head, and every structural anomaly in
  the published chain — index gap, prev-linkage break, unmatched
  pair — stands inside the projection's own span and is identical
  to the projection's own anomaly set; the chain's disclosed
  structural accounting governs that span, and no new anomaly may
  enter beyond it). Anything else is DIVERGED and exits 1.

  --write mode (whoever prepares a republication): after a passing
  check, advance the projection to the published state and append
  the establishment receipt to
  chain8374/projection/ESTABLISHMENT__LOG.jsonl. The same PR then
  carries the published data, the advanced projection, and the
  receipt; the dispatcher's green check-mode run on that PR is the
  workflow act that establishes the new state from the projection.

Derivation is the chain's own published rule
(receipt-chain-rules/1): entry.hash = SHA-256(entry.prev as UTF-8
|| canonical(entry.content)); canonical = JSON with sorted keys and
separators (',',':'), ensure_ascii=true; the first entry's prev is
"GENESIS". Full linkage/pair discipline, including the structural
accounting, is verified by the chain's own verifier
(chain8374/data/verifier.py, hash-pinned in the manifest); this
tool's anomaly census is the extension discipline only and claims
nothing beyond it.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
PROJ = os.path.join(ROOT, "chain8374", "projection", "export.ndjson")
LOG = os.path.join(ROOT, "chain8374", "projection",
                   "ESTABLISHMENT__LOG.jsonl")
DATA = os.path.join(ROOT, "chain8374", "data", "export.ndjson")
MANIFEST = os.path.join(ROOT, "chain8374", "data", "manifest.json")
SEGMENT_MAX = 500


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode()


def digest(prev, content):
    return hashlib.sha256(prev.encode() + canonical(content)).hexdigest()


def analyze(lines):
    """Return (state, error). state: entries, pairs, head, anomalies
    as a list of (position, kind, detail) tuples."""
    entries = []
    anomalies = []
    pairs = {}
    prev = "GENESIS"
    for pos, line in enumerate(lines, start=1):
        e = json.loads(line)
        if digest(e["prev"], e["content"]) != e["hash"]:
            return None, f"entry at position {pos}: hash does not recompute"
        if e["i"] != pos:
            anomalies.append((pos, "index_gap", f"stored {e['i']}"))
        if e["prev"] != prev:
            anomalies.append((pos, "prev_break", e["prev"][:16]))
        pid = e["content"].get("pair_id")
        if pid is not None:
            pairs[pid] = pairs.get(pid, 0) + 1
        entries.append(e)
        prev = e["hash"]
    for pid, n in pairs.items():
        if n != 2:
            anomalies.append((0, "pair_unmatched", f"{pid}: {n}"))
    return {"entries": len(entries), "pairs": len(pairs), "head": prev,
            "anomalies": sorted(anomalies)}, None


def manifest_agrees(lines):
    man = json.load(open(MANIFEST))
    state, err = analyze(lines)
    if err:
        return False, err
    if man["entries"] != state["entries"]:
        return False, "manifest entries disagree with the published export"
    if man["pairs"] != state["pairs"]:
        return False, "manifest pairs disagree with the published export"
    if man["terminal_anchor"] != state["head"]:
        return False, "manifest terminal anchor disagrees with the export"
    blob = ("\n".join(lines) + "\n").encode()
    if man["export_bytes"] != len(blob):
        return False, "manifest export_bytes disagree with the export"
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


def check():
    proj_lines = load_lines(PROJ)
    data_lines = load_lines(DATA)
    proj, err = analyze(proj_lines)
    if err:
        print("PROJECTION FAIL:", err)
        return 1, None
    data, err = analyze(data_lines)
    if err:
        print("PUBLISHED FAIL:", err)
        return 1, None
    ok, why = manifest_agrees(data_lines)
    if not ok:
        print("MANIFEST FAIL:", why)
        return 1, None
    print(f"projection: {proj['entries']} entries, {proj['pairs']} pairs, "
          f"head {proj['head']}")
    print(f"published:  {data['entries']} entries, {data['pairs']} pairs, "
          f"head {data['head']}")
    if data_lines == proj_lines:
        print("AT_HEAD: published state equals the custody projection")
        return 0, "AT_HEAD"
    if len(data_lines) > len(proj_lines) \
            and data_lines[:len(proj_lines)] == proj_lines:
        span = [a for a in data["anomalies"]
                if 0 < a[0] <= len(proj_lines)]
        beyond = [a for a in data["anomalies"] if a[0] > len(proj_lines)]
        proj_pos = [a for a in proj["anomalies"] if a[0] > 0]
        data_pair = sorted(a[2] for a in data["anomalies"] if a[0] == 0)
        proj_pair = sorted(a[2] for a in proj["anomalies"] if a[0] == 0)
        first_ext = json.loads(data_lines[len(proj_lines)])
        if span == proj_pos and not beyond and data_pair == proj_pair \
                and first_ext["prev"] == proj["head"]:
            print("EXTENDS: published state strictly extends the "
                  "projection, no new structural anomaly")
            return 0, "EXTENDS"
    print("DIVERGED: published state does not descend from the projection")
    return 1, None


def main():
    if "--write" in sys.argv:
        code, verdict = check()
        if code != 0:
            print("WRITE REFUSED: check does not pass")
            return 1
        proj_lines = load_lines(PROJ)
        data_lines = load_lines(DATA)
        proj, _ = analyze(proj_lines)
        data, _ = analyze(data_lines)
        seq = 1
        if os.path.exists(LOG):
            seq = len([l for l in open(LOG).read().splitlines()
                       if l.strip()]) + 1
        receipt = {"seq": seq,
                   "at": datetime.now(timezone.utc).strftime(
                       "%Y-%m-%dT%H:%M:%SZ"),
                   "kind": "ESTABLISHMENT", "verdict": verdict,
                   "projection_entries_before": proj["entries"],
                   "projection_head_before": proj["head"],
                   "published_entries": data["entries"],
                   "published_head": data["head"]}
        with open(PROJ, "w") as f:
            f.write("\n".join(data_lines) + "\n")
        with open(LOG, "a") as f:
            f.write(json.dumps(receipt, sort_keys=True) + "\n")
        print(f"ESTABLISHED: projection advanced, receipt seq {seq} "
              f"appended to ESTABLISHMENT__LOG.jsonl")
        return 0
    code, _ = check()
    return code


if __name__ == "__main__":
    sys.exit(main())
