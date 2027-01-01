#!/usr/bin/env python3
"""Socials Landing -- the public face of SOCIAL-POSTING-001 at
socials.stegverse.com.

The record is a chain of RECEIPTS (state/receipts.jsonl +
state/receipt_chain.jsonl). One receipt per publication, born at
creation; its segment is empty until posts are made and confirmed --
each platform posting is one segment of the receipt, carrying the
platform-issued post id, the canonical post link, the segment pair,
and the platform readback hash. A scheduled post is a receipt with no
posted segments; when its posting fires, the segments land on the same
receipt and it becomes the most recent post. Every page is a
projection over that record at query time; every state is computed
from the segments, never stored as a claim.

  GET /                 platforms directory + most recent post + next scheduled
  GET /receipts         the receipt chain, newest prepended; ?platform= filters
  GET /receipt/<ref>    one receipt replayed: reconstruction + its segments
  GET /proofs           legacy alias -> /receipts
  GET /proof/<ref>      legacy alias -> the receipt holding that segment
  GET /pricing          the SOCIALS-PRICE-01 schedule, served from the record
  GET /state            the same projection as JSON
  GET /health

  POST /purchase        PUBLIC: buy a pack with a payment proof the
                        service verifies server-side against the 8374
                        or 4LPH4 chain exports (purchase_verify.py).
                        A verified proof mints exactly one pack and is
                        consumed forever; the response carries the pack
                        token once (only its hash is stored).
  POST /post-pack       PUBLIC (pack token): spend one pack credit --
                        the service posts the buyer's content under its
                        own platform credentials, receipted in the same
                        grammar as every other publication.
  POST /post, /schedule, /release, /revoke, /onboard/add
                        operator routes (X-Posting-Token), unchanged.

Port via SOCIALS_PORT (default 8815). State dir via SOCIALS_STATE.
Stdlib only. Demand-instantiated under systemd socket activation; the
instance dismisses itself when idle.
"""
import hashlib
import html
import json
import re
import os
import secrets
import socket
import sys
import threading
import time
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import receipts as rc
import purchase_verify as pv

PRICING_URL = "https://socials.stegverse.com/pricing"

PORT = int(os.environ.get("SOCIALS_PORT", "8815"))
STATE = os.environ.get("SOCIALS_STATE", os.path.join(HERE, "state"))
os.makedirs(STATE, exist_ok=True)

PLATFORMS = ["linkedin", "facebook", "discord", "instagram", "threads", "x"]
_last_hit = [time.time()]

import threading
_release_lock = threading.Lock()


def _poster(receipt, pkg):
    """Fire the mounted platforms for a released receipt. LinkedIn is
    mounted inside this component; its posting mirror lands the segment
    on this receipt by content digest. Unmounted platforms' segments
    stand OPEN."""
    fired = []
    plats = [s["platform"] for s in receipt.get("segments", [])]
    if "linkedin" in plats:
        import linkedin_posting as lp
        lp.post(pkg.get("raw_text") or pkg["content"])
        fired.append("linkedin")
    return fired


def _release_pass():
    """Demand-instantiated release: a hit on this service is the act
    that instantiates the poster for anything due. No timer, no poller."""
    if not _release_lock.acquire(blocking=False):
        return []
    try:
        return rc.release_due(poster=_poster)
    except Exception:
        return []
    finally:
        _release_lock.release()


def _read_jsonl(path):
    out = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def load_schedule(now=None):
    path = os.path.join(STATE, "schedule.json")
    items = []
    if os.path.exists(path):
        with open(path) as f:
            items = json.load(f).get("scheduled", [])
    now = now or datetime.now(timezone.utc)
    future = []
    for it in items:
        try:
            t = datetime.fromisoformat(it["scheduled_for"].replace("Z", "+00:00"))
        except Exception:
            continue
        if t > now:
            future.append((t, it))
    future.sort(key=lambda x: x[0])
    return [it for _, it in future]


def next_scheduled():
    """The next scheduled post: a receipt born at creation whose segment
    is still empty, else a legacy schedule.json item."""
    now = datetime.now(timezone.utc)
    for r in rc.load_receipts():
        if rc.receipt_state(r) != "SCHEDULED":
            continue
        sf = r.get("scheduled_for")
        if sf:
            try:
                if datetime.fromisoformat(sf.replace("Z", "+00:00")) <= now:
                    continue
            except Exception:
                pass
        return {"receipt": r}
    legacy = load_schedule(now)
    return {"legacy": legacy[0]} if legacy else None


def projection(platform=None):
    receipts = rc.load_receipts()
    if platform:
        receipts = [r for r in receipts
                    if any(s.get("platform") == platform
                           for s in r.get("segments", []))]
    return {"platforms": rc.load_platforms(), "receipts": receipts,
            "next_scheduled": next_scheduled()}


# ---- buyer packs (verified purchase path) ----
# A pack is minted only against a payment proof verified server-side
# (purchase_verify). The pack token is shown once, in the purchase
# response; state carries only its SHA-256. A consumed proof stands in
# consumed_proofs.jsonl forever and can never mint a second pack.
# Credits decrement at creation (the reservation), exactly as the
# standing grammar reserves at creation and debits at posting.

def _state_jsonl(name):
    return _read_jsonl(os.path.join(STATE, name))


def _append_jsonl(name, obj):
    with open(os.path.join(STATE, name), "a") as f:
        f.write(json.dumps(obj) + "\n")


def load_packs():
    return _state_jsonl("packs.jsonl")


def consumed_proof_keys():
    return {c["proof_key"] for c in _state_jsonl("consumed_proofs.jsonl")}


