#!/usr/bin/env python3
"""Provision a HIL Gate chamber.

Usage: chamber_admin.py create <slug> <name> <plan>
  plan: chamber ($29/mo, 1 chamber) | chambers ($79/mo, up to 5)

A chamber is its own intake record home: a Drive folder holding
the chamber's artifacts and its own index file. Provisioning is an
operator act (it follows a subscription); the hub reads
chambers.json fresh on every request, so a new chamber is live the
moment this script registers it — no restart.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CHAMBERS_PATH = os.path.join(HERE, "chambers.json")
CLI = "/opt/hatch/bin/hatch_gws_cli"


def cli(*args, timeout=240):
    p = subprocess.run([CLI] + list(args), capture_output=True,
                       text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"drive CLI failed: {p.stderr.strip()[:300]}")
    out = p.stdout.strip()
    d = json.loads(out[out.find("{"):])
    d.pop("retrieved_at", None)
    return d


def main():
    if len(sys.argv) != 5 or sys.argv[1] != "create":
        print(__doc__)
        return 2
    _, _, slug, name, plan = sys.argv
    if plan not in ("chamber", "chambers"):
        print(f"plan must be chamber|chambers, got {plan}")
        return 2
    try:
        with open(CHAMBERS_PATH) as f:
            data = json.load(f)
    except Exception:
        sys.path.insert(0, HERE)
        from serve import _default_chambers
        data = _default_chambers()
    if slug in data.get("chambers", {}):
        print(f"chamber {slug} already exists")
        return 1
    folder = cli("drive", "files", "create", "--json",
                 json.dumps({"name": f"HILGATE__CHAMBER__{slug}",
                             "mimeType":
                             "application/vnd.google-apps.folder"}))
    folder_id = folder["id"]
    tmp = os.path.join(HERE, f".chamber-index-{slug}.json")
    with open(tmp, "w") as f:
        json.dump({"items": [],
                   "chamber": slug,
                   "created_at": datetime.now(timezone.utc).strftime(
                       "%Y-%m-%dT%H:%M:%SZ")}, f, indent=1)
    try:
        index = cli("drive", "files", "create", "--json",
                    json.dumps({"name": "CHAMBER__INDEX__CURRENT.json",
                                "parents": [folder_id]}),
                    "--upload", tmp)
    finally:
        os.remove(tmp)
    record = {
        "slug": slug,
        "name": name,
        "plan": plan,
        "folder_id": folder_id,
        "index_id": index["id"],
        "id_prefix": slug.upper() + "-ITEM-",
        "artifact_prefix": slug.upper().replace("-", "__") + "__ITEM",
        "state": "ACTIVE",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "filings": 0,
        "fees_accrued_micro": 0,
        "payment_link": None}
    data["chambers"][slug] = record
    tmp2 = CHAMBERS_PATH + ".tmp"
    with open(tmp2, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp2, CHAMBERS_PATH)
    print(json.dumps(record, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
