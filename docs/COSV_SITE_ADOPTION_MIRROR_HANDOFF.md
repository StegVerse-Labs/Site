# Site COSV Adoption Mirror Handoff

Updated: 2026-09-18
Repository: StegVerse-Labs/Site
Canonical profile owner: StegVerse-Labs/.github/management/COSV_PROFILE_V1.json
Authority effect: NONE

## Source of truth

Repository-wide authority remains `SITE_MIRROR_HANDOFF.md`. This handoff owns only Site-native COSV task projection and adoption accounting.

## Installed projection

```text
data/cosv/task-vector-index.json
data/cosv/task-vectors/*.json
scripts/check_cosv_task_projection.py
tests/test_cosv_task_projection.py
```

The Site repository emits its own task records using canonical `task.v1` notation:

```text
L R U I V G O C M T B E A P
width=14
credential authority=TV/TVC
authority effect=NONE
```

No Site vector grants provider, credential, publication, custody, execution, admissibility, or product-activation authority.

## Current explicit COSV surface

Four task records explicitly carried canonical COSV metadata with null vectors. Current collision-safe projection state is:

```text
SITE-SEMANTIC-SHORTHAND-396-R2                  50000000101000  EXTERNAL_PROJECTION / SOURCE OWNER RETAINED
SITE-TASK-RUNNER-SEMANTIC-LIVE-501             71000000100100  EXTERNAL_PROJECTION / SOURCE OWNER RETAINED
SITE-HOMEPAGE-GOVERNED-ECOSYSTEM-VALIDATOR-521 71000000100100  SOURCE_BOUND
SITE-MIRROR-WORKFLOW-VALIDATOR-519             DEFERRED         LEGACY_ACTIVE_CLAIM_MIGRATION_REQUIRED
```

The active #396/#501 validation claim owns those source task files, so this lane does not mutate their bindings. #519's implementation is historically merged and later runner evidence advanced beyond its validator, but its ownership remains in the legacy aggregate claim registry; the current orchestrator permits terminalization-only mutation only for pre-existing claim fragments. #519 therefore remains explicitly deferred rather than competing with that legacy claim.

#521 already declared `COMPLETE_LIVE_PROVEN`; its stale archive flag is corrected and its vector is source-bound.

The active semantic task remains machine-owned and blocked only by the existing Site activation-aware downstream-ingestion gate. It is not marked evidence-complete, activated, or propagated.

## Adoption boundary

```text
explicit COSV task surfaces discovered: 4
task vectors emitted: 3
source-bound task vectors: 1
active-owner deferred source bindings: 2
legacy-claim deferred tasks: 1
explicit COSV surface gap: 1
repository-wide active task-surface audit complete: false
repository VECTOR_PRESENT claimed: false
```

Do not promote Site to repository-level `VECTOR_PRESENT` until every current active machine task surface represented by Site's repository-wide handoff/task/claim system is audited, normalized, and either vectorized or proven terminal/exempt.

## Next machine work

1. Audit all current Site task/claim surfaces beyond the four explicit COSV-null records.
2. Migrate/reconcile the legacy #519 aggregate claim into the fragment-based retirement model before mutating its task/handoff.
3. Emit evidence-backed task.v1 records for every remaining active Site machine task.
4. Run the Site-local COSV validator and normal Site validation gates.
5. Only after the active denominator is closed, update the central ecosystem adoption manifest to Site `VECTOR_PRESENT`.
6. Preserve downstream activation/custody/publication boundaries; Site source completion is not product activation.



## Terminal-source reconciliation — 2026-09-18

`SITE-CURRENT-NEWS-RELEASES-967` is now terminal in its owning publication lane. The Site task is `PUBLICATION_VERIFIED_COMPLETE`, its publication claim is `RELEASED_COMPLETE`, and the canonical organization COSV projection merged in `StegVerse-Labs/.github` commit `3ad023ab017e5e7a266d2c4139fedc18c4c76d9c` as:

```text
SITE-CURRENT-NEWS-RELEASES-967  71000000100100
lifecycle=COMPLETE
archive_ready=true
blocker_count=0
evidence_complete=true
thread_required=false
activated=false
propagated=false
```

The repository-local projection therefore mirrors that exact vector without reopening or mutating the retired publication task. Its index binding is now `EXTERNAL_PROJECTION_TERMINAL_SOURCE`, which is distinct from both `SOURCE_BOUND` and `EXTERNAL_PROJECTION_SOURCE_BINDING_DEFERRED_ACTIVE_OWNER`.

The Site-local validator requires a terminal external projection to correspond to an already-terminal source task and to preserve the non-authorizing COSV boundary. For this task it requires `publication_verified=true`, `state=PUBLICATION_VERIFIED_COMPLETE`, `COMPLETE`, `archive_ready=true`, `evidence_complete=true`, zero blockers, no thread requirement, and no activation or propagation claim.

Updated adoption accounting:

```text
task vectors emitted: 4
source-bound task vectors: 1
active-owner deferred source bindings: 2
terminal external source bindings: 1
legacy-claim deferred tasks: 1
explicit COSV surface gap: 1
repository-wide active task-surface audit complete: false
repository VECTOR_PRESENT claimed: false
```

This reconciliation does not change publication evidence, publication authority, runtime, credentials, custody, execution, admissibility, activation, or propagation. It only removes stale Site-local COSV projection state after the owning task terminalized.


### Canonical validation integration — 2026-09-18

The canonical Site Bootstrap workflow now executes the Site-local COSV validator and focused projection unittest on every push and pull request:

```text
python3 scripts/check_cosv_task_projection.py
python3 -m unittest tests.test_cosv_task_projection
```

This closes the prior verification gap where normal Site validation could pass without directly exercising the repository-local COSV projection contract. The step is validation-only and uses no credential, mutation, publication, runtime, or activation authority.


## Active denominator reconciliation — 2026-09-18

The explicit five-task COSV surface is now fully classified without mutating still-owned source semantics:

```text
SITE-SEMANTIC-SHORTHAND-396-R2                  50000000101000  EXTERNAL_PROJECTION_MACHINE_OWNED_SOURCE
SITE-TASK-RUNNER-SEMANTIC-LIVE-501             71000000100100  EXTERNAL_PROJECTION_TERMINAL_SOURCE
SITE-HOMEPAGE-GOVERNED-ECOSYSTEM-VALIDATOR-521 71000000100100  SOURCE_BOUND
SITE-CURRENT-NEWS-RELEASES-967                  71000000100100  EXTERNAL_PROJECTION_TERMINAL_SOURCE
SITE-MIRROR-WORKFLOW-VALIDATOR-519              71000000100100  EXTERNAL_PROJECTION_TERMINAL_SOURCE
```

#396 is not terminalized: its source implementation and public route are complete, but its downstream activation-aware ingestion predicate remains authentic and unsatisfied. Its vector therefore remains MACHINE_OWNED with one blocker, evidence incomplete, activated=false, and propagated=false.

#501 is terminal from its existing source evidence and released claim. #519 is terminal after PR #520 merged, later Site Task Runner 33071012941 advanced beyond the repaired validator, the legacy aggregate claim was retired through the installed tombstone mechanism in PR #1400, and the temporary migration owner was released in PR #1401.

Explicit-surface accounting is now closed:

```text
explicit COSV task surfaces discovered: 5
task vectors emitted: 5
source-bound task vectors: 1
external machine-owned source bindings: 1
active-owner deferred source bindings: 0
terminal external source bindings: 3
legacy-claim deferred tasks: 0
explicit COSV surface gap: 0
```

Repository-wide adoption is not promoted. The validator now loads the canonical aggregate claim registry plus all claim fragments and terminalization tombstones through check_session_work_claims.py, computes the effective active claim denominator, and fails closed on repository VECTOR_PRESENT while active task IDs remain outside this explicit COSV index.

```text
repository active task-surface audit complete: false
repository VECTOR_PRESENT claimed: false
repository VECTOR_PRESENT blocker: UNINDEXED_ACTIVE_CLAIM_TASKS_REMAIN
```

No competing runtime, credential, publication, custody, admissibility, activation, propagation, or claim authority is created by this accounting reconciliation.


## Repository-wide successor activation — 2026-09-18

Canonical successor: `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001`.

