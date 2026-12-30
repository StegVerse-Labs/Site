#!/usr/bin/env python3
"""SB002-B1 AMENDED — StegVerse AI wake clock on the ecosystem HeartBeat.

Supersedes the hourly systemd-timer form (SB002__WAKE__BUILD__RECORD__01)
per the principal's landed design, 2026-11-22 02:33 CST: the proper clock
is the ecosystem HeartBeat; activations are counted in HeartBeats; the
number of beats between activations is a CALCULATED PERIOD derived from
current workload vs compute budget.

HEARTBEAT SOURCE OF RECORD (principal's correction, 2026-11-22 02:36
CST — born from internal components, present tense): the StegVerse AI
working loop (systemd stegverse-ai-loop.service, loop.py --serve,
running on this host) emits an HB_TICK receipt every 300 s into its
hash-chained receipts log (~/workspace/stegverse-ai-loop/receipts.jsonl).
The loop's own governing text denominates its cadence in HB cycles
(Amendment 03: "cadence keyed to HB cycles"; INTERVAL_MIN/MAX are HB
cycles; service mode: "one tick per cycle interval"). That emission —
2,340 HB_TICKs on record at amendment time, spacing measured 300 s —
IS the ecosystem HB for this clock: an existing internal component's
emitted pulse, bound as the source of record, not as a proxy for
anything future. Beat identity uses the receipts chain seq of the
HB_TICK record (monotonic across loop restarts; the loop's tick
counter resets on restart, the chain does not). Context, not the
binding: the Site record also carries an HB32 protocol reference
(100 Hz oscillator anchor) — a different instrument; this clock's
beats are the working loop's HB cycles, per the correction.

AUTHORITY GUARDRAIL (binding): HeartBeat is observation only
(authority_effect NONE). The beat count schedules activations; it admits
nothing, gates nothing, and appears in no admissibility path. Entry
binding and the record remain the wake's only authority.

AVAILABLE RESOLUTION (principal's extension, 2026-11-22 02:34 CST): the
computed period IS a measure of the ecosystem's available resolution —
the finest interval at which the ecosystem can notice-and-act, given
current workload vs compute budget. The per-beat series in
clock/hb_log.jsonl (inputs + period per beat) is that measure's raw
record, and clock/available_resolution.json is its first-class readout,
updated every beat for any lane to read. The clock publishes the
ecosystem's available resolution as a byproduct of scheduling.

PERIOD FUNCTION (formula version svai-hb-period/2), computed every beat
from current measures:
  inputs: W = brought-work depth (files waiting in the wake intake —
          the same intake the B1 tick reads; missing-disposition
          pressure is not exposed to the clock's cheap local reads, so
          workload = brought-work depth alone, stated as such);
          budget_state from seat health (127.0.0.1:8791/health) +
          host headroom (MemAvailable, load1/ncpu) — the GEN 01
          capacity table's terms, read live at the beat;
          idle_epochs = consecutive beat-evaluations at period expiry
          that found no work.
  EXHAUSTED (seat not ok, or MemAvailable < 512 MiB) -> MAX_BEATS and
          decision WAIT_CAPACITY. An exhausted seat is a capacity
          state, not a failure; the clock waits for capacity.
  W >= 1  -> MIN_BEATS (x2 if budget CONSTRAINED): activation at the
          next beat when work waits and budget allows.
  W == 0  -> MIN_BEATS * STRETCH_FACTOR ** idle_epochs, capped at
          MAX_BEATS: the empty queue stretches the period geometrically
          toward the bound (worst-case idle evaluation latency =
          MAX_BEATS beats = 3600 s at the 300 s beat).

Constants are GEN 01 choices, tunable, mirrored in clock/hb_config.json:
  MIN_BEATS 1, MAX_BEATS 12 (= 3600 s — the retired hourly timer's
  period is this clock's laziest bound), STRETCH_FACTOR 2 per idle
  epoch, CONSTRAINED multiplier 2. The daemon polls the receipts tail
  every 15 s (a local observation poll, not a beat) and evaluates once
  per newly observed HB_TICK.

Stdlib only. Usage:
  hb_clock.py                 run the daemon (systemd: svai-hbclock)
  hb_clock.py --dry-run       decide + log, never fire a cycle
  hb_clock.py --self-test     period function points + simulated beats
Test hook: SVAI_HB_FORCE_BUDGET=HEALTHY|CONSTRAINED|EXHAUSTED overrides
the measured budget state (used only by the amendment's test evidence).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLOCK = ROOT / "clock"
INTAKE = ROOT / "intake"
HB_LOG = CLOCK / "hb_log.jsonl"
READOUT = CLOCK / "available_resolution.json"
HARNESS = ROOT / "harness" / "wake_cycle.py"
CYCLES = ROOT / "cycles"
LOCK = CLOCK / "hb_clock.lock"
LOOP_RECEIPTS = ROOT.parent / "stegverse-ai-loop" / "receipts.jsonl"
HOME_DIR = ROOT.parent.parent

HB_SOURCE = ("StegVerse AI working loop (stegverse-ai-loop.service, "
             "loop.py --serve) — HB_TICK receipts in its hash-chained "
             "receipts.jsonl, one per 300 s HB cycle; beat identity = "
             "the HB_TICK record's chain seq")
BEAT_SECONDS_NOMINAL = 300
FORMULA_VERSION = "svai-hb-period/2"

CONFIG_PATH = CLOCK / "hb_config.json"
DEFAULTS = {
    "poll_seconds": 15,
    "min_beats": 1,
    "max_beats": 12,
    "stretch_factor": 2,
    "constrained_work_multiplier": 2,
    "mem_exhausted_bytes": 512 * 1024 * 1024,
    "mem_constrained_bytes": 1536 * 1024 * 1024,
    "load_constrained_per_cpu": 2.0,
    "seat_url": "http://127.0.0.1:8791",
}


def load_config():
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    return cfg


def compute_period(cfg, workload, budget_state, idle_epochs):
    """The period function, svai-hb-period/2. Pure given its inputs."""
    if budget_state == "EXHAUSTED":
        return cfg["max_beats"]
    if workload >= 1:
        mult = cfg["constrained_work_multiplier"] if budget_state == "CONSTRAINED" else 1
        return cfg["min_beats"] * mult
    return min(cfg["max_beats"], cfg["min_beats"] * cfg["stretch_factor"] ** idle_epochs)


def read_inputs(cfg):
    workload = 0
    if INTAKE.exists():
        workload = sum(1 for x in INTAKE.iterdir() if x.is_file())
    seat_health = None
    try:
        with urllib.request.urlopen(cfg["seat_url"] + "/health", timeout=5) as r:
            seat_health = json.loads(r.read()).get("status")
    except Exception as e:
        seat_health = "error:" + str(e)[:60]
    mem_available = None
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            mem_available = int(line.split()[1]) * 1024
            break
    load1 = os.getloadavg()[0]
    try:
        ncpu = len(os.sched_getaffinity(0))
    except Exception:
        ncpu = os.cpu_count() or 1
    forced = os.environ.get("SVAI_HB_FORCE_BUDGET")
    if forced in ("HEALTHY", "CONSTRAINED", "EXHAUSTED"):
        budget_state = forced
    elif seat_health != "ok" or (mem_available is not None and mem_available < cfg["mem_exhausted_bytes"]):
        budget_state = "EXHAUSTED"
    elif (mem_available is not None and mem_available < cfg["mem_constrained_bytes"]) \
            or load1 > cfg["load_constrained_per_cpu"] * ncpu:
        budget_state = "CONSTRAINED"
    else:
        budget_state = "HEALTHY"
    return {"workload_brought_depth": workload, "budget_state": budget_state,
            "seat_health": seat_health, "mem_available_bytes": mem_available,
            "load1": round(load1, 3), "ncpu": ncpu}


class BeatObserver:
    """Watches the working loop's receipts chain for new HB_TICKs."""

    def __init__(self, path):
        self.path = path
        self.offset = 0
        self.ordinal = 0          # HB_TICKs observed, ever
        self.last_seq = None
        self.last_at = None
        self.last_hash = None
        self._partial = b""

    def _scan(self, data, count_only=False):
        beats = []
        buf = self._partial + data
        lines = buf.split(b"\n")
        self._partial = lines.pop() if lines else b""
        for raw in lines:
            if b'"HB_TICK"' not in raw:
                continue
            try:
                rec = json.loads(raw)
            except Exception:
                continue
            if rec.get("kind") != "HB_TICK":
                continue
            self.ordinal += 1
            self.last_seq = rec.get("seq")
            self.last_at = rec.get("at")
            self.last_hash = rec.get("hash")
            if not count_only:
                beats.append({"ordinal": self.ordinal, "seq": self.last_seq,
                              "at": self.last_at, "hash": self.last_hash,
                              "loop_tick": (rec.get("detail") or {}).get("tick")})
        return beats

    def bootstrap(self):
        """Count every HB_TICK on record; set the offset to EOF."""
        if not self.path.exists():
            return
        with open(self.path, "rb") as f:
            while True:
                chunk = f.read(1 << 20)
                if not chunk:
                    break
                self._scan(chunk, count_only=True)
            self.offset = f.tell()
        self._partial = b""

    def poll(self):
        """Return the list of beats emitted since the last poll."""
        if not self.path.exists():
            return []
        size = self.path.stat().st_size
        if size < self.offset:      # chain replaced: rescan from zero
            self.offset = 0
            self._partial = b""
        if size == self.offset:
            return []
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            data = f.read()
            self.offset = f.tell()
        return self._scan(data)


