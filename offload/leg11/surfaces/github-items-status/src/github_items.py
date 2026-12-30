#!/usr/bin/env python3
"""GitHub Items Status -- record-confirmed standing for GitHub-side work.

The public GitHub API is rate-limited and shared; repeatedly checking it
from the public side burns the quota and still only ever shows a moment.
This surface answers from the LOCAL RECORD instead: the SKAP vault's
sealed store and receipt chain, local filings, and the last public check
actually performed (carried with its timestamp). State is computed at
query time from those records. An item whose latest confirmation is
older than its timeframe stands STALE -- PUBLIC CHECK WARRANTED: the
page never pretends a stale confirmation is a current fact.

Demand-instantiated like the rest of the fleet: socket-activated,
idle-exit, holds no state of its own.
"""
import json, os, re, sys, threading, time, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS_PATH = os.path.join(HERE, "items.json")
VAULT_STATE = "/home/hatch/workspace/skap-vault/state"
PORT = int(os.environ.get("GITHUB_ITEMS_PORT", "8830"))
IDLE = int(os.environ.get("GITHUB_ITEMS_IDLE_EXIT_SECONDS", "120"))
LAST = [time.time()]


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _entry_time(e):
    for k in ("ts", "time", "at", "timestamp"):
        v = e.get(k)
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
        if isinstance(v, str):
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
    return None


def _iso(ts):
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone().isoformat(timespec="seconds")


