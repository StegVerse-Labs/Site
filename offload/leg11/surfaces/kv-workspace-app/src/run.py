#!/usr/bin/env python3
"""KV Workspace App: the app surface over the member KV interface and
the WorkSpace capability (SDK GEN 16/17).

One service stands the whole app: enter a KV with one card, see its
standing, record acts, ask EOS over the KV's own record, issue and
verify projections, and work across KVs in a workspace where necessity
is evaluated from the record, expressed by the Assistant, and only
then coordinated by EOS with the crossing fee split across branches.

State lives beside this file. Nothing polls; every read is computed
from the chains at query time. Fee tiers are this workspace's
configuration data (the GEN 16 exercise set), not a price list: the
Pricing of Record carries no EOS coordination values yet.
"""
import base64
import hashlib
import importlib.util
import json
import os
import sys
import threading
import uuid
import mimetypes
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, "/home/hatch/workspace/sdk-capability-build")
from stegverse.kv_interface import MemberInterface, _kv_id_for, Chain
from stegverse import projection as projection_mod

_spec = importlib.util.spec_from_file_location(
    "kv_assistant_device",
    "/home/hatch/workspace/sdk-capability-build/stegverse/"
    "kv_assistant/device.py")
device_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(device_mod)

_spec = importlib.util.spec_from_file_location(
    "kv_assistant_content",
    "/home/hatch/workspace/sdk-capability-build/stegverse/"
    "kv_assistant/content.py")
content_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(content_mod)

_spec = importlib.util.spec_from_file_location(
    "kv_assistant_social",
    "/home/hatch/workspace/sdk-capability-build/stegverse/"
    "kv_assistant/social.py")
social_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(social_mod)

_spec = importlib.util.spec_from_file_location(
    "kv_assistant_membership",
    "/home/hatch/workspace/sdk-capability-build/stegverse/"
    "kv_assistant/membership.py")
membership_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(membership_mod)

_spec = importlib.util.spec_from_file_location(
    "kv_assistant_resident",
    "/home/hatch/workspace/sdk-capability-build/stegverse/"
    "kv_assistant/resident.py")
resident_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(resident_mod)

KV_CLASSES = ["MyKV", "OrgKV", "CompanyKV", "GovKV", "EDUKV",
              "DevKV"]

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
PORT = int(os.environ.get("KV_WORKSPACE_APP_PORT", "8826"))
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.html")
APPDIR = os.path.dirname(os.path.abspath(__file__))
FEE_TIERS = {"E0": 0, "E1": 10000, "E2": 25000}

IFACE = MemberInterface(BASE, eos_fee_tiers=FEE_TIERS)
LOCK = threading.Lock()
PROJ_PATH = os.path.join(BASE, "projections.json")
LOC_PATH = os.path.join(BASE, "locations.json")
CONNECT_MESSAGE = "Please connect your KV storage location."


def _load_locations():
    """Storage locations: where KV chains physically live. A KV's
    chained receipts belong to its storage location - the ecosystem
    host is one location, a member's own storage is another. Which
    location a KV belongs to is data; whether that location is
    connected is derived at query time from its files, never a flag."""
    if os.path.exists(LOC_PATH):
        with open(LOC_PATH) as f:
            data = json.load(f)
    else:
        data = {}
    data.setdefault("locations", {})
    data.setdefault("kv_locations", {})
    data["locations"]["ecosystem"] = {"root": BASE,
                                      "label": "Ecosystem host"}
    return data


LOCATIONS = _load_locations()

# The provider catalogue: the locations a member may choose are
# the providers StegVerse has built a connection for - listed,
# never promised beyond the build. A provider stands connected
# when one of its locations is reachable on this host; selecting
# an unconnected provider runs that provider's own login, which
# is the provider's connection build, not this service's act.
PROVIDERS = [
    {"provider_id": "ecosystem", "label": "StegVerse Ecosystem"},
    {"provider_id": "icloud", "label": "iCloud Drive"},
    {"provider_id": "google-drive", "label": "Google Drive"},
    {"provider_id": "onedrive", "label": "OneDrive"},
    {"provider_id": "dropbox", "label": "Dropbox"},
    {"provider_id": "custom", "label": "Custom location"},
]


def _save_locations():
    with open(LOC_PATH, "w") as f:
        json.dump(LOCATIONS, f, indent=1)


def _location_of(kv_id):
    loc_id = LOCATIONS["kv_locations"].get(kv_id, "ecosystem")
    info = LOCATIONS["locations"].get(loc_id) or {}
    return loc_id, info.get("label", loc_id)


def _location_connected(loc_id):
    """A location is connected when its root stands on this host:
    the root directory exists and can be read. Per-KV standing is
    the stricter chain check, _storage_connected."""
    info = LOCATIONS["locations"].get(loc_id) or {}
    root = info.get("root")
    return bool(root) and os.path.isdir(root)


