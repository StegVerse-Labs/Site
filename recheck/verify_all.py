#!/usr/bin/env python3
"""Recompute both anchors, the seven rails and the 8374 router.

python3 verify_all.py                         # compare with live AC and DCAC
python3 verify_all.py --save-files snapshot   # also keep verified inputs
python3 verify_all.py --from-files snapshot   # no network, no freshness claim

Python 3.11+, curl for network mode. Capture into a new directory. The
snapshot contains data/manifest.json and its parts, two endpoint NDJSON
exports and their manifests, tron.json, five rail JSON exports, and the
companion records. Use verify_heads.py separately for signature checks.
An older flat directory can still be used if the same inputs are present.
Exit 0 requires complete replay. Exit 1 means incomplete or invalid evidence.
A local capture is evidence of the bytes checked, not a trusted timestamp.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SITE = "https://stegverse.org/recheck/"
RAILS = ("ethereum", "polygon", "arbitrum", "bsc", "solana")
SEGMENTS = {**{"rail-" + n: n for n in RAILS[:-1]},
            "solana-rail-segment": "solana", "tron-4lph4-segment": "tron",
            "base-8374-segment": "base"}
FILINGS = {"specimens-chain-native", "recheck-verifier", "cure-round-3-wave-d"}
V1 = ("8374", "ethereum", "polygon", "arbitrum", "bsc", "solana", "4lph4")
EXPORTS = {
    "base.ndjson": "https://8374.stegverse.org/chain/export.ndjson",
    "router.ndjson": "https://8374.stegverse.org/chain/router/export.ndjson",
    "base-manifest.json": "https://8374.stegverse.org/chain/manifest.json",
    "router-manifest.json": "https://8374.stegverse.org/chain/router/manifest.json",
    "tron.json": "https://4lph4.stegverse.org/chain4.json",
    "live-ac.json": "https://ac.stegverse.org/anchor/chain",
    "live-dcac.json": "https://dcac.stegverse.org/dcac/chain",
    **{n + ".json": f"https://{'bnb' if n == 'bsc' else n}.stegverse.org/chain"
       for n in RAILS},
}
# These are historical coordinates. Neither tip is hardcoded.
FILES = {
    (292, None): "rules/RULE__ARTIFACT__ANCHOR__WRITER__01.md",
    (None, 1): "rules/DCAC__RULE__01.md",
    (329, None): "heads/attestation.json",
    (330, 34): "specimens/wave3-manifest.json",
    (331, 35): "corrections/GENESIS__WELD__CORRECTION__01.md",
    (332, 36): "corrections/TRUNCATED__LABELS__MAPPING__01.md",
    (334, 38): "corrections/BASE__CLOSE__MANIFEST__CORRECTION__01.md",
    (337, 41): "pq/PQ__MIGRATION__RULE__02.md",
    (338, 42): "pq/proof-of-possession.json",
    (343, 47): "specimens/v3-manifest.json",
    (346, 50): "heads/attestation-v2.json",
    (348, 51): "pq/PQ__MIGRATION__RULE__03.md",
    (349, 52): "specimens/v4-manifest.json",
    (350, 53): "heads/attestation-v3.json",
    (351, 54): "cure3-wave-c-manifest.json",
    (356, 59): "corrections/CLOSE__LABEL__CORRECTION__01.md",
    (357, 60): "cure3-wave-d-manifest.json",
    (358, 61): "corrections/ATTRIBUTION__INDEX__01.md",
}


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canon(obj, ascii_only=True):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=ascii_only, allow_nan=False).encode()


def unique(items):
    obj = dict(items)
    require(len(items) == len(obj), "duplicate JSON field")
    return obj


def nonfinite(token):
    raise ValueError("invalid JSON number " + token)


def parse(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=nonfinite)


def fetch(url, size=None):
    def get(*args):
        return subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--retry", "2", "--max-time",
                               "180", "-A", "verify", *args, url],
                              capture_output=True, check=True).stdout
    if size is None:
        return get()
    # Use the advertised length. A timeout or a short body is never EOF.
    require(type(size) is int and 0 < size <= 1024 ** 3, "invalid export size")
    try:
        body = get()
        if len(body) == size:
            return body
    except subprocess.CalledProcessError:
        pass
    pieces = []
    step = 32 * 1024 ** 2
    for start in range(0, size, step):
        end = min(size, start + step)
        part = get("-r", f"{start}-{end-1}")
        require(len(part) == end-start, "short or ignored range for " + url)
        pieces.append(part)
    return b"".join(pieces)


def read_inputs(root, online):
    def read(name, size=None):
        if online:
            return fetch(EXPORTS.get(name, SITE + name), size)
        path = root / name
        if name.startswith("data/") and not path.exists():
            path = root / path.name
        return path.read_bytes()

    raw = {"data/manifest.json": read("data/manifest.json")}
    chains = parse(raw["data/manifest.json"])["chains"]
    require([c["name"] for c in chains] == ["Anchor chain", "DCAC"], "chain inventory")
    parts = chains[0]["parts"]
    require(parts and parts == [f"ac-part-{i:02}.json" for i in range(1, len(parts)+1)]
            and chains[1]["parts"] == ["dcac-entries.json"], "part inventory")
    names = ["data/" + f for c in chains for f in c["parts"]]
    names += list(FILES.values()) + ["pq/proof-of-possession-v2.json"]
    names += ["pq/" + k + ".json" for k in V1]
    names += ["pq/" + k + "-v2.json" for k in RAILS[:-1]]
    names += [k for k in EXPORTS if not k.endswith(".ndjson")
              and (online or not k.startswith("live-"))]
    with ThreadPoolExecutor(6) as pool:
        raw.update(zip(names, pool.map(read, names)))
    for n in ("base", "router"):
        m = parse(raw[n + "-manifest.json"])
        raw[n + ".ndjson"] = read(n + ".ndjson", m["export_bytes"])
    if not online:
        for k in ("live-ac.json", "live-dcac.json"):
            if (root / k).exists():
                raw[k] = read(k)
        if (root / "SHA256SUMS").exists():
            expected = "".join(f"{sha(b)}  {name}\n" for name, b in sorted(raw.items()))
            require((root / "SHA256SUMS").read_text() == expected, "capture inventory mismatch")
    return raw


def linear(rows, name, kind):
    require(isinstance(rows, list) and rows, name + " is empty")
    zero = kind == "tron"
    prev = "0" * 64 if zero else "GENESIS"
    for i, e in enumerate(rows, 0 if zero else 1):
        if zero:
            fields = {k: v for k, v in e.items() if k != "hash"}
        else:
            field = "payload" if kind == "anchor" else "content"
            fields = {"seq": e["seq"], "prev": e["prev"], field: e[field]}
        h = sha(canon(fields, kind == "anchor"))
        require(type(e["seq"]) is int and e["seq"] == i and e["prev"] == prev
                and e["hash"] == h, f"{name} sequence, link or hash at {i}")
        prev = h
    return dict(chain=name, entries=len(rows), head=prev, bad=[], verdict="MATCH")


def endpoint(data, m, name):
    base = name == "base"
    size = 0
    require(len(data) == m["export_bytes"] and m["torn_tail_bytes"] == 0,
            name + " export length or torn tail")
    require([p["name"] for p in m["segment_details"]] == m["segments"],
            name + " segment list")
    for p in m["segment_details"]:
        chunk = data[size:size+p["bytes"]]
        require(sha(chunk) == p["sha256"] and len(chunk.splitlines()) == p["entries"]
                and not p["torn_tail_bytes"], name + " segment " + p["name"])
        size += p["bytes"]
    require(size == len(data), name + " incomplete segment coverage")
    rows = [parse(line) for line in data.splitlines()]
    ids, declarations, refs, forks = {}, {}, set(), []
    prev = "GENESIS"
    seen = set()
    expected = {}
    pending = None
    for i, e in enumerate(rows, 1):
        c = e["content"]
        h = sha(e["prev"].encode() + canon(c))
        require(h == e["hash"] and h not in seen, f"{name} hash or duplicate {i}")
        seen.add(h)
        index = i-2 if base and 447 <= i <= 886 else i
        require(type(e["i"]) is int and e["i"] == index, f"{name} index {i}")
        if index != i:
            expected[f"entry {i}: index gap (stored {index})"] = [i]
        if base and i == 447:
            # The preserved alternate pair occupies physical rows 445 and 446.
            prev = rows[443]["hash"]
            forks = rows[444:446]
            expected["entry 447: prev linkage broken"] = [447]
        require(e["prev"] == prev, f"{name} predecessor at {i}")
        prev = h
        pid = c.get("pair_id")
        if pending is not None:
            require(pid == pending and c["index_in_pair"] == 1
                    and c["pair_anchor"] == e["prev"], f"{name} second leg {i}")
            ids[pid].append(i)
            pending = None
        elif pid is not None:
            require(c["index_in_pair"] == 0, f"{name} first leg {i}")
            pending = pid
            ids.setdefault(pid, []).append(i)
            cure = c.get("cure") or {}
            for item in cure.get("accounts_structural_problems", []):
                require(item["check"] not in declarations, "duplicate correction")
                declarations[item["check"]] = item["file_entries"]
            for group in cure.get("branch_pairs", {}).values():
                for ref in group:
                    at = ref["file_entry"]
                    require(1 <= at < i, "branch reference out of range")
                    t = rows[at-1]
                    require((ref["hash"], ref["seq"], ref["pair_id"]) ==
                            (t["hash"], t["i"], t["content"].get("pair_id")),
                            "wrong referenced branch record")
                    refs.add(at)
    require(rows and pending is None and len(rows) == m["entries"] and
            prev == m["terminal_anchor"] and len(ids) == m["pairs"], name + " manifest")
    collisions = {p: hits for p, hits in ids.items() if len(hits) != 2}
    if base:
        require(collisions == {"PAIR-000123": [445, 446, 447, 448]} and
                refs == set(range(444, 453)), "Base branch identity")
        expected["PAIR-000123: 4 members, pair unmatched"] = collisions["PAIR-000123"]
        require(expected == declarations and len(expected) == 442, "Base disclosure inventory")
    else:
        require(not collisions, "router duplicate pair")
    report = dict(chain="8374 endpoint (base)" if base else "8374 router",
                  entries=len(rows), main_line_entries=len(rows)-len(forks),
                  branch_entries=[dict(i=t["i"], hash=t["hash"], pair_id=t["content"]["pair_id"])
                                  for t in forks], pairs_main_line=len(ids), head=prev,
                  accounted_exceptions=len(expected), bad=[], problems=[],
                  verdict="MATCH_WITH_DISCLOSED_FORK" if base else "MATCH")
    return report, [e["hash"] for e in rows]


def segment_history(entries, dcac=False):
    last, groups, seen, forks = {}, {}, set(), {}
    for entry in entries:
        p = entry["payload"]
        if p.get("kind") == "SEGMENT_FORK":
            forks[entry["hash"]] = {k["segment_id"] for k in p["fork"]["segments"]}
        if "segment" not in p:
            require(p.get("kind") != "SEGMENT_CLOSE", "missing segment")
            continue
        if not dcac:
            require(p.get("kind") == "SEGMENT_CLOSE", "unexpected segment")
        s = p["segment"]
        sid, n = s["segment_id"], entry["seq"]
        lo, hi, count = [s[k] for k in ("span_first", "span_last", "span_count")]
        require(isinstance(sid, str) and 0 < len(sid) <= 200 and
                all(type(x) is int for x in (lo, hi, count)) and
                1 <= lo <= hi and count == hi-lo+1, f"invalid span at {n}")
        require(re.fullmatch("[0-9a-f]{64}", p["digest"]) and (sid, p["digest"]) not in seen,
                f"invalid or repeated close {n}")
        seen.add((sid, p["digest"]))
        if s.get("generation_ref") is not None:
            require(sid in forks.get(s["generation_ref"], set()), f"bad fork reference {n}")
        # Four first-generation records reference AC. Their exact historical
        # targets are checked in compare_closes. Never exempt a later close.
        if not (dcac and 30 <= n <= 33):
            require(s["prev_close"] == last.get(sid, "GENESIS_SEGMENT"),
                    f"nonlocal predecessor {sid} at {n}")
        last[sid] = entry["hash"]
        groups.setdefault(sid, []).append(entry)
    return groups


def compare_closes(ac, dc, ledgers, raw):
    ag, dg = segment_history(ac), segment_history(dc, True)
    expected = set(SEGMENTS) | FILINGS
    require(expected <= dg.keys() and dg.keys() <= ag.keys(), "missing or unexpected twin")
    pairs = []
    for sid in sorted(dg):
        chain = ag[sid]
        # Original EVM AC closes were paired with DCAC manifest records.
        if sid in {"rail-" + n for n in RAILS[:-1]}:
            chain = chain[1:]
        require(len(chain) == len(dg[sid]), "unequal close history for " + sid)
        for ae, de in zip(chain, dg[sid]):
            i, j = ae["seq"], de["seq"]
            a, d = ae["payload"], de["payload"]
            x, y = dict(a["segment"]), dict(d["segment"])
            x.pop("prev_close")
            dp = y.pop("prev_close")
            if 30 <= j <= 33:
                require(i == (324, 326, 327, 328)[j-30] and dp == ac[j+286]["hash"]
                        and dp == a["segment"]["prev_close"], f"legacy DCAC pointer {j}")
            if (i, j) == (324, 30):
                require("manifest_sha256" not in x and len(x["purpose"]) == 200
                        and x["purpose"] == y["purpose"][:200]
                        and ac[324]["payload"]["digest"] == y["manifest_sha256"],
                        "Ethereum AC 325 correction")
                x.update(purpose=y["purpose"], manifest_sha256=y["manifest_sha256"])
            else:
                require(a["label"] == d["label"], f"twin label {i}/{j}")
            require(x == y and a["digest"] == d["digest"], f"twin mismatch {i}/{j}")
            mh = x["manifest_sha256"]
            if (i, j) == (333, 37):
                require(mh == "e37f676bPLACEHOLDER", "historical Base placeholder")
                mh = sha(raw["pq/8374.json"])
                require(mh.encode() in raw[FILES[334, 38]], "Base correction binding")
            require(re.fullmatch("[a-f0-9]{64}", mh), f"malformed manifest at {i}")
            if sid in SEGMENTS:
                rail = SEGMENTS[sid]
                name = {"base": "8374", "tron": "4lph4", "solana": "solana"}.get(
                    rail, rail + "-v2")
                require(sha(raw[f"pq/{name}.json"]) == mh, "manifest mismatch " + sid)
                require(rail != "base" or x["span_last"] not in (445, 446),
                        "off-line Base close")
                require(x["span_first"] == 1 and ledgers[rail][x["span_last"]-1]
                        == a["digest"], f"wrong welded position {i}/{j}")
            elif sid in FILINGS:
                require((i, j) in FILES and mh == a["digest"], f"file close {i}/{j}")
            else:
                raise ValueError("unknown segment policy " + sid)
            pairs.append([i, j])
    cross = {}
    for sid, rail in SEGMENTS.items():
        p = ag[sid][-1]["payload"]
        length = p["segment"]["span_last"]
        values = ledgers[rail]
        cross["4lph4" if rail == "tron" else rail] = dict(
            computed_head=values[-1], latest_weld_on_anchor_chain=p["digest"],
            weld_status="AT_HEAD" if len(values) == length else "ANCESTOR",
            closed_entries=length, entries_since_close=len(values)-length)
    require(len(pairs) >= 22, "incomplete historical close inventory")
    return sorted(pairs), cross


def verify_history(ac, dc, ledgers, raw):
    def pin(i, j, h):
        if i:
            require(ac[i-1]["payload"]["digest"] == h, f"pin AC {i}")
        if j:
            require(dc[j-1]["payload"]["digest"] == h, f"pin DCAC {j}")

    for (i, j), f in FILES.items():
        pin(i, j, sha(raw[f]))
    proof2 = sha(raw["pq/proof-of-possession-v2.json"])
    require(proof2.encode() in raw[FILES[357, 60]], "wave D proof digest")
    original = [(293, 2, "base", 1586), (294, 3, "tron", 70),
                (295, 4, "router", 1410), (314, 20, "base", 1634),
                (315, 21, "tron", 73)]
    for i, rail in enumerate(("solana", *RAILS[:-1])):
        # The service genesis is a separate ledger. Check the published
        # correction, never substitute the first welded row as its preimage.
        h = ac[295+i]["payload"]["digest"]
        pin(None, 5+i, h)
        # The correction prints 16-character prefixes only.
        line, = [s for s in raw[FILES[331, 35]].decode().splitlines()
                 if s.startswith(f"| AC {296+i} / DCAC {5+i} |")]
        require(h[:16] in line and ledgers[rail][0][:16] in line and
                ledgers[rail][0] != h, "service correction " + rail)
        original.append((309+i, 15+i, rail, 4))
    for i, j, rail, length in original:
        pin(i, j, ledgers[rail][length-1])
    for k, name in enumerate(V1):
        data = raw[f"pq/{name}.json"]
        h = sha(data)
        p = ac[315+k]["payload"]
        s = p["segment"]
        pin(None, 22+k, h)
        require("sha256:" + h in s["purpose"] and h in p["label"],
                "original PQ commitment " + name)
        rail, length, count = {"8374": ("base", 1638, 684),
                                "4lph4": ("tron", 73, 23)}.get(name, (name, 4, 4))
        m = parse(data)
        require(m["chain"] == name and m["segment_id"] == s["segment_id"] and
                m["segment_head"] == p["digest"] == ledgers[rail][length-1] and
                s["span_first"] == 1 and s["span_count"] == count,
                "historical close " + name)
    for n in RAILS[:-1]:
        m = parse(raw[f"pq/{n}-v2.json"])
        require(m["chain"] == n and m["segment_id"] == "rail-" + n and
                m["segment_head"] == ledgers[n][4], "designation prefix " + n)


def verify(raw, online=False):
    chains = parse(raw["data/manifest.json"])["chains"]
    reports = []
    logs = []
    for c, name in zip(chains, ("ac", "dcac"), strict=True):
        rows = []
        for f in c["parts"]:
            part = parse(raw["data/" + f])
            require(isinstance(part, list) and part, "empty part " + f)
            rows.extend(part)
        rep = linear(rows, c["name"], "anchor")
        require(rep["head"] == c["head"] and type(c["entries"]) is int
                and rep["entries"] == c["entries"], "manifest mismatch " + name)
        if online or "live-" + name + ".json" in raw:
            live = parse(raw["live-" + name + ".json"])
            entries = live["entries"] if isinstance(live, dict) else live
            require(linear(entries, c["name"], "anchor") == rep and
                    entries == rows, "stale published copy of " + name)
            if isinstance(live, dict):
                meta = live["replay"]
                require(meta["entries"] == len(rows) and meta["terminal_anchor"] == rep["head"],
                        "incorrect export envelope " + name)
        reports.append(rep)
        logs.append(rows)
    ac, dc = logs
    ledgers = {}
    for n in ("base", "router"):
        rep, ledgers[n] = endpoint(raw[n+".ndjson"], parse(raw[n+"-manifest.json"]), n)
        reports.append(rep)
    for n in ("tron", *RAILS):
        doc = parse(raw[n+".json"])
        if n == "tron":
            rows = doc["segment"]
            rep = linear(rows, "4lph4 (tron rail)", "tron")
            require(doc["entries"] == len(rows), "Tron count")
            left = [x for x in rows if x["kind"] == "PAIR_A"]
            right = [x for x in rows if x["kind"] == "PAIR_B"]
            require(len(left) == len(right) == doc["pairs"] and
                    all(a["pair_id"] == b["pair_id"] and a["hash"] == b["prev"]
                        for a, b in zip(left, right)), "Tron pairs")
        else:
            rows = doc["entries"]
            rep = linear(rows, "rail " + n, "rail")
            require(rows[0]["content"]["rail"] == n, "wrong rail " + n)
        require(rep["head"] == doc["terminal_anchor"], "terminal anchor " + n)
        ledgers[n] = [x["hash"] for x in rows]
        reports.append(rep)
    pairs, cross = compare_closes(ac, dc, ledgers, raw)
    verify_history(ac, dc, ledgers, raw)
    return dict(verdict="VERIFIED_WITH_DISCLOSED_HISTORY", reports=reports,
                weld_cross_checks=cross, checked_twin_closes=pairs,
                twin_close_mismatches={}, manifest_mismatches=[],
                historical_exceptions=["DCAC 30-33 refer to AC 317-320",
                    "AC 324 truncated, manifest bound separately at 325",
                    "AC 333 and DCAC 37 corrected at 334 and 38",
                    "Base off-line rows 445-446 retained"],
                source_gaps=["Raw service genesis rows DCAC 5-9",
                             "DCAC 10-14 and 29 original objects"],
                scope="Ledger replay and named commitments. Run verify_heads.py for signatures.",
                live_vs_recheck="MATCH" if online else "SKIPPED_FROM_FILES")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--from-files", type=Path, metavar="DIR")
    options.add_argument("--save-files", type=Path, metavar="NEW_DIR")
    args = parser.parse_args()
    try:
        target = args.save_files
        require(not target or not target.exists(), "capture directory already exists")
        online = args.from_files is None
        raw = read_inputs(args.from_files, online)
        result = verify(raw, online)
        if target:
            # Publish a complete capture only after all checks have passed.
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as td:
                stage = Path(td) / "snapshot"
                for name, body in raw.items():
                    path = stage / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(body)
                index = {name: sha(b) for name, b in sorted(raw.items())}
                (stage / "SHA256SUMS").write_text("".join(
                    f"{h}  {name}\n" for name, h in index.items()))
                require(not target.exists(), "destination now exists")
                stage.rename(target)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError,
            subprocess.SubprocessError, RecursionError, OverflowError) as exc:
        print(json.dumps({"verdict": "NOT_VERIFIED", "error": str(exc)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
