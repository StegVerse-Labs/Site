# StegVerse-Labs / Site

Public mirror for the StegVerse ecosystem. Renders proof surfaces, transition status,
governance documentation, and product information from canonical source data.

**Live site:** https://stegverse-labs.github.io/Site/

## Python support and CI ownership

Python **3.11 or newer** is required for repository validation. The maintained
validator matrix tests Python 3.11 and 3.12. Python 3.9 is no longer supported;
its five executable catalog legs were retired in BUILD-Q-51 because setup-python
cannot provision them on the Ubuntu 26.04 hosted runner. Historical folded
workflow copies and step bodies remain archival provenance, not active legs.

Every mutable PR must have exactly one active branch pre-work claim with an
existing handoff. The validate, heartbeat-contract, and reconcile gates remain
mandatory. See [the CI cure handoff](docs/BUILD_Q51_SITE_CI_STANDING_RED_MIRROR_HANDOFF.md)
for log causes, coverage and settlement evidence.

---

## Boundary

```
formalism-tests    =  proof/test authority
StegVerse-002      =  governed deployment authority
Site               =  public mirror only
Ecosystem Chat     =  governed conversational capability interface, not proof authority or shell authority

Site publishes receipts. Site does not generate them.
Site must never become the authority for receipts, transitions, accreditation, shell execution, credentials, or repository administration.
```

### Entity Economy public series presentation

The Entity Economy public presentation preserves historical **Volume I** and **Volume II** identities, exposes **Volume III — Sovereign AI Economics** as the third Entity Economy paper: a theoretical and forward-looking economic application of Volumes I and II, and exposes the standalone **Convergence / Comparative Signal Treatment** as comparative research complementary to Volume III. The non-numbered **Entity Economy Empirical Research Proposal** accompanies the collection as the reproducible testing program for material falsifiable propositions across Volumes I–III; it contains no empirical results and is not Volume IV. The treatment is not Volume IV, an origin claim, empirical validation, a runtime result, or an authority grant. The explanatory series-introduction route remains at `papers/stegverse-entity-economy-series/`.

`Papers.html` provides discovery for the series introduction while retaining separate Volume I and Volume II paper cards. Each volume links back to the series introduction. The introduction also links to `Coherent Life and Admissible Existence` as the formal continuity/authority foundation. Existing Volume I and Volume II artifact identities, byte bindings, and publication routes remain unchanged.

The series thesis is explicitly bounded as a possible economic transition rather than an empirical forecast or guaranteed outcome: lower-cost capability, sovereign contribution control, attributable settlement, legal recognition, and broad redistribution depend on implementation, adoption, measurement, enforceable authority, market behavior, and applicable law.

Fresh independent public HTTP observation on 2026-09-17 confirmed the series-introduction served body and the `Papers.html` discovery block. The rendered introduction contained the published thesis, resolved its Volume I, Volume II, and Coherent Life links, and retained the explicit non-third-paper/non-forecast boundary. This observation does not satisfy or alter the separate Volume I PDF, Volume II artifact, or Coherent Life complete-artifact observation predicates.

Volume I has now also been independently verified as a separate predicate. The public landing serves the declared nine-page paper and the public PDF is byte-identical to the repository-bound artifact: 16,647 bytes, SHA-256 `a831891cee4c4e7a920ed6d38090672e0722b434a5941632620c3e11d8e4da95`. The observer now derives that expected identity from the checked-out repository PDF so future Volume I validation cannot drift from the artifact it is actually comparing. This does not modify or satisfy the separate Coherent Life complete-artifact predicate.

### Master Records activation boundary — 2026-10-07

Site activation must not depend on general Master Records organization records or reconstruction. The active Ecosystem Chat state machine uses organization recording for transition continuity; Master Records is limited to organization records and explicit reconstruction, and reconstruction evidence is non-gating for unrelated activation/runtime progression. Historical receipts and handoffs remain provenance and are repaired only when they are current authority surfaces.

### Ecosystem Chat boundary markers

```text
raw_shell_allowed=false
authority_required=true
rate_limit_required=true
receipt_required_for_execution=true
Restricted admin=false for public Site runtime
```

### Ecosystem Chat functional scope and expansion model

Ecosystem Chat is being developed as a governed conversational interface through
which humans and autonomous entities can discover, invoke, combine, and continue
working with capabilities. It is not defined by one LLM provider and its scope is
intended to expand by integrating provider-owned and StegVerse-native capabilities
without erasing provider identity or provenance.

The intended LLM capability is initially a distributed service across named model
sources. Named models may contribute independently; Ecosystem Chat governs source
selection, evidence, reconciliation, provenance, and the resulting answer. No
contributing model becomes final governance authority merely because it generated a
response. The unfinished 12-lane analysis may inform provider comparison and routing,
but it is not a prerequisite for defining or implementing this distributed-service
contract.

The future native Ecosystem Chat LLM is distinguished by governance participating in
reasoning and generation rather than relying primarily on reactive post-generation
guardrails:

> **No reactive guardrails. Native governance instead.**

External capability expansion preserves ownership. For example, a visual,
interactive-topology, animation, or real-time-3D capability supplied by AI SiteFlow
would remain an **AI SiteFlow capability** when invoked through Ecosystem Chat.
Ecosystem Chat supplies the governed conversational integration boundary; it does not
relabel the provider's capability as a StegVerse-native renderer.

These statements describe intended architecture and capability semantics. They do not
establish that distributed multi-LLM execution, a live AI SiteFlow endpoint, Site#242
activation, or a real external render receipt has already been observed.

---

## Site structure

### Public pages

| Page | Purpose |
|------|---------|
| [`index.html`](index.html) | Home — Ecosystem Chat entry surface, scope/expansion positioning, and current chat experience |
| [`ecosystem-chat.html`](ecosystem-chat.html) | User advancement console — local route scaffold, no shell, no credential authority, no proof authority |
| [`tga-reexamine.html`](tga-reexamine.html) | Temporal Governed Analysis “Re-examine” projection — exact source/time/rule-context/provenance/variance display with local-only media binding; projection is not ground truth or adjudicative authority |
| [`hugging-face.html`](hugging-face.html) | Public NVIDIA–Hugging Face acquisition-impact landing page — explains the pre-acquisition reference, Hugging Face capability axis, NVIDIA absorption axis, and links to the living analysis, governance paper, and technical evidence |
| [`Household-Economic-Conditions.html`](Household-Economic-Conditions.html) | Fail-closed household economic-conditions shell — household-state cards, longitudinal comparison controls, methodology breaks, and fixture-only state until governed ERL output is authorized |
| [`demo.html`](demo.html) | Execution demo — commit-boundary decision with receipt hash |
| [`stegverse-002.html`](stegverse-002.html) | StegVerse-002 / core-lite mirror — gate map, live evidence |
| [`sv002-rerun/index.html`](sv002-rerun/index.html) | Frozen v0.3 rerun request-binding surface — one exact registered-Node / Interlock/InTr admission request; downstream principal, egress and origin-return evidence remain separate gates; Master Records keeps only the organization record and reconstruction |
| [`formalism-tests-stage-1-to-31.html`](formalism-tests-stage-1-to-31.html) | Stage 1–31 proof mirror — Beta_Orionis / StegVerse-001 |
| [`stegfinco.html`](stegfinco.html) | StegFinCo — governed financial execution layer |
| [`product.html`](product.html) | Trust & Risk Systems Audit — product details |
| [`pricing.html`](pricing.html) | Pricing — rendered from canonical manifest |
| [`methodology.html`](methodology.html) | Methodology — evidence over self-attestation |
| [`about.html`](about.html) | About StegVerse |
| [`support.html`](support.html) | Support StegVerse Research |
| [`Papers.html`](Papers.html) | Papers and research |
| [`cfp/cfp.html`](cfp/cfp.html) | CFP/NCAAF current-season projection with explicit season, phase, freshness, and degraded-state semantics |
| [`stegsocials-prepare.html`](stegsocials-prepare.html) | ERL-backed StegSocials preparation surface — standard/manual draft preparation only; no social-provider call or credential resolution |

### StegVerse-002 experiment rerun request binding

`sv002-rerun/index.html` is the current-device request-binding surface for Goal `STEGVERSE-002-EXPERIMENT-RERUN-001` / COSV `50000000107000`. It reuses the registered StegVerse Node, its write-once InTr outbox, and the existing root Universal InTr service worker to bind the one immutable `REQUEST_SELF_CHARACTERIZATION` nonce to the canonical SDK manifest contract.

The Site surface is not StegVerse-002 execution authority. A successful local admission may establish authentic `REQUEST_BOUND`, Node/Interlock binding, and InTr materialization admission for that exact invocation. It does not establish the bounded EVENT_EPHEMERAL lease, WorkerCoordinator claim/fence, frozen v0.3 principal execution, governed egress/return, Master Records organization records/reconstruction, or origin return. Those states require their own same-execution receipts.

Relevant source: `stegos-bootstrap/sv002-experiment-rerun.js`, `intr-sv002-rerun-extension.js`, and `docs/STEGVERSE_002_EXPERIMENT_RERUN_MIRROR_HANDOFF.md`.

### ERL-backed StegSocials post preparation

Site projects the canonical StegSocials `stegverse.stegsocials.post-preparation/v1` capability into MyKV. The canonical owner is `StegVerse-Labs/StegSocials`; Site does not create a competing preparation or evidence authority.

MyKV exposes `02_Research/ERL` and `02_Research/StegSocials/Drafts`. Eligible ERL file entries can open `stegsocials-prepare.html`, which builds a private platform-shaped preparation bundle, preserves the ERL reference, shows the intended KV draft path, and supports copy/manual-publication completion.

```text
STANDARD
KV -> ERL -> StegSocials preparation -> private draft -> review/edit -> manual publication

PREMIUM
STANDARD + explicit entitlement -> separate governed provider release path -> automated/scheduled publication -> result/receipt
```

