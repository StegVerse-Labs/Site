const { test } = require("node:test");
const assert = require("node:assert/strict");
const { analyse, WELD_8374 } = require("../interlacing/interlacing.js");

function fixture() {
  const hash = n => n.toString(16).padStart(64, "0");
  const a = [], d = [];
  for (let i = 0; i < 8; i++) {
    const digest = i ? hash(100 + i) : WELD_8374;
    a.push({ seq: 293 + i, hash: hash(200 + i), payload: { digest } });
    d.push({ seq: 2 + i, hash: hash(300 + i), payload: { digest } });
  }
  return [{ entries: a, replay: { verdict: "MATCH" } }, { entries: d },
    { verdict: "MATCH" }, { pairs: 659, entries: 1588, terminal_anchor: hash(500) }];
}

test("historical pin remains a match when the current tip advances", () => {
  const data = fixture();
  const result = analyse(...data);
  assert.equal(result.rows[0].state, "HISTORICAL_PIN_TIP_ADVANCED");
  assert.equal(result.rows[1].state, "PINNING_MATCH");
  assert.equal(result.cross, false);
  data[3].terminal_anchor = WELD_8374;
  assert.equal(analyse(...data).rows[0].state, "PINNING_MATCH_CURRENT");
});

test("mismatch, missing record and unsupported tip drift fail closed", () => {
  const data = fixture();
  data[1].entries[1].payload.digest = "a".repeat(64);
  data[1].entries.splice(2, 1);
  data[3].pairs = 658;
  const result = analyse(...data);
  assert.equal(result.rows[0].state, "UNVERIFIED");
  assert.equal(result.rows[1].state, "DIGEST_MISMATCH");
  assert.equal(result.rows[2].state, "UNVERIFIED");
});

test("structural head references are detected but labels are not treated as links", () => {
  const data = fixture();
  data[0].entries[0].payload.label = data[1].entries.at(-1).hash;
  assert.equal(analyse(...data).cross, false);
  data[0].entries[0].payload.back_reference = data[1].entries.at(-1).hash;
  assert.equal(analyse(...data).cross, true);
});
