#!/usr/bin/env python3
"""Standalone verifier for the SKAP vault-desk chain export
(skap-vault-chain-rules/1).

Recomputes the SKAP vault desk's receipt chain LOCALLY from an
exported NDJSON record stream — per-entry hashes, prev linkage,
sequence — and compares the recomputed terminal anchor and kind
census against the export manifest. The server is not trusted:
the export is the evidence, this script is the recompute.

Chain rules (skap-vault-chain-rules/1), as implemented by the
vault desk's own chain (skap-vault/chain.py):
  entry = {"seq": n, "kind": ..., "side": ..., "pair_id": ...,
           ..., "prev_hash": <hex|"GENESIS">, "hash": <hex>}
  hash    = SHA-256( canonical(entry) ), where the entry is the
            entry object without its "hash" field
  canonical(obj) = JSON, sorted keys, separators (",", ":"),
            serialized with ensure_ascii=false, UTF-8 encoded
  entries are sequential from seq = 1; each entry's prev_hash is
            the previous entry's hash; the first entry's
            prev_hash is the literal "GENESIS".
  entries never contain a value: they carry credential
            references, bindings, value hashes and outcomes only.
  the terminal anchor is the last entry's hash.

This verifier is strict. Any sequence gap, prev-linkage break,
or hash that does not recompute is a MISMATCH.

Usage:
    python3 verifier.py [SOURCE] [--manifest SRC] [--anchor HEX]

SOURCE may be:
  - the export URL (..../skap/vault/data/export.ndjson)
  - the manifest URL (..../skap/vault/data/manifest.json)
  - a local NDJSON export file (give the expected anchor with
    --anchor, or a manifest with --manifest)
  - a local manifest JSON file (its export is read beside it
    when the manifest's export_url is a plain file name, else
    fetched)
Default SOURCE is the published manifest:
    https://stegverse.org/skap/vault/data/manifest.json

Exit code 0 on MATCH, 1 on MISMATCH.
"""
import hashlib
import json
import os
import sys
import urllib.request

DEFAULT_SOURCE = "https://stegverse.org/skap/vault/data/manifest.json"
GENESIS = "GENESIS"


def canonical(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":"),
                      ensure_ascii=False).encode()


def fetch(src):
    if src.startswith("http://") or src.startswith("https://"):
        req = urllib.request.Request(
            src, headers={"User-Agent": "skap-vault-verifier/1"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    with open(src, "rb") as f:
        return f.read()


def fold(lines):
    """Recompute the chain. Returns (state, problems)."""
    prev = GENESIS
    census = {}
    problems = []
    n = 0
    for pos, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        n += 1
        try:
            e = json.loads(line)
        except ValueError:
            problems.append(f"entry {pos}: undecodable line")
            continue
        if e.get("seq") != pos:
            problems.append(
                f"entry {pos}: sequence gap (stored {e.get('seq')})")
        if e.get("prev_hash") != prev:
            problems.append(f"entry {pos}: prev linkage broken")
        body = {k: v for k, v in e.items() if k != "hash"}
        if hashlib.sha256(canonical(body)).hexdigest() != e.get("hash"):
            problems.append(f"entry {pos}: hash does not recompute")
        prev = e.get("hash")
        census[e.get("kind")] = census.get(e.get("kind"), 0) + 1
    return {"entries": n, "census": census, "head": prev}, problems


def main(argv):
    src = DEFAULT_SOURCE
    manifest_src = None
    anchor = None
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--manifest":
            manifest_src = argv[i + 1]
            i += 2
        elif a == "--anchor":
            anchor = argv[i + 1]
            i += 2
        else:
            src = a
            i += 1

    manifest = None
    if src.endswith(".json") and not src.endswith(".ndjson"):
        manifest = json.loads(fetch(src))
        if manifest_src is None:
            manifest_src = src
        export_src = manifest.get("export_url", "")
        if export_src and not export_src.startswith("http"):
            export_src = os.path.join(os.path.dirname(src), export_src) \
                if not src.startswith("http") else export_src
        src = export_src
    raw = fetch(src)
    lines = raw.decode().splitlines()
    state, problems = fold(lines)

    if manifest_src is not None and manifest is None:
        manifest = json.loads(fetch(manifest_src))
    if manifest is not None:
        if manifest.get("entries") != state["entries"]:
            problems.append(
                f"manifest entries {manifest.get('entries')} != "
                f"fold {state['entries']}")
        if manifest.get("terminal_anchor") != state["head"]:
            problems.append("manifest terminal anchor disagrees "
                            "with the fold")
        if manifest.get("census") != state["census"]:
            problems.append("manifest census disagrees with the fold")
        blob = ("\n".join(l for l in lines if l.strip()) + "\n").encode()
        if manifest.get("export_bytes") != len(blob):
            problems.append("manifest export_bytes disagrees")
        if anchor is None:
            anchor = manifest.get("terminal_anchor")
    if anchor is not None and anchor != state["head"]:
        problems.append(f"expected anchor {anchor} != fold head "
                        f"{state['head']}")

    verdict = "MATCH" if not problems else "MISMATCH"
    print(json.dumps({"verdict": verdict,
                      "entries": state["entries"],
                      "census": state["census"],
                      "terminal_anchor": state["head"],
                      "problems": problems}, indent=1))
    return 0 if verdict == "MATCH" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