Automated or scheduled publication is premium and remains outside the Site preparation surface. Preparation performs no provider call, accepts no provider credential material, and does not claim that a displayed target KV path has been durably written without authentic KV write/readback evidence.

On iOS, owner-controlled file selection must be initiated synchronously inside the original tap's transient user-activation window. The portable direct-source bridge opens the native picker before any asynchronous Node-status preflight, but it verifies Node registration before reading, hashing, persisting, or queuing selected bytes. Opening the picker or selecting a file is not KV admission evidence. A static screenshot showing the selection prompt cannot establish whether the native picker opened, was dismissed, or failed to open; repeated prompt screenshots must be classified as duplicate state evidence unless independent runtime evidence distinguishes the transition. This is a transport-compatibility observation only; it does not bind the standard-flow authority model to iOS or to any particular device.

Relevant surfaces:

| File | Purpose |
|------|---------|
| [`assets/my-kv-directory.js`](assets/my-kv-directory.js) | MyKV ERL and StegSocials Drafts directory registration plus read-only directory semantics |
| [`my-kv-directory.html`](my-kv-directory.html) | ERL entry browser with Prepare post action |
| [`assets/stegsocials-post-preparation.js`](assets/stegsocials-post-preparation.js) | Local canonical-shape preparation builder, entitlement boundary, and credential-like input refusal |
| [`stegsocials-prepare.html`](stegsocials-prepare.html) | Standard preparation/manual completion UI |
| [`tests/stegsocials-post-preparation.test.cjs`](tests/stegsocials-post-preparation.test.cjs) | Deterministic ERL, tier, provider-call, and credential refusal tests |
| [`docs/ERL_STEGSOCIALS_POST_PREPARATION_CONTRACT.md`](docs/ERL_STEGSOCIALS_POST_PREPARATION_CONTRACT.md) | Site projection contract referencing canonical StegSocials ownership |
| [`docs/ERL_STEGSOCIALS_POST_PREPARATION_HANDOFF.md`](docs/ERL_STEGSOCIALS_POST_PREPARATION_HANDOFF.md) | Site integration handoff and remaining runtime predicates |

### CFP/NCAAF current-season projection

The CFP tracker uses `data/cfp-data.json` schema `2.0.0` and must distinguish current-season observations from historical material. During `PRE_CFP_RANKINGS`, current games and non-CFP polls may be shown while the CFP `rankings` array remains empty. AP, Coaches, or historical CFP rankings are never silently promoted into current CFP committee rankings; the committee Top 25 itself is observed through the ESPN rankings API's structured projection of the committee's publication, validated before it may populate `rankings`, with the official CFP rankings page recorded as the origin.

The canonical path is `scripts/fetch_cfp_data.py` → `scripts/check_cfp_data_freshness.py` → `data/cfp-data.json` → `cfp/cfp.js`. Historical rankings are never carried forward merely because a source fetch fails or a timestamp changes. The 2025 lane remains historical reference only under `sports/ncaaf/2025/`.

The scheduled/manual carrier is `.github/workflows/cfp_ingest.yml`; it reuses the same canonical ingestion and validator rather than creating a second data contract. No CFP source secret or provider API key is required. Source, CI, merge, workflow success, generated timestamps, and deployment are not equivalent to a current public source observation or public-site verification.

### NVIDIA–Hugging Face living analysis

The primary longitudinal question is whether NVIDIA expands what Hugging Face was built to do, increasingly absorbs Hugging Face into the NVIDIA stack for NVIDIA-specific strategic ends, or whether both happen at the same time.

`hugging-face.html` is the public orientation surface. `hugging-face-analysis.html` is the evidence-linked measurement surface. The fixed `nvidia-hugging-face-governance-analysis.html` remains a related governance argument rather than the longitudinal metric itself.

The substantive comparison origin is the **pre-acquisition Hugging Face reference** `B0_PRE_ACQUISITION_HF`. It is reconstructed only from retained, dated evidence that predates NVIDIA's acquisition announcement. Existing retained checkpoint `T0` remains immutable and is not rewritten into historical evidence it never contained.

Pre-existing NVIDIA relationships are part of the baseline. Hugging Face documented NVIDIA robotics collaboration before the acquisition announcement, so later NVIDIA involvement is not automatically classified as new absorption. The analysis requires evidence of new or materially increased concentration relative to the pre-acquisition state.

The final measurement is a **two-axis** baseline-deviation trajectory:

- **Hugging Face capability change** (horizontal): contraction ← pre-acquisition baseline → expansion. Component measures cover ecosystem breadth, provider/hardware neutrality, inference/deployment choice, open-access/mission reach, LeRobot/robotics breadth, and third-party ecosystem participation.
- **NVIDIA absorption** (vertical): less NVIDIA-coupled ← pre-acquisition baseline → more NVIDIA-absorbed/coupled. Component measures cover NVIDIA dependency concentration, privileged execution pathways, NVIDIA stack coupling, robotics/Physical AI coupling, strategic-direction control, and neutrality loss.

The axes are independent rather than zero-sum: Hugging Face capability can expand while NVIDIA absorption also increases. For each authentic checkpoint, the combined coordinate is the pair `(Δ Hugging Face capability, Δ NVIDIA absorption)`. Each axis uses the net count of evidence-backed component movements in its positive direction minus evidence-backed movements in its negative direction; unchanged components contribute zero. A coordinate is withheld unless every defined component on both axes has comparable retained evidence. Missing evidence is never treated as zero, and arbitrary percentages or opaque scores are prohibited.

Canonical data remains `data/nvidia-hugging-face-living-analysis.json`. Authentic retained checkpoints remain append-only; `T0` is immutable, and later `T1`, `T2`, ... checkpoints may be added only from authentic observations. Failed or absent observations remain explicit gaps. Source, merge, CI, deployment, route reachability, or the presence of observation code must never be substituted for observation evidence.

Identity, provenance, compatibility, authority/admissibility, and reconstruction remain cross-cutting controls used to verify that a claimed change is real, comparable, attributable, and reconstructable. Site is not the observation authority and grants no execution, admission, credential, publication, or governance authority.

Relevant living-analysis surfaces:

| File | Purpose |
|------|---------|
| [`hugging-face.html`](hugging-face.html) | Public acquisition-impact orientation: why the NVIDIA acquisition matters, what the pre-acquisition baseline means, and how the two axes are interpreted |
| [`hugging-face-analysis.html`](hugging-face-analysis.html) | Living metric definitions, evidence gaps, baseline state, and the Hugging Face capability / NVIDIA absorption two-axis trajectory |
| [`data/nvidia-hugging-face-living-analysis.json`](data/nvidia-hugging-face-living-analysis.json) | Canonical pre-acquisition reference, metric families, trajectory contract, evidence registry, and append-only retained checkpoints |
| [`nvidia-hugging-face-governance-analysis.html`](nvidia-hugging-face-governance-analysis.html) | Fixed long-form governance thesis and architectural argument |
| [`stegos-node/sv-dn1-resident-observation-v3.html`](stegos-node/sv-dn1-resident-observation-v3.html) | Separate technical observation/evidence capability; source presence is not runtime proof |
| [`scripts/validate_nvidia_hugging_face_living_analysis.py`](scripts/validate_nvidia_hugging_face_living_analysis.py) | Deterministic pre-acquisition-baseline, immutable-T0, metric-family, two-axis, evidence, page, and README validator |
| [`docs/NVIDIA_HUGGING_FACE_ANALYSIS_MIRROR_HANDOFF.md`](docs/NVIDIA_HUGGING_FACE_ANALYSIS_MIRROR_HANDOFF.md) | Canonical bounded handoff and completion predicates |

### StegOS same-device operational cards

`stegos-bootstrap/` provides the same-device operational-card UX used to retain and
reuse completed local workflow data without turning Site into an authority plane.
The explicit offline shell includes `persistent-card-ux.js`, the exact canonical
Master Records G23 recovery module, the automatic same-device recovery carrier, and
all eleven card-help routes. The current service-worker propagation generation is
`stegos-web-bootstrap-v16`. v16 imports the exact released v13 runtime predecessor plus
the HIL portable WorkerCoordinator bridges. The HIL activation surface pins both the
worker script URL and local receiver route to protocol `HIL_BROWSER_EVIDENCE_V16`,
requires the receiver to echo that protocol with the exact request/context bindings,
and reports the specific mismatched field if convergence fails. A stale pre-v16
controller therefore cannot silently satisfy the current activation contract. The
roll-forward preserves existing IndexedDB, browser context, and portable
WorkerCoordinator checkout lineage; it does not mint a second claim/fence or create
another runtime, scheduler, heartbeat, WorkerCoordinator, InTr boundary, or custody
implementation.

The normal Master Records path first reuses an exact same-device persisted SV001 proof
when one is available. For the legacy canonical G23 execution whose complete proof
snapshot predates persistent-card retention, the current-iPhone bootstrap makes an
automatic deterministic, hash-verified recovery attempt from the existing same-device
journal. The recovery target is only canonical G23,
`sha256:81a078eeeacffb8fc86d287d7aaa8a9904c6f53973471dad7f6d7c3fa6818a35`;
G24 remains retained duplicate non-custodial evidence and is never substituted. The
exact recovery module and custody package remain owned by `master-records/orchestration`
and are projected byte-for-byte into Site.

Recovery does not grant custody authority. An exact retained proof or successful
unique recovery supplies source material only. Once that exact canonical G23 source
is available, the same-device carrier now performs **automatic machine-governed
continuation** by invoking the already-existing
`StegOSWebBootstrap.executeMasterRecordsSv001Custody()` path. That executor derives a
current reference from the existing HB32 independent oscillator, constructs the
non-authorizing HB-derived carrier binding, and requests a fresh write-once root
Universal InTr decision for this exact organization-record/reconstruction transition
before any Master Records organization-record write. The prior SV001 receipt and the recovery result remain
non-authorizing evidence inputs; neither is reused as authority for the next state
change.

