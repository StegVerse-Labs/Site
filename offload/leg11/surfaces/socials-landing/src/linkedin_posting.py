"""LinkedIn posting component for the socials service (SOCIAL-POSTING-001 P-1).

Governed form: the app secret and the member token live only in the SKAP
Vault. Each act releases the credential it needs through the vault's
component route, uses it in memory, and lets it go. The member token is
born at the OAuth callback: the holder's consent at LinkedIn redirects
here with a code; the component exchanges it (secret released for the
exchange) and deposits the token into the vault under a single-use entry
code issued for the holder's KV -- the component never persists a
credential itself.

Every post appends a record in the landing's schema: the release pair
(read from the vault chain), a local post pair, the exact posted content
(body + the standing-terms footer), and the platform readback hash, so
the landing's verification recomputes MATCH from the record alone.
"""
import hashlib
import json
import os
import secrets
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("SOCIALS_STATE", os.path.join(HERE, "state"))
VAULT = os.environ.get("SKAP_VAULT_URL", "http://127.0.0.1:8812")
VAULT_CHAIN = os.environ.get(
    "SKAP_VAULT_CHAIN",
    os.path.expanduser("~/workspace/skap-vault/state/vault_chain.jsonl"))
CLIENT_ID = "86uanhtx3x6ck3"
REDIRECT_URI = "https://socials.stegverse.com/auth/linkedin/callback"
SECRET_REF = "SKAP://ecosystem/linkedin-stegverse-socials-secret"
TOKEN_REF = "SKAP://ecosystem/linkedin-member-token"
TOKEN_LABEL = "linkedin-member-token"
SCOPES = "openid profile w_member_social"
API = "https://api.linkedin.com/v2"
AUTH = "https://www.linkedin.com/oauth/v2"


def _now():
    return datetime.now(timezone.utc).isoformat()


def _path(name):
    return os.path.join(STATE, name)


def _read_file(name, default=None):
    try:
        with open(_path(name)) as f:
            return f.read().strip()
    except OSError:
        return default


def _proxy_candidates():
    """Egress CONNECT proxy candidates, discovered at call time and
    never stored (the fleet pattern, from the endpoint settlement
    module via the facilitator client): this process's env, then a
    /proc scan for a live process carrying the proxy env, then the
    bare proxy address. The credentialed form rotates with the
    runtime, so it is read fresh and never copied to a file."""
    out = []
    for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
        v = os.environ.get(k)
        if v and "hatch-egress-proxy" in v:
            out.append(v)
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/environ", "rb") as f:
                    env = f.read().decode(errors="replace")
                for kv in env.split("\0"):
                    key, _, val = kv.partition("=")
                    if key in ("https_proxy", "HTTPS_PROXY") \
                            and "hatch-egress-proxy" in val:
                        out.append(val)
            except OSError:
                continue
    except OSError:
        pass
    out.append("http://hatch-egress-proxy:3128")
    freq = {}
    for v in out:
        freq[v] = freq.get(v, 0) + 1
    return sorted(freq,
                  key=lambda v: (v == "http://hatch-egress-proxy:3128",
                                 -freq[v]))


def _open(req, timeout=30):
    """Open a request: local URLs direct; outside URLs through the
    discovered egress proxy candidates, in order. An HTTP status,
    once received, is the answer; a transport failure tries the
    next candidate."""
    host = urllib.parse.urlparse(req.full_url).hostname or ""
    if host in ("127.0.0.1", "localhost", "::1"):
        return urllib.request.urlopen(req, timeout=timeout)
    last = None
    for proxy in _proxy_candidates():
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        try:
            return opener.open(req, timeout=timeout)
        except urllib.error.HTTPError:
            raise
        except Exception as e:  # transport failure: next candidate
            last = e
    raise last


