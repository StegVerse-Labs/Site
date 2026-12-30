#!/usr/bin/env python3
"""StegVerse system-state page generator.

A PROJECTION in the ecosystem's sense: derived state computed from the
related surfaces at generation time, standing only while it replays
MATCH against them. It holds no content of its own: every figure,
status and production count is computed from its source surface in
this run. If a source fails, its rows show the last-known value marked
STALE with the original read time, or UNREACHABLE; trajectory deltas
compute only over sources that replayed in this run.

Stdlib only. Node-local output: system-state.html beside this script.
"""
import concurrent.futures
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "system-state.html")
BASELINE_PATH = os.path.join(HERE, "baseline.json")
STATE_PATH = os.path.join(HERE, "state.json")
GUILDS_SNAPSHOT = os.path.join(HERE, "guilds_snapshot.json")
CT = ZoneInfo("America/Chicago")
UA = "StegVerse-SystemState-Projection/1.0 (node-local)"
TIMEOUT = 15

SITE_TREE_URL = ("https://api.github.com/repos/StegVerse-Labs/Site"
                 "/git/trees/main?recursive=1")
RAW_BASE = "https://raw.githubusercontent.com/StegVerse-Labs/Site/main/"
REGISTRY_URL = ("https://raw.githubusercontent.com/StegVerse-Labs/.github"
                "/main/data/canonical-task-registry.json")
KV_FOLDER = "1BACg5Z-uy1PgqPqAGoqwGrycPTtmsotQ"
LB_STATE = os.path.expanduser("~/workspace/legal-briefs/state")
DE_CHAIN = os.path.expanduser("~/workspace/doc-escrow/state/chain.jsonl")
SOCIALS_STATE = os.path.expanduser("~/workspace/socials-landing/state")
RECEIPTS_PATH = os.path.join(HERE, "receipts.jsonl")
RECEIPTS_HTML = os.path.join(HERE, "receipts.html")
NEEDS_PATH = os.path.join(HERE, "needs.json")
ROUTER_HEALTH = "http://127.0.0.1:8797/health"

# ---------------------------------------------------------------- fetch

def fetch(url, method="GET", timeout=TIMEOUT, max_bytes=4_000_000):
    """Return (status, body_bytes, error_str). status None on transport error.
    Retries transport failures and truncated bodies up to 3 attempts: the
    tunnel-proxied local origins occasionally close a response early."""
    last = (None, b"", "no attempt")
    for attempt in range(5):
        if attempt:
            time.sleep(0.6 * attempt)
        req = urllib.request.Request(url, method=method,
                                     headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read(max_bytes)
                clen = r.headers.get("Content-Length")
                if clen is not None and len(body) < int(clen) \
                        and len(body) < max_bytes:
                    last = (None, b"",
                            f"truncated body: {len(body)} of {clen} bytes")
                    continue
                return r.status, body, None
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read(max_bytes), None
            except Exception:
                return e.code, b"", None
        except Exception as e:  # transport failure
            last = (None, b"", f"{type(e).__name__}: {e}")
    return last


def fetch_json(url, **kw):
    status, body, err = fetch(url, **kw)
    if status != 200:
        return None, status, err or f"HTTP {status}"
    try:
        return json.loads(body.decode("utf-8", "replace")), status, None
    except Exception as e:
        # one re-fetch in case the body was silently truncated mid-stream
        status, body, err = fetch(url, **kw)
        if status == 200:
            try:
                return json.loads(body.decode("utf-8", "replace")), status, None
            except Exception:
                pass
        return None, status, f"JSON parse: {e}"


def now_utc():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def ct_str(dt):
    return dt.astimezone(CT).strftime("%Y-%m-%d %H:%M %Z")


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------- state

def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


class Sources:
    """Tracks per-source read results for this run + last-good memory."""

    def __init__(self, state):
        self.state = state
        self.last_good = state.setdefault("last_good", {})
        self.results = {}  # key -> {"ok": bool, "at": iso, "note": str}

    def fresh(self, key, value, anchor):
        """Record a successful read. value must be JSON-serializable."""
        at = iso(now_utc())
        self.last_good[key] = {"at": at, "anchor": anchor, "value": value}
        self.results[key] = {"ok": True, "at": at, "anchor": anchor}
        return value

    def failed(self, key, why):
        self.results[key] = {"ok": False, "at": iso(now_utc()), "note": why}
        return self.last_good.get(key)

    def ok(self, key):
        return self.results.get(key, {}).get("ok", False)

    def verdict(self):
        bad = [k for k, r in self.results.items() if not r["ok"]]
        return bad


# ---------------------------------------------------------------- sources

def src_site_tree(src):
    data, status, err = fetch_json(SITE_TREE_URL, timeout=30)
    if data is None:
        return src.failed("site_tree", err)
    pages = {}
    for t in data.get("tree", []):
        if t.get("type") != "blob":
            continue
        p = t["path"]
        if p.endswith((".html", ".htm")) or p in (
                "data/0r10n15-crossing-schema.json",
                "data/0r10n15-directory.json"):
            pages[p] = t.get("sha", "")
    return src.fresh("site_tree", {"pages": pages, "truncated": data.get("truncated", False)},
                     f"git tree, {len(pages)} pages")


def extract_meta(raw):
    text = raw.decode("utf-8", "replace")
    def clean(s):
        s = re.sub(r"<[^>]+>", " ", s or "")
        return re.sub(r"\s+", " ", html.unescape(s)).strip()
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    if m:
        title = clean(m.group(1))
    heading = ""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S | re.I)
    if not m:
        m = re.search(r"<h2[^>]*>(.*?)</h2>", text, re.S | re.I)
    if m:
        heading = clean(m.group(1))
    desc = ""
    m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)',
                  text, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description',
                      text, re.I)
    if m:
        desc = clean(m.group(1))
    return {"title": title[:160], "heading": heading[:160], "desc": desc[:200]}


def src_page_meta(src, pages):
    """Fetch title/heading/desc only for new or changed blobs (SHA-keyed)."""
    cache = src.state.setdefault("page_meta", {})
    todo = {p: s for p, s in pages.items()
            if cache.get(p, {}).get("sha") != s}
    def one(item):
        p, s = item
        url = RAW_BASE + urllib.parse.quote(p)
        status, body, err = fetch(url, timeout=20)
        if status == 200 and body:
            meta = extract_meta(body)
            meta["sha"] = s
            return p, meta
        return p, None
    if todo:
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            for p, meta in ex.map(one, todo.items()):
                if meta:
                    cache[p] = meta
    return cache


def probe_urls(urls, workers=24):
    """HEAD-probe many URLs; returns {url: status or None}."""
    def one(u):
        status, _, err = fetch(u, method="HEAD", timeout=10)
        if status in (405, 501) or status is None:
            status, _, err = fetch(u, method="GET", timeout=10, max_bytes=2048)
        return u, status
    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for u, s in ex.map(one, urls):
            out[u] = s
    return out


def src_chain_8374(src, internal):
    status, body, err = fetch("https://8374.stegverse.org/chain/export.ndjson",
                              timeout=30, max_bytes=8_000_000)
    if status != 200:
        return src.failed("chain8374", err or f"HTTP {status}")
    pairs = {}
    anchor = None
    for line in body.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        anchor = e.get("hash") or anchor
        c = e.get("content", {})
        pid = c.get("pair_id")
        if pid:
            pairs.setdefault(pid, []).append(c)
    settled, external = 0, 0
    for pid, members in pairs.items():
        cp = None
        is_settled = False
        for c in members:
            cp = (c.get("crossing") or {}).get("counterparty") or cp
            st = (c.get("settlement") or {}).get("status")
            if c.get("kind", "").startswith("SETTLEMENT") and st == "SETTLED":
                is_settled = True
        if is_settled:
            settled += 1
            if cp and cp not in internal:
                external += 1
    val = {"entries": sum(len(v) for v in pairs.values()) +
           sum(1 for _ in body.decode('utf-8', 'replace').splitlines() if _.strip()) * 0,
           "pairs": len(pairs), "settled_pairs": settled,
           "external_crossings": external, "anchor": anchor}
    # entries = raw line count (pairs dict only counts paired entries)
    val["entries"] = len([l for l in body.decode("utf-8", "replace").splitlines() if l.strip()])
    return src.fresh("chain8374", val, f"chain anchor {anchor}")


def src_chain4(src):
    data, status, err = fetch_json("https://4lph4.stegverse.org/chain4.json",
                                   timeout=30)
    if data is None:
        return src.failed("chain4", err)
    segment = data.get("segment") or data.get("chain") or []
    n_entries = data.get("entries")
    if not isinstance(n_entries, int):
        n_entries = len(segment)
    n_pairs = data.get("pairs")
    if not isinstance(n_pairs, int):
        n_pairs = len({e.get("pair_id") for e in segment
                       if isinstance(e, dict) and e.get("pair_id")})
    anchor = data.get("terminal_anchor") or \
        (segment[-1].get("hash") if segment and isinstance(segment[-1], dict) else None)
    val = {"entries": n_entries, "pairs": n_pairs, "anchor": anchor,
           "verdict": data.get("verdict") or data.get("replay") or ""}
    return src.fresh("chain4", val, f"chain4 anchor {anchor}")


def src_router(src):
    data, status, err = fetch_json("https://8374.stegverse.org/router/catalog",
                                   timeout=20)
    if data is None:
        return src.failed("router", err)
    sellers = data.get("sellers") or data.get("catalog") or data.get("entries") or []
    names, external = [], 0
    for s in sellers:
        if not isinstance(s, dict):
            continue
        # catalog entries carry no name field; the origin IS the identity
        name = s.get("name") or s.get("seller") or s.get("id") \
            or s.get("origin") or "?"
        names.append(str(name))
        blob = json.dumps(s).lower()
        host = urllib.parse.urlparse(str(s.get("origin") or "")).hostname or ""
        own = (host == "" or host in ("127.0.0.1", "localhost")
               or host.endswith((".stegverse.org", ".stegverse.com",
                                 ".stegverse.me", ".stegverse.ai"))
               or host in ("stegverse.org", "stegverse.com",
                           "stegverse.me", "stegverse.ai")
               or "specimen" in blob or "operator-local" in blob
               or "operator specimen" in blob)
        if not own:
            external += 1
    val = {"sellers": len(sellers), "seller_names": names[:12],
           "external_sellers": external,
           "own_pairs": None, "own_entries": None}
    # The router's own receipt chain is carried on its node-local health
    # surface; best-effort enrichment only — the catalog read above
    # decides this source's standing, and a failed health read leaves
    # these null (never carried forward).
    health, _, _ = fetch_json(ROUTER_HEALTH, timeout=10)
    if isinstance(health, dict):
        chain = health.get("chain") or {}
        if isinstance(chain.get("receipt_pairs"), int):
            val["own_pairs"] = chain["receipt_pairs"]
        if isinstance(chain.get("chain_entries"), int):
            val["own_entries"] = chain["chain_entries"]
    return src.fresh("router", val, "router catalog read")


def src_mailed(src):
    data, status, err = fetch_json("https://mailed.stegverse.com/chain/export.json",
                                   timeout=30)
    if data is None:
        return src.failed("mailed", err)
    entries = data.get("entries", [])
    orders = {}
    settled_ids = set()
    for e in entries:
        cid = e.get("crossing_id")
        if e.get("kind") == "order_pair" and e.get("side") == "customer":
            orders[cid] = e.get("price_cents", 0)
        if e.get("kind") == "transition" and e.get("transition") == "settled":
            settled_ids.add(cid)
    # SVM-000001 is the GEN 01 specimen (chain census of record,
    # 2026-11-27): a pipeline proof whose settled/printed/mailed/
    # delivered transitions were recorded in a single filing act.
    # It is not a customer settlement and never carried customer
    # money; counting it inflated this metric to $42/3 settled
    # against the true $28/2 (corrected 2026-11-28 at the
    # principal's correction). Specimen settlements are reported
    # separately, never in the settled totals.
    SPECIMEN_IDS = {"SVM-000001-B956315F"}
    real_settled = settled_ids - SPECIMEN_IDS
    settled_usd = sum(orders.get(c, 0) for c in real_settled) / 100.0
    val = {"entries": len(entries), "orders": len(orders),
           "settled_orders": len(real_settled & set(orders)),
           "settled_usd": settled_usd,
           "specimen_settled": len(settled_ids & SPECIMEN_IDS),
           "anchor": data.get("terminal_anchor")}
    return src.fresh("mailed", val, f"mail chain anchor {data.get('terminal_anchor')}")


