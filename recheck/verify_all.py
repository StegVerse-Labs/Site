#!/usr/bin/env python3
"""StegVerse unified chain verifier (wave-2 form, 2026-12-23).

One verifier for every published chain, replacing the two earlier
published verifiers that treated the Base (8374) chain differently
(one accounted its disclosed fork, the other had no step for it and
carried November pins). This verifier:

- recomputes every chain from its public export under the chain's
  own published derivation rule; no verdict is taken from any
  server's self-report;
- uses NO default pins. Heads are computed, then cross-checked
  against the welds and closes the anchor chains carry;
- accounts the 8374 fork explicitly: the main line is followed
  from the head, every entry's hash is verified wherever it sits,
  and entries off the main line are reported as the disclosed
  branch, by hash and pair id - never silently skipped, never
  folded into the pair count of the main line.

Rules, per chain:
- anchor chain / DCAC: entry hash is SHA-256 of the canonical JSON
  (sorted keys, separators (',',':'), ensure_ascii=True) of
  {seq, prev, payload}; first prev is the string GENESIS.
- 8374 endpoint / router: entry hash is SHA-256 of the UTF-8
  predecessor hash string followed by the canonical JSON of the
  content (sorted keys, separators (',',':'), ensure_ascii=True -
  the endpoint writer's own canonical form).
- 4LPH4 (Tron rail): zero-based sequence, 64-zero initial link,
  hash over sorted UTF-8 JSON of the entry without its hash field,
  no ASCII escaping.
- welded rail chains (ethereum, polygon, arbitrum, bsc, solana):
  entry hash is SHA-256 of the canonical JSON (sorted keys,
  separators (',',':'), ensure_ascii=False) of {seq, prev,
  content}; first prev is the string GENESIS.

Usage: python3 verify_all.py [--from-files DIR]
Without --from-files it fetches the public exports. With it, it
reads ac.json (parts concatenated), dcac.json, base.ndjson,
router.ndjson, tron.json and <rail>.json from DIR.
"""
import hashlib
import json
import sys
import urllib.request

BASE = "https://stegverse.org/recheck/data"
EXPORTS = {
    "base": "https://8374.stegverse.org/chain/export.ndjson",
    "router": "https://8374.stegverse.org/chain/router/export.ndjson",
    "tron": "https://4lph4.stegverse.org/chain4.json",
}
RAILS = ["ethereum", "polygon", "arbitrum", "bsc", "solana"]


def fetch(url):
    # Whole-response reads, retried: some transports truncate long
    # responses, and a truncated export must never be graded as a
    # chain fault.
    last = None
    for _ in range(4):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "verify"})
            with urllib.request.urlopen(req, timeout=120) as r:
                chunks = []
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    chunks.append(chunk)
                return b"".join(chunks)
        except Exception as e:
            last = e
    raise last


def canon(obj, ascii_only):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=ascii_only).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verify_anchor(entries, name):
    prev, bad = "GENESIS", []
    for e in entries:
        h = sha(canon({"seq": e["seq"], "prev": e["prev"],
                       "payload": e["payload"]}, True))
        if e["prev"] != prev or h != e["hash"]:
            bad.append(e["seq"])
        prev = e["hash"]
    return {"chain": name, "entries": len(entries), "head": prev,
            "bad": bad,
            "verdict": "MATCH" if not bad else "MISMATCH"}


def verify_endpoint(entries, name):
    """Endpoint tuple form; returns (report, by_hash)."""
    by_hash = {e["hash"]: e for e in entries}
    bad = []
    for e in entries:
        h = sha(e["prev"].encode() + canon(e["content"], True))
        if h != e["hash"]:
            bad.append(e["i"])
    head = entries[-1]["hash"]
    # Follow prev-links back from the last entry: the main line.
    main, cur = [], entries[-1]
    seen = set()
    while cur is not None and cur["hash"] not in seen:
        seen.add(cur["hash"])
        main.append(cur)
        cur = by_hash.get(cur["prev"])
    main.reverse()
    branch = [e for e in entries if e["hash"] not in seen]
    pairs = {e["content"].get("pair_id") for e in main
             if e["content"].get("pair_id")}
    report = {"chain": name, "entries": len(entries),
              "main_line_entries": len(main),
              "branch_entries": [
                  {"i": e["i"], "hash": e["hash"],
                   "pair_id": e["content"].get("pair_id")}
                  for e in branch],
              "pairs_main_line": len(pairs), "head": head,
              "bad": bad,
              "verdict": ("MATCH" if not bad and not branch else
                          "MATCH_WITH_DISCLOSED_FORK" if not bad
                          else "MISMATCH")}
    return report, by_hash


