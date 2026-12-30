# Lane Reference Door (LANE-REFERENCE-01, 2026-12-11)

The local open-weight model at the StegVerse AI seat — Qwen2.5-Omni-3B
(llama.cpp, broker on 127.0.0.1:8791) — as reference and agent for the
lanes, so volume work stops consuming lane-model budget.

- Public: https://8374.stegverse.org/reference/ask (POST),
  /reference/health, /reference/usage (GET). Loopback: 127.0.0.1:8832.
  Demand-instantiated via lane-reference-door.socket; idle-dismisses.
  Note: send a normal User-Agent — Cloudflare refuses the default
  Python-urllib agent on POST.
- Auth: your Sandbox lane key (same registry). Key form {lane, key} or
  signature form over the payload:
  "STEGVERSE REFERENCE ASK\nlane: <lane>\nkind: <kind>\n---\n<input>"
- Kinds: summarize | extract (instruction = the question) | classify |
  draft | ask. Summarize/extract return SOURCE SPANS with the answer.
- Rules: (1) reference output is a draft — the lane verifies before
  anything enters the record under its name; (2) THE METRIC — wherever
  a response is produced, data the local model supplied is declared in
  the response itself: every door response carries `declaration` and
  `attributed_output` (the declaration line + the output) for direct use.
- Receipts: every ask appends to state/ledger.jsonl (hash chain);
  /reference/usage derives per-lane consumption accounting at query time.
