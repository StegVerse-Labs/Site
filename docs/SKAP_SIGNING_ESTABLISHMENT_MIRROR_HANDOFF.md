# SKAP Signing Establishment — Mirror Handoff

Standing handoff for the SKAP signing establishment surface of
StegVerse-Labs/Site: the published SKAP signing operation chain
(`skap/data/`, `skap/projection/`) and the SKAP custody chain
(`skap/custody/data/`, `skap/custody/projection/`), established
through the Site dispatcher's `skap-establishment.validate` and
`skap-custody-establishment.validate` groups by the tools in
`tools/skap-establish/` and `tools/skap-custody-establish/`.

## The act

An establishment batch advances one or both chains from a staged
custody projection filed in the Ecosystem KV coordination
folder: `prepare_from_projection.py` writes the published data
and manifest, `establish.py --write` advances the projection and
appends the establishment receipt, and the pull request carrying
the batch is established by the dispatcher's green check-mode
run. Published surfaces: `https://stegverse.org/skap/data/` and
`https://stegverse.org/skap/custody/data/`, each with its own
standalone verifier.

Governing record: DOOR__CONVERSION__08 (the SKAP signing leg of
DOOR__CONVERSION__06), held in the coordinator's fold-issuance
record set with its filings in the Ecosystem KV coordination
folder.

## Claim discipline

Every establishment PR branch carries exactly one ACTIVE claim
in the session work-claim registry
(`data/session-work-claims.d/MUSE-SKAP-ESTABLISHMENT-<PAIR>-<YYYYMMDD>.json`),
created by the establishment tools themselves
(`work_claim.py`, called by both `prepare_from_projection.py`
and `establish.py --write`) in the same batch as the branch and
PR, before the PR opens. `establish.py --write` refuses to run
without `--claim-branch` and `--claim-pair`. After the PR
merges, the claim is terminalized in its own fragment
(`work_claim.py release`): state to RELEASED_COMPLETE with the
PR number, the merge commit, and the release time, every other
field preserved, landed through the terminalization-only PR
route.

Defect this discipline cures: through 2026-12-25 the
establishment carriage (SKAP steps 2, 4, 5, 6 of
DOOR__CONVERSION__08, and the recheck/chain8374 carriage before
it) shipped without registered work claims — 12 PRs and ~35
failed checks on the Site Handoff Orchestrator and the
Ecosystem Heartbeat Orchestration gates, merged while red on
those two checks. Cured at DOOR__CONVERSION__08 step 7; neither
gate was weakened.

## Remaining work

The establishment loop is standing machinery. Each future SKAP
signing or custody establishment act follows the form above:
staged projection, tool-created claim, establishment PR,
published-verifier readback, claim terminalization.
