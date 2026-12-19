#!/usr/bin/env python3
"""Standalone DCAC verifier for a two-platform KV copy.

Recomputes the chain fold from the genesis entry over the
chain.jsonl carried beside this file and compares the two points
the projection supplies. Stdlib only. Exit 0 iff MATCH and both
points agree with PROJECTION.json."""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()


def entry_hash(seq, prev, payload):
    return hashlib.sha256(
        canon({"seq": seq, "prev": prev, "payload": payload})).hexdigest()


def main():
    entries = [json.loads(l) for l in
               open(os.path.join(HERE, "chain.jsonl")) if l.strip()]
    prev, problem = "GENESIS", None
    for e in entries:
        if e.get("prev") != prev:
            problem = "prev mismatch at seq %s" % e.get("seq")
            break
        if e.get("hash") != entry_hash(e["seq"], e["prev"], e["payload"]):
            problem = "hash mismatch at seq %s" % e.get("seq")
            break
        prev = e["hash"]
    verdict = "MATCH" if problem is None else "NON_MATCH"
    proj = json.load(open(os.path.join(HERE, "PROJECTION.json")))
    g = proj["supplies"]["genesis_announcement"]
    h = proj["supplies"]["most_recent_endpoint"]
    points_ok = (entries[0]["hash"] == g["hash"]
                 and prev == h["terminal_hash"]
                 and len(entries) == h["entries"])
    rec = open(os.path.join(HERE, "INSTALLATION__RECORD__01.json"),
               "rb").read()
    rec_ok = (hashlib.sha256(rec).hexdigest()
              == proj["installation_anchor"]["record_sha256"])
    print(json.dumps({"verdict": verdict, "problem": problem,
                      "entries": len(entries), "terminal_anchor": prev,
                      "genesis": entries[0]["hash"],
                      "projection_points_agree": points_ok,
                      "installation_record_digest_agrees": rec_ok},
                     indent=2))
    return 0 if (verdict == "MATCH" and points_ok and rec_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
