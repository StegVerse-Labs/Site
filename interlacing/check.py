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
    results = []
    for i, name in enumerate(NAMES):
        ae = [e for e in a if e.get("seq") == 293 + i]
        de = [e for e in d if e.get("seq") == 2 + i]
        require(len(ae) == len(de) == 1, f"{name}: weld entry missing or duplicated")
        digest = ae[0]["payload"]["digest"]
        require(is_hash(digest) and digest == de[0]["payload"]["digest"],
                f"{name}: weld digests do not agree")
        results.append(f"{name}: AC {293 + i} {ae[0]['hash']} / "
                       f"DCAC {2 + i} {de[0]['hash']} / {digest} AGREE")
    first = next(e for e in a if e["seq"] == 293)["payload"]["digest"]
    require(first == PIN, "8374 historical pin does not match the weld tuple")
    if rail["terminal_anchor"] == first:
        state = "PINNING_MATCH_CURRENT"
    else:
        require(rail["pairs"] > 658 and rail["entries"] > 1586,
                "8374 tip differs without increased counts")
        state = "HISTORICAL_PIN_TIP_ADVANCED"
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
        f"8374 state: {state} (historical prefix not independently verified)",
        "Cross-reference: no other head in structural fields; zero shared entry hashes",
        "ALL CHECKS PASS",
    ]


def main():
    try:
        records = []
        for url in URLS:
            with urlopen(url, timeout=30) as response:
                records.append(json.load(response))
        print("\n".join(check(*records)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
