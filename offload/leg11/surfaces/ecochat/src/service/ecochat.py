#!/usr/bin/env python3
"""Ecosystem Chat intake service — SPEC 01 implementation (starter grade).

One door, two postures (CONSTRUCTED / VERIFIED); three routes, promotion-only
(FACTUAL / GOVERNED ANALYSIS / LANES); demos as vocabulary with real evaluation.
Stdlib only. Binds localhost; the seat is a binding (SEAT_URL), not a machine.
"""
import base64, hashlib, json, os, re, socket, subprocess, sys, threading, time
import urllib.request, urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
STORE = os.path.join(BASE, "store")
RECEIPTS = os.path.join(BASE, "receipts.jsonl")
PAGE = os.path.join(ROOT, "page", "index.html")
SEAT_URL = os.environ.get("ECOCHAT_SEAT_URL", "http://127.0.0.1:8791")
EOS_URL = os.environ.get("ECOCHAT_EOS_URL", "http://127.0.0.1:8793")
PORT = int(os.environ.get("ECOCHAT_PORT", "8792"))
os.makedirs(STORE, exist_ok=True)

def now():
    return datetime.now(timezone.utc).isoformat()

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()

def sha256_file_stream(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# ---------------- receipt chain (hash-chained JSONL) ----------------
class Receipts:
    def __init__(self, path):
        self.path = path
        self.seq = 0
        self.prev = "GENESIS"
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        r = json.loads(line)
                        self.seq = r["seq"]
                        self.prev = r["hash"]
    def add(self, kind, ref, disposition, detail=None):
        self.seq += 1
        body = {"seq": self.seq, "ts": now(), "kind": kind, "ref": ref,
                "disposition": disposition, "detail": detail or {},
                "prev": self.prev}
        body["hash"] = sha256_bytes(json.dumps(body, sort_keys=True).encode())
        with open(self.path, "a") as f:
            f.write(json.dumps(body) + "\n")
        self.prev = body["hash"]
        return body

RC = Receipts(RECEIPTS)

# ---------------- record corpus (factual leg: record-bound) ----------------
CORPUS_FILES = [
    ("SV__METHODOLOGY__SPEC__01", os.path.expanduser("~/workspace/sv-ranking/SV__METHODOLOGY__SPEC__01.md")),
    ("NATIVE__FUNCTIONS__DRAFT__01", os.path.expanduser("~/workspace/language/NATIVE__FUNCTIONS__DRAFT__01.md")),
    ("HELLO__RUN__FULL__CYCLE__SPEC__01", os.path.expanduser("~/workspace/sdk-gen05/sdk-suite/HELLO__RUN__FULL__CYCLE__SPEC__01.md")),
    ("STEGVERSE__SEAT__README", os.path.expanduser("~/workspace/stegverse-seat/README.md")),
    ("ECOSYSTEM__CHAT__SPEC__01", os.path.join(ROOT, "spec", "ECOSYSTEM__CHAT__SPEC__01.md")),
]
def tokenize(s):
    return set(re.findall(r"[a-z0-9][a-z0-9\-]{2,}", s.lower()))
CORPUS = []
for name, path in CORPUS_FILES:
    if os.path.exists(path):
        text = open(path, encoding="utf-8", errors="replace").read()
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) > 60]
        for p in paras:
            CORPUS.append({"source": name, "text": p[:1200], "tokens": tokenize(p)})
def retrieve(query, top=3):
    q = tokenize(query)
    if not q:
        return []
    scored = []
    for c in CORPUS:
        overlap = len(q & c["tokens"])
        if overlap:
            scored.append((overlap / max(1, len(q)), c))
    scored.sort(key=lambda x: -x[0])
    return scored[:top]