The canonical Task Registry successor was registered at generation 73 via StegVerse-Labs/.github PR #2185 (`cc46bd9aad20f03299d79833833c9365e533bb03`). Site now carries an exclusive bounded claim for the denominator closure work and a source-bound non-authorizing task.v1 projection:

```text
SITE-COSV-REPOSITORY-WIDE-ADOPTION-001  20010000101000  SOURCE_BOUND
lifecycle=CLAIMED_IMPLEMENTATION
authority_effect=NONE
repository VECTOR_PRESENT=false
```

The effective claim denominator was recomputed through the canonical claim loader semantics at Site main `9c83949986a134c54fe720691fe28a9b7dfe5f66`. The authoritative branch loader reports 52 effective active claims / 52 active task IDs after installing the successor claim and the #506 terminalization. The branch simultaneously installs the successor claim and safely retires one stale aggregate owner, so one active task ID is now indexed by the successor itself; the effective unindexed active task-ID count is 51.

The retired aggregate claim is `SITE-HIL-V1-1-VALIDATOR-506-20260826`. Retirement is evidence-backed rather than inferred: PR #507 merged at `3538beebbbeab37550ad62fb1e9c2d1e7e9788a1`; later Site Task Runner runs 33044661032 and 33045293923 completed successfully; the HIL handoff already records Site#506 CLOSED/COMPLETED; and `data/tasks/SITE-HIL-V1-1-VALIDATOR-506.json` is already reconciled to `RELEASED / SATISFIED_BY_EXISTING_STATE`.

Current incremental accounting on the successor branch:

```text
explicit COSV task surfaces discovered: 5
task vectors emitted: 6
source-bound task vectors: 2
repository-claim task vectors: 1
effective active claims observed: 52
effective active task IDs observed: 52
unindexed active task IDs observed: 51
repository active task-surface audit complete: false
repository VECTOR_PRESENT claimed: false
repository VECTOR_PRESENT blocker: UNINDEXED_ACTIVE_CLAIM_TASKS_REMAIN
```

This successor does not mutate still-owned source semantics and does not reinterpret authentic blockers such as Site #396. Further progress should continue by retiring only claims whose release predicates are already evidenced and by adding owner-faithful active vectors or explicit exemptions for the remaining active task IDs. No runtime, credential, publication, custody, admissibility, activation, propagation, or execution authority is created by this accounting work.


## Repository-wide denominator increment — 2026-09-19

Canonical successor remains `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001`; current organization Task Registry generation observed before this batch is 84.

This increment distinguishes terminal ownership from still-live source ownership instead of treating age or historical merge state as completion.

### Evidence-backed stale-owner retirement

`SITE-FINAL-ACTIVATION-PENDING-RECONCILIATION-525` is terminalized through the installed bounded aggregate-claim tombstone mechanism. Its source task already records:

```text
state=RELEASED
disposition=SATISFIED_BY_EXISTING_STATE
remaining=[]
archive_eligible=true
PR #527 merge=38ac8d802b5ed1efca77a29940737d7c8ae0fe8e
Site Task Runner 33044661032=SUCCESS
later full runner 33045293923=SUCCESS
handoff reconciliation=bda61df34cf96ea6f1b4094f60e4de3226893744
```

The corresponding Site-local COSV projection is therefore terminal `71000000100100` with no activation or propagation claim.

### Still-live owner projections

The following owners remain active because their own canonical task records still retain unsatisfied validation/merge/runner predicates:

```text
SITE-HPS-USER-FIRST-VALIDATOR-508
SITE-UNIFIED-GOVERNED-VALIDATOR-510
SITE-MIRROR-GOAL-VALIDATOR-517
SITE-LLM-FREE-TIER-TRUST-USER-FIRST-523
```

They are projected as `EXTERNAL_PROJECTION_SOURCE_BINDING_DEFERRED_ACTIVE_OWNER` with vector `20010000101000`. This indexes their active state for denominator accounting without writing COSV state back into the owner task files, changing their remaining predicates, or asserting completion.

### Incremental accounting

The branch starts from current main accounting of 53 effective active task IDs / 52 unindexed. Retiring #525 and indexing four still-live owner task IDs yields the expected branch accounting:

```text
effective active claims: 52
effective active task IDs: 52
active indexed task IDs: 5
unindexed active task IDs: 47
task vectors emitted: 11
active-owner external projections: 4
terminal external source bindings: 4
repository VECTOR_PRESENT: false
blocker: UNINDEXED_ACTIVE_CLAIM_TASKS_REMAIN
```

The canonical validator remains authoritative for the exact branch denominator. It now verifies projection-mode totals incrementally instead of hard-coding the prior six-vector snapshot. If concurrent claim changes alter the denominator, the stored accounting must be reconciled to the loader output before merge.

Site #396 remains unchanged as `EXTERNAL_PROJECTION_MACHINE_OWNED_SOURCE` with its authentic downstream-ingestion blocker. No runtime, credential, publication, custody, admissibility, execution, activation, propagation, or governance authority is created by this accounting increment.


## Repository-wide zero-gap candidate — 2026-09-19

Canonical successor remains `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001`. The organization Task Registry was re-read at generation 110 before this reconciliation and the successor remained ACTIVE.

Current Site main had advanced to `a47295d546d9ba6af014b96d509e0dad2455500e`. Those concurrent changes changed the denominator source state in two material ways:

- `ADMISSIBILITY-RECONSTRUCTABLE-SINGULARITY-001` is now released complete in its own Site claim fragment and is therefore no longer part of the active denominator.
- `ENTERPRISE-HOST-PROVIDER-ERADICATION-001` is now an active aggregate Site owner and is included in the claim-source projections.

Current-main owner accounting before this branch's ERL claim retirement resolves to 49 effective active task IDs: 38 active fragment owners plus 11 effective aggregate owners after the existing bounded aggregate tombstones.

### Evidence-backed fragment retirement

`SS-ERL-KV-PROPAGATION-VERIFICATION-001` is canonically terminal:

```text
Task Registry generation observed: 110
canonical coordination_state: RETIRED
completion.claimed: true
completion.validated: true
canonical COSV: 71000000100101
Site PR #1174 merge: ca106480cd78a35fffa107e73a678219ca918bb1
PR #1174 merged_at: 2026-09-09T14:24:10Z
Site handoff state: UPDATE_REQUIRED_IMPLEMENTED / VALIDATED / MERGED
```

The historical Site claim fragment still advertised `CLAIMED_FOR_VALIDATION`. The claim loader therefore now supports the same bounded terminal metadata override for fragment claims that it already supported for aggregate claims. The original fragment is not rewritten; a separate terminalization row records only claim ID, terminal state, PR, release commit/time, and archive eligibility.

After that evidence-backed retirement, the effective active denominator candidate is 48.

### Full live-owner projection

Every remaining live active owner is represented without modifying its source task/claim semantics. `data/cosv/active-claim-projections.json` records task ID, exact claim ID/state, claim source, handoff source, and a task.v1 vector derived only from that live claim state. It explicitly records:

```text
source_semantics_mutated=false
completion_inferred=false
evidence_complete=false
activated=false
propagated=false
```

Claim-source vectors are lifecycle projections, not claims that implementation, validation, integration, blocking predicates, runtime activation, or publication completed.

Site #396 remains unchanged as the existing machine-owned external source projection with its authentic blocker.

### Zero-gap gating

The Site COSV validator now computes the active denominator from:

```text
active_claims(load_registry())
```

and validates claim-source projection rows against those exact live claim objects. Repository `VECTOR_PRESENT=true` is accepted only when:

```text
effective active claims == stored active claim count
effective active task IDs == stored active task-ID count
active task IDs - indexed task IDs == empty set
repository_unindexed_active_task_ids_observed == 0
repository_unindexed_active_claim_tasks_present == false
repository_vector_present_blocker == null
repository_active_task_surface_audit_complete == true
```

Current branch candidate accounting is:

```text
effective active claims: 50
effective active task IDs: 50
unindexed active task IDs: 0
task vectors/index rows: 55
claim-source live vectors: 45
retired canonical task vectors: 1
repository VECTOR_PRESENT candidate: true
```

This is not repository truth until exact-head hosted validation passes, the exact validated head merges, and the post-merge canonical loader again returns zero unindexed active task IDs. No runtime, credential, publication, custody, admissibility, governance, execution, activation, or propagation authority is created by this repository-accounting projection.


### Exact-head validation repair — 2026-09-19

