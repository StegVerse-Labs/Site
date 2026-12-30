#!/usr/bin/env python3
"""StegVerse AI WORKING LOOP — the seat's standing functions, proving grade.

Implements, at proving-instance grade on the coordinator's VM:
  Determination 01  — lanes coordinate work WITH StegVerse AI (work-packet
                      inbox; the seat executes; it claims nothing).
  Amendment 01      — recognition -> assessment -> PROPOSED work ->
                      deliberation (lanes) -> work. The loop emits proposed
                      work only; it never admits its own proposals.
  Amendment 02      — (1) maintained governing frame, hash-verified before
                      any seat call; (2) registry surveillance + unfinished
                      work reporting; (3) diagnostic demos as evaluable
                      objects (evaluators reused from the ecochat service).
  Amendment 03      — cadence keyed to HB cycles, modulated by a health
                      signal; self-learning traits: the operating point is
                      learned state — versioned, receipted, bounded by the
                      invariants (floor: surveillance interval capped, never
                      unbounded; above-threshold changes are PROPOSED, not
                      applied — Review Note 01 point 1).
  Review Note 01    — coverage is a component of health (point 2); proposals
                      cite their evidence (point 5).

Transport honesty: this build runs on interim carriage (local files, the
seat's localhost endpoint). Production transport is healthy physical node
connections (Determination 01); nothing here claims otherwise.
Stdlib only.
"""
import hashlib, importlib.util, json, os, sys, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
FRAME_DIR = os.path.join(BASE, "frame")
RECEIPTS = os.path.join(BASE, "receipts.jsonl")
LEARNED = os.path.join(BASE, "learned_state.json")
LEARNED_LOG = os.path.join(BASE, "learned_log.jsonl")
REGISTER = os.path.join(BASE, "open_work.json")
SEAT = "http://127.0.0.1:8791"
ORG_CENSUS = 10            # Organization Ledgers verified on the record
INTERVAL_MIN, INTERVAL_MAX = 1, 16   # HB cycles; the cap IS the floor rule
PROPOSE_THRESHOLD = 0.5    # relative change above this is PROPOSED, not applied

