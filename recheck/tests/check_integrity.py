"""Replay a capture, then run local controls independent of the network."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().parents[1] / "verify_all.py"
spec = importlib.util.spec_from_file_location("check", script)
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
root = Path(sys.argv[1])
cases = []


def refuse(label, fn, *args):
    try:
        fn(*args)
    except (ValueError, IndexError, KeyError):
        cases.append(label)
        return
    raise AssertionError("unexpected acceptance of " + label)


def cli(folder, code):
    run = subprocess.run([sys.executable, "-I", "-B", "-O", str(script),
                          "--from-files", str(folder)], capture_output=True)
    report = json.loads(run.stdout)
    if run.returncode != code or (report["verdict"] == "NOT_VERIFIED") != (code == 1):
        raise AssertionError((run.returncode, report))
    return report


report = cli(root, 0)
with tempfile.TemporaryDirectory() as directory:
    cli(directory, 1)
    cases.append("missing capture")
    damaged = Path(directory)
    for path in root.iterdir():
        if path.name != "SHA256SUMS":
            (damaged / path.name).symlink_to(path.resolve(), target_is_directory=path.is_dir())
    (damaged / "SHA256SUMS").write_text("incomplete")
    cli(directory, 1)
    cases.append("incomplete byte inventory")

raw = v.read_inputs(root, False)
refuse("duplicate key", v.parse, b'{"seq":1,"seq":2}')
refuse("nonfinite value", v.parse, b'{"x":NaN}')
m = v.parse(raw["data/manifest.json"])
a, d = [[entry for part in c["parts"] for entry in v.parse(raw["data/" + part])]
        for c in m["chains"]]
refuse("missing genesis", v.linear, a[1:], "ac", "anchor")
refuse("duplicate row", v.linear, a[:1] + a, "ac", "anchor")
bad = deepcopy(a[:1])
bad[0]["seq"] = 2
bad[0]["hash"] = v.sha(v.canon({k: v0 for k, v0 in bad[0].items() if k != "hash"}))
refuse("rehashed wrong ordinal", v.linear, bad, "ac", "anchor")
bad = deepcopy(m)
bad["chains"][0]["head"] = a[-2]["hash"]
refuse("wrong manifest head", v.verify, {**raw, "data/manifest.json":v.canon(bad)})
live = v.parse(raw["live-ac.json"])
live["entries"][1]["payload"]["label"] += " check"
refuse("changed live AC body", v.verify, {**raw, "live-ac.json": v.canon(live)}, True)
lines = raw["base.ndjson"].splitlines(keepends=True)
manifest = v.parse(raw["base-manifest.json"])
for label, cut in [("branch omitted", lines[:444]+lines[446:]),
                   ("duplicate branch", lines[:446]+lines[444:]),
                   ("first row omitted", lines[1:]), ("unbound order", lines[::-1])]:
    # Retest against a matching transport manifest to isolate structural checks.
    blob = b"".join(cut)
    changed = dict(manifest, entries=len(cut), export_bytes=len(blob),
                   segments=["test"], segment_details=[dict(bytes=len(blob),
                   entries=len(cut), sha256=v.sha(blob), torn_tail_bytes=0, name="test")])
    refuse(label, v.endpoint, blob, changed, "base")
ledgers = {name: [e["hash"] for e in v.parse(raw[name+".json"])["entries"]]
           for name in v.RAILS}
ledgers["base"] = [v.parse(line)["hash"] for line in lines]
ledgers["tron"] = [e["hash"] for e in v.parse(raw["tron.json"])["segment"]]
v.compare_closes(a, d, ledgers, raw)
refuse("missing historical twin", v.compare_closes, a, d[:29], ledgers, raw)
refuse("lost latest close", v.compare_closes, a, d[:54], ledgers, raw)
for key, value in [("prev_close", a[323]["hash"]), ("span_count", 10),
                   ("purpose", "changed"), ("manifest_sha256", "0"*64)]:
    alt = deepcopy(d)
    alt[42]["payload"]["segment"][key] = value
    refuse("historical " + key, v.compare_closes, a, alt, ledgers, raw)
refuse("missing welded head", v.compare_closes, a, d,
       {**ledgers, "ethereum": ledgers["ethereum"][:8]}, raw)
refuse("wrong position", v.compare_closes, a, d,
       {**ledgers, "ethereum": ["0"*64] + ledgers["ethereum"]}, raw)
refuse("altered key file", v.compare_closes, a, d, ledgers,
       {**raw, "pq/ethereum-v2.json": raw["pq/ethereum-v2.json"]+b" "})
print(json.dumps(dict(baseline=report["verdict"], rejected=cases, count=len(cases)), indent=2))
