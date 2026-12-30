"""Gig Board service — the public board of claimable gig work.

State lives in the board chain beside this file (state/gig_chain.jsonl);
every answer is derived from the chain at query time.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gig_board import GigBoard

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, "state")
BOARD = GigBoard(STATE)
PORT = int(os.environ.get("GIG_BOARD_PORT", "8831"))


def _board_view():
    gigs = list(BOARD.gigs().values())
    gigs.sort(key=lambda g: g["posted_seq"])
    counts = {"OPEN": 0, "CLAIMED": 0, "DISCHARGED": 0}
    for g in gigs:
        counts[g["status"]] = counts.get(g["status"], 0) + 1
    return {"gigs": gigs, "counts": counts, "replay": BOARD.replay()}


API_DOC = {
    "service": "gig-board",
    "description": "Claimable gig work as receipt pairs on the board's "
                   "own chain. Standing is derived at query time. "
                   "Posting is open ingress: governance binds claims, "
                   "discharge, and settlement, never input.",
    "replay": {"method": "GET", "path": "/replay",
               "returns": "the board chain's verdict (MATCH/DRIFT), "
                          "entry count, and anchor hash"},
    "endpoints": [
        {"method": "GET", "path": "/api/gigs",
         "returns": "every gig with its derived status: OPEN, GATED, "
                    "CLAIMED, or DISCHARGED"},
        {"method": "POST", "path": "/api/gigs/post",
         "body": {"act_id": "unique id for this act, chosen by the poster",
                  "gig_id": "unique gig id, chosen by the poster",
                  "poster": "the posting party's name",
                  "title": "string", "detail": "string",
                  "eligibility": "who may claim this gig",
                  "discharge_form": "what evidence settles the gig",
                  "compensation": "the compensation terms, as text",
                  "gated_on": "optional: a gig_id that must be "
                              "DISCHARGED before this gig releases"},
         "effect": "posts a gig standing OPEN, or GATED while its "
                   "gate gig is unfinished"},
        {"method": "POST", "path": "/api/gigs/amend",
         "body": {"act_id": "unique id", "gig_id": "the gig",
                  "actor": "must equal the gig's poster",
                  "title|detail|eligibility|discharge_form|compensation":
                      "any subset; the standing terms become the "
                      "latest amendment"},
         "effect": "amends a live gig's terms as a receipted "
                   "transition"},
        {"method": "POST", "path": "/api/gigs/claim",
         "body": {"act_id": "unique id", "gig_id": "the gig",
                  "claimant": "the claiming party's name"},
         "effect": "checks the gig out to the claimant"},
        {"method": "POST", "path": "/api/gigs/discharge",
         "body": {"act_id": "unique id", "gig_id": "the gig",
                  "claimant": "must equal the claimant of record",
                  "evidence": "the discharge evidence, per the gig's "
                              "discharge_form"},
         "effect": "settles the gig against the claimant's checkout"},
        {"method": "POST", "path": "/api/gigs/return",
         "body": {"act_id": "unique id", "gig_id": "the gig",
                  "claimant": "must equal the claimant of record",
                  "note": "why the gig is returned"},
         "effect": "re-opens the gig and discharges only the holder"},
    ],
    "refusals": "a refused act is receipted on the board side with a "
                "reason: gig_exists, unknown_gig, gated, not_open, "
                "not_the_claimant, not_claimed, not_the_poster, "
                "already_settled",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj, ctype="application/json"):
        body = obj if isinstance(obj, (bytes, str)) else json.dumps(obj)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/api", "/api.json"):
            self._send(200, API_DOC)
        elif self.path == "/health":
            r = BOARD.replay()
            self._send(200, {"status": "ok", "service": "gig-board",
                             "replay": r["verdict"], "entries": r["entries"]})
        elif self.path == "/replay":
            self._send(200, BOARD.replay())
        elif self.path == "/api/gigs":
            self._send(200, _board_view())
        elif self.path in ("/", "/board"):
            with open(os.path.join(BASE, "board.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            self._send(400, {"error": "bad_json"})
            return
        routes = {
            "/api/gigs/post": lambda b: BOARD.post(
                b["act_id"], b["gig_id"], b["poster"], b["title"],
                b["detail"], b["eligibility"], b["discharge_form"],
                b["compensation"], gated_on=b.get("gated_on")),
            "/api/gigs/amend": lambda b: BOARD.amend(
                b["act_id"], b["gig_id"], b["actor"],
                **{k: b[k] for k in ("title", "detail", "eligibility",
                                     "discharge_form", "compensation")
                   if k in b}),
            "/api/gigs/claim": lambda b: BOARD.claim(
                b["act_id"], b["gig_id"], b["claimant"]),
            "/api/gigs/discharge": lambda b: BOARD.discharge(
                b["act_id"], b["gig_id"], b["claimant"], b["evidence"]),
            "/api/gigs/return": lambda b: BOARD.give_back(
                b["act_id"], b["gig_id"], b["claimant"], b.get("reason", "")),
        }
        fn = routes.get(self.path)
        if fn is None:
            self._send(404, {"error": "not found"})
            return
        try:
            self._send(200, fn(body))
        except KeyError as e:
            self._send(400, {"error": f"missing_field:{e}"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
