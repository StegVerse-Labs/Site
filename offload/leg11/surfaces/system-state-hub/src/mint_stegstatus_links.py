#!/usr/bin/env python3
"""Mint the StegStatus subscription payment links from SKAP custody.

Same governed path as the HIL Gate minting: the hilgate component
draws SKAP://ecosystem/stripe-api-key under its enrolled token and
Stripe's API is called directly — no connector calls, no cards.
Prices landed 2026-11-28 by Rigel's deference to the eight-lane
review's suggestions (convergent band): Hosted $29/mo, Suite
$99/mo; proof export $0.01 per export rides the 8374 rail (not a
Stripe link). Idempotent. Prints ids and URLs only.
"""
import json
import os
import sys
import urllib.request
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN_PATH = os.path.join(HERE, "hilgate_component_token.txt")
PLANS_PATH = os.path.join(HERE, "stegstatus", "plans.json")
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
    print("release drawn under governance")

    products = stripe(key, "GET", "/products?limit=100")
    product = next((p for p in products.get("data", [])
                    if p.get("name") == "StegStatus"), None)
    if product is None:
        product = stripe(key, "POST", "/products", {
            "name": "StegStatus",
            "description": "A status page that cannot lie about its "
                           "own freshness: a projection of your "
                           "surfaces with per-row provenance, "
                           "staleness shown instead of hidden, and "
                           "a hash-linked receipt chain under the "
                           "page so its history replays. Self-issued "
                           "chain: proof the page never rewrote its "
                           "own history, not independent attestation; "
                           "no uptime guarantee."},
            idem="stegstatus-product-v1")
    print("product:", product["id"])

    links = {}
    for plan, cents in (("hosted", 2900), ("suite", 9900)):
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
                idem=f"stegstatus-price-{plan}-v1")
        link = stripe(key, "POST", "/payment_links", {
            "line_items[0][price]": price["id"],
            "line_items[0][quantity]": 1},
            idem=f"stegstatus-link-{plan}-v1")
        links[plan] = link["url"]
        print(f"plan {plan}: price {price['id']} -> {link['url']}")

    plans = {"product": "StegStatus",
             "priced": "2026-11-28, by the owner's deference to the "
                       "eight-lane review's convergent suggestions",
             "hosted": {"monthly_usd": 29, "payment_link":
                        links["hosted"],
                        "form": "the framework-alone generator, "
                                "hosted on a StegVerse subdomain"},
             "suite": {"monthly_usd": 99, "payment_link":
                       links["suite"],
                       "form": "custom domain, carried in a Suite "
                               "built for the customer (manifest, "
                               "self-check, conformance proof "
                               "in-suite)"},
             "proof_export": {"usd": 0.01,
                              "rail": "8374 x402, per export",
                              "status": "price landed; the metered "
                                        "charge wires with the first "
                                        "customer deployment (the "
                                        "reference instance's export "
                                        "is open)"}}
    with open(PLANS_PATH, "w") as f:
        json.dump(plans, f, indent=1)
    print("plans.json written")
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
