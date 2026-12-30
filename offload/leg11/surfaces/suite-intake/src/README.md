# Suite Intake + Collection

Queue item **W-4 of REVENUE-PATHS-LANE-BUILDS-001**. stegverse.com
went live with the GEN 02 offers surface, but there was no way for a
buyer to actually take a suite. This service is the collection half:
the offer, the x402-gated order, and the intake record the Build
Lanes fulfill against.

Demand-instantiated node service (systemd socket activation, idle
dismissal), stdlib-only Python, mirroring the proven Socials
purchase path (`~/workspace/socials-landing/`). It holds no keys and
moves no money — payments settle on the existing rails and are
verified here, server-side, against the rails' own chain records.

## Origin

- Loopback `127.0.0.1:8816` (port via `SUITE_INTAKE_PORT`).
- State in `state/` (via `SUITE_INTAKE_STATE`): append-only
  `intake.jsonl` and `consumed_proofs.jsonl`.
- Install: `bash install.sh` (idempotent; installs the demand
  socket + service units only).

## Routes

| Route | Meaning |
|---|---|
| `GET /health` | Liveness: `{status, service, port}`. |
| `GET /offer` | Machine-readable offer (`OFFER__SUITE_INTAKE__01`): Operational Suite **$150.00/mo regular**, **$100.00/mo Student Price** — PRICE SCHEDULE 01, these prices only. First month payable at order. |
| `POST /suite/order` | The order. Body: `{tier: "regular"\|"student", contact: "<buyer contact/address string>", payment_proof: {...}}`. No proof → **402** with the x402 challenge (both rails, tier amount). With a proof → verified, then the intake is recorded and the proof consumed forever. |
| `GET /intakes` | The intake record: count + list. |

## Payment verification

Same discipline as the Socials path (`payment_verify.py`):

- **8374 rail** — the proof names a pair id; the 8374 chain export
  (chain-export service, `http://127.0.0.1:8799/`) must carry an
  EVALUATION/ALLOW pair with a signature-verified payment, a settled
  settlement leg, a settled value covering the tier price, and a
  payer that is not the operator's own specimen identity.
- **4LPH4 rail** — the proof names a Tron txid; the 4LPH4 chain must
  replay MATCH and carry an ALLOW pair whose recorded transfer
  landed at the receptor for at least the tier price in USDT.

Every failure is **FAIL_CLOSED** with the exact predicate in the
six-field grammar (`failure_code`, `failed_predicate`,
`required_evidence_or_repair`, `retry_entrypoint`, `owning_goal`,
`next_attempt`). A caller-asserted payment reference buys nothing.
A verified proof records exactly one intake; a replayed proof is
refused (`PROOF_ALREADY_CONSUMED`).

An order is an **intake**: the first month is collected at order;
fulfillment is the suite build by the Build Lanes against the
intake record.

## Tests

`python3 test_suite_intake.py` — challenge shape, verified-payment
intakes on both rails, replay refusal, wrong-amount refusal,
unsettled / operator-payer / unreachable-rail refusals, six-field
fail-closed predicates, contact-required-consumes-nothing. Chain
reads are mocked; no live rails, no real funds.

## Standing predicate — PUBLIC BINDING

The service is built and armed node-local, exactly the hub pattern.
One predicate stands:

- `failure_code:` **PUBLIC_BINDING_NOT_PLACED**
- `failed_predicate:` a public hostname routes to this origin
  (127.0.0.1:8816) — no public hostname is bound yet
- `required_evidence_or_repair:` a Cloudflare binding for the suite
  intake hostname (tunnel ingress or proxied record) pointing at
  this origin, verified by a public `GET /health` answering 200 and
  a public `GET /offer` serving `OFFER__SUITE_INTAKE__01`
- `retry_entrypoint:` the Cloudflare act on the record of the CODEX
  lane / owner account — the same act class that placed
  hub.stegverse.org and the sibling service bindings
- `owning_goal:` REVENUE-PATHS-LANE-BUILDS-001 (W-4)
- `next_attempt:` on the binding landing, verify the public routes
  and close this predicate; no code change follows the binding
