#!/usr/bin/env python3
"""Media -> receipt packet conversion: a KV-level capability.

PLACEMENT: the packet forms AT PROJECTION -- when media crosses a
boundary (served at a call site, deposited into escrow custody, posted),
the crossing act itself mints the packet from the canonical bytes in
the KV and anchors it in the chain. Inside the KV the media is simply
held; nothing is pre-converted. packetize() materializes the packet
for crossings that take custody of the bytes (a deposit); project()
returns the packet form for crossings that serve by reference.

Any KV carrying this module can convert images and videos into receipt
packets: the media files become members of a packet whose manifest
binds each member by SHA-256, and the packet is anchored in a receipt
chain (hash-linked, replayable). The packet proves what the media WAS
at conversion time; verification replays members + chain.

    python3 media_packet.py packetize photo.png clip.mp4 \
        --packets state/packets --chain state/media_chain.jsonl
    python3 media_packet.py verify state/packets/PKT-000001
"""
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

KINDS = {".png": "image", ".jpg": "image", ".jpeg": "image",
         ".gif": "image", ".webp": "image", ".mp4": "video",
         ".webm": "video", ".mov": "video"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def kind_of(name):
    return KINDS.get(os.path.splitext(name)[1].lower(), "file")


def packetize(paths, packets_dir, chain_path):
    os.makedirs(packets_dir, exist_ok=True)
    existing = [d for d in os.listdir(packets_dir) if d.startswith("PKT-")]
    packet_id = f"PKT-{len(existing) + 1:06d}"
    pdir = os.path.join(packets_dir, packet_id)
    os.makedirs(pdir)
    members = []
    for src in paths:
        name = os.path.basename(src)
        data = open(src, "rb").read()
        with open(os.path.join(pdir, name), "wb") as f:
            f.write(data)
        members.append({"name": name, "sha256": _sha(data),
                        "size": len(data), "kind": kind_of(name)})
    manifest = {"packet_id": packet_id, "created_at": _now(),
                "members": members}
    manifest["packet_hash"] = _sha(json.dumps(
        {"packet_id": packet_id, "members": members},
        sort_keys=True).encode())
    with open(os.path.join(pdir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    chain = []
    if os.path.exists(chain_path):
        chain = [json.loads(l) for l in open(chain_path) if l.strip()]
    prev = chain[-1]["hash"] if chain else "GENESIS"
    entry = {"seq": len(chain) + 1, "act": "media_packet",
             "packet_id": packet_id, "packet_hash": manifest["packet_hash"],
             "created_at": manifest["created_at"], "prev": prev}
    entry["hash"] = _sha(json.dumps(entry, sort_keys=True).encode())
    with open(chain_path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return manifest


def project(path, chain_path):
    """The projection form of one media file: the manifest computed
    from the canonical bytes at the act of projection, anchored in the
    chain as a projection crossing. No bytes are copied -- the packet
    is the manifest + the chain entry; the surface serves the canonical
    bytes under it."""
    name = os.path.basename(path)
    data = open(path, "rb").read()
    member = {"name": name, "sha256": _sha(data), "size": len(data),
              "kind": kind_of(name)}
    packet_hash = _sha(json.dumps({"members": [member]},
                                  sort_keys=True).encode())
    chain = []
    if os.path.exists(chain_path):
        chain = [json.loads(l) for l in open(chain_path) if l.strip()]
    prev = chain[-1]["hash"] if chain else "GENESIS"
    entry = {"seq": len(chain) + 1, "act": "projection",
             "packet_hash": packet_hash, "member": name,
             "member_sha256": member["sha256"], "created_at": _now(),
             "prev": prev}
    entry["hash"] = _sha(json.dumps(entry, sort_keys=True).encode())
    with open(chain_path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return {"member": member, "packet_hash": packet_hash,
            "chain_entry": entry}


def verify(packet_dir, chain_path=None):
    """Replay a packet: every member's bytes against the manifest, the
    manifest's packet hash, and (when given) the chain entry."""
    try:
        manifest = json.load(open(os.path.join(packet_dir, "manifest.json")))
    except OSError:
        return {"packet_id": os.path.basename(packet_dir),
                "verdict": "MISMATCH", "problems": ["manifest missing"]}
    problems = []
    for m in manifest["members"]:
        p = os.path.join(packet_dir, m["name"])
        if not os.path.exists(p):
            problems.append(f"member missing: {m['name']}")
        elif _sha(open(p, "rb").read()) != m["sha256"]:
            problems.append(f"member hash mismatch: {m['name']}")
    expect = _sha(json.dumps({"packet_id": manifest["packet_id"],
                              "members": manifest["members"]},
                             sort_keys=True).encode())
    if expect != manifest["packet_hash"]:
        problems.append("packet hash mismatch")
    if chain_path and os.path.exists(chain_path):
        entries = [json.loads(l) for l in open(chain_path) if l.strip()]
        mine = [e for e in entries
                if e.get("packet_id") == manifest["packet_id"]]
        if not mine:
            problems.append("packet not in chain")
        elif mine[-1].get("packet_hash") != manifest["packet_hash"]:
            problems.append("chain packet hash mismatch")
        prev = "GENESIS"
        for e in entries:
            if e.get("prev") != prev:
                problems.append(f"chain link broken at seq {e.get('seq')}")
                break
            prev = e["hash"]
    return {"packet_id": manifest["packet_id"],
            "verdict": "MATCH" if not problems else "MISMATCH",
            "problems": problems}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "packetize":
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        opts = dict(zip([a[2:] for a in sys.argv[2:] if a.startswith("--")],
                        [sys.argv[i + 1] for i, a in enumerate(sys.argv[2:], 2)
                         if a.startswith("--")]))
        print(json.dumps(packetize(args, opts.get("packets", "packets"),
                                   opts.get("chain", "media_chain.jsonl")),
                         indent=1))
    elif cmd == "verify":
        chain = None
        if "--chain" in sys.argv:
            chain = sys.argv[sys.argv.index("--chain") + 1]
        print(json.dumps(verify(sys.argv[2], chain), indent=1))