def src_legal_briefs(src):
    man, status, err = fetch_json(
        "https://legal-briefs.stegverse.com/chain/manifest.json", timeout=20)
    if man is None:
        src.failed("lb_chain", err)
        man_v = None
    else:
        man_v = src.fresh("lb_chain",
                          {"entries": man.get("entries"), "pairs": man.get("pairs"),
                           "anchor": man.get("terminal_anchor")},
                          f"LB chain anchor {man.get('terminal_anchor')}")
    board, status, err = fetch_json(
        "https://legal-briefs.stegverse.com/board.json", timeout=20)
    if board is None:
        src.failed("lb_board", err)
        board_v = None
    else:
        states = {}
        banking = 0
        base = load_json(BASELINE_PATH, {})
        banking_ids = set(base.get("banking_matters", []))
        for r in board.get("rows", []):
            states[r.get("state", "?")] = states.get(r.get("state", "?"), 0) + 1
            if any(r.get("brief_id", "").startswith(bid) for bid in banking_ids) \
                    and r.get("state") == "AWAITING_DEPOSIT":
                banking += 1
        board_v = src.fresh("lb_board",
                            {"matters": len(board.get("rows", [])),
                             "states": states, "banking_awaiting": banking},
                            "LB board read")
    # enrolled counsel: node-local service state (specimen files excluded)
    try:
        lawyers_dir = os.path.join(LB_STATE, "lawyers")
        files = [f for f in os.listdir(lawyers_dir) if f.endswith(".json")]
        real = [f for f in files if "SPEC" not in f.upper()]
        counsel_v = src.fresh("lb_counsel",
                              {"enrolled_total": len(files),
                               "enrolled_nonspecimen": len(real)},
                              "LB lawyers state (node-local)")
    except Exception as e:
        counsel_v = src.failed("lb_counsel", str(e))
    return man_v, board_v, counsel_v


def src_doc_escrow(src):
    try:
        entries, deposits, releases = [], set(), set()
        last_hash = None
        with open(DE_CHAIN) as f:
            for line in f:
                if not line.strip():
                    continue
                e = json.loads(line)
                entries.append(e)
                last_hash = e.get("hash") or last_hash
                if e.get("kind") == "deposit_pair":
                    deposits.add(e.get("crossing_id"))
                elif e.get("kind") == "release_pair":
                    releases.add(e.get("crossing_id"))
        val = {"entries": len(entries), "deposits": len(deposits),
               "releases": len(releases), "anchor": last_hash}
        return src.fresh("doc_escrow", val, f"escrow chain anchor {last_hash}")
    except Exception as e:
        return src.failed("doc_escrow", str(e))


def src_socials(src):
    data, status, err = fetch_json("https://socials.stegverse.com/state",
                                   timeout=20)
    if data is None:
        return src.failed("socials", err)
    receipts = data.get("receipts", [])
    val = {"publications": len(receipts),
           "platforms": [p.get("platform") for p in data.get("platforms", [])]}
    return src.fresh("socials", val, "socials record read")


def src_registry(src):
    data, status, err = fetch_json(REGISTRY_URL, timeout=30)
    if data is None:
        return src.failed("registry", err)
    val = {"generation": data.get("generation"),
           "tasks": len(data.get("tasks", []))}
    return src.fresh("registry", val, f"registry G{data.get('generation')}")


def src_kv_head(src):
    try:
        params = json.dumps({
            "q": f"'{KV_FOLDER}' in parents",
            "fields": "files(id,name,modifiedTime)",
            "orderBy": "modifiedTime desc", "pageSize": 10})
        out = subprocess.run(
            ["/opt/hatch/bin/hatch_gws_cli", "drive", "files", "list",
             "--params", params],
            capture_output=True, text=True, timeout=120)
        d = json.loads(out.stdout)
        files = [{"name": f.get("name"), "modified": f.get("modifiedTime")}
                 for f in d.get("files", [])]
        return src.fresh("kv_head", {"files": files}, "KV folder head read")
    except Exception as e:
        return src.failed("kv_head", str(e))


PAIRING_API = ("https://api.github.com/repos/StegVerse-Labs/.github"
               "/issues/3477/comments")
LANE_DISPLAY = {"KIMI": "Kimi", "CLAUDECODE": "ClaudeCode",
                "CODEX": "CODEX", "GEMINI": "Gemini", "GROK": "Grok",
                "CLAUDE": "Claude"}


def _lane_attribution(body):
    """Explicit markers only: a lane-cycle header in the first
    lines, or the lane's own signature. A comment merely ABOUT a
    lane is never attributed to it."""
    if not body:
        return None
    head = "\n".join(body.split("\n")[:3])
    m = re.search(r"G\d+-(KIMI|CLAUDECODE|CODEX|GEMINI|GROK)\b", head)
    if m:
        return LANE_DISPLAY[m.group(1)]
    m = re.search(r"\b(KIMI|CLAUDECODE|CODEX|GEMINI|GROK)-CYCLE\b", head)
    if m:
        return LANE_DISPLAY[m.group(1)]
    if ("Muse lane" in body or "Claude (Meta Muse)" in body
            or re.search(r"—\s*Claude\b", body)):
        return "Claude"
    m = re.search(r"—\s*(Kimi|CODEX|ClaudeCode|Gemini|Grok)\b", body)
    if m:
        return m.group(1)
    return None


def _role_of(body):
    body = body or ""
    m = re.search(r"Role by the Amendment 02 cascade:\s*"
                  r"(RECORDER|WORKER|VALIDATOR|COORDINATOR)", body)
    if m:
        return m.group(1)
    m = re.search(r"\b(RECORDER|WORKER|VALIDATOR|COORDINATOR)"
                  r"\s+CHECKOUT\b", body)
    if m:
        return m.group(1)
    m = re.search(r"STAGE 2[^\n]{0,60}?\b"
                  r"(RECORDER|WORKER|VALIDATOR|COORDINATOR)\b", body)
    if m:
        return m.group(1)
    if "coordinator seat" in body:
        return "COORDINATOR"
    return None


def src_lane_roles(src):
    """Fold the pairing thread of record (#3477, public API) into
    lane role rows: the last explicit holding per role and each
    lane's last run, ages counted in entrances (attributed lane
    filings) — the system's own clock, not the wall clock."""
    comments = []
    for page in range(1, 11):
        data, status, err = fetch_json(
            f"{PAIRING_API}?per_page=100&page={page}", timeout=30)
        if data is None:
            if not comments:
                return src.failed("lane_roles", err or "pairing read")
            break
        if not data:
            break
        comments.extend(data)
    entrances, holdings, last_act = [], {}, {}
    for c in comments:
        body = c.get("body") or ""
        lane = _lane_attribution(body)
        if lane is None:
            continue
        idx = len(entrances)
        entrances.append((lane, str(c.get("id")), c.get("created_at")))
        role = _role_of(body)
        if role:
            holdings[role] = (idx, lane, str(c.get("id")),
                              c.get("created_at"))
        prev = last_act.get(lane)
        last_act[lane] = (idx, str(c.get("id")), c.get("created_at"),
                          (prev[3] + 1) if prev else 1)
    total = len(entrances)
    roles = {r: {"lane": h[1], "comment_id": h[2], "at": h[3],
                 "entrances_since": total - 1 - h[0]}
             for r, h in holdings.items()}
    lanes = {ln: {"comment_id": v[1], "at": v[2], "acts": v[3],
                  "entrances_since": total - 1 - v[0]}
             for ln, v in last_act.items()}
    val = {"comments_total": len(comments), "attributed": total,
           "window_first": (comments[0].get("created_at")
                            if comments else None),
           "window_last": (comments[-1].get("created_at")
                           if comments else None),
           "roles": roles, "lanes": lanes}
    return src.fresh("lane_roles", val,
                     f"{total} attributed lane filings folded from "
                     f"{len(comments)} pairing comments")


def _drive_cli(*args, timeout=180):
    out = subprocess.run(["/opt/hatch/bin/hatch_gws_cli", *args],
                         capture_output=True, text=True, timeout=timeout)
    return out.stdout


def _drive_list(params, timeout=180):
    return json.loads(_drive_cli("drive", "files", "list",
                                 "--params", json.dumps(params),
                                 timeout=timeout))


def src_segments(src):
    """The lane receipt chain's segment state, read from the
    Ecosystem KV coordination folder: the most recent segment
    close of record, and the open segment behind it projected
    per lane from the receipt filenames themselves
    (KV__<n>__<LANE>__…)."""
    try:
        d = _drive_list({
            "q": f"'{KV_FOLDER}' in parents and name contains "
                 f"'SEGMENT__CLOSE' and name contains '.json'",
            "fields": "files(id,name,modifiedTime)",
            "orderBy": "modifiedTime desc", "pageSize": 10})
        closes = [f for f in d.get("files", [])
                  if re.search(r"SEGMENT__CLOSE__\d+\.json$",
                               f.get("name", ""))]
        if not closes:
            return src.failed("segments", "no segment close of record")
        close_file = closes[0]
        raw = _drive_cli("drive", "files", "get", "--params",
                         json.dumps({"fileId": close_file["id"],
                                     "alt": "media"}), timeout=180)
        close = json.loads(raw[raw.find("{"):])
        close.pop("retrieved_at", None)
        sb, eb = close["start_boundary"], close["end_boundary"]
        if "name" not in sb and sb.get("drive_id"):
            # SEGMENT__CLOSE__02's start boundary carries no name
            # (only its designation); resolve the receipt's actual
            # name from Drive by its id rather than paraphrasing.
            try:
                meta = _drive_cli(
                    "drive", "files", "get", "--params",
                    json.dumps({"fileId": sb["drive_id"],
                                "fields": "name"}), timeout=120)
                resolved = json.loads(meta[meta.find("{"):]).get(
                    "name")
                if resolved:
                    sb = dict(sb, name=resolved)
            except Exception:
                pass
        files = []
        page_token = None
        while True:
            params = {
                "q": f"'{KV_FOLDER}' in parents and createdTime > "
                     f"'{eb['created_time']}'",
                "fields": "files(id,name,createdTime),nextPageToken",
                "orderBy": "createdTime asc", "pageSize": 1000}
            if page_token:
                params["pageToken"] = page_token
            tail = _drive_list(params)
            files.extend(tail.get("files", []))
            page_token = tail.get("nextPageToken")
            if not page_token or len(files) >= 10000:
                break
        lanes, other = {}, 0
        for f in files:
            name = f.get("name", "")
            m = re.match(r"KV__(\d+)__([A-Z0-9]+)__", name)
            if not m:
                other += 1
                continue
            lane = LANE_DISPLAY.get(m.group(2), m.group(2).title())
            e = lanes.setdefault(lane, {"count": 0, "receipts": []})
            e["count"] += 1
            e["receipts"].append({"n": int(m.group(1)), "name": name,
                                  "at": f.get("createdTime")})
        for e in lanes.values():
            e["latest"] = e["receipts"][-1] if e["receipts"] else None
        val = {
            "last_close": {
                "record": close.get("record"),
                "segment_id": close.get("segment_id"),
                "filed_by": close.get("filed_by"),
                "close_name": close_file["name"],
                "close_id": close_file["id"],
                "start": {"name": sb.get("name")
                          or sb.get("designation"),
                          "md5": sb["md5"],
                          "created": sb["created_time"]},
                "end": {"name": eb.get("name")
                        or eb.get("designation"),
                        "md5": eb["md5"],
                        "created": eb["created_time"]},
                "span": close.get(
                    "span_count_in_start_exclusive_end_inclusive"),
                "fingerprint": close.get("segment_fingerprint_sha256"),
                "enumeration_rule": close.get("enumeration_rule"),
                "next_state": (close.get("next_segment")
                               or {}).get("state")},
            "current": {
                "starts_at": eb.get("name") or eb.get("designation"),
                "files_total": len(files), "other_files": other,
                "lanes": lanes,
                "latest_name": files[-1]["name"] if files else None,
                "latest_at": (files[-1].get("createdTime")
                              if files else None)}}
        return src.fresh("segments", val,
                         f"{close.get('segment_id')} closed; open "
                         f"tail {len(files)} files")
    except Exception as e:
        return src.failed("segments", f"{type(e).__name__}: {e}")


def src_discord(src):
    """Live guild read via the connector CLI; snapshot fallback."""
    try:
        out = subprocess.run(
            ["python3",
             os.path.expanduser("~/workspace/custom-connectors/custom.discord"
                                "/bin/discord_api.py"), "guilds"],
            capture_output=True, text=True, timeout=60)
        guilds = json.loads(out.stdout)
        val = {"guilds": [{"id": g["id"], "name": g["name"]} for g in guilds],
               "live": True}
        save_json(GUILDS_SNAPSHOT, val)
        return src.fresh("discord", val, "Discord API guild read")
    except Exception as e:
        snap = load_json(GUILDS_SNAPSHOT, None)
        if snap:
            src.failed("discord", f"live read failed ({e}); snapshot shown")
            return snap
        return src.failed("discord", str(e))


def src_github_orgs(src):
    out = {}
    # StegVerse is the owner's user account; StegVerse-Labs is an org.
    for name, kind in (("StegVerse", "users"), ("StegVerse-Labs", "orgs")):
        data, status, err = fetch_json(f"https://api.github.com/{kind}/{name}",
                                       timeout=20)
        if data is None:
            src.failed(f"github_{name}", err)
            out[name] = None
        else:
            out[name] = src.fresh(f"github_{name}",
                                  {"public_repos": data.get("public_repos"),
                                   "followers": data.get("followers")},
                                  f"GitHub {kind[:-1]} read {name}")
    return out


def src_members(src):
    try:
        members = []
        path = os.path.join(SOCIALS_STATE, "members.jsonl")
        with open(path) as f:
            for line in f:
                if line.strip():
                    members.append(json.loads(line))
        return src.fresh("members", {"members": members},
                         "namespace origin state (members.jsonl)")
    except Exception as e:
        return src.failed("members", str(e))


SANDBOX_INDEX_ID = "1Rohb4E-RGg9Drhg2SCCKYqYeonqqtdAl"