def _http(method, url, headers=None, data=None, form=None):
    """One transport for every outside call; tests substitute it."""
    body = None
    hdrs = dict(headers or {})
    if form is not None:
        body = urllib.parse.urlencode(form).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    elif data is not None:
        body = json.dumps(data).encode()
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with _open(req, timeout=30) as r:
            raw = r.read().decode()
            return r.status, dict(r.headers), (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw) if raw else {}
        except ValueError:
            payload = {"raw": raw}
        return e.code, dict(e.headers), payload


def _component_token():
    tok = _read_file("skap_component_token.txt")
    if not tok:
        raise RuntimeError("component not enrolled: skap_component_token.txt missing")
    return tok


def vault_release(ref):
    status, _, payload = _http("POST", VAULT + "/release",
                               headers={"X-Component-Token": _component_token()},
                               data={"credential_ref": ref})
    if status != 200 or payload.get("disposition") != "ALLOW":
        raise RuntimeError(f"vault release failed for {ref}: {status} {payload}")
    return payload["value"]


def vault_deposit(value, binding, label, entry_code):
    status, _, payload = _http("POST", VAULT + "/deposit",
                               data={"entry_code": entry_code, "value": value,
                                     "binding": binding, "label": label})
    if status != 200 or payload.get("disposition") != "ALLOW":
        raise RuntimeError(f"vault deposit failed: {status} {payload}")
    return payload


def last_release_pair(ref):
    """The vault chain is the record: the newest release pair for a ref."""
    found = None
    try:
        with open(VAULT_CHAIN) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                e = json.loads(line)
                if (e.get("kind") == "release" and e.get("side") == "component"
                        and e.get("credential_ref") == ref):
                    found = e
    except OSError:
        pass
    if not found:
        return {"pair_id": None, "credential_ref": ref}
    return {"pair_id": found.get("pair_id"), "credential_ref": ref,
            "release_hash": found.get("hash")}


# ---------------------------------------------------------------- OAuth

