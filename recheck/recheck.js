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
    if (!Number.isSafeInteger(v)) throw new Error('non-integer number in record: ' + v);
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
  if (!Array.isArray(entries) || !entries.length) throw new Error('No entries');
  const bad = [];
  let prev = 'GENESIS';
  for (const [index, e] of entries.entries()) {
    if (e.seq !== index + 1) bad.push({ seq: e.seq, why: "unexpected sequence" });
    if (e.prev !== prev) bad.push({ seq: e.seq, why: 'prev link break' });
    const h = await sha256hex(stegCanon({ seq: e.seq, prev: e.prev, payload: e.payload }));
    if (h !== e.hash) bad.push({ seq: e.seq, why: 'hash mismatch' });
    prev = h;
  }
  return { count: entries.length, head: prev, bad };
}
function checkInventory(manifest) {
  const chains = manifest.chains;
  if (!Array.isArray(chains) || chains.length !== 2 ||
      chains[0].name !== 'Anchor chain' || chains[1].name !== 'DCAC') {
    throw new Error('Expected the anchor chain and DCAC');
  }
  for (const [i, c] of chains.entries()) {
    const names = c.parts;
    if (!Number.isSafeInteger(c.entries) || c.entries < 1 ||
        typeof c.head !== 'string' || !/^[0-9a-f]{64}$/.test(c.head) ||
        !Array.isArray(names) || !names.length ||
        (i === 1 && (names.length !== 1 || names[0] !== 'dcac-entries.json')) ||
        (i === 0 && names.some((n,k) => n !== 'ac-part-' + String(k+1).padStart(2,'0') + '.json'))) {
      throw new Error('Invalid chain manifest for ' + c.name);
    }
  }
  return chains;
}
if (typeof module !== 'undefined') module.exports = { stegCanon, stegRecheck, checkInventory };