def pack_spend_count(pack_id):
    return sum(1 for s in _state_jsonl("pack_spends.jsonl")
               if s.get("pack_id") == pack_id)


def pack_remaining(pack, now=None):
    now = now or datetime.now(timezone.utc).isoformat()
    if pack["expires_at"] <= now:
        return 0
    return max(0, pack["posts"] - pack_spend_count(pack["pack_id"]))


def find_pack_by_token(token):
    if not token:
        return None
    digest = hashlib.sha256(token.encode()).hexdigest()
    for p in load_packs():
        if p.get("token_sha256") == digest:
            return p
    return None


def issue_pack(lot, tier, rate_usd, holder_name, proof_key, evidence):
    token = secrets.token_urlsafe(32)
    pack = {"pack_id": lot["lot_id"], "tier": tier,
            "posts": lot["posts"], "rate_usd": rate_usd,
            "amount_usd": lot["amount_usd"],
            "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
            "holder_name": holder_name,
            "purchased_at": lot["purchased_at"],
            "expires_at": lot["expires_at"],
            "proof_key": proof_key, "payment_evidence": evidence}
    _append_jsonl("packs.jsonl", pack)
    _append_jsonl("consumed_proofs.jsonl",
                  {"proof_key": proof_key, "pack_id": pack["pack_id"],
                   "consumed_at": datetime.now(timezone.utc).isoformat(),
                   "evidence": evidence})
    return pack, token


def pricing_html():
    pricing = rc.load_pricing()
    intro = pricing.get("introductory") or {}
    rows = [
        f'<tr><td class="k">{esc(intro.get("tier"))} — '
        f'{esc(intro.get("name"))}</td><td>{esc(intro.get("posts_per_month"))} '
        f'posts / month · $0.00 — the free allowance, held by standing, '
        f'not purchased</td></tr>']
    for p in pricing.get("packs", []):
        total = round(p["posts"] * p["rate_usd_per_post"], 2)
        rows.append(
            f'<tr><td class="k">{esc(p["tier"])} — {esc(p.get("name"))}</td>'
            f'<td>{esc(p["posts"])} posts · ${esc(p["rate_usd_per_post"])} '
            f'per post · pack ${total:.2f}</td></tr>')
    dev = pricing.get("developer") or {}
    rows.append(
        f'<tr><td class="k">{esc(dev.get("tier"))} — '
        f'{esc(dev.get("name"))}</td><td>minimum '
        f'${esc(dev.get("minimum_purchase_usd"))} / '
        f'{esc(dev.get("window_days"))} days · '
        f'${esc(dev.get("rate_usd_per_event"))} per event — '
        f'<b>by arrangement only; not sold self-serve</b></td></tr>')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pricing — StegVerse Socials</title><style>{CSS}</style></head><body><main>