def _locations_view():
    locations = []
    for loc_id in sorted(LOCATIONS["locations"]):
        info = LOCATIONS["locations"][loc_id]
        locations.append({
            "location_id": loc_id,
            "label": info.get("label", loc_id),
            "provider_id": info.get("provider", "ecosystem"),
            "connected": _location_connected(loc_id)})
    providers = []
    for p in PROVIDERS:
        mine = [l for l in locations
                if l["provider_id"] == p["provider_id"]]
        providers.append({
            "provider_id": p["provider_id"], "label": p["label"],
            "connected": any(l["connected"] for l in mine),
            "locations": mine})
    return {"locations": locations, "providers": providers}


def _location_root(kv_id):
    loc = LOCATIONS["kv_locations"].get(kv_id, "ecosystem")
    info = LOCATIONS["locations"].get(loc) or {}
    return info.get("root", BASE)


def _resident_root(kv_id):
    return os.path.join(_location_root(kv_id), "members", kv_id)


def _resident_root_at(loc_id, kv_id):
    info = LOCATIONS["locations"].get(loc_id) or {}
    return os.path.join(info.get("root", BASE), "members", kv_id)


def _known_kv(kv_id):
    return kv_id in IFACE.residents or os.path.exists(
        os.path.join(_resident_root(kv_id), "resident.json"))


def _storage_connected(kv_id):
    """The entry check: is the physical KV connected? True only when
    the chain file stands at the KV's storage location and replays
    MATCH from that file, computed at query time."""
    chain_path = os.path.join(_resident_root(kv_id),
                              "kv_assistant_chain.jsonl")
    if not os.path.isfile(chain_path):
        return False
    try:
        return Chain(chain_path).replay().get("verdict") == "MATCH"
    except Exception:
        return False


def _ensure_attached(kv_id):
    if kv_id not in IFACE.residents:
        root = _resident_root(kv_id)
        if os.path.exists(os.path.join(root, "resident.json")):
            IFACE._attach(kv_id, root)


def _connect_response(kv_id, kv_class=None):
    body = {"kv_id": kv_id, "storage_connected": False,
            "response": "connect_storage", "message": CONNECT_MESSAGE}
    if kv_class:
        body["kv_class"] = kv_class
    return body


def _attach_external():
    """Stand up residents whose chains live at non-ecosystem storage
    locations, so entry can find them - and can find them gone when
    their location disconnects."""
    for kv_id in sorted(LOCATIONS["kv_locations"]):
        if LOCATIONS["kv_locations"][kv_id] != "ecosystem":
            _ensure_attached(kv_id)


_attach_external()


def _act_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def _load_projections():
    if os.path.exists(PROJ_PATH):
        with open(PROJ_PATH) as f:
            return json.load(f)
    return {}


def _save_projections(store):
    with open(PROJ_PATH, "w") as f:
        json.dump(store, f, indent=1)


def _standing(kv_id):
    resident = IFACE.residents[kv_id]
    view = resident.state_view()
    chain = view["chain"] if isinstance(view["chain"], dict) else {}
    loc_id, loc_label = _location_of(kv_id)
    return {"kv_id": kv_id, "receipts": view["receipts"],
            "followups_open": view["followups_open"],
            "chain_verdict": chain.get("verdict"),
            "chain_entries": chain.get("entries"),
            "terminal_anchor": chain.get("terminal_anchor"),
            "continuity": device_mod.continuity_view(resident),
            "location_id": loc_id, "location_label": loc_label,
            "as_of": view["as_of"]}


def _file_imports(kv_id):
    """Files brought into this KV, read from the chain at query
    time: every file_import receipt, in the order it stands."""
    resident = IFACE.residents[kv_id]
    out = []
    for e in resident.chain.entries:
        if e.get("side") == "assistant" and e.get("kind") == "receipt" \
                and e.get("act_kind") == "file_import":
            refs = e.get("refs") or {}
            out.append({"act_id": e.get("act_id"),
                        "filename": refs.get("filename"),
                        "sha256": refs.get("sha256"),
                        "bytes": refs.get("bytes"),
                        "source": refs.get("source"),
                        "mode": refs.get("mode"),
                        "content_kind": refs.get("content_kind"),
                        "content_format": refs.get("content_format"),
                        "evident": refs.get("evident"),
                        "dissolved": refs.get("dissolved"),
                        "rebuild_offer": refs.get("rebuild_offer"),
                        "ts": e.get("ts")})
    return out


