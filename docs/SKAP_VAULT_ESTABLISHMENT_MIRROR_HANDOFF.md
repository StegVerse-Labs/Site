# SKAP Vault Establishment — Mirror Handoff

Standing handoff for the SKAP vault-desk establishment surface
of StegVerse-Labs/Site: the published SKAP vault desk chain
(`skap/vault/data/`, with its sealed-store projection
`vault-state-projection.json`) and its custody projection
(`skap/vault/projection/`), established through the Site
dispatcher's `skap-vault-establishment.validate` group by the
tools in `tools/skap-vault-establish/`.

## The act

An establishment batch advances the vault chain from a staged
projection issued by a governed act (under the offload
completion program Leg 4, the fold acts: the desk's own module
served in-process with its custody state resolved from the
published projection, its appends staged, the host desk
appending nothing): the batch builder writes the published
data and manifest and the advanced sealed-store projection,
`establish.py --write` advances the projection and appends the
establishment receipt, and the pull request carrying the batch
is established by the dispatcher's green check-mode run.
Published surfaces: `https://stegverse.org/skap/vault/data/`,
with its own standalone verifier (`verifier.py` beside the
export).

Governing record: the offload completion program
(CENSUS__AND__PROGRAM__OFFLOAD__COMPLETION__01, Ecosystem KV
coordination folder), Leg 4 — F11 SKAP Vault whole-function
conversion. The chain's rules are published on the manifest's
face (skap-vault-chain-rules/1). The desk service stands
demoted to a mirror of this record: it may read and republish;
origination is by fold acts established through this loop.

## Claim discipline

Every establishment PR branch carries exactly one ACTIVE claim
in the session work-claim registry
(`data/session-work-claims.d/MUSE-SKAP-VAULT-ESTABLISHMENT-<PAIR>-<YYYYMMDD>.json`),
created by the establishment tools themselves
(`work_claim.py`, called by `establish.py --write`) in the same
batch as the branch and PR, before the PR opens.
`establish.py --write` refuses to run without `--claim-branch`
and `--claim-pair`. After the PR merges, the claim is
terminalized in its own fragment (`work_claim.py release`):
state to RELEASED_COMPLETE with the PR number, the merge
commit, and the release time, every other field preserved,
landed through the terminalization-only PR route.

## Remaining work

The establishment loop is standing machinery. Each future SKAP
vault-desk establishment act follows the form above: staged
projection, tool-created claim, establishment PR,
published-verifier readback, claim terminalization.