If exact retained journal material is incomplete, inconsistent, ambiguous, or does
not uniquely reproduce the canonical source hash, recovery fails closed and exact
manual proof import remains a source fallback. If exact G23 is present but fresh root
InTr governance is denied, missing, mismatched, or times out—or if Master Records
organization records/reconstruction do not return PASS—the automatic continuation fails closed
with the exact source retained for a later existing page/resume lifecycle opportunity.
It does not rerun terminal SV001, synthesize G23, mint replacement authority, or start
a new scheduler.

The SV001 Master Records organization-record/reconstruction step is a machine-owned
transition even when the execution surface is the current iPhone. Interlock/InTr
admits that transition; Master Records keeps the organization record. Before the Site
same-device carrier may invoke the canonical Master Records portable organization-record
module or append organization-record and reconstruction state, the exact
`SV001_MASTER_RECORDS_ORGANIZATION_RECORD_AND_RECONSTRUCTION` transition (its
pre-migration identifier is still accepted from already-deployed peers) must receive a
fresh, write-once admission from the existing root Universal InTr service worker. The
admission is bound to the registered Node/Interlock, exact canonical G23 source
receipt hash, machine-governed authority class, and current HB-derived carrier
reference. Missing, mismatched, stale, or partial admission fails closed before
any Master Records organization-record write. Historical organization-record/reconstruction entries are not
grandfathered: an idempotent replay may return PASS only when the same local journal
also retains and validates the matching contemporaneous InTr admission.
Organization-record/reconstruction state without that admission fails closed and must not be repaired
by minting a replacement admission, inferring authorization from G23, or rerunning
terminal SV001. Admission-only state is likewise partial and requires explicit
recovery rather than later reuse.

This path adds no human approval checkpoint and does not create a second InTr runtime,
scheduler, WorkerCoordinator, credential path, heartbeat, oscillator, or custody
authority. The human iOS interaction queue does not authorize or block this
machine-owned transition. No second user-operated device is required;
`CURRENT_USER_IPHONE` remains the intended physical execution surface. HB32 provides
timing/reference/correlation only and grants no execution or transition authority.

Offline caching, same-device UI persistence, and the presence of recovery-capable
source do not establish authentic recovery or a Master Records organization record. Source/CI/merge,
validation, cache generation, publication, or deployment do not prove that the current
iPhone recovered G23, received a contemporaneous root-InTr ALLOW, wrote the Master
Records organization record, reconstructed PASS, or produced an SV002 disposition. Site remains
an exact materialization/persistence carrier only; WorkerCoordinator claim/fence
ownership, TV/TVC credential authority, the Master Records organization record, and
InTr transition authority are unchanged.

Relevant source surfaces:

| File | Purpose |
|------|---------|
| [`stegos-bootstrap/persistent-card-ux.js`](stegos-bootstrap/persistent-card-ux.js) | Same-device card persistence, completed/incomplete presentation, Copy Text controls, help links, and exact retained SV001-proof discovery |
| [`stegos-bootstrap/master-records-sv001-recovery.js`](stegos-bootstrap/master-records-sv001-recovery.js) | Exact canonical `master-records/orchestration#81` deterministic G23 retained-journal recovery module; recovery only, no custody authority |
| [`stegos-bootstrap/master-records-auto-recovery.js`](stegos-bootstrap/master-records-auto-recovery.js) | Same-device carrier that reuses/reconstructs exact G23 and automatically continues into the existing fresh-root-InTr-governed custody/reconstruction executor |
| [`stegos-bootstrap/master-records-sv001-custody-package.json`](stegos-bootstrap/master-records-sv001-custody-package.json) | Exact canonical Master Records package, including G23 recovery target, lineage requirements, and reconstruction-ledger semantics |
| [`stegos-bootstrap/stegos-bootstrap.js`](stegos-bootstrap/stegos-bootstrap.js) | Same-device browser carrier that derives the current HB32 reference, constructs the exact Node-bound machine-governed SV001 custody trigger, and obtains root Universal InTr admission before nested custody execution |
| [`stegos-bootstrap/service-worker.js`](stegos-bootstrap/service-worker.js) | v16 propagation wrapper; imports the exact v13 runtime predecessor and HIL portable bridges, then uses immediate activation/client claim so installed clients can converge without clearing local state |
| [`stegos-bootstrap/hil-activate.html`](stegos-bootstrap/hil-activate.html) | Same-device HIL activation/export surface; pins the v16 worker script/route, forces uncached update resolution, validates protocol + request + browser context, and exports exact request-bound evidence |
| [`stegos-bootstrap/hil-browser-receiver.js`](stegos-bootstrap/hil-browser-receiver.js) | v16 request-bound HIL browser receiver that validates and reuses the retained portable WorkerCoordinator checkout without minting a second claim/fence |
| [`stegos-bootstrap/service-worker-v13-runtime.js`](stegos-bootstrap/service-worker-v13-runtime.js) | Exact released v13 service-worker runtime predecessor containing the existing device-local governed endpoints and Master Records no-retroactive-authorization implementation |
| [`intr-service-worker.js`](intr-service-worker.js) | Existing root Universal InTr runtime (Interlock/InTr admission) carrying the existing KV and HIL profiles and the bounded `MasterRecords:SV001Custody` profile |
| [`stegos-bootstrap/help/`](stegos-bootstrap/help/) | Per-card purpose, remediation, and troubleshooting pages cached for offline use |
| [`docs/STEGOS_PERSISTENT_CARD_UX_MIRROR_HANDOFF.md`](docs/STEGOS_PERSISTENT_CARD_UX_MIRROR_HANDOFF.md) | Canonical bounded handoff and completion predicates for Site issue #1000 |
| [`docs/MR_SV001_CURRENT_IPHONE_CUSTODY_MIRROR_HANDOFF.md`](docs/MR_SV001_CURRENT_IPHONE_CUSTODY_MIRROR_HANDOFF.md) | Master Records same-device organization-record boundary and authentic-runtime requirements |
| [`scripts/validate_stegos_persistent_card_ux.py`](scripts/validate_stegos_persistent_card_ux.py) | Deterministic source/offline-shell/recovery/automatic-progression completeness validator |
| [`scripts/check_mr_sv001_intr_governance.py`](scripts/check_mr_sv001_intr_governance.py) | Deterministic fail-closed validator for the HB-derived carrier, root-InTr admission, automatic continuation, and Master Records organization-record governance chain |

### Temporal Governed Analysis projection

The TGA Site surface projects canonical Temporal Governed Analysis records without becoming their truth or adjudication authority.

| File | Purpose |
|------|---------|
| [`tga-reexamine.html`](tga-reexamine.html) | Human-readable projection separating observed/encoded events, governing context, evaluation, uncertainty, and provenance |
| [`assets/tga-reexamine.js`](assets/tga-reexamine.js) | Browser renderer and user-local video binding via `URL.createObjectURL`; no external media acquisition |
| [`data/tga/tga-site-sample.json`](data/tga/tga-site-sample.json) | Synthetic bounded counterfactual sample preserving exact temporal window, unresolved evidence, authority effect, and custody posture |
| [`scripts/check_tga_site_projection.py`](scripts/check_tga_site_projection.py) | Deterministic validator for the projection contract and non-authorizing boundaries |
| [`docs/TGA_SITE_PROJECTION_MIRROR_HANDOFF.md`](docs/TGA_SITE_PROJECTION_MIRROR_HANDOFF.md) | Canonical goal handoff, merge/validation evidence, invariants, and downstream continuation |

TGA boundary rules:

```text
canonical_representation != canonical_reality
encoding_precision != correctness
media_reference != media_custody
counterfactual_projection != historical_applicability
unresolved_evidence = unresolved
Site_TGA_authority_effect = NONE_PROJECTION_ONLY
```

The Site renderer does not grant legal, officiating, enforcement, publication, custody, or adjudicative authority. Public deployment/reachability is separate evidence and must not be inferred from source merge.

### Ecosystem chat activation

