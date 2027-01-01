"""Gig Board — claimable gig work as receipted acts on a board chain.

The board is a derivation, not a database: gigs are acts (post, claim,
discharge, return) appended as receipt pairs to the board's own chain,
and the board's standing is folded from the chain at query time. No
counters, no polling, no wall-clock state.

Grammar (the queue's own, at gig scale):
- A gig is posted OPEN, with its eligibility and its discharge form
  named in the posting itself.
- A claim is a checkout: only an OPEN gig can be claimed, and only by
  one claimant.
- A discharge settles the gig only against the claim's checkout
  (cycle settlement: a discharge without that claimant's checkout
  settles nothing).
- A return re-opens the gig: it discharges the holder, never the work
  (RETURN-TO-LANES-001).
- Refusals are receipted too, at the board side, with the reason.
"""
import hashlib
import json
import os
import time

CHAIN_FILE = "gig_chain.jsonl"


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(_canon(body).encode("utf-8")).hexdigest()


AMENDABLE = ("title", "detail", "eligibility", "discharge_form",
             "compensation")


class GigBoard:
    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self.path = os.path.join(root, CHAIN_FILE)
        if not os.path.exists(self.path):
            open(self.path, "w").close()
        self.entries = []
        self._load()

    def _load(self):
        self.entries = []
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.entries.append(json.loads(line))

    def replay(self):
        prev = None
        for i, e in enumerate(self.entries):
            if e.get("seq") != i:
                return {"verdict": "DRIFT", "at_seq": i, "reason": "seq_gap"}
            if e.get("prev_hash") != prev:
                return {"verdict": "DRIFT", "at_seq": i, "reason": "prev_hash_mismatch"}
            if _hash(e) != e.get("hash"):
                return {"verdict": "DRIFT", "at_seq": i, "reason": "hash_mismatch"}
            prev = e["hash"]
        return {"verdict": "MATCH", "entries": len(self.entries),
                "anchor": prev}

    def _append(self, act_id, kind, side, refs):
        e = {
            "seq": len(self.entries),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "act_id": act_id,
            "kind": kind,
            "side": side,
            "refs": refs,
            "prev_hash": self.entries[-1]["hash"] if self.entries else None,
        }
        e["hash"] = _hash(e)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(_canon(e) + "\n")
        self.entries.append(e)
        return e

    def _pair(self, act_id, kind, refs):
        self._append(act_id, kind, "poster", refs)
        return self._append(act_id, kind, "board", refs)

    def _refuse(self, act_id, gig_id, reason, actor=None):
        self._append(act_id, "gig_refused", "board",
                     {"gig_id": gig_id, "reason": reason, "actor": actor})
        return {"refused": reason, "gig_id": gig_id}

    # ---- derivation -------------------------------------------------
    def gigs(self):
        out = {}
        for e in self.entries:
            if e["side"] != "board":
                continue
            k, r = e["kind"], e["refs"]
            if k == "gig_posted":
                out[r["gig_id"]] = {
                    "gig_id": r["gig_id"], "title": r["title"],
                    "detail": r["detail"], "eligibility": r["eligibility"],
                    "discharge_form": r["discharge_form"],
                    "compensation": r["compensation"],
                    "poster": r["poster"], "status": "OPEN",
                    "claimant": None, "posted_seq": e["seq"],
                    "evidence": None, "gated_on": r.get("gated_on"),
                }
            elif k == "gig_claimed" and r["gig_id"] in out:
                out[r["gig_id"]]["status"] = "CLAIMED"
                out[r["gig_id"]]["claimant"] = r["claimant"]
            elif k == "gig_discharged" and r["gig_id"] in out:
                out[r["gig_id"]]["status"] = "DISCHARGED"
                out[r["gig_id"]]["evidence"] = r.get("evidence")
            elif k == "gig_returned" and r["gig_id"] in out:
                out[r["gig_id"]]["status"] = "OPEN"
                out[r["gig_id"]]["claimant"] = None
            elif k == "gig_amended" and r["gig_id"] in out:
                for f in AMENDABLE:
                    if r.get(f) is not None:
                        out[r["gig_id"]][f] = r[f]
                out[r["gig_id"]]["amended_seq"] = e["seq"]
        # Release gating: an unclaimed gig whose gate gig is not yet
        # DISCHARGED stands GATED. The gate is a derivation like every
        # other standing here; discharging the gate gig is the only
        # transition that releases it.
        for g in out.values():
            if g.get("gated_on") and g["status"] == "OPEN":
                pred = out.get(g["gated_on"])
                if pred is None or pred["status"] != "DISCHARGED":
                    g["status"] = "GATED"
        return out

    def state(self, gig_id):
        return self.gigs().get(gig_id)

    # ---- acts --------------------------------------------------------
    def post(self, act_id, gig_id, poster, title, detail, eligibility,
             discharge_form, compensation, gated_on=None):
        if gig_id in self.gigs():
            return self._refuse(act_id, gig_id, "gig_exists", actor=poster)
        refs = {"gig_id": gig_id, "poster": poster, "title": title,
                "detail": detail, "eligibility": eligibility,
                "discharge_form": discharge_form,
                "compensation": compensation, "gated_on": gated_on}
        self._pair(act_id, "gig_posted", refs)
        return {"posted": gig_id, "status": "OPEN"}

    def amend(self, act_id, gig_id, actor, **fields):
        """A poster amends a live gig's terms as a receipted transition;
        the standing terms are the latest amendment, derived at query
        time. A settled gig's terms are history and do not move."""
        g = self.gigs().get(gig_id)
        if g is None:
            return self._refuse(act_id, gig_id, "unknown_gig", actor=actor)
        if actor != g["poster"]:
            return self._refuse(act_id, gig_id, "not_the_poster",
                                actor=actor)
        if g["status"] == "DISCHARGED":
            return self._refuse(act_id, gig_id, "already_settled",
                                actor=actor)
        refs = {"gig_id": gig_id, "poster": actor}
        for f in AMENDABLE:
            if fields.get(f) is not None:
                refs[f] = fields[f]
        self._pair(act_id, "gig_amended", refs)
        return {"amended": gig_id}

    def claim(self, act_id, gig_id, claimant):
        g = self.state(gig_id)
        if g is None:
            return self._refuse(act_id, gig_id, "unknown_gig", actor=claimant)
        if g["status"] == "GATED":
            return self._refuse(act_id, gig_id, "gated", actor=claimant)
        if g["status"] != "OPEN":
            return self._refuse(act_id, gig_id, "not_open", actor=claimant)
        self._pair(act_id, "gig_claimed",
                   {"gig_id": gig_id, "claimant": claimant})
        return {"claimed": gig_id, "claimant": claimant}

    def discharge(self, act_id, gig_id, claimant, evidence):
        g = self.state(gig_id)
        if g is None:
            return self._refuse(act_id, gig_id, "unknown_gig", actor=claimant)
        if g["status"] != "CLAIMED":
            return self._refuse(act_id, gig_id, "not_claimed", actor=claimant)
        if g["claimant"] != claimant:
            return self._refuse(act_id, gig_id, "not_the_claimant",
                                actor=claimant)
        self._pair(act_id, "gig_discharged",
                   {"gig_id": gig_id, "claimant": claimant,
                    "evidence": evidence})
        return {"discharged": gig_id}

    def give_back(self, act_id, gig_id, claimant, reason):
        g = self.state(gig_id)
        if g is None:
            return self._refuse(act_id, gig_id, "unknown_gig", actor=claimant)
        if g["status"] != "CLAIMED" or g["claimant"] != claimant:
            return self._refuse(act_id, gig_id, "not_the_claimant",
                                actor=claimant)
        self._pair(act_id, "gig_returned",
                   {"gig_id": gig_id, "claimant": claimant,
                    "reason": reason})
        return {"returned": gig_id, "status": "OPEN"}
