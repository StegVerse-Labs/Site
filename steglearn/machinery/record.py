#!/usr/bin/env python3
"""Append one entry to the StegLearn receipt chain (chain.jsonl).

Usage: python3 record.py "<act>" "<detail>" [file ...]

The chain is the site's own record, kept in the construction the
lessons teach: each entry's hash is the SHA-256 of the previous
entry's hash, a newline, and the entry's canonical line (its JSON
with sorted keys and compact separators, without the hash field).
The genesis entry's previous hash is 64 zero characters. With no
file arguments, the entry receipts the hashes of the whole face.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CHAIN = os.path.join(HERE, "chain.jsonl")
FACE_FILES = [
    "index.html", "hash-check.html", "chain-builder.html", "replay-bench.html",
    "divergence-finder.html", "signing-bench.html", "anchor-desk.html",
    "crossing-bench.html", "determination-desk.html",
    "language-request.html", "language-pending.html", "language-unrecognized.html",
    "i18n.js", "languages.json", "serve.py",
]
GENESIS = "0" * 64


def file_hash(name):
    with open(os.path.join(HERE, name), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def canonical(entry):
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def append_entry(act, detail, names=None):
    names = names or FACE_FILES
    prev = GENESIS
    seq = 0
    if os.path.exists(CHAIN):
        with open(CHAIN, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    seq += 1
                    prev = json.loads(line)["hash"]
    entry = {
        "seq": seq + 1,
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "act": act,
        "detail": detail,
        "files": {n: file_hash(n) for n in names},
        "prev": prev,
    }
    entry["hash"] = hashlib.sha256((prev + "\n" + canonical(entry)).encode("utf-8")).hexdigest()
    with open(CHAIN, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def main():
    entry = append_entry(sys.argv[1], sys.argv[2], sys.argv[3:] or None)
    print("entry %d  %s" % (entry["seq"], entry["hash"]))


if __name__ == "__main__":
    main()