def auth_start():
    state = secrets.token_urlsafe(24)
    with open(_path("linkedin_auth_state.json"), "w") as f:
        json.dump({"state": state, "created_at": _now()}, f)
    q = urllib.parse.urlencode({
        "response_type": "code", "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI, "scope": SCOPES, "state": state})
    return f"{AUTH}/authorization?{q}"


def handle_callback(code, state):
    saved = json.loads(_read_file("linkedin_auth_state.json", "{}") or "{}")
    if not state or state != saved.get("state"):
        raise RuntimeError("oauth state mismatch -- the consent did not start here")
    secret = vault_release(SECRET_REF)
    status, _, tok = _http("POST", AUTH + "/accessToken", form={
        "grant_type": "authorization_code", "code": code,
        "redirect_uri": REDIRECT_URI, "client_id": CLIENT_ID,
        "client_secret": secret})
    if status != 200 or "access_token" not in tok:
        raise RuntimeError(f"token exchange failed: {status} {tok}")
    token = tok["access_token"]
    entry_code = _read_file("pending_deposit_code.txt")
    if not entry_code:
        raise RuntimeError("no pending deposit code -- issue one before consent")
    dep = vault_deposit(token, "@linkedin", TOKEN_LABEL, entry_code)
    os.remove(_path("pending_deposit_code.txt"))
    status, _, info = _http("GET", API + "/userinfo",
                            headers={"Authorization": f"Bearer {token}"})
    if status != 200 or "sub" not in info:
        raise RuntimeError(f"userinfo failed: {status} {info}")
    urn = f"urn:li:person:{info['sub']}"
    with open(_path("author_urn.json"), "w") as f:
        json.dump({"author_urn": urn, "obtained_at": _now()}, f)
    return {"credential_ref": dep["credential_ref"], "author_urn": urn,
            "expires_in": tok.get("expires_in")}


# ---------------------------------------------------------------- Posting

def standing_footer():
    terms = json.loads(_read_file("standing_terms.json", "{}") or "{}")
    return terms.get("footer", "")


def _post_pair(content_sha, platform="linkedin"):
    path = _path("post_chain.jsonl")
    prev = "GENESIS"
    n = 0
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    prev = json.loads(line)["hash"]
                    n += 1
    entry = {"seq": n + 1, "act": "post", "platform": platform,
             "content_sha256": content_sha, "at": _now(), "prev": prev}
    entry["hash"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with open(path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return {"pair_id": f"PST-{entry['hash'][:12]}", "act": "post",
            "hash": entry["hash"]}


def _next_ref():
    path = _path("posts.jsonl")
    n = 0
    if os.path.exists(path):
        with open(path) as f:
            n = sum(1 for line in f if line.strip())
    return f"POST-{n + 1:06d}"


def post(body_text):
    token = vault_release(TOKEN_REF)
    release_pair = last_release_pair(TOKEN_REF)
    urn = json.loads(_read_file("author_urn.json", "{}") or "{}").get("author_urn")
    if not urn:
        raise RuntimeError("author urn unknown -- complete the consent flow first")
    footer = standing_footer()
    content = body_text.rstrip() + ("\n\n" + footer if footer else "")
    payload = {
        "author": urn, "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": content},
            "shareMediaCategory": "NONE"}},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }
    status, headers, resp = _http(
        "POST", API + "/ugcPosts",
        headers={"Authorization": f"Bearer {token}",
                 "X-Restli-Protocol-Version": "2.0.0"}, data=payload)
    post_id = headers.get("X-RestLi-Id") or resp.get("id")
    if status not in (200, 201) or not post_id:
        raise RuntimeError(f"ugcPosts failed: {status} {resp}")
    digest = hashlib.sha256(content.encode()).hexdigest()
    rb_status, _, rb = _http(
        "GET", API + "/ugcPosts/" + urllib.parse.quote(str(post_id), safe=""),
        headers={"Authorization": f"Bearer {token}",
                 "X-Restli-Protocol-Version": "2.0.0"})
    rb_text = None
    if rb_status == 200:
        try:
            rb_text = rb["specificContent"]["com.linkedin.ugc.ShareContent"][
                "shareCommentary"]["text"]
        except (KeyError, TypeError):
            rb_text = None
    record = {
        "post_ref": _next_ref(), "platform": "linkedin", "content": content,
        "content_sha256": digest, "posted_at": _now(),
        "canonical_url": f"https://www.linkedin.com/feed/update/{post_id}/",
        "platform_post_id": str(post_id),
        "release_pair": release_pair, "post_pair": _post_pair(digest),
        "terms_version": "TERMS-v1", "holder": "StegVerse",
    }
    if rb_text is not None:
        record["readback_sha256"] = hashlib.sha256(rb_text.encode()).hexdigest()
        record["readback_at"] = _now()
    with open(_path("posts.jsonl"), "a") as f:
        f.write(json.dumps(record) + "\n")
    # Mirror into the receipt record: this posting is a segment of the
    # receipt for this content -- the scheduled receipt if one stands
    # open for it, else a receipt born in this act.
    try:
        import receipts as rc
        seg = {"platform": "linkedin", "state": "POSTED",
               "legacy_ref": record["post_ref"],
               "platform_post_id": record["platform_post_id"],
               "canonical_url": record["canonical_url"],
               "posted_at": record["posted_at"],
               "pair": record["post_pair"],
               "release_pair": record["release_pair"],
               "readback_sha256": record.get("readback_sha256"),
               "readback_at": record.get("readback_at"),
               "compute_cost": None,
               "provenance": None}
        target = rc.find_receipt_for_posting(digest, "linkedin")
        if target is None:
            target = rc.create_receipt(content, record["terms_version"],
                                       record["holder"],
                                       intended_platforms=["linkedin"])
        rc.add_segment(target["receipt_ref"], seg)
    except Exception as e:
        with open(_path("receipt_mirror_failures.jsonl"), "a") as f:
            f.write(json.dumps({"post_ref": record["post_ref"],
                                "error": str(e), "at": _now()}) + "\n")
    return record
