#!/usr/bin/env python3
"""StegVerse unified chain verifier (wave-2 form, 2026-12-23;
cure round 3 wave C, 2026-12-24: the endpoint walk must reach
genesis with every off-line entry accounted, close spans and
twin presence bear on the exit code, the snapshot manifest is
checked against the data it describes, and the live AC/DCAC
exports are verified in full rather than compared at their
stored terminal hash).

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
    # chain fault. The Python urllib transport through this host's
    # egress proxy truncates large exports SILENTLY (no exception,
    # the body just ends early - seen on the 114 MB router export
    # and the base ndjson export), so the fetch rides curl, the
    # transport the record's standing rule names for public-face
    # reads. --fail makes HTTP errors raise instead of returning
    # an error page as if it were the export.
    import subprocess

    def once(u, rng=None):
        cmd = ["curl", "-fsSL", "--max-time", "280",
               "-A", "verify", u]
        if rng is not None:
            cmd += ["-r", rng]
        return subprocess.run(cmd, capture_output=True, check=True)

    last = None
    for _ in range(2):
        try:
            return once(url).stdout
        except Exception as e:
            last = e
    try:
        return fetch_ranged(url, once)
    except Exception:
        raise last


def fetch_ranged(url, once=None):
    # Ranged assembly (cure round 3, wave C): the egress proxy
    # also cuts long whole-response transfers partway - the
    # 114 MB router export was closing with 10-14 MB unread on
    # every attempt, and one attempt closed cleanly enough for
    # curl to call it success at a truncated length, so the live
    # run died in transport before any check could bear on its
    # exit code. The endpoints answer Range requests (206,
    # byte-identical slices, exact sizes), so the body is
    # reassembled from 32 MiB ranges, each short enough to
    # survive the cut. Termination is the first short range;
    # a failed range at a clean chunk boundary is the end of
    # the body only when a one-byte probe at the boundary is
    # itself refused (416 past EOF).
    import subprocess
    if once is None:
        def once(u, rng=None):
            cmd = ["curl", "-fsSL", "--max-time", "280",
                   "-A", "verify", u]
            if rng is not None:
                cmd += ["-r", rng]
            return subprocess.run(cmd, capture_output=True,
                                  check=True)
    chunk = 32 * 1024 * 1024
    parts = []
    got = 0
    last = None
    while True:
        end = got + chunk - 1
        part = None
        for _ in range(4):
            try:
                part = once(url, f"{got}-{end}").stdout
                break
            except Exception as e:
                last = e
        if part is None:
            if got:
                try:
                    once(url, f"{got}-{got}")
                except Exception:
                    break
            raise last
        parts.append(part)
        got += len(part)
        if len(part) < chunk:
            break
    body = b"".join(parts)
    if not body:
        raise last
    return body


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
    """Endpoint tuple form; returns (report, by_hash).

    Cure round 3 (R3-02): the walk from the head must TERMINATE
    at the chain's genesis - the export's first entry, whose prev
    is the string GENESIS - and every entry off the main line
    must be accounted: its own prev-walk must reach a main-line
    entry, the way the disclosed fork's branch entries walk back
    to the fork point. Before this cure the walk stopped wherever
    a prev went missing and filed everything beyond the gap as
    "branch", so a copy with entries removed - one, six hundred,
    or all but the last five - still graded MATCH. A truncated or
    holed copy now fails: the walk ends away from genesis, or the
    entries before the gap reach no main line."""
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
    problems = []
    if not main or main[0] is not entries[0] \
            or main[0].get("prev") != "GENESIS":
        problems.append(
            "main line does not reach genesis: the walk from the "
            "head ends at entry %s, not at the export's first "
            "entry with prev GENESIS"
            % (main[0]["i"] if main else None))
    for b in branch:
        cur, bseen = b, set()
        while cur is not None and cur["hash"] not in seen \
                and cur["hash"] not in bseen:
            bseen.add(cur["hash"])
            cur = by_hash.get(cur["prev"])
        if cur is None or cur["hash"] not in seen:
            problems.append(
                "branch entry %s (hash %s) reaches no main-line "
                "entry; it is unaccounted, not a disclosed branch"
                % (b["i"], b["hash"]))
    pairs = {e["content"].get("pair_id") for e in main
             if e["content"].get("pair_id")}
    report = {"chain": name, "entries": len(entries),
              "main_line_entries": len(main),
              "branch_entries": [
                  {"i": e["i"], "hash": e["hash"],
                   "pair_id": e["content"].get("pair_id")}
                  for e in branch],
              "pairs_main_line": len(pairs), "head": head,
              "bad": bad, "problems": problems,
              "verdict": ("MATCH" if not bad and not problems
                          and not branch else
                          "MATCH_WITH_DISCLOSED_FORK" if not bad
                          and not problems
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

    def parse(raw, ndjson=False):
        if ndjson:
            return [json.loads(l) for l in raw.decode().splitlines()
                    if l.strip()]
        return json.loads(raw)

    def load(name, url, ndjson=False):
        if src:
            return parse(open(f"{src}/{name}", "rb").read(),
                         ndjson)
        try:
            return parse(fetch(url), ndjson)
        except Exception:
            # A whole-response body can arrive cleanly closed
            # yet truncated (see fetch_ranged); a parse failure
            # is retried once against the ranged assembly before
            # the run treats anything as a fault.
            return parse(fetch_ranged(url), ndjson)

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
    # Cross-checks: computed heads against the anchor chains'
    # welds and closes. ENFORCED since cure round 2 (R2-09: in
    # v1 these printed but never moved the exit code). A weld
    # pins a moment: the enforced property is ancestry — the
    # latest welded digest for a segment must be the computed
    # head itself or an entry hash inside the computed chain.
    # A weld digest found nowhere in the chain means the chains
    # diverged, and the run fails.
    hashes = {"8374 endpoint (base)":
              [e["hash"] for e in base_entries],
              "4lph4 (tron rail)":
              [e["hash"] for e in tron_entries]}
    for rail in RAILS:
        host = "bnb" if rail == "bsc" else rail
        data = load(f"{rail}.json",
                    f"https://{host}.stegverse.org/chain")
        hashes[f"rail {rail}"] = [e["hash"] for e in data["entries"]]
    welds = {}
    for e in ac:
        seg = e["payload"].get("segment") or {}
        if seg.get("segment_id"):
            welds[seg["segment_id"]] = e["payload"]["digest"]
    # Twin consistency: for every segment closed on both chains,
    # the shared fields of the latest closes must agree (the
    # chain-local prev_close is exempt by schema v2.1).
    def latest_closes(entries):
        out = {}
        for e in entries:
            seg = e["payload"].get("segment") or {}
            if seg.get("segment_id"):
                out[seg["segment_id"]] = (
                    e["payload"]["digest"], seg.get("span_first"),
                    seg.get("span_last"),
                    seg.get("manifest_sha256"))
        return out
    ac_c, dc_c = latest_closes(ac), latest_closes(dcac)
    twin_bad = {s: (ac_c[s], dc_c[s]) for s in ac_c
                if s in dc_c and ac_c[s] != dc_c[s]}
    cross = {}
    cross_ok = True
    for name, seg_id, want in [
            ("ethereum", "rail-ethereum", "rail ethereum"),
            ("polygon", "rail-polygon", "rail polygon"),
            ("arbitrum", "rail-arbitrum", "rail arbitrum"),
            ("bsc", "rail-bsc", "rail bsc"),
            ("solana", "solana-rail-segment", "rail solana"),
            ("4lph4", "tron-4lph4-segment", "4lph4 (tron rail)"),
            ("base", "base-8374-segment", "8374 endpoint (base)")]:
        r = next(x for x in reports if x["chain"] == want)
        w = welds.get(seg_id)
        if w is None:
            status = "NO_WELD_ON_RECORD"
            cross_ok = False
        elif w == r["head"]:
            status = "AT_HEAD"
        elif w in hashes[want]:
            status = "ANCESTOR"
        else:
            status = "NOT_IN_CHAIN"
            cross_ok = False
        # Cure round 3 (verifier coverage): the latest close binds
        # a span - the close's head was the span_last-th entry of
        # its segment when it closed. The computed chain must
        # still carry that head at a position at or beyond the
        # span end. A copy with entries removed ahead of the
        # close (the disclosed Base branch among them) puts the
        # head too early and fails here, even when every hash
        # that remains still recomputes.
        close = ac_c.get(seg_id)
        if close is not None and close[2] is not None \
                and w in hashes[want]:
            if hashes[want].index(w) + 1 < close[2]:
                status = "CLOSE_SPAN_AHEAD_OF_CHAIN"
                cross_ok = False
        # Cure round 3 (verifier coverage): for these enforced
        # segments the close must stand on BOTH chains. A copy
        # with the DCAC twins removed leaves nothing for the
        # comparison above to catch; absence is now a mismatch.
        if seg_id not in dc_c:
            twin_bad[seg_id] = (ac_c.get(seg_id), None)
        cross[name] = {"computed_head": r["head"],
                       "latest_weld_on_anchor_chain": w,
                       "weld_status": status}
    # Manifest consistency (cure round 3, verifier coverage):
    # the snapshot manifest states each chain's entry count and
    # head; those statements must equal what the data files
    # themselves recompute to. An altered - or stale - manifest
    # head fails the run instead of printing beside a pass.
    manifest_bad = []
    for idx, rep in ((0, reports[0]), (1, reports[1])):
        stated = manifest["chains"][idx]
        if stated.get("entries") != rep["entries"] \
                or stated.get("head") != rep["head"]:
            manifest_bad.append({
                "chain": rep["chain"],
                "stated_entries": stated.get("entries"),
                "stated_head": stated.get("head"),
                "computed_entries": rep["entries"],
                "computed_head": rep["head"]})
    # Live-vs-recheck: the AC/DCAC copies this page republishes
    # must carry the same heads as the live exports (skipped in
    # --from-files mode, and reported as skipped). Cure round 3:
    # the live exports are now verified in full, not merely
    # compared at their stored terminal hash - a live payload
    # changed under an unchanged stored head fails here.
    live_check = "SKIPPED_FROM_FILES"
    if not src:
        live_ac = load("live-ac.json",
                       "https://ac.stegverse.org/anchor/chain")
        live_dc = load("live-dcac.json",
                       "https://dcac.stegverse.org/dcac/chain")
        la = live_ac["entries"] if isinstance(live_ac, dict) \
            else live_ac
        ld = live_dc["entries"] if isinstance(live_dc, dict) \
            else live_dc
        la_rep = verify_anchor(la, "anchor chain (live)")
        ld_rep = verify_anchor(ld, "DCAC (live)")
        live_check = (
            "MATCH" if la_rep["verdict"] == "MATCH"
            and ld_rep["verdict"] == "MATCH"
            and la_rep["head"] == ac[-1]["hash"]
            and ld_rep["head"] == dcac[-1]["hash"]
            and len(la) == len(ac) and len(ld) == len(dcac)
            else "STALE")
    out = {"reports": reports, "weld_cross_checks": cross,
           "twin_close_mismatches": twin_bad,
           "manifest_mismatches": manifest_bad,
           "live_vs_recheck": live_check}
    print(json.dumps(out, indent=1, sort_keys=True))
    ok = all(r["verdict"].startswith("MATCH") for r in reports)
    ok = ok and cross_ok and not twin_bad and not manifest_bad \
        and live_check in ("MATCH", "SKIPPED_FROM_FILES")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
