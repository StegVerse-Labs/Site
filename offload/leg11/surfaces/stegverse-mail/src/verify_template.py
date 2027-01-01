#!/usr/bin/env python3
"""Standalone verifier for a Legal Briefs board chain export.

Usage: python3 verify.py <export.json | URL of /chain/export.json>

Recomputes every entry hash and the prev_hash linkage from the
canonical form (JSON, sorted keys, compact separators, UTF-8)
and compares the recomputed terminal anchor with the export's.
Standard library only.
"""
import hashlib
import json
import sys
import urllib.request


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "export.json"
    if src.startswith("http://") or src.startswith("https://"):
        # Identify honestly: some edges refuse the default
        # Python-urllib agent on sight, which would wall off the
        # public export from the very tool published to check it.
        req = urllib.request.Request(
            src, headers={"User-Agent":
                          "stegverse-chain-verifier/1.0"})
        raw = urllib.request.urlopen(req).read()
    else:
        raw = open(src, "rb").read()
    doc = json.loads(raw.decode("utf-8"))
    entries = doc["entries"]
    prev = "0" * 64
    for i, e in enumerate(entries):
        if e.get("seq") != i:
            print("MISMATCH seq at", i)
            return 1
        if e.get("prev_hash") != prev:
            print("MISMATCH prev_hash at", i)
            return 1
        body = {k: v for k, v in e.items() if k != "hash"}
        h = hashlib.sha256(canonical(body)).hexdigest()
        if h != e.get("hash"):
            print("MISMATCH hash at", i)
            return 1
        prev = h
    if prev != doc.get("terminal_anchor"):
        print("MISMATCH terminal anchor")
        return 1
    print("MATCH: %d entries, terminal anchor %s" % (len(entries),
                                                     prev))
    return 0


if __name__ == "__main__":
    sys.exit(main())
