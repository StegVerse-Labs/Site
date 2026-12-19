#!/usr/bin/env python3
"""Verify BANNER.json against the DCAC chain carried beside it
and, when a full anchor-chain copy is at hand, against it too.
Usage: verify_banner.py [path-to-anchor-chain.jsonl]
Without the anchor chain file, the DCAC side verifies in full
and the anchor side reports its points as carried (its fold is
checked wherever the chain itself is held)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banner as B

HERE = os.path.dirname(os.path.abspath(__file__))
b = json.load(open(os.path.join(HERE, "BANNER.json")))
dc = [json.loads(l) for l in open(os.path.join(HERE, "chain.jsonl"))]
chains = {"dcac": dc}
if len(sys.argv) > 1:
    chains["anchor_chain"] = [json.loads(l) for l in open(sys.argv[1])]
r = B.verify_banner(b, chains)
r["chains_checked"] = sorted(chains)
r["endpoint"] = b["endpoint"]
print(json.dumps(r, indent=2))
sys.exit(0 if r["verdict"] == "MATCH" else 1)