Initial PR #1420 exact-head validation exposed two concrete defects before merge:

1. the newly added `ENTERPRISE-HOST-PROVIDER-ERADICATION-001` live projection pointed to the older cleanup handoff instead of the exact aggregate claim handoff `SITE_MIRROR_HANDOFF.md`; that projection binding is corrected;
2. the StegOS persistent-card gate still required the superseded `SOVEREIGN_LOCAL_DISCOVERY_WITH_OPTIONAL_THIRD_PARTY_FALLBACKS` gateway shape even though current main already uses `SOVEREIGN_LOCAL_DISCOVERY_ONLY` with no third-party fallback routes. The validator is aligned to the existing current-main provider-neutral contract without modifying gateway runtime semantics.

The COSV unit test is also bundle-aware so bundled live-claim projections are validated without assuming an individual `vector_ref` file per live claim.


Bootstrap diagnostic reconciliation identified two additional loader-visible live owners omitted by GitHub code-search enumeration: `SITE-SV002-AUTHENTIC-RUNTIME-EVIDENCE-HANDOFF-727` (CLAIMED_FOR_IMPLEMENTATION) and `TIDC-COORDINATOR-WRITEBACK-RETRY` (MACHINE_OWNED). Both are now projected from their exact claim rows. The authoritative exact-head denominator candidate is therefore 50 effective active task IDs / 0 unindexed, with 45 bundled live-claim projections.


## Canonical retirement and Site terminal cleanup — 2026-09-19

Canonical Task Registry retirement completed at generation 124 through `.github` PR #2298:

```text
registry generation: 124
registry status: SITE_COSV_REPOSITORY_WIDE_ADOPTION_RETIRED_ZERO_GAP
task: SITE-COSV-REPOSITORY-WIDE-ADOPTION-001
coordination_state: RETIRED
completion.claimed: true
completion.validated: true
canonical COSV: 71000000100100
registry merge: 8d863e544a469a852a593bf6fd0dad75b9877f2d
```

The corresponding Site claim `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001-20260918` remains active only through this terminal cleanup PR so the existing orchestration contract can validate ownership of the mutable cleanup. After this PR merges, a bounded terminalization-maintenance follow-up will transition that exact claim to `RELEASED_COMPLETE` and update only the COSV denominator index plus this handoff/README.

The Site task is now terminal `RELEASED` with `remaining=[]`, `archive_eligible=true`, and source-bound terminal vector `71000000100100`.

During this cleanup PR the active denominator remains 50 because the cleanup claim itself is still active. After the bounded post-merge terminalization follow-up removes that claim from the active denominator, the canonical Site claim loader must compute:

```text
effective active claims: 49
effective active task IDs: 49
unindexed active task IDs: 0
repository active task-surface audit complete: true
repository VECTOR_PRESENT: true
repository VECTOR_PRESENT blocker: null
```

All 45 bundled live claim-source projections and the four deferred active-owner projections remain unchanged. Site #396 remains unchanged with its authentic machine-owned blocker. The repository-wide adoption task is already terminal; only the cleanup claim remains temporarily active as PR ownership evidence. Zero-gap validity is independent of the retired successor task and remains true both before and after the final claim release.


## Final claim release — 2026-09-19

The terminal cleanup PR #1421 merged at `b3c23fa9ac8531399f6070aec547172de2769815` after Bootstrap, Handoff, Heartbeat, Session Retirement, StegOS, ERL, and all other required exact-head workflows passed.

The final maintenance transition releases `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001-20260918` from `CLAIMED_FOR_IMPLEMENTATION` to `RELEASED_COMPLETE` using PR #1421 and its merge commit as release evidence.

Final repository accounting:

```text
canonical Task Registry generation: 128 current; retirement originally merged at generation 124
canonical task coordination_state: RETIRED
canonical task COSV: 71000000100100
Site successor task state: RELEASED
Site successor source-bound COSV: 71000000100100
effective active claims: 49
effective active task IDs: 49
unindexed active task IDs: 0
repository active task-surface audit complete: true
repository VECTOR_PRESENT: true
repository VECTOR_PRESENT blocker: null
```

Site #396 and every remaining live owner retain their authentic source semantics and blockers. No runtime, credential, publication, custody, admissibility, execution, activation, propagation, or governance authority is introduced by this closure.

## Site domain node connection release 2026-12-24

Bounded native maintenance of the existing claim `SITE-DOMAIN-NODE-CONNECTION-20261119`, not a new checkout, admission, or reopening of the retired repository-wide COSV task. The original [domain handoff](DOMAIN_NODE_CONNECTION_MIRROR_HANDOFF.md) explicitly directs terminalization only after PR #1713 merges and live domain wiring is verified. The original claim owner and protected fields remain unchanged. The historical handoff is retained because the terminalization-only orchestrator allowlist permits this COSV handoff and README, not edits to the historical domain handoff.

