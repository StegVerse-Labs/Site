"""Offline verification controls for the standalone checkpoint verifier."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import hashlib

script = Path(__file__).resolve().parent.parent / 'verify_heads.py'
root = Path(sys.argv[1]) if len(sys.argv) > 1 else script.parent
tests = []


def run(case, file=None, edit=None, expect=1):
    with tempfile.TemporaryDirectory() as temp:
        dst = Path(temp) / "evidence"
        shutil.copytree(root, dst)
        if file:
            path = dst / file
            if edit is None:
                path.unlink()
            else:
                path.write_bytes(edit(path.read_bytes()))
        res = subprocess.run([sys.executable, '-I', '-O', str(script), '--from-files', str(dst)],
                             capture_output=True, timeout=10)
        resp = json.loads(res.stdout)
        if not (res.returncode == expect and ((resp["verdict"] == "NOT_VERIFIED") == (expect == 1))):
            raise RuntimeError(case + " " + str(resp))
        tests.append(dict(name=case, expected=expect, observed=res.returncode,
                          result=resp.get("error", resp["verdict"])))


def changed(data):
    entry = json.loads(data)
    entry[0]["payload"]["label"] += " local test"
    return json.dumps(entry).encode()


def swapped(data):
    return data.replace(b'7c7c9733f516', b'7c7c9733f51a')


run("baseline", expect=0)
run("unsigned change to static DCAC payload", "data/dcac-entries.json", changed)
run("unsigned change to static AC payload", "data/ac-part-01.json", changed)
run("missing v3 statement", "heads/attestation-v3.json")
run("missing v2 historical pointer", "heads/attestation-v2.json")
run("missing v1 statement", "heads/attestation.json")
run("substituted v3 successor digest", "heads/attestation-v3.json", swapped)
run("duplicate JSON key in AC manifest", "data/manifest.json",
    lambda v:v.replace(b'{', b'{"chains":[],', 1))
run("altered first proof file", "pq/proof-of-possession.json", swapped)
run("altered supplemental proof file", "pq/proof-of-possession-v2.json", swapped)
run("missing external link to supplemental proof", "cure3-wave-d-manifest.json")
run("missing rail manifest", "pq/8374.json")
run("missing v4 specimen record", "specimens/v4-manifest.json")
print(json.dumps(dict(sha256=hashlib.sha256(script.read_bytes()).hexdigest(), tests=tests),indent=2))
