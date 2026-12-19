#!/usr/bin/env python3
"""BANNER__01 machinery: refresh by state transition diff, and
verify a banner against the chains it banners.

A banner keeps, per chain: the genesis point, the creation
anchor point (the banner's creation digest anchored into that
chain), and the most recent endpoint. The endpoint advances by
diff only: a refresh records the segment between the standing
point and the chain's current head, verified by recomputing the
fold over that segment, and issues a new banner generation.
Stdlib only; the fold is the chains' own (sha256 over the
canonical {seq, prev, payload})."""
import hashlib, json, time


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()


def entry_hash(seq, prev, payload):
    return hashlib.sha256(
        canon({"seq": seq, "prev": prev, "payload": payload})).hexdigest()


def creation_digest(banner):
    return hashlib.sha256(canon(banner["creation"])).hexdigest()


def _segment(entries, from_seq, from_hash, to_seq):
    """The entries after from_seq up to to_seq, fold-verified
    against from_hash. Returns their hashes or raises."""
    seg = [e for e in entries if from_seq < e["seq"] <= to_seq]
    if len(seg) != to_seq - from_seq:
        raise ValueError("segment incomplete")
    prev, hashes = from_hash, []
    for e in seg:
        if e["prev"] != prev:
            raise ValueError("segment link break at seq %s" % e["seq"])
        if e["hash"] != entry_hash(e["seq"], e["prev"], e["payload"]):
            raise ValueError("segment hash mismatch at seq %s" % e["seq"])
        prev = e["hash"]
        hashes.append(e["hash"])
    return hashes


def refresh(banner, chains):
    """chains: {chain_name: entries}. Applies each standing diff
    and returns (new_banner, diffs). No diff, no new generation."""
    diffs = []
    out = json.loads(json.dumps(banner))
    for name, entries in chains.items():
        head = entries[-1]
        ep = out["endpoint"][name]
        if head["hash"] == ep["hash"]:
            continue
        hashes = _segment(entries, ep["seq"], ep["hash"], head["seq"])
        d = {"chain": name,
             "from": {"seq": ep["seq"], "hash": ep["hash"]},
             "to": {"seq": head["seq"], "hash": head["hash"]},
             "new_entry_hashes": hashes,
             "applied_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                         time.gmtime())}
        out["diff_log"].append(d)
        out["endpoint"][name] = {"seq": head["seq"],
                                 "hash": head["hash"]}
        diffs.append(d)
    if diffs:
        out["generation"] = banner["generation"] + 1
    return out, diffs


def verify_banner(banner, chains):
    """Full check of a banner against the chains at hand: the
    creation digest recomputes; each chain's genesis is the
    banner's; each creation anchor stands on its chain carrying
    the creation digest; each endpoint is a true point of its
    chain, reached by a MATCH fold from genesis, and every
    logged diff segment verifies."""
    problems = []
    if creation_digest(banner) != banner["creation_digest"]:
        problems.append("creation digest mismatch")
    for name, entries in chains.items():
        c = banner["creation"]["chains"][name]
        if entries[0]["hash"] != c["genesis"]["hash"]:
            problems.append("%s: genesis point mismatch" % name)
        a = banner["creation_anchors"][name]
        anchor = next((e for e in entries if e["seq"] == a["seq"]), None)
        if anchor is None or anchor["hash"] != a["hash"]:
            problems.append("%s: creation anchor not on chain" % name)
        elif (anchor["payload"].get("digest")
                != banner["creation_digest"]):
            problems.append("%s: creation anchor digest mismatch" % name)
        ep = banner["endpoint"][name]
        try:
            _segment(entries, 0, "GENESIS", ep["seq"])
            if entries[ep["seq"] - 1]["hash"] != ep["hash"]:
                problems.append("%s: endpoint hash mismatch" % name)
        except ValueError as exc:
            problems.append("%s: endpoint fold: %s" % (name, exc))
        point = banner["creation_anchors"][name]
        for d in banner["diff_log"]:
            if d["chain"] != name:
                continue
            try:
                _segment(entries, point["seq"], point["hash"],
                         d["to"]["seq"])
            except ValueError as exc:
                problems.append("%s: diff segment: %s" % (name, exc))
            point = d["to"]
        if point["hash"] != ep["hash"]:
            problems.append("%s: diff chain does not reach endpoint"
                            % name)
    return {"verdict": "MATCH" if not problems else "NON_MATCH",
            "problems": problems}