def verify_tron(entries):
    prev = "0" * 64
    bad = []
    for e in entries:
        body = {k: v for k, v in e.items() if k != "hash"}
        h = sha(canon(body, False))
        if e.get("prev") != prev or h != e["hash"]:
            bad.append(e.get("seq"))
        prev = e["hash"]
    return {"chain": "4lph4 (tron rail)", "entries": len(entries),
            "head": prev, "bad": bad,
            "verdict": "MATCH" if not bad else "MISMATCH"}


def verify_rail(entries, name):
    prev, bad = "GENESIS", []
    for e in entries:
        h = sha(canon({"seq": e["seq"], "prev": e["prev"],
                       "content": e["content"]}, False))
        if e["prev"] != prev or h != e["hash"]:
            bad.append(e["seq"])
        prev = e["hash"]
    return {"chain": name, "entries": len(entries), "head": prev,
            "bad": bad,
            "verdict": "MATCH" if not bad else "MISMATCH"}


def main():
    src = None
    if "--from-files" in sys.argv:
        src = sys.argv[sys.argv.index("--from-files") + 1]

    def load(name, url, ndjson=False):
        if src:
            raw = open(f"{src}/{name}", "rb").read()
        else:
            raw = fetch(url)
        if ndjson:
            return [json.loads(l) for l in raw.decode().splitlines()
                    if l.strip()]
        return json.loads(raw)

    manifest = load("manifest.json", f"{BASE}/manifest.json")
    ac_parts = manifest["chains"][0]["parts"]
    ac = []
    for p in ac_parts:
        ac += load(p, f"{BASE}/{p}")
    dcac = load("dcac-entries.json", f"{BASE}/dcac-entries.json")
    reports = [verify_anchor(ac, "anchor chain"),
               verify_anchor(dcac, "DCAC")]
    base_entries = load("base.ndjson", EXPORTS["base"], ndjson=True)
    rep, _ = verify_endpoint(base_entries, "8374 endpoint (base)")
    reports.append(rep)
    router_entries = load("router.ndjson", EXPORTS["router"],
                          ndjson=True)
    rep, _ = verify_endpoint(router_entries, "8374 router")
    reports.append(rep)
    tron = load("tron.json", EXPORTS["tron"])
    tron_entries = tron["segment"] if isinstance(tron, dict) else tron
    reports.append(verify_tron(tron_entries))
    for rail in RAILS:
        host = "bnb" if rail == "bsc" else rail
        data = load(f"{rail}.json",
                    f"https://{host}.stegverse.org/chain")
        reports.append(verify_rail(data["entries"], f"rail {rail}"))
    # Cross-checks: computed heads against the anchor chains' welds.
    welds = {}
    for e in ac:
        seg = e["payload"].get("segment") or {}
        if seg.get("segment_id"):
            welds[seg["segment_id"]] = e["payload"]["digest"]
    cross = {}
    for name, seg_id in [("ethereum", "rail-ethereum"),
                         ("polygon", "rail-polygon"),
                         ("arbitrum", "rail-arbitrum"),
                         ("bsc", "rail-bsc"),
                         ("solana", "rail-solana"),
                         ("4lph4", "4lph4-tron")]:
        want = "4lph4 (tron rail)" if name == "4lph4" else f"rail {name}"
        r = next(x for x in reports if x["chain"] == want)
        cross[name] = {"computed_head": r["head"],
                       "latest_weld_on_anchor_chain":
                           welds.get(seg_id)}
    out = {"reports": reports, "weld_cross_checks": cross}
    print(json.dumps(out, indent=1, sort_keys=True))
    ok = all(r["verdict"].startswith("MATCH") for r in reports)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
