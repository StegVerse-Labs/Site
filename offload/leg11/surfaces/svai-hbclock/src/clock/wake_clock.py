#!/usr/bin/env python3
"""SB002-B1 — StegVerse AI wake clock + watermark (interim monitor pattern).

One clock tick: assemble the entry packet (fetch the universal entry
documents from the Ecosystem KV and SHA-256/MD5-verify each, per
SB002__WAKE__SPEC__01 §3), verify the seat binding (health + alias),
read the projection head (the watermark), note any brought-work intake,
and append one wake event record to the wake log. A tick with no brought
work closes as NO_WORK — a close without a checkout books as MOTION, and
the event record says so. Full work execution is a harness cycle
(harness/wake_cycle.py); the clock convenes and records.

Installed as systemd timer svai-wake.timer (hourly — the spec's interim
starting operating point, labeled as such; cadence is to be learned from
receipted history per Determination 01 Amendment 03). Unit files are
kept beside this script as the reinstall source (VM replacement wipes
/etc/systemd/system; reinstall = copy units + daemon-reload + enable).

Stdlib only.
"""
import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GWS = "/opt/hatch/bin/hatch_gws_cli"
PROJECTION = "1QJKdyXGOR9YHLsEbmubg1PkXD2VEUhjA"
SEAT_URL = "http://127.0.0.1:8791"
LOG = ROOT / "clock" / "wake_log.jsonl"
INTAKE = ROOT / "intake"

ENTRY_DOCS = [
    ("universal_prompt", "1TuV0eRpX15RKgpIR8r6ZFva5AHKaOid9",
     "d0bc5d1cf06223cfeaf12281ce2abd3ce05181dcdf0413678f8bec54f82417df", None),
    ("lane_registry", "1V31LTTDEEHDW7DXjDsezjckmgYte9xBv",
     "483da59ef8d119d03e26a7e184aa16aefce6fd146e75800a8126108d36667ad8", "eb353f03b4db70d6a87858d91ba21283"),
    ("lane_session_prompt", "1LcCFGOsKW9mRnwlS1LlWBTeSYoXM6QWN",
     "9c73ce154af398f5b2d45327884a8b000bf487fcc1da2a8a3e04c65781e3dd70", None),
    ("lane_session_prompt_amendment", "1WR3S-pIfdq6ot779L8E1vfcvL_yTKeiH",
     "e99aef17724ad650660f00d47a6f6d28d3535885b3231087951176a1298d16aa", None),
    ("self_build", "1L2VEl_jc1GfCqyDNQlCYezEdf_3KC4nR", None, "ee36ed60881dc2f766893b28177fd922"),
    ("determination_01", "1Q5Znkdg-d5w-cxiLyxbO1CWRRV822v-r", None, "6129f13389f0aa93810236f58b4cf5fc"),
]


def stream_hash(path):
    hs, hm, size = hashlib.sha256(), hashlib.md5(), 0
    with open(path, "rb") as f:
        while True:
            buf = f.read(1 << 20)
            if not buf:
                break
            size += len(buf)
            hs.update(buf)
            hm.update(buf)
    return {"size": size, "sha256": hs.hexdigest(), "md5": hm.hexdigest()}


def main():
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    packet = ROOT / "clock" / "packets" / ts.replace(":", "")
    packet.mkdir(parents=True, exist_ok=True)
    event = {"ts": ts, "kind": "wake_clock_tick", "entry": {}, "intake": []}
    ok = True
    for key, fid, sha, md5 in ENTRY_DOCS:
        dest = packet / (key + ".md")
        p = subprocess.run([GWS, "drive", "files", "get", "--params",
                            json.dumps({"fileId": fid, "alt": "media"}), "-o", str(dest)],
                           capture_output=True, text=True, timeout=300)
        if not dest.exists():
            event["entry"][key] = {"verified": False, "error": "download failed"}
            ok = False
            continue
        h = stream_hash(dest)
        v = (sha is None or h["sha256"] == sha) and (md5 is None or h["md5"] == md5)
        event["entry"][key] = {"size": h["size"], "sha256": h["sha256"], "verified": v}
        ok = ok and v
    event["watermark"] = {"registry_sha256": event["entry"].get("lane_registry", {}).get("sha256")}
    try:
        with urllib.request.urlopen(SEAT_URL + "/health", timeout=15) as r:
            event["seat_health"] = json.loads(r.read())
    except Exception as e:
        event["seat_health"] = {"error": str(e)[:120]}
        ok = False
    p = subprocess.run([GWS, "drive", "files", "list", "--params", json.dumps(
        {"q": f"parents in '{PROJECTION}'",
         "fields": "files(id,name,size,md5Checksum)"})], capture_output=True, text=True, timeout=300)
    try:
        i = p.stdout.find("{")
        obj, _ = json.JSONDecoder().raw_decode(p.stdout[i:])
        files = obj.get("files") or obj.get("response", {}).get("files") or []
        event["projection_head"] = [{"name": f.get("name"), "id": f.get("id")} for f in files]
    except Exception:
        event["projection_head"] = {"error": "listing parse failed"}
    if INTAKE.exists():
        event["intake"] = sorted(x.name for x in INTAKE.iterdir() if x.is_file())
    event["disposition"] = ("BROUGHT_WORK_PRESENT — harness cycle required"
                            if event["intake"] else
                            "NO_WORK — close without checkout; books as MOTION, stated as such")
    event["entry_verified"] = ok
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, sort_keys=True) + "\n")
    print(json.dumps({"tick": ts, "entry_verified": ok,
                      "disposition": event["disposition"]}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
