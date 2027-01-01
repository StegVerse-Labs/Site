// anchor-verify.js — the AC verify derivation and the
// stegverse.org data-path export, served at the edge.
//
// Two routes, added 2026-12-31 to cure the split Gemini's
// S1933 cycle named (BLK-01 / BLK-02): the published AC chain
// export was served at ac.stegverse.org/anchor/chain while
// /anchor/verify fell through to a demoted mirror holding an
// older, shorter chain (363 entries against the published
// 369), and stegverse.org/data/ac-chain.json answered 404
// although the export stands published at recheck/data/.
//
// This Worker holds no state and no key. For /anchor/verify it
// fetches the same published export the chain route serves,
// replays it whole — prev linkage from GENESIS and every
// entry's hash recomputed as SHA-256 over the canonical form
// {seq, prev, payload}, the anchor writer's own _entry_hash —
// and returns the verdict as a derivation at access, in the
// mirror service's response shape ({replay, digest, anchors})
// so existing readers see the same form from the canonical
// chain. The digest lookup mirrors the writer's lookup():
// entries whose payload.digest equals the queried digest,
// trimmed and lowercased; the digest is echoed as given.
// For stegverse.org/data/ac-chain.json it serves the same
// export's bytes at the path the record names.
//
// canonJSON below mirrors Python json.dumps(sort_keys=True,
// separators=(",", ":")) with ensure_ascii in force — the
// writer's _canon — in the same form as canon.js in this
// directory: short escapes for the named controls, \uXXXX for
// every other control and every non-ASCII code unit (a non-BMP
// character as its UTF-16 surrogate pair, as Python's does).

const AC_SOURCE = "https://stegverse.org/recheck/data/ac-chain.json";

function escapeString(s) {
  let out = '"';
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c === 0x22) out += '\\"';
    else if (c === 0x5c) out += "\\\\";
    else if (c === 0x08) out += "\\b";
    else if (c === 0x0c) out += "\\f";
    else if (c === 0x0a) out += "\\n";
    else if (c === 0x0d) out += "\\r";
    else if (c === 0x09) out += "\\t";
    else if (c < 0x20 || c >= 0x7f) {
      out += "\\u" + c.toString(16).padStart(4, "0");
    } else out += s[i];
  }
  return out + '"';
}

function numberForm(n) {
  if (!Number.isFinite(n)) {
    throw new Error("canonical form carries no non-finite number");
  }
  if (Number.isInteger(n) && Math.abs(n) < 1e21) return String(n);
  return String(n);
}

function canonJSON(value) {
  if (value === null) return "null";
  if (value === true) return "true";
  if (value === false) return "false";
  if (typeof value === "number") return numberForm(value);
  if (typeof value === "string") return escapeString(value);
  if (Array.isArray(value)) {
    return "[" + value.map(canonJSON).join(",") + "]";
  }
  if (typeof value === "object") {
    const keys = Object.keys(value).sort();
    return "{" + keys.map(
      k => escapeString(k) + ":" + canonJSON(value[k])).join(",") + "}";
  }
  throw new Error("no canonical form for " + typeof value);
}

async function sha256Hex(text) {
  const d = await crypto.subtle.digest(
    "SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)]
    .map(b => b.toString(16).padStart(2, "0")).join("");
}

async function entryHash(e) {
  return sha256Hex(canonJSON(
    { seq: e.seq, prev: e.prev, payload: e.payload }));
}

async function replay(entries) {
  let prev = "GENESIS";
  for (const e of entries) {
    if (e.prev !== prev) {
      return { verdict: "NON_MATCH",
               problem: "prev link broken at seq " + e.seq,
               entries: entries.length, torn_tail: null };
    }
    if (e.hash !== await entryHash(e)) {
      return { verdict: "NON_MATCH",
               problem: "hash mismatch at seq " + e.seq,
               entries: entries.length, torn_tail: null };
    }
    prev = e.hash;
  }
  return { verdict: "MATCH", entries: entries.length,
           terminal_anchor: prev, torn_tail: null };
}

function jsonResponse(doc, status = 200) {
  const h = new Headers();
  h.set("content-type", "application/json");
  h.set("access-control-allow-origin", "*");
  h.set("cache-control", "public, max-age=30");
  return new Response(JSON.stringify(doc), { status, headers: h });
}

async function fetchExport() {
  const res = await fetch(AC_SOURCE,
    { cf: { cacheTtl: 30, cacheEverything: true } });
  if (!res.ok) return null;
  return res;
}

async function handleVerify(url) {
  const res = await fetchExport();
  if (!res) return jsonResponse({ error: "export unavailable" }, 502);
  const doc = await res.json();
  const entries = doc.entries || [];
  const digest = url.searchParams.get("digest") || "";
  const want = digest.trim().toLowerCase();
  const anchors = want
    ? entries.filter(e => e.payload && e.payload.digest === want)
    : [];
  return jsonResponse({
    replay: await replay(entries),
    digest: digest,
    anchors: anchors
  });
}

async function handleDataExport() {
  const res = await fetchExport();
  if (!res) return new Response("export unavailable", { status: 502 });
  const h = new Headers();
  h.set("content-type", "application/json");
  h.set("access-control-allow-origin", "*");
  h.set("cache-control", "public, max-age=30");
  return new Response(res.body, { status: 200, headers: h });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.hostname === "ac.stegverse.org"
        && url.pathname === "/anchor/verify"
        && ["GET", "HEAD"].includes(request.method)) {
      return handleVerify(url);
    }
    if (url.hostname === "stegverse.org"
        && url.pathname === "/data/ac-chain.json"
        && ["GET", "HEAD"].includes(request.method)) {
      return handleDataExport();
    }
    return new Response("not found", { status: 404 });
  }
};
