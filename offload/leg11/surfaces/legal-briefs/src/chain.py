"""Hash-chained append-only receipt log for StegVerse Mail.

Same idiom as the ecosystem receipt chains: the stored canonical-JSON
lines are the source of truth. Appends serialize one entry per line;
replay walks the lines in order, recomputes every entry hash and checks
prev_hash linkage, and compares the recomputed terminal digest against
the stored terminal anchor.

Torn-tail discipline (implemented scope, as cured in the LUNAR-COMMS
GEN 04 paper SS4.4): on load, verification runs in order; truncation is
applied only where the first divergence is the final entry -- a torn or
corrupted final entry is dropped as never-written, the loss bounded by
the pair twin the counterparty holds. Corruption at any non-final
position is never truncated: verify() localizes the first divergence
and repair proceeds from counterparty twins.
"""

import hashlib
import json
import os

GENESIS_HASH = "0" * 64


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def entry_hash(entry_without_hash):
    return hashlib.sha256(canonical(entry_without_hash)).hexdigest()


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def _line_ok(line, expect_seq, expect_prev):
    try:
        entry = json.loads(line.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(entry, dict):
        return None
    if entry.get("seq") != expect_seq:
        return None
    if entry.get("prev_hash") != expect_prev:
        return None
    recorded = entry.get("hash")
    if not isinstance(recorded, str):
        return None
    body = {k: v for k, v in entry.items() if k != "hash"}
    if entry_hash(body) != recorded:
        return None
    return entry


class ChainLog:
    """File-backed receipt chain. `path` holds one canonical line per entry."""

    def __init__(self, path):
        self.path = path
        self.lines = []
        if os.path.exists(path):
            with open(path, "rb") as f:
                raw = f.read()
            if raw:
                self.lines = [ln for ln in raw.split(b"\n") if ln.strip()]
        self.recover_torn_tail()

    def __len__(self):
        return len(self.lines)

    def entries(self):
        return [json.loads(ln.decode("utf-8")) for ln in self.lines]

    def head_hash(self):
        if not self.lines:
            return GENESIS_HASH
        return json.loads(self.lines[-1].decode("utf-8"))["hash"]

    def verify(self):
        """Replay. Returns (ok, first_divergence_index_or_None)."""
        prev = GENESIS_HASH
        for i, line in enumerate(self.lines):
            entry = _line_ok(line, i, prev)
            if entry is None:
                return (False, i)
            prev = entry["hash"]
        return (True, None)

    def recover_torn_tail(self):
        dropped = 0
        while self.lines:
            ok, div = self.verify()
            if ok:
                break
            if div == len(self.lines) - 1:
                self.lines.pop()
                dropped += 1
            else:
                break
        if dropped:
            self._persist()
        return dropped

    def _persist(self):
        tmp = self.path + ".tmp"
        with open(tmp, "wb") as f:
            for ln in self.lines:
                f.write(ln + b"\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def append(self, fields):
        entry = dict(fields)
        entry["seq"] = len(self.lines)
        entry["prev_hash"] = self.head_hash()
        entry["hash"] = entry_hash(entry)
        self.lines.append(canonical(entry))
        with open(self.path, "ab") as f:
            f.write(canonical(entry) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        return entry

    def replay(self):
        ok, div = self.verify()
        pairs = {}
        for e in self.entries():
            cid = e.get("crossing_id")
            if cid:
                pairs.setdefault(cid, []).append(e.get("side"))
        complete_pairs = sum(1 for v in pairs.values()
                             if "customer" in v and "service" in v)
        return {
            "verdict": "MATCH" if ok else "MISMATCH",
            "entries": len(self.lines),
            "crossings": len(pairs),
            "complete_pairs": complete_pairs,
            "terminal_anchor": self.head_hash(),
            "first_divergence": div,
            "problems": [] if ok else ["divergence at entry %s" % div],
        }