def next_cycle_number():
    nums = []
    if CYCLES.exists():
        for d in CYCLES.iterdir():
            if d.is_dir() and d.name.startswith("cycle-"):
                try:
                    nums.append(int(d.name.split("-")[1]))
                except ValueError:
                    pass
    return (max(nums) + 1) if nums else 1


def cycle_running():
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip())
            os.kill(pid, 0)
            return pid
        except Exception:
            LOCK.unlink(missing_ok=True)
    return None


def fire_cycle():
    n = next_cycle_number()
    log_path = CYCLES / f"cycle-{n:04d}-clock-fired.log"
    cmd = (f"{sys.executable} {HARNESS} phase1 --cycle {n} >> {log_path} 2>&1 && "
           f"{sys.executable} {HARNESS} phase2 --cycle {n} >> {log_path} 2>&1")
    env = dict(os.environ)
    env["HOME"] = str(HOME_DIR)   # the harness resolves paths via HOME;
    # under systemd that is not the workspace home, so pin it explicitly
    p = subprocess.Popen(["/bin/bash", "-c", cmd], start_new_session=True,
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    LOCK.write_text(str(p.pid))
    return n, p.pid


class ClockState:
    def __init__(self):
        self.checkpoint_ordinal = None   # ordinal of last activation/expiry beat
        self.idle_epochs = 0
        self.last_activation_ordinal = None


def evaluate(cfg, state, inputs, ordinal, dry_run):
    """One beat evaluation. Returns (period, decision, fired)."""
    w = inputs["workload_brought_depth"]
    period = compute_period(cfg, w, inputs["budget_state"], state.idle_epochs)
    if state.checkpoint_ordinal is None:
        state.checkpoint_ordinal = ordinal
    elapsed = ordinal - state.checkpoint_ordinal
    fired = None
    if inputs["budget_state"] == "EXHAUSTED":
        decision = "WAIT_CAPACITY — capacity state, not a failure; period at MAX until budget recovers"
    elif cycle_running() is not None and not dry_run:
        decision = "DEFERRED_CYCLE_RUNNING — a clock-fired cycle is still running"
        if elapsed >= period:
            state.checkpoint_ordinal = ordinal
    elif elapsed >= period and w >= 1:
        if dry_run:
            decision = "ACTIVATE_DRY_RUN — period elapsed with work waiting; harness NOT invoked (dry run)"
        else:
            n, pid = fire_cycle()
            fired = {"cycle": n, "pid": pid}
            decision = f"ACTIVATE — clock-fired cycle {n} (pid {pid})"
        state.last_activation_ordinal = ordinal
        state.checkpoint_ordinal = ordinal
        state.idle_epochs = 0
    elif elapsed >= period:
        decision = "IDLE_EXPIRY — evaluation at period end; no brought work; books as MOTION, stated as such"
        state.checkpoint_ordinal = ordinal
        state.idle_epochs += 1
    else:
        decision = "NOT_YET"
    next_period = compute_period(cfg, w, inputs["budget_state"], state.idle_epochs)
    return period, next_period, decision, fired, elapsed


def self_test():
    cfg = load_config()
    points = [
        ("empty queue + idle, stretch saturated (idle_epochs 4, HEALTHY)",
         dict(workload=0, budget_state="HEALTHY", idle_epochs=4)),
        ("work waiting + budget healthy",
         dict(workload=2, budget_state="HEALTHY", idle_epochs=0)),
        ("work waiting + budget EXHAUSTED",
         dict(workload=2, budget_state="EXHAUSTED", idle_epochs=0)),
        ("empty queue + fresh idle (idle_epochs 0, HEALTHY)",
         dict(workload=0, budget_state="HEALTHY", idle_epochs=0)),
    ]
    for label, kw in points:
        p = compute_period(cfg, **kw)
        print(f"{label}: period = {p} beats = {p * BEAT_SECONDS_NOMINAL} s")
    print("--- simulated beat sequence (idle, idle, idle, work arrives) ---")
    state = ClockState()
    seq = [
        {"workload_brought_depth": 0, "budget_state": "HEALTHY"},
        {"workload_brought_depth": 0, "budget_state": "HEALTHY"},
        {"workload_brought_depth": 0, "budget_state": "HEALTHY"},
        {"workload_brought_depth": 0, "budget_state": "HEALTHY"},
        {"workload_brought_depth": 1, "budget_state": "HEALTHY"},
        {"workload_brought_depth": 1, "budget_state": "HEALTHY"},
    ]
    for i, inputs in enumerate(seq, start=1):
        period, next_period, decision, fired, elapsed = evaluate(cfg, state, inputs, i, dry_run=True)
        print(f"beat {i}: W={inputs['workload_brought_depth']} period={period} next={next_period} "
              f"elapsed={elapsed} decision={decision.split(' — ')[0]}")
    return 0


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        return self_test()
    dry_run = "--dry-run" in args
    cfg = load_config()
    INTAKE.mkdir(parents=True, exist_ok=True)
    observer = BeatObserver(LOOP_RECEIPTS)
    observer.bootstrap()
    state = ClockState()
    state.checkpoint_ordinal = observer.ordinal
    print(json.dumps({"hb_clock_start": True, "dry_run": dry_run,
                      "hb_ticks_on_record": observer.ordinal,
                      "last_hb_seq": observer.last_seq,
                      "last_hb_at": observer.last_at}), flush=True)
    while True:
        beats = observer.poll()
        for beat in beats:
            inputs = read_inputs(cfg)
            inputs["idle_epochs"] = state.idle_epochs
            period, next_period, decision, fired, elapsed = evaluate(cfg, state, inputs,
                                                        beat["ordinal"], dry_run)
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            entry = {"ts": ts, "kind": "hb_clock_beat", "beat": beat,
                     "hb_source": HB_SOURCE, "inputs": inputs,
                     "formula_version": FORMULA_VERSION,
                     "period_beats": period, "next_period_beats": next_period,
                     "period_seconds": period * BEAT_SECONDS_NOMINAL,
                     "elapsed_beats": elapsed, "decision": decision,
                     "fired": fired, "dry_run": dry_run}
            with open(HB_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, sort_keys=True) + "\n")
            readout = {"schema": "svai.available_resolution/1",
                       "label": "AVAILABLE RESOLUTION READOUT — the "
                                "ecosystem's available resolution (finest "
                                "notice-and-act interval at current "
                                "workload vs compute budget), published "
                                "by the SB-002 wake clock as a byproduct "
                                "of scheduling. Observation only; "
                                "authority_effect NONE.",
                       "updated_at_utc": ts, "hb_source": HB_SOURCE,
                       "beat_ordinal": beat["ordinal"], "beat_seq": beat["seq"],
                       "beat_at": beat["at"],
                       "period_beats": period,
                       "period_seconds": period * BEAT_SECONDS_NOMINAL,
                       "formula_version": FORMULA_VERSION, "inputs": inputs,
                       "beats_since_last_activation":
                           (beat["ordinal"] - state.last_activation_ordinal)
                           if state.last_activation_ordinal is not None else None,
                       "last_activation_beat_ordinal": state.last_activation_ordinal,
                       "decision": decision}
            tmp = READOUT.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(readout, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
            tmp.replace(READOUT)
            print(json.dumps({"beat_ordinal": beat["ordinal"], "seq": beat["seq"],
                              "period_beats": period, "decision": decision}),
                  flush=True)
        time.sleep(cfg["poll_seconds"])


if __name__ == "__main__":
    sys.exit(main())
