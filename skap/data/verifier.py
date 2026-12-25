#!/usr/bin/env python3
"""Standalone verifier for the SKAP signing receipt-chain export
(receipt-chain-rules/1).

Recomputes the signing chain LOCALLY from an exported NDJSON
record stream — linkage, per-entry hashes, pair structure — and
compares the recomputed terminal anchor against the anchor stated
in the export manifest. The server is not trusted: the export is
the evidence, this script is the recompute.

Chain rules (receipt-chain-rules/1), as implemented by the SKAP
signing service:
  entry  = {"i": n, "prev": <hex digest | "GENESIS">,
            "content": {...}, "hash": <hex digest>}
  hash   = SHA-256( prev encoded as UTF-8
                    || canonical(content) )
  canonical(obj) = JSON, sorted keys, separators (",", ":"),
                   serialized with ensure_ascii=true
  entries are sequential from i = 1; each entry's prev is the
  previous entry's hash ("GENESIS" for the first).
  a receipt pair is two consecutive entries sharing
  content.pair_id, with content.index_in_pair 0 and 1; the second
  member's content.pair_anchor equals the first member's entry
  hash.
  an entry carrying no pair_id is a SINGLETON: complete by class,
  never a pair member and never an unmatched pair.
  the terminal anchor is the last entry's hash.

This verifier is strict: the signing chain's own replay carries no
structural accounting, and none is applied here. Any index gap,
prev-linkage break, or unmatched pair is a MISMATCH.

Usage:
    python3 verify_chain.py [SOURCE] [--manifest SRC] [--anchor HEX]

SOURCE may be:
  - the export URL (..../skap/data/export.ndjson)
  - the manifest URL (..../skap/data/manifest.json)
  - a local NDJSON export file (give the expected anchor with
    --anchor, or a manifest with --manifest)
  - a local manifest JSON file (its export is read beside it when
    the manifest's export_url is a plain file name, else fetched)
Default SOURCE is the published manifest:
    https://stegverse.org/skap/data/manifest.json

Exit code 0 on MATCH, 1 on MISMATCH.
"""
import hashlib
import json
import sys
import urllib.request

DEFAULT_SOURCE = "https://stegverse.org/skap/data/manifest.json"


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":")).encode()


def digest(prev, content):
    return hashlib.sha256(prev.encode() + canonical(content)).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "skap-verify-chain/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def read_source(src):
    """Return (export_lines, manifest_dict_or_None)."""
    if src.startswith("http://") or src.startswith("https://"):
        if src.endswith(".json"):
            man = json.loads(fetch(src).decode())
            raw = fetch(man["export_url"])
            return raw.decode().splitlines(), man
        raw = fetch(src)
        return raw.decode().splitlines(), None
    with open(src, "rb") as f:
        raw = f.read()
    try:
        man = json.loads(raw.decode())
        if isinstance(man, dict) and "export_url" in man:
            eu = man["export_url"]
            if eu.startswith("http"):
                eraw = fetch(eu)
            else:
                import os
                with open(os.path.join(
                        os.path.dirname(os.path.abspath(src)),
                        eu), "rb") as f:
                    eraw = f.read()
            return eraw.decode().splitlines(), man
    except (ValueError, UnicodeDecodeError):
        pass
    return raw.decode().splitlines(), None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = args[0] if args else DEFAULT_SOURCE
    manifest = None
    anchor = None
    if "--manifest" in sys.argv:
        msrc = sys.argv[sys.argv.index("--manifest") + 1]
        if msrc.startswith("http"):
            manifest = json.loads(fetch(msrc).decode())
        else:
            manifest = json.load(open(msrc))
    if "--anchor" in sys.argv:
        anchor = sys.argv[sys.argv.index("--anchor") + 1]
    lines, man = read_source(src)
    if manifest is None:
        manifest = man
    lines = [l for l in lines if l.strip()]
    problems = []
    prev = "GENESIS"
    pairs = {}
    order = []
    for pos, line in enumerate(lines, start=1):
        e = json.loads(line)
        if e["i"] != pos:
            problems.append(f"entry {pos}: index gap (stored {e['i']})")
        if e["prev"] != prev:
            problems.append(f"entry {pos}: prev linkage broken")
        if digest(e["prev"], e["content"]) != e["hash"]:
            problems.append(f"entry {pos}: hash does not recompute")
        prev = e["hash"]
        c = e["content"]
        pid = c.get("pair_id")
        if pid is not None:
            pairs.setdefault(pid, []).append((pos, e))
            order.append(pid)
    seen_order = []
    for pid in order:
        if pid not in seen_order:
            seen_order.append(pid)
    for pid, members in pairs.items():
        if len(members) != 2:
            problems.append(f"pair {pid}: {len(members)} members")
            continue
        (p0, e0), (p1, e1) = members
        if p1 != p0 + 1:
            problems.append(f"pair {pid}: members not consecutive")
        if e0["content"].get("index_in_pair") != 0 \
                or e1["content"].get("index_in_pair") != 1:
            problems.append(f"pair {pid}: index_in_pair not 0/1")
        if e1["content"].get("pair_anchor") != e0["hash"]:
            problems.append(f"pair {pid}: pair_anchor does not bind "
                            "the first member")
    expected = anchor or (manifest or {}).get("terminal_anchor")
    if expected is not None and expected != prev:
        problems.append(f"terminal anchor mismatch: recomputed "
                        f"{prev}, expected {expected}")
    verdict = "MATCH" if not problems else "MISMATCH"
    print(json.dumps({"verdict": verdict, "entries": len(lines),
                      "pairs": len(pairs), "terminal_anchor": prev,
                      "problems": problems}, indent=1))
    return 0 if verdict == "MATCH" else 1


if __name__ == "__main__":
    sys.exit(main())
