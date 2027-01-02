#!/usr/bin/env python3
"""Reconstruct worker-merged-deployment.js from its Diathesis receipt chain.

Fold rule (stated in the genesis receipt, re-derived here, never trusted):
  entry_hash = sha256( (prev_hash + "\\n" + canonical_json(entry minus "hash")) )
  canonical_json = json.dumps(sort_keys=True, separators=(",", ":"),
                              ensure_ascii=False) encoded as UTF-8.
Genesis prev_hash is the literal string "GENESIS".

The fold verifies, in order: every chain link, every segment payload's
sha256 against its segment receipt, and the reassembled whole against the
genesis receipt's source_sha256. It writes the output only on full ALLOW.

Usage: reconstruct.py <pack_dir> <output_path>
"""
import hashlib
import json
import sys
from pathlib import Path


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def entry_hash(entry, prev_hash):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256((prev_hash + "\n" + canon(body)).encode("utf-8")).hexdigest()


def main():
    pack = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    entries = [json.loads(line) for line in (pack / "receipts.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]

    prev = "GENESIS"
    genesis = None
    segments = []
    terminal = None
    for i, entry in enumerate(entries):
        h = entry_hash(entry, prev)
        if h != entry["hash"]:
            print(f"FAIL_CLOSED: chain link broken at seq {entry.get('seq')} (recomputed {h}, filed {entry['hash']})")
            return 1
        prev = h
        if entry["type"] == "CARRIAGE_GENESIS":
            genesis = entry
        elif entry["type"] == "SEGMENT":
            segments.append(entry)
        elif entry["type"] == "TERMINAL_ANCHOR":
            terminal = entry

    if genesis is None or terminal is None:
        print("FAIL_CLOSED: genesis or terminal anchor receipt missing")
        return 1
    if terminal["terminal_hash_basis"] != prev and terminal["hash"] != prev:
        print("FAIL_CLOSED: terminal anchor is not the chain head")
        return 1
    if len(segments) != genesis["segment_count"]:
        print(f"FAIL_CLOSED: {len(segments)} segment receipts, genesis states {genesis['segment_count']}")
        return 1

    buf = bytearray()
    for entry in sorted(segments, key=lambda e: e["seq"]):
        payload = (pack / "segments" / entry["payload"]).read_bytes()
        if len(payload) != entry["length"]:
            print(f"FAIL_CLOSED: segment seq {entry['seq']} length {len(payload)} != receipt {entry['length']}")
            return 1
        digest = hashlib.sha256(payload).hexdigest()
        if digest != entry["segment_sha256"]:
            print(f"FAIL_CLOSED: segment seq {entry['seq']} sha256 {digest} != receipt {entry['segment_sha256']}")
            return 1
        if entry["offset"] != len(buf):
            print(f"FAIL_CLOSED: segment seq {entry['seq']} offset {entry['offset']} != fold position {len(buf)}")
            return 1
        buf.extend(payload)

    whole = hashlib.sha256(bytes(buf)).hexdigest()
    if whole != genesis["source_sha256"] or len(buf) != genesis["total_bytes"]:
        print(f"FAIL_CLOSED: reassembled sha256 {whole} / {len(buf)} B != genesis {genesis['source_sha256']} / {genesis['total_bytes']} B")
        return 1

    out_path.write_bytes(bytes(buf))
    print(f"ALLOW: reconstructed {len(buf)} bytes, sha256 {whole}")
    print(f"ALLOW: chain head (terminal anchor) {prev}, {len(entries)} receipts, {len(segments)} segments")
    return 0


if __name__ == "__main__":
    sys.exit(main())