# ---------------- demos (vocabulary + real evaluation) ----------------
GGUF = os.path.expanduser("~/workspace/stegverse-ai-weights/Qwen2.5-Omni-3B__gguf-q4km/Qwen2.5-Omni-3B-Q4_K_M.gguf")
GGUF_SHA = "f08c5521bb08f95f679b8978625863f71677e368ccc872e8debad7789794ec95"
DEMOS = {
    "hello-cycle": {
        "name": "HELLO__CYCLE",
        "about": "A governed run of the owned seat: a StegKey-issued short-lived API key, projected from SKAP custody, carries one evaluated payload through nine receipted legs. Runs 01 (FAIL_CLOSED diagnostic) and 02 (COMPLETE, all legs ALLOW) are filed.",
        "aliases": ["hello cycle", "hello__cycle", "hello run"],
    },
    "sv-ranking-2026-w11": {
        "name": "SV RANKING — SEGMENT 2026-W11",
        "about": "The sealed weekly SV ranking segment: 744 receipts, cumulative re-solve, publicly replayable. Replay recomputes the segment from its filed inputs and compares every hash.",
        "aliases": ["sv ranking", "sv segment", "2026-w11", "ranking demo"],
    },
    "sdk-gen05": {
        "name": "SDK SUITE GEN 05",
        "about": "The StegVerse SDK suite, generation 05: 71 manifest members, conformance proof installed in-suite. Evaluation re-runs the suite's own self-check against its manifest.",
        "aliases": ["sdk gen 05", "sdk gen05", "sdk suite", "sdk demo"],
    },
}
def eval_hello():
    h = sha256_file_stream(GGUF)
    rec = json.load(open(os.path.expanduser("~/workspace/hello-cycle/run1/HELLO__CYCLE__RUN__02.json")))
    legs = rec.get("legs", [])
    all_allow = all(l.get("disposition") == "ALLOW" for l in legs) and len(legs) == 9
    att = rec.get("node_attestation", {})
    ok = (h == GGUF_SHA) and all_allow and att.get("verdict") == "HEALTHY"
    return {"demo": "hello-cycle", "result": "MATCH" if ok else "MISMATCH",
            "checks": {"gguf_sha256": h, "gguf_matches_filed": h == GGUF_SHA,
                       "run02_legs": f"{len(legs)} legs, all ALLOW: {all_allow}",
                       "node_attestation": att.get("verdict"),
                       "payload": rec.get("payload")}}
def eval_sv():
    r = subprocess.run([sys.executable, os.path.expanduser("~/workspace/sv-ranking/sv.py"),
                        "replay", "2026-W11"], capture_output=True, text=True, timeout=900)
    out = (r.stdout + r.stderr).strip()
    match = "MATCH" in out.upper()
    return {"demo": "sv-ranking-2026-w11", "result": "MATCH" if match else "SEE_OUTPUT",
            "checks": {"replay_tail": out[-400:]}}
def eval_sdk():
    suite = os.path.expanduser("~/workspace/sdk-gen05/sdk-suite")
    r = subprocess.run([sys.executable, os.path.join(suite, "self_check.py")],
                       cwd=suite, capture_output=True, text=True, timeout=600)
    out = (r.stdout + r.stderr).strip()
    return {"demo": "sdk-gen05", "result": "PASS" if r.returncode == 0 else "FAIL",
            "checks": {"self_check_tail": out[-400:], "exit_code": r.returncode}}
EVALUATORS = {"hello-cycle": eval_hello, "sv-ranking-2026-w11": eval_sv, "sdk-gen05": eval_sdk}

