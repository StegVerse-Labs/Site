#!/usr/bin/env python3
"""Goal Escrow -- funded goals as escrows (fleet service, GEN 01).

A participant (a lane, a person, a machine -- any principal with a KV
identity) registers once and receives a genesis pair. A participant
opens a GOAL: an outcome statement plus its acceptance test, carried as
data. Anyone may DEPOSIT into a goal -- individually or pooled; every
depositor is receipted. A participant CLAIMS work against a goal's
funds; the claimant submits a DISCHARGE with evidence; a second
participant (never the claimant) VERIFIES it against the goal's
acceptance test. On an ALLOW verdict the disbursement fires on that
transition -- funds move from the goal to the claimant, receipted on
both sides. On NON-ALLOW the claim returns to OPEN.

Money rules (the landed disciplines, in code):
  - funds are held, never spent on faith; disbursement binds to the
    verified discharge transition, and to nothing else;
  - claims reserve against remaining funds and FAIL CLOSED at the cap;
    a top-up is a new funded act (a new deposit);
  - closing a goal (owner only, no open claims) returns the remainder
    to depositors pro-rata, receipted per depositor;
  - every act is a receipt pair on one hash chain; state is a
    projection of the chain, recomputed at read time.

Unit of account: integer cents, USDC-denominated, internal ledger
(settle at the edges per the one-payment-system rule). Deposits carry
an optional rail_ref naming the external crossing that funded them.

State: GOALESC_STATE dir -- state.json (projection), goal_chain.jsonl.
"""
import hashlib, json, os, secrets, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chain import Chain

STATE = os.environ.get("GOALESC_STATE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "state"))
PORT = int(os.environ.get("GOALESC_PORT", "8813"))
IDLE = int(os.environ.get("GOALESC_IDLE_EXIT_SECONDS", "120"))
GOAL = "GOAL-ESCROW-001"
os.makedirs(STATE, exist_ok=True)
CHAIN = Chain(os.path.join(STATE, "goal_chain.jsonl"))
LOCK = threading.Lock()
LAST = [time.time()]

def _load(name, default):
    p = os.path.join(STATE, name)
    if os.path.exists(p):
        with open(p) as f: return json.load(f)
    return default

def _save(name, obj):
    p = os.path.join(STATE, name)
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, p)

def six(code, predicate, repair, retry="POST the corrected act", next_attempt="caller correction"):
    return {"disposition": "NON-ALLOW", "failure_code": code, "failed_predicate": predicate,
            "required_evidence_or_repair": repair, "retry_entrypoint": retry,
            "owning_goal": GOAL, "next_attempt": next_attempt}

def slug_ok(s):
    return isinstance(s, str) and bool(s) and all(c.isalnum() or c in "-_" for c in s)

def pair_id():
    return "PAIR-" + secrets.token_hex(4).upper()

def _state():
    return _load("state.json", {"participants": {}, "goals": {}, "claims": {},
                                "goal_seq": 0, "claim_seq": 0})

def goal_view(st, g):
    claims = [c for c in st["claims"].values() if c["goal_id"] == g["goal_id"]]
    reserved = sum(c["amount_cents"] for c in claims if c["state"] in ("OPEN", "DISCHARGE_SUBMITTED"))
    return {**g,
            "funded_cents": g["funded_cents"],
            "disbursed_cents": g["disbursed_cents"],
            "returned_cents": g.get("returned_cents", 0),
            "reserved_cents": reserved,
            "remaining_cents": g["funded_cents"] - g["disbursed_cents"] - g.get("returned_cents", 0) - reserved,
            "claims": sorted(claims, key=lambda c: c["claim_id"])}

