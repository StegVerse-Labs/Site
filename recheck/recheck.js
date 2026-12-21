// Canonical JSON, byte-identical to Python json.dumps(sort_keys=True,
// separators=(',',':'), ensure_ascii=True) for the value shapes in the
// chain exports (objects, arrays, strings, integers, booleans, null).
function stegEsc(s) {
  let out = '';
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c === 0x22) out += '\\"';
    else if (c === 0x5c) out += '\\\\';
    else if (c === 0x0a) out += '\\n';
    else if (c === 0x0d) out += '\\r';
    else if (c === 0x09) out += '\\t';
    else if (c === 0x08) out += '\\b';
    else if (c === 0x0c) out += '\\f';
    else if (c < 0x20 || c > 0x7e) out += '\\u' + c.toString(16).padStart(4, '0');
    else out += s[i];
  }
  return out;
}
function stegCanon(v) {
  if (v === null) return 'null';
  if (typeof v === 'boolean') return v ? 'true' : 'false';
  if (typeof v === 'number') {
    if (!Number.isInteger(v)) throw new Error('non-integer number in record: ' + v);
    return String(v);
  }
  if (typeof v === 'string') return '"' + stegEsc(v) + '"';
  if (Array.isArray(v)) return '[' + v.map(stegCanon).join(',') + ']';
  const keys = Object.keys(v).sort();
  return '{' + keys.map(k => '"' + stegEsc(k) + '":' + stegCanon(v[k])).join(',') + '}';
}
// Recompute one chain: every entry hash from {seq, prev, payload}, every
// prev link against the previous entry's hash, first prev must be GENESIS.
// sha256hex: async (string) -> hex digest. Returns {count, head, bad[]}.
async function stegRecheck(entries, sha256hex) {
  const bad = [];
  let prev = 'GENESIS';
  for (const e of entries) {
    if (e.prev !== prev) bad.push({ seq: e.seq, why: 'prev link break' });
    const h = await sha256hex(stegCanon({ seq: e.seq, prev: e.prev, payload: e.payload }));
    if (h !== e.hash) bad.push({ seq: e.seq, why: 'hash mismatch' });
    prev = e.hash;
  }
  return { count: entries.length, head: prev, bad };
}
if (typeof module !== 'undefined') module.exports = { stegCanon, stegRecheck };
