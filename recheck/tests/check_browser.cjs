// Exercise the actual page canonicalizer on both complete publications.
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');
const {stegCanon, stegRecheck, checkInventory} = require('../recheck.js');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const load = name => JSON.parse(readFileSync(join(__dirname, '..', 'data', name)));
const hash = s => createHash('sha256').update(s).digest('hex');
async function run() {
  const manifest = load('manifest.json');
  const html = readFileSync(join(__dirname, '..', 'index.html'), 'utf8');
  const checked = {};
  for (const chain of checkInventory(manifest)) {
    for (const part of chain.parts) assert(html.includes('href="data/' + part + '"'));
    const rows = chain.parts.flatMap(load);
    const result = await stegRecheck(rows, hash);
    assert.deepEqual(result, {count:chain.entries,head:chain.head,bad:[]});
    checked[chain.name] = rows.length;
    const first = {seq:2,prev:'GENESIS',payload:rows[0].payload};
    const wrong = {...first,hash:hash(stegCanon(first))};
    assert((await stegRecheck([wrong],hash)).bad.length);
    assert((await stegRecheck(rows.slice(1),hash)).bad.length);
  }
  assert.throws(()=>checkInventory({chains:[]}));
  assert.throws(()=>stegCanon(Number.MAX_SAFE_INTEGER + 1));
  await assert.rejects(stegRecheck([],hash));
  manifest.chains[0].parts.splice(2,1);
  assert.throws(()=>checkInventory(manifest));
  console.log(JSON.stringify(checked));
}
run().catch(err => {console.error(err); process.exitCode=1});