def _rundown(kv_id, since_seq=0):
    """The Assistant's reports to this member, read back from the
    KV's own chain at query time: the assistant side of every
    receipted act — finished work, answered questions, and the
    blockers — each in the plain words it was receipted with.
    The rundown is the record, read; nothing is stored, and
    nothing is pushed: opening the Assistant is what reads it.
    new_count is how many reports stand newer than the seq the
    member last looked at."""
    resident = IFACE.residents[kv_id]
    items = []
    for e in resident.chain.entries:
        if e.get("kind") != "receipt" or e.get("side") != "assistant":
            continue
        ak = e.get("act_kind") or ""
        refs = e.get("refs") or {}
        if ak.endswith("_refused") or refs.get("result") == "refused":
            category = "blocked"
        elif ak == "eos_query":
            category = "report"
        else:
            category = "work"
        items.append({"act_id": e.get("act_id"),
                      "seq": e.get("seq"), "ts": e.get("ts"),
                      "act_kind": ak, "category": category,
                      "headline": e.get("summary") or ak})
    items.sort(key=lambda i: i["seq"] or 0, reverse=True)
    head_seq = items[0]["seq"] if items else 0
    new_count = sum(1 for i in items if (i["seq"] or 0) > since_seq)
    return {"kv_id": kv_id, "items": items, "head_seq": head_seq,
            "new_count": new_count}


def _all_residents():
    """Every attached resident, for views that read across KVs
    (notifications, usage, interaction counts)."""
    return {k: IFACE.residents[k] for k in sorted(IFACE.residents)}


