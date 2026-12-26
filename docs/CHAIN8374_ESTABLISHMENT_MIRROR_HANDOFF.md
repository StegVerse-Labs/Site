# Chain-8374 Establishment — Mirror Handoff

Standing handoff for the chain-8374 establishment surface of
StegVerse-Labs/Site: the published 8374 endpoint receipt chain
(`chain8374/data/`, with its sublane chains under
`chain8374/sublanes/`) and its custody projections
(`chain8374/projection/`), established through the Site
dispatcher's `chain8374-establishment.validate` group by the tool
in `tools/chain8374-establish/`.

## The act

An establishment batch publishes a state change of the endpoint
chain: the published data under `chain8374/data/` (and any sublane
data the batch advances) is written from the chain's custody
state, `establish.py --write` advances the projections
(`chain8374/projection/export.ndjson` and the sublane projections)
to the published state and appends the establishment receipts to
`chain8374/projection/ESTABLISHMENT__LOG.jsonl`, and the pull
request carrying the batch is established by the dispatcher's
green check-mode run. Branch form:
`chain8374-establish-pair-<pair>` (the endpoint pair the batch
establishes). Published surfaces: the Site publication of
`chain8374/data/` and the read door at
`https://8374.stegverse.org/chain`, with the chain's own verifier
at `chain8374/data/verifier.py`.

Governing records: ENDPOINT__CONVERSION__01 (the loop's birth,
Site PR #1773), DOOR__CONVERSION__05, and the conversion sequence
DOOR__CONVERSION__06, held in the coordinator's fold-issuance
record set with their filings in the Ecosystem KV coordination
folder.

## Claim discipline

Every establishment PR branch carries exactly one ACTIVE claim in
the session work-claim registry
(`data/session-work-claims.d/MUSE-CHAIN8374-ESTABLISHMENT-<PAIR>-<YYYYMMDD>.json`),
created by the establishment tool itself (`work_claim.py`, called
by `establish.py --write`) in the same batch as the branch and PR,
before the PR opens. `establish.py --write` refuses to run without
`--claim-branch` and `--claim-pair`. A batch that also advances
sublane chains names their data and projection paths through
`--claim-paths`. After the PR merges, the claim is terminalized in
its own fragment (`work_claim.py release`): state to
RELEASED_COMPLETE with the PR number, the merge commit, and the
release time, every other field preserved, landed through the
terminalization-only PR route.

Defect this discipline cures: through 2026-12-25 the chain-8374
establishment carriage shipped without registered work claims —
PR #1786 (branch chain8374-establish-pair-000734) failed both the
Site Handoff Orchestrator and Ecosystem Heartbeat Orchestration
gates and merged while red on those two checks — the same defect
cured for the SKAP family at DOOR__CONVERSION__08 step 7 (Site
PRs #1800-#1802) and named as this family's owed cure in
Amendment 07 of that record. Cured under Amendment 08; neither
gate was weakened.

## Remaining work

The establishment loop is standing machinery. Each future
chain-8374 establishment act follows the form above: published
data from custody, tool-created claim, establishment PR,
published-verifier readback, claim terminalization.
