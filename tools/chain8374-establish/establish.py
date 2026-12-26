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

Sublane chains (DOOR__CONVERSION__05): the endpoint's manifold
sublane chains publish beside the parent — chain8374/sublanes/
<NAME>/export.ndjson with its own manifest in the parent's form —
and hold their custody projections under chain8374/projection/
sublanes/<NAME>/. The same check runs per chain; a sublane with
no projection file yet stands at the empty projection, and its
first publication establishes from genesis. Establishment
receipts for every chain append to the one ESTABLISHMENT__LOG,
each naming its chain.

Claim carriage (cured 2026-12-26, DOOR__CONVERSION__08
Amendment 08): --write requires --claim-branch and
--claim-pair. The batch's registered work claim
(data/session-work-claims.d/, the Site repository's pre-work
claim gate) is created by work_claim.py in the same act,
before the PR opens; a write without it is refused. Check
mode is unchanged.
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


def manifest_agrees(lines, manifest_path=None):
    man = json.load(open(manifest_path or MANIFEST))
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


def check_chain(label, proj_path, data_path, manifest_path=None):
    """One chain's establishment check: the published state must
    descend from that chain's custody projection, under the same
    discipline as the parent chain. A chain with no projection
    file yet stands at the empty projection (0 entries, GENESIS):
    its first publication establishes from genesis."""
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
    print(f"[{label}] projection: {proj['entries']} entries, "
          f"{proj['pairs']} pairs, head {proj['head']}")
    print(f"[{label}] published:  {data['entries']} entries, "
          f"{data['pairs']} pairs, head {data['head']}")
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
        data_pair = sorted(a[2] for a in data["anomalies"] if a[0] == 0)
        proj_pair = sorted(a[2] for a in proj["anomalies"] if a[0] == 0)
        first_ext = json.loads(data_lines[len(proj_lines)])
        if span == proj_pos and not beyond and data_pair == proj_pair \
                and first_ext["prev"] == proj["head"]:
            print(f"[{label}] EXTENDS: published state strictly "
                  "extends the projection, no new structural anomaly")
            return 0, "EXTENDS", proj, data
    print(f"[{label}] DIVERGED: published state does not descend "
          "from the projection")
    return 1, None, None, None


def sublane_chains():
    """The sublane chains standing in the published tree:
    chain8374/sublanes/<NAME>/ beside the parent's chain8374/data/,
    each with its projection under
    chain8374/projection/sublanes/<NAME>/."""
    base = os.path.join(ROOT, "chain8374", "sublanes")
    out = []
    if os.path.isdir(base):
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            if os.path.isdir(d) \
                    and os.path.exists(os.path.join(d, "export.ndjson")):
                out.append((name,
                            os.path.join(ROOT, "chain8374", "projection",
                                         "sublanes", name, "export.ndjson"),
                            os.path.join(d, "export.ndjson"),
                            os.path.join(d, "manifest.json")))
    return out


def check():
    code, verdict, _p, _d = check_chain("parent", PROJ, DATA, MANIFEST)
    if code != 0:
        return 1, None
    worst = verdict
    for name, proj_path, data_path, man_path in sublane_chains():
        c, v, _p, _d = check_chain(name, proj_path, data_path,
                                   man_path)
        if c != 0:
            return 1, None
        if v == "EXTENDS":
            worst = "EXTENDS"
    return 0, worst


def _next_seq():
    if os.path.exists(LOG):
        return len([l for l in open(LOG).read().splitlines()
                    if l.strip()]) + 1
    return 1


def _append_receipt(chain, verdict, proj, data):
    receipt = {"seq": _next_seq(),
               "at": datetime.now(timezone.utc).strftime(
                   "%Y-%m-%dT%H:%M:%SZ"),
               "kind": "ESTABLISHMENT", "verdict": verdict,
               "chain": chain,
               "projection_entries_before": proj["entries"],
               "projection_head_before": proj["head"],
               "published_entries": data["entries"],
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
    print(f"[chain8374] work claim {cid}: {status}")
    return True


def main():
    if "--write" in sys.argv:
        if not _flag("--claim-branch") or not _flag("--claim-pair"):
            print("WRITE REFUSED: --claim-branch and "
                  "--claim-pair are required — an establishment "
                  "act may not ship without its registered work "
                  "claim (work_claim.py)")
            return 1
        code, _worst = check()
        if code != 0:
            print("WRITE REFUSED: check does not pass")
            return 1
        _c, verdict, _p, _d = check_chain("parent", PROJ, DATA,
                                          MANIFEST)
        proj_lines = load_lines(PROJ)
        data_lines = load_lines(DATA)
        proj, _ = analyze(proj_lines)
        data, _ = analyze(data_lines)
        if verdict == "EXTENDS":
            seq = _append_receipt("parent", verdict, proj, data)
            with open(PROJ, "w") as f:
                f.write("\n".join(data_lines) + "\n")
            print(f"ESTABLISHED [parent]: projection advanced, "
                  f"receipt seq {seq} appended to "
                  "ESTABLISHMENT__LOG.jsonl")
        else:
            print("[parent] AT_HEAD: projection stands")
        for name, proj_path, data_path, _m in sublane_chains():
            c, v, p2, d2 = check_chain(name, proj_path, data_path, _m)
            if c != 0:
                print(f"WRITE REFUSED [{name}]: check does not pass")
                return 1
            if v != "EXTENDS":
                print(f"[{name}] AT_HEAD: projection stands")
                continue
            os.makedirs(os.path.dirname(proj_path), exist_ok=True)
            seq = _append_receipt(name, v, p2, d2)
            with open(proj_path, "w") as f:
                f.write("\n".join(load_lines(data_path)) + "\n")
            print(f"ESTABLISHED [{name}]: projection advanced, "
                  f"receipt seq {seq} appended to "
                  "ESTABLISHMENT__LOG.jsonl")
        return 0 if _ensure_work_claim() else 1
    code, _ = check()
    return code


if __name__ == "__main__":
    sys.exit(main())