# ---------------- seat (a binding) ----------------
def seat_answer(query, passages):
    ctx = "\n\n".join(f"[{p['source']}] {p['text']}" for p in passages)
    body = {"model": "stegverse-seat", "temperature": 0.1, "max_tokens": 400,
            "messages": [
                {"role": "system", "content": "You answer questions about the StegVerse ecosystem ONLY from the RECORD passages provided. Never use outside knowledge. If the passages do not contain the answer, reply with exactly: NOT_IN_RECORD"},
                {"role": "user", "content": f"RECORD:\n{ctx}\n\nQUESTION: {query}"}]}
    req = urllib.request.Request(SEAT_URL + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        d = json.loads(resp.read())
    return d["choices"][0]["message"]["content"].strip(), d.get("usage", {})

# ---------------- manifests ----------------
def build_manifest(posture, input_type, members):
    """members: list of (name, bytes). Returns (manifest_dict, manifest_id)."""
    ms = [{"name": n, "size": len(b), "sha256": sha256_bytes(b)} for n, b in members]
    m = {"kind": "ecochat.intake/1", "posture": posture, "input_type": input_type,
         "created_utc": now(), "members": ms}
    mid = sha256_bytes(json.dumps(m, sort_keys=True).encode())[:16]
    m["manifest_id"] = "ECO-" + mid
    d = os.path.join(STORE, m["manifest_id"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "manifest.json"), "w") as f:
        json.dump(m, f, indent=1)
    for (n, b) in members:
        with open(os.path.join(d, n), "wb") as f:
            f.write(b)
    return m
def verify_manifest(manifest, member_bytes):
    """member_bytes: {name: bytes}. Returns (ok, problems[])."""
    declared = {x["name"]: x for x in manifest.get("members", [])}
    problems = []
    if set(declared) != set(member_bytes):
        problems.append(f"closure: declared {sorted(declared)} != supplied {sorted(member_bytes)}")
    for n, b in member_bytes.items():
        if n in declared:
            if len(b) != declared[n]["size"]:
                problems.append(f"{n}: size {len(b)} != declared {declared[n]['size']}")
            if sha256_bytes(b) != declared[n]["sha256"]:
                problems.append(f"{n}: sha256 mismatch")
    return (not problems), problems

# ---------------- classification + routing (promotion-only) ----------------
ECO_KEYWORDS = tokenize("stegverse sdk manifest skap kv seat ecosystem hello cycle sv ranking demo suite stegkey intr vault governance")
ANALYSIS_VERBS = ("evaluate", "review", "audit", "assess", "analyse", "analyze", "grade", "verify this", "check this package")
def find_demo(text):
    t = text.lower()
    for did, d in DEMOS.items():
        if did in t or d["name"].lower() in t or any(a in t for a in d["aliases"]):
            return did
    return None
def route(query, manifest, has_package=False):
    """Returns a result dict; receipts are written by the caller."""
    demo = find_demo(query)
    if demo:
        return {"route": "DEMO", "demo": demo, "object": DEMOS[demo]}
    if has_package or any(v in query.lower() for v in ANALYSIS_VERBS):
        return {"route": "GOVERNED_ANALYSIS", "disposition": "QUEUED",
                "note": "Typed and receipted at ENTERED; the governed run is claimable SDK-path work. Not executed by the intake."}
    hits = retrieve(query)
    eco = len(tokenize(query) & ECO_KEYWORDS) > 0
    if hits and hits[0][0] >= 0.18:
        passages = [c for _, c in hits]
        try:
            ans, usage = seat_answer(query, passages)
        except Exception as e:
            return {"route": "FACTUAL", "disposition": "QUEUED_SEAT_UNREACHABLE",
                    "note": f"Seat binding unreachable ({type(e).__name__}); submission receipted and queued per spec 6."}
        if ans == "NOT_IN_RECORD":
            if eco:
                return {"route": "GOVERNED_ANALYSIS", "disposition": "PROMOTED_RECORD_ABSENT",
                        "note": "Retrieved record did not carry the answer; promoted rather than improvised."}
            return {"route": "LANES", "disposition": "QUEUED_NOT_YET_WIRED",
                    "note": "No ecosystem vocabulary and the record does not carry it; routed to the lanes leg (spec 3.3), receipted and queued."}
        return {"route": "FACTUAL", "disposition": "ANSWERED_FROM_RECORD",
                "answer": ans, "sources": sorted({p["source"] for p in passages}),
                "seat_usage": usage}
    if eco:
        return {"route": "GOVERNED_ANALYSIS", "disposition": "PROMOTED_RECORD_ABSENT",
                "note": "No record passage carries this; promoted rather than improvised."}
    return {"route": "LANES", "disposition": "QUEUED_NOT_YET_WIRED",
            "note": "Partial/non-ecosystem query; lane routing is the eventual leg (spec 3.3). Receipted and queued."}

# ---------------- HTTP surface ----------------
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")
    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status": "ok", "service": "ecochat", "seat": SEAT_URL})
        elif self.path == "/demos":
            self._json(200, {"demos": [{"id": k, "name": v["name"], "about": v["about"]}
                                       for k, v in DEMOS.items()]})
        elif self.path == "/" or self.path == "/index.html":
            b = open(PAGE, "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        else:
            self._json(404, {"error": "not found"})
    def do_POST(self):
        try:
            if self.path == "/api/sdk/contract":
                self._sdk_contract()
            elif self.path == "/api/sdk/manifest/build":
                self._sdk_build()
            elif self.path == "/api/sdk/manifest/validate":
                self._sdk_validate()
            elif self.path == "/api/sdk/manifest/submit":
                self._sdk_submit()
            elif self.path == "/intake":
                self._intake()
            elif self.path == "/submit":
                self._submit()
            elif self.path == "/evaluate":
                self._evaluate()
            elif self.path.startswith("/api/eos/"):
                self._eos_proxy()
            else:
                self._json(404, {"error": "not found"})
        except Exception as e:
            self._json(500, {"error": f"{type(e).__name__}: {e}"})
    def _eos_proxy(self):
        """EOS front door (build 03): the gateway relays conversational
        turns to the EOS service and receipts the gateway leg in its own
        chain. The conversation itself lives only in the EOS segment;
        this leg records that a crossing happened and its disposition."""
        suffix = self.path[len("/api/eos/"):]
        if suffix not in ("open", "turn", "close", "replay"):
            return self._json(404, {"error": "not found"})
        d = self._body()
        req = urllib.request.Request(
            f"{EOS_URL}/eos/{suffix}",
            data=json.dumps(d).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=200) as r:
                code, payload = r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            code = e.code
            try:
                payload = json.loads(e.read())
            except Exception:
                payload = {"error": f"EOS service HTTP {e.code}"}
        except (urllib.error.URLError, TimeoutError) as e:
            return self._json(502, {
                "route": "EOS", "disposition": "FAIL_CLOSED",
                "failure_code": "EOS_SERVICE_UNREACHABLE",
                "failed_predicate": "the EOS service answers at its crossing",
                "required_evidence_or_repair": f"restore the EOS service ({e!r})",
                "retry_entrypoint": "next request, after EOS health passes"})
        if suffix in ("turn", "close"):
            disp = (payload.get("disposition") or {}).get("result") \
                or payload.get("kind") or payload.get("error") or "UNKNOWN"
            RC.add(f"EOS_{suffix.upper()}", str(d.get("segment", "")),
                   str(disp), {"seq": payload.get("seq")})
        self._json(code, payload)
    def _intake(self):
        d = self._body()
        itype = d.get("type", "text")
        if itype == "file":
            raw = base64.b64decode(d["content_b64"])
            members = [(d.get("filename", "upload.bin"), raw)]
            query = d.get("query", f"file submission: {d.get('filename')}")
        else:  # text or voice (voice arrives as its transcript; spec 7)
            text = d.get("text", "")
            members = [("input.txt", text.encode())]
            query = text
        m = build_manifest("CONSTRUCTED", itype, members)
        RC.add("ENTERED", m["manifest_id"], "ALLOW", {"posture": "CONSTRUCTED", "input_type": itype})
        res = route(query, m, has_package=(itype == "file"))
        RC.add("ROUTED", m["manifest_id"], res.get("disposition", res["route"]),
               {"route": res["route"], "classification": query[:120]})
        self._json(200, {"manifest_id": m["manifest_id"], "manifest": m, **res})
    def _submit(self):
        d = self._body()
        manifest = d["manifest"]
        member_bytes = {n: base64.b64decode(b) for n, b in d.get("members", {}).items()}
        ok, problems = verify_manifest(manifest, member_bytes)
        if not ok:
            mid = "ECO-" + sha256_bytes(json.dumps(manifest, sort_keys=True).encode())[:16]
            RC.add("ENTERED", mid, "FAIL_CLOSED",
                   {"posture": "VERIFIED", "problems": problems})
            self._json(422, {"disposition": "FAIL_CLOSED",
                             "failure_code": "MANIFEST_VERIFICATION_FAILED",
                             "failed_predicate": "member hashes/closure equal the declared manifest",
                             "required_evidence_or_repair": "resubmit with member bytes matching the declared sizes and SHA-256 values, closure exact",
                             "retry_entrypoint": "POST /submit with corrected members",
                             "owning_goal": "ECOSYSTEM-CHAT-SPEC-01",
                             "next_attempt": "submitter correction",
                             "problems": problems})
            return
        members = [(n, member_bytes[n]) for n in sorted(member_bytes)]
        m = build_manifest("VERIFIED", "package", members)
        m["submitted_manifest_sha256"] = sha256_bytes(json.dumps(manifest, sort_keys=True).encode())
        RC.add("ENTERED", m["manifest_id"], "ALLOW",
               {"posture": "VERIFIED", "submitted_manifest_sha256": m["submitted_manifest_sha256"]})
        res = route(d.get("query", "evaluate this package"), m, has_package=True)
        RC.add("ROUTED", m["manifest_id"], res.get("disposition", res["route"]), {"route": res["route"]})
        self._json(200, {"manifest_id": m["manifest_id"], "verified": True, **res})
    # ---- SDK gateway compatibility surface (incumbent client idiom) ----
    def _sdk_refuse(self, code, failure_code, failed_predicate, repair, entrypoint):
        self._json(code, {"detail": {
            "disposition": "FAIL_CLOSED", "failure_code": failure_code,
            "failed_predicate": failed_predicate,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": entrypoint,
            "owning_goal": "ECOSYSTEM-CHAT-SPEC-01",
            "next_attempt": "caller correction",
            "authority_effect": "NONE"}})
    def _sdk_standing(self, d):
        st = d.get("standing")
        return st if isinstance(st, dict) else None
    def _manifest_identity(self, manifest):
        m = {k: v for k, v in manifest.items() if k != "manifest_id"}
        return "ECO-" + sha256_bytes(json.dumps(m, sort_keys=True).encode())[:16]
    def _manifest_grammar(self, manifest):
        problems = []
        if not isinstance(manifest, dict):
            return ["manifest is not an object"]
        if manifest.get("kind") != "ecochat.intake/1":
            problems.append("kind != ecochat.intake/1")
        members = manifest.get("members")
        if not isinstance(members, list) or not members:
            problems.append("members missing or empty")
        else:
            for x in members:
                if not isinstance(x, dict) or not x.get("name") or not isinstance(x.get("size"), int) or len(str(x.get("sha256", ""))) != 64:
                    problems.append(f"member grammar: {x!r:.80}")
        if manifest.get("manifest_id") and manifest["manifest_id"] != self._manifest_identity(manifest):
            problems.append("manifest_id != recomputed identity (sha256 of canonical manifest)")
        return problems
    def _sdk_contract(self):
        d = self._body()
        if self._sdk_standing(d) is None:
            return self._sdk_refuse(422, "SDK_STANDING_REQUIRED",
                "standing is a JSON object presented by the caller",
                "present a standing object; the gateway records it as presented and grants nothing",
                "POST /api/sdk/contract with {standing}")
        RC.add("SDK_CONTRACT", "-", "ALLOW", {"surface": "MANIFEST_SUBMIT idiom, client v1"})
        self._json(200, {
            "schema": "stegverse.ecosystem-chat.sdk-gateway-contract.v1",
            "surface": "SDK_CONTRACT",
            "endpoints": {"contract": "/api/sdk/contract", "build": "/api/sdk/manifest/build",
                          "validate": "/api/sdk/manifest/validate", "submit": "/api/sdk/manifest/submit"},
            "actions": ["EXPLAIN", "BUILD", "VALIDATE", "SUBMIT", "REPORT"],
            "postures": ["CONSTRUCTED", "VERIFIED"],
            "manifest": {"kind": "ecochat.intake/1", "identity": "ECO- + sha256(canonical manifest)[0:16]"},
            "receipts": "hash-chained, issued at ENTERED",
            "standing": {"accepted_as_presented": True, "grants": "NONE"},
            "binding_state": "PROVING_INSTANCE",
            "authority_effect": "NONE"})
    def _sdk_build(self):
        d = self._body()
        if self._sdk_standing(d) is None:
            return self._sdk_refuse(422, "SDK_STANDING_REQUIRED",
                "standing is a JSON object presented by the caller",
                "present a standing object", "POST /api/sdk/manifest/build with {standing, arguments}")
        args = d.get("arguments")
        if not isinstance(args, dict):
            return self._sdk_refuse(422, "SDK_BUILD_ARGUMENTS_REQUIRED",
                "arguments is a JSON object", "present arguments as an object",
                "POST /api/sdk/manifest/build with {standing, arguments}")
        if isinstance(args.get("members_b64"), dict) and args["members_b64"]:
            members = [(n, base64.b64decode(b)) for n, b in sorted(args["members_b64"].items())]
            itype = "package"
        else:
            text = str(args.get("text") or args.get("query") or "")
            members = [("input.txt", text.encode())]
            itype = "text"
        m = build_manifest("CONSTRUCTED", itype, members)
        RC.add("ENTERED", m["manifest_id"], "ALLOW",
               {"posture": "CONSTRUCTED", "surface": "SDK_BUILD", "input_type": itype})
        self._json(200, {"surface": "MANIFEST_BUILD", "manifest": m,
                         "manifest_id": m["manifest_id"], "authority_effect": "NONE"})
    def _sdk_validate(self):
        d = self._body()
        if self._sdk_standing(d) is None:
            return self._sdk_refuse(422, "SDK_STANDING_REQUIRED",
                "standing is a JSON object presented by the caller",
                "present a standing object", "POST /api/sdk/manifest/validate with {standing, manifest}")
        manifest = d.get("manifest")
        if not isinstance(manifest, dict):
            return self._sdk_refuse(422, "SDK_MANIFEST_REQUIRED",
                "manifest is a JSON object", "present the manifest object",
                "POST /api/sdk/manifest/validate with {standing, manifest}")
        problems = self._manifest_grammar(manifest)
        member_bytes = None
        if isinstance(d.get("members_b64"), dict):
            member_bytes = {n: base64.b64decode(b) for n, b in d["members_b64"].items()}
            ok, probs = verify_manifest(manifest, member_bytes)
            problems += probs
        RC.add("SDK_VALIDATE", manifest.get("manifest_id", "-"),
               "ALLOW" if not problems else "FAIL_CLOSED", {"problems": problems})
        self._json(200, {"surface": "MANIFEST_VALIDATE", "valid": not problems,
                         "problems": problems,
                         "manifest_id": manifest.get("manifest_id"),
                         "bytes_verified": member_bytes is not None,
                         "authority_effect": "NONE"})
    def _sdk_submit(self):
        d = self._body()
        if self._sdk_standing(d) is None:
            return self._sdk_refuse(422, "SDK_STANDING_REQUIRED",
                "standing is a JSON object presented by the caller",
                "present a standing object", "POST /api/sdk/manifest/submit with {standing, manifest, mode}")
        manifest = d.get("manifest")
        if not isinstance(manifest, dict):
            return self._sdk_refuse(422, "SDK_MANIFEST_REQUIRED",
                "manifest is a JSON object", "present the manifest object",
                "POST /api/sdk/manifest/submit with {standing, manifest, mode}")
        problems = self._manifest_grammar(manifest)
        member_bytes = {}
        if isinstance(d.get("members_b64"), dict):
            member_bytes = {n: base64.b64decode(b) for n, b in d["members_b64"].items()}
            ok, probs = verify_manifest(manifest, member_bytes)
            problems += probs
        if problems:
            mid = manifest.get("manifest_id") or self._manifest_identity(manifest)
            RC.add("ENTERED", mid, "FAIL_CLOSED", {"posture": "VERIFIED", "surface": "SDK_SUBMIT", "problems": problems})
            return self._sdk_refuse(422, "MANIFEST_VERIFICATION_FAILED",
                "manifest grammar, identity, closure, and member hashes verify",
                "; ".join(problems), "POST /api/sdk/manifest/submit with a verified manifest")
        if member_bytes:
            members = [(n, member_bytes[n]) for n in sorted(member_bytes)]
            m = build_manifest("VERIFIED", "package", members)
            posture = "VERIFIED"
        else:
            m = manifest
            posture = manifest.get("posture", "CONSTRUCTED")
        RC.add("ENTERED", m["manifest_id"], "ALLOW", {"posture": posture, "surface": "SDK_SUBMIT", "mode": d.get("mode")})
        query = str(d.get("query") or manifest.get("purpose") or "evaluate this package")
        res = route(query, m, has_package=True)
        RC.add("ROUTED", m["manifest_id"], res.get("disposition", res["route"]),
               {"route": res["route"], "surface": "SDK_SUBMIT"})
        self._json(200, {"surface": "MANIFEST_SUBMIT",
                         "result_is_a_handoff_not_a_runtime_result": True,
                         "envelope": {"disposition": "ALLOW",
                                      "receipt_ref": m["manifest_id"],
                                      "route": res["route"],
                                      "route_disposition": res.get("disposition"),
                                      "note": res.get("note")},
                         "authority_effect": "NONE"})
    def _evaluate(self):
        d = self._body()
        demo = d.get("demo", "")
        if demo not in EVALUATORS:
            self._json(404, {"error": "unknown demo", "demos": list(EVALUATORS)})
            return
        RC.add("DEMO_EVALUATION", demo, "STARTED", {})
        t0 = time.time()
        out = EVALUATORS[demo]()
        out["seconds"] = round(time.time() - t0, 1)
        RC.add("DEMO_EVALUATION", demo, out["result"], {"seconds": out["seconds"]})
        self._json(200, out)

class StampedServer(ThreadingHTTPServer):
    """Server that stamps every act it serves and counts in-flight acts.

    In demand-instantiated mode the idle watchdog reads these stamps:
    the instance dismisses itself only when no act is in flight and
    none has arrived for the idle window. The corpus is rebuilt from
    the record files at every birth and evaluations are receipted to
    the chain on disk per act; an instance holds nothing between acts
    the next instance cannot rebuild.
    """

    daemon_threads = True
    last_activity = 0.0
    busy = 0

    def process_request(self, request, client_address):
        self.last_activity = time.time()
        self.busy += 1
        try:
            super().process_request(request, client_address)
        except Exception:
            self.busy -= 1
            raise

    def shutdown_request(self, request):
        self.last_activity = time.time()
        self.busy = max(0, self.busy - 1)
        super().shutdown_request(request)


def _idle_watchdog(server, idle_secs):
    while True:
        time.sleep(2)
        if server.busy == 0 and \
                time.time() - server.last_activity > idle_secs:
            print("ecochat idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    idle_secs = int(os.environ.get("ECOCHAT_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        # Demand instantiation: systemd holds the listening socket and
        # started this process BECAUSE an act arrived on it.
        server = StampedServer(("127.0.0.1", PORT), H,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print(f"ecochat instantiated by an act on "
              f"{server.server_address}, seat binding {SEAT_URL}, "
              f"corpus {len(CORPUS)} passages from "
              f"{len(CORPUS_FILES)} records", flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), H)
        server.last_activity = time.time()
        print(f"ecochat on 127.0.0.1:{PORT}, seat binding {SEAT_URL}, "
              f"corpus {len(CORPUS)} passages from "
              f"{len(CORPUS_FILES)} records", flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