| File | Purpose |
|------|---------|
| [`assets/ecosystem-chat.js`](assets/ecosystem-chat.js) | Browser-side text-only console logic, local route scaffold, restricted-admin detection, fail-closed gateway adapter |
| [`docs/ECOSYSTEM_CHAT_GATEWAY_CONTRACT.md`](docs/ECOSYSTEM_CHAT_GATEWAY_CONTRACT.md) | Backend activation contract for `POST /api/ecosystem-chat`, allowed-task routing, and receipt boundary rules |
| [`docs/ECOSYSTEM_CHAT_FORM_GATEWAY_MODEL.md`](docs/ECOSYSTEM_CHAT_FORM_GATEWAY_MODEL.md) | Browser form model for StegVerse-org/SDK entry, manifest window, receipt window, and dropdown-limited fields |
| [`docs/ECOSYSTEM_CHAT_BOUNDARY_CHECK.md`](docs/ECOSYSTEM_CHAT_BOUNDARY_CHECK.md) | Local verification task for public links, no-shell/no-credential language, authority-required state, and receipt-required fixtures |
| [`docs/ECOSYSTEM_CHAT_SDK_BACKEND_HANDOFF.md`](docs/ECOSYSTEM_CHAT_SDK_BACKEND_HANDOFF.md) | Backend handoff for SDK intake checks over fields, manifest, and receipt_window layers |
| [`docs/ECOSYSTEM_CHAT_ACTIVATION_STATUS.md`](docs/ECOSYSTEM_CHAT_ACTIVATION_STATUS.md) | Current local-simulation status, installed surfaces, and next backend milestone |
| [`fixtures/ecosystem-chat/request.example.json`](fixtures/ecosystem-chat/request.example.json) | Example gateway request payload for backend implementers |
| [`fixtures/ecosystem-chat/response.example.json`](fixtures/ecosystem-chat/response.example.json) | Example gateway response payload with null receipt state before backend activation |
| [`fixtures/ecosystem-chat/sdk-form-payload.example.json`](fixtures/ecosystem-chat/sdk-form-payload.example.json) | Canonical SDK form payload preserving fields, manifest, and receipt_window layers |
| [`fixtures/ecosystem-chat/sdk-backend-response.example.json`](fixtures/ecosystem-chat/sdk-backend-response.example.json) | Canonical SDK backend response payload with receipt_id null before backend activation |
| [`scripts/check_ecosystem_chat_boundary.py`](scripts/check_ecosystem_chat_boundary.py) | Static checker for the public boundary across page, JavaScript, docs, public links, and fixtures |
| [`scripts/check_ecosystem_chat_contract.py`](scripts/check_ecosystem_chat_contract.py) | Static checker for the console page, gateway adapter, README index, and receipt boundary contract |
| [`data/headless-tasks/ecosystem-chat-boundary-check-v1.json`](data/headless-tasks/ecosystem-chat-boundary-check-v1.json) | Declared task wrapper for `python scripts/check_ecosystem_chat_boundary.py` using the existing headless task registry |
| [`data/headless-task-registry-v1.json`](data/headless-task-registry-v1.json) | Registry containing `ecosystem-chat-boundary-check-v1` |
| `github/workflows/check-ecosystem-chat.yml` | Workflow path shown without leading dot; runs the Ecosystem Chat contract checker on relevant pushes, pull requests, and manual dispatch |
| [`iosnoperiod/iosnoperiod.md`](iosnoperiod/iosnoperiod.md) | iOS no-leading-dot handling note for workflow paths |
| [`iosnoperiod/workflow-map.json`](iosnoperiod/workflow-map.json) | Canonical-to-iOS workflow path manifest |
| [`docs/ECOSYSTEM_CHAT_SCOPE_MIRROR_HANDOFF.md`](docs/ECOSYSTEM_CHAT_SCOPE_MIRROR_HANDOFF.md) | Public functional-scope contract: distributed named-source LLM target, native governed LLM distinction, and provider-owned capability expansion |

Direct contract verification command:

```bash
python scripts/check_ecosystem_chat_contract.py
```

Direct boundary verification command:

```bash
python scripts/check_ecosystem_chat_boundary.py
```

### Ecosystem visual render transport

The visual-render transport is a provider-neutral interface between the canonical
`stegverse.ecosystem_visual_projection/v1` document and an optional 2D/3D renderer.
A request binds the exact projection ID/hash, exact source event IDs, requested
renderer capabilities, correlation refs, and intent-only interaction policy. A
receipt binds the request hash, projection hash, renderer/provider identity,
capabilities actually used, render artifact identity/hash or bounded locator,
status, provenance, and selection/refinement intents.

The renderer role is always `PROJECTION_ONLY`. The transport fails closed on
projection or request hash mismatch, source-event mismatch, capability escalation,
missing rendered-artifact identity, or any attempted admission, credential,
publication, custody, execution, evidence, or canonical-event mutation authority.
Provider endpoints and credentials are deployment configuration and are not embedded
in canonical request fixtures.

| File | Purpose |
|------|---------|
| [`schemas/ecosystem-visual-render-request.schema.json`](schemas/ecosystem-visual-render-request.schema.json) | Canonical render-request binding and non-authorizing interaction policy |
| [`schemas/ecosystem-visual-render-receipt.schema.json`](schemas/ecosystem-visual-render-receipt.schema.json) | Returned render receipt, artifact/provenance binding, and all-false authority contract |
| [`assets/ecosystem-visual-render-transport.js`](assets/ecosystem-visual-render-transport.js) | Deterministic hashing, request construction, and fail-closed request/receipt validation |
| [`scripts/check_ecosystem_visual_render_transport.py`](scripts/check_ecosystem_visual_render_transport.py) | Source/README completeness and deterministic Node contract verifier |
| [`docs/ECOSYSTEM_VISUAL_RENDER_TRANSPORT_MIRROR_HANDOFF.md`](docs/ECOSYSTEM_VISUAL_RENDER_TRANSPORT_MIRROR_HANDOFF.md) | Focused continuation, runtime boundary, and next live-integration seam |

Source or CI validation does not prove a live renderer endpoint, Site#242 runtime
activation, a Master Records organization record, public rendering, or downstream publication.

### Public positioning

| Document | Purpose |
|----------|---------|
| [`docs/public-positioning/ai-safety-to-transition-admissibility.md`](docs/public-positioning/ai-safety-to-transition-admissibility.md) | External bridge from AI safety framing to StegVerse transition admissibility, GLM, EVIDE, and runtime governance |

### Publisher-to-Site paper mirror

| File | Purpose |
|------|---------|
| [`docs/SITE_MIRROR_HANDOFF.md`](docs/SITE_MIRROR_HANDOFF.md) | Current handoff and task source of truth for Publisher-to-Site mirror activation |
| [`docs/SITE_ECOSYSTEM_MANAGEMENT_HANDOFF.md`](docs/SITE_ECOSYSTEM_MANAGEMENT_HANDOFF.md) | Ecosystem-managed continuation handoff for selecting the next safe build action without prior chat context |
| [`docs/SITE_MIRROR_LIVE_VERIFICATION.md`](docs/SITE_MIRROR_LIVE_VERIFICATION.md) | Live verification packet and evidence requirements before activation |
| [`docs/SITE_MIRROR_ACTIVATION_STATUS.md`](docs/SITE_MIRROR_ACTIVATION_STATUS.md) | Activation-state tracker for the mirror system |
| [`docs/README_SITE_PAPERS_MIRROR.md`](docs/README_SITE_PAPERS_MIRROR.md) | Mirror protocol and operational notes |
| [`docs/SITE_PAPER_DISPLAY_POLICY.md`](docs/SITE_PAPER_DISPLAY_POLICY.md) | Public display policy and source-of-truth boundary |
| [`scripts/mirror_papers.py`](scripts/mirror_papers.py) | Mirror generator for paper files, aliases, indexes, and manifest metadata |
| [`scripts/check_paper_display_policy.py`](scripts/check_paper_display_policy.py) | Policy/config checker for mirror readiness |
| [`scripts/check_papers_manifest_metadata.py`](scripts/check_papers_manifest_metadata.py) | Manifest metadata checker for live mirror activation |
| [`scripts/check_site_ecosystem_management_handoff.py`](scripts/check_site_ecosystem_management_handoff.py) | Verifies the ecosystem-managed continuation handoff, pending activation boundary, and next-action rules |
| [`papers/papers_manifest.json`](papers/papers_manifest.json) | Current checked-in paper manifest; must be regenerated by the live mirror before activation |

Current mirror state:

```text
Goal: Continue building without manual actions needed through completion OR until task handoff and task completion is capable of being handled by the ecosystem's own management.
Source of truth: GCAT-BCAT-Engine/Publisher/papers
Target mirror: StegVerse-Labs/Site/papers
Activation state: pending Publisher/Site closure evidence
Management state: ecosystem-managed continuation ready after docs/SITE_ECOSYSTEM_MANAGEMENT_HANDOFF.md and scripts/check_site_ecosystem_management_handoff.py pass
Current delta: checked-in manifest remains pending live Publisher dispatch and Site mirror evidence before activation can be claimed
```

Note: the workflow path starts with a leading dot in the repository. It is shown here without the leading dot as requested: `github/workflows/mirror-papers.yml`.
Note: the Ecosystem Chat workflow path also starts with a leading dot in the repository. It is shown here without the leading dot as requested: `github/workflows/check-ecosystem-chat.yml`.

### Transition pages

| Page | Purpose |
|------|---------|
| [`transition-proof-surface.html`](transition-proof-surface.html) | Proof progression, verified task chain, source artifacts |
| [`transition-release-index.html`](transition-release-index.html) | Release index — all 31 stages, current release state |
| [`transition-development-status.html`](transition-development-status.html) | Current gate, next integration target, SV002 status |
| [`transition-verification-guide.html`](transition-verification-guide.html) | How to verify receipts, task chains, proof artifacts |

### Coherent transition threshold

The coherent-transition threshold posture is derived from committed heartbeat,
repository-orchestration, and repository-task evidence. The threshold activation
task's own expected pre-threshold validator failure is observation evidence, not an
independent readiness blocker; counting it as one would create a circular condition
where the threshold could never become established because it was not already
established.

Only that self-observation is excluded from the independent blocker set. All other
heartbeat, repository-task, runtime, provider-usage, Master Records organization-record,
and reconstruction blockers remain fail-closed. Removing the circular self-block does
not establish `THRESHOLD_ESTABLISHED`, does not prove runtime execution, and grants
no execution, activation, publication, custody, scientific-claim, or biological-
classification authority. Authentic sovereign-carrier execution and required
custody/reconstruction evidence must still satisfy their canonical predicates before
any dependent activation transition can advance.

### Sovereign endpoint activation readiness

The canonical Ecosystem Chat production route is the StegVerse-owned local/private
runtime carried through the existing WorkerCoordinator/heartbeat lane and TV/TVC
route authority. For that local route, credential authority remains `TV/TVC` and the
credential requirement is `NONE`.

Master Records bearer tokens, provider credentials, GitHub tokens, hosted inference,
or a provider-specific stable domain are not canonical activation prerequisites.
The legacy readiness state string `CONFIGURATION_AND_PERSISTENT_EXECUTION_REQUIRED`
is retained only as compatibility vocabulary for existing Site consumers; it must
not be interpreted as requiring those superseded credentials.

Current activation remains fail-closed on authentic sovereign-carrier execution,
private endpoint observation, same-execution E1/E2 evidence, measured usage
persistence, provider-usage reconstruction PASS, transition reconstruction PASS,
an immutable zero-blocker verified receipt, Site activation completion, and verified
downstream propagation. Source, CI, local-model implementation, route-admission
source, or a readiness-record update does not satisfy those predicates.

