#!/usr/bin/env python3
"""deploy_worker.py — the Site repo's Worker deployment mechanism (FU-000018).

Reads workers/deploy/deploy_map.json, and for each named Cloudflare Worker
script either verifies the deployed bytes against the repo source, fetches
the deployed bytes into the repo (the recovery route for scripts whose only
standing copy is on the account), or deploys the repo source to the account
and verifies by readback hash.

Credentials come from the environment, never from the repo:
  CLOUDFLARE_API_TOKEN    a token with Workers Scripts read/edit on the account
  CLOUDFLARE_ACCOUNT_ID   the account id
Without them, `plan` still runs and prints exactly what would happen.

Discharge of a deploy or fetch is the readback: the SHA-256 of the bytes on
the account after the act equals the SHA-256 of the repo file (deploy), or
the fetched file's hash is printed for the manifest (fetch). Anything else
is a non-discharge and is reported as such.

Usage:
  deploy_worker.py plan
  deploy_worker.py verify <script-name|all>
  deploy_worker.py fetch  <script-name>     (account bytes -> repo file)
  deploy_worker.py deploy <script-name>     (repo file -> account, then verify)
"""
import hashlib
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAP_PATH = os.path.join(ROOT, "workers", "deploy", "deploy_map.json")
API = "https://api.cloudflare.com/client/v4"


def load_map():
    with open(MAP_PATH) as f:
        return json.load(f)["scripts"]


def repo_bytes(entry):
    with open(os.path.join(ROOT, entry["file"]), "rb") as f:
        return f.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def cf(method, path, token, account, body=None, ctype=None):
    req = urllib.request.Request(API + path, method=method, data=body)
    req.add_header("Authorization", "Bearer " + token)
    if ctype:
        req.add_header("Content-Type", ctype)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def script_path(account, name):
    return f"/accounts/{account}/workers/scripts/{name}"


def deployed_bytes(entry, token, account):
    raw = cf("GET", script_path(account, entry["name"]), token, account)
    return raw


def plan(scripts):
    for e in scripts:
        try:
            b = repo_bytes(e)
            state = f"repo file {e['file']} {len(b)} bytes sha256 {sha(b)}"
        except FileNotFoundError:
            state = f"repo file {e['file']} ABSENT (fetch target)"
        print(f"{e['name']}: {state}")
    print("plan only — no account call made.")


def verify(entry, token, account):
    try:
        want = repo_bytes(entry)
    except FileNotFoundError:
        print(f"{entry['name']}: repo file absent — nothing to verify against")
        return False
    got = deployed_bytes(entry, token, account)
    ok = sha(got) == sha(want)
    print(f"{entry['name']}: deployed {len(got)} bytes sha256 {sha(got)} "
          f"vs repo {len(want)} bytes — {'EQUAL' if ok else 'DIFFER'}")
    return ok


def fetch(entry, token, account):
    got = deployed_bytes(entry, token, account)
    dest = os.path.join(ROOT, entry["file"])
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(got)
    print(f"{entry['name']}: fetched {len(got)} bytes sha256 {sha(got)} -> {entry['file']}")
    return True


def deploy(entry, token, account):
    body = repo_bytes(entry)
    cf("PUT", script_path(account, entry["name"]), token, account,
       body=body, ctype="application/javascript")
    print(f"{entry['name']}: deployed {len(body)} bytes; verifying by readback")
    return verify(entry, token, account)


def main():
    scripts = load_map()
    by_name = {e["name"]: e for e in scripts}
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if cmd == "plan":
        plan(scripts)
        return
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        print("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID not set — "
              "the account acts wait on that provisioning; plan still runs:")
        plan(scripts)
        sys.exit(2)
    targets = scripts if (len(sys.argv) < 3 or sys.argv[2] == "all") \
        else [by_name[sys.argv[2]]]
    fn = {"verify": verify, "fetch": fetch, "deploy": deploy}[cmd]
    ok = all(fn(e, token, account) for e in targets)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
