#!/usr/bin/env python3
"""Leg 11 package self-check — StegVerse-Labs/Site, offload/leg11/.

Verifies, from the repository tree alone:
  1. DISPOSITIONS__B4_B5_B6__01.json names exactly the 25 surfaces of
     issue #1949, each with one disposition and consumer evidence.
  2. Every non-retired surface's package carries its source manifest
     (SURFACE.<name>.json) and every manifested file exists in src/
     with matching size + SHA-256.
  3. The retired surface's package carries no installer.
  4. MANIFEST.json covers every file in the package, byte-exact.
  5. No credential material: no PEM private-key blocks, no secret
     literals, no token shapes, no credential-named files.
Exit 0 = PASS. Stdlib only.
"""
import hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
EXPECTED = {
    "stegverse-seat", "lane-reference-door", "stegverse-ai-loop", "svai-hbclock",
    "mailhub", "stegverse-mail", "receipt-mailer", "kv-assistant", "recon-intake",
    "goal-escrow", "legal-briefs", "doc-escrow", "facilitator-client",
    "gig-board", "github-items-status", "suite-intake", "suites-page",
    "suites-specimen-product", "socials-landing", "mykv-page", "workspace-app",
    "kv-workspace-app", "kv-interface", "ecochat", "system-state-hub",
}
DISPOSITIONS = {"REPO_FORM", "PARTICIPATION_INSTALL", "RETIRED_ON_RECORD"}
PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s*[A-Za-z0-9+/=\s]{40,}-----END [A-Z ]*PRIVATE KEY-----")
SECRET_LITERAL = re.compile(r"(?i)(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*['\"][^'\"]{6,}['\"]")
TOKEN_SHAPE = re.compile(r"sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}")

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    failures = []
    disp_path = os.path.join(ROOT, "DISPOSITIONS__B4_B5_B6__01.json")
    disp = json.load(open(disp_path))
    entries = disp["dispositions"]
    names = [e["surface"] for e in entries]
    if set(names) != EXPECTED or len(names) != len(EXPECTED):
        failures.append(f"surface set mismatch: missing={sorted(EXPECTED - set(names))} extra={sorted(set(names) - EXPECTED)}")
    for e in entries:
        if e["disposition"] not in DISPOSITIONS:
            failures.append(f"{e['surface']}: bad disposition {e['disposition']}")
        if not e.get("consumer"):
            failures.append(f"{e['surface']}: no consumer evidence")
        if not e.get("absence_window_needs"):
            failures.append(f"{e['surface']}: no absence-window statement")
        pkg = os.path.join(ROOT, "surfaces", e["package"].split("/")[-1])
        sfile = os.path.join(pkg, f"SURFACE.{e['surface']}.json")
        if not os.path.isfile(sfile):
            failures.append(f"{e['surface']}: missing {sfile}"); continue
        sdoc = json.load(open(sfile))
        for m in sdoc["package_manifest"]:
            p = os.path.join(pkg, "src", m["path"])
            if not os.path.isfile(p):
                failures.append(f"{e['surface']}: manifested file missing: {m['path']}"); continue
            data = open(p, "rb").read()
            if len(data) != m["size"] or sha(data) != m["sha256"]:
                failures.append(f"{e['surface']}: manifest mismatch: {m['path']}")
        if e["disposition"] == "RETIRED_ON_RECORD" and os.path.exists(os.path.join(pkg, "install.sh")):
            failures.append(f"{e['surface']}: retired surface carries an installer")
        if e["disposition"] != "RETIRED_ON_RECORD" and not os.path.exists(os.path.join(pkg, "install.sh")):
            failures.append(f"{e['surface']}: live disposition without an installer")
    man = json.load(open(os.path.join(ROOT, "MANIFEST.json")))
    listed = {m["path"]: m for m in man["files"]}
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, ROOT)
            if rel == "MANIFEST.json":
                continue
            data = open(p, "rb").read()
            for pat, kind in ((PEM, "pem-block"), (SECRET_LITERAL, "secret-literal"), (TOKEN_SHAPE, "token-shape")):
                if pat.search(data.decode("utf-8", "replace")):
                    failures.append(f"{rel}: credential shape found ({kind})")
            low = f.lower()
            if any(k in low for k in ("token", "secret", "credential")) or low.endswith((".pem", ".key")):
                failures.append(f"{rel}: credential-named file in package")
            m = listed.get(rel)
            if m is None:
                failures.append(f"{rel}: not in MANIFEST.json")
            elif m["size"] != len(data) or m["sha256"] != sha(data):
                failures.append(f"{rel}: MANIFEST mismatch")
    for rel in listed:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            failures.append(f"MANIFEST lists missing file: {rel}")
    if failures:
        print("LEG11_PACKAGE_FAIL")
        for f_ in failures: print(" -", f_)
        return 1
    print(f"LEG11_PACKAGE_PASS surfaces={len(entries)} files={len(listed)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