---

## Provider-independent runtime and recovery boundary

The public Site surface is `https://stegverse.org/`. Site #497 / COSV `50000000102000` records the current runtime and recovery posture in machine-readable source rather than inferring it from a historical provider receipt.

```text
canonical runtime = RESIDENT_STEGVERSE
production continuity third-party dependency = false
activation third-party dependency = false
automatic third-party runtime selection = false
Cloudflare quick tunnel required = false
Cloudflare quick tunnel canonical runtime carrier = false
GitHub Actions runtime required = false
GitHub Actions runtime authority = NONE
```

Older Render and `trycloudflare.com` observations remain provenance. `data/third-party-dependency-inventory-supersession.json` marks the retired requirement observations `HISTORICAL_SUPERSEDED`; they are not current dependency, endpoint, liveness, or runtime evidence.

Provider-neutral recovery source is defined by `data/dns-edge-portability.json` and `data/source-publication-recovery.json`. `scripts/materialize_site_recovery_bundle.py` materializes `STEGVERSE_SITE_RECOVERY_BUNDLE_V1` from a local checkout into `build/site-recovery-bundle/source`, emits SHA-256 path hashes in `build/site-recovery-bundle/manifest.json` and `build/site-recovery-bundle/SHA256SUMS`, and requires no GitHub API, GitHub Actions, network access, or provider credentials. `scripts/check_site_recovery_bundle_manifest.py` rematerializes and verifies the bundle deterministically.

Repository or CI materialization proves only that the recovery bundle can be constructed from the exact checkout. It does **not** prove that the bundle has been retained outside GitHub, restored without GitHub, published through a non-GitHub origin, rebound through DNS/TLS, or observed as a resident/provider-neutral public rendezvous. Those remain separate authentic evidence requirements.

Relevant surfaces:

- `data/third-party-runtime-cutover-current.json`
- `data/third-party-dependency-inventory-supersession.json`
- `data/dns-edge-portability.json`
- `data/source-publication-recovery.json`
- `data/site-recovery-bundle-materialization.json`
- `scripts/check_no_required_third_party_runtime.py`
- `scripts/check_third_party_dependency_reconciliation.py`
- `scripts/check_dns_edge_portability.py`
- `scripts/check_source_publication_recovery.py`
- `scripts/materialize_site_recovery_bundle.py`
- `scripts/check_site_recovery_bundle_manifest.py`
- `docs/SITE_497_STEGGATE_DEPENDENCY_RECONCILIATION_MIRROR_HANDOFF.md`

### MyKV service federation source status

The active child owner for the provider-neutral MyKV federation source is `STEGOS-DEVICE-KV-SKAP-ROUNDTRIP-001` (COSV `50000000102000`). `KV-CONNECTION-REVALIDATION-WORKER-001` is retained only as root lineage for this slice.

`assets/my-kv-service-federation.js` defines non-secret service/account bindings, provenance-preserving unified projections, SKAP-first account-onboarding requests, provider-capability discovery requirements, and fail-closed `PENDING_INTERLOCK_INTR` defaults. Credential custody remains TV/TVC + SKAP; provider operation admission remains Interlock/InTr. Site does not become credential, provider, transition, or custody authority.

The canonical child transport may execute as a bounded `EVENT_EPHEMERAL` StegOS/Node invocation. Retained Node identity/genesis/continuity persists, but this source does not require an always-on receiver, continuously resident transport process, TestFlight deployment, hosted runtime fallback, or a second user-operated device merely to prove the data path.

Source and CI validation do **not** prove provider authorization, a live account connection, synchronization, AI-corpus admission, external mutation, SKAP custody execution, four-hop InTr receipt lineage, exact terminal readback, or runtime activation. Authentic completion remains one admitted `DEVICE -> KV -> SKAP -> KV -> DEVICE` event with four adjacent receipt hashes and exact SKAP/KV readback.

Relevant bounded surfaces:

- `assets/my-kv-service-federation.js`
- `tests/my-kv-service-federation.test.cjs`
- `docs/MY_KV_SERVICE_FEDERATION_CONTRACT.md`
- `docs/MY_KV_SERVICE_FEDERATION_IMPLEMENTATION_MIRROR_HANDOFF.md`

### MyKV iPhone install surface

`my-kv-install.html` and `my-kv.webmanifest` are the single owner-facing iPhone installation surface. A normal browser visit remains non-installing; after Home Screen/standalone launch, MyKV loads the canonical Node-continuity loader, which brings the existing StegOS bootstrap implementation, device-local continuity/autostart, Node-continuity implementation, and resident-health client onto the same origin. MyKV diagnoses the resident substrate, performs only bounded device-install repair when required, and opens canonical `my-kv.html` only after resident health is `HEALTHY` with a valid registered Node.

There is no separate owner-facing StegOS website or second StegOS installation step. StegOS remains the minimal resident device/runtime substrate underneath MyKV. MyKV remains distinct from the KnowledgeVault itself and from the selected storage host.

Installing or repairing the resident substrate does not create, reinstall, replace, renumber, migrate, rehost, connect, synchronize, or otherwise materialize a KnowledgeVault. KV storage-host choices are held behind resident-substrate health and are exposed only after healthy Node readback. Existing DEVICE_KV, provider, credential, Interlock/InTr, custody, and activation boundaries remain separate. Source, CI, merge, and deployment do not prove MyKV has been installed on the physical current iPhone or that resident health has been observed there.

Relevant bounded surfaces:

- `my-kv-install.html`
- `my-kv.webmanifest`
- `assets/stegverse-node-continuity.js`
- `assets/stegos-resident-health.js`
- `cloud-kv-peers.html`
- `assets/icons/mykv-icon-192.png`
- `assets/icons/mykv-icon-512.png`
- `tests/test_mykv_installable_surface.py`
- `tests/test_stegos_resident_health.py`
- `docs/MYKV_IOS_INSTALLABLE_SURFACE_MIRROR_HANDOFF.md`
- `docs/STEGOS_RESIDENT_HEALTH_REPAIR_MIRROR_HANDOFF.md`

### MyKV storage endpoint v2 source status

The Add KV surface now models storage as an endpoint selected independently from KV identity. `assets/kv-storage-endpoint-manager.js` emits additive v2 create/adopt requests for `DEVICE`, `CLOUD`, `NETWORK`, and `REMOVABLE` classes while keeping all new instances `NOT_CONNECTED` and `PENDING_INTERLOCK_INTR` until separately admitted execution exists. The selector currently includes This Device, iCloud Drive, Google Drive, Microsoft OneDrive, Dropbox, NAS / Network Storage, and Removable Storage.

The existing cloud v1 manager remains a compatibility surface rather than being rewritten. In particular, the already-emitted Google Drive KV #2 lineage `SITE-CLOUD-KV-4347408852127319cbda574f02e03edb` is preserved and is not regenerated by the v2 UI. The prepared Google Drive action continues through the legacy manager/transport path; v2 normalization is view-only and does not change the original request ID or schema.

Storage endpoint and access adapter are separate dimensions. A Google Drive-backed KV can therefore retain the same instance identity and provenance whether a specific device reaches it through iOS File Provider or a provider-native adapter. Site source/CI does not prove provider access, CONNECT/VERIFY, instance materialization, relationship mutation, data movement, replication, AI-corpus exposure, or runtime activation.

Relevant bounded surfaces:

- `assets/kv-storage-endpoint-manager.js`
- `cloud-kv-peers.html` (compatibility route, user-facing **Add KV**)
- `tests/kv-storage-endpoint-manager.test.cjs`
- `docs/KV_STORAGE_ENDPOINT_V2_MIRROR_HANDOFF.md`
- `.github/workflows/cloud-kv-peer-manager.yml`

### ERL KV provider-proof projection

Site's existing MyKV ERL and StegSocials preparation path now references the completed native ERL writer, authenticated provider write, manifest-last ordering, exact provider-byte readback, retained provider-operation receipt `bb74904fcd8169829c78bdc1c0d64905b33243c2c22852565c13e614abcd1fa8`, and Master Records reconstruction under `SS-ERL-KV-PROPAGATION-VERIFICATION-001`.

The bounded projection is validated by `scripts/check_erl_kv_provider_proof_projection.py` and documented in `docs/ERL_KV_PROVIDER_PROOF_SITE_PROJECTION_MIRROR_HANDOFF.md`. It does not replay the provider operation or claim Site runtime activation, publication, deployment, or propagation from documentation alone.


### StegSocials standard-flow evidence export

After a standard ERL-backed draft is admitted through canonical KV on any eligible StegOS transport node and the exact stored bytes are independently read back and SHA-256 verified, `stegsocials-prepare.html` enables a one-tap portable JSON evidence export. The `stegverse.site.stegsocials-standard-flow-evidence/v1` record binds the preparation bundle, canonical KV admission, canonical path, hash, size, and exact-content readback.

The export requires no physical-device identity, device attestation, user-agent authority, client-platform authority, or device-local identity claim. User verification/authority remains KV/SKAP only; the transport node is non-authoritative and interchangeable. The export does not infer a cloud/provider read, performs no provider call, contains no credential material, grants no publication authority, and does not cross into premium automated publication. Source and CI validation do not substitute for authentic canonical KV admission/readback and a retained evidence JSON observation on an eligible StegOS transport node.

### Canonical Node IndexedDB schema compatibility

The shared browser-local Node database `stegos-node-v1` has one canonical compatibility target: version 3 with stores `meta`, `receipts`, and `intr_outbox`. `assets/stegos-node-idb-schema-compat.js` performs an additive migration for legacy v1 and malformed v2 databases; it does not delete the database or stores and does not replace existing registration or Receipt #1 rows.