def src_sandbox_index(src):
    """EOS-card state from the Build Lanes Sandbox index (SV-011): the
    EOS ingress items + the batch aggregates, projected from the index."""
    try:
        r = subprocess.run(
            ["/opt/hatch/bin/hatch_gws_cli", "drive", "files", "get",
             "--params", json.dumps({"fileId": SANDBOX_INDEX_ID,
                                     "alt": "media"})],
            capture_output=True, text=True, timeout=240)
        if r.returncode != 0:
            return src.failed("sandbox_index",
                              (r.stderr or "CLI failed")[:200])
        out = r.stdout
        index = json.loads(out[out.find("{"):])
        index.pop("retrieved_at", None)
    except Exception as e:
        return src.failed("sandbox_index", f"{type(e).__name__}: {e}")
    items, standing, last_review = [], [], None
    for it in index.get("items", []):
        iid = str(it.get("item_id", ""))
        if not iid.startswith("SANDBOX-EOS-ITEM-"):
            continue
        det = it.get("determination")
        claim = it.get("batch_claim") or {}
        if det:
            stage = "DELIBERATED"
        elif claim.get("lane") or it.get("responses"):
            stage = "CLAIMED"
        elif it.get("state") == "INGRESS_ACCEPTED":
            stage = "INGRESS_ACCEPTED"
        else:
            stage = it.get("state", "UNKNOWN")
        row = {"item_id": iid, "stage": stage,
               "index_state": it.get("state"),
               "submitted_at": it.get("submitted_at"),
               "opened": it.get("opened"),
               "claimed_by": claim.get("lane"),
               "batch_id": claim.get("batch_id"),
               "fixture": bool(it.get("fixture"))}
        if det:
            row["determination"] = {
                "text": det.get("adopted_text") or det.get("text") or "",
                "disposition": det.get("disposition"),
                "determined_by": det.get("determined_by"),
                "date": det.get("date")}
        items.append(row)
        if stage == "INGRESS_ACCEPTED":
            standing.append(row)
        for at, lane in ((claim.get("claimed_at"), claim.get("lane")),
                         ((det or {}).get("date"),
                          (det or {}).get("determined_by"))):
            if at and (last_review is None or str(at) > last_review["at"]):
                last_review = {"at": at, "lane": lane, "item_id": iid}
    standing.sort(key=lambda x: x.get("submitted_at") or x.get("opened", ""))
    oldest_age = None
    if standing:
        raw = standing[0].get("submitted_at") or standing[0].get("opened")
        try:
            fmt = "%Y-%m-%dT%H:%M:%SZ" if "T" in str(raw) else "%Y-%m-%d"
            ts = datetime.strptime(str(raw), fmt).replace(
                tzinfo=timezone.utc)
            oldest_age = int((now_utc() - ts).total_seconds())
        except Exception:
            pass
    val = {"items": items,
           "batch": {"standing_items": len(standing),
                     "oldest_standing_age_seconds": oldest_age,
                     "last_batch_review": last_review}}
    return src.fresh("sandbox_index", val,
                     f"sandbox index read (Drive {SANDBOX_INDEX_ID})")


def ensure_origin():
    """The page's localhost origin (serve.py: page + EOS endpoint) is kept
    up by the hourly generation: if 127.0.0.1:8820 does not answer, start
    it detached. Node-local only."""
    status, _, _ = fetch("http://127.0.0.1:8820/health", timeout=5)
    if status == 200:
        return "running"
    try:
        subprocess.Popen(
            [sys.executable, os.path.join(HERE, "serve.py")],
            stdout=open(os.path.join(HERE, "serve.log"), "ab"),
            stderr=subprocess.STDOUT, start_new_session=True)
        return "started"
    except Exception as e:
        return f"start failed: {e}"

# ---------------------------------------------------------------- curation
# Curated purpose labels are ANNOTATIONS sourced from filed records
# (domain purposes determination 2026-11-22; service offers of record).
# Anything not curated is DERIVED from the page's own title/heading and
# marked with a dagger.

CURATED_PURPOSE = {
    "index.html": "EOS — the EcOSystem Chat: the ecosystem's public face and intake",
    "ecosystem-chat.html": "EOS — the EcOSystem Chat (surface page)",
    "pricing.html": "Prices of record for the human-facing offers",
    "pricing-dynamic.html": "Pricing page — dynamic variant (annotation: variant of the pricing surface)",
    "pricing-legacy.html": "Pricing page — legacy variant (annotation)",
    "product.html": "Product overview — the GitHub Governance / StegOps line",
    "services.html": "Services overview",
    "what-we-do.html": "What StegVerse does — overview",
    "about.html": "About StegVerse",
    "team.html": "Team / lanes page",
    "domains.html": "The four-domain purposes page (org / com / me / ai)",
    "social.html": "Social links page",
    "verify.html": "Verification explainer — how proofs are checked",
    "vault.html": "Vault / SKAP explainer",
    "node-status.html": "Node status page (static projection)",
    "nodes.html": "Nodes overview",
    "my-kv.html": "MyKV — the member KnowledgeVault face",
    "my-kv-directory.html": "MyKV directory",
    "my-kv-instances.html": "MyKV instances",
    "my-kv-install.html": "MyKV install",
    "my-kv-connected-accounts.html": "MyKV connected accounts",
    "0r10n15/index.html": "0R10N15 protocol hub — the crossing standard",
    "0r10n15-builders/index.html": "0R10N15 builders guide — build a buyer or seller against the crossing schema",
    "data/0r10n15-crossing-schema.json": "The published crossing schema (0R10N15-CROSSING-SCHEMA/1) — the machine-readable crossing contract",
    "data/0r10n15-directory.json": "0R10N15 directory data — the protocol's public directory",
    "support.html": "Support page",
    "roadmap.html": "Roadmap",
    "news-releases.html": "News releases index",
    "papers.html": "Papers index",
    "Papers.html": "Papers index",
    "paper.html": "Paper page",
    "methodology.html": "Methodology",
    "guarantees.html": "Guarantees — what the record does and does not promise",
    "stegverse-llm-console.html": "StegVerse LLM console page",
    "stegwallet.html": "StegWallet page",
    "va-claims-chat.html": "VA claims chat surface",
    "va-claim-assistant-source-grounded.html": "VA claim assistant (source-grounded)",
    "va-disability-claim-guide.html": "VA disability claim guide",
}

CURATED_PRODUCED = {
    "transition-release-index.html": "the release index record",
    "ecosystem-version.html": "the ecosystem version record",
    "transition-self-correction-ledger.html": "the self-correction ledger record",
    "stage6-unified-gate-results.html": "the stage-6 unified gate results record",
}


def sval(src, key):
    """Return (value, stale, anchor, at) for a source key this run."""
    r = src.results.get(key, {})
    if r.get("ok"):
        g = src.last_good.get(key, {})
        return g.get("value"), False, g.get("anchor", ""), g.get("at", "")
    g = src.last_good.get(key)
    if g:
        return g.get("value"), True, g.get("anchor", ""), g.get("at", "")
    return None, False, "", ""


def fmt_delta(base, now):
    if now is None:
        return "not computable this run"
    try:
        d = now - base
        return f"{d:+}" if d != 0 else "±0"
    except Exception:
        return "—"


# ---------------------------------------------------------------- receipts
# Every COMPLETED generation appends exactly one receipt to
# receipts.jsonl: a hash-linked chain over this page's own versions.
# Append-only — the file is never rewritten or truncated, and a failed
# generation appends nothing (the append sits at the end of main(),
# after both outputs are written). Metrics are drawn fresh from this
# run's reads only: a source that did not replay contributes nulls,
# never last-known values.

METRIC_KEYS = [
    "rows_total", "rows_org", "rows_com", "rows_me", "rows_ai",
    "rows_social",
    "chain8374_pairs", "chain8374_entries",
    "chain4_pairs", "chain4_entries",
    "router_pairs",
    "lb_pairs", "lb_entries", "lb_awaiting_deposit",
    "doc_escrow_entries",
    "sandbox_items", "sandbox_awaiting", "sandbox_deliberated",
    "external_crossings",
    "social_publications",
]


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fresh_val(src, key):
    """This run's value for a source, or None if it did not replay."""
    if not src.ok(key):
        return None
    return src.last_good.get(key, {}).get("value")


def build_metrics(src, org_rows, com_rows, me_rows, ai_rows, social_rows):
    chain_v = fresh_val(src, "chain8374")
    c4_v = fresh_val(src, "chain4")
    rtr_v = fresh_val(src, "router")
    lbc_v = fresh_val(src, "lb_chain")
    lbb_v = fresh_val(src, "lb_board")
    de_v = fresh_val(src, "doc_escrow")
    eos_v = fresh_val(src, "sandbox_index")
    soc_v = fresh_val(src, "socials")

    def g(v, k):
        return v.get(k) if isinstance(v, dict) else None

    awaiting = None
    if isinstance(lbb_v, dict) and isinstance(lbb_v.get("states"), dict):
        awaiting = lbb_v["states"].get("AWAITING_DEPOSIT", 0)
    items = eos_v.get("items", []) if isinstance(eos_v, dict) else None
    m = {
        "rows_total": len(org_rows) + len(com_rows) + len(me_rows)
                      + len(ai_rows) + len(social_rows),
        "rows_org": len(org_rows), "rows_com": len(com_rows),
        "rows_me": len(me_rows), "rows_ai": len(ai_rows),
        "rows_social": len(social_rows),
        "chain8374_pairs": g(chain_v, "pairs"),
        "chain8374_entries": g(chain_v, "entries"),
        "chain4_pairs": g(c4_v, "pairs"),
        "chain4_entries": g(c4_v, "entries"),
        "router_pairs": g(rtr_v, "own_pairs"),
        "lb_pairs": g(lbc_v, "pairs"),
        "lb_entries": g(lbc_v, "entries"),
        "lb_awaiting_deposit": awaiting,
        "doc_escrow_entries": g(de_v, "entries"),
        "sandbox_items": len(items) if items is not None else None,
        "sandbox_awaiting": (sum(1 for i in items
                                 if i.get("stage") == "INGRESS_ACCEPTED")
                             if items is not None else None),
        "sandbox_deliberated": (sum(1 for i in items
                                    if i.get("determination"))
                                if items is not None else None),
        "external_crossings": g(chain_v, "external_crossings"),
        "social_publications": g(soc_v, "publications"),
    }
    return {k: m.get(k) for k in METRIC_KEYS}


def load_receipts():
    out = []
    try:
        with open(RECEIPTS_PATH) as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))
    except FileNotFoundError:
        pass
    return out


def append_receipt(started, twin, metrics, verdict):
    prev = load_receipts()
    body = {
        "seq": len(prev) + 1,
        "generated_at": started.astimezone(CT).isoformat(),
        "generated_epoch": int(started.timestamp()),
        "state_hash": sha256_hex(canonical(twin)),
        "metrics": metrics,
        "verdict": verdict,
        "prev_hash": prev[-1]["receipt_hash"] if prev else "GENESIS",
    }
    receipt = dict(body)
    receipt["receipt_hash"] = sha256_hex(canonical(body))
    with open(RECEIPTS_PATH, "a") as f:
        f.write(json.dumps(receipt, sort_keys=True) + "\n")
    return receipt


def replay_receipts(receipts):
    """Recompute every receipt_hash + the prev_hash linkage.
    Returns (ok, checked_count, fail_seq, fail_reason)."""
    prev_hash = "GENESIS"
    for i, r in enumerate(receipts):
        seq = i + 1
        if r.get("seq") != seq:
            return False, i, r.get("seq"), \
                f"seq out of order (expected {seq})"
        if r.get("prev_hash") != prev_hash:
            return False, i, seq, "prev_hash linkage broken"
        body = {k: v for k, v in r.items() if k != "receipt_hash"}
        if sha256_hex(canonical(body)) != r.get("receipt_hash"):
            return False, i, seq, "receipt_hash does not recompute"
        prev_hash = r["receipt_hash"]
    return True, len(receipts), None, ""


def fmt_metric(v):
    return "null" if v is None else str(v)


def fmt_change(a, b):
    if a is None or b is None:
        return "n/a"
    try:
        d = b - a
    except Exception:
        return "n/a"
    if d == 0:
        return "±0"
    return f"{d:+d}" if isinstance(d, int) else f"{d:+g}"


