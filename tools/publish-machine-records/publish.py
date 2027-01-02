#!/usr/bin/env python3
"""publish.py — the Site repo's machine-records publication task (FU-000033).

Fetches the two 8374 machine-readable records from their live faces and
places them, byte-for-byte, in this repository's published tree at
data/machine-records/, with a manifest naming each record's source, fetch
time, size, and SHA-256. Re-runnable: a run refreshes both records and the
manifest generation. Discharge of a run is the manifest itself — anyone can
recompute the placed bytes' hashes against it, and re-fetch the sources to
compare generations.

The records are living: the router catalog regenerates from current router
state, so its hash differs across generations when the state moves. The
manifest records the generation that stands placed, never a claim that the
live face still equals it.

Usage: publish.py [--root <repo-checkout>]  (default: the checkout this
file lives in, three directories up)
"""
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

RECORDS = [
    {"name": "offer", "document": "OFFER__MACHINE__READABLE__01",
     "source": "https://8374.stegverse.org/offer", "file": "offer.json"},
    {"name": "router-catalog", "document": "ROUTER__CATALOG__01",
     "source": "https://8374.stegverse.org/router/catalog",
     "file": "router-catalog.json"},
]


def fetch(url):
    # curl first where present (some egress proxies short-read urllib
    # bodies); urllib with whole-fetch retries as the fallback. A partial
    # body is never placed — the manifest hashes what stands.
    import shutil
    import subprocess
    if shutil.which("curl"):
        r = subprocess.run(["curl", "-fsSL", "-m", "60", url],
                           capture_output=True, timeout=90)
        if r.returncode == 0 and r.stdout:
            return r.stdout
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "stegverse-site-publish/1",
                              "Connection": "close"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # IncompleteRead and friends
            last = e
    raise last


def main():
    root = sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv \
        else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    outdir = os.path.join(root, "data", "machine-records")
    os.makedirs(outdir, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    entries = []
    for rec in RECORDS:
        body = fetch(rec["source"])
        with open(os.path.join(outdir, rec["file"]), "wb") as f:
            f.write(body)
        doc = json.loads(body)
        entries.append({
            "name": rec["name"], "document": rec["document"],
            "source": rec["source"], "file": rec["file"],
            "size": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "source_generated_at": doc.get("generated_at") or doc.get("issued"),
            "fetched_at": now})
        print(rec["name"], len(body), hashlib.sha256(body).hexdigest())
    manifest = {"document": "RECORDS__MANIFEST__01",
                "tree": "data/machine-records/",
                "placed_by": "tools/publish-machine-records/publish.py",
                "records": entries}
    with open(os.path.join(outdir, "RECORDS__MANIFEST__01.json"), "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
    print("manifest written:", os.path.join(outdir, "RECORDS__MANIFEST__01.json"))


if __name__ == "__main__":
    main()