def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# ------------------------------------------------------------ receipts ---
class Receipts:
    def __init__(self, path):
        self.path = path
        self.prev = "GENESIS"
        self.seq = 0
        if os.path.exists(path):
            for line in open(path):
                if line.strip():
                    r = json.loads(line)
                    self.prev = r["hash"]; self.seq = r["seq"]
    def add(self, kind, detail):
        self.seq += 1
        r = {"seq": self.seq, "at": now(), "kind": kind, "detail": detail,
             "prev": self.prev}
        r["hash"] = hashlib.sha256(
            json.dumps(r, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a") as f:
            f.write(json.dumps(r, sort_keys=True) + "\n")
        self.prev = r["hash"]
        return r

# --------------------------------------------------------------- frame ---
def verify_frame(rec):
    man = json.load(open(os.path.join(FRAME_DIR, "frame_manifest.json")))
    verified = []
    for e in man["files"]:
        if not os.path.exists(e["path"]) or sha256_file(e["path"]) != e["sha256"]:
            rec.add("FRAME_VERIFY", {"result": "FAIL_CLOSED", "file": e["name"]})
            raise SystemExit(f"FAIL_CLOSED: frame hash mismatch: {e['name']}")
        verified.append(e["name"])
    rec.add("FRAME_VERIFY", {"result": "PASS", "files": verified})
    return verified

# ---------------------------------------------------------- surveillance -
def surveillance(rec):
    reg = json.load(open(REGISTER))
    items = reg["items"]
    today = time.strftime("%Y-%m-%d", time.gmtime())
    def age(it):
        y, m, d = map(int, it["opened"].split("-"))
        ty, tm, td = map(int, today.split("-"))
        return (time.mktime((ty, tm, td, 0, 0, 0, 0, 0, 0))
                - time.mktime((y, m, d, 0, 0, 0, 0, 0, 0))) // 86400
    out = [{"id": it["id"], "title": it["title"], "opened": it["opened"],
            "age_days": int(age(it)), "source": it["source"],
            "eligibility": it["eligibility"]} for it in items]
    state = {"backlog": len(out),
             "oldest_age_days": max((o["age_days"] for o in out), default=0),
             "items": out}
    rec.add("SURVEILLANCE", {"backlog": state["backlog"],
                             "oldest_age_days": state["oldest_age_days"]})
    return state

# --------------------------------------------------------------- demos ---
def run_demos(rec):
    spec = importlib.util.spec_from_file_location(
        "ecochat", os.path.expanduser("~/workspace/ecosystem-chat/service/ecochat.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    results = {}
    for did, fn in mod.EVALUATORS.items():
        try:
            r = fn()
            results[did] = r["result"]
        except Exception as e:
            results[did] = f"ERROR: {type(e).__name__}"
        rec.add("DEMO", {"demo": did, "result": results[did]})
    return results

# -------------------------------------------------------------- health ---
def health(demos, surv):
    passed = sum(1 for v in demos.values() if v in ("MATCH", "PASS"))
    demo_frac = passed / max(len(demos), 1)
    # Coverage (Review Note 01 point 2): demos currently reach 1 Org's
    # surfaces of the verified 10-Org census. Unmeasured scope lowers health.
    coverage = 1 / ORG_CENSUS
    backlog_pressure = min(surv["backlog"] / 20.0, 1.0)
    score = round(0.5 * demo_frac + 0.3 * coverage
                  + 0.2 * (1 - backlog_pressure), 4)
    return {"score": score, "demo_pass_fraction": demo_frac,
            "demo_coverage": coverage, "orgs_reached": 1,
            "org_census": ORG_CENSUS, "backlog": surv["backlog"],
            "backlog_pressure": round(backlog_pressure, 4),
            "note": "Uncertainty biases down: unmeasured Orgs count as "
                    "unhealthy scope, never as healthy."}

# ------------------------------------------------- learned state/cadence -
def learned_init():
    if not os.path.exists(LEARNED):
        st = {"version": 1, "cycles_between_checks": 4,
              "consecutive_empty": 0, "updated_at": now(),
              "basis": "initial operating point"}
        json.dump(st, open(LEARNED, "w"), indent=1)
    return json.load(open(LEARNED))

def learned_update(rec, st, surv, hlth):
    """One learning step. Returns (new_state, applied, proposal_or_None)."""
    cur = st["cycles_between_checks"]
    if surv["backlog"] == 0:
        st["consecutive_empty"] += 1
        target = min(cur * 2, INTERVAL_MAX) if st["consecutive_empty"] >= 2 else cur
    else:
        st["consecutive_empty"] = 0
        target = max(INTERVAL_MIN, cur // 2) if hlth["score"] < 0.6 else cur
    proposal = None
    applied = False
    if target != cur:
        change = abs(target - cur) / cur
        entry = {"at": now(), "from": cur, "to": target,
                 "backlog": surv["backlog"], "health": hlth["score"],
                 "version_from": st["version"]}
        if change > PROPOSE_THRESHOLD:
            entry["disposition"] = "PROPOSED — above threshold; deliberation required (Review Note 01 point 1)"
            proposal = entry
        else:
            entry["disposition"] = "APPLIED as receipted transition"
            st["cycles_between_checks"] = target
            st["version"] += 1
            st["updated_at"] = now()
            st["basis"] = f"backlog {surv['backlog']}, health {hlth['score']}"
            applied = True
        prev = "GENESIS"
        if os.path.exists(LEARNED_LOG):
            for line in open(LEARNED_LOG):
                if line.strip():
                    prev = json.loads(line)["hash"]
        entry["prev"] = prev
        entry["hash"] = hashlib.sha256(
            json.dumps(entry, sort_keys=True).encode()).hexdigest()
        with open(LEARNED_LOG, "a") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
    json.dump(st, open(LEARNED, "w"), indent=1)
    rec.add("LEARNED_UPDATE", {"applied": applied, "proposal": proposal,
                               "cycles_between_checks": st["cycles_between_checks"],
                               "version": st["version"]})
    return st, applied, proposal

# ---------------------------------------------------------------- seat ---
def seat_assess(rec, surv, hlth, demos):
    lines = [f"- {o['id']}: {o['title']} (open {o['age_days']}d)"
             for o in surv["items"]]
    prompt = (
        "You are StegVerse AI, the ecosystem's primary AI entity. Assess the "
        "unfinished work below for the Build Lanes: for each item give one "
        "short line — what it unblocks and its deliberation priority "
        "(HIGH/MED/LOW). Ecosystem health score: "
        f"{hlth['score']} (demos: {json.dumps(demos)}, backlog: {surv['backlog']}).\n"
        + "\n".join(lines))
    body = {"model": "stegverse-seat",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 700}
    req = urllib.request.Request(SEAT + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode())
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    rec.add("SEAT_ASSESSMENT", {"tokens_in": usage.get("prompt_tokens", 0),
                                "tokens_out": usage.get("completion_tokens", 0),
                                "reply_sha256": hashlib.sha256(text.encode()).hexdigest()})
    return text, usage

# ------------------------------------------------------------- proposals -
def proposals(surv, assessment_text):
    out = []
    for o in surv["items"]:
        out.append({
            "proposal_id": f"PROP-{o['id']}",
            "state": "PROPOSED — not work; deliberation is the crossing (Amendment 01)",
            "work": o["id"], "title": o["title"],
            "evidence": o["source"],
            "eligibility": o["eligibility"],
            "assessment": "See the seat assessment in this cycle's report."})
    return out

# ---------------------------------------------------------- work packets -
def work_packets(rec):
    inbox = os.path.join(BASE, "inbox")
    done = []
    for name in sorted(os.listdir(inbox)):
        if not name.endswith(".json"):
            continue
        pkt = json.load(open(os.path.join(inbox, name)))
        rec.add("WORK_PACKET_CLAIMED", {"packet": name, "task": pkt.get("task")})
        body = {"model": "stegverse-seat",
                "messages": [{"role": "user", "content": pkt["prompt"]}],
                "max_tokens": pkt.get("max_tokens", 512)}
        req = urllib.request.Request(SEAT + "/v1/chat/completions",
                                     data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"},
                                     method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode())
        text = data["choices"][0]["message"]["content"]
        close = {"packet": name, "task": pkt.get("task"),
                 "status": "COMPLETE", "reply": text,
                 "usage": data.get("usage", {}), "closed_at": now()}
        json.dump(close, open(os.path.join(BASE, "outbox", name), "w"), indent=1)
        os.remove(os.path.join(inbox, name))
        rec.add("WORK_PACKET_CLOSED", {"packet": name,
                                       "tokens_out": data.get("usage", {}).get("completion_tokens", 0)})
        done.append(name)
    return done

# --------------------------------------------------------------- cycle ---
def run_cycle():
    rec = Receipts(RECEIPTS)
    cyc = {"cycle": rec.seq + 1, "started_at": now()}
    verify_frame(rec)
    surv = surveillance(rec)
    demos = run_demos(rec)
    hlth = health(demos, surv)
    rec.add("HEALTH", hlth)
    st = learned_init()
    st, applied, proposal = learned_update(rec, st, surv, hlth)
    text, usage = seat_assess(rec, surv, hlth, demos)
    props = proposals(surv, text)
    done = work_packets(rec)
    cyc.update({"finished_at": now(), "surveillance": surv, "demos": demos,
                "health": hlth, "learned_state": st,
                "learned_applied": applied, "learned_proposal": proposal,
                "seat_assessment": text, "seat_usage": usage,
                "proposed_work": props, "work_packets_closed": done})
    cpath = os.path.join(BASE, "cycles", f"cycle-{cyc['cycle']:04d}.json")
    json.dump(cyc, open(cpath, "w"), indent=1)
    rec.add("CYCLE_CLOSE", {"cycle": cyc["cycle"], "file": cpath,
                            "proposals": len(props), "packets": len(done)})
    print(json.dumps({"cycle": cyc["cycle"], "health": hlth["score"],
                      "backlog": surv["backlog"], "demos": demos,
                      "proposals": len(props), "packets_closed": len(done),
                      "cycles_between_checks": st["cycles_between_checks"],
                      "file": cpath}, indent=1))
    return cyc

if __name__ == "__main__":
    if "--serve" in sys.argv:
        # HB-cycle service mode: one tick per cycle interval; a tick runs a
        # surveillance cycle when the learned cadence falls due, and drains
        # the work-packet inbox every tick.
        st = learned_init()
        tick = 0
        while True:
            tick += 1
            rec = Receipts(RECEIPTS)
            rec.add("HB_TICK", {"tick": tick})
            verify_frame(rec)
            done = work_packets(rec)
            if tick % st["cycles_between_checks"] == 0:
                run_cycle()
                st = learned_init()
            time.sleep(300)
    else:
        run_cycle()