def _file_bytes(kv_id, act_id):
    entry = next((f for f in _file_imports(kv_id)
                  if f["act_id"] == act_id), None)
    if entry is None:
        return None, None
    stored = f"{entry['sha256'][:16]}__{entry['filename']}"
    path = os.path.join(_resident_root(kv_id), "files", stored)
    if not os.path.exists(path):
        return entry, None
    with open(path, "rb") as fh:
        return entry, fh.read()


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
        "service": "mykv-app",
        "description": "The KV app service behind MyKV and StegWS. A KV "
                       "is a receipt chain at a storage location; a user "
                       "name is a lookup, never a credential. Standing "
                       "is derived from the chain at query time.",
        "endpoints": [
            {"method": "POST", "path": "/api/enter",
             "body": {"handle": "the member's name", "kv_class": "optional",
                      "location_id": "optional install location"},
             "effect": "opens the member's KV, or answers "
                       "connect_storage / download / multi-KV in plain "
                       "words when that is the true state"},
            {"method": "GET", "path": "/api/kvs",
             "returns": "the KVs this surface can see, with standings"},
            {"method": "GET", "path": "/api/locations",
             "returns": "the install locations: built provider "
                        "connections, plus custom for Developer tier"},
            {"method": "POST", "path": "/api/record",
             "effect": "records an act as a receipt pair on the KV chain"},
            {"method": "POST", "path": "/api/ask",
             "effect": "asks the KV Assistant; the ask and its answer "
                       "are receipted acts"},
            {"method": "GET", "path": "/api/assistant/rundown",
             "returns": "the Assistant's own receipted reports for a KV, "
                        "newest first, with the count new since a seq"},
            {"method": "POST", "path": "/api/files/import",
             "effect": "imports a file; content is recognized from its "
                       "bytes, wrappers dissolved, the import receipted"},
            {"method": "GET", "path": "/api/files",
             "returns": "the KV's files by recognized kind"},
            {"method": "POST", "path": "/api/posts/publish",
             "effect": "publishes a projection post under its terms, "
                       "with the pixel receipt frame for images"},
            {"method": "GET", "path": "/api/notifications",
             "returns": "the acts of other viewers on a KV's "
                        "projections, derived at query time"},
            {"method": "POST", "path": "/api/memberships/grant",
             "effect": "grants a role (owner, co_owner, admin, member, "
                       "employee) on the KV's own chain"},
            {"method": "GET", "path": "/api/projections",
             "returns": "projections derived from a KV's record, "
                        "standing while they replay MATCH"},
        ],
        "note": "Most data routes require the KV's storage location to "
                "be connected; the refusal names that state plainly.",
    }

    def do_GET(self):
        try:
            if self.path in ("/api", "/api.json"):
                self._send(200, self.API_DOC)
            elif self.path in ("/", "/app"):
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
                p = os.path.join(APPDIR, "icons", name)
                if not os.path.exists(p):
                    self._send(404, {"error": "not found"})
                else:
                    with open(p, "rb") as f:
                        self._send(200, f.read(), "image/png")
            elif self.path == "/health":
                self._send(200, {"status": "ok",
                                 "service": "kv-workspace-app",
                                 "kvs": len(IFACE.residents),
                                 "eos_standing":
                                     IFACE.workspace.eos_standing()})
            elif self.path == "/api/locations":
                self._send(200, _locations_view())
            elif self.path.startswith("/api/kvs"):
                q = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                viewer = q.get("viewer", [None])[0]
                kvs = []
                for k in sorted(IFACE.residents):
                    s = _standing(k)
                    s["kv_class"] = social_mod.kv_class(k)
                    if viewer:
                        role = membership_mod.viewer_role(
                            _all_residents(), viewer, k)
                        s["viewer_role"] = role
                        s["viewer_role_label"] = \
                            membership_mod.ROLE_LABELS.get(role)
                    kvs.append(s)
                out = {"kvs": kvs}
                if viewer:
                    out["viewer"] = viewer
                    out["affiliations"] = \
                        membership_mod.affiliations(
                            _all_residents(), viewer)
                self._send(200, out)
            elif self.path.startswith("/api/projections?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                resident = IFACE.residents[kv_id]
                store = _load_projections()
                out = []
                for proj in store.get(kv_id, []):
                    v = projection_mod.verify(proj, resident)
                    out.append({"name": proj["rule"].get("name"),
                                "scope": proj["scope"],
                                "rule_hash": proj["rule_hash"],
                                "content_hash": proj["content_hash"],
                                "parts": len(proj["parts"]),
                                "state": v["state"], "stands": v["stands"],
                                "fresh": v["fresh"]})
                self._send(200, {"kv_id": kv_id, "projections": out})
            elif self.path.startswith("/api/files/download?"):
                q = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                kv_id = q.get("kv_id", [""])[0]
                act_id = q.get("act_id", [""])[0]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                entry = next((f for f in _file_imports(kv_id)
                              if f["act_id"] == act_id), None)
                if entry is None:
                    self._send(404, {"error": "unknown file"})
                    return
                stored = f"{entry['sha256'][:16]}__{entry['filename']}"
                path = os.path.join(_resident_root(kv_id), "files",
                                    stored)
                if not os.path.exists(path):
                    self._send(404, {"error": "file bytes not present"})
                    return
                with open(path, "rb") as fh:
                    data = fh.read()
                ctype = mimetypes.guess_type(entry["filename"])[0] \
                    or "application/octet-stream"
                self._send(200, data, ctype)
            elif self.path.startswith("/api/files?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                self._send(200, {"kv_id": kv_id,
                                 "files": _file_imports(kv_id)})
            elif self.path == "/api/projections/all":
                store = _load_projections()
                out = []
                for issuer in sorted(store):
                    resident = IFACE.residents[issuer]
                    for proj in store[issuer]:
                        v = projection_mod.verify(proj, resident)
                        out.append({"issuer": issuer,
                                    "name": proj["rule"].get("name"),
                                    "scope": proj["scope"],
                                    "holder": proj.get("holder"),
                                    "price_microusd":
                                        proj.get("price_microusd"),
                                    "rule_hash": proj["rule_hash"],
                                    "parts": len(proj["parts"]),
                                    "state": v["state"],
                                    "stands": v["stands"],
                                    "fresh": v["fresh"]})
                self._send(200, {"projections": out})
            elif self.path.startswith("/api/posts?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                self._send(200, {"kv_id": kv_id, "posts":
                                 social_mod.list_posts(
                                     IFACE.residents[kv_id],
                                     residents=_all_residents())})
            elif self.path.startswith("/api/posts/all"):
                q = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                viewer = q.get("viewer", [None])[0]
                if viewer:
                    _ensure_attached(viewer)
                    include = q.get("include_org_company",
                                    [""])[0] in ("1", "true")
                    out = social_mod.feed_posts(
                        _all_residents(), viewer,
                        include_org_company=include)
                else:
                    out = []
                    for kv_id in sorted(IFACE.residents):
                        out.extend(social_mod.list_posts(
                            IFACE.residents[kv_id],
                            residents=_all_residents()))
                self._send(200, {"posts": out})
            elif self.path.startswith("/api/notifications?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                self._send(200, {"kv_id": kv_id, "notifications":
                                 social_mod.notifications(
                                     _all_residents(), kv_id)})
            elif self.path.startswith("/api/assistant/rundown?"):
                q = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                kv_id = q.get("kv_id", [None])[0]
                try:
                    since_seq = int(q.get("since_seq", ["0"])[0])
                except ValueError:
                    since_seq = 0
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                self._send(200, _rundown(kv_id, since_seq))
            elif self.path.startswith("/api/affiliations?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                affs = membership_mod.affiliations(
                    _all_residents(), kv_id)
                for a in affs:
                    a["kv_class"] = social_mod.kv_class(a["kv_id"])
                    a["storage_connected"] = _storage_connected(
                        a["kv_id"])
                    a["standing"] = _standing(a["kv_id"]) \
                        if a["storage_connected"] else None
                self._send(200, {"kv_id": kv_id,
                                 "affiliations": affs})
            elif self.path.startswith("/api/knocks?"):
                kv_id = self.path.split("kv_id=")[-1]
                if _known_kv(kv_id) and not _storage_connected(kv_id):
                    self._send(200, _connect_response(kv_id))
                    return
                _ensure_attached(kv_id)
                self._send(200, {"kv_id": kv_id, "knocks":
                                 social_mod.knocks(
                                     _all_residents(), kv_id)})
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
                gate_kv = None
                if self.path in ("/api/record", "/api/ask",
                                 "/api/project", "/api/device/signal",
                                 "/api/files/import",
                                 "/api/files/rebuild",
                                 "/api/posts/publish",
                                 "/api/posts/interact",
                                 "/api/posts/copy",
                                 "/api/posts/admit",
                                 "/api/memberships/grant",
                                 "/api/memberships/revoke",
                                 "/api/memberships/verify",
                                 "/api/usage/search"):
                    gate_kv = body.get("kv_id")
                elif self.path == "/api/projections/access":
                    gate_kv = body.get("issuer")
                elif self.path == "/api/ask_across":
                    gate_kv = next(
                        (k for k in body.get("kv_ids", [])
                         if _known_kv(k) and
                         not _storage_connected(k)), None)
                if gate_kv and _known_kv(gate_kv) and \
                        not _storage_connected(gate_kv):
                    self._send(200, _connect_response(gate_kv))
                    return
                if self.path == "/api/recognize":
                    handle = body["handle"]
                    found = []
                    for cls in KV_CLASSES:
                        kv_id = _kv_id_for(handle, cls)
                        if _known_kv(kv_id):
                            connected = _storage_connected(kv_id)
                            loc_id, loc_label = _location_of(kv_id)
                            item = {"kv_id": kv_id,
                                    "kv_class": cls,
                                    "storage_connected": connected,
                                    "location_id": loc_id,
                                    "location_label": loc_label,
                                    "standing": None}
                            if connected:
                                _ensure_attached(kv_id)
                                item["standing"] = _standing(kv_id)
                            found.append(item)
                    viewer_kv = next(
                        (f["kv_id"] for f in found
                         if f["kv_class"] == "MyKV"), None)
                    if viewer_kv:
                        for f in found:
                            role = membership_mod.viewer_role(
                                _all_residents(), viewer_kv,
                                f["kv_id"])
                            f["viewer_role"] = role
                            f["viewer_role_label"] = \
                                membership_mod.ROLE_LABELS.get(role)
                    self._send(200, {"handle": handle,
                                     "recognized": bool(found),
                                     "kvs": found})
                elif self.path == "/api/locations/custom":
                    # A developer option: register a custom
                    # location. Qualification happens here, at
                    # the act: the root must be absolute, stand
                    # or be creatable, and accept a write - a
                    # location that fails is refused with its
                    # predicate, never silently registered.
                    label = (body.get("label") or "").strip()
                    root = (body.get("root") or "").strip()
                    if not body.get("developer"):
                        self._send(200, {
                            "registered": False,
                            "failure_code": "DEVELOPER_OPTION",
                            "message": "Custom locations are a "
                                       "developer option."})
                    elif not label or not os.path.isabs(root):
                        self._send(200, {
                            "registered": False,
                            "failure_code": "ROOT_NOT_ABSOLUTE",
                            "message": "A custom location needs a "
                                       "name and a full path."})
                    else:
                        try:
                            os.makedirs(root, exist_ok=True)
                            probe = os.path.join(
                                root, ".kv-location-probe")
                            with open(probe, "w") as f:
                                f.write("kv-location\n")
                            os.remove(probe)
                        except OSError as exc:
                            self._send(200, {
                                "registered": False,
                                "failure_code":
                                    "LOCATION_NOT_WRITABLE",
                                "message": f"That location cannot "
                                           f"be written: {exc}"})
                            return
                        loc_id = "custom-" + hashlib.sha256(
                            root.encode()).hexdigest()[:10]
                        LOCATIONS["locations"][loc_id] = {
                            "root": root, "label": label,
                            "provider": "custom",
                            "developer": True}
                        _save_locations()
                        self._send(200, {
                            "registered": True,
                            "location": {
                                "location_id": loc_id,
                                "label": label,
                                "provider_id": "custom",
                                "connected": True},
                            "locations": _locations_view()})
                elif self.path == "/api/enter":
                    kv_class = body.get("kv_class", "MyKV")
                    kv_id = _kv_id_for(body["handle"], kv_class)
                    if _known_kv(kv_id) and \
                            not _storage_connected(kv_id):
                        self._send(200, _connect_response(kv_id,
                                                          kv_class))
                    else:
                        loc_id = body.get("location_id") \
                            or "ecosystem"
                        if loc_id not in LOCATIONS["locations"]:
                            self._send(200, {
                                "kv_id": kv_id,
                                "response": "unknown_location",
                                "message": "That storage location "
                                           "is not registered."})
                            return
                        if _known_kv(kv_id):
                            r = IFACE.enter(body["handle"],
                                            kv_class)
                        elif loc_id == "ecosystem":
                            r = IFACE.enter(body["handle"],
                                            kv_class)
                        else:
                            # Install at the chosen location: the
                            # resident stands up at that root, the
                            # binding is recorded as data, and the
                            # entry pair lands on the interface
                            # ledger as it does at the ecosystem.
                            root = _resident_root_at(loc_id, kv_id)
                            resident_mod.KVAssistantResident \
                                .install(root, kv_id=kv_id)
                            IFACE._attach(kv_id, root)
                            LOCATIONS["kv_locations"][kv_id] = \
                                loc_id
                            _save_locations()
                            base = {"kind": "entry",
                                    "ts": datetime.now(
                                        timezone.utc).isoformat(),
                                    "kv_id": kv_id,
                                    "kv_class": kv_class,
                                    "handle_hash": hashlib.sha256(
                                        body["handle"].encode())
                                    .hexdigest(),
                                    "price_microusd": 0,
                                    "location_id": loc_id}
                            IFACE.chain.append(
                                {**base, "side": "interface"})
                            IFACE.chain.append(
                                {**base, "side": "member"})
                            r = {"kv_id": kv_id,
                                 "kv_class": kv_class,
                                 "reentry": False}
                        if body.get("device_id"):
                            sig = device_mod.signal_install(
                                IFACE.residents[r["kv_id"]],
                                body["device_id"],
                                device_anchor=body.get("device_anchor"))
                            r["device"] = sig["device"]
                            r["install"] = {
                                "matched": sig["matched"],
                                "matched_backup": sig["matched_backup"],
                                "continuation": sig["continuation"]}
                        r["standing"] = _standing(r["kv_id"])
                        r["storage_connected"] = True
                        self._send(200, r)
                elif self.path == "/api/record":
                    kv_id = body["kv_id"]
                    act = {"act_id": _act_id("ACT"),
                           "kind": body.get("kind", "member_act"),
                           "summary": body["summary"],
                           "parties": body.get("parties") or [kv_id],
                           "amount": int(body.get("amount") or 0),
                           "refs": body.get("refs") or {}}
                    IFACE.record(kv_id, act)
                    self._send(200, {"recorded": act["act_id"],
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/ask":
                    r = IFACE.ask(body["kv_id"], body["question"],
                                  _act_id("Q"))
                    self._send(200, r)
                elif self.path == "/api/project":
                    kv_id = body["kv_id"]
                    resident = IFACE.residents[kv_id]
                    rule = {"name": body.get("name") or "Projection",
                            "scope": body.get("scope", "public")}
                    kinds = (body.get("act_kinds") or "").strip()
                    if kinds:
                        rule["select"] = {"act_kinds":
                                          [k.strip() for k in
                                           kinds.split(",") if k.strip()]}
                    if body.get("holder"):
                        rule["holder"] = body["holder"]
                    if body.get("price_microusd"):
                        rule["price_microusd"] = int(body["price_microusd"])
                    proj = projection_mod.derive(resident, rule)
                    store = _load_projections()
                    store.setdefault(kv_id, []).append(proj)
                    _save_projections(store)
                    v = projection_mod.verify(proj, resident)
                    self._send(200, {"name": rule["name"],
                                     "scope": proj["scope"],
                                     "rule_hash": proj["rule_hash"],
                                     "content_hash": proj["content_hash"],
                                     "parts": len(proj["parts"]),
                                     "state": v["state"]})
                elif self.path == "/api/projections/access":
                    issuer = body["issuer"]
                    resident = IFACE.residents[issuer]
                    store = _load_projections()
                    proj = next((p for p in store.get(issuer, [])
                                 if p["rule_hash"] == body["rule_hash"]),
                                None)
                    if proj is None:
                        self._send(404, {"error": "unknown projection"})
                    else:
                        pay = None
                        if body.get("pay_microusd"):
                            pay = {"act_id": _act_id("PAY"),
                                   "amount": int(body["pay_microusd"])}
                        r = projection_mod.access(
                            proj, resident, body["who"], _act_id("ACC"),
                            pay=pay)
                        if r.get("released"):
                            r = {"released": True,
                                 "price_microusd": r["price_microusd"],
                                 "parts": [{"kind": p.get("act_kind"),
                                            "summary": p.get("summary")}
                                           for p in r["parts"]]}
                        self._send(200, r)
                elif self.path == "/api/device/signal":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    resident = IFACE.residents[kv_id]
                    sig = body.get("signal")
                    if sig == "install":
                        r = device_mod.signal_install(
                            resident, body["device_id"],
                            act_id=body.get("act_id"),
                            device_anchor=body.get("device_anchor"))
                    elif sig == "backup":
                        r = device_mod.signal_backup(
                            resident, body["device_id"],
                            body["device_anchor"],
                            act_id=body.get("act_id"))
                    elif sig == "rollback":
                        r = device_mod.signal_rollback(
                            resident, body["device_id"],
                            body["backup_act_id"],
                            act_id=body.get("act_id"))
                    else:
                        raise ValueError(f"unknown signal: {sig!r}")
                    r["standing"] = _standing(kv_id)
                    self._send(200, r)
                elif self.path == "/api/files/import":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    resident = IFACE.residents[kv_id]
                    presented = base64.b64decode(body["content_b64"])
                    # The KV reads what the file actually is and
                    # dissolves any wrapper an OS put around it:
                    # what stands in the record is the content
                    # itself, recognized from its own bytes.
                    d = content_mod.dissolve(
                        presented,
                        os.path.basename(body["filename"]))
                    raw = d["data"]
                    name = d["filename"]
                    rec = d["recognition"]
                    offer = content_mod.rebuild_offer(rec, name)
                    sha = hashlib.sha256(raw).hexdigest()
                    existing = next(
                        (f for f in _file_imports(kv_id)
                         if f["sha256"] == sha), None)
                    if existing:
                        self._send(200, {
                            "imported": existing["act_id"],
                            "idempotent_replay": True,
                            "sha256": sha, "bytes": len(raw),
                            "evident": existing.get("evident"),
                            "dissolved": existing.get("dissolved"),
                            "rebuild_offer":
                                existing.get("rebuild_offer"),
                            "standing": _standing(kv_id)})
                    else:
                        files_dir = os.path.join(_resident_root(kv_id),
                                                 "files")
                        os.makedirs(files_dir, exist_ok=True)
                        stored = f"{sha[:16]}__{name}"
                        path = os.path.join(files_dir, stored)
                        if not os.path.exists(path):
                            with open(path, "wb") as f:
                                f.write(raw)
                        act = {"act_id": _act_id("FILE"),
                               "kind": "file_import",
                               "summary": "File brought into the KV: "
                                          + name,
                               "parties": [kv_id], "amount": 0,
                               "refs": {"filename": name, "sha256": sha,
                                        "bytes": len(raw),
                                        "source": body.get("source",
                                                           "device"),
                                        "mode": body.get("mode", "copy"),
                                        "content_kind": rec["kind"],
                                        "content_format": rec["format"],
                                        "evident": rec["evident"],
                                        "dissolved": d["dissolved"],
                                        "rebuild_offer": offer,
                                        "stored_as": stored}}
                        IFACE.record(kv_id, act)
                        self._send(200, {
                            "imported": act["act_id"],
                            "idempotent_replay": False,
                            "sha256": sha, "bytes": len(raw),
                            "evident": rec["evident"],
                            "dissolved": d["dissolved"],
                            "rebuild_offer": offer,
                            "standing": _standing(kv_id)})
                elif self.path == "/api/files/rebuild":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    entry = next(
                        (f for f in _file_imports(kv_id)
                         if f["act_id"] == body["act_id"]), None)
                    if entry is None:
                        self._send(404, {"error": "unknown file"})
                        return
                    stored = (f"{entry['sha256'][:16]}__"
                              f"{entry['filename']}")
                    path = os.path.join(_resident_root(kv_id),
                                        "files", stored)
                    with open(path, "rb") as fh:
                        raw = fh.read()
                    rec = content_mod.recognize(raw, entry["filename"])
                    rb = content_mod.apply_rebuild(
                        raw, entry["filename"], rec)
                    if rb is None:
                        self._send(400, {
                            "error": "no faithful rebuild exists "
                                     "for this file"})
                        return
                    new_raw, new_name = rb
                    new_sha = hashlib.sha256(new_raw).hexdigest()
                    existing = next(
                        (f for f in _file_imports(kv_id)
                         if f["sha256"] == new_sha
                         and f.get("mode") == "rebuild"), None)
                    if existing:
                        self._send(200, {
                            "imported": existing["act_id"],
                            "idempotent_replay": True,
                            "sha256": new_sha, "bytes": len(new_raw),
                            "evident": existing.get("evident"),
                            "standing": _standing(kv_id)})
                        return
                    files_dir = os.path.join(_resident_root(kv_id),
                                             "files")
                    new_stored = f"{new_sha[:16]}__{new_name}"
                    new_path = os.path.join(files_dir, new_stored)
                    if not os.path.exists(new_path):
                        with open(new_path, "wb") as fh:
                            fh.write(new_raw)
                    new_rec = content_mod.recognize(new_raw, new_name)
                    act = {"act_id": _act_id("FILE"),
                           "kind": "file_import",
                           "summary": "File rebuilt in its "
                                      "appropriate form: " + new_name,
                           "parties": [kv_id], "amount": 0,
                           "refs": {"filename": new_name,
                                    "sha256": new_sha,
                                    "bytes": len(new_raw),
                                    "source": "rebuild",
                                    "mode": "rebuild",
                                    "rebuilt_from": entry["act_id"],
                                    "content_kind": new_rec["kind"],
                                    "content_format":
                                        new_rec["format"],
                                    "evident": new_rec["evident"],
                                    "dissolved": None,
                                    "rebuild_offer": None,
                                    "stored_as": new_stored}}
                    IFACE.record(kv_id, act)
                    self._send(200, {
                        "imported": act["act_id"],
                        "idempotent_replay": False,
                        "sha256": new_sha, "bytes": len(new_raw),
                        "evident": new_rec["evident"],
                        "standing": _standing(kv_id)})
                elif self.path == "/api/posts/publish":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    entry, data = _file_bytes(kv_id,
                                              body["file_act_id"])
                    if entry is None or data is None:
                        self._send(404, {"error": "unknown file"})
                        return
                    expires_at = body.get("expires_at")
                    if not expires_at:
                        hours = float(body.get("expires_hours", 168))
                        expires_at = (datetime.now(timezone.utc)
                                      + timedelta(hours=hours)
                                      ).isoformat()
                    pub = social_mod.publish_post(
                        IFACE.residents[kv_id], _act_id("POST"),
                        body["file_act_id"], entry["filename"], data,
                        expires_at,
                        copy_price_microusd=int(
                            body.get("copy_price_microusd") or 0),
                        title=body.get("title"))
                    store = _load_projections()
                    store.setdefault(kv_id, []).append(
                        pub["projection"])
                    _save_projections(store)
                    view = social_mod.post_view(
                        IFACE.residents[kv_id], pub["rule_hash"],
                        residents=_all_residents())
                    self._send(200, {"published": pub["post_act_id"],
                                     "rule_hash": pub["rule_hash"],
                                     "frame_head": pub["frame_head"],
                                     "post": view,
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/posts/interact":
                    kv_id = body["kv_id"]
                    owner_kv = body["owner_kv_id"]
                    _ensure_attached(kv_id)
                    _ensure_attached(owner_kv)
                    r = social_mod.interact(
                        IFACE.residents[kv_id], _act_id("INT"),
                        body["kind"], owner_kv, body["rule_hash"],
                        body["post_act_id"],
                        note=body.get("note"),
                        file_act_id=body.get("file_act_id"),
                        residents=_all_residents())
                    if r.get("refused"):
                        self._send(200, {"recorded": None,
                                         "refused": r["reason"],
                                         "knocked":
                                             bool(r.get("knocked")),
                                         "standing":
                                             _standing(kv_id)})
                    else:
                        self._send(200, {"recorded": r["act_id"],
                                         "standing":
                                             _standing(kv_id)})
                elif self.path == "/api/posts/admit":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    _ensure_attached(body["org_kv_id"])
                    r = social_mod.admit_org(
                        IFACE.residents[kv_id], _act_id("ADM"),
                        body["org_kv_id"])
                    self._send(200, {"admitted": body["org_kv_id"],
                                     "recorded": r["act_id"],
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/memberships/grant":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    _ensure_attached(body["member_kv_id"])
                    r = membership_mod.grant_membership(
                        IFACE.residents[kv_id], _act_id("MEM"),
                        body["member_kv_id"], body["role"])
                    self._send(200, {"granted": body["member_kv_id"],
                                     "role": body["role"],
                                     "recorded": r["act_id"],
                                     "members":
                                         membership_mod.members_of(
                                             IFACE.residents[kv_id]),
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/memberships/revoke":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    r = membership_mod.revoke_membership(
                        IFACE.residents[kv_id], _act_id("MEM"),
                        body["member_kv_id"])
                    self._send(200, {"revoked": body["member_kv_id"],
                                     "recorded": r["act_id"],
                                     "members":
                                         membership_mod.members_of(
                                             IFACE.residents[kv_id]),
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/memberships/verify":
                    _ensure_attached(body["org_kv_id"])
                    _ensure_attached(body["member_kv_id"])
                    v = social_mod.verify_membership(
                        _all_residents(), body["org_kv_id"],
                        body["member_kv_id"])
                    self._send(200, {"verification": v})
                elif self.path == "/api/posts/copy":
                    kv_id = body["kv_id"]
                    owner_kv = body["owner_kv_id"]
                    _ensure_attached(kv_id)
                    _ensure_attached(owner_kv)
                    got = social_mod.copy_under_agreement(
                        IFACE.residents[kv_id],
                        IFACE.residents[owner_kv], _act_id("COPY"),
                        body["rule_hash"])
                    self._send(200, {"copy": got,
                                     "standing": _standing(kv_id)})
                elif self.path == "/api/usage/search":
                    kv_id = body["kv_id"]
                    _ensure_attached(kv_id)
                    image_data = None
                    if body.get("image_act_id"):
                        _, image_data = _file_bytes(
                            kv_id, body["image_act_id"])
                    r = social_mod.usage_search(
                        _all_residents(), kv_id,
                        image_data=image_data)
                    self._send(200, r)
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
