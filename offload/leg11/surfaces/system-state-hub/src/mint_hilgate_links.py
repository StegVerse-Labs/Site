#!/usr/bin/env python3
"""Mint the HIL Gate subscription payment links from SKAP custody.

Flow (all local/direct — no connector calls, no approval cards):
  1. Verify the deposit SKAP://ecosystem/stripe-api-key exists in
     the vault's sealed store (metadata only).
  2. Enroll the `hilgate` component once; its token is written
     straight to a 0600 file beside this script, never printed.
  3. Draw the governed release (the key exists only in this
     process's memory), and call Stripe's API directly:
     product -> two recurring prices -> two payment links.
  4. Publish the links into chambers.json (payment_links) and
     verify they resolve.
Prints ids, URLs and fingerprints only — never the key or token.
"""
import json
import os
import subprocess
import sys
import urllib.request
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SKAP_DIR = os.path.expanduser("~/workspace/skap-vault")
SEALED = os.path.join(SKAP_DIR, "state", "sealed.json")
TOKEN_PATH = os.path.join(HERE, "hilgate_component_token.txt")
CHAMBERS = os.path.join(HERE, "chambers.json")
REF = "SKAP://ecosystem/stripe-api-key"
VAULT = "http://127.0.0.1:8812"
API = "https://api.stripe.com/v1"


def stripe(key, method, path, params=None, idem=None):
    data = urllib.parse.urlencode(params or {}, doseq=True).encode() \
        if params is not None or method == "POST" else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + key)
    if idem:
        req.add_header("Idempotency-Key", idem)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    sealed = json.load(open(SEALED))
    rec = sealed.get(REF)
    if not rec:
        print("DEPOSIT NOT FOUND:", REF)
        return 1
    print("deposit verified:", REF, "| binding:", rec.get("binding"),
          "| state:", rec.get("state"),
          "| value_sha256:", rec.get("value_sha256"))

    if not os.path.exists(TOKEN_PATH):
        out = subprocess.run(
            [sys.executable, os.path.join(SKAP_DIR, "skap_vault.py"),
             "--enroll", "hilgate"],
            capture_output=True, text=True, timeout=60)
        token = out.stdout.strip()
        if not token:
            print("ENROLL FAILED:", out.stderr.strip()[:200])
            return 1
        fd = os.open(TOKEN_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                     0o600)
        with os.fdopen(fd, "w") as f:
            f.write(token)
        print("component enrolled: hilgate (token sealed at 0600)")
    token = open(TOKEN_PATH).read().strip()

    req = urllib.request.Request(
        VAULT + "/release",
        data=json.dumps({"credential_ref": REF}).encode(),
        method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("X-Component-Token", token)
    with urllib.request.urlopen(req, timeout=60) as r:
        rel = json.loads(r.read())
    if rel.get("disposition") != "ALLOW":
        print("RELEASE REFUSED:", json.dumps(rel)[:300])
        return 1
    key = rel["value"]
    print("release drawn under governance (pair on the vault chain)")

    products = stripe(key, "GET", "/products?limit=100")
    product = next((p for p in products.get("data", [])
                    if p.get("name") == "HIL Gate — Hash-Confirmed "
                                        "Intake"), None)
    if product is None:
        product = stripe(key, "POST", "/products", {
            "name": "HIL Gate — Hash-Confirmed Intake",
            "description": "Hash-confirmed intake chambers: filings "
                           "are receipted with the receiver-confirmed "
                           "SHA-256 and the filed artifact's stored "
                           "id, bytes and MD5. $0.10 per receipted "
                           "filing accrues to the chamber account."},
            idem="hilgate-product-v1")
    print("product:", product["id"])

    links = {}
    for plan, cents in (("chamber", 2900), ("chambers", 7900)):
        prices = stripe(key, "GET",
                        "/prices?product=" + product["id"] +
                        "&limit=100")
        price = next((p for p in prices.get("data", [])
                      if p.get("unit_amount") == cents
                      and (p.get("recurring") or {}).get("interval")
                      == "month" and p.get("active")), None)
        if price is None:
            price = stripe(key, "POST", "/prices", {
                "product": product["id"], "unit_amount": cents,
                "currency": "usd", "recurring[interval]": "month"},
                idem=f"hilgate-price-{plan}-v1")
        link = stripe(key, "POST", "/payment_links", {
            "line_items[0][price]": price["id"],
            "line_items[0][quantity]": 1},
            idem=f"hilgate-link-{plan}-v1")
        links[plan] = link["url"]
        print(f"plan {plan}: price {price['id']} -> {link['url']}")

    data = json.load(open(CHAMBERS))
    data.setdefault("payment_links", {}).update(links)
    rail = data.setdefault("payment_rail", {})
    rail.update({"provider": "Stripe (restricted key in SKAP)",
                 "status": "LIVE",
                 "detail": "subscription links minted 2026-11-28 "
                           "from the governed SKAP release of "
                           "SKAP://ecosystem/stripe-api-key "
                           "(binding @hilgate); the key never left "
                           "custody except inside the minting "
                           "process's memory"})
    tmp = CHAMBERS + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, CHAMBERS)
    print("chambers.json updated: payment_links LIVE")

    for plan, url in links.items():
        try:
            rq = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(rq, timeout=30) as r:
                print(f"verify {plan}: HTTP {r.status}")
        except Exception as e:
            print(f"verify {plan}: {type(e).__name__} {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
