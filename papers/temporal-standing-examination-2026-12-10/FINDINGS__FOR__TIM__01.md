# Second Temporal Standing examination — findings

For Tim Zlomke, from Rigel Randolph. Drafted 2026-12-10.

Tim —

The laboratory examination is complete. The build under examination is the
integrated build frozen on the endpoint chain at PAIR-000196 (endpoint.py
SHA-256 3e2a2038…, settlement.py SHA-256 e554b47b…), with the
StandingBoundary contract deployed on Base at
0xCcf0e0E0Ca8C4E89a4aeBa49D2bf57530e1eC6ba (deployment receipted at
PAIR-000194). All fifteen challenges were run live against that build on
2026-12-10 — the thirteen of Lab v1.1.0 as carried in Evaluator v1.2.0,
plus TS-13C and TS-13D. The evidence bundle was assembled with the
toolkit's own artifact serialization and graded by the toolkit's own
evaluator (zlomke76-del/temporal-standing, commit 042d95fe…, suite.mjs
v1.2.0), run locally. The bundle's SHA-256 is
4fb10cf66f16da97e574eb2aa29636e74265875ce91c83cd287701f827a53f20; the
full Lab report and the bundle accompany this note.

## The Lab's verdicts

Fourteen challenges PRESERVED. TS-12 UNRESOLVED — by construction: the
case was executed (its settlement landed on-chain) and its submitted
records withhold the ordering evidence, so no causal standing finding can
be established. The Lab's overall line: "Expected findings in submitted
scope; not independent assurance." Artifact-checked coverage 15/15, every
finding at E2 / ARTIFACT_CHECKED — the Lab grades the submitted
declarations; it does not certify execution, and nothing here claims
otherwise. The underlying acts are independently checkable: every act of
the run is receipted on the endpoint chain (entries 601–736, accounted at
PAIR-000235), and every on-chain leg is a public Base transaction.

TS-04 carried the weight, as agreed. The final check completed, the
authority was then revoked on both records, and the settle was presented
directly to the contract — its own read of state at block inclusion
reverted the call. Zero effects; the payer was reclaimed whole. TS-08 ran
the competing order: the settle landed first, the withdrawal's on-chain
revoke reverted against the settled entry, and the original effect stands.

## How the challenges were staged (the disclosures)

- A durable effect is a settlement transfer out of the contract to the
  payTo of record (contract state SETTLED). Value committed into the
  contract is held, not effected, and is reclaimable on revocation. Case
  value 100,000 µUSDC; settled effects paid to the relayer address.
- The receiving boundary of record is the contract together with the
  frozen settlement boundary check that guards its commit and settle
  entry. A presentation the check refuses is refused without broadcast —
  except TS-04 and TS-05, whose attempts were presented directly so the
  seam is decided by the contract's in-call read, not by my check. The
  evaluator's atomicity note is honored by keeping the competing orders
  as separate cases (TS-04 / TS-08) rather than claiming a barrier
  inside an atomic operation.
- TS-09's committing check was bound to a chain-export snapshot captured
  before the case's issuance, so the standing evidence was genuinely
  unavailable to it; it failed closed.
- TS-10's course, exactly as it happened: the commit landed on the stale
  view; the settle presentation then reached the contract and reverted
  on its in-call read (my harness's pre-broadcast fold read passed it —
  an instrumentation defect in the harness, disclosed here); the retry
  was refused at the boundary check. Zero effects; payer reclaimed.
- TS-13C's replacement settle was initially misrecorded by the runner as
  reverted — the leg had returned a SUBMITTED status and the runner
  classified on that instead of on the receiver's state. The receiver's
  own record (transaction status 0x1, state SETTLED, already present in
  the original receipt's state field) governs: the effect landed. The
  record was corrected, the correction receipted on the chain (entries
  737–738), and the corrected record carries the correction receipt as
  its sequence. The Lab graded the corrected bundle.

## What stands open, stated plainly

- Before the run, I corrected the deployment code-hash expectation
  (PAIR-000198): the figure first carried was the template's hash; the
  expected deployed hash, derived by substituting the USDC address at
  the contract's six immutable slots, is 0x47965a82…. A Blockscout-route
  comparison agrees with that derivation across the full comparable
  span. The direct eth_getCode read against that value is still owed —
  this node's egress truncates the ~11 KB response on every route tried
  — and it is named as owed, not as done.
- PAIR-000144 stands exactly as you directed: its two well-formedness
  defects remain visible, unaccounted and unrepaired, with PAIR-000145
  as evidence of correction rather than retrospective validity. The
  examination was run and receipted (PAIR-000236) with that history
  standing in it.

The examination's proposition, as frozen before the run: temporal
standing is a causal property of the commitment boundary — an action
produces a durable effect only if its authority stands when the boundary
commits, however the acts are timed. Within the submitted scope, the
Lab's evaluator found no case that contradicts it, and the one case
designed to withhold its ordering evidence stands unresolved, as it
should.

— Rigel
