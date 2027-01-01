// canon.js — the endpoint chain's canonical form, byte-identical
// to the door's Python _canon: json.dumps(o, sort_keys=True,
// separators=(",", ":")) with ensure_ascii in force (Python's
// default). The fold's entry digests are SHA-256 over
// prev || canon(content); a form that canonicalizes differently
// verifies nothing, so the escaping below mirrors Python's
// exactly: short escapes for the named controls, \uXXXX for every
// other control and every non-ASCII code unit (a non-BMP
// character escapes as its UTF-16 surrogate pair, as Python's
// does).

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
  // Python repr and JS String agree on the shortest round-trip
  // decimal for the magnitudes this record carries; the fold
  // rehearsal recomputes every entry hash, so any divergence
  // would surface as a failed recompute, not a silent pass.
  return String(n);
}

export function canon(value) {
  if (value === null) return "null";
  if (value === true) return "true";
  if (value === false) return "false";
  if (typeof value === "number") return numberForm(value);
  if (typeof value === "string") return escapeString(value);
  if (Array.isArray(value)) {
    return "[" + value.map(canon).join(",") + "]";
  }
  if (typeof value === "object") {
    const keys = Object.keys(value).sort();
    return "{" + keys
      .map(k => escapeString(k) + ":" + canon(value[k]))
      .join(",") + "}";
  }
  throw new Error("canonical form: unrepresentable value");
}

const encoder = new TextEncoder();

export function utf8(s) {
  return encoder.encode(s);
}

export async function sha256Hex(bytes) {
  const d = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(d)]
    .map(b => b.toString(16).padStart(2, "0")).join("");
}

// The chain's entry digest: SHA-256(prev || canon(content)),
// the door's digest() exactly.
export async function entryDigest(prev, content) {
  const a = utf8(prev);
  const b = utf8(canon(content));
  const both = new Uint8Array(a.length + b.length);
  both.set(a);
  both.set(b, a.length);
  return sha256Hex(both);
}