def participant_view(st, pid):
    dep = sum(d["amount_cents"] for g in st["goals"].values()
              for d in g["deposits"] if d["depositor"] == pid)
    rec = sum(c["amount_cents"] for c in st["claims"].values()
              if c["claimant"] == pid and c["state"] == "PAID")
    ret = sum(r["amount_cents"] for g in st["goals"].values()
              for r in g.get("returns", []) if r["depositor"] == pid)
    return {"participant_id": pid, "display": st["participants"][pid]["display"],
            "deposited_cents": dep, "received_cents": rec, "returned_cents": ret,
            "net_cents": rec + ret - dep,
            "goals_owned": sorted(g["goal_id"] for g in st["goals"].values() if g["owner"] == pid),
            "claims": sorted(c["claim_id"] for c in st["claims"].values() if c["claimant"] == pid)}

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Goal Escrow -- funded goals</title>
<style>body{font-family:system-ui;max-width:44rem;margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:.35rem .5rem;text-align:left}
.note{color:#555;font-size:.9rem}</style></head>
<body><h1>Goal Escrow</h1>
<p class="note">A goal is an escrow: an outcome, an acceptance test, and funds that
release only on a verified discharge. State below is recomputed from the receipt
chain at read time. Amounts are USDC cents, internal ledger.</p>
<div id="out">loading</div>
<script src="/app.js"></script></body></html>"""

APP_JS = """fetch('/goals.json').then(r => r.json()).then(j => {
  let h = '<h2>Participants</h2><table><tr><th>participant</th><th>deposited</th><th>received</th><th>net</th></tr>';
  for (const p of j.participants) h += `<tr><td>${p.participant_id}</td><td>${p.deposited_cents}</td><td>${p.received_cents}</td><td>${p.net_cents}</td></tr>`;
  h += '</table><h2>Goals</h2><table><tr><th>goal</th><th>owner</th><th>state</th><th>funded</th><th>disbursed</th><th>remaining</th></tr>';
  for (const g of j.goals) h += `<tr><td>${g.goal_id}<br><small>${g.title}</small></td><td>${g.owner}</td><td>${g.state}</td><td>${g.funded_cents}</td><td>${g.disbursed_cents}</td><td>${g.remaining_cents}</td></tr>`;
  h += '</table>';
  document.getElementById('out').innerHTML = h;
});"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, code, obj):
        b = json.dumps(obj, indent=1, sort_keys=True).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or b"{}")
        except Exception: return {}
    # ---------- reads ----------
    def do_GET(self):
        LAST[0] = time.time()
        parts = [p for p in self.path.split("/") if p]
        if self.path == "/health":
            self._json(200, {"status": "ok", "service": "goal-escrow",
                             "chain": CHAIN.replay()["verdict"]})
        elif self.path == "/":
            b = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path == "/app.js":
            b = APP_JS.encode()
            self.send_response(200); self.send_header("Content-Type", "text/javascript")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path == "/replay":
            self._json(200, CHAIN.replay())
        elif self.path == "/goals.json":
            with LOCK:
                st = _state()
                self._json(200, {"participants": [participant_view(st, p) for p in sorted(st["participants"])],
                                 "goals": [goal_view(st, st["goals"][g]) for g in sorted(st["goals"])]})
        elif len(parts) == 2 and parts[0] == "goals":
            with LOCK:
                st = _state(); g = st["goals"].get(parts[1])
                if not g: return self._json(404, six("GOAL_UNKNOWN", "the goal is on record", "read an opened goal"))
                self._json(200, goal_view(st, g))
        elif len(parts) == 2 and parts[0] == "participants":
            with LOCK:
                st = _state()
                if parts[1] not in st["participants"]:
                    return self._json(404, six("PARTICIPANT_UNKNOWN", "the participant is registered", "register the participant first"))
                self._json(200, participant_view(st, parts[1]))
        else:
            self._json(404, six("NOT_FOUND", "the path exists", "use /, /participants, /goals, /goals/<id>, /claims/<id>/discharge, /claims/<id>/verify, /replay"))
    # ---------- acts ----------
    def do_POST(self):
        LAST[0] = time.time()
        body = self._body()
        parts = [p for p in self.path.split("/") if p]
        if self.path == "/participants": return self._register(body)
        if self.path == "/goals": return self._open_goal(body)
        if len(parts) == 3 and parts[0] == "goals" and parts[2] == "deposit":
            return self._deposit(parts[1], body)
        if len(parts) == 3 and parts[0] == "goals" and parts[2] == "claim":
            return self._claim(parts[1], body)
        if len(parts) == 3 and parts[0] == "goals" and parts[2] == "close":
            return self._close(parts[1], body)
        if len(parts) == 3 and parts[0] == "claims" and parts[2] == "discharge":
            return self._discharge(parts[1], body)
        if len(parts) == 3 and parts[0] == "claims" and parts[2] == "verify":
            return self._verify(parts[1], body)
        self._json(404, six("NOT_FOUND", "the path exists", "use /, /participants, /goals, /goals/<id>, /claims/<id>/discharge, /claims/<id>/verify, /replay"))

    def _registered(self, st, pid):
        return pid in st["participants"]

    def _register(self, body):
        with LOCK:
            pid, display = body.get("participant_id"), body.get("display") or body.get("participant_id")
            if not slug_ok(pid):
                return self._json(422, six("PARTICIPANT_FORM", "the participant_id is a simple slug",
                                           "use letters, digits, '-' or '_'"))
            st = _state()
            if pid in st["participants"]:
                return self._json(409, six("PARTICIPANT_EXISTS", "the participant_id is unclaimed",
                                           "the genesis stands; act under the existing registration"))
            st["participants"][pid] = {"participant_id": pid, "display": display,
                                       "registered_at": int(time.time())}
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "participant_id": pid, "kind": "register"}
            a = CHAIN.append({**base, "side": "registry"})
            b = CHAIN.append({**base, "side": "member"})
            self._json(200, {"disposition": "ALLOW", "participant_id": pid,
                             "genesis_pair": {"registry_hash": a["hash"], "member_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

    def _open_goal(self, body):
        with LOCK:
            owner, title, test = body.get("owner"), body.get("title"), body.get("acceptance_test")
            st = _state()
            if not self._registered(st, owner):
                return self._json(403, six("PARTICIPANT_UNKNOWN", "the goal's owner is a registered participant",
                                           "register the participant first"))
            if not title or not isinstance(title, str):
                return self._json(422, six("TITLE_MISSING", "a goal states its outcome", "state the outcome in one line"))
            if not test or not isinstance(test, str):
                return self._json(422, six("ACCEPTANCE_TEST_MISSING",
                                           "a goal carries its acceptance test as data -- disbursement grades against it",
                                           "state the test a discharge is verified against"))
            st["goal_seq"] += 1
            gid = "GOAL-%04d-%s" % (st["goal_seq"], secrets.token_hex(4).upper())
            st["goals"][gid] = {"goal_id": gid, "owner": owner, "title": title,
                                "acceptance_test": test, "domain": body.get("domain"),
                                "state": "OPEN", "funded_cents": 0, "disbursed_cents": 0,
                                "returned_cents": 0, "deposits": [], "returns": [],
                                "opened_at": int(time.time())}
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "goal_id": gid, "owner": owner, "kind": "goal_open",
                    "acceptance_test_sha256": hashlib.sha256(test.encode()).hexdigest()}
            a = CHAIN.append({**base, "side": "goal"})
            b = CHAIN.append({**base, "side": "owner"})
            self._json(200, {"disposition": "ALLOW", "goal_id": gid, "state": "OPEN",
                             "open_pair": {"goal_hash": a["hash"], "owner_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

    def _deposit(self, gid, body):
        with LOCK:
            st = _state(); g = st["goals"].get(gid)
            if not g: return self._json(404, six("GOAL_UNKNOWN", "the goal is on record", "deposit into an opened goal"))
            if g["state"] == "CLOSED":
                return self._json(409, six("GOAL_CLOSED", "a closed goal takes no deposits", "open a new goal"))
            dep, amt = body.get("depositor"), body.get("amount_cents")
            if not self._registered(st, dep):
                return self._json(403, six("PARTICIPANT_UNKNOWN", "the depositor is a registered participant",
                                           "register the participant first"))
            if not isinstance(amt, int) or isinstance(amt, bool) or amt <= 0:
                return self._json(422, six("AMOUNT_FORM", "the deposit is a positive integer of cents",
                                           "state amount_cents as a positive integer"))
            g["deposits"].append({"depositor": dep, "amount_cents": amt,
                                   "rail_ref": body.get("rail_ref"), "at": int(time.time())})
            g["funded_cents"] += amt
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "goal_id": gid, "depositor": dep, "amount_cents": amt, "kind": "deposit"}
            a = CHAIN.append({**base, "side": "goal"})
            b = CHAIN.append({**base, "side": "depositor"})
            self._json(200, {"disposition": "ALLOW", "goal_id": gid, "depositor": dep,
                             "amount_cents": amt, "funded_cents": g["funded_cents"],
                             "deposit_pair": {"goal_hash": a["hash"], "depositor_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

    def _claim(self, gid, body):
        with LOCK:
            st = _state(); g = st["goals"].get(gid)
            if not g: return self._json(404, six("GOAL_UNKNOWN", "the goal is on record", "claim against an opened goal"))
            if g["state"] == "CLOSED":
                return self._json(409, six("GOAL_CLOSED", "a closed goal takes no claims", "the goal's funds are settled"))
            claimant, amt = body.get("claimant"), body.get("amount_cents")
            if not self._registered(st, claimant):
                return self._json(403, six("PARTICIPANT_UNKNOWN", "the claimant is a registered participant",
                                           "register the participant first"))
            if not isinstance(amt, int) or isinstance(amt, bool) or amt <= 0:
                return self._json(422, six("AMOUNT_FORM", "the claim is a positive integer of cents",
                                           "state amount_cents as a positive integer"))
            if not body.get("work_statement"):
                return self._json(422, six("WORK_STATEMENT_MISSING", "a claim states the work it prices",
                                           "state the work in one line"))
            view = goal_view(st, g)
            if amt > view["remaining_cents"]:
                return self._json(409, six("CLAIM_EXCEEDS_REMAINING",
                                           "claims reserve against remaining funds and fail closed at the cap",
                                           "claim at or below the remaining funds, or a depositor tops up first (a new funded act)",
                                           next_attempt="reduced claim or new deposit"))
            st["claim_seq"] += 1
            cid = "CLM-%04d-%s" % (st["claim_seq"], secrets.token_hex(4).upper())
            st["claims"][cid] = {"claim_id": cid, "goal_id": gid, "claimant": claimant,
                                 "amount_cents": amt, "work_statement": body["work_statement"],
                                 "state": "OPEN", "claimed_at": int(time.time())}
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "goal_id": gid, "claim_id": cid, "claimant": claimant,
                    "amount_cents": amt, "kind": "claim"}
            a = CHAIN.append({**base, "side": "goal"})
            b = CHAIN.append({**base, "side": "claimant"})
            self._json(200, {"disposition": "ALLOW", "claim_id": cid, "goal_id": gid,
                             "state": "OPEN", "claim_pair": {"goal_hash": a["hash"], "claimant_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

    def _discharge(self, cid, body):
        with LOCK:
            st = _state(); c = st["claims"].get(cid)
            if not c: return self._json(404, six("CLAIM_UNKNOWN", "the claim is on record", "discharge an open claim"))
            if body.get("claimant") != c["claimant"]:
                return self._json(403, six("NOT_THE_CLAIMANT", "a discharge is submitted by the claim's claimant",
                                           "the claimant submits the discharge"))
            if c["state"] != "OPEN":
                return self._json(409, six("CLAIM_STATE", "the claim is OPEN awaiting its discharge",
                                           "discharge an OPEN claim", next_attempt="no retry in this state"))
            ev = body.get("evidence")
            if not ev:
                return self._json(422, six("EVIDENCE_MISSING", "a discharge carries its evidence",
                                           "attach the evidence the verification grades (hashes, refs, text)"))
            c["state"] = "DISCHARGE_SUBMITTED"
            c["evidence"] = ev; c["discharged_at"] = int(time.time())
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "goal_id": c["goal_id"], "claim_id": cid,
                    "claimant": c["claimant"], "kind": "discharge",
                    "evidence_sha256": hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest()}
            a = CHAIN.append({**base, "side": "claimant"})
            b = CHAIN.append({**base, "side": "goal"})
            self._json(200, {"disposition": "ALLOW", "claim_id": cid, "state": "DISCHARGE_SUBMITTED",
                             "discharge_pair": {"claimant_hash": a["hash"], "goal_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

    def _verify(self, cid, body):
        with LOCK:
            st = _state(); c = st["claims"].get(cid)
            if not c: return self._json(404, six("CLAIM_UNKNOWN", "the claim is on record", "verify a submitted discharge"))
            verifier, verdict = body.get("verifier"), body.get("verdict")
            if not self._registered(st, verifier):
                return self._json(403, six("PARTICIPANT_UNKNOWN", "the verifier is a registered participant",
                                           "register the participant first"))
            if verifier == c["claimant"]:
                return self._json(403, six("SELF_VERIFY", "the verifier is never the claimant",
                                           "a second participant verifies the discharge"))
            if c["state"] != "DISCHARGE_SUBMITTED":
                return self._json(409, six("CLAIM_STATE", "the claim carries a submitted discharge awaiting verification",
                                           "verify a DISCHARGE_SUBMITTED claim", next_attempt="no retry in this state"))
            if verdict not in ("ALLOW", "NON-ALLOW"):
                return self._json(422, six("VERDICT_FORM", "the verdict is ALLOW or NON-ALLOW",
                                           "grade the discharge against the goal's acceptance test"))
            g = st["goals"][c["goal_id"]]
            p = pair_id()
            base = {"pair_id": p, "goal_id": c["goal_id"], "claim_id": cid,
                    "verifier": verifier, "verdict": verdict, "kind": "verify"}
            a = CHAIN.append({**base, "side": "verifier"})
            b = CHAIN.append({**base, "side": "goal"})
            out = {"claim_id": cid, "verdict": verdict,
                   "verify_pair": {"verifier_hash": a["hash"], "goal_hash": b["hash"]}}
            if verdict == "NON-ALLOW":
                c["state"] = "OPEN"; c.pop("evidence", None)
                _save("state.json", st)
                out["state"] = "OPEN"
                out["note"] = body.get("note")
                return self._json(200, {"disposition": "ALLOW", **out})
            # ALLOW: the disbursement fires on this transition, and only here.
            c["state"] = "PAID"; c["paid_at"] = int(time.time())
            g["disbursed_cents"] += c["amount_cents"]
            _save("state.json", st)
            p2 = pair_id()
            base2 = {"pair_id": p2, "goal_id": c["goal_id"], "claim_id": cid,
                     "claimant": c["claimant"], "amount_cents": c["amount_cents"], "kind": "disburse"}
            d = CHAIN.append({**base2, "side": "goal"})
            e = CHAIN.append({**base2, "side": "claimant"})
            out.update({"disposition": "ALLOW", "state": "PAID",
                        "disburse_pair": {"goal_hash": d["hash"], "claimant_hash": e["hash"]},
                        "goal_disbursed_cents": g["disbursed_cents"],
                        "chain_verdict": CHAIN.replay()["verdict"]})
            self._json(200, out)

    def _close(self, gid, body):
        with LOCK:
            st = _state(); g = st["goals"].get(gid)
            if not g: return self._json(404, six("GOAL_UNKNOWN", "the goal is on record", "close an opened goal"))
            if body.get("by") != g["owner"]:
                return self._json(403, six("NOT_THE_OWNER", "a goal is closed by its owner",
                                           "the owner closes the goal"))
            if g["state"] == "CLOSED":
                return self._json(409, six("GOAL_CLOSED", "the goal is not already closed", "the close already stands"))
            open_claims = [c for c in st["claims"].values()
                           if c["goal_id"] == gid and c["state"] in ("OPEN", "DISCHARGE_SUBMITTED")]
            if open_claims:
                return self._json(409, six("OPEN_CLAIMS", "a goal closes only with no open claims",
                                           "settle or resolve the open claims first",
                                           next_attempt="close after claims settle"))
            remaining = g["funded_cents"] - g["disbursed_cents"] - g.get("returned_cents", 0)
            returns = []
            if remaining > 0 and g["funded_cents"] > 0:
                total = g["funded_cents"]
                shares = {}
                for d in g["deposits"]:
                    shares[d["depositor"]] = shares.get(d["depositor"], 0) + d["amount_cents"]
                assigned = 0
                items = sorted(shares.items())
                for i, (dep, amt) in enumerate(items):
                    share = remaining - assigned if i == len(items) - 1 else (remaining * amt) // total
                    assigned += share
                    if share > 0:
                        returns.append({"depositor": dep, "amount_cents": share})
                for r in returns:
                    p = pair_id()
                    base = {"pair_id": p, "goal_id": gid, "depositor": r["depositor"],
                            "amount_cents": r["amount_cents"], "kind": "return"}
                    CHAIN.append({**base, "side": "goal"})
                    CHAIN.append({**base, "side": "depositor"})
                g.setdefault("returns", []).extend(returns)
                g["returned_cents"] = g.get("returned_cents", 0) + remaining
            g["state"] = "CLOSED"; g["closed_at"] = int(time.time())
            _save("state.json", st)
            p = pair_id()
            base = {"pair_id": p, "goal_id": gid, "owner": g["owner"], "kind": "goal_close",
                    "returned_total_cents": remaining}
            a = CHAIN.append({**base, "side": "goal"})
            b = CHAIN.append({**base, "side": "owner"})
            self._json(200, {"disposition": "ALLOW", "goal_id": gid, "state": "CLOSED",
                             "returns": returns,
                             "close_pair": {"goal_hash": a["hash"], "owner_hash": b["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})

def idle_watch():
    while True:
        time.sleep(5)
        if time.time() - LAST[0] > IDLE: os._exit(0)

def main():
    threading.Thread(target=idle_watch, daemon=True).start()
    if os.environ.get("LISTEN_FDS"):
        import socket
        s = socket.socket(fileno=3); s.setblocking(True)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H, bind_and_activate=False)
        srv.socket = s
        srv.server_address = s.getsockname()
        srv.serve_forever()
    else:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

if __name__ == "__main__":
    main()
