#!/usr/bin/env python3
"""Compare the public interlacing records without relying on the page."""

import json
import re
import sys
from urllib.request import urlopen

URLS = (
    "https://ac.stegverse.org/anchor/chain",
    "https://dcac.stegverse.org/dcac/chain",
    "https://dcac.stegverse.org/dcac/replay",
    "https://8374.stegverse.org/chain/manifest.json",
)
NAMES = ("8374", "4LPH4", "8374 router ledger", "Solana",
         "Ethereum", "Polygon", "Arbitrum", "BNB Chain")
PIN = "25005b2975dc53eb23a0ae6d4ddf8c9e2ab3509ac100fd42c6c15afa7e992560"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)


def contains(value, target):
    if isinstance(value, str):
        return value == target
    if isinstance(value, list):
        return any(contains(item, target) for item in value)
    if isinstance(value, dict):
        return any(contains(item, target) for key, item in value.items()
                   if key != "label")
    return False


def retirement_marker(payload):
    return isinstance(payload, dict) and any(
        re.search("retir", key, re.I)
        or (key == "act" and isinstance(value, str) and re.search("retir", value, re.I))
        for key, value in payload.items())


def references(payload, weld):
    def walk(value, key=None):
        if isinstance(value, str):
            return value == weld["digest"] or value == weld["hash"]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return key is not None and re.search("seq", key, re.I) and value == weld["seq"]
        if isinstance(value, list):
            return any(walk(item, key) for item in value)
        if isinstance(value, dict):
            return any(walk(item, k) for k, item in value.items() if k != "label")
        return False
    return bool(walk(payload))


def find_retirement(later_entries, weld, chain):
    # A retirement reference is read against the weld entry on
    # the retiring entry's own chain: the pinned digest is shared
    # by both sides, but a sequence number names an entry of one
    # chain only.
    for entry in later_entries:
        payload = entry.get("payload")
        if retirement_marker(payload) and references(payload, weld):
            return {"chain": chain, "seq": entry["seq"], "hash": entry["hash"]}
    return None


def weld_rows(a, d, rail):
    rows = []
    for i, name in enumerate(NAMES):
        ae = [e for e in a if e.get("seq") == 293 + i]
        de = [e for e in d if e.get("seq") == 2 + i]
        row = {"name": name, "ac": ae[0] if ae else None,
               "dcac": de[0] if de else None, "state": "UNVERIFIED"}
        if (len(ae) != 1 or len(de) != 1
                or not is_hash(ae[0].get("hash")) or not is_hash(de[0].get("hash"))
                or not isinstance(ae[0].get("payload"), dict)
                or not isinstance(de[0].get("payload"), dict)
                or not is_hash(ae[0]["payload"].get("digest"))
                or not is_hash(de[0]["payload"].get("digest"))):
            rows.append(row)
            continue
        ad, dd = ae[0]["payload"]["digest"], de[0]["payload"]["digest"]
        state = "PINNING_MATCH" if ad == dd else "DIGEST_MISMATCH"
        if i == 0 and ad == dd:
            if ad != PIN:
                state = "UNVERIFIED"
            elif rail["terminal_anchor"] == ad:
                state = "PINNING_MATCH_CURRENT"
            elif rail["pairs"] > 658 and rail["entries"] > 1586:
                state = "HISTORICAL_PIN_TIP_ADVANCED"
            else:
                state = "UNVERIFIED"
        welds = [{"digest": ad, "hash": ae[0]["hash"], "seq": ae[0]["seq"]},
                 {"digest": dd, "hash": de[0]["hash"], "seq": de[0]["seq"]}]
        retired = (find_retirement([e for e in a if e.get("seq", -1) > 300], welds[0], "anchor")
                   or find_retirement([e for e in d if e.get("seq", -1) > 9], welds[1], "dcac"))
        row["state"] = state
        if retired:
            row.update(state="RETIRED", base_state=state, retired_by=retired)
        rows.append(row)
    return rows