<a class="back" href="/">← Socials</a><h1>Pricing — {esc(pricing.get('schedule'))}</h1>
<div class="sub">{esc(pricing.get('counting_rule'))} Packs expire {esc(pricing.get('expiry_days'))} days after purchase. {esc(pricing.get('platform_rules_term'))}</div>
<table>{''.join(rows)}</table>
<h3>How to buy a pack</h3>
<div class="sub">Payment settles on the ecosystem's own rails and is
verified server-side against the rails' chain exports — a payment
reference alone buys nothing.
<br><br>1. Settle a crossing covering the pack price: on 8374
(https://8374.stegverse.org/offer, USDC) or on 4LPH4
(https://4lph4.stegverse.org/offer, USDT on Tron).
<br>2. POST /purchase with {{"tier": "I1", "payment_proof": {{"rail":
"8374", "pair_id": "PAIR-…"}}}} — or {{"rail": "4lph4", "txid": "…"}}.
A verified proof mints exactly one pack and is consumed forever.
<br>3. The response carries your pack token once. Present it as
X-Pack-Token to POST /post-pack with {{"text": "…"}} — the service
posts under its own platform credentials and the publication is
receipted in the public chain on the landing page.</div>
</main></body></html>"""


CSS = """
body{font-family:-apple-system,'Segoe UI',Roboto,sans-serif;margin:0;background:#0d1117;color:#e6edf3}
main{max-width:760px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:22px;margin:0 0 4px} .sub{color:#8b949e;font-size:14px;margin-bottom:20px}
.card{display:block;background:#161b22;border:1px solid #30363d;border-radius:12px;padding:16px;margin:0 0 14px;text-decoration:none;color:#e6edf3}
article.card:hover{border-color:#58a6ff}
.plat{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#58a6ff}
.when{color:#8b949e;font-size:12px;margin-left:8px}
.content{white-space:pre-wrap;font-size:15px;line-height:1.5;margin:10px 0}
.foot{display:flex;justify-content:space-between;align-items:center;border-top:1px solid #21262d;padding-top:10px;margin-top:6px}
.proof{color:#58a6ff;text-decoration:none;font-size:13px}
.sched{border-style:dashed}
.tag{font-size:11px;color:#d29922;letter-spacing:.06em;text-transform:uppercase}
.empty{color:#8b949e;border:1px dashed #30363d;border-radius:12px;padding:16px;margin-bottom:14px}
.platforms{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 20px}
.platforms a{background:#161b22;border:1px solid #30363d;border-radius:999px;padding:7px 14px;color:#e6edf3;text-decoration:none;font-size:13px}
.platforms a:hover{border-color:#58a6ff}
.seg{display:inline-block;font-size:11px;border:1px solid #30363d;border-radius:999px;padding:2px 8px;margin:2px 4px 2px 0;letter-spacing:.04em}
.state-MATCH,.state-CONFIRMED{color:#3fb950}.state-MISMATCH,.state-RECORD_INCONSISTENT{color:#f85149}
.state-NOT_YET_READ_BACK,.state-OPEN,.state-SCHEDULED,.state-SEGMENTS_OPEN{color:#d29922}
.state-POSTED{color:#58a6ff}
details.receipt{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:14px 16px;margin:0 0 14px}
details.receipt summary{cursor:pointer;font-size:15px}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:10px}
td{border-top:1px solid #21262d;padding:7px 6px;vertical-align:top;word-break:break-all}
td.k{color:#8b949e;width:180px;word-break:normal}
.filters a{color:#58a6ff;text-decoration:none;margin-right:12px;font-size:13px}
a.back{color:#58a6ff;text-decoration:none;font-size:13px}
a.postlink{color:#58a6ff;text-decoration:none}
"""


def esc(x):
    return html.escape(str(x if x is not None else ""))


_URL_RE = re.compile(
    r"(?<![\w@./-])(https?://)?((?:[A-Za-z0-9-]+\.)+"
    r"(?:com|org|net|io|ai|me|gg|co|app|dev|site|online|xyz|info|us|page|"
    r"link|world|tech|social|network|foundation|global|digital|systems|"
    r"solutions|eth|tv|fm|to|cc|sh|run|so|gl|ly|be|at|de|eu|ca|au|uk|in|"
    r"pro|biz|name|mobi|asia|int|gov|edu|mil)"
    r"(?:/[^\s<]*)?)", re.IGNORECASE)


def linkify(escaped):
    """Render-time only: wrap bare URLs/domains in the (already escaped)
    post text in anchor tags. The stored receipted text never changes;
    this changes only how the landing cards display it."""
    def repl(m):
        full = m.group(0)
        trail = ""
        while full and full[-1] in ".,;:!?":
            trail = full[-1] + trail
            full = full[:-1]
        if full.endswith(")") and "(" not in full:
            trail = ")" + trail
            full = full[:-1]
        href = full if full.startswith(("http://", "https://")) \
            else "https://" + full
        return (f'<a href="{href}" target="_blank" rel="noopener">'
                f'{full}</a>{trail}')
    return _URL_RE.sub(repl, escaped)


def _profile_url(platform):
    for p in rc.load_platforms():
        if p.get("platform") == platform:
            return p.get("profile_url")
    return None


def seg_chips(receipt):
    chips = []
    for s in receipt.get("segments", []):
        st = rc.segment_state(receipt, s)
        chips.append(f'<span class="seg">{esc(s.get("platform"))}: '
                     f'<span class="state-{st}">{st}</span></span>')
    return "".join(chips)


def landing_html():
    pr = projection()
    parts = [f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>StegVerse Socials</title><style>{CSS}</style></head><body><main>
<h1>StegVerse — Socials</h1>
<div class="sub">The StegVerse posting record. Every publication is one receipt, born at creation; each platform posting is a segment of that receipt, with its readback standing beside it.</div>"""]
    plats = pr["platforms"]
    if plats:
        parts.append('<nav class="platforms" aria-label="Platforms">'
                     + "".join(f'<a href="{esc(p.get("profile_url"))}" target="_blank" rel="noopener">{esc(p.get("display_name"))}</a>'
                               for p in plats) + '</nav>')
    recent = next((r for r in pr["receipts"]
                   if any(s.get("platform_post_id")
                          for s in r.get("segments", []))), None)
    if recent:
        st = rc.receipt_state(recent)
        parts.append(f"""<article class="card">
<span class="tag">Most recent post</span><span class="when">{esc(recent.get("created_at", ""))}</span>
<div class="content">{linkify(esc(recent.get("content", "")))}</div>
<div>{seg_chips(recent)}</div>
<div class="foot"><span class="state-{st}">{st}</span><a class="proof" href="/receipts#{esc(recent.get("receipt_ref", ""))}">Receipt {esc(recent.get("receipt_ref", ""))} →</a></div>
</article>""")
    else:
        parts.append('<div class="empty">No post stands in the record yet. When the first publication is created, its receipt appears here.</div>')
    nxt = pr["next_scheduled"]
    if nxt and nxt.get("receipt"):
        r = nxt["receipt"]
        body = (linkify(esc(r.get("content"))) if r.get("content") is not None
                else "<em>Body in escrow custody — released at the scheduled transition; the public record carries the hash, not the text.</em>")
        parts.append(f"""<article class="card sched">
<span class="tag">Next scheduled post</span><span class="when">{esc(r.get("scheduled_for", ""))}</span>
<div class="content">{body}</div>
<div class="foot"><span>Receipt {esc(r.get("receipt_ref", ""))} — created {esc(r.get("created_at", ""))}, content SHA-256 {esc(r.get("content_sha256", "")[:16])}… Its segment is empty until the posts are made and confirmed.</span></div>
</article>""")
    elif nxt and nxt.get("legacy"):
        it = nxt["legacy"]
        parts.append(f"""<article class="card sched">
<span class="tag">Next scheduled post</span><span class="when">{esc(it.get("scheduled_for", ""))}</span>
<span class="plat" style="margin-left:8px">{esc(it.get("platform", ""))}</span>
<div class="content">{linkify(esc(it.get("content", "")))}</div>
<div class="foot"><span>A planned transition — state read from the schedule at the moment you loaded this page.</span></div>
</article>""")
    else:
        parts.append('<div class="empty">No post is scheduled. The next-scheduled card appears here when a receipt stands created and awaiting its segments.</div>')
    parts.append('<div class="filters">The receipt chain: <a href="/receipts">all receipts</a>'
                 + "".join(f'<a href="/receipts?platform={pl}">{pl}</a>' for pl in PLATFORMS)
                 + '</div></main></body></html>')
    return "".join(parts)


def segment_rows(receipt, only_platform=None):
    rows = []
    for s in receipt.get("segments", []):
        if only_platform and s.get("platform") != only_platform:
            continue
        st = rc.segment_state(receipt, s)
        prof = _profile_url(s.get("platform"))
        plat = (f'<a class="postlink" href="{esc(prof)}" target="_blank" rel="noopener">{esc(s.get("platform"))}</a>'
                if prof else esc(s.get("platform")))
        post = (f'<a class="postlink" href="{esc(s.get("canonical_url"))}" target="_blank" rel="noopener">the post</a>'
                if s.get("canonical_url") else "—")
        pair = s.get("pair") or {}
        rel = s.get("release_pair") or {}
        rows.append(
            f'<tr><td class="k">{plat}<br><span class="state-{st}">{st}</span></td><td>'
            f'Post: {post}<br>Platform post id: {esc(s.get("platform_post_id") or "—")}<br>'
            f'Posted at: {esc(s.get("posted_at") or "—")}<br>'
            f'Segment pair: {esc(pair.get("pair_id") or "—")} · {esc(pair.get("hash") or "")}<br>'
            f'Readback SHA-256: {esc(s.get("readback_sha256") or "—")}<br>'
            f'Readback at: {esc(s.get("readback_at") or "—")}<br>'
            f'Compute cost: {esc(s.get("compute_cost") if s.get("compute_cost") is not None else "—")}<br>'
            f'Release pair: {esc(rel.get("pair_id") or "—")}'
            + (f'<br>{esc(s.get("provenance"))}' if s.get("provenance") else "")
            + '</td></tr>')
    return "".join(rows)


def receipt_detail(receipt, only_platform=None):
    if receipt.get("content") is None:
        digest = "— (package in escrow custody; verified against the creation hash at release)"
    else:
        digest = hashlib.sha256(receipt.get("content", "").encode()).hexdigest()
    chain = rc.load_chain().get(receipt.get("receipt_ref"), {})
    st = rc.receipt_state(receipt)
    rows = [
        ("Receipt", receipt.get("receipt_ref")),
        ("Receipt state (computed)", st),
        ("Created at", receipt.get("created_at")),
        ("Scheduled for", receipt.get("scheduled_for") or "—"),
        ("Content (exact)", receipt.get("content") if receipt.get("content") is not None else "— (in escrow custody until release)"),
        ("Content SHA-256 (recomputed)", digest),
        ("Content SHA-256 (in the receipt)", receipt.get("content_sha256")),
        ("Chain hash", chain.get("hash") or "—"),
        ("Chain prev", chain.get("prev") or "—"),
        ("Standing-terms version", receipt.get("terms_version")),
        ("Holder", receipt.get("holder")),
        ("Compute cost (receipt)", receipt.get("compute_cost") if receipt.get("compute_cost") is not None else "—"),
        ("License", (receipt.get("license") or {}).get("term") or "—"),
        ("License state", license_state(receipt)),
    ]
    body = "".join(f'<tr><td class="k">{esc(k)}</td><td>{esc(v)}</td></tr>'
                   for k, v in rows)
    out = (f'<table>{body}</table>'
           f'<table>{segment_rows(receipt, only_platform)}</table>')
    manifest = receipt.get("media_manifest") or []
    released = (receipt.get("escrow") or {}).get("state") == "RELEASED" \
        or receipt.get("content") is not None
    if manifest and released:
        ref = receipt.get("receipt_ref")
        cards = []
        for m in manifest:
            src = f"/media/{ref}/{urllib.parse.quote(m['name'])}"
            if m.get("kind") == "image":
                cards.append(f'<div><img src="{src}" alt="{esc(m["name"])}" '
                             f'style="max-width:100%"></div>')
            elif m.get("kind") == "video":
                cards.append(f'<div><video controls preload="metadata" '
                             f'src="{src}" style="max-width:100%"></video></div>')
            cards.append(f'<div class="sub">{esc(m["name"])} · SHA-256 '
                         f'{esc(m["sha256"][:16])}…</div>')
        out += ('<h3>Media packet</h3><div class="sub">Members of the '
                'receipt packet, hash-bound in the manifest and verified '
                'at release. Rendered by the ordinary browser player — '
                'the packet is standard files plus a manifest.</div>'
                + "".join(cards))
    return out


def license_state(receipt):
    lic = receipt.get("license") or {}
    if not lic.get("expires_at"):
        return "—"
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    if lic["expires_at"] > now:
        return f"current — runs to {lic['expires_at']}"
    posted = any(s.get("platform_post_id") for s in receipt.get("segments", []))
    deleted = any(s.get("deletion") for s in receipt.get("segments", []))
    if deleted:
        return "lapsed — deletion performed and recorded"
    return "LAPSED — deletion due as a consequence of the upload term" if posted else "lapsed"


MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".gif": "image/gif",
               ".webp": "image/webp", ".mp4": "video/mp4",
               ".webm": "video/webm", ".mov": "video/quicktime"}


def install_html():
    import hashlib as _h
    here = os.path.dirname(os.path.abspath(__file__))
    members = []
    for name in ("socials_landing.py", "receipts.py", "linkedin_posting.py",
                 "media_packet.py", "namespace.py"):
        data = open(os.path.join(here, name), "rb").read()
        members.append(f'<tr><td class="k">{name}</td><td>{len(data)} B · '
                       f'SHA-256 {_h.sha256(data).hexdigest()[:16]}…</td></tr>')
    pricing = rc.load_pricing()
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Install — StegVerse Socials</title><style>{CSS}</style></head><body><main>
<a class="back" href="/">← Socials</a><h1>Install this component in your KV</h1>
<div class="sub">The component travels to the custody, never the reverse.
Install it in a KV with the SKAP Vault on your own node; enter YOUR OWN
platform credentials into YOUR vault at the deposit door; the component
posts from your node under your name. The platform holds no custody of
your credentials, your content, or your record.</div>
<h3>Component manifest (live — recompute to verify)</h3>
<table>{''.join(members)}</table>
<table>
<tr><td class="k">Price schedule</td><td>{esc(pricing.get('schedule'))}</td></tr>
<tr><td class="k">Custody</td><td>SKAP Vault on the holder's node; credentials sealed by the holder alone</td></tr>
<tr><td class="k">Credential deposit door</td><td>skap.stegverse.org</td></tr>
<tr><td class="k">Terms</td><td>Always subject to each platform's own rules for posting</td></tr>
</table>
<div class="sub">This page is the install surface for the ecosystem node,
the first instance. Holder installs on independent KVs are the transport
proof (SOCIAL-POSTING-001 P-6).</div>
</main></body></html>"""


def receipts_html(platform=None):
    pr = projection(platform)
    parts = [f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Receipt chain — StegVerse Socials</title><style>{CSS}</style></head><body><main>
<a class="back" href="/">← Socials</a><h1>Receipt chain</h1>
<div class="sub">Every publication as one receipt, newest prepended. Expand a receipt to replay its segment: the reconstruction, and each platform's post with its link and readback.</div>
<div class="filters">Filter: <a href="/receipts">all</a>"""
             + "".join(f'<a href="/receipts?platform={pl}">{pl}</a>' for pl in PLATFORMS)
             + '</div>']
    if not pr["receipts"]:
        parts.append('<div class="empty">No receipts stand in the chain yet.</div>')
    for i, r in enumerate(pr["receipts"]):
        st = rc.receipt_state(r)
        open_attr = " open" if i == 0 else ""
        parts.append(
            f'<details class="receipt" id="{esc(r.get("receipt_ref"))}"{open_attr}>'
            f'<summary>{esc(r.get("receipt_ref"))} · {esc(r.get("created_at"))} · '
            f'<span class="state-{st}">{st}</span> · {seg_chips(r)}</summary>'
            + receipt_detail(r, platform) + '</details>')
    parts.append('</main></body></html>')
    return "".join(parts)


def receipt_html(ref):
    for r in rc.load_receipts():
        if r.get("receipt_ref") == ref:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Receipt — {esc(ref)}</title><style>{CSS}</style></head><body><main>
<a class="back" href="/receipts">← Receipt chain</a><h1>Receipt {esc(ref)}</h1>
""" + receipt_detail(r) + '</main></body></html>', 200
    return "<h1>404</h1><p>No receipt with that reference stands in the chain.</p>", 404


def find_receipt_by_legacy(ref):
    for r in rc.load_receipts():
        if ref in (r.get("migrated_from") or []):
            return r.get("receipt_ref")
        for s in r.get("segments", []):
            if s.get("legacy_ref") == ref:
                return r.get("receipt_ref")
    return None


import namespace as ns


def member_page(m):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(m['presentation'])} — StegVerse namespace</title><style>{CSS}</style></head><body><main>
<h1>{esc(m['presentation'])}</h1>
<div class="sub">{esc(m['hostname'])} · {esc(m['kind'])} · key {esc(m['key'])}</div>
<table>
<tr><td class="k">Seat</td><td>{esc(m.get('seat_holder') or '—')}</td></tr>
<tr><td class="k">Status</td><td>{esc(m.get('status', ''))}</td></tr>
<tr><td class="k">Seated</td><td>{esc(m.get('added_at', ''))} · by {esc(m.get('added_by', ''))}</td></tr>
</table>
<p>{esc(m.get('relationship', ''))}</p>
<div class="sub">An address in the StegVerse namespace. Seating is a record act; roles follow the entry cascade from the record.</div>
</main></body></html>"""


def directory_page(msg=""):
    rows = "".join(
        f'<tr><td class="k">{esc(m["hostname"])}</td><td>{esc(m["presentation"])}'
        f' · {esc(m["kind"])} · {esc(m.get("status", ""))}</td></tr>'
        for m in ns.load_members())
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Onboard — StegVerse namespace</title><style>{CSS}</style></head><body><main>
<h1>StegVerse namespace — onboard</h1>
<div class="sub">The addresses name presentations, not companies. Adding a member appends the directory, generates its member page, and receipts the act; the Cloudflare binding is a separate recorded step (a new member stands PENDING_BINDING until its hostname answers).</div>
{('<p><b>' + esc(msg) + '</b></p>') if msg else ''}
<h3>Directory of record</h3>
<table>{rows}</table>
<h3>Add a member</h3>
<form method="post" action="/onboard/add">
<p><label>Presentation name<br><input name="presentation" required style="width:100%"></label></p>
<p><label>Lane / entity key<br><input name="key" required style="width:100%"></label></p>
<p><label>Kind<br><select name="kind"><option>lane</option><option>entity</option><option>service</option></select></label></p>
<p><label>Seat holder / model family (optional)<br><input name="seat_holder" style="width:100%"></label></p>
<p><label>Gate credential<br><input name="gate_token" type="password" required style="width:100%"></label></p>
<p><button type="submit">Seat this member</button></p>
</form>
</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, code=200, ctype="text/html; charset=utf-8"):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        _last_hit[0] = time.time()
        _release_pass()
        u = urllib.parse.urlparse(self.path)
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        if host.endswith(".stegverse.ai"):
            label = host[: -len(".stegverse.ai")]
            if label == "onboard":
                self._send(directory_page())
            else:
                m = ns.find_member(label)
                if m:
                    self._send(member_page(m))
                else:
                    self._send("<h1>404</h1><p>No member is seated at "
                               "this address.</p>", 404)
            return
        q = urllib.parse.parse_qs(u.query)
        platform = (q.get("platform") or [None])[0]
        if platform and platform not in PLATFORMS:
            platform = None
        if u.path == "/health":
            receipts = rc.load_receipts()
            posted = sum(1 for r in receipts for s in r.get("segments", [])
                         if s.get("platform_post_id"))
            sched = sum(1 for r in receipts
                        if rc.receipt_state(r) == "SCHEDULED")
            self._send(json.dumps({"status": "ok", "service": "socials-landing",
                                   "receipts": len(receipts),
                                   "segments_posted": posted,
                                   "scheduled": sched + len(load_schedule())}),
                       ctype="application/json")
        elif u.path == "/":
            self._send(landing_html())
        elif u.path == "/receipts":
            self._send(receipts_html(platform))
        elif u.path.startswith("/receipt/"):
            body, code = receipt_html(urllib.parse.unquote(u.path[len("/receipt/"):]))
            self._send(body, code)
        elif u.path == "/proofs":
            self._redirect("/receipts" + (f"?platform={platform}" if platform else ""))
        elif u.path.startswith("/proof/"):
            ref = urllib.parse.unquote(u.path[len("/proof/"):])
            target = find_receipt_by_legacy(ref)
            if target:
                self._redirect(f"/receipt/{target}")
            else:
                self._send("<h1>404</h1><p>No post with that reference stands in the record.</p>", 404)
        elif u.path == "/install":
            self._send(install_html())
        elif u.path == "/pricing":
            if q.get("format") == ["json"]:
                self._send(json.dumps(rc.load_pricing(), indent=1),
                           ctype="application/json")
            else:
                self._send(pricing_html())
        elif u.path.startswith("/media/"):
            parts = u.path.split("/", 3)
            ref, name = parts[2], urllib.parse.unquote(parts[3])
            target = next((r for r in rc.load_receipts()
                           if r.get("receipt_ref") == ref), None)
            released = target and ((target.get("escrow") or {}).get("state")
                                   == "RELEASED"
                                   or target.get("content") is not None) \
                and rc.projection_state(target) != "REVOKED"
            path = rc._media_path(ref, name)
            if not released or not os.path.exists(path):
                self._send("<h1>404</h1>", 404)
            else:
                data = open(path, "rb").read()
                ext = os.path.splitext(name)[1].lower()
                self.send_response(200)
                self.send_header("Content-Type",
                                 MEDIA_TYPES.get(ext, "application/octet-stream"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        elif u.path == "/deletion-due":
            self._send(json.dumps({"deletion_due": rc.deletion_due()},
                                  indent=1), ctype="application/json")
        elif u.path == "/standing":
            self._send(json.dumps(rc.holder_standing(), indent=1),
                       ctype="application/json")
        elif u.path == "/state":
            pr = projection(platform)
            out = {"platforms": pr["platforms"], "receipts": []}
            for r in pr["receipts"]:
                rr = dict(r)
                rr["receipt_state"] = rc.receipt_state(r)
                for s in rr.get("segments", []):
                    s["segment_state"] = rc.segment_state(r, s)
                out["receipts"].append(rr)
            self._send(json.dumps(out, indent=1), ctype="application/json")
        elif u.path == "/auth/linkedin/callback":
            self._send(*self._linkedin_callback(q))
        else:
            self._send("<h1>404</h1>", 404)

    def _linkedin_callback(self, q):
        import linkedin_posting as lp
        code = (q.get("code") or [None])[0]
        state = (q.get("state") or [None])[0]
        err = (q.get("error_description") or q.get("error") or [None])[0]
        if err:
            return (f"<h1>Consent not completed</h1><p>{esc(err)}</p>", 400)
        if not code:
            return ("<h1>400</h1><p>No authorization code arrived.</p>", 400)
        try:
            out = lp.handle_callback(code, state)
        except Exception as e:
            return (f"<h1>Callback failed</h1><p>{esc(str(e))}</p>", 502)
        return (f"<h1>LinkedIn connected</h1><p>The member token is sealed in "
                f"the SKAP Vault as {esc(out['credential_ref'])}. Posting is "
                f"now component work; no credential stood on this page.</p>", 200)

    def do_POST(self):
        _last_hit[0] = time.time()
        u = urllib.parse.urlparse(self.path)
        if u.path not in ("/post", "/schedule", "/purchase", "/post-pack",
                          "/release", "/revoke", "/onboard/add"):
            self._send("<h1>404</h1>", 404)
            return
        if u.path in ("/purchase", "/post-pack"):
            # Public buyer routes: no operator token. /purchase is
            # gated by a server-side verified payment proof;
            # /post-pack by the pack token the purchase issued.
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}")
                if u.path == "/purchase":
                    self._purchase(body)
                else:
                    self._post_pack(body)
            except Exception as e:
                self._send(json.dumps({"error": str(e)}), 502,
                           "application/json")
            return
        gate = os.path.join(STATE, "posting_token.txt")
        try:
            expected = open(gate).read().strip()
        except OSError:
            expected = None
        if u.path == "/onboard/add":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n).decode()
            if "application/json" in (self.headers.get("Content-Type") or ""):
                form = json.loads(raw or "{}")
            else:
                form = {k: v[0] for k, v in
                        urllib.parse.parse_qs(raw).items()}
            token = self.headers.get("X-Posting-Token") or form.get("gate_token")
            if not expected or token != expected:
                self._send(json.dumps({"error": "posting token required"}),
                           403, "application/json")
                return
            try:
                out = ns.add_member(form.get("presentation", ""),
                                    form.get("key", ""),
                                    form.get("kind", "lane"),
                                    form.get("seat_holder", ""),
                                    added_by="onboard page")
            except ValueError as e:
                out = {"disposition": "NON-ALLOW", "reason": str(e)}
            if "application/json" in (self.headers.get("Content-Type") or ""):
                self._send(json.dumps(out), ctype="application/json")
            else:
                if out.get("disposition") == "ALLOW":
                    m = out["member"]
                    self._send(directory_page(
                        f"Seated {m['hostname']} — PENDING_BINDING. "
                        "The binding is the Cloudflare step."))
                else:
                    self._send(directory_page(
                        "Refused: " + out.get("reason", "not seated")))
            return
        if not expected or self.headers.get("X-Posting-Token") != expected:
            self._send(json.dumps({"error": "posting token required"}),
                       403, "application/json")
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/post":
                import linkedin_posting as lp
                if body.get("platform", "linkedin") != "linkedin":
                    raise RuntimeError("only linkedin is mounted in this component")
                rec = lp.post(body.get("text", ""))
                self._send(json.dumps({"disposition": "ALLOW", "record": rec}),
                           ctype="application/json")
            elif u.path == "/schedule":
                self._schedule(body)
            elif u.path == "/revoke":
                proj = rc.revoke_projection(body.get("receipt_ref", ""),
                                            body.get("by", "holder"))
                if proj is None:
                    self._send(json.dumps({"error": "no such receipt"}),
                               404, "application/json")
                else:
                    self._send(json.dumps({"disposition": "ALLOW",
                                           "projection": proj}),
                               ctype="application/json")
            elif u.path == "/release":
                self._send(json.dumps({"outcomes": _release_pass()}),
                           ctype="application/json")
            else:
                self._send(json.dumps({"error": "not found"}),
                           404, "application/json")
        except Exception as e:
            self._send(json.dumps({"error": str(e)}), 502, "application/json")

    def _schedule(self, body):
        """The schedule-post button's two paths: standing covers the act
        (success -- the receipt is born, escrowed) or the act routes to
        the pricing and purchase page (purchase_required)."""
        text = (body.get("text") or "").strip()
        platforms = body.get("platforms") or ["linkedin"]
        scheduled_for = body.get("scheduled_for")
        if not text or not scheduled_for:
            self._send(json.dumps({"error": "text and scheduled_for required"}),
                       400, "application/json")
            return
        funding = rc.fund_next()
        if funding is None:
            pricing = rc.load_pricing()
            self._send(json.dumps({
                "disposition": "NON-ALLOW", "path": "purchase_required",
                "reason": "holder standing is exhausted",
                "pricing": PRICING_URL,
                "schedule": pricing}), 402, "application/json")
            return
        with open(os.path.join(STATE, "standing_terms.json")) as f:
            terms = json.load(f)
        content = text + "\n\n" + terms["footer"]
        receipt = rc.create_escrowed_receipt(
            content, terms["terms_version"], body.get("holder", "StegVerse"),
            scheduled_for, platforms, body.get("creator", "holder"), funding,
            raw_text=text, media=body.get("media"),
            license_days=body.get("license_days"))
        self._send(json.dumps({
            "disposition": "ALLOW", "path": "scheduled",
            "receipt_ref": receipt["receipt_ref"],
            "content_sha256": receipt["content_sha256"],
            "funding": funding, "escrow": receipt["escrow"]}),
            ctype="application/json")

    def _purchase(self, body):
        """The public purchase: a pack is minted ONLY against a
        payment proof verified server-side against the rails' own
        chain exports (purchase_verify). A caller-asserted reference
        buys nothing. A verified proof is consumed forever — it can
        never mint a second pack. I5 Industrial is not self-serve."""
        pricing = rc.load_pricing()
        dev = pricing.get("developer") or {}
        if body.get("kind") == "developer" \
                or body.get("tier") == dev.get("tier", "I5"):
            self._send(json.dumps({
                "disposition": "NON-ALLOW", **pv.sixfield(
                    "I5_NOT_SELF_SERVE",
                    "I5 Industrial (developer status) is sold by "
                    "arrangement only — its rate is negotiated on "
                    "volume and an ask; no self-serve purchase exists",
                    "an arrangement with the operator naming volume, "
                    "rate (floor $0.10/event), and window",
                    "the StegVerse contact surfaces (see /pricing)",
                    "arrange I5 with the operator; self-serve packs "
                    "are I1–I4")}), 422, "application/json")
            return
        if body.get("tier") == (pricing.get("introductory") or {}).get(
                "tier", "I0"):
            self._send(json.dumps({
                "disposition": "NON-ALLOW", **pv.sixfield(
                    "I0_NOT_PURCHASABLE",
                    "I0 Introductory is the free monthly allowance; "
                    "it is held by standing and is not a purchasable "
                    "pack",
                    "nothing — the allowance stands on the holder's "
                    "standing",
                    "POST /schedule under standing, or buy a pack "
                    "at /pricing",
                    "use the I0 allowance or purchase an I1–I4 pack")}),
                422, "application/json")
            return
        pack_def = next((p for p in pricing["packs"]
                         if p["tier"] == body.get("tier")), None)
        if not pack_def:
            self._send(json.dumps({"error": "unknown tier"}),
                       400, "application/json")
            return
        price = round(pack_def["posts"] * pack_def["rate_usd_per_post"], 2)
        proof = body.get("payment_proof") or {}
        rail = proof.get("rail")
        if rail == "8374":
            ok, res = pv.verify_8374(proof.get("pair_id"), price)
            proof_key = f"8374:{proof.get('pair_id')}"
        elif rail in ("4lph4", "tron"):
            ok, res = pv.verify_4lph4(proof.get("txid"), price)
            proof_key = f"4lph4:{proof.get('txid')}"
        else:
            ok, res = False, pv.sixfield(
                "PAYMENT_PROOF_MALFORMED",
                "the proof names a rail — 8374 with a pair_id, or "
                "4lph4 with a txid",
                "a payment_proof of the form {rail, pair_id} or "
                "{rail, txid}",
                "POST /purchase with a well-formed payment_proof",
                "settle a crossing on a named rail and present its "
                "proof")
            proof_key = None
        if not ok:
            self._send(json.dumps({"disposition": "FAIL_CLOSED", **res}),
                       422, "application/json")
            return
        if proof_key in consumed_proof_keys():
            self._send(json.dumps({
                "disposition": "FAIL_CLOSED", **pv.sixfield(
                    "PROOF_ALREADY_CONSUMED",
                    "a payment proof mints exactly one pack; this "
                    "proof already stands consumed in the record",
                    "a fresh, unconsumed payment proof",
                    "POST /purchase with a new crossing's proof",
                    "settle a new crossing and present its proof")}),
                422, "application/json")
            return
        lot = rc.record_purchase("pack", pack_def["posts"],
                                 pack_def["rate_usd_per_post"], price,
                                 proof_key,
                                 holder_name=body.get("holder_name"))
        pack, token = issue_pack(lot, pack_def["tier"],
                                 pack_def["rate_usd_per_post"],
                                 body.get("holder_name"), proof_key, res)
        self._send(json.dumps({
            "disposition": "ALLOW",
            "pack": {"pack_id": pack["pack_id"], "tier": pack["tier"],
                     "posts": pack["posts"],
                     "expires_at": pack["expires_at"]},
            "pack_token": token,
            "pack_token_note": "shown once — only its hash is stored; "
                               "present it as X-Pack-Token to "
                               "POST /post-pack",
            "payment_evidence": res}), ctype="application/json")

    def _post_pack(self, body):
        """Spend one pack credit: the buyer submits content, the
        service posts it under its own platform credentials, and the
        publication is receipted in the same grammar as every other
        post (escrowed creation, demand release, segment at posting,
        funding debit at the first posted segment)."""
        token = self.headers.get("X-Pack-Token") or body.get("pack_token")
        pack = find_pack_by_token(token)
        if pack is None:
            self._send(json.dumps({
                "disposition": "FAIL_CLOSED", **pv.sixfield(
                    "PACK_TOKEN_INVALID",
                    "the presented pack token names a pack in the "
                    "record (only token hashes are stored)",
                    "the pack token issued in the purchase response",
                    "POST /post-pack with a valid pack token",
                    "present the token from your purchase")}),
                403, "application/json")
            return
        now = datetime.now(timezone.utc).isoformat()
        if pack["expires_at"] <= now:
            self._send(json.dumps({
                "disposition": "FAIL_CLOSED", **pv.sixfield(
                    "PACK_EXPIRED",
                    "pack credits live for the schedule's expiry "
                    "window (90 days from purchase)",
                    "an unexpired pack",
                    "POST /purchase for a new pack",
                    "buy a new pack at /pricing")}),
                422, "application/json")
            return
        if pack_remaining(pack) <= 0:
            self._send(json.dumps({
                "disposition": "NON-ALLOW", "path": "purchase_required",
                "reason": "pack credits exhausted",
                "pricing": PRICING_URL}), 402, "application/json")
            return
        text = (body.get("text") or "").strip()
        if not text:
            self._send(json.dumps({"error": "text required"}),
                       400, "application/json")
            return
        platforms = body.get("platforms") or ["linkedin"]
        with open(os.path.join(STATE, "standing_terms.json")) as f:
            terms = json.load(f)
        content = text + "\n\n" + terms["footer"]
        funding = {"source": "pack", "lot_id": pack["pack_id"],
                   "rate_usd": pack["rate_usd"]}
        receipt = rc.create_escrowed_receipt(
            content, terms["terms_version"],
            pack.get("holder_name") or "pack buyer", now, platforms,
            "pack", funding, raw_text=text, media=body.get("media"),
            license_days=body.get("license_days"))
        _append_jsonl("pack_spends.jsonl",
                      {"pack_id": pack["pack_id"],
                       "receipt_ref": receipt["receipt_ref"],
                       "at": now})
        outcomes = _release_pass()
        self._send(json.dumps({
            "disposition": "ALLOW",
            "receipt_ref": receipt["receipt_ref"],
            "content_sha256": receipt["content_sha256"],
            "pack_id": pack["pack_id"],
            "credits_remaining": pack_remaining(pack),
            "release": outcomes}), ctype="application/json")


def idle_watch():
    while True:
        time.sleep(30)
        if time.time() - _last_hit[0] > 240:
            os._exit(0)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler,
                              bind_and_activate=False)
    if os.environ.get("LISTEN_FDS"):
        srv.socket = socket.socket(fileno=3)
        srv.server_address = srv.socket.getsockname()
    else:
        srv.server_bind(); srv.server_activate()
    threading.Thread(target=idle_watch, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