Runtime entrypoints that use the shared Node database establish this compatibility layer before the first opener. Existing implementation source is retained behind parser-time bootstrap wrappers so prior Node, bootstrap, HIL, Master Records, and continuity contracts remain independently validated. `scripts/check_stegos_node_idb_entrypoint_alignment.py` exhaustively checks repository HTML entrypoints and fails closed when a helper opener can run before a migration-safe first opener.

This source repair does not establish deployment, live propagation, physical current-iPhone execution, ERL admission/readback, StegSocials draft persistence, or evidence export. The current browser-local Node state must be preserved: do not clear site data or re-register the device as part of migration validation. Exactly one authentic current-iPhone retry is permitted only after merge and live-source propagation are independently observed.

### Resident StegOS health and bounded repair

`assets/stegos-resident-health.js` remains the canonical same-origin resident device-health client for the minimal StegOS/Node substrate. For MyKV, `assets/stegverse-node-continuity.js` now loads the existing StegOS bootstrap implementation and device-local continuity/autostart before canonical Node continuity and resident health, so MyKV can diagnose and bounded-repair the resident substrate in place without a separate owner-facing StegOS installation destination.

The diagnostic is observational: it reports local runtime readiness, existing Node identity/registration, device-continuity visibility, schema-loader compatibility, StegOS service-worker state/freshness, governed transition-surface availability, and only KV relationship state already visible on the current page. It does not issue a DEVICE_KV query, provider operation, or KV mutation merely to enrich the health result.

On standalone MyKV launch, if repair is required, MyKV invokes bounded resident repair under the same owner installation/launch flow. Repair may refresh/register the canonical same-origin StegOS service-worker shell and may establish a device Node only when no valid Node exists. A valid pre-existing Node ID and already-visible KV relationship state must survive repair exactly or the flow fails closed. No KV create, replace, renumber, migrate, rehost, connect, sync, provider-operation, or relationship-mutation path is granted by resident repair.

`cloud-kv-peers.html` keeps owner-selectable storage-host panels hidden until the same resident-health contract reports `HEALTHY` with a registered Node. The already-emitted Google Drive KV #2 request `SITE-CLOUD-KV-4347408852127319cbda574f02e03edb` remains unchanged and is not regenerated by this install integration.

Source/CI/merge proves only the unified implementation contract. Physical current-iPhone MyKV installation, iOS retention of web-app/service-worker/IndexedDB state, resident Node health, KV-host selection, and subsequent DEVICE_KV/Interlock/InTr outcomes still require authentic runtime observation.

Relevant bounded surfaces:

- `assets/stegos-resident-health.js`
- `assets/stegverse-node-continuity.js`
- `stegos-bootstrap/stegos-bootstrap-impl.js`
- `stegos-bootstrap/device-local-autostart.js`
- `my-kv-install.html`
- `cloud-kv-peers.html`
- `tests/test_stegos_resident_health.py`
- `tests/test_mykv_installable_surface.py`
- `docs/STEGOS_RESIDENT_HEALTH_REPAIR_MIRROR_HANDOFF.md`

## Household economic conditions Site contract

Goal `ERL-HOUSEHOLD-ECONOMIC-CONDITIONS-SITE-001` introduces `Household-Economic-Conditions.html` as a persistent presentation-only household-state surface. It is designed to consume governed ERL output rather than infer household welfare from headline spending, GDP/productivity, gross real weekly earnings, or an aggregate debt-service ratio.

The page exposes ten household-state components and longitudinal controls for `1Y`, `5Y`, `10Y`, `2000→Now`, and `Max`. The selected horizon never overrides series comparability: each line begins at its earliest defensible comparable observation, methodology and coverage breaks remain visible, incompatible definitions are not silently spliced, and mixed-unit absolute overlays fail closed. Cross-metric trajectory comparison uses selected-start normalized indexing.

Current implementation surfaces:

- [`Household-Economic-Conditions.html`](Household-Economic-Conditions.html) — household state and longitudinal line-graph shell;
- [`data/household-economic-conditions.fixture.json`](data/household-economic-conditions.fixture.json) — illustrative fixture only;
- [`scripts/validate_household_economic_conditions_site.py`](scripts/validate_household_economic_conditions_site.py) — deterministic Site contract/fail-closed validator;
- [`docs/HOUSEHOLD_ECONOMIC_CONDITIONS_SITE_MIRROR_HANDOFF.md`](docs/HOUSEHOLD_ECONOMIC_CONDITIONS_SITE_MIRROR_HANDOFF.md) — scoped implementation handoff.

The current fixture is `FIXTURE_ONLY` with `public_activation_authorized=false`. It is not economic evidence. Source code, validation, branch-preview deployment, merge, or route reachability must not be treated as proof of current household conditions or public activation; authentic fresh ERL output and separate served-body verification remain required.


### StegBrowser provider-neutral Master Records binding

The immutable StegBrowser runtime-readiness organization-record path no longer assumes that the static Site origin itself hosts the canonical Master Records organization-record service. `assets/canonical-master-records-transition-custody-browser.js` resolves the fixed `/api/master-records/state-transitions` organization-record path only through the existing provider-neutral StegVerse node advertisement/health contract, using configurable gateway candidates, persisted local configuration, same-origin discovery, and loopback fallback without making a hosting vendor, OS, browser engine, device class, or second user-operated machine canonical.

The browser never supplies Master Records bearer material. The discovered StegVerse gateway must advertise `master-records/orchestration` as owner, `TV/TVC` as credential authority, browser credential requirement `false`, and gateway authority `NONE`. The gateway may transport the non-secret canonical receipt. The existing Master Records organization-record service may return reconstruction `PASS` for explicit reconstruction, but that result does not establish or gate the underlying canonical transition. Browser IndexedDB remains subordinate continuity/cache only.

The exact StegBrowser custody receipt now uses canonical top-level outcome `OBSERVED`; the authentic InTr state remains separately retained as `transition_evidence.intr_ingress_state=INGRESS_ADMITTED`. Source, merge, CI, advertisement presence, or endpoint reachability do not prove authentic custody or reconstruction. Scoped continuation is documented in `docs/STEGBROWSER_MASTER_RECORDS_ENDPOINT_BINDING_MIRROR_HANDOFF.md`.


### GP10 public field-validation service

Site now contains a separate prospect-facing GP10 evidence-review page at `gp10-field-validation.html`, with a discovery link from `what-we-do.html`. The page derives its claims from the bounded paid service offer in `StegVerse-Labs/GP10/docs/business/PAID_FIELD_VALIDATION_OFFER.md`.

The public page is intentionally distinct from the existing `gp10-workspace.html` and `gp10-workspace-examples.html` operational surfaces. Those workspace pages remain unlisted and `noindex,nofollow,noarchive`; the public service page does not link to them or change their browser-local, non-authorizing role.

The service page describes customer-authorized inputs, provenance/conflict preservation, bounded deliverables, exclusions, scope-before-price terms, and a `rigel@stegverse.org` request-review CTA. It adds no form backend, customer upload endpoint, CRM, runtime, connector, scheduler, credential path, or execution authority.

Canonical Site continuation: `docs/GP10_PUBLIC_SERVICE_PAGE_MIRROR_HANDOFF.md`.


## Current News Releases publication verification

The Site's Current News Releases, Entity Economy publication series, and Coherent Life publication routes are validated through the repository's credential-free public observer. Canonical task state and exact retained observation evidence are recorded in `data/tasks/SITE-CURRENT-NEWS-RELEASES-967.json` and `docs/CURRENT_NEWS_RELEASES_MIRROR_HANDOFF.md`. Site publication remains non-authorizing: it grants no execution, credential, custody, admissibility, release, activation, legal, or governance authority.


### Site-local COSV projection

Site-local COSV task projections are indexed in `data/cosv/task-vector-index.json` and validated by `scripts/check_cosv_task_projection.py`. A terminal task owned elsewhere may be mirrored as `EXTERNAL_PROJECTION_TERMINAL_SOURCE` only when its owning task is already terminal and the projected vector preserves the canonical non-authorizing state. This does not reopen the task or grant Site execution, credential, publication, custody, admissibility, activation, or propagation authority.

`SITE-CURRENT-NEWS-RELEASES-967` is mirrored locally as terminal vector `71000000100100`, matching the canonical organization projection after its publication task completed and its claim was released.


Repository-wide COSV adoption is continuing under canonical task `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001`. The Site-local validator now measures the effective active claim/task denominator through the canonical claim loader, indexes the successor itself as non-authorizing task.v1 state, and keeps repository `VECTOR_PRESENT=false` while any active task ID remains unindexed. The first successor increment safely retires completed HIL validator claim #506 from authentic merge and later successful Task Runner evidence; current branch accounting is 52 effective active task IDs with 51 still unindexed. See `docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md`.


The repository-wide COSV adoption successor now also distinguishes active-owner external projections from genuinely terminal stale ownership. Site #525 is terminalized only because its source task already records RELEASED / SATISFIED_BY_EXISTING_STATE with complete merge and later Task Runner evidence. Site #508, #510, #517, and #523 remain active and are indexed externally without mutating their source task semantics. Expected branch accounting is 52 effective active task IDs with 47 still unindexed; repository `VECTOR_PRESENT` remains false until that unindexed count reaches zero. See `docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md`.

### Canonical MIR Master Records organization-record coordination

The merged `MIR_GOVERNED_ROUND_TRIP_COMPLETE` required-evidence repair is released from its temporary Site work claim. Site remains a mirror/runtime surface only: authentic progression through `STEGVERSE_RETURN_EXIT`, fail-closed return handling, and round-trip completion depends on the applicable organization receipt and governed InTr evidence, not source merge or CI. Master Records may reconstruct that history but is not a progression gate. The repository-wide COSV projection remains fail-closed while unindexed active claim tasks remain.

The MIR browser round-trip surface also keeps terminal communication completion fail-closed after a governed return: a successful MIR return may establish the bounded round-trip result, but `communication_complete` remains false until the authentic far-side Interlock/InTr terminal transition and caller consequence are observed.