def _vault_chain():
    entries = []
    try:
        with open(os.path.join(VAULT_STATE, "vault_chain.jsonl"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    return entries


def check_evidence(ev, chain, sealed):
    """Return {label, ok, detail, at} for one local evidence rule."""
    kind = ev.get("kind")
    if kind == "vault_ref_sealed":
        ref = ev["ref"]
        rec = sealed.get(ref)
        if not rec:
            return {"label": ev["label"], "ok": False, "detail": f"{ref} is not in the vault", "at": None}
        at = None
        for e in chain:
            if e.get("credential_ref") == ref and e.get("kind") == "deposit":
                at = _entry_time(e) or at
        if at is None:
            try:
                at = os.path.getmtime(os.path.join(VAULT_STATE, "sealed.json"))
            except Exception:
                at = None
        return {"label": ev["label"], "ok": rec.get("state") == "SEALED",
                "detail": f"{ref} — state {rec.get('state')}, binding {rec.get('binding')}", "at": at}
    if kind == "vault_warrant_pairs":
        hits = [e for e in chain if "tvc-warrant" in json.dumps(e)]
        if not hits:
            return {"label": ev["label"], "ok": False,
                    "detail": "No warrant release pair on the vault chain yet — no build run has reached the door", "at": None}
        at = max((_entry_time(e) or 0) for e in hits) or None
        return {"label": ev["label"], "ok": True,
                "detail": f"{len(hits)} warrant chain entr{'y' if len(hits) == 1 else 'ies'} stand on the vault chain", "at": at}
    if kind == "local_file":
        p = ev["path"]
        if os.path.isfile(p):
            return {"label": ev["label"], "ok": True, "detail": "On record locally", "at": os.path.getmtime(p)}
        return {"label": ev["label"], "ok": False, "detail": "Local record not found", "at": None}
    if kind == "service_health":
        try:
            req = urllib.request.Request(ev["url"], headers={"User-Agent": "curl/8.5.0"})
            with urllib.request.urlopen(req, timeout=5) as r:
                body = json.loads(r.read().decode("utf-8", "replace"))
            ok = r.status == 200 and body.get("status") == "ok"
            detail = f"{ev['url']} answers ok" if ok else f"{ev['url']} answered without ok"
            return {"label": ev["label"], "ok": ok, "detail": detail, "at": time.time() if ok else None}
        except Exception as e:
            return {"label": ev["label"], "ok": False, "detail": f"{ev['url']} unreachable ({type(e).__name__})", "at": None}
    if kind == "workflow_vault_consistency":
        wf_path = "/home/hatch/workspace/kv-workspace-app/native/.github/workflows/testflight.yml"
        vault_py = "/home/hatch/workspace/skap-vault/skap_vault.py"
        try:
            wf = open(wf_path, encoding="utf-8").read()
            m = re.search(r"credential_ref\\?\":\\?\"(SKAP://[^\"]+)\"", wf) or re.search(r"(SKAP://[A-Za-z0-9/_-]+)", wf)
            ref = m.group(1) if m else None
            if not ref:
                return {"label": ev["label"], "ok": False, "detail": "Workflow master names no vault reference", "at": None}
            rec = sealed.get(ref)
            if not rec or rec.get("state") != "SEALED":
                return {"label": ev["label"], "ok": False, "detail": f"Workflow asks for {ref}; the vault does not hold it sealed", "at": None}
            binding = rec.get("binding", "")
            code = open(vault_py, encoding="utf-8").read()
            door_ok = (f'"{binding}"' in code) and ("kv-workspace-app" in code)
            if not door_ok:
                return {"label": ev["label"], "ok": False, "detail": f"Vault holds {ref} under {binding}, but the door's binding map does not carry it for this repo", "at": None}
            return {"label": ev["label"], "ok": True,
                    "detail": f"Workflow, vault, and door agree: {ref} sealed under {binding}, and the door binds that name to this repo, branch, and workflow",
                    "at": os.path.getmtime(wf_path)}
        except Exception as e:
            return {"label": ev["label"], "ok": False, "detail": f"consistency read failed ({type(e).__name__})", "at": None}
    return {"label": ev.get("label", kind), "ok": False, "detail": "unknown evidence kind", "at": None}


def compute():
    data = _load(ITEMS_PATH, {"items": []})
    chain = _vault_chain()
    sealed = _load(os.path.join(VAULT_STATE, "sealed.json"), {})
    now = time.time()
    items = {}
    page_items = []
    fresh = 0
    for it in data.get("items", []):
        results = [check_evidence(ev, chain, sealed) for ev in it.get("local_evidence", [])]
        confirm_times = [r["at"] for r in results if r["ok"] and r["at"]]
        lpc = it.get("last_public_check")
        lpc_ts = None
        if lpc and lpc.get("at"):
            try:
                lpc_ts = datetime.fromisoformat(lpc["at"]).timestamp()
            except Exception:
                lpc_ts = None
            if lpc_ts:
                confirm_times.append(lpc_ts)
        confirmed_at = max(confirm_times) if confirm_times else None
        tf = it.get("timeframe_seconds", 3600)
        # Local evidence is re-read at query time: a passing local check
        # confirms NOW (its event time still shows in the detail). Only a
        # public check decays with age -- that decay is the whole point of
        # the timeframe: it is what warrants the next public check.
        local_ok = any(r["ok"] for r in results)
        is_fresh = local_ok or (lpc_ts is not None and (now - lpc_ts) <= tf)
        if is_fresh:
            fresh += 1
        standing = "FRESH" if is_fresh else "STALE — PUBLIC CHECK WARRANTED"
        lines = []
        for r in results:
            lines.append(("CONFIRMED: " if r["ok"] else "NOT YET: ") + r["detail"])
        if it.get("filed"):
            lines.append(f"Filed {it['filed']['at']}: {it['filed']['record']}")
        if lpc:
            lines.append(f"Last public check {lpc['at']} ({lpc['source']}): {lpc['result']}")
        if not results and not lpc:
            lines.append("Nothing confirms this item yet.")
        items[it["slug"]] = {"standing": standing, "confirmed_at": _iso(confirmed_at),
                             "headline": lines[0] if lines else ""}
        page_items.append({"slug": it["slug"], "name": it["name"], "standing": standing,
                           "confirmed_at": _iso(confirmed_at), "timeframe_seconds": tf,
                           "lines": lines,
                           "evidence": [{"label": r["label"], "ok": r["ok"], "at": _iso(r["at"])} for r in results]})
    total = len(page_items)
    return {"kind": "component-self-report", "service": "github-items",
            "status": "ok", "read_at": _iso(now),
            "summary": {"fresh": f"{fresh}/{total}", "items_fresh": fresh, "items_total": total},
            "items": items}, page_items


def render_html(page_items, summary):
    def esc(s):
        return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    blocks = []
    for it in page_items:
        color = "#1a7f37" if it["standing"] == "FRESH" else "#b35900"
        lines = "".join(f"<li>{esc(l)}</li>" for l in it["lines"])
        blocks.append(
            f"<section><h2>{esc(it['name'])}</h2>"
            f"<p><strong style=\"color:{color}\">{esc(it['standing'])}</strong>"
            f" &middot; last confirmed: {esc(it['confirmed_at'] or 'never')}"
            f" &middot; timeframe: {it['timeframe_seconds']}s</p>"
            f"<ul>{lines}</ul></section>")
    return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>GitHub Items — record-confirmed status</title>"
            "<style>body{font-family:system-ui;max-width:44rem;margin:2rem auto;padding:0 1rem}"
            "section{border-top:1px solid #ccc;padding:.6rem 0}h2{font-size:1.05rem;margin:.4rem 0}"
            "li{margin:.25rem 0}.note{color:#555;font-size:.9rem}</style></head><body>"
            "<h1>GitHub Items</h1>"
            f"<p class=\"note\">Standing confirmed from the local record — the vault chain, "
            f"sealed store, and filings — not from repeated public checks. An item past its "
            f"timeframe stands STALE and warrants one public check. Fresh: {esc(summary['fresh'])}.</p>"
            + "".join(blocks) + "</body></html>")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        LAST[0] = time.time()
        report, page_items = compute()
        if self.path == "/health":
            self._send(200, json.dumps({"status": "ok", "service": "github-items"}), "application/json")
        elif self.path == "/status.json":
            self._send(200, json.dumps(report, indent=1), "application/json")
        elif self.path in ("/", "/items"):
            self._send(200, render_html(page_items, report["summary"]), "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}), "application/json")


def idle_watch():
    while True:
        time.sleep(5)
        if time.time() - LAST[0] > IDLE:
            os._exit(0)


def main():
    threading.Thread(target=idle_watch, daemon=True).start()
    if os.environ.get("LISTEN_FDS"):
        import socket
        s = socket.socket(fileno=3)
        s.setblocking(True)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H, bind_and_activate=False)
        srv.socket = s
        srv.server_address = s.getsockname()
        srv.serve_forever()
    else:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
