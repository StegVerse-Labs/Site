#!/usr/bin/env python3
"""StegVerse.ai namespace directory: the seat addresses of record.

A member is a presentation seated at an address. The directory is the
record; member pages and the onboard automation are projections of it.
Adding a member is a receipted act in the member chain; the Cloudflare
binding is a separate recorded step (status PENDING_BINDING until the
hostname answers)."""
import hashlib
import json
import os
import re
from datetime import datetime, timezone

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")

RELATIONSHIP = ("{p} is a presentation seated in the StegVerse ecosystem "
                "and addressed in the StegVerse namespace. The address "
                "names the presentation; it does not name, and does not "
                "imply affiliation with, any company.")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _path(name):
    return os.path.join(STATE, name)


def load_members():
    if not os.path.exists(_path("members.jsonl")):
        return []
    return [json.loads(l) for l in open(_path("members.jsonl")) if l.strip()]


def find_member(label):
    for m in load_members():
        if m["label"] == label:
            return m
    return None


def _chain_append(member, act="member_added"):
    chain = []
    if os.path.exists(_path("member_chain.jsonl")):
        chain = [json.loads(l) for l in open(_path("member_chain.jsonl"))
                 if l.strip()]
    prev = chain[-1]["hash"] if chain else "GENESIS"
    entry = {"seq": len(chain) + 1, "act": act, "label": member["label"],
             "hostname": member["hostname"], "created_at": _now(),
             "prev": prev}
    entry["hash"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with open(_path("member_chain.jsonl"), "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def add_member(presentation, key, kind, seat_holder="", added_by="onboard",
               relationship=None):
    label = re.sub(r"[^a-z0-9-]", "", presentation.lower().replace(" ", ""))
    if not label:
        raise ValueError("presentation name yields no valid label")
    existing = find_member(label)
    if existing:
        return {"disposition": "NON-ALLOW", "reason": "label already seated",
                "existing": existing}
    member = {"label": label, "hostname": f"{label}.stegverse.ai",
              "presentation": presentation, "key": key, "kind": kind,
              "seat_holder": seat_holder,
              "relationship": relationship
              or RELATIONSHIP.format(p=presentation),
              "status": "PENDING_BINDING", "added_by": added_by,
              "added_at": _now()}
    with open(_path("members.jsonl"), "a") as f:
        f.write(json.dumps(member) + "\n")
    entry = _chain_append(member)
    return {"disposition": "ALLOW", "member": member, "chain": entry}
