# Recheck Establishment — Mirror Handoff

Standing handoff for the recheck establishment surface of
StegVerse-Labs/Site: the published anchor chains (`recheck/data/`)
and their custody projections (`recheck/projection/`), established
through the Site dispatcher's `recheck-establishment.validate`
group by the tool in `tools/recheck-establish/`.

## The act

An establishment batch publishes a state change of the two anchor
chains (the Anchor chain and DCAC): the published data under
`recheck/data/` is written from the chains' custody state,
`establish.py --write` advances the projections
(`recheck/projection/chain-ac.jsonl`,
`recheck/projection/chain-dcac.jsonl`) to the published state and
appends the establishment receipt to
`recheck/projection/ESTABLISHMENT__LOG.jsonl`, and the pull request
carrying the batch is established by the dispatcher's green
check-mode run. Branch form: `recheck/establish-ac-<seq>` (the
anchor head the batch establishes; a DCAC-only batch names its
DCAC head the same way). Published surface:
`https://stegverse.org/recheck/`, with the chains' own verifier at
`recheck/verify_all.py`.

Governing records: the anchor-door conversion records
(DOOR__CONVERSION__01 to 03) and the conversion sequence
DOOR__CONVERSION__06, held in the coordinator's fold-issuance
record set with their filings in the Ecosystem KV coordination
folder.

## Claim discipline

Every establishment PR branch carries exactly one ACTIVE claim in
the session work-claim registry
(`data/session-work-claims.d/MUSE-RECHECK-ESTABLISHMENT-<HEAD>-<YYYYMMDD>.json`),
created by the establishment tool itself (`work_claim.py`, called
by `establish.py --write`) in the same batch as the branch and PR,
before the PR opens. `establish.py --write` refuses to run without
`--claim-branch` and `--claim-head`. After the PR merges, the claim
is terminalized in its own fragment (`work_claim.py release`):
state to RELEASED_COMPLETE with the PR number, the merge commit,
and the release time, every other field preserved, landed through
the terminalization-only PR route.

Defect this discipline cures: through 2026-12-25 the recheck
establishment carriage shipped without registered work claims, so
the Site Handoff Orchestrator and Ecosystem Heartbeat
Orchestration gates failed on its PRs, which merged while red on
those two checks — the same defect cured for the SKAP family at
DOOR__CONVERSION__08 step 7 (Site PRs #1800-#1802) and named as
this family's owed cure in Amendment 07 of that record. Cured
under Amendment 08; neither gate was weakened.

## Remaining work

The establishment loop is standing machinery. Each future anchor
chain establishment act follows the form above: published data
from custody, tool-created claim, establishment PR,
published-verifier readback, claim terminalization.