def age_hm(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 3600}h {(seconds % 3600) // 60:02d}m"


def render_receipts(receipts, chain_ok, checked, fail_seq, fail_reason,
                    generated, segments=None):
    h = []
    h.append("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
             "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
             "<title>StegVerse — system-state receipt chain</title>"
             f"<style>{CSS}</style></head><body>")
    h.append("<h1>System-state — receipt chain</h1>")
    h.append(f"<p class=\"sub\">Generated {esc(ct_str(generated))} "
             f"({esc(iso(generated))}) · served to ecosystem nodes at hub.stegverse.org. Every completed "
             "generation of the system-state page appends exactly one "
             "receipt to this hash-linked chain; a failed generation "
             "appends nothing. The chain is append-only.</p>")
    if not receipts:
        h.append("<p class=\"verdict bad\">Receipt chain: EMPTY — no "
                 "completed generation has been receipted yet.</p>")
        h.append("</body></html>")
        return "\n".join(h)
    genesis, latest = receipts[0], receipts[-1]
    if chain_ok:
        h.append(f"<p class=\"verdict ok\">Receipt chain verdict: MATCH "
                 f"{checked}/{len(receipts)} — every receipt_hash "
                 "recomputes and every prev_hash links, recomputed at "
                 "this generation.</p>")
    else:
        h.append(f"<p class=\"verdict bad\">Receipt chain verdict: BROKEN "
                 f"at seq {esc(fail_seq)} — {esc(fail_reason)} "
                 f"({checked} receipt(s) verified before the failure). "
                 "This page cannot verify its own chain, and says so.</p>")
    h.append(f"<p class=\"sub\">Genesis: seq 1 "
             f"({esc(genesis['generated_at'])}) is the first version of "
             "the page receipted under this chain. Earlier versions "
             "predate the chain; their full state vectors were not "
             "retained, and no receipts are fabricated for them.</p>")

    for _card in render_segment_cards(segments):
        h.append(_card)

    def panel(title, window_seconds):
        if window_seconds is None:
            start, truncated = genesis, False
        else:
            cutoff = latest["generated_epoch"] - window_seconds
            cands = [r for r in receipts
                     if r["generated_epoch"] <= cutoff]
            if cands:
                start, truncated = cands[-1], False
            else:
                start, truncated = genesis, True
        label = title
        if truncated:
            age = latest["generated_epoch"] - genesis["generated_epoch"]
            label += f" — window truncated — chain age {age_hm(age)}"
        h.append(f"<h2>{esc(label)}</h2>")
        h.append(f"<p class=\"sub\">Window: {esc(start['generated_at'])} "
                 f"(seq {start['seq']}) → {esc(latest['generated_at'])} "
                 f"(seq {latest['seq']}). Raw change = latest − start, "
                 "over this generation's own metrics; n/a where either "
                 "side is null (source unreachable that run — never "
                 "carried forward).</p>")
        h.append("<table><tr><th>Metric</th><th>Start</th><th>Latest</th>"
                 "<th>Raw change</th></tr>")
        for k in METRIC_KEYS:
            a = (start.get("metrics") or {}).get(k)
            b = (latest.get("metrics") or {}).get(k)
            h.append(f"<tr><td>{esc(k)}</td><td>{esc(fmt_metric(a))}</td>"
                     f"<td>{esc(fmt_metric(b))}</td>"
                     f"<td>{esc(fmt_change(a, b))}</td></tr>")
        h.append("</table>")

    panel("From the first", None)
    panel("Previous 24 hours", 86400)
    panel("Previous hour", 3600)

    h.append("<h2>The chain</h2>")
    h.append("<table><tr><th>Seq</th><th>Generated</th><th>Verdict</th>"
             "<th>State hash</th><th>Prev hash</th><th>Receipt hash</th>"
             "<th>Metrics</th></tr>")
    for r in reversed(receipts):
        prev = r.get("prev_hash") or ""
        prev_disp = "GENESIS" if prev == "GENESIS" else prev[:12] + "…"
        gen = " (genesis)" if r.get("seq") == 1 else ""
        mets = " · ".join(
            f"{k}={fmt_metric((r.get('metrics') or {}).get(k))}"
            for k in METRIC_KEYS)
        h.append(
            f"<tr><td>{r.get('seq')}{gen}</td>"
            f"<td>{esc(r.get('generated_at'))}</td>"
            f"<td>{esc(r.get('verdict'))}</td>"
            f"<td>{esc((r.get('state_hash') or '')[:12])}…</td>"
            f"<td>{esc(prev_disp)}</td>"
            f"<td>{esc((r.get('receipt_hash') or '')[:12])}…</td>"
            f"<td class=\"prov\">{esc(mets)}</td></tr>")
    h.append("</table>")
    h.append("<footer><p>Receipts live in receipts.jsonl beside the page "
             "(append-only). Each receipt binds the SHA-256 of the "
             "canonical serialization of that generation's "
             "system-state.json, the generation's metrics vector and "
             "verdict, and the previous receipt's hash. "
             "<a href=\"system-state.html\">Back to the system-state "
             "page</a>.</p></footer>")
    h.append("</body></html>")
    return "\n".join(h)


# ---------------------------------------------------------------- main

def main():
    started = now_utc()
    baseline = load_json(BASELINE_PATH, {})
    bm = baseline.get("metrics", {})
    internal = set(baseline.get("known_internal_counterparties", []))
    state = load_json(STATE_PATH, {})
    src = Sources(state)

    # ---- gather (each source independent; failures degrade per-row)
    tree_v, tree_stale, tree_anchor, tree_at = (None, False, "", "")
    tree = src_site_tree(src)
    tree_v, tree_stale, tree_anchor, tree_at = sval(src, "site_tree")
    pages = (tree_v or {}).get("pages", {})
    page_meta = src_page_meta(src, pages) if pages else {}
    src_chain_8374(src, internal)
    chain_v, chain_stale, chain_anchor_s, chain_at = sval(src, "chain8374")
    src_chain4(src)
    c4_v, c4_stale, c4_anchor, c4_at = sval(src, "chain4")
    src_router(src)
    rtr_v, rtr_stale, rtr_anchor, rtr_at = sval(src, "router")
    src_mailed(src)
    mail_v, mail_stale, mail_anchor, mail_at = sval(src, "mailed")
    src_legal_briefs(src)
    lbc_v, lbc_stale, lbc_anchor, lbc_at = sval(src, "lb_chain")
    lbb_v, lbb_stale, lbb_anchor, lbb_at = sval(src, "lb_board")
    lbk_v, lbk_stale, lbk_anchor, lbk_at = sval(src, "lb_counsel")
    src_doc_escrow(src)
    de_v, de_stale, de_anchor, de_at = sval(src, "doc_escrow")
    src_socials(src)
    soc_v, soc_stale, soc_anchor, soc_at = sval(src, "socials")
    src_registry(src)
    reg_v, reg_stale, reg_anchor, reg_at = sval(src, "registry")
    src_kv_head(src)
    kv_v, kv_stale, kv_anchor, kv_at = sval(src, "kv_head")
    src_lane_roles(src)
    lr_v, lr_stale, lr_anchor, lr_at = sval(src, "lane_roles")
    src_segments(src)
    seg_v, seg_stale, seg_anchor, seg_at = sval(src, "segments")
    src_discord(src)
    dis_v, dis_stale, dis_anchor, dis_at = sval(src, "discord")
    orgs = src_github_orgs(src)
    src_members(src)
    mem_v, mem_stale, mem_anchor, mem_at = sval(src, "members")
    src_sandbox_index(src)
    eos_v, eos_stale, eos_anchor, eos_at = sval(src, "sandbox_index")
    origin_state = ensure_origin()

    # ---- probes: site pages + hostnames
    site_urls = {p: f"https://stegverse.org/{p}" for p in pages}
    extra_probes = [
        "https://8374.stegverse.org/offer", "https://8374.stegverse.org/health",
        "https://8374.stegverse.org/router/catalog",
        "https://4lph4.stegverse.org/offer", "https://suites.stegverse.org/health",
        "https://0r10n15.stegverse.org/health", "https://skap.stegverse.org/",
        "https://stegverse.com/", "https://socials.stegverse.com/",
        "https://socials.stegverse.com/pricing",
        "https://mailed.stegverse.com/health",
        "https://legal-briefs.stegverse.com/health",
        "https://0r10n15.stegverse.com/", "https://stegverse.me/",
        "https://mykv.stegverse.me/", "https://stegverse.ai/",
        "https://www.linkedin.com/company/stegverse", "https://x.com/StegVerse",
        "https://www.facebook.com/profile.php?id=1286325877906187",
        "https://www.instagram.com/stegverse.ai/",
    ]
    member_hosts = []
    if mem_v:
        member_hosts = [m["hostname"] for m in mem_v.get("members", [])]
    probe_targets = list(site_urls.values()) + extra_probes + \
        [f"https://{h}/" for h in member_hosts]
    probes = probe_urls(sorted(set(probe_targets)))

    def pstat(url):
        s = probes.get(url)
        if s == 200:
            return "ACTIVE"
        if s is None:
            return "UNREACHABLE (probe failed this run)"
        return f"NOT SERVING (HTTP {s})"

    # ---- trajectory (deltas only over sources fresh this run)
    traj = []
    def trow(label, base, value, stale, fmt=str, note=""):
        now = None if (stale or value is None) else value
        traj.append({"label": label, "baseline": fmt(base),
                     "now": (fmt(now) if now is not None else
                             ("STALE — last known " + fmt(value) if value is not None
                              else "UNREACHABLE")),
                     "delta": fmt_delta(base, now) if isinstance(base, (int, float))
                     and isinstance(now, (int, float)) else
                     ("—" if now is not None else "not computable this run"),
                     "note": note})
    trow("External (non-operator) crossings", bm.get("external_crossings"),
         (chain_v or {}).get("external_crossings"), chain_stale)
    trow("8374 receipt pairs", bm.get("pairs_8374"),
         (chain_v or {}).get("pairs"), chain_stale,
         note=(f"anchor {(chain_v or {}).get('anchor','')[:12]}…"
               if (chain_v or {}).get("anchor") else ""))
    trow("4LPH4 receipt pairs (Tron)", bm.get("pairs_4lph4"),
         (c4_v or {}).get("pairs"), c4_stale,
         note=(f"anchor {(c4_v or {}).get('anchor','')[:12]}…"
               if (c4_v or {}).get("anchor") else ""))
    trow("Router external sellers", bm.get("router_external_sellers"),
         (rtr_v or {}).get("external_sellers"), rtr_stale)
    trow("Legal Briefs chain pairs", bm.get("lb_chain_pairs"),
         (lbc_v or {}).get("pairs"), lbc_stale,
         note=(f"anchor {(lbc_v or {}).get('anchor','')[:12]}…"
               if (lbc_v or {}).get("anchor") else ""))
    trow("Banking matters AWAITING_DEPOSIT (LB-000063…073)",
         bm.get("lb_banking_awaiting_deposit"),
         (lbb_v or {}).get("banking_awaiting"), lbb_stale)
    trow("Enrolled counsel (non-specimen)", bm.get("enrolled_counsel"),
         (lbk_v or {}).get("enrolled_nonspecimen"), lbk_stale)
    trow("Doc Escrow chain entries", bm.get("doc_escrow_entries"),
         (de_v or {}).get("entries"), de_stale,
         note=(f"{(de_v or {}).get('deposits','?')} deposits / "
               f"{(de_v or {}).get('releases','?')} releases"
               + (f" · anchor {(de_v or {}).get('anchor','')[:12]}…"
                  if (de_v or {}).get("anchor") else "")))
    trow("Mailed orders", bm.get("mailed_orders"),
         (mail_v or {}).get("orders"), mail_stale)
    trow("Mailed settled (operator matters)", bm.get("mailed_settled_usd"),
         (mail_v or {}).get("settled_usd"), mail_stale,
         fmt=lambda v: f"${v:,.2f}")
    trow("Socials publications (service record)", bm.get("socials_publications"),
         (soc_v or {}).get("publications"), soc_stale)
    trow("Canonical registry generation", bm.get("registry_generation"),
         (reg_v or {}).get("generation"), reg_stale, fmt=lambda v: f"G{v}")
    traj.append({"label": "Receipt-chain segment tail",
                 "baseline": bm.get("segment_tail", "OPEN"),
                 "now": "OPEN — per filed record 2026-11-28; no live probe exists for this state",
                 "delta": "—", "note": "record-sourced, not live-read"})

    # ---- row builders
    def row(name, url, purpose, pkind, active, produced, review_label,
            review_ref, prov, stale=False):
        return {"name": name, "url": url, "purpose": purpose,
                "purpose_kind": pkind, "active": active,
                "produced": produced, "review_label": review_label,
                "review_ref": review_ref, "provenance": prov,
                "stale": stale}

    org_rows, com_rows, me_rows, ai_rows, social_rows = [], [], [], [], []

    # .org — Site repo pages
    for p in sorted(pages):
        url = site_urls[p]
        meta = page_meta.get(p, {})
        if p in CURATED_PURPOSE:
            purpose, pkind = CURATED_PURPOSE[p], "annotation (filed record)"
        elif meta.get("desc"):
            purpose, pkind = meta["desc"], "derived †"
        elif meta.get("title"):
            purpose, pkind = meta["title"], "derived †"
        elif meta.get("heading"):
            purpose, pkind = meta["heading"], "derived †"
        else:
            purpose, pkind = "purpose not readable", "—"
        org_rows.append(row(
            p, url, purpose, pkind, pstat(url),
            CURATED_PRODUCED.get(p, "—"),
            "repo blob (StegVerse-Labs/Site)",
            f"https://github.com/StegVerse-Labs/Site/blob/main/{p}",
            f"blob {pages[p][:12]}… · probed {ct_str(started)}",
            stale=tree_stale))
    # .org — node-served subdomains
    org_rows.append(row(
        "8374.stegverse.org", "https://8374.stegverse.org/offer",
        "Machine-economy crossing endpoint — governed crossings, receipt pair per crossing (Base / USDC, x402)",
        "annotation (filed record)", pstat("https://8374.stegverse.org/offer"),
        (f"{chain_v['pairs']} pairs · {chain_v['settled_pairs']} settled · "
         f"{chain_v['external_crossings']} external" if chain_v else "—"),
        "chain export", "https://8374.stegverse.org/chain/export.ndjson",
        chain_anchor_s or "chain export read", stale=chain_stale))
    org_rows.append(row(
        "8374 router (catalog)", "https://8374.stegverse.org/router/catalog",
        "Seller router over the crossing endpoint — registered sellers, routed crossings",
        "annotation (filed record)", pstat("https://8374.stegverse.org/router/catalog"),
        (f"{rtr_v['sellers']} sellers listed ({', '.join(rtr_v['seller_names'])}) · "
         f"{rtr_v['external_sellers']} external" if rtr_v else "—"),
        "router catalog", "https://8374.stegverse.org/router/catalog",
        rtr_anchor or "catalog read", stale=rtr_stale))
    org_rows.append(row(
        "4lph4.stegverse.org", "https://4lph4.stegverse.org/offer",
        "The 8374 standard on the Tron rail — crossings settled in USDT (TRC-20), transfer-then-present",
        "annotation (filed record)", pstat("https://4lph4.stegverse.org/offer"),
        (f"{c4_v['pairs']} pairs · {c4_v['entries']} entries · anchor "
         f"{(c4_v['anchor'] or '')[:12]}…" if c4_v else "—"),
        "chain4 export", "https://4lph4.stegverse.org/chain4.json",
        c4_anchor or "chain4 read", stale=c4_stale))
    org_rows.append(row(
        "suites.stegverse.org", "https://suites.stegverse.org/",
        "Operational Suites on-ramp — suite delivery and the automated-internship surface",
        "annotation (filed record)", pstat("https://suites.stegverse.org/health"),
        "suite pipeline of record (one external suite delivered: GamerZ Hub GEN 02, $0 collected at census)",
        "suites origin (node-local service)", "suites-page service, this node",
        "fleet record + probe"))
    org_rows.append(row(
        "0r10n15.stegverse.org", "https://0r10n15.stegverse.org/",
        "0R10N15 protocol host — offer / inspect / chain / router catalog in one hop",
        "annotation (filed record)", pstat("https://0r10n15.stegverse.org/health"),
        "protocol index origin (node-local)", "0R10N15 index origin, this node",
        "0r10n15-index service, this node", "fleet record + probe"))
    org_rows.append(row(
        "skap.stegverse.org", "https://skap.stegverse.org/",
        "SKAP Vault deposit door — the one 'Enter Credentials' door; services receive a reference, never the credential",
        "annotation (filed record)", pstat("https://skap.stegverse.org/"),
        "5 sealed references held at census (names only on record)",
        "SKAP vault (node-local service)", "skap vault service, this node",
        "fleet record + probe"))

    # .com
    com_rows.append(row(
        "stegverse.com (apex)", "https://stegverse.com/",
        "StegVerse LLC commercial home — strictly commercial products + StegVerse LLC",
        "annotation (domain purposes, 2026-11-22)", pstat("https://stegverse.com/"),
        "Holding text only — the offers page (GEN 02) is built and staged; its Worker deploy is filed lane work (QUEUE__WORK__DEPLOY_COM_OFFERS_GEN02__01), not yet landed",
        "activation record", "KV: CODEX__DOMAIN_ACTIVATIONS__RECORD__01 (Worker stegverse-purpose-holding-20261122)",
        "live read of apex + filed activation record"))
    com_rows.append(row(
        "socials.stegverse.com", "https://socials.stegverse.com/",
        "StegVerse Socials — the publication service's public record (posts, receipts, pricing)",
        "annotation (filed record)", pstat("https://socials.stegverse.com/"),
        (f"{soc_v['publications']} service publication(s) on record" if soc_v else "—"),
        "socials record (state)", "https://socials.stegverse.com/state",
        soc_anchor or "socials state read", stale=soc_stale))
    com_rows.append(row(
        "socials.stegverse.com/pricing", "https://socials.stegverse.com/pricing",
        "SOCIALS-PRICE-01 — the post-pack price schedule of record",
        "annotation (filed record)", pstat("https://socials.stegverse.com/pricing"),
        "I0 free · I1 5 @ $0.50 · I2 20 @ $0.45 · I3 50 @ $0.37 · I4 500 @ $0.25 per post (prepaid, 90-day)",
        "pricing surface", "https://socials.stegverse.com/pricing",
        "live read"))
    com_rows.append(row(
        "socials.stegverse.com/purchase", "https://socials.stegverse.com/purchase",
        "Pack purchase — public, gated by server-side verified payment on the ecosystem rails (built 2026-11-28)",
        "annotation (filed record)", "ACTIVE (POST route; verified-payment gated)",
        "0 purchases at census; purchase path live-verified FAIL_CLOSED against bogus proofs",
        "socials service (node-local)", "socials-landing service, this node",
        "build record 2026-11-28"))
    com_rows.append(row(
        "mailed.stegverse.com", "https://mailed.stegverse.com/",
        "Mailed — print-and-mail with a receipt pair on every order (StegVerse LLC)",
        "annotation (filed record)", pstat("https://mailed.stegverse.com/health"),
        (f"{mail_v['orders']} orders · {mail_v['settled_orders']} settled · "
         f"${mail_v['settled_usd']:,.2f} settled (operator matters)" if mail_v else "—"),
        "mail chain export", "https://mailed.stegverse.com/chain/export.json",
        mail_anchor or "mail chain read", stale=mail_stale))
    com_rows.append(row(
        "legal-briefs.stegverse.com", "https://legal-briefs.stegverse.com/",
        "Legal Briefs — the evaluation-and-liquidity board: briefs posted, claimed by enrolled counsel, escrowed, graded, receipted",
        "annotation (filed record)", pstat("https://legal-briefs.stegverse.com/health"),
        (f"{lbb_v['matters']} matters: " +
         ", ".join(f"{k} {v}" for k, v in sorted((lbb_v or {}).get('states', {}).items()))
         if lbb_v else "—"),
        "board (computed at request time)", "https://legal-briefs.stegverse.com/board.json",
        lbb_anchor or "board read", stale=lbb_stale))
    com_rows.append(row(
        "legal-briefs chain", "https://legal-briefs.stegverse.com/chain/export.json",
        "Legal Briefs receipt chain — the board's public proof",
        "annotation (filed record)", pstat("https://legal-briefs.stegverse.com/health"),
        (f"{lbc_v['entries']} entries · {lbc_v['pairs']} pairs · anchor "
         f"{(lbc_v['anchor'] or '')[:12]}…" if lbc_v else "—"),
        "chain manifest", "https://legal-briefs.stegverse.com/chain/manifest.json",
        lbc_anchor or "LB manifest read", stale=lbc_stale))
    com_rows.append(row(
        "0r10n15.stegverse.com", "https://0r10n15.stegverse.com/",
        "0R10N15 protocol address on the commercial domain (named by the owner 2026-11-24/26)",
        "annotation (filed record)", pstat("https://0r10n15.stegverse.com/"),
        "linking surface (serves the protocol page)",
        "live read", "https://0r10n15.stegverse.com/",
        "fleet record + probe"))

    # .me
    me_rows.append(row(
        "stegverse.me (apex)", "https://stegverse.me/",
        "KnowledgeVault distribution — cleared public artifacts with provenance; unbound, no records held",
        "annotation (domain purposes, 2026-11-22)", pstat("https://stegverse.me/"),
        "Holding text only ('in activation', 2026-11-22) — no artifacts distributed yet on this face",
        "activation record", "KV: CODEX__DOMAIN_ACTIVATIONS__RECORD__01 (Worker stegverse-purpose-holding-20261122)",
        "live read of apex + filed activation record"))
    me_rows.append(row(
        "mykv.stegverse.me", "https://mykv.stegverse.me/",
        "MyKV front door — served by the namespace origin on this node; currently projects the Socials / namespace record",
        "annotation (filed record)", pstat("https://mykv.stegverse.me/"),
        "front door live; member pages are served per-hostname under .ai (below), not by path here (path probes 404)",
        "namespace origin (node-local service)", "socials-landing / namespace origin, this node (127.0.0.1:8815)",
        "live read + origin state"))

    # .ai
    ai_rows.append(row(
        "stegverse.ai (apex)", "https://stegverse.ai/",
        "StegVerse AI's public face AND the entity address namespace",
        "annotation (domain purposes, 2026-11-22)", pstat("https://stegverse.ai/"),
        "Holding text only ('in activation', 2026-11-22); the namespace below it is live",
        "activation record", "KV: CODEX__DOMAIN_ACTIVATIONS__RECORD__01 (Worker stegverse-purpose-holding-20261122)",
        "live read of apex + filed activation record"))
    if mem_v:
        for m in mem_v.get("members", []):
            h = m["hostname"]
            ai_rows.append(row(
                h, f"https://{h}/",
                f"{m.get('presentation','')} — {m.get('seat_holder','')} ({m.get('kind','')})",
                "annotation (namespace directory of record)",
                pstat(f"https://{h}/"),
                "member page served by the namespace origin" +
                (" · record status PENDING_BINDING (binding serves; record not yet updated)"
                 if m.get("status") == "PENDING_BINDING" else ""),
                "namespace directory", "members.jsonl — namespace origin state, this node",
                mem_anchor or "members read", stale=mem_stale))

    # social & public presence
    social_rows.append(row(
        "LinkedIn — StegVerse company page", "https://www.linkedin.com/company/stegverse",
        "The Socials service's one mounted post route (SKAP-released member token); company presence",
        "annotation (Socials record)", pstat("https://www.linkedin.com/company/stegverse"),
        "1 service publication (RCPT-000001, 2026-11-27, urn:li:share:7531968243817816064) + Legal Briefs GEN 03 / Mailed GEN 02 announcement posts, 2026-11-27 (coordinator acts)",
        "Socials record", "posts.jsonl / receipts — socials-landing state, this node",
        "Socials record + probe"))
    social_rows.append(row(
        "X — @StegVerse", "https://x.com/StegVerse",
        "Public-persona line on X (account created by the owner, 2026-11-26)",
        "annotation (filed record)", pstat("https://x.com/StegVerse"),
        "none via service — NO posting route is built for X (account password sealed in SKAP)",
        "filed record", "SOCIAL-POSTING-001 record (KV)",
        "filed record + probe"))
    guild_invites = {"StegVerse": "https://discord.gg/8Vx3UeEVkG",
                     "8374": "https://discord.gg/83nBFX5W9a"}
    guild_purposes = {
        "StegVerse": "the main StegVerse community server",
        "8374": "the machine-economy crossing community (8374)",
        "4LPH4": "the Tron-rail crossing community (4LPH4)",
        "Escrow": "the escrow services community (Doc / Goal Escrow)",
        "0R10N15 Protocol": "the 0R10N15 protocol community"}
    if dis_v:
        for g in dis_v.get("guilds", []):
            social_rows.append(row(
                f"Discord — {g['name']}", guild_invites.get(g["name"]),
                f"Discord server: {guild_purposes.get(g['name'], 'StegVerse community server')}",
                "annotation (connector read + filed record)",
                "ACTIVE (StegVerse Ops bot is a member)" if dis_v.get("live")
                else "per last guild read (snapshot)",
                "1 post on record in the StegVerse server (POST-000002, 2026-11-27 — one-off coordinator act via the Ops bot, not a service route)"
                if g["name"] == "StegVerse" else "no posts on record",
                "Discord connector (guilds read)",
                f"guild id {g['id']} — custom.discord connector, this node",
                dis_anchor or "guild read", stale=dis_stale or not dis_v.get("live", True)))
    social_rows.append(row(
        "Facebook — StegVerse Page", "https://www.facebook.com/profile.php?id=1286325877906187",
        "StegVerse Facebook Page (Page id 1286325877906187)",
        "annotation (Socials record)", pstat("https://www.facebook.com/profile.php?id=1286325877906187"),
        "POST-000003 (2026-11-27) + the 2026-11-21 announcement post — both one-off coordinator acts, not service routes",
        "Socials record", "posts.jsonl — socials-landing state, this node",
        "Socials record + probe"))
    social_rows.append(row(
        "Instagram — @stegverse.ai", "https://www.instagram.com/stegverse.ai/",
        "StegVerse Instagram presence (@stegverse.ai)",
        "annotation (filed record)", pstat("https://www.instagram.com/stegverse.ai/"),
        "1 announcement post on record (2026-11-21, coordinator act) — no service route",
        "filed record", "memory record 2026-11-21 (announcement posting)",
        "filed record + probe"))
    social_rows.append(row(
        "Threads", None,
        "Threads presence — handle UNVERIFIED: the connector is connected on this node, but no StegVerse handle was found in any record read for this projection",
        "—", "UNVERIFIED",
        "none on record",
        "—", "no record found",
        "searched: Socials record, day records, connector docs"))
    for org, label in (("StegVerse", "GitHub — StegVerse (owner account)"),
                       ("StegVerse-Labs", "GitHub — StegVerse-Labs")):
        ov = orgs.get(org)
        social_rows.append(row(
            label, f"https://github.com/{org}",
            "Public code + coordination presence (repos, issues, the canonical task registry)"
            if org == "StegVerse-Labs" else
            "The owner's GitHub account — ecosystem presence",
            "annotation (filed record)", "ACTIVE",
            (f"{ov['public_repos']} public repos" if ov else "—"),
            "GitHub API (account read)",
            f"https://api.github.com/{'users' if org == 'StegVerse' else 'orgs'}/{org}",
            f"github_{org} read", stale=not src.ok(f"github_{org}")))
    social_rows.append(row(
        "GitHub — coordination issues (StegVerse-Labs/.github)",
        "https://github.com/StegVerse-Labs/.github/issues",
        "The coordination surface of record — queues, pairing notices, the canonical registry",
        "annotation (filed record)", "ACTIVE",
        (f"registry at G{reg_v['generation']} · {reg_v['tasks']} tasks" if reg_v else "—"),
        "canonical registry JSON",
        "https://raw.githubusercontent.com/StegVerse-Labs/.github/main/data/canonical-task-registry.json",
        reg_anchor or "registry read", stale=reg_stale))

    save_json(STATE_PATH, state)
    failed = src.verdict()
    verdict = "MATCH" if not failed else "PARTIAL"
    page = render(started, baseline, traj, org_rows, com_rows, me_rows,
                  ai_rows, social_rows, kv_v, kv_stale, verdict, failed, src)
    with open(OUT, "w") as f:
        f.write(page)
    twin = {"generated_at": iso(started), "generated_at_ct": ct_str(started),
            "projection": "system-state", "verdict": verdict,
            "sources_failed_or_stale": failed,
            "baseline": baseline, "trajectory": traj,
            "sections": {"stegverse.org": org_rows, "stegverse.com": com_rows,
                         "stegverse.me": me_rows, "stegverse.ai": ai_rows,
                         "social": social_rows},
            "kv_head": kv_v,
            "lane_roles": lr_v,
            "segments": seg_v,
            "eos_card": {"endpoint": "http://127.0.0.1:8820 (node-local)",
                         "origin": origin_state,
                         "stale": eos_stale,
                         "read_at": eos_at,
                         "items": (eos_v or {}).get("items", []),
                         "batch": (eos_v or {}).get("batch")}}
    save_json(os.path.join(HERE, "system-state.json"), twin)
    # ---- public view of the twin (view split, option A, landed
    # 2026-11-28): verdict, surface inventory, and chain anchors only.
    # The baseline (Ahead + internal counterparty list), the full
    # trajectory, the KV head listing, and the EOS card stay in the
    # standing-gated full twin.
    traj_pub = [{"label": t["label"], "now": t["now"], "note": t["note"]}
                for t in traj if "anchor" in (t.get("note") or "")]
    public_twin = {"generated_at": twin["generated_at"],
                   "generated_at_ct": twin["generated_at_ct"],
                   "projection": "system-state", "view": "public",
                   "verdict": verdict,
                   "sources_failed_or_stale": failed,
                   "trajectory_anchors": traj_pub,
                   "sections": twin["sections"]}
    save_json(os.path.join(HERE, "system-state-public.json"), public_twin)
    # ---- receipt this version: only a completed generation reaches
    # this line, so a failed generation appends nothing. Then render
    # the receipt-chain page from the chain as it now stands.
    metrics = build_metrics(src, org_rows, com_rows, me_rows, ai_rows,
                            social_rows)
    receipt = append_receipt(started, twin, metrics, verdict)
    public_hash = sha256_hex(canonical(public_twin))
    save_json(os.path.join(HERE, "public-head.json"),
              {"seq": receipt["seq"], "state_hash": receipt["state_hash"],
               "receipt_hash": receipt["receipt_hash"],
               "public_state_hash": public_hash,
               "generated_at": receipt["generated_at"]})
    with open(os.path.join(HERE, "system-state-public.html"), "w") as f:
        f.write(render_public(started, verdict, failed, org_rows, com_rows,
                              me_rows, ai_rows, social_rows, traj_pub,
                              receipt, public_hash))
    receipts = load_receipts()
    cok, checked, fseq, freason = replay_receipts(receipts)
    with open(RECEIPTS_HTML, "w") as f:
        f.write(render_receipts(receipts, cok, checked, fseq, freason,
                                started, seg_v))
    print(f"wrote {OUT} ({len(page)} bytes) verdict={verdict} "
          f"failed={failed} rows org={len(org_rows)} com={len(com_rows)} "
          f"me={len(me_rows)} ai={len(ai_rows)} social={len(social_rows)} "
          f"receipt seq={receipt['seq']} "
          f"hash={receipt['receipt_hash'][:12]} "
          f"chain={'MATCH' if cok else 'BROKEN'} {checked}/{len(receipts)}")


EOS_CARD_HTML = """
<section class="eos-card">
<h2>EOS — the EcOSystem Chat</h2>
<p class="sub">Ask EOS. A submission is filed — unconditionally, no gating
on input — as an ingress item in the Build Lanes Sandbox (SV-011), the
determination chamber, addressed to EOS / Build Lanes deliberation.
Governance binds the deliberation, not the ingress. The card first
verifies the governed receiver path and shows its readiness on its
face; submission is enabled only while the receiver is verified
ready — a dead receiver is shown as one, never hidden behind a
live-looking form. Your message is hashed in this browser before it
is sent, and the receiver must confirm the same hash or the
submission fails closed and nothing is filed.</p>
<p class="sub"><strong>Deliberation cadence:</strong> submissions are
reviewed in batches at lane entry — a lane entering the sandbox takes the
standing batch (all standing items, oldest first), deliberates each, and
files each determination on the item record. With the fleet scheduled, a
lane passes at least once an hour, so a submission is first reviewed
within the hour and its deliberated response returns within two hours.
That bound is a property of lane scheduling, not a promise this page
keeps.</p>
<p class="prov" id="eos-readiness">Receiver readiness: checking the
governed receiver path…</p>
<textarea id="eos-input" placeholder="Type a message for EOS / the Build Lanes…"></textarea>
<br>
<button id="eos-submit" type="button" disabled>Submit to the sandbox</button>
<button id="eos-refresh" type="button">Refresh</button>
<div class="eos-out" id="eos-out">The output window projects this node's
submissions from the sandbox record — state, age, and, once filed, the
determination verbatim. Press Refresh for an aimed read at exactly those
items' current state.</div>
<p class="prov" id="eos-batch"></p>
<p class="prov" id="eos-cadence">Estimated cadence: the live estimate
appears here — computed by the endpoint from the sandbox record
(standing batch depth, cumulative determinations, the trailing-24h
determination rate, and the scheduling bound stated above) — and is
presented again with your submission receipt when you submit.</p>
</section>
<script>
(function(){
  var API = (window.__HUB_BASE__ || ((location.protocol.indexOf('http') === 0) ? '' : 'http://127.0.0.1:8820'));
  var KEY = 'eos_card_items';
  function ids(){ try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch(e){ return []; } }
  function saveIds(v){ try { localStorage.setItem(KEY, JSON.stringify(v)); } catch(e){} }
  function ageStr(s){ if (s == null) return '?';
    if (s < 90) return s + 's';
    if (s < 5400) return Math.round(s/60) + 'm';
    if (s < 172800) return (s/3600).toFixed(1) + 'h';
    return (s/86400).toFixed(1) + 'd'; }
  function esc(s){ var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
  var out = document.getElementById('eos-out');
  var batchEl = document.getElementById('eos-batch');
  var cadEl = document.getElementById('eos-cadence');
  var submitCadence = null;
  function cadenceText(c){
    if (!c) return '';
    var e = c.estimate || {};
    return 'Estimated cadence: ' + c.awaiting + ' awaiting · ' +
      c.deliberated_total + ' deliberated · ' + c.determinations_24h +
      ' determination(s) in the trailing 24h' +
      (c.position ? ' · this submission is #' + c.position +
        ' in the standing batch' : '') +
      ' · estimated window: ' + (e.window || '') +
      ' · basis: ' + (e.basis || '') +
      ' · ' + (e.label || 'estimate from measured cadence, not a promise');
  }
  function render(data){
    var list = ids();
    if (!data.items || !data.items.length){
      out.textContent = list.length ? 'No state read for this node\\'s submissions yet — press Refresh.'
                                    : 'No submissions from this browser yet. Submit a message and its receipt will appear here.';
    } else {
      out.innerHTML = data.items.map(function(it){
        var head = '<div class="eos-item"><span class="eos-stage">' + esc(it.item_id) + ' — ' + esc(it.stage) + '</span>' +
          (it.fixture ? ' (fixture)' : '') +
          ' · age ' + ageStr(it.age_seconds) +
          (it.claimed_by && it.claimed_by.length ? ' · claimed by ' + esc(it.claimed_by.join(', ')) : '') +
          (it.batch_id ? ' · batch ' + esc(it.batch_id) : '');
        var det = '';
        if (it.determination){
          det = '<br>Determination (' + esc(it.determination.disposition || '') + ', ' +
                esc(it.determination.determined_by || '') + ', ' + esc(it.determination.date || '') + '):<br>' +
                esc(it.determination.text);
        }
        return head + det + '</div>';
      }).join('');
    }
    if (data.batch){
      var b = data.batch;
      batchEl.textContent = 'Ingress batch: ' + b.standing_items + ' standing' +
        (b.oldest_standing_age_seconds != null ? ' · oldest standing age ' + ageStr(b.oldest_standing_age_seconds) : '') +
        (b.last_batch_review ? ' · last batch review ' + b.last_batch_review.at + ' by ' + (b.last_batch_review.lane || '?') : ' · no batch review on record yet') +
        ' · read ' + data.read_at;
    }
    if (data.cadence && cadEl){
      var c = data.cadence;
      if (submitCadence && submitCadence.position && !c.position){
        c = Object.assign({}, c, {position: submitCadence.position});
      }
      cadEl.textContent = cadenceText(c);
    }
  }
  function refresh(){
    var list = ids();
    var url = API + '/eos/state' + (list.length ? ('?ids=' + encodeURIComponent(list.join(','))) : '');
    fetch(url).then(function(r){ return r.json(); }).then(render)
      .catch(function(e){ out.textContent = 'EOS endpoint unreachable on this node (127.0.0.1:8820): ' + e; });
  }
  var NL = String.fromCharCode(10);
  function pollReceipt(itemId, tries){
    fetch(API + '/eos/state?ids=' + encodeURIComponent(itemId))
      .then(function(r){ return r.json(); })
      .then(function(d){
        var it = (d.items || [])[0] || {};
        if (it.receipt){
          var rc2 = it.receipt;
          out.textContent = 'Receiver receipt — item ' + it.item_id + ' · state ' + it.stage +
            NL + 'Artifact ' + rc2.artifact + ' (Drive ' + rc2.artifact_drive_id + ', ' + rc2.artifact_bytes + ' bytes, MD5 ' + rc2.artifact_md5 + ')' +
            NL + 'Message SHA-256: ' + rc2.message_sha256 + ' — computed in this browser and confirmed by the receiver.' +
            (it.fee ? NL + 'Filing fee: $' + it.fee.amount_usd + ' — ' + it.fee.status : '') +
            NL + 'Ingress accepted proves filing only — not review and not a determination.';
          refresh();
        } else if (it.stage === 'FAILED_CLOSED'){
          out.textContent = 'Filing FAILED_CLOSED — ' + ((it.failure || {}).failure_code || '') + '. Nothing was charged; resubmitting the same message is safe.';
        } else if (tries > 0){
          setTimeout(function(){ pollReceipt(itemId, tries - 1); }, 10000);
        } else {
          out.textContent = 'Item ' + itemId + ' is still in carriage — press Refresh to read its state.';
          refresh();
        }
      })
      .catch(function(){
        if (tries > 0) setTimeout(function(){ pollReceipt(itemId, tries - 1); }, 10000);
      });
  }
  document.getElementById('eos-refresh').addEventListener('click', function(){ submitCadence = null; refresh(); });
  var readyEl = document.getElementById('eos-readiness');
  var submitBtn = document.getElementById('eos-submit');
  var receiverReady = false;
  function setReadyUI(r){
    if (r && r.ready){
      receiverReady = true;
      submitBtn.disabled = false;
      readyEl.textContent = 'Receiver ready — ' + r.receiver.name +
        ' · verified ' + r.checked_at + ' (' + r.probe_ms + ' ms)' +
        ' · index holds ' + r.index_items + ' items, ' +
        r.standing_eos_items + ' EOS item(s) standing' +
        ' · append writer: ' + r.receiver.append_writer;
    } else {
      receiverReady = false;
      submitBtn.disabled = true;
      var f = (r && r.failure) || {};
      readyEl.textContent = 'Receiver NOT ready — ' +
        (f.failed_predicate || 'the governed receiver path did not answer') +
        (f.required_evidence_or_repair ? ' · repair: ' + f.required_evidence_or_repair : '') +
        ' · checked ' + ((r && r.checked_at) || 'just now') +
        '. Submission is held until the receiver verifies ready.';
    }
  }
  function checkReadiness(){
    var ctl = ('AbortController' in window) ? new AbortController() : null;
    var timer = ctl ? setTimeout(function(){ ctl.abort(); }, 20000) : null;
    fetch(API + '/eos/readiness', ctl ? {signal: ctl.signal} : undefined)
      .then(function(r){ return r.json(); })
      .then(function(r){ if (timer) clearTimeout(timer); setReadyUI(r); })
      .catch(function(e){
        if (timer) clearTimeout(timer);
        receiverReady = false;
        submitBtn.disabled = true;
        readyEl.textContent = 'Receiver NOT ready — the readiness probe itself is unreachable from this page (' + e + '). Submission is held; nothing typed here is filed.';
      });
  }
  function sha256hex(text){
    var enc = new TextEncoder().encode(text);
    return crypto.subtle.digest('SHA-256', enc).then(function(buf){
      var b = new Uint8Array(buf); var s = '';
      for (var i = 0; i < b.length; i++){ s += ('0' + b[i].toString(16)).slice(-2); }
      return s;
    });
  }
  submitBtn.addEventListener('click', function(){
    var ta = document.getElementById('eos-input');
    var msg = ta.value.trim();
    if (!msg){ out.textContent = 'Type a message first.'; return; }
    if (!receiverReady){ out.textContent = 'The receiver is not verified ready — submission is held. See the readiness line above the form.'; return; }
    if (!window.crypto || !crypto.subtle){
      out.textContent = 'This browser cannot compute the local SHA-256 of the message (no Web Crypto in this context), so the submission is held — the act-site hash is part of the receipt.';
      return;
    }
    out.textContent = 'Hashing the message in this browser…';
    sha256hex(msg).then(function(localHash){
      out.textContent = 'Filing the submission at the receiver… (message SHA-256, computed here: ' + localHash + ')';
      return fetch(API + '/eos/submit', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({message: msg, sha256: localHash})})
        .then(function(r){ return r.json().then(function(j){ return {status: r.status, body: j}; }); })
        .then(function(res){
          var rc = res.body;
          if ((res.status !== 200 && res.status !== 202) || rc.error){
            out.textContent = 'Submission NOT filed — ' +
              (rc.failure_code ? rc.failure_code + ': ' + (rc.failed_predicate || '') : (rc.error || 'unknown error')) +
              ' Nothing was written to the receiver.';
            checkReadiness();
            return;
          }
          var list = ids(); list.push(rc.item_id); saveIds(list);
          ta.value = '';
          submitCadence = rc.cadence || null;
          if (rc.cadence && cadEl) cadEl.textContent = cadenceText(rc.cadence);
          out.textContent = 'Hash confirmed at the receiver — item ' + rc.item_id +
            ' accepted; the filing is in carriage. Message SHA-256: ' + rc.message_sha256 +
            ' — the completed receipt lands here when the carriage verifies by readback.';
          pollReceipt(rc.item_id, 40);
        });
    }).catch(function(e){ out.textContent = 'Submission failed (carriage unreachable): ' + e; checkReadiness(); });
  });
  checkReadiness();
  refresh();
})();
</script>
"""


# ---------------------------------------------------------------- needs
# needs.json: what the system needs to develop but cannot make happen
# by its own actuation. Each entry states the exact predicate (why the
# system cannot self-actuate it), what it unlocks, its gate/state, and
# a cost map whose design target is zero net cost to the system
# outside setup and prep — because the need is an enhancement to
# capability that enables revenue, and that revenue prepays the
# service. Data-driven: read fresh each generation. A missing or
# unparseable needs.json renders the section as UNAVAILABLE — the
# honesty rule; the section is never silently omitted.

def load_needs():
    """Return (entries, error); exactly one of the two is not None."""
    try:
        with open(NEEDS_PATH) as f:
            data = json.load(f)
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"
    if not isinstance(data, list):
        return None, "needs.json is not a JSON array"
    for n, e in enumerate(data):
        if not isinstance(e, dict) or not e.get("name"):
            return None, f"needs.json entry {n} is not an object with a name"
    return data, None


def render_needs():
    entries, err = load_needs()
    h = ["<p class=\"sub\">What the system needs to develop but simply "
         "cannot make happen itself. Each need is a state on this "
         "projection, not an ask: the exact predicate that blocks "
         "self-actuation, what it unlocks, and its gate. Each carries a "
         "cost map — how its cost to the system is minimized, with zero "
         "net cost outside setup and prep as the design target, because "
         "the need is an enhancement to capability that enables "
         "revenue, and that revenue prepays the service.</p>"]
    if entries is None:
        h.append("<p class=\"bad\">Needs section UNAVAILABLE — "
                 f"needs.json could not be read this run ({esc(err)}). "
                 "The section is never silently omitted: the needs of "
                 "record are unread this run, not absent.</p>")
        return "\n".join(h)
    h.append("<table><tr><th>Need</th><th>Predicate — why the system "
             "cannot actuate it</th><th>Unlocks</th><th>Gate / state</th>"
             "<th>Cost map</th></tr>")
    for e in entries:
        cm = e.get("cost_map") or {}
        cost = ("Setup: " + esc(cm.get("setup", "—")) +
                "<br>Prep: " + esc(cm.get("prep", "—")) +
                "<br>Ongoing, minimized: " +
                esc(cm.get("ongoing_minimization", "—")) +
                "<br>Prepay: " + esc(cm.get("prepay", "—")))
        h.append(f"<tr><td><strong>{esc(e.get('name'))}</strong></td>"
                 f"<td>{esc(e.get('predicate'))}</td>"
                 f"<td>{esc(e.get('unlocks'))}</td>"
                 f"<td>{esc(e.get('gate_state'))}</td>"
                 f"<td>{cost}</td></tr>")
    h.append("</table>")
    h.append("<p class=\"prov\">Source: needs.json beside this page, "
             "read this run. Entries are added as needs are identified; "
             "a gate's state is updated when the state changes — at "
             "which point the system acts on its own earnings.</p>")
    return "\n".join(h)


def _ct(iso_s):
    if not iso_s:
        return "—"
    try:
        dt = datetime.strptime(str(iso_s)[:19],
                               "%Y-%m-%dT%H:%M:%S").replace(
                                   tzinfo=timezone.utc)
        return ct_str(dt)
    except Exception:
        return str(iso_s)


def render_lane_roles(src):
    """Build Lanes V1 role rows — the Knowledge Chamber row shape
    pointed at the lane record: each row stands on the receipt
    that assigned the role, ages counted in entrances."""
    lr_v, lr_stale, _, _ = sval(src, "lane_roles")
    seg_v, seg_stale, _, _ = sval(src, "segments")
    h = ["<p class=\"sub\">Who last held each Build Lanes V1 "
         "role, what receipt the holding stands on, and how long "
         "ago — ages counted in entrances (attributed lane "
         "filings), the system's own clock, with the timestamp "
         "beside. Derived at generation from the record; nothing "
         "here is a stored label.</p>"]
    if lr_v is None and seg_v is None:
        h.append("<p class=\"bad\">Lane roles UNAVAILABLE — both "
                 "folds failed this run. The section is never "
                 "silently omitted: the roles of record are unread "
                 "this run, not absent.</p>")
        return "\n".join(h)
    h.append("<table><tr><th>Role</th><th>Last holder</th>"
             "<th>Stands on</th><th>When</th><th>Age</th></tr>")
    if seg_v:
        lc, cur = seg_v["last_close"], seg_v["current"]
        h.append(
            f"<tr><td><strong>RECORDER</strong></td>"
            f"<td>{esc(lc.get('filed_by'))}</td>"
            f"<td>{esc(lc.get('close_name'))} — segment "
            f"{esc(lc.get('segment_id'))}, end boundary "
            f"{esc(lc['end']['name'][:64])}…</td>"
            f"<td>{esc(_ct(lc['end']['created']))}</td>"
            f"<td>{cur['files_total']} files accrued in the open "
            f"segment since</td></tr>")
    roles = (lr_v or {}).get("roles", {})
    for role in ("COORDINATOR", "WORKER", "VALIDATOR", "RECORDER"):
        if role == "RECORDER" and seg_v:
            continue
        r = roles.get(role)
        if r:
            h.append(
                f"<tr><td><strong>{role}</strong></td>"
                f"<td>{esc(r['lane'])}</td>"
                f"<td>pairing comment {esc(r['comment_id'])}</td>"
                f"<td>{esc(_ct(r['at']))}</td>"
                f"<td>{r['entrances_since']} entrances since</td></tr>")
        else:
            h.append(
                f"<tr><td><strong>{role}</strong></td>"
                f"<td colspan=\"4\">No explicit holding stated on "
                f"the pairing surface in the folded window — not "
                f"invented here; the holding, if any, stands on "
                f"the KV surface.</td></tr>")
    h.append("</table>")
    if lr_v:
        h.append("<h2>Last run per lane</h2>"
                 "<table><tr><th>Lane</th><th>Last filing</th>"
                 "<th>When</th><th>Filings in window</th>"
                 "<th>Entrances since</th></tr>")
        for ln, v in sorted(lr_v["lanes"].items(),
                            key=lambda kv: kv[1]["at"] or "",
                            reverse=True):
            h.append(
                f"<tr><td><strong>{esc(ln)}</strong></td>"
                f"<td>comment {esc(v['comment_id'])}</td>"
                f"<td>{esc(_ct(v['at']))}</td>"
                f"<td>{v['acts']}</td>"
                f"<td>{v['entrances_since']}</td></tr>")
        h.append("</table>")
        h.append(
            f"<p class=\"prov\">Source: the pairing thread of "
            f"record (StegVerse-Labs/.github #3477), "
            f"{lr_v['comments_total']} comments folded this run, "
            f"{lr_v['attributed']} attributed by explicit lane "
            f"markers (a cycle header or the lane's own signature "
            f"— a comment about a lane is never attributed to "
            f"it), window {esc(_ct(lr_v['window_first']))} → "
            f"{esc(_ct(lr_v['window_last']))}. Roles are as lanes "
            f"stated them in their own Stage 2 selections. The "
            f"RECORDER row stands on the segment close of record, "
            f"read from the Ecosystem KV folder this run.</p>")
    return "\n".join(h)


def render_segment_cards(seg_v):
    """The two segment cards for the receipts page: the most
    recent closed segment (expandable), then the current open
    segment (expandable), with each lane's chain in the open
    segment projected below it."""
    if not seg_v:
        return ["<details class=\"sec\"><summary>Receipt "
                "segments — UNAVAILABLE</summary><p class=\"bad\">"
                "The segment fold failed this run; the chain below "
                "is this page's own generation chain. The lane "
                "chain's segment state is unread this run, not "
                "absent.</p></details>"]
    lc, cur = seg_v["last_close"], seg_v["current"]
    h = []
    h.append("<details class=\"sec\"><summary>Most recent "
             f"segment — {esc(lc.get('segment_id'))} (closed)"
             "</summary>")
    h.append(f"<p class=\"sub\">Filed by {esc(lc.get('filed_by'))} "
             f"as {esc(lc.get('close_name'))}. A segment is "
             f"bounded by two receipts; it stands while its span "
             f"replays under its enumeration rule.</p>")
    h.append("<table><tr><th>Boundary</th><th>Receipt</th>"
             "<th>MD5</th><th>Filed</th></tr>")
    h.append(f"<tr><td>Start (exclusive)</td>"
             f"<td>{esc(lc['start']['name'])}</td>"
             f"<td>{esc(lc['start']['md5'])}</td>"
             f"<td>{esc(_ct(lc['start']['created']))}</td></tr>")
    h.append(f"<tr><td>End (inclusive)</td>"
             f"<td>{esc(lc['end']['name'])}</td>"
             f"<td>{esc(lc['end']['md5'])}</td>"
             f"<td>{esc(_ct(lc['end']['created']))}</td></tr>")
    h.append("</table>")
    h.append(f"<p class=\"prov\">Span: {esc(lc.get('span'))} "
             f"receipts (start-exclusive, end-inclusive) · "
             f"segment fingerprint SHA-256 "
             f"{esc(lc.get('fingerprint'))} · enumeration: "
             f"{esc(lc.get('enumeration_rule'))}</p>")
    h.append("<p class=\"prov\">A lane-level projection of a "
             "closed segment is the recorder's to file with the "
             "close; this close predates the practice, so its "
             "lane breakdown is not reconstructed here. The open "
             "segment below carries the live per-lane projection."
             "</p>")
    h.append("</details>")
    h.append("<details class=\"sec\" open><summary>Current "
             "segment — OPEN (as refreshed)</summary>")
    h.append(f"<p class=\"sub\">Everything filed since the end "
             f"boundary above, folded at this generation. Starts "
             f"at {esc(cur['starts_at'])} · {cur['files_total']} "
             f"files ({cur['other_files']} non-receipt filings) · "
             f"latest {esc(cur['latest_name'])} at "
             f"{esc(_ct(cur['latest_at']))}. Each lane's chain "
             f"in this segment projects below.</p>")
    for ln, e in sorted(cur["lanes"].items(),
                        key=lambda kv: -kv[1]["count"]):
        lat = e["latest"] or {}
        h.append(f"<details><summary>{esc(ln)} — {e['count']} "
                 f"receipts · latest KV__{lat.get('n')} at "
                 f"{esc(_ct(lat.get('at')))}</summary><ol>")
        for r in e["receipts"]:
            h.append(f"<li>{esc(r['name'])} · "
                     f"{esc(_ct(r['at']))}</li>")
        h.append("</ol></details>")
    h.append("</details>")
    return h


# ---------------------------------------------------------------- render

CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:2rem auto;max-width:72rem;padding:0 1rem;color:#111;background:#fff}
h1{font-size:1.5rem;margin-bottom:.2rem} h2{margin-top:2.2rem;border-bottom:2px solid #111;padding-bottom:.3rem}
h3{margin-top:1.4rem;color:#333}
table{border-collapse:collapse;width:100%;font-size:.86rem}
th,td{border:1px solid #ccc;padding:.32rem .5rem;vertical-align:top;text-align:left}
th{background:#f2f2f2}
.sub{color:#555;font-size:.9rem}
.stale{color:#a60;font-weight:600}
.bad{color:#b00;font-weight:600}
.ok{color:#070;font-weight:600}
a{color:#0645ad;text-decoration:none} a:hover{text-decoration:underline}
.prov{color:#666;font-size:.78rem}
footer{margin-top:2.5rem;color:#555;font-size:.85rem;border-top:1px solid #ccc;padding-top:.6rem}
.verdict{font-size:1.05rem;font-weight:700}
.eos-card{border:2px solid #111;border-radius:.5rem;padding:1rem 1.2rem;margin-top:1.6rem;background:var(--hatch-widget-surface,#fafafa)}
.eos-card h2{border:none;margin-top:0}
.eos-card textarea{width:100%;min-height:4.5rem;font:inherit;padding:.5rem;box-sizing:border-box}
.eos-card button{font:inherit;padding:.4rem 1rem;margin:.5rem .5rem .5rem 0;cursor:pointer}
.eos-out{border:1px solid #ccc;background:#fff;padding:.6rem .8rem;min-height:3rem;font-size:.9rem;white-space:pre-wrap}
.eos-item{margin-bottom:.6rem}
.eos-stage{font-weight:700}
details.sec{border:1px solid #ccc;border-radius:.4rem;margin-top:1.2rem;padding:.3rem .9rem .7rem}
details.sec>summary{font-size:1.12rem;font-weight:700;cursor:pointer;padding:.4rem 0;list-style:none}
details.sec>summary::-webkit-details-marker{display:none}
details.sec>summary::before{content:"▸ "}
details.sec[open ]>summary::before{content:"▾ "}
details.sec h2{border:none;margin-top:1rem}
"""


def render_public(started, verdict, failed, org_rows, com_rows, me_rows,
                  ai_rows, social_rows, traj_pub, receipt, public_hash):
    """The public view of the projection (view split, option A, landed
    2026-11-28): verdict, surface inventory, and chain anchors only.
    Trajectory detail, Ahead, Needs, the KV head listing, and the EOS
    card require standing and live only in the full projection.
    Sections render as a list; each expands on tap for review."""
    h = []
    h.append("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
             "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
             "<title>StegVerse — system state (public view)</title>"
             f"<style>{CSS}</style></head><body>")
    h.append("<h1>StegVerse — system state</h1>")
    h.append(f"<p class=\"sub\">Generated {esc(ct_str(started))} "
             f"({esc(iso(started))}) · regenerated hourly on this node · "
             "PUBLIC VIEW — verdict, surface inventory, and chain "
             "anchors. The full projection (trajectory, ahead, needs, "
             "EOS) requires ecosystem standing.</p>")
    if verdict == "MATCH":
        h.append("<p class=\"verdict ok\">Projection verdict: MATCH — every "
                 "source replayed in this run.</p>")
    else:
        h.append("<p class=\"verdict bad\">Projection verdict: PARTIAL — "
                 "sources failed or stale this run: "
                 + esc(", ".join(failed)) +
                 ". Their rows show last-known values marked STALE with the "
                 "original read time, or UNREACHABLE; deltas over them are "
                 "not computed.</p>")
    h.append("<details class=\"sec\" open><summary>Chain anchors</summary>")
    h.append("<table><tr><th>Chain</th><th>Now</th><th>Anchor</th></tr>")
    for t in traj_pub:
        h.append(f"<tr><td>{esc(t['label'])}</td><td>{esc(t['now'])}</td>"
                 f"<td>{esc(t['note'])}</td></tr>")
    h.append("</table></details>")

    def section(title, purpose, rows):
        h.append(f"<details class=\"sec\"><summary>{esc(title)}</summary>"
                 f"<p class=\"sub\">{esc(purpose)}</p>")
        h.append("<table><tr><th>Surface</th><th>Purpose</th><th>Active</th>"
                 "<th>Produced</th><th>Review (source of this projection)</th>"
                 "<th>Provenance</th></tr>")
        for r in rows:
            name = (f"<a href=\"{esc(r['url'])}\">{esc(r['name'])}</a>"
                    if r["url"] else esc(r["name"]))
            review = (f"<a href=\"{esc(r['review_ref'])}\">{esc(r['review_label'])}</a>"
                      if r["review_ref"].startswith("http") else
                      f"{esc(r['review_label'])}: {esc(r['review_ref'])}")
            stale = " <span class=\"stale\">STALE</span>" if r["stale"] else ""
            h.append(
                f"<tr><td>{name}</td><td>{esc(r['purpose'])} "
                f"<span class=\"prov\">[{esc(r['purpose_kind'])}]</span></td>"
                f"<td>{esc(r['active'])}{stale}</td><td>{esc(r['produced'])}</td>"
                f"<td>{review}</td><td class=\"prov\">{esc(r['provenance'])}</td></tr>")
        h.append("</table></details>")

    section("StegVerse.org — StegVerse-Labs R&D",
            "The R&D domain: the Site record (GitHub Pages) plus the "
            "node-served protocol and vault surfaces.", org_rows)
    section("StegVerse.com — strictly commercial products + StegVerse LLC",
            "The commercial domain: the LLC's services and storefronts.",
            com_rows)
    section("StegVerse.me — KV distribution (unbound, no records)",
            "The distribution face: cleared public artifacts with "
            "provenance; material under custody is never distributed here.",
            me_rows)
    section("StegVerse.ai — StegVerse AI's public face + the entity address namespace",
            "The namespace of record: every seated entity's canonical "
            "address.", ai_rows)
    section("Social & public presence",
            "The public-presence surfaces: social platforms, Discord, "
            "GitHub. Produced counts are publications attributable on the "
            "record; platform-native counts are shown only where read live.",
            social_rows)
    h.append(f"<footer><p>Public view of the system-state projection, "
             f"sequence {receipt['seq']}. This view's canonical hash: "
             f"{esc(public_hash[:16])}… · full projection receipt: "
             f"{esc(receipt['receipt_hash'][:16])}… — both verifiable at "
             "/projection/public-head on this origin. The full projection "
             "requires ecosystem standing.</p>"
             "<p><a href=\"receipts.html\">Receipt chain — every version "
             "of this page, receipted</a></p></footer>")
    h.append("</body></html>")
    return "\n".join(h)


def render(started, baseline, traj, org_rows, com_rows, me_rows, ai_rows,
           social_rows, kv_v, kv_stale, verdict, failed, src):
    h = []
    h.append("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
             "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
             "<title>StegVerse — system state</title>"
             f"<style>{CSS}</style></head><body>")
    h.append("<h1>StegVerse — system state</h1>")
    h.append(f"<p class=\"sub\">Generated {esc(ct_str(started))} "
             f"({esc(iso(started))}) · regenerated hourly on this node · "
             "served at hub.stegverse.org — unauthenticated callers receive the public view (verdict, surface inventory, chain anchors); this full projection requires ecosystem standing.</p>")
    h.append("<p>This page is the system's <strong>cross-visibility hub</strong>: "
             "a projection — derived state computed from the related surfaces, "
             "standing only while it replays MATCH against them. It holds no "
             "content of its own. Each entry names the projected surface and, "
             "as its <em>review</em> reference, the exact source the figure was "
             "projected from, so any part of the system can be reviewed at its "
             "actual surface from here. The hub is readable from ecosystem nodes — the operator's own healthy node, the Build Lane nodes, and the nodes of its four domains; "
             "the review references point at the actual surfaces wherever "
             "they live.</p>")
    if verdict == "MATCH":
        h.append("<p class=\"verdict ok\">Projection verdict: MATCH — every "
                 "source replayed in this run.</p>")
    else:
        h.append("<p class=\"verdict bad\">Projection verdict: PARTIAL — "
                 "sources failed or stale this run: "
                 + esc(", ".join(failed)) +
                 ". Their rows show last-known values marked STALE with the "
                 "original read time, or UNREACHABLE; deltas over them are "
                 "not computed.</p>")
    # ---- EOS card (live state comes from the node-local endpoint at view
    # time; the twin carries the generation-time projection)
    h.append(EOS_CARD_HTML)
    # trajectory
    h.append("<details class=\"sec\"><summary>Trajectory — growth past "
             "the measurements</summary>")
    h.append(f"<p class=\"sub\">Baseline: {esc(baseline.get('baseline_label',''))}. "
             "The point of the measurements is the growth past them; each "
             "delta below is computed only over sources that replayed in "
             "this run.</p>")
    h.append("<table><tr><th>Metric</th><th>Baseline 2026-11-28</th>"
             "<th>Now</th><th>Delta</th><th>Note</th></tr>")
    for t in traj:
        h.append(f"<tr><td>{esc(t['label'])}</td><td>{esc(t['baseline'])}</td>"
                 f"<td>{esc(t['now'])}</td><td>{esc(t['delta'])}</td>"
                 f"<td>{esc(t['note'])}</td></tr>")
    h.append("</table>")
    h.append("<h3>Ahead (of record)</h3><ul>")
    for d, what in baseline.get("ahead", []):
        h.append(f"<li><strong>{esc(d)}</strong> — {esc(what)}</li>")
    h.append("</ul></details>")

    def section(title, purpose, rows, extra=""):
        h.append(f"<details class=\"sec\"><summary>{esc(title)}</summary>"
                 f"<p class=\"sub\">{esc(purpose)}</p>")
        h.append("<table><tr><th>Surface</th><th>Purpose</th><th>Active</th>"
                 "<th>Produced</th><th>Review (source of this projection)</th>"
                 "<th>Provenance</th></tr>")
        for r in rows:
            name = (f"<a href=\"{esc(r['url'])}\">{esc(r['name'])}</a>"
                    if r["url"] else esc(r["name"]))
            review = (f"<a href=\"{esc(r['review_ref'])}\">{esc(r['review_label'])}</a>"
                      if r["review_ref"].startswith("http") else
                      f"{esc(r['review_label'])}: {esc(r['review_ref'])}")
            stale = " <span class=\"stale\">STALE</span>" if r["stale"] else ""
            h.append(
                f"<tr><td>{name}</td><td>{esc(r['purpose'])} "
                f"<span class=\"prov\">[{esc(r['purpose_kind'])}]</span></td>"
                f"<td>{esc(r['active'])}{stale}</td><td>{esc(r['produced'])}</td>"
                f"<td>{review}</td><td class=\"prov\">{esc(r['provenance'])}</td></tr>")
        h.append("</table>" + extra + "</details>")

    kv_extra = ""
    if kv_v:
        kb = ["<h3>Latest coordination filings — Ecosystem KV "
              "(coordination folder head)</h3><ul>"]
        for f in kv_v.get("files", []):
            kb.append(f"<li>{esc(f.get('modified'))} — {esc(f.get('name'))}</li>")
        kb.append("</ul><p class=\"prov\">Source: Drive files list on the "
                  "Ecosystem KV coordination folder, read this run"
                  + (" (STALE)" if kv_stale else "") + ".</p>")
        kv_extra = "\n".join(kb)
    section("StegVerse.org — StegVerse-Labs R&D",
            "The R&D domain: the Site record (GitHub Pages) plus the "
            "node-served protocol and vault surfaces.", org_rows,
            extra=kv_extra)
    section("StegVerse.com — strictly commercial products + StegVerse LLC",
            "The commercial domain: the LLC's services and storefronts.",
            com_rows)
    section("StegVerse.me — KV distribution (unbound, no records)",
            "The distribution face: cleared public artifacts with "
            "provenance; material under custody is never distributed here.",
            me_rows)
    section("StegVerse.ai — StegVerse AI's public face + the entity address namespace",
            "The namespace of record: every seated entity's canonical "
            "address.", ai_rows)
    section("Social & public presence",
            "The public-presence surfaces: social platforms, Discord, "
            "GitHub. Produced counts are publications attributable on the "
            "record; platform-native counts are shown only where read live.",
            social_rows)
    # ---- needs: what the system cannot make happen by its own actuation
    h.append("<details class=\"sec\"><summary>Needs — what the system "
             "cannot make happen by its own actuation</summary>"
             + render_needs() + "</details>")
    # ---- Build Lanes V1: roles of record (folded, never stored)
    h.append("<details class=\"sec\" open><summary>Build Lanes V1 "
             "— roles of record</summary>"
             + render_lane_roles(src) + "</details>")
    h.append("<footer><p>How this page is made: a generator on this node "
             "recomputes it hourly from live reads — the Site git tree "
             "(blob-SHA-keyed), the services' public chain exports, boards "
             "and status surfaces, the canonical registry JSON, the "
             "Ecosystem KV folder head, the namespace origin's state, and "
             "the Discord connector's guild read. Curated purpose labels "
             "are annotations sourced from filed records; purposes marked "
             "† are derived from the page's own title/heading. A "
             "machine-readable twin (system-state.json) is written beside "
             "the HTML each run, with the same figures, provenance and "
             "stale markings. Baseline: 2026-11-28 census.</p>"
             "<p><a href=\"receipts.html\">Receipt chain — every version "
             "of this page, receipted</a></p></footer>")
    h.append("</body></html>")
    return "\n".join(h)


if __name__ == "__main__":
    main()