The Site repository-wide COSV adoption work now has a zero-gap candidate under `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001`. The validator derives the active denominator directly from the canonical Site claim loader, validates every live claim-source projection against its exact claim ID/state, and permits repository `VECTOR_PRESENT=true` only when the computed unindexed active task-ID set is empty. The current branch candidate is 50 effective active task IDs / 0 unindexed after evidence-backed retirement of the stale ERL KV propagation claim fragment; Site #396 and all other live owner semantics remain unchanged. This candidate is not final until exact-head hosted validation, merge, and post-merge loader recomputation confirm the same zero-gap state. See `docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md`.


Repository-wide Site COSV adoption is now canonically retired after zero-gap closure. Task Registry generation 124 marks `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001` RETIRED with terminal vector `71000000100100`; the Site successor claim is released and no longer contributes to the active denominator. The final cleanup target is 49 effective active task IDs / 0 unindexed with repository `VECTOR_PRESENT=true`. Site #396 and every remaining live owner retain their original source semantics and blockers. See `docs/COSV_SITE_ADOPTION_MIRROR_HANDOFF.md`.


Site repository-wide COSV adoption is fully closed. Canonical Task Registry currently stands at generation 128 and preserves `SITE-COSV-REPOSITORY-WIDE-ADOPTION-001` as RETIRED with terminal COSV `71000000100100`; Site PR #1421 completed terminal task/vector cleanup. The successor claim is now released in this bounded maintenance transition. Final loader-derived accounting is 49 effective active task IDs / 0 unindexed with repository `VECTOR_PRESENT=true`. Site #396 and all remaining live-owner semantics remain unchanged.


### HIL root InTr conformance validation

The HIL/StegOS Node conformance validator checks required `HIL:Ingress` and `MasterRecords:SV001Custody` capabilities without freezing the root Universal InTr worker to an obsolete exact profile-list representation. This validation is non-authorizing and does not modify root InTr runtime behavior.


### HIL Node-outbox resume continuity

The canonical HIL resume and custody entry surfaces now reuse the existing StegOS Node `intr_outbox` predecessor copy when HIL-specific staging metadata is unavailable. They do not recreate browser evidence: the resume surface only discovers the existing exact-payload continuity row, verifies the recovered bytes against its retained SHA-256, and routes into the existing custody worker. The custody worker retains full provenance/InTr validation and write-once custody responsibility. This source repair does not itself establish authentic `HIL_RECEIVER_CUSTODY`, restart reconstruction, or TVC lifecycle admission.


HIL Node-outbox resume continuity is merged and publicly verified at Site source commit `da1f564d1799303f9df7f5a97d55a6669e2e9b3d`; public proof commit `19c611e507f6d577b331c7481d6b4fc3817ac006` observed HTTP 200 and the canonical resume-router contract. This does not establish authentic `HIL_RECEIVER_CUSTODY`; the temporary implementation claim is released while runtime continuation remains under parent `SHWP-HIL-SOVEREIGN-RECEIVER-001`.


### RTG private source transport

The RTG formalism observer fails closed when private `Admissible-Existence/RTG` source materialization is unavailable. Hosted Actions records a non-authorizing blocked-source observation and does not classify RTG content invalid, mutate the retained review-only projection, or gain source/runtime authority.


### HIL custody is state-dependent

The HIL custody successor no longer requires a named execution surface or device-presence field to authorize the transition. `HIL_RECEIVER_CUSTODY` is governed by the retained READY + ESRL `LEASE_OPEN` lineage, G25/fence-25, exact-byte/provenance/InTr validation, and write-once custody/readback. Runtime-location metadata does not grant or block the transition.


The state-only HIL custody predicate repair merged in Site PR #1434 as `0b3d2fe8fb65d79b9ae2db54cbc26c7740788b48` and was publicly observed by the HIL page proof at HTTP 200. This closes only the source/propagation defect; no authentic `HIL-RECEIVER-RECEIPT-v2` has yet been retained, so parent `SHWP-HIL-SOVEREIGN-RECEIVER-001` remains active at `HIL_RECEIVER_CUSTODY`.


### HIL custody controller convergence

The HIL custody activation path now requires actual service-worker control before posting to the existing `hil-custody-v1` route. An uncontrolled first load performs one automatic convergence reload; a second uncontrolled result fails closed rather than bypassing the custody handler. No new runtime or manual step is introduced.


### HIL partial custody recovery

A write-once HIL custody object left without its receipt no longer dead-ends every retry. The existing object is reused only after exact lineage, byte hash, provenance, and InTr-chain verification, then the normal receipt write/readback completes. Mismatched partial state remains fail-closed.


### HIL machine-owned custody retention

The HIL custody carrier now submits the already-verified exact PDF/provenance/InTr packet to the existing machine-owned `/api/hil/submissions` receiver. That receiver remains responsible for durable HIL receipt and TVC-outbox persistence. Site verifies and mirrors the exact returned receipt; it no longer manufactures a browser-local final receiver receipt or hashes-and-discards a substitute TVC queue.


### SDK developer wiki projection

Site now links the source-owned SDK developer wiki at `https://sdk.stegverse.org/` through `wikis.html` and `data/wiki-public-links.json`. The SDK repository remains canonical for manifested-data ingress, processing/route selection, schemas, examples, receipt navigation, replay/reconstruction, external-framework integration, and authority-boundary documentation. Site is discovery/navigation only and does not duplicate SDK content or gain SDK/governance/execution/custody authority.

Canonical Site handoff: `docs/SDK_PUBLIC_DEVELOPER_WIKI_MIRROR_HANDOFF.md`.


### SDK developer wiki public observation closed

The source-owned SDK developer wiki link at `https://sdk.stegverse.org/` is merged into Site and has now been independently observed from a GitHub-hosted public fetch runner. Observation run `35649334318` retrieved `https://stegverse.org/wikis.html` with HTTP 200 and verified the served SDK wiki card/link; the same run verified the deployed SDK schema, external-framework example, and receipt-navigation resources. Site remains discovery/navigation only and gains no SDK, governance, execution, custody, or publication authority. The bounded Site pre-work claim is released through the atomic claim/COSV terminalization path after closure evidence merged.


### My KV fresh-Node relationship state

My KV Step 2 distinguishes Node registration from KnowledgeVault relationship state. A registered Node with no DEVICE_KV relationship evidence is `KV_RELATIONSHIP_NOT_ESTABLISHED`; it is not represented as an unverified installation and does not claim a resident KV root. The owner may then explicitly create a new device-local KV or choose to connect an existing KV. Existing-KV installation-receipt recovery is hidden until that path is selected or relationship evidence already exists.

`MY_KV_ONBOARDING_STEP_1_COMPLETED` records only Node-side onboarding progress. It does not create, attach, verify, or infer a KnowledgeVault. Existing verified installations continue to use `KV_INSTALLATION_VERIFIED`; an established relationship whose canonical installation cannot be verified remains `KV_INSTALLATION_NOT_VERIFIED`. All three states are non-authorizing, preserve TV/TVC credential authority, and do not grant provider, Interlock/InTr, or KV mutation authority.

Release reconciliation: Site PR #1450 merged as `f713330551999125b90868930927984bc33fba9d`. Exact-head validation passed before merge; the temporary Site session claim and active COSV projection were then terminalized without changing the parent `STEGOS-DEVICE-KV-SKAP-ROUNDTRIP-001` canonical coordination state.


### Browser-local KV initialization is not an installation

Current iPhone Safari observation exposed a false-positive status in `device-kv-install.html`: the page wrote three exact-readback rows to origin-scoped IndexedDB and reported `INSTALLED` even though Safari returned `persistent_storage_granted=false`. Exact readback proves that the browser can read the bytes it just stored; it does not prove a native app, filesystem service, background process, OS-level resident vault, or durable storage installation exists.

The device-local KV helper therefore distinguishes browser-origin initialization from installation. Its status is now `BROWSER_KV_INITIALIZED_BEST_EFFORT` when persistent-storage protection is not granted and `BROWSER_KV_INITIALIZED_PERSISTENCE_GRANTED` when it is granted. In both cases `installed=false`, `installation_claimed=false`, and the browser data remains an IndexedDB-backed KV instance rather than a native/device installation. Existing exact-readback and Node binding remain available as browser-local evidence only.

Release reconciliation: browser-install-truth repair Site PR #1452 merged as `290318a285089b45259a87811d11585f531b1261` after exact-head validation passed. The temporary Site claim and active COSV projection are terminalized in this maintenance transition; the parent `STEGOS-DEVICE-KV-SKAP-ROUNDTRIP-001` remains active.

### Public communication reference — 2026-09-23

The supplied StegVerse AI-infrastructure LinkedIn announcement URL and its unverified-external-content status are recorded in [`docs/communications/LOG.md`](docs/communications/LOG.md), under existing Site social/publication provenance issue #975. This source-controlled record is neither independent LinkedIn publication verification nor a canonical Publisher release. Its claims concern the roadmap under development; no AI execution or roadmap benchmark is promoted by the post.

## KV entrypoint historical claim reconciliation (2026-09-27)

The original governed My KV launcher implementation merged in Site PR #1311 (`5f6c663b1294bb9f7cc8083c78c574b293e5ddf7`). The Site source claim `SITE-KV-ENTRYPOINT-INTR-LAUNCHER-20260914` was left active against the now-RETIRED canonical `STEG-BROWSER-RUNTIME-CONSUMPTION-001`; its release proposal PR #1312 was closed without merge. The claim, source handoff and projections are reconciled as historical `RELEASED_COMPLETE` source work. Historical COSV is not current runtime authority. Any new manifest-bound runtime attempt must resolve its current canonical ACTIVE owner and obtain original InTr disposition and organization/Master Records evidence. No connected device is required.

### September 27 KV launcher claim reconciliation