All three original expected-evidence predicates now pass:
- [PR #1713](https://github.com/StegVerse-Labs/Site/pull/1713) merged at `bcb4e9d444f88e545f53e000d6b61e2091546844`.
- Named [final-head validator job](https://github.com/StegVerse-Labs/Site/actions/runs/44536125292/job/135602035852) `validate-physical-economics-report-ui.validate` concluded **success**, on exact final PR head `2a7278ef7602c8b008463e799e72e9c21eca84e8`.
- Independent live GETs of the 281 changed HTML pages and all 25 already-wired pages from the original 306-page census: 306/306 HTTP 200; each retained its exact requested URL path and rendered precisely one script src normalized to `https://stegverse.org/assets/stegverse-node-continuity.js` (query ignored). Two non-served docs HTML files were excluded from the 308 HTML source paths, matching the original 306-page census. 305 distinct returned body digests; the two org allocator bootstrap paths returned identical observed bodies without redirects; intent is not inferred. Neither node runtime operation nor new-page census inferred. Observation window (UTC): 2026-12-25T01:58:18+00:00 to 2026-12-25T02:01:02+00:00.

Baseline Site main: `55efc832dfdc76c6776b2f7a5babb168c3e72095` (all 4,455 archive blobs matched Git tree object IDs). Terminalization restores the already-indexed 67 effective active claims / 67 task IDs / zero unindexed denominator without editing or inventing a COSV projection. Current-main Bootstrap must still pass after this maintenance PR merges. Original failed historical run 51698575765 remains historical; no retroactive authorization.

### Live HTTP evidence

Each row is exact source pathname and SHA-256 of the retrieved response body, tab-delimited, sorted by path; every row has HTTP 200, same requested URL, script count 1. SHA-256 of this LF-terminated TSV: `29cfcd6891b5859b8e36e58fc9138088d13aa11257dc369a0d9ea826db0b5211`. Fetch method: GET, follow HTTP redirects, 20-second timeout, maximum one retry; parse HTML script src with a standard HTML parser; resolve relative src against effective URL, ignoring query. The digest records served bytes at observation; later legitimate publication may change them.

```text
0r10n15-8374/compare.html	cbaa9e63323be57eab648eef141852dce90ed232b82e827b2357472d6cb47084
0r10n15-8374/conformance.html	12f7bb44cf5c906b3bdf0bfe4d6435aab7ff7c65ce0f8d18567ba4c61fbcf249
0r10n15-8374/frozen-test.html	d1ae8b5a45c080576c05db5fc9ebbdea2576a15d4699ace83e7f380027e3ad5e
0r10n15-8374/index.html	d789630ac78f2371fc1f523d9087dbf2041d451c480529fd6b94b9c111ae0ae5
Exploratory/admissible-existence.html	85c5b7e852f29fc026372a04ed69a1e5564553b9c32585145ec9971e5d83b7a6
Exploratory/boundary-coherence.html	5b6089dc0966c7ca4594bbdb809c2a385bb39665ba62e43a43a4aa08534db8ac
Exploratory/consequence-horizon.html	e21687844e71818dcfe4513e22997399dda15850f8eb09de3799f83aecdcd0ca
Exploratory/copyright.html	58ce0ef5c5390a5c1a5ee6fab5952d76f010609ccf826397a371ca16e8c498c7
Exploratory/data-continuity.html	fd8b7b9b7e8a698ce7b7aa3d7ae26449cd02461cc7e3d50f438ea4c1ef579c75
Exploratory/distributed-coherence.html	d3a018754c480e6c1b01ec2e61c6001e08ea20fa90b1946778d81a787b0dd237
Exploratory/index.html	ec9d1fc9c595155b8fa66e7f749dcded59f98c28097efbeb06c1e8601aff97aa
Exploratory/unified-triad-iw-reverse-entropy.html	7c8e3ec37fa02f6c8a9ae95c892d3377c35c1a082416da93f4503511baaf17ee
Household-Economic-Conditions.html	88b83fff86b21fcc1092a996c256b584d67b6f565819ead49fc666c0f409bb8d
Papers.html	68d3b1e4a6051eea69a794d2fb58a132554f2c3f9b395b8a3d8cce03fe2f9a82
Physical-Economics.html	cda4e156fa6218cdb9ed26b049a357c30ef862800dac4c8ace0f999383cb7426
Thought-Experiments.html	32a96a9fd09037ea9577f9f735ea8f7164bf38537b868a44750a3cfdb7e495fe
about.html	ea5df168109e91d79822f2f1991c5db26cd9e25dcc7fd8689a8249e907765845
admissibility-wiki.html	2990dde9da7dd860c82ef8ae3d38bdb19af55cb44c47cc6fc2551a2e27da32ef
api/hil/probes/index.html	571c42d6d01bc512cb6109ab2027f55b4937c8563e16623bf8ac6b125789a8e9
api/hil/readiness/index.html	3e44e630744a1d7956bd50d405c410dd7006d5dd79ac49b9aeedd29d5a627661
applicability.html	9703beaafece43a694b8dfcc93e891b1f5ff0efdca02115aa3a6ae0c0132c41a
autonomy-live.html	f4d67ca39500b26f3e864732547c8766176bc15f6f071991a488a956408653b0
autonomy-roadmap.html	bb9331bf120dd5e0672c1e88b3353a6f9bc63f855b08f12a7b9401f841491f53
cacs-claims.html	f3ca9cadfdd18fa3ea25c58e31748ce3f3bfc4cb8eff50cb50580a862a936d58
canonical-runtime-proof/index.html	9179923efeaa6550d7a6a4bb03691f4c3bccfe44fa0d4ee3b45e87af7bde9592
canonical-shell-map.html	e2569ec866c906e70e8799ba982446a19906a9ca89530b98970dfc3b00ca3a5e
cfp/bracket.html	05817aa6cfd3fe1180324087cecf33edc5a6b59e6f4fea3e333fbe2bbf41cc4e
cfp/cfp.html	63c1b5141100f914540813688e842b91efb49e11926b840ecf05ac430a937fed
cfp/index.html	91e5049ea74142e4065f37d9b7397b2a045f99de771067d81c7ad6a51065a898
cfp/index_legacy.html	d4530c50521e646561e23b02ca045179f19761ae144ee9dc08dd2dc4c9a2bf85
cfp/team.html	debccb36af7c0f6881f4c9fb72db10783ff6933a7577037a578450abaa84d6c4
championship.html	f356ff710c202c7fd83c8117d3e7595fbade7e8be0aeb8d134b50044370bfc55
chat-session-launcher.html	7ff1f2b4c32737a147d27e632b19517eaa155bf1d8335c0f62d841729bc5cea6
child-mode-data-protection.html	5aebc6f00a1a2caa466e3da4747194dc6b253f53110c9e2fc4b70a6c70d35a5d
child-safety-demo.html	69851b0d00307009563268ab0e1e17b4fd55291786174527f14e7f721646bcc2
child-safety-regulatory-pilot.html	bcf4c2c41329686f2e624ae5e542bf6db637f44e0532781b762703705f2cb46b
children-safe-networking.html	6d4580d79f251ee664bcfdece89a99008ed9a1d0057799ee9e95d4315d197b9c
cloud-kv-peers.html	5736f8929ce91cb09cb693b65897b3efb5c2f1f1974c65bb73d4d3ab8d0a30a6
create-account-test.html	ed3175befe3e27275836268ccbf3dba55d5b9cf5c8658bfe4f4c04f6ea0b05c6
demo.html	d8d4c884a04bd7a52ea2251ee3d841a8dc5bdc7ad9e08c405546b6b88d727b2d
device-kv-install.html	df6c6657933dd3303a3dd0d84cf13173de01333ecbe10d493272dce2b3129233
economic-roadmap.html	c505c13bdea34d0e2e3dac1c0662b0b432f082b401f3a1be7575f4e66f6df90a
ecosystem-chat.html	0d07a8945fc955b3ec01889d2fbd95b0c619df3828c205b1f973bbdd9654f671
ecosystem-comparison.html	56c513264a0de08ecf887faa25a8b80756b75dd1ab34ccf1d0248e2d15232713
ecosystem-continuity.html	5924e6970e951cc99d2036509a774eb8d7a93671f0dc1ae529de005d64a70850
ecosystem-music.html	93775a1e89bd1a72895dee00e02a05f037714038fe17cd52f7ac4a3923a85aa1
ecosystem-usage.html	2104e5a83742bd9faf497a0cab7aa85667a3c9579a90d0a3d3148c763b5a8f16
ecosystem-version.html	f646d5ba1f94f16101142f39bb60dbedf3d7b21a90bd8af11fb76cb2ef48c3e0
evaluator-review.html	7564ca42a95fbcf72cd5a5f1d5370fb5d6d631d5ddc63c9abf51c4a0d356cbdf
external-chat.html	6cd8ac5bdb9572e40a1c83168d101420ee109ca89869d7788d5ac05d5bcdc40a
external-review.html	e6ed1c04bbe64da95aed617be59b66a66155b6a46cdd2e741e4c7e3cf61aca87
forgot-password-test.html	4305143b719bcd47576cdc0fe1b2d2be73fbfb8ff5e6c40a3fd2c3f461cab4c9
formalism-tests-stage-1-to-31.html	3cb16e3aa7689b2bd24a6ce1257a7875a3900dc108c8b32ee771839b31631d8f
formalisms/index.html	5228af7993e56ca360c8d7867c534a1c19701d6af42344f643c226573d56ef42
formalisms/rtg.html	1649fe8e55d5a78791fac38ceb3d37ccd4c7d9a9ceee9157b6b86bf62aad74e2
formalisms/rtg/index.html	eeaff8f2da7520eaa2e75dfd278283d2b5127181ab17d1027b57d299832f06eb
formalisms/stcm.html	e23754da447955b89d1924f92664b7a162b062dba43de909b2ca8dcc98d81ad8
framework-evaluations.html	4924709febba4add3d43301bcfb84f424ef82c2191ee3c3a4ae43aee084f0c30
genealogy-hub.html	605c1ea30f792a66a91282a692792dc584bed62938b91b109445f8a29eb4969c
generic-login-test.html	8990788dfc2ee02af18dd46148306c6b5cee373bdf99d07753e9a96649e6e129
governance-observatory.html	8c8d048fe7ee12c5fa246714f897b9e3ce5797826a3ee4998c98ff8671511e46
governance/exchange-check.html	8fe546348a8831f3376d848db3f6facc5e402beb0459f292f896c216375495e0
governance/exchange-export.html	64b230ee9023a2e9a1e5cb28c1b5075b192237ff8e5202f36eb0c90dade0df08
governed-ecosystem.html	6b28bd0b73e95e51a35e0bbf1fe397aca540af82048ae993f843c88069035ba3
governed-transitions.html	0647c4e0813eb5f5e70bd655f505fc75d053bd5502364223914bed21cd17378b
gp10-field-validation.html	8b3e802eb7b526ee84b1ffc996a0bcf179210fb5a37f67efe63fb84018f7752f
gp10-workspace-examples.html	db59d8064baec8826a14c1b31e06d4001229cf568913aef7650169bea6e6fcef
gp10-workspace.html	ca38760aaa28be974fa30984d69befdf6f413c0334555444e40f9f35a4ef8cfb
guarantees.html	ebca506eeb892a407ad3f4d2402f2523d21dc7090dfbaea04af767a625a3e527
health-capture.html	7fbe9057922d6d2c039e2bdf8871c081c8e1e5753ecdaf7912c202d8c9842eb2
heartbeat-status/index.html	c6fadff41fb349f4a7395c7b91781c60e1b8fde9e8c4f49f218bace555c7b32e
heartbeat-transition/index.html	9815a9ff14d496e9843cdc9c658e7026409ad10f731d658dd14e146498b10943
hil-accepted.html	fa216498cc904c7d2a2cf103e76de40bf4e38821d9beb79c26f169c937157302
hil-faq.html	44f44da966c70a044e804d384186d6bf745298c345a0819b0f3d60b646637b91
hil-managed-return.html	c218d4d21457e864a812a65db3a363bdcf59ba083415d0b99f2c05383d68b671
hil-receipt.html	971d1ff97c9cf9699c75232c8dae8b4710f87294bd792a06e1f684c29507045d
hil-rtg-transition-process.html	5183792ee3bbf326dbd6fea76faf346710f4083136a425d584b3814967c0b87b
hil-study-announcement.html	cb4225c5d927d023df49f12cacc53abe8b85117e23307a02a2a3b62943ecfcee
hil-study-launch.html	fd74b4f64cc3d09c1bb9494775522f2d3a8a1be3144e65ffc59f024b84b65bb5
hil-submission-review.html	15b2bab4093746754231d688468b37ef6cf068a559aa58ae0fb58910024559a9
hil/upload/index.html	a736d5f9665f2dbcec21f8b671c3fa2dced09b60f05cfe32907980470070a5a7
hugging-face-analysis.html	19eae2441dc709d0bf0afa8aadbeec46b23669c08449bfb748c1949f3dd18d3d
hugging-face.html	251088f6c86d62fe10eebf67d983bddf3b0bff8065fa4ef0d28b01c4af26c8ab
humans-as-interoperability-layer-v1.1.html	a0e4b31b6219aa87a1d56c82de2ca9be706bd6546c82b7902714ed586bc3f65f
humans-as-interoperability-layer.html	7a9b3498cbd7edbb24675f0484a4a0b78fdd32f8ff5a72bb1e26364069a4e688
humans-as-interoperability-response.html	af510fad5192ca899f2b42bcea61fedfba0504ea546839be403ddfb89ee1fb32
humans-as-interoperability-review.html	8fccc6cb6b795ff7fc699f72dc1528ddff965516f3b71efa19e6707f5222329a
hydrasafe/index.html	241f040003ae5ecfd87a99800cd2f1211981ed2a5039601e602a7984fe959764
index.html	d984d7cd2586adc6f909d7df86a7b5f0b66ca0e4ce8af4501ff4622dd826c135
integration/llm-browser-test/v1/index.html	a358106e2f1c03b6026a3c1b8242a3b2e343310602d4dbc1f2241e8c543f94c1
interlock-intr-connections.html	cd990ad08a7227a867900ed46acb19fab90d243a2c5021082921567b1a51055a
kv-seam/index.html	c7a4705a6a128787e6ca1024e735e14593c713a30fc98abddc549b6efe9f7c94
kv-seam/manifest.html	5d7dd05acf3f85df386de03abb718a3a00c99cf88cd230b9a286c8580cde0bfe
kv-testflight-projection.html	cbfffa35486902636756ebd50bdd502dabd12352728b1b3dd0610822ad04af11
legacy/demo-debug.html	868fad707a72ebcb53e9fdb2da3990cac7334206c2a3ce9d9362f6de1323b4b5
legacy/pricing.html	2287e40b344ba1208d693fca6571a498d9abdb290f1ef22a4a584475a1486f47
math-solver/index.html	0852b4a2167f85045431b8b25b86ec1c219f183441005cc226a97dfd1ee6e30e
math-solver/papers.html	6bb953122ad5fd9d38eca90d4b1eab03a20efc3f63d29d82cc7bd7ecf36a263b
methodology.html	080bb31772c2d426958ebff79f574c218a16169384d80e8402e090d158c656a7
minimum-pre-self-management-governance.html	a57e7ed89ca23e0f61842a557a589698dd86ab924d110529213c0003b0036de1
mir-roundtrip/index.html	3b14626a0905d763b70dc24e65687ebb9f8cfa7f35851c1b6a346fa773294899
my-kv-connected-accounts.html	faddaaf572bbdc87763069d6432f817f1625345718f547a0d03d20a4f2145f7f
my-kv-directory.html	f11a5812043d8e6d48096cdc807c6192ddc02b58928ada7c91215c78b6089391
my-kv-install.html	93b63188b69ba2f80030b76e620dc885957bd4e883ab27c8450d67e4382d82af
my-kv-instances.html	6a714d107da9628f621fc27b894f01590a8a5018b45c272712b293953da9a36c
my-kv.html	d84a87195052def51735eba95f8f20c6c2129366a941d968bc0f0a2f796397d2
news-releases.html	c6b592a68c51c9b9e819268222b63a615ee240bdb9b906f4dd9294c6174ec432
news-releases/ai-is-becoming-infrastructure-sovereignty-must-go-further.html	f57e312fa1c615cff65715d537076d9c7d2845a90b803e2c780930c3cfcc84cd
node-status.html	aec1ce91b774fc9a67493d98a484de2f5c8ef51ccde16b25fb59e9bc4cfb2e94
nodes.html	96f6e4b953edb492e8c8d8dc59d9fa30be576f0d61acbe95d5b6206f075b9a51
nvidia-hugging-face-governance-analysis.html	ad58fed9dc4bb37d5c57fd80af1fb03e097d8f9e4cf576ddb53ce4e15ce8832e
organizational-kv.html	8c4cf2c98449340631ff2ecb27859e47b169cd45e5abf26aa07da609dfdf8ad9
paper.html	38d566c6cf909cdae961198d962018e7220d9e4ba3b2f58e0af51e00c994e04c
papers.html	42fd5decdfa7e0d56ed21d44f28915a304481b65b64db3fc5211758664fd45d7
papers/authority-at-the-commit-boundary.html	c0d730f4af56cf9497aebba32c3484e322162e065f8919d4c630dcdc0ab58101
papers/before-you-vote/index.html	7ba0034b8e63a74fba97d6cebd691bb9a3c06246bfa59760afe740023e6ee7db
papers/chatgpt-bias-and-election-integrity/index.html	e859f5b0660e0ded4b873a288f56bb3dbb258f81c955bef28bd0ee53a3bdcac4
papers/coherent-life-and-admissible-existence/artifact/index.html	ee713fe43917388add1cea956342a730706d1b3da6ef813c7376a2a850a791fa
papers/coherent-life-and-admissible-existence/empirical-addendum-i.html	fea464f0d714e415038ac56f812c08c41fff414fb2545680b109c8f332b30fdb
papers/coherent-life-and-admissible-existence/index.html	d1f4b71b6e0e09a07abefbfe6a7eb30985b6b3c9446a985bf2092a6f9f43d158
papers/coherent-life-companion/index.html	9385ee13ceb44361e9cc74a05ca046a0389284b7e901a3de3937bc9f2e1964b0
papers/containment-is-not-governance.html	4839fd21ddb9297f57f82429cb21d728ea6ec090f8eb37c4168e360eece17c86
papers/development-without-domination/index.html	4f7e7be9ab98ad24e1a890d354b84a44eea9a2b8f1035c5ebdf436bd9761c79a
papers/developmentally-admissible-ai.html	db5719f2e618d9b2a46e5d4fe2722a514f954fc86e3953832b31217eeb88d964
papers/index.html	801cc308366bfc2b3402998efd31990212d395b26a7c01880fa97a29a1e0de72
papers/knowledgevault/conversation-continuity.html	2d24fc9794cbd434fb2c20b752de46ab233e628f33e05add8ca12890080e2dd4
papers/knowledgevault/index.html	f5bf322966a02dc0e10722c70ea0c2723e49b9b80d8da329a362fc41194f7837
papers/problem_solver/SV/final/sv-cost-reduction-2026-revised.html	f04665507874f086797694ed355f298c421ae31f528cebd2484476f76d7df6f4
papers/problem_solver/SV/raw/sv-cost-reduction-2026.html	6fb012652009aef2537356677ee54713e515dbbe7c4d29d8578cafadea1096f0
papers/single-lane-manifold-matrix-governance.html	27d5aed994b7c58c6c9b017867a48fd84b889129e804ceca3095cbea9582328b
papers/stegverse-entity-economy-convergence-signal/index.html	5353c1a698554fd8f1533ed3ca642ff58e1016186100461a584d7e5dc501a623
papers/stegverse-entity-economy-empirical-research-proposal/index.html	488f6adf44bfa0a31130042e5ab3c0ad1bb35dda26c781c19e06fe88c6dad743
papers/stegverse-entity-economy-series/index.html	4492b2970507f0b4174b2c3a3ddd63c25b1f604c7d0cfb465c6c079ccc8624a5
papers/stegverse-entity-economy-volume-ii/artifact/index.html	f60a9c29db433f92c77d82df5fa2f56df320ea126e5c322f664320897bd4bc4c
papers/stegverse-entity-economy-volume-ii/index.html	c5f864ec641be2ebe4e3058d123774b2d52fbf252f9903ebdca396c407ab9b9b
papers/stegverse-entity-economy-volume-iii/index.html	ef497fbfcc4309433c2bb20fddc681c4971cf54a24aebf677f9dfb96b0561d88
papers/stegverse-entity-economy/index.html	b1766fc30c6ccb8ef81cd2b9284bdc0f3d4b2b6dc837ae45265f7aa062734da2
papers/sv-cost-relational-analysis.html	00846219d2496e927221076cef4ef7c2cd7ab18d697729f96b49a2cf55a62cb3
papers/when-ai-services-fail/index.html	0770ce4fc81d0f5cf21d883b1882266089ed918829735e5a4f4e1bf0b9c6e06e
personal-data-control.html	a64e817457e1e59cbcce21af8eee9bea6ee87ebe2e856d3e987f727cf3c890d2
pricing-dynamic.html	785ab8b1deff6c80d4467aea24cf81f41c7b43c65aefcbda193c0a9019a7e71c
pricing-legacy.html	dbdf26149ac227fd885e0b5e895148c5c45d2001262d6ab67c06311c567adce9
pricing.html	1a038c651e1b59f58a2ec6aba40205e494481643d52e588fbc46d80396077319
product.html	d74ea3642b3b12833f3c665a9efeaec79903b960a63c0746c62d27eeea9c9ce6
providers.html	9ff2dd7cbec3f84d10947514ffd250795696c23b53870406ac09e9f4bf82dad7
public/quicktriggers.html	85d1419454aa5e078b517e4da4b7d12ef0db4767ab250013d962e2f5b3ac04e9
publisher/papers.html	36f32f5d30fd92dd979b177e2d0ae09eaddf0fa85136bd259afb473b584d80ad
publisher/papers/index.html	08151c1cb5eb8cd0b21efdac789f9becbb22c42ffa984beefa6c17a08ff734be
reconstructive-singularity.html	17c22f1bce65cdff070552c0e7536d16bdeeff8eb441dcc301844db2297df1c5
repo-standards.html	e23cea6163949e9d65d5b759a27b99c0a0754c12412b74660a23af25fa0911f2
review-authority.html	41c5c0576d4118292c004927a2a6ac03a1b8a621b204c3128239e06d2be5928f
roadmap.html	b30a810aac241f5bbfc620dd8c73eb408d8db768a11a33c8db5b6f5d33157f58
rtg-chf-foundation.html	0801195e992be98eda78a546722a85c924ddebece450bf3c5f68567dd79a75ca
services.html	9e6aa5cac1ac651569b0a5afa01f4367950e5c196f72c2f60c6a608e663d74e4
shift.html	ee38ade772efc6498113c4c5ca764256dd435c9bc70be6c1bd2051345eafc6ec
site/transition-periodic-table-fixed.html	b9e0ef0cc8181c47da54196d596f98ed6075d5d4466f06e7c2d876c4585e5c2d
site/transition-periodic-table-nav-funding.html	fb03c5704e46efe2e63c06fd8b9a2bcd34a0c027be11bad5fe75b5aa7809da6a
site/transition-table-fixed.html	0903e05dd3fdd4b7a0cc1b3d9ceba6fac3a5b339c7c6a65d60e648d2dca028e6
site/transition-table-static-fallback.html	03c2b1af974ee114c49f4b8e8cf09e65bf1d7f220c4f65ea7d79b3981d8e9aff
snippets/transition-research-nav.html	bc629f51ed8b1998609dd0c1bde7e39424717f23f54259acab300c154ec630d4
social.html	bcc7374b529d203587b3b5732a4c9282234baf3b55e7c81b4e66777932c2d66f
social/facebook.html	e8cb7336c7747dbe91da80fac68ed5f7d5e31b87e0eed0c440b905b9fa2f278c
social/linkedin.html	3b85356a4315a55195a613c3e8cd8c8754d00ea8507ca3ffb2daaf242fda2d13
sports/ncaaf/2025/championship.html	ae709e3373f7b04a4ee0e01f835108be9400ef44bc878d89e7ff5f72a1d51e79
sports/ncaaf/2025/index.html	1d21a9224d150ba0f145f20c7325498d09d5ee142ad41a08eaea2678a03e53c4
sports/ncaaf/2025/polls.html	9213c5f340458c0df40afab071e21c4257c39cda516371a69ba35beb84a0d308
sports/ncaaf/2025/standings.html	0be65b2d99a41d30e9960d0d08054ae57faf57687f2302dafc31b4d62221ff4c
sports/ncaaf/2025/team.html	ffa06e1c25c52ba58f6a714190f8bdddf359b1b24b55ff960c0f9b792bc8bc30
stage10-canonical-release.html	4654077e5fd378caf937859dab5f0794799756c69a733ef4b9db646a185a3e2e
stage6-unified-gate-results.html	3c4d286f37a372f923bbae27dcfb79c0814e2a4f51765163b1479814f1321b31
stegfin-trade.html	afff0f2117d8909cf9158b49f4edfb6cb8e22a9609fc34dd4193f25d85e5010f
stegfinco.html	3ae87b2ba338e486846c6292fb3d0b9ee9a36911a7a2c53ab9efdeb76e2e7a42
steglearn/index.html	5d8a3b2e34a5d0be4d04890cbc585d89c986e5519706fc07931158f91fc09287
stegos-apple-credential.html	da3d61d6af11e561e338cd735332c949378c71f2547ee0aaab1999782e1e07d7
stegos-bootstrap/canonical-work-runtime-consumption.html	b082cd342281a2951c6d47e39d95b39683b7f20f4684ec50846907df74111219
stegos-bootstrap/command.html	7b2c8180c59e7aebe120fdd153ea59b138cb58662364cc04b2510cd714dd77dc
stegos-bootstrap/continuity-refresh.html	26e110896b9d408005a9942cea919399fa443004d85ab51838242c883bd735ff
stegos-bootstrap/current-iphone-testflight.html	b72365b82eec1d5f37b9aa72a9c084a48912326ed50c797f73124c327aa4334c
stegos-bootstrap/ecosystem-chat-bridge.html	bdd5c9471f93bfeb625dfc86a5f5c23c92a71cdafcc1cd03bf7a8e55dbc498f4
stegos-bootstrap/erl-active-research-run.html	d5421028a1e4bae0d2f16b6592435a0d5beb7a6ad8f68da5f989d9ae98e7055c
stegos-bootstrap/help/admitted-inference.html	2f5e22c46ed21140bb60e18d1c980ef0fd580a6f5acc1c287904569436fd040b
stegos-bootstrap/help/authority-boundary.html	f74d76c2f6dccf012545221cfb3c1ce6a5e8dd049ccbb4af6a32fb736192ff85
stegos-bootstrap/help/canonical-inference-evidence.html	6f758f7997863d66bf124ff47e538b7c9af189dd60ab71b25389f144b5b99da7
stegos-bootstrap/help/continuity.html	e88bcefab8306a8021623afc1f151b0b57f3e02be0af6c88db479b3278640431
stegos-bootstrap/help/ecosystem-chat.html	2469eebbb1cd8c4a89c43c563bcf675c5285d87fa397094c750a622a8fb73204
stegos-bootstrap/help/interaction-coordinator.html	7ba7452c201fdfe5b18aeafe58814982585bc5c3364adf314ce652ef29449d47
stegos-bootstrap/help/master-records-sv001.html	9cb77d934a6cc7eb4419c3bf5c9808944ec4e83cc934351f808836efdf11c0a3
stegos-bootstrap/help/node.html	f88eebf3a26f03f7563a2543a251af5aec33ce60de276724c31aef2296dc5599
stegos-bootstrap/help/offline-shell.html	96f74b73786be8c3d686c24b425d07c6979e4e2f36dfa4e714da99a807986891
stegos-bootstrap/help/runtime-capability.html	eaec451dd68c3faa919bd2d7ccdd7f1ee32ca211b50f90b87f2f3e8f478de62b
stegos-bootstrap/help/sv001-bounded-autonomy.html	d92aa38c87fb15a68504534eab0549b5f1ecb2931408b56476109f6fcfa1525a
stegos-bootstrap/hil-activate.html	ccbbaa41a379fd1d621c04e206ac0eb86a545daaa70c2e535ba1da96001e93fb
stegos-bootstrap/hil-custody-activate.html	8708c4f7c9478b66ca0d477d8513219216947e5d28362f359406ee67cc2576c7
stegos-bootstrap/hil-esrl-activate.html	46824f47d6fe11bdaf21cbea5ca7caa8ecd0097f260cd78599a5b853ba8c61ef
stegos-bootstrap/hil-resume.html	1da604b4483e2bfce3489df73633a1400c53dac84a8b08e4949eaa74e23c363d
stegos-bootstrap/index.html	71ed3b521d7bebac4eb7aa8d444afcb64fe0df5f086cbcf58e6a47746eb727b7
stegos-bootstrap/native-resident-activate.html	1a7b5557ada7057ce9199e72506adb604f5933c6a010c560ea46ca26a2120a74
stegos-node/bootstrap-bundle-intr-delivery-v1.html	f6a566ccc94fe4eb9d94a9dba888d3ab45d634e5c2dc9e4c19ec0c5248f8c04c
stegos-node/bootstrap-bundle-materialization-v1.html	ee927bcc19054f455304de41fc3db9f0d3f83641847dc9d3b5f9f746f25c008e
stegos-node/hil-end-to-end-observation.html	ee6d9cbf607f1cea38554b84ce0d5fbce20c7967278073b32f007aa921cce610
stegos-node/index.html	4020003243c5d534f860689bd4de608b7c3c9bd948deca27832235676907df16
stegos-node/org-allocator-bootstrap-auto.html	a8f945e0b4043b71aed42171dad61106e74bb3cbe321c4cd2af3573bb3b9bb98
stegos-node/org-allocator-bootstrap-g6.html	2b58333af5175cf7f149356848d3e55df4b45c90a719d9cf9a7b29f597f5577e
stegos-node/org-allocator-bootstrap-task0010-g6-v2.html	106507b032b81d0b641ed496c0532a520749f86201bcb66dedb7456f79b685ea
stegos-node/org-allocator-bootstrap-task0010-g7-v1.html	411960da3eb867da89b7a1d469637ca1f4f81d4de3460a3196ffa8490469b44a
stegos-node/org-allocator-bootstrap-task0011-g7-v1.html	d4846cea593322ad3c65484a5afdf4da27c75c61093b7cbaa23d84b53303a250
stegos-node/org-allocator-bootstrap-task0011-g7-v2.html	dc334f30ed8774692afd5bbe71a5582112d94843e7a0c053c79e8d2a4a3f6034
stegos-node/org-allocator-bootstrap.html	2b58333af5175cf7f149356848d3e55df4b45c90a719d9cf9a7b29f597f5577e
stegos-node/org-allocator-evidence-recovery-task0010-g6-v1.html	6c8ab3d14553b024f657425e89ffb137d73574c4f4b749ad5f044f3202f4b81e
stegos-node/portable-source-bootstrap-v1.html	94bb7be54cea2c1ca0795d1034971a87573ee0c028186e069570f58e1275354f
stegos-node/services.html	c28a301664e38a0e92434f2594dd51cff79c8da6ae4fadfd139754bcfe10d2eb
stegos-node/source-package-bootstrap-v1.html	cc81e9a6f5bca724d4094be2ece4ad91c54521218411966d1a9fc880a82eb7fe
stegos-node/stegverse-me-origin-root.html	e49f469abed365cb2375f2d62d2032a81a7b1e65c59d4f22e8e6dec5747cd990
stegos-node/stegverse-me-resolver.html	d4deb825792435e159af42f2a62bd9b9b33cf048ebcb465b06631f3773f0b9a3
stegos-node/stegverse-me-services-origin.html	ecf46af107c2c42ef1ef61d40b458552de57af8e15556fdc9ceb3cf012528b4b
stegos-node/sv-dn1-bootstrap.html	1cc8fdf8af6aa070b19847267899ee05c4472614ae75fc8eb52f3fc0c13b7b48
stegos-node/sv-dn1-resident-observation-v3.html	60f57bbc35e4dc344a7ed04e0f3bc690c2899b6ec5ac1ac36c163cac8c1052d8
stegos-node/sv-dn1-resident-observation.html	6cac1e5b1b0836ea577a08bd33de0bfabed9aa77b75fdba625c5878ca2758c27
stegsocials-bounded-group-runtime-proof.html	4291a9c8d70130bd36d76e376f58f253f2899c84a001cbb040c7c28bacceee93
stegsocials-prepare.html	ac5aac07bb9b8ac95f680714641a4731dc2a32d05d292eb1b23391bf771954c3
stegverse-002-experiment.html	dfaf755034f87092a52dcdc7d1f87ae128bc50543799d72ea72dbb790b525d24
stegverse-002.html	aade9735b583403d19726d99b3816390c45357085bcdd7670f0026168d654739
stegverse-llm-console.html	91d165595ebd795e2171a1b756585d948d8ef4616992e0b8a9da229e477a5a07
stegwallet.html	befc701ff880753725966fa576c7beb80e1a76a4a20f99dfcdd98785ae4b463d
support.html	20b59e7584bae67aa7e310839eb88a35ccc8ac61fa6bf496ab62922f23b2653b
sv002-observe/index.html	1497ee6c4ab41e36f9a6c7c501c58dba6f06d85da527fc6e041376d263a6e527
sv002-observe/runtime-evidence-test.html	da7ad34c0bd7e231410de6881e3d3901fff439d410d01f943e2aaa1f69cf8fe2
sv002-rerun/index.html	e56ebf1bc50ac15ba74611326b5876fb97796c670ad5611085f09e731be5ebc8
sv002-status/index.html	02f658718efe799bf648b54d98a0602a5410b303ab4a3f290bce45e3865e30ef
task0011-same-device-kv-recovery.html	7bba69b8ca06f19845e1f4e486ff0fa43ff98a19b3fb9b956744ee7ab51d6609
team.html	2ac79f313be2510f2d44ba8f9c08a2aac8b253df23005216b21b69e7e6c91dc0
technology-induced-discovery-clustering.html	b8565b6d658580f287392d159c534948c4c0b4dc6f9d0d18513eff7737d950a2
tests/fail-closed.html	a2be293472bb480f181a7bfdb211953f8311287445b741ae3be131c2db3ddd2d
tests/governance-filter.html	109af77be551f24d44f19ac8cfa4258b22d2829ed47583aca61edce53f28ef1b
tests/index.html	7cb10935f118aeb19daa8cf553ad30477ac7ced5f9de4c52a22ddf93f144deda
tests/llm-governance-comparison.html	e0d5f018baaf5d60a9dd2511a7ff750e430e992ce6d0f1b4911cd358b9787b42
tests/receipt-replay.html	8f5d7a6ce9ebd564596dfd2796ad69733edf591a9ce27288b26878c4336676b7
tests/transition-admissibility.html	34b36188ff85f916327bc2ac570fe52a6991f0040da46d96afe7b4a8b18e8506
tga-reexamine.html	6cfaed6c91f0f24facac6c79271c15be808d52bff4025f0c86f6297fd48f360a
thought-experiments/continuity-as-reconstructable-manifold-transition.html	c10d30e8ec0d0ee57285803fc761f8e4489349ebc3b88beb7c9ab7fa7d698153
tidc-reliability.html	46d7c089feef4bb22fd6c561c5d11f78dda0914b5dd3d82ea3a61a2db14f992a
transition-dependency-closure.html	8a81d4698ec8c21270e18f34928269f8d30252a5044d286301ba63c74e997443
transition-development-status.html	dd35fd5599bd6d6d2762e6c92098969b721ac4514735973b79d0035570f1b01b
transition-discovery-public-surface/transition-development-status.html	6a37f3333e06318535fdf5dba2d0ca1a3637369c7e30b93b5aa7dbf865783ea7
transition-discovery-public-surface/transition-milestones.html	3fef3c591f25d2862ee3970e9ea91d9ad229b901df42d7e764c209755da98801
transition-discovery-public-surface/transition-release-index.html	966390cb57e34bcb691fdeb80ef6bb968c39afb3e4bf12da9a0f296710a136de
transition-discovery-public-surface/transition-release-snapshot.html	788a46ba1494ce967cfd5a77013019f8fea3a024a94e9bbd974e6d8e3ae07687
transition-discovery-public-surface/transition-replay-packet.html	3a0f13313b3433d3c9c2ddd996c1c90b201c5b98f67f7cc3563fdb01f8d0c65b
transition-discovery-public-surface/transition-table.html	33f898d9f771eb8ba10ada930687ec4e3da1ea12ee7d93ebbcced34066bec4a4
transition-discovery-public-surface/transition-verification-guide.html	a2bf9d46c6f529bba6f2461c8e37b42a562e78787db89ba4dd2c4c1e9a297ba3
transition-discovery.html	f56eeaccb6871bd70e5bef7b5382333c449a9853f7513156b821bb92aa5c5586
transition-elements/T1.html	26f19079e280d46d5c9cec2501a9cc6f4903d80c6e2f6622868f6125654c923a
transition-elements/T10.html	fc8003f69477456d7277c0e817f0e225e1294046dbea128c218be67ceca7ffd5
transition-elements/T11.html	80395b804cf76c3728cfa65547bd526f350ee062cb8763d19838ca93ee325107
transition-elements/T12.html	7dea2cae915f599447f07136493518065bd61673f433d51c4b09cb3f08b33659
transition-elements/T13.html	c11c34841897f3d0a19e973910810fcc379e0c51d79d6dddafdf2e7a4d4b8c4c
transition-elements/T14.html	6469e9ccb2fa79448ab640e6a4cb6ca2b67adf47dc3dd712c4ade9b68ad39c39
transition-elements/T15.html	f821de8205d6b0696d3cc3181758d653528be0927c5334efc8e1f671946b26d1
transition-elements/T16.html	6b1bbe8fe6302919e79d934d2238cab80463e60c89e672486e75a050cc2832d4
transition-elements/T2.html	65ba43d4a7ac0433ac72c5899c3bd6cc400d50f36d3f4c1da1550c736500e13d
transition-elements/T3.html	4c2f50e4006cf27426bca7ffc0c0e33550c3fd42e610821fdd5a3d43b438bae8
transition-elements/T4.html	2a2e0fe507bc0042adbdfa5b1fe5804348b87f68932f8d6b7b0a8121130651be
transition-elements/T5.html	4de8e3037a8efdc228db72b497bf2e286300fc29ebd910a485a30e38fc50899f
transition-elements/T6.html	824e603aceedfb5ce4ccdee8f0313720cbfa312d6167c921bff7746544be5716
transition-elements/T7.html	7f0718d092c3ddaf239e7612d7705ee83a7cb90f9a2e5f04c9c2a3b39bad7cd0
transition-elements/T8.html	94f7719fb9d1c406c547e7e56f23e74b57a06e8ce3f527c37609d3ceea8b68c2
transition-elements/T9.html	c7a68964504005e13ba432b9f64b792582ba6cf5a5afbdc95b879890acd61457
transition-elements/ae.html	ecb01c2d6e80d2c40895330a4a284f53f0948e5e4e6cd29eb96b6c9ffc1f7bb5
transition-elements/ai-block.html	75bf77963ab4f3cfc26a9b6b95521f33a68757f1db03d1bdaca556906c257095
transition-elements/bc.html	2232d1b89809ab38efe5cae34879affcb25961c0a8b42d5ad4019006554cb476
transition-elements/chf.html	bc91338274f6300254fe4aeb2afb9d42816a09eb1ca572d4469f6c087ebecf67
transition-elements/daco.html	a669351556ce7dfcae7fa00b13ee09d3a102dded3b04ad29da3cbcbc0196fda1
transition-elements/dc.html	1c57e0524a7e41caa1fb8a159912aecf0348aa30d92f41469f6734d0bb677605
transition-elements/evolve-boundary.html	872640ff852856ece86971c2ef0bfeed963b42fb747b6087ab1affbf3769ae3b
transition-elements/finco-chain.html	138587aaf0049d0e58b4afe405540d1b54fafe913abb0489aab38118bf0ebba8
transition-elements/index.html	41d599665da3624a60d27badec23ac55c1c5b407eb4dd7af17ebae2d8a944c63
transition-elements/iw.html	2b2e78239b82ecd2f19aa7b9276223dbbd76e279f194ab967a27c5177dda0b3a
transition-elements/local-composite.html	429315deecaac5cfc3b319def36c46d11d44a635acebd2e35b19099370dfa28a
transition-elements/re.html	ae09e1be8fbcc7816519fced36f514058779b8554c0dcf87ce9569ed4f1f61f5
transition-elements/replay-non-reversal.html	2b52bccf59727016fc32c7cf89fc5c3341d3e12921dfeb40f824ec6c5966ef05
transition-elements/representation-non-consequence.html	2abd9d32058284c9cda470471193c3ea2e626760ddaede0d0c06146ba7e27c4b
transition-elements/reset-boundary.html	23cc4f5c3fa85dfd478e431882bfef17c845c46fab007769f68250149c51c48e
transition-elements/role-non-transfer.html	7798e61d28d2f3b57be37587f4b8c41a716c3cb110d9ce86ec4b0005d37b1265
transition-elements/triad.html	6b0ea2ff045e894181b8bd2e461f948c3e35dd9f62fd48c6f0b2db731fc23fa8
transition-milestones.html	297bca06ecb8356f7578322a607e7fcf474cb48d5728300b4e867f32113b1bf4
transition-periodic-table.html	7f96c52082f48c6e613cf099d09ee467aa7ad0e98f0a2aa96635aedfec4bacaf
transition-proof-surface.html	e0daaf41c53de7c819d72db951ba0c905e93c8080ff23c19f5cfebdc54424dd1
transition-release-index.html	d048c9885ea66fcd16c37f0714182ca32f22793befd029dde5b6d8d025736938
transition-release-snapshot.html	9a673f48de3f6ba4e490b6ea430a9333d3d072168df5c691a1adcd38b1d48a3f
transition-replay-packet.html	d765a0c2e67301bc97979b90325cd9f6a403c34bb9c967b7d80b3be88e2afb3e
transition-self-correction-ledger.html	a0998d32cdc98c4de94041b5a47830f43e09b720cb2bc91c39925d1a6b2d0f96
transition-table-classes.html	35294fcdd7fd4b255b3b90daaa7fd618d6a3f7c3b6e5b338d78eccdc833cca26
transition-table-visual.html	e87b1bd8b6fb5a09173210d0a48bcdc258153b49d5a4bfac2ca6134b3af5d8b8
transition-table.html	973e836847b2b5f02b288de7d51fbd8f6f735a1f9a9491736fd4d24873347439
transition-verification-guide.html	be89c6d029e2f8820e8cab8c3667db6d1aeead2e2d063ffb3cb0d8bf2d7c6bd9
tt-code-representation.html	44853edb54c3eac282b492a58ad864ff1185c2de4931dc670546c09f927302f3
universal-translator.html	fe93c16f4ff43f5486f728514a28ded06ae9ee06114a66e66dd556f2f171762c
va-claim-assistant-source-grounded.html	a10175a05d51b540e266dc8d3c8c6a2674fa3fb285b687cf1a5723e36640242e
va-claims-chat.html	a936bbd6a4df753bafbf6bc6f08e347c67c9bfa048f088ae8ade3fe5cb0029f2
va-claims-guided-workflow.html	f82eb9d09979991ebb1564143d6b044a5040c63f1489b8d308aaaa11617869e6
va-disability-claim-guide.html	fe66eafe76b3c6ab84dd5984316ba389c136693c524b843d477a18b2570b469a
vault.html	d93a6e8b0f10e8c1257765a675a576398b29440dd78592bdfdc29e937385f76e
verify.html	20664fc944dc89da37e827abb3cf028a7b2824b1dd31c4d36b01725ba014f952
what-we-do.html	f8e75716ee6b8bb0cbc8a6707c51ad2d14e30432804fe918abd5b3c1225146ed
wikis.html	7c79e29bc4f824f6a17bc7a15779224a64a16cd09629bdbe2741c9fdb8818e5f
workspace.html	14306a4fb95be919189c2b36e099bf955814ca20b75c2079cb1bff524c153ec1
```