def check(ac, dcac, replay, rail):
    a, d = ac["entries"], dcac["entries"]
    require(isinstance(a, list) and a and isinstance(d, list) and d,
            "chain entries unavailable")
    require(all(is_hash(e.get("hash")) for e in a + d),
            "invalid entry hash")
    ah, dh = a[-1]["hash"], d[-1]["hash"]
    require(ac["replay"]["verdict"] == "MATCH", "anchor replay is not MATCH")
    require(replay["verdict"] == "MATCH", "DCAC replay is not MATCH")
    for summary, head, count in ((ac["replay"], ah, len(a)), (replay, dh, len(d))):
        require(summary.get("terminal_anchor", head) == head
                and summary.get("entries", count) == count,
                "replay and chain snapshots differ")
    require(is_hash(rail["terminal_anchor"]), "invalid rail terminal")
    require(type(rail["pairs"]) is int and type(rail["entries"]) is int,
            "invalid rail counts")
    rows = weld_rows(a, d, rail)
    results = []
    for row in rows:
        base = row.get("base_state", row["state"])
        require(base in ("PINNING_MATCH", "PINNING_MATCH_CURRENT", "HISTORICAL_PIN_TIP_ADVANCED"),
                f"{row['name']}: weld unverified or digests do not agree")
        ae, de = row["ac"], row["dcac"]
        line = (f"{row['name']}: AC {ae['seq']} {ae['hash']} / "
                f"DCAC {de['seq']} {de['hash']} / {ae['payload']['digest']} AGREE")
        if row["state"] == "RETIRED":
            retired = row["retired_by"]
            line += f" -- RETIRED by {retired['chain']} seq {retired['seq']} ({retired['hash']})"
        results.append(line)
    require(not contains(a, dh) and not contains(d, ah),
            "other chain head found in structural record fields")
    shared = {e["hash"] for e in a} & {e["hash"] for e in d}
    require(not shared, "chains share entry hashes")
    return [
        f"Anchor: {len(a)} entries, {ah}, replay MATCH",
        f"DCAC: {len(d)} entries, {dh}, replay MATCH",
        f"8374: {rail['pairs']} pairs, {rail['entries']} entries, "
        f"terminal {rail['terminal_anchor']}",
        *results,
        f"8374 state: {rows[0]['state']} (historical prefix not independently verified)",
        "Cross-reference: no other head in structural fields; zero shared entry hashes",
        "ALL CHECKS PASS",
    ]


def selftest():
    def digest(number):
        return f"{number:064x}"

    a = [{"seq": i, "hash": digest(1000 + i), "payload": {}} for i in range(304)]
    d = [{"seq": i, "hash": digest(2000 + i), "payload": {}} for i in range(14)]
    for i in range(8):
        pin = PIN if i == 0 else digest(3000 + i)
        a[293 + i]["payload"]["digest"] = pin
        d[2 + i]["payload"]["digest"] = pin
    rail = {"terminal_anchor": digest(4000), "pairs": 659, "entries": 1588}
    a[301]["payload"] = {"weld_digest": PIN}
    a[302]["payload"] = {"act": "RETIRE_WELD", "weld_digest": digest(5000)}
    rows = weld_rows(a, d, rail)
    require(all(row["state"] != "RETIRED" for row in rows),
            "selftest: non-retirements retired a weld")
    print("SELFTEST: marker and reference both required")
    a[303]["payload"] = {"act": "RETIRE_WELD",
                         "weld_digest": a[295]["payload"]["digest"], "retires_seq": 295}
    rows = weld_rows(a, d, rail)
    require([i for i, row in enumerate(rows) if row["state"] == "RETIRED"] == [2]
            and rows[2]["base_state"] == "PINNING_MATCH"
            and rows[2]["retired_by"] == {"chain": "anchor", "seq": 303, "hash": a[303]["hash"]},
            "selftest: retirement attribution or base state incorrect")
    ac = {"entries": a, "replay": {"verdict": "MATCH", "entries": len(a), "terminal_anchor": a[-1]["hash"]}}
    dcac = {"entries": d}
    replay = {"verdict": "MATCH", "entries": len(d), "terminal_anchor": d[-1]["hash"]}
    require("-- RETIRED by anchor seq 303" in "\n".join(check(ac, dcac, replay, rail)),
            "selftest: retirement not reported")
    print("SELFTEST: anchor seq 303 retires only the seq 295 weld")
    print("SELFTEST PASS")


def main():
    try:
        selftest()
        records = []
        for url in URLS:
            with urlopen(url, timeout=30) as response:
                records.append(json.load(response))
        records[2] = records[2].get("replay", records[2])
        print("\n".join(check(*records)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