The historical KV launcher source claim is terminal (`RELEASED_COMPLETE`) after merged Site #1469. The PR's failed handoff-orchestrator run rejected a mixed documentation/terminalization change without an exact active branch claim; that failure is retained rather than waived. Current-main validation, fresh publication and original manifest-bound Interlock/InTr runtime evidence are separate predicates. See `docs/SITE_MIRROR_HANDOFF.md` and `docs/KV_ENTRYPOINT_INTR_LAUNCHER_MIRROR_HANDOFF.md`.


### KV entrypoint projection vocabulary

The governed My KV entrypoint consumes the same three-state installation projection vocabulary produced by the current DEVICE_KV path: `KV_INSTALLATION_VERIFIED`, `KV_INSTALLATION_NOT_VERIFIED`, and `KV_RELATIONSHIP_NOT_ESTABLISHED`. The fresh-relationship state remains non-authorizing and explicitly does not claim a resident KV root or installation receipt; the launcher still fails closed on unknown states, schema drift, credential material, provider authorization, or authority transfer.


### KV projection vocabulary release reconciliation

Site PR #1472 merged the exact three-state DEVICE_KV installation-projection vocabulary repair at source head `76bb24765e5e686f01630b2326f9778950e3952e` (merge `ca537302289d9c9d22215f74030c79e9aebbf91e`). The temporary integration claim is released with exact merge evidence and removed from the active Site COSV index/projection. Its prior `CLAIMED_INTEGRATION` state remains immutable Git history rather than being rewritten into a synthetic historical vector. Source merge/deployment does not prove a governed KV runtime disposition, organization custody, activation, propagation, or Master Records reconstruction.

- 2026-10-01: Reconstructed the Entity Economy expandable publication index from PR #1477 on current Site main; Numbered series and Companion research remain distinct and source merge is not deployment proof.

## Ecosystem Chat canonical product-definition discovery

Ecosystem Chat resolves bounded named-component definition questions before generic reference-model inference. Current deterministic definitions include the StegVerse SDK, StegGate, StegCore, and KnowledgeVault/My KV, grounded respectively in `StegVerse-org/StegVerse-SDK/README.md`, `StegVerse-Labs/StegCore/README.md`, and `StegVerse-Labs/continuity-vault-kit/README.md`. Resolved definitions emit a deterministic receipt with `model_execution=false`; unresolved questions continue through the existing capability and model fallback order. This Site projection grants no execution, governance, provider, KV, or repository authority.


## ICV public commercial catalog mirror

`services.html` now contains a bounded public mirror of the twelve customer-facing Infrastructure Continuity Ventures catalog entries. Source maturity and authority remain with ICV and each named product/service owner. The shared `mailto:rigel@stegverse.org` CTA is discovery/contact only: no hosted intake, buyer record, checkout, payment credential, contract acceptance or runtime activation is created. Machine-readable mirror: `data/icv-commercial-catalog-public.json`. Handoff: `docs/ICV_PUBLIC_COMMERCIAL_CATALOG_MIRROR_HANDOFF.md`.
## Registered-Node Ecosystem Chat observation export

A deterministic non-model Ecosystem Chat result produced on an already-registered StegVerse Node can now be bound to that browser's validated Receipt #1 continuity chain without copying registration or exporting credentials. The Node continuity owner recomputes the deterministic invocation evidence digest, commits the input/capability/result receipt to a new `ecosystem-chat-observation` capability receipt, and exposes an exact JSON evidence bundle for local export. The bundle contains Receipt #1, the deterministic invocation evidence and the appended Node capability receipt; it explicitly carries `registration_exported=false`, `contains_credentials=false`, and `authority_effect=NONE`. Unregistered browsers do not emit this observation. Export is evidence portability only and does not grant execution, Node, credential, provider, or repository authority.

### Homepage chat public asset observation

Site includes a credential-free public observer for the deployed bytes of `assets/stegverse-node-continuity-impl.js` and `assets/ecosystem-chat-simple.js`. It compares cache-busted public responses with the exact checked-out repository bytes, records SHA-256 identities, and requires the registered-Node observation/export markers. This proves public asset propagation only. It does not prove Receipt #1-bound browser execution, registered-Node invocation, activation, or authority.



### Ecosystem Chat retained external-inference evidence

A registered Site Node can project an already-constructed canonical `stegverse.hybrid-collab.ecosystem-chat-external-inference-session/v1` into its existing Receipt #1 continuity chain through `StegVerseNodeContinuity.recordExternalInferenceSession()`. Site does not call providers, broker credentials, admit external frameworks through `/api/sdk/*`, or perform collaboration synthesis in this projection. Only unique `RETAINED` observation references may be committed for comparison; provider output and consensus remain non-authoritative. Live multi-provider execution is not established by source or CI.


## Ecosystem Chat public conversational SDK lifecycle

Ecosystem Chat is the public first-class LLM chat interface for StegVerse. Ordinary ecosystem questions remain conversational and do not execute SDK operations. Explicit SDK requests may use the existing SDK lifecycle through an intent-separated browser client: EXPLAIN, BUILD, VALIDATE, SUBMIT and REPORT. BUILD/VALIDATE/SUBMIT reuse the existing LLM-adapter SDK crossings, never synthesize standing, and retain exact responses. Submission is a handoff, not a runtime result; reporting preserves the SDK/runtime ALLOW, DENY or FAIL_CLOSED evidence without embellishment. No new SDK ingress, route, runtime, broker, credential authority or capability registry is introduced.


### Live Site conversation asset identity reconciliation

Canonical task `LIVE-SITE-REGISTERED-NODE-CONVERSATION-001` tracks the public-byte mismatch investigation for the exact `What is the SDK?` acceptance prompt. Current source resolves that prompt through the deterministic canonical product-definition capability before device-local model execution. The existing public asset observer does not yet compare the deployed `ecosystem-chat-va-runtime.js` bytes that own that decision, so prior public propagation evidence cannot prove that the browser loaded the current deterministic SDK-definition path. The bounded repair is limited to explicit chat-asset identity and public byte observation; Node registration, LLM-adapter, SDK ingress, transport, device topology, hosting architecture, and authority remain unchanged.


### Ecosystem Chat shared/VA runtime ownership correction

The historical `assets/ecosystem-chat-va-runtime.js` no longer owns general Ecosystem Chat behavior. Shared/general behavior now lives in `assets/ecosystem-chat-runtime.js`; the VA file is limited to VA/VACC specialization and consumes the shared runtime only through the bounded device-execution primitive. `EcosystemRuntime` and `EcosystemVARuntime` are distinct objects. Canonical product-definition discovery, including `canonical_product_definition_sdk`, remains in the shared runtime and is prioritized before VA intent evaluation, so `What is the SDK?` does not initialize or enter VA routing. The extraction does not alter Node registration, StegOS, LLM-adapter, SDK ingress, transport, hosting, device requirements or authority semantics.


### Economic roadmap: self-reconstructing canonical state

The versioned economic-roadmap reconciliation adds a cross-stage proof milestone for `NO_RECEIPT_NO_CANONICAL_TRANSITION` and bounded recent-receipt reconstruction of complete canonical history. It also corrects the current authority boundary: Organization receipts establish organization runtime reality; Master Records is limited to organization records and reconstruction. Historical paper identities remain unchanged. See `docs/ECONOMIC_ECOSYSTEM_ROADMAP_PUBLICATION_HANDOFF.md`.

BUILD-Q-51 also pins the existing Entity Economy browser observer to Ubuntu
24.04, supported by its established Playwright 1.52.0 Chromium dependency. The
Ubuntu 26.04 image failed before the browser observation could execute. Existing
observer assertions, credential refusal and public-observation boundaries remain.

BUILD-Q-51 source settlement: PR #1710 merged at
`600cb8894dd8bc296a39e939a4fcef9e8a58a3df`; observer follow-up PR #1711
merged at `ed426cbe213e76ab6b36221b991afe1548b44815`. The latter merge
read back **125/125 successful checks, zero failures, pending or skipped**.
The browser observer actually executed successfully (run `44467855250`, job
`135369869909`), reporting `VERIFIED_PUBLIC_PAPER_ROUTE_SET`. The temporary
implementation claim is released through the separate registry-only follow-up;
its Site-local projection is historical and does not establish native Goal/COSV
admission. Final central settlement and native-binding disposition are recorded
on `StegVerse-Labs/.github#3471` (paired #3472).

## Public anchor replay

The [recheck page](recheck/index.html) verifies the published AC and DCAC
files in a browser. It lists every part from the manifest. The browser check
covers the published snapshot only. For all seven rails, both anchors and the
separate 8374 router, use Python 3.11+ with curl. Capture into a new directory.
The signature check also needs OpenSSL 3.5+ with SLH-DSA support.

```sh
python3 recheck/verify_all.py --save-files snapshot
python3 recheck/verify_all.py --from-files snapshot
python3 recheck/verify_heads.py --from-files snapshot --rail-designations
```

The first command compares the published anchors with both live exports. The
saved directory includes the rail data, endpoint manifests, historical files
and a SHA-256 inventory. Preserve it intact for offline replay. The inventory
detects accidental changes. Authenticate the inventory separately when
exchanging captures. The signature tool checks the three Ed25519 statements,
the 19 possession proofs and, with the rail option, both generations of
SLH-DSA designation signatures for each of the four EVM rails. It makes no
claim about production wallet enforcement or later unsigned entries.

Use Node.js 18 or newer for the browser and demonstration tests.

```sh
node recheck/tests/check_browser.cjs
node stegcoin/test-demo.cjs
python3 recheck/tests/check_heads.py
python3 recheck/tests/check_integrity.py snapshot
python3 tools/recheck-establish/establish.py
```

The [wave C verifier](recheck/history/verify_all-wave-c.py.txt) remains
available at its original byte digest for AC 351 and DCAC 54. This revision
does not inherit that commitment. [StegCoin](stegcoin/README.md) distinguishes
the local example from the historical DCAC 14 reference.
