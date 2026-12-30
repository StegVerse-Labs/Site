#!/usr/bin/env python3
"""Segment closer for the doc-escrow service's completion transition.

Invoked BY the escrow service (never by a human hand) at the moment
a key holder's walk completes. Issues the W-7 segment close on the
anchor service over the escrow chain span the service presents,
computing prev_close from the anchor chain's own closes for the
segment_id (the last close's hash, or GENESIS_SEGMENT for the
first). Prints one JSON line: {"ok": true, "seq": N, "hash": H} or
{"ok": false, "error": ...}.
"""
import json
import os
import sys

sys.path.insert(0, "/home/hatch/workspace/anchor-service")
import anchor_chain as ac


def main():
    segment_id, head, first, last, purpose = sys.argv[1:6]
    closes = []
    for e in ac._read_all():
        p = e.get("payload") or {}
        if p.get("kind") == "SEGMENT_CLOSE" and \
                (p.get("segment") or {}).get("segment_id") == segment_id:
            closes.append(e)
    prev_close = closes[-1]["hash"] if closes else ac.SEGMENT_GENESIS
    res = ac.issue_segment_close(segment_id, head, int(first),
                                 int(last), prev_close,
                                 purpose=purpose)
    if res.get("ok"):
        r = res["receipt"]
        print(json.dumps({"ok": True, "seq": r["seq"],
                          "hash": r["hash"],
                          "prev_close": prev_close}))
    else:
        print(json.dumps({"ok": False, "result": res})[:600])
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
