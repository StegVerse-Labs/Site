/* Offline browser-handler tests. Run with Node.js 18+ and no dependencies. */
const assert = require("node:assert/strict");
const {createHash, webcrypto} = require("node:crypto");
const {readFileSync, existsSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const html = readFileSync(join(__dirname, "index.html"), "utf8");
const baseline = require("./demo-comparison.json");
const nodes = Object.create(null);
for (const [tag, id] of html.matchAll(/<[^>]+ id="([^"]+)"[^>]*>/g))
  nodes[id] = { disabled: tag.includes("disabled") };
const context = vm.createContext({
  crypto: webcrypto, TextEncoder, document: {getElementById: id => nodes[id]}
});
vm.runInContext(html.split("<script>")[1].split("</script>")[0], context);
const {coin, chain, replay, dcac14, demo} = vm.runInContext("({coin, chain, replay, dcac14, demo})", context);
const clone = value => JSON.parse(JSON.stringify(value));
const click = name => nodes["b-" + name].onclick();
const ordered = x => Array.isArray(x) ? x.map(ordered) : x && typeof x === "object" ?
  Object.fromEntries(Object.keys(x).sort().map(k => [k, ordered(x[k])])) : x;
function hash(row, ascii = false) {
  const {hash, ...body} = row;
  let s = JSON.stringify(ordered(body));
  if (ascii) s = s.replace(/[^\x20-\x7e]/g, c => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
  return createHash("sha256").update(s).digest("hex");
}
async function main() {
  assert.deepEqual(clone(dcac14), baseline.dcac14);
  assert.deepEqual(clone(demo), baseline.browser);
  const file = join(__dirname, "../recheck/data/dcac-entries.json");
  if (existsSync(file)) {
    const rows = JSON.parse(readFileSync(file, "utf8"));
    let prev = "GENESIS";
    for (let i = 0; i < 14; ++i) {
      const row = rows[i];
      assert.equal(row.seq, i + 1);
      assert.equal(row.prev, prev);
      assert.equal(row.hash, hash(row, true));
      prev = row.hash;
    }
    assert.equal(prev, dcac14.entry_hash);
    assert.equal(rows[13].payload.digest, dcac14.head);
    assert(rows[13].payload.label.includes("genesis " + dcac14.genesis));
  }
  for (const id of ["genesis", "dist", "use1", "use2", "treasury", "replay"]) {
    assert.equal(nodes["b-" + id].disabled, false);
    await Promise.all([click(id), click(id)]);
  }
  assert.deepEqual(clone({coin, chain}), baseline.browser_fixture);
  for (const row of [...coin.entries, ...chain.entries]) assert.equal(hash(row), row.hash);
  assert.notEqual(coin.entries[0].hash, dcac14.genesis);
  assert.notEqual(coin.entries.at(-1).hash, dcac14.head);
  assert.match(nodes.log.textContent, /Local replay passed/);
  assert.match(nodes.comparison.textContent, /Genesis differs. Head differs./);
  const verify = (c, a) => replay(c, {[chain.name]: {entries: a}});
  assert.equal((await verify(coin.entries, chain.entries)).length, 0);
  for (const [edit, expect] of [
    [(_, a) => { a[0].payload.action = "changed"; }, /action sequence, predecessor or digest/],
    [(_, a) => { a[1].prev = a[1].hash; }, /action sequence, predecessor or digest/],
    [(c, a) => { a[1].payload.actor_avatar = "other"; a[1].hash = hash(a[1]);
      c[3].payload.action_receipt = a[1].hash; }, /action link mismatch/],
    [(c) => { c[3].payload.action_receipt = c[2].payload.action_receipt;
      c[3].payload.action_seq = 0; }, /reused action receipt/],
    [(c) => { c[2].payload.action_chain = "unavailable"; }, /missing action receipt/],
    [(c) => { c[2].payload.action_seq = 77; }, /missing action receipt/],
    [(c) => { c[2].seq = 4; }, /coin sequence, predecessor or digest/],
    [(c) => c.pop(), /incomplete or extra records/],
    [(_, a) => a.pop(), /missing action receipt/],
    [(_, a) => a.push(a[0]), /unreferenced action receipt/]
  ]) {
    const c = clone(coin.entries), a = clone(chain.entries);
    edit(c, a);
    assert.match((await verify(c, a)).join("\n"), expect);
  }
  await click("tamper");
  assert.match(nodes.log.textContent, /copy was rejected/);
  assert.deepEqual(clone({coin, chain}), baseline.browser_fixture);
  console.log(JSON.stringify({
    historical_reference: existsSync(file) ? "DCAC 1–14 checked" : "packaged constants only",
    demo: "PASS", negative_cases: 11, dcac14_equivalence: false, original_replay: null
  }));
}
main().catch(e => {console.error(e); process.exitCode = 1;});
