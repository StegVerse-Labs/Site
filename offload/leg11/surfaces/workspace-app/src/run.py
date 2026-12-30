#!/usr/bin/env python3
"""WorkSpace App: the coordination surface over the WorkSpace
capability (SDK GEN 16) and the member KV interface (GEN 17).

This is the second app beside MyKV. MyKV is the simplified surface
for one personal KV; this app is where vaults work together:
necessity is evaluated from the records of the vaults in the
workspace, expressed by the Assistant, and only then coordinated by
EOS with the crossing fee split across branches.

It reads the SAME state as the MyKV app service (one universe of
member KVs and one workspace chain), from the state directory
beside the MyKV app. Nothing polls; every read is computed from
the chains at query time. Fee tiers are this workspace's
configuration data (the GEN 16 exercise set), not a price list.
"""
import json
import os
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, "/home/hatch/workspace/sdk-capability-build")
from stegverse.kv_interface import MemberInterface, _kv_id_for

KV_CLASSES = ["MyKV", "OrgKV", "CompanyKV", "GovKV", "EDUKV"]

STATE_BASE = "/home/hatch/workspace/kv-workspace-app/state"
PORT = int(os.environ.get("WORKSPACE_APP_PORT", "8827"))
APPDIR = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(APPDIR, "app.html")
ICONS = "/home/hatch/workspace/kv-workspace-app/icons"
FEE_TIERS = {"E0": 0, "E1": 10000, "E2": 25000}

IFACE = MemberInterface(STATE_BASE, eos_fee_tiers=FEE_TIERS)
LOCK = threading.Lock()


def _act_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def _standing(kv_id):
    resident = IFACE.residents[kv_id]
    view = resident.state_view()
    chain = view["chain"] if isinstance(view["chain"], dict) else {}
    return {"kv_id": kv_id, "receipts": view["receipts"],
            "followups_open": view["followups_open"],
            "chain_verdict": chain.get("verdict"),
            "chain_entries": chain.get("entries"),
            "terminal_anchor": chain.get("terminal_anchor"),
            "as_of": view["as_of"]}


def _workspace_view():
    return {"kvs": sorted(IFACE.residents.keys()),
            "eos_standing": IFACE.workspace.eos_standing(),
            "necessities": IFACE.workspace.evaluate_necessity(),
            "fee_tiers_microusd": FEE_TIERS,
            "replay": IFACE.replay()}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        if ctype != "application/json":
            data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")


    API_DOC = {
        "service": "workspace-app",
        "description": "The WorkSpace surface: any affiliated KV, one "
                       "record, every view a derivation at query time. "
                       "Shares its state with the MyKV app service.",
        "endpoints": [
            {"method": "GET", "path": "/api/workspace",
             "returns": "the WorkSpace standing: its KVs and the EOS "
                        "standing derived from expressed necessity"},
            {"method": "POST", "path": "/api/workspace/express",
             "effect": "expresses a necessity; when the expression "
                       "stands, EOS is born in the WorkSpace and the "
                       "fee splits across the evaluating branches"},
            {"method": "POST", "path": "/api/ask_across",
             "effect": "asks across several KVs at once; each ask is a "
                       "receipted act on each KV's chain"},
            {"method": "POST", "path": "/api/recognize",
             "returns": "the content kind of supplied bytes, read from "
                        "the bytes themselves"},
        ],
    }

    def do_GET(self):
        try:
            if self.path in ("/api", "/api.json"):
                self._send(200, self.API_DOC)
            elif self.path == "/":
                with open(PAGE) as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif self.path == "/manifest.webmanifest":
                with open(os.path.join(APPDIR, "manifest.webmanifest"),
                          "rb") as f:
                    self._send(200, f.read(), "application/manifest+json")
            elif self.path == "/sw.js":
                with open(os.path.join(APPDIR, "sw.js"), "rb") as f:
                    self._send(200, f.read(), "text/javascript")
            elif self.path.startswith("/icons/"):
                name = os.path.basename(self.path)
                p = os.path.join(ICONS, name)
                if not os.path.exists(p):
                    self._send(404, {"error": "not found"})
                else:
                    with open(p, "rb") as f:
                        self._send(200, f.read(), "image/png")
            elif self.path == "/health":
                self._send(200, {"status": "ok",
                                 "service": "workspace-app",
                                 "kvs": len(IFACE.residents),
                                 "eos_standing":
                                     IFACE.workspace.eos_standing()})
            elif self.path == "/api/workspace":
                self._send(200, _workspace_view())
            else:
                self._send(404, {"error": "not found"})
        except KeyError as e:
            self._send(404, {"error": f"unknown kv: {e}"})
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        try:
            body = self._body()
            with LOCK:
                if self.path == "/api/recognize":
                    handle = body["handle"]
                    found = []
                    for cls in KV_CLASSES:
                        kv_id = _kv_id_for(handle, cls)
                        if kv_id in IFACE.residents:
                            found.append({"kv_id": kv_id,
                                          "kv_class": cls,
                                          "standing":
                                              _standing(kv_id)})
                    self._send(200, {"handle": handle,
                                     "recognized": bool(found),
                                     "kvs": found})
                elif self.path == "/api/ask_across":
                    r = IFACE.ask_across(body["kv_ids"], body["question"],
                                         _act_id("X"),
                                         body.get("tier", "E1"))
                    r["workspace"] = _workspace_view()
                    self._send(200, r)
                elif self.path == "/api/workspace/express":
                    expressed = IFACE.workspace.express_necessity()
                    self._send(200, {"expressed": expressed,
                                     "workspace": _workspace_view()})
                else:
                    self._send(404, {"error": "not found"})
        except KeyError as e:
            self._send(400, {"error": f"missing or unknown: {e}"})
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
