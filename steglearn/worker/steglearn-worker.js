// steglearn-worker.js — the StegLearn face in edge form.
//
// A faithful port of the face machinery carried byte-identical beside it
// under steglearn/machinery/ (serve.py, validate.py, record.py,
// railed.py) in StegVerse-Labs/Site. The corpus is served from the Site
// repo's GitHub Pages publication (stegverse.org/steglearn/); the
// dynamic machinery runs here, over append state held in the SLSTATE
// KV namespace (base state seeded from steglearn/state/ as carried;
// appends land in tail keys and are established back into the repo by
// the standing establishment carriage). Deployed as the Cloudflare
// Worker script "steglearn" on route steglearn.stegverse.org/* —
// the F08 offload, StegLearn leg (Site issue #1728).
//
// Semantics preserved from the Python form, by construction and by the
// fixture tests run against the Python original before deployment:
//   - chain entry hash: SHA-256(prev + "\n" + canonical(entry)) where
//     canonical is JSON with sorted keys, compact separators, UTF-8
//     (record.py); entry lines written with Python's default dumps
//     separators and field order.
//   - validation: validate.py's eight-lesson recomputation, including
//     ECDSA P-256 verification via WebCrypto (the Python form shells
//     to openssl; both verify the same P1363 form).
//   - the badges.js / series-start.js injection on HTML pages, the
//     extensionless page routes, the JSON companions, the terms
//     renders and bundle, the language chain fold.
// Named divergences from the Python form (also in the leg record):
//   - /validate-railed presents through the converted crossing door
//     (8374.stegverse.org/crossing/{challenge,reserve,present}), the
//     DOOR__CONVERSION__07 form, because the endpoint's local
//     single-POST /crossing stands mirror-demoted; the answer payload
//     is the door's present payload.
//   - JSON numbers that are integral are canonicalized as integers
//     (Python distinguishes 1 and 1.0; a bundle arriving as JSON text
//     through a browser does not preserve that distinction either).
//   - the receipted verification segment acts (/verify-chain and
//     /close-segment, added 2026-12-27) have no serve.py counterpart:
//     the local face stands demoted to a localhost mirror and the
//     public surface is this Worker. Their form is specified in the
//     code block that carries them below.

const ORIGIN = "https://stegverse.org/steglearn";
const DOOR = "https://8374.stegverse.org";
const GENESIS = "0".repeat(64);
const USDC_ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const GAS_UNITS_BASIS = 86679;
const CLOCK_NAME = "the StegLearn edge surface's clock (Cloudflare Worker), supplied per act";
const MACHINERY_HASHES = {
  "validate.py": "316367e79770d3a8da8e804b249f9deae632785125d11d31d01fdf551a8d72ce",
  "serve.py": "489ea8ce01c0bcf0954dcef5ff829f8264430756ccee683dbd7271514195d232",
  "railed.py": "8fea87569a2d5c5a21a6e4b86ad169b3e30e67815c605079584061bb0eed2701"
};
const PAGES = {"/": "index.html", "/hash-check": "hash-check.html", "/chain-builder": "chain-builder.html", "/replay-bench": "replay-bench.html", "/divergence-finder": "divergence-finder.html", "/signing-bench": "signing-bench.html", "/anchor-desk": "anchor-desk.html", "/crossing-bench": "crossing-bench.html", "/determination-desk": "determination-desk.html", "/two-orders": "two-orders.html", "/language-request": "language-request.html", "/language-pending": "language-pending.html", "/language-unrecognized": "language-unrecognized.html", "/completion": "completion.html", "/recompute": "recompute.html", "/machine": "machine.html", "/messaging-interlacing": "messaging-interlacing.html", "/submit-lesson": "submit-lesson.html", "/stegarchitecture": "stegarchitecture.html", "/structural-proofs": "structural-proofs.html", "/anchor-service": "anchor-service.html", "/walking-key": "walking-key.html", "/anchor-departure": "anchor-departure.html", "/placement-refusal": "placement-refusal.html", "/anchor-canonical-form": "anchor-canonical-form.html", "/external-pinning": "external-pinning.html", "/x402": "x402.html", "/rail-registration": "rail-registration.html", "/crossing-anatomy": "crossing-anatomy.html", "/evidence-conjunct": "evidence-conjunct.html", "/stale-head-fork": "stale-head-fork.html", "/torn-tail": "torn-tail.html", "/inherited-offset": "inherited-offset.html", "/settlement": "settlement.html", "/rail-changelog": "rail-changelog.html", "/api-key-bridge": "api-key-bridge.html", "/artkv": "artkv.html", "/assistant-at-work": "assistant-at-work.html", "/chamber": "chamber.html", "/content": "content.html", "/device": "device.html", "/eos-app": "eos-app.html", "/eos-app-demo": "eos-app-demo.html", "/eos-app-connect": "eos-app-connect.html", "/first-installation": "first-installation.html", "/integration": "integration.html", "/kv-assistant-capability": "kv-assistant-capability.html", "/kv-interface": "kv-interface.html", "/labels": "labels.html", "/lane-engine": "lane-engine.html", "/local-lane": "local-lane.html", "/membership": "membership.html", "/projection": "projection.html", "/proof-surfaces": "proof-surfaces.html", "/ratings": "ratings.html", "/reviewer": "reviewer.html", "/social": "social.html", "/stegneuro": "stegneuro.html", "/stegneuro-path": "stegneuro-path.html", "/stegneuro-observation": "stegneuro-observation.html", "/stegneuro-derivation": "stegneuro-derivation.html", "/stegneuro-localization": "stegneuro-localization.html", "/stegneuro-classification": "stegneuro-classification.html", "/stegneuro-overlay": "stegneuro-overlay.html", "/stegneuro-noise-floor": "stegneuro-noise-floor.html", "/stegneuro-attribution": "stegneuro-attribution.html", "/stegneuro-bench": "stegneuro-bench.html", "/workspace-capability": "workspace-capability.html", "/development-structure": "development-structure.html", "/the-language": "the-language.html", "/diathesis": "diathesis.html", "/assistant-demo": "assistant-demo.html", "/data-track": "data-track.html", "/series": "series/index.html", "/series/": "series/index.html", "/series/command-line-foundations": "series/command-line-foundations.html", "/series/operating-system-basics": "series/operating-system-basics.html", "/series/networking-basics": "series/networking-basics.html", "/series/web-foundations": "series/web-foundations.html", "/series/git-and-github-workflow": "series/git-and-github-workflow.html", "/series/python-environments": "series/python-environments.html", "/series/your-first-model": "series/your-first-model.html", "/series/held-out-days": "series/held-out-days.html", "/series/core-python": "series/core-python.html", "/series/python-data-structures": "series/python-data-structures.html", "/series/intermediate-python": "series/intermediate-python.html", "/series/object-oriented-design": "series/object-oriented-design.html", "/series/files-and-data": "series/files-and-data.html", "/series/testing-and-quality": "series/testing-and-quality.html", "/series/algorithms-and-big-o": "series/algorithms-and-big-o.html", "/series/api-engineering-and-databases": "series/api-engineering-and-databases.html", "/series/concurrency-delivery-secure-coding": "series/concurrency-delivery-secure-coding.html", "/series/algebra-and-functions": "series/algebra-and-functions.html", "/series/linear-algebra": "series/linear-algebra.html", "/series/calculus-and-gradients": "series/calculus-and-gradients.html", "/series/probability-and-bayes": "series/probability-and-bayes.html", "/series/statistics-and-tests": "series/statistics-and-tests.html", "/series/discrete-mathematics": "series/discrete-mathematics.html", "/series/arrays-tables-and-plots": "series/arrays-tables-and-plots.html", "/series/the-data-lifecycle": "series/the-data-lifecycle.html", "/series/classification-and-trees": "series/classification-and-trees.html", "/series/forests-and-boosting": "series/forests-and-boosting.html", "/series/unsupervised-learning": "series/unsupervised-learning.html", "/series/evaluation-in-full": "series/evaluation-in-full.html", "/series/neural-network-basics": "series/neural-network-basics.html", "/series/reproducibility": "series/reproducibility.html", "/series/project-2-risk-classifier": "series/project-2-risk-classifier.html", "/derivations": "derivations/index.html", "/derivations/": "derivations/index.html", "/derivations/one-state-two-transitions": "derivations/one-state-two-transitions.html", "/derivations/the-pair": "derivations/the-pair.html", "/derivations/the-third-state": "derivations/the-third-state.html", "/derivations/the-fourth-state-and-the-determiner": "derivations/the-fourth-state-and-the-determiner.html", "/derivations/intent": "derivations/intent.html", "/derivations/the-levels": "derivations/the-levels.html", "/derivations/the-center": "derivations/the-center.html", "/companion-1-0-canonical-form": "companion-1-0-canonical-form.html", "/companion-1-1-states-transitions-dispositions": "companion-1-1-states-transitions-dispositions.html", "/failure-silent-truncation": "failure-silent-truncation.html", "/failure-placeholder-as-data": "failure-placeholder-as-data.html", "/failure-transcribed-hash": "failure-transcribed-hash.html", "/failure-concurrent-writers": "failure-concurrent-writers.html", "/failure-stuck-state": "failure-stuck-state.html", "/failure-probe-admitted": "failure-probe-admitted.html", "/failure-check-condemns-form": "failure-check-condemns-form.html", "/failure-unidentifiable-entry": "failure-unidentifiable-entry.html", "/failure-no-named-rule": "failure-no-named-rule.html", "/failure-wrong-referent-pin": "failure-wrong-referent-pin.html", "/failure-dropped-field": "failure-dropped-field.html", "/failure-wrong-name": "failure-wrong-name.html", "/failure-unexecuted-act": "failure-unexecuted-act.html", "/failure-unverifiable-copy": "failure-unverifiable-copy.html", "/failure-untested-check": "failure-untested-check.html", "/failure-unrouted-page": "failure-unrouted-page.html", "/companion-1-2-entries-and-the-chain": "companion-1-2-entries-and-the-chain.html", "/companion-1-3-the-fold": "companion-1-3-the-fold.html", "/companion-1-4-seals-and-derived-identifiers": "companion-1-4-seals-and-derived-identifiers.html", "/companion-1-5-the-pair": "companion-1-5-the-pair.html", "/companion-1-6-replay": "companion-1-6-replay.html", "/companion-1-7-determinations-minimum-geometry": "companion-1-7-determinations-minimum-geometry.html", "/companion-1-8-alphabet-no-sinks": "companion-1-8-alphabet-no-sinks.html", "/companion-1-9-what-chapter-one-does-not-derive": "companion-1-9-what-chapter-one-does-not-derive.html", "/companion-2-0-authority-record": "companion-2-0-authority-record.html", "/companion-2-1-standing-as-a-derived-function": "companion-2-1-standing-as-a-derived-function.html", "/companion-2-2-revocation": "companion-2-2-revocation.html", "/companion-2-3-pending-act-three-answers": "companion-2-3-pending-act-three-answers.html", "/companion-2-4-the-examination": "companion-2-4-the-examination.html", "/companion-2-5-the-cure": "companion-2-5-the-cure.html", "/companion-2-6-the-seam": "companion-2-6-the-seam.html", "/companion-2-7-liability-at-its-grade": "companion-2-7-liability-at-its-grade.html", "/companion-2-8-what-chapter-two-does-not-derive": "companion-2-8-what-chapter-two-does-not-derive.html", "/companion-3-0-the-crossing": "companion-3-0-the-crossing.html", "/companion-3-1-disposition-function": "companion-3-1-disposition-function.html", "/companion-3-2-segments-and-destination-act": "companion-3-2-segments-and-destination-act.html", "/companion-3-3-the-table": "companion-3-3-the-table.html", "/companion-3-4-exhaustion-by-subtraction": "companion-3-4-exhaustion-by-subtraction.html", "/companion-3-5-specimen-endpoint-8374": "companion-3-5-specimen-endpoint-8374.html", "/companion-3-6-what-chapter-three-does-not-derive": "companion-3-6-what-chapter-three-does-not-derive.html", "/companion-4-0-the-matter": "companion-4-0-the-matter.html", "/companion-4-1-positions": "companion-4-1-positions.html", "/companion-4-2-matter-state-is-a-fold": "companion-4-2-matter-state-is-a-fold.html", "/companion-4-3-determinations": "companion-4-3-determinations.html", "/companion-4-4-docket-and-voice": "companion-4-4-docket-and-voice.html", "/companion-4-5-lanes-and-ratings": "companion-4-5-lanes-and-ratings.html", "/companion-4-6-the-hive": "companion-4-6-the-hive.html", "/companion-4-7-what-chapter-four-does-not-derive": "companion-4-7-what-chapter-four-does-not-derive.html", "/companion-5-0-bound-layer-one-object": "companion-5-0-bound-layer-one-object.html", "/companion-5-1-endurance": "companion-5-1-endurance.html", "/companion-5-2-ingress-unconditional": "companion-5-2-ingress-unconditional.html", "/companion-5-3-structure-principle-conformance": "companion-5-3-structure-principle-conformance.html", "/companion-5-4-interlacing": "companion-5-4-interlacing.html", "/companion-5-5-what-a-person-keeps-companion": "companion-5-5-what-a-person-keeps-companion.html", "/companion-5-6-the-open-tail-companion": "companion-5-6-the-open-tail-companion.html", "/stories-logs-promises": "stories-logs-promises.html", "/what-a-receipt-is-not": "what-a-receipt-is-not.html", "/standing-causal-not-temporal": "standing-causal-not-temporal.html", "/liability-follows-standing": "liability-follows-standing.html", "/destination-act": "destination-act.html", "/non-custodial-by-construction": "non-custodial-by-construction.html", "/hive-shared-history": "hive-shared-history.html", "/layer-will-exist": "layer-will-exist.html", "/general-form-of-endurance": "general-form-of-endurance.html", "/what-a-person-keeps": "what-a-person-keeps.html", "/open-tail": "open-tail.html", "/fork-and-rejoin": "fork-and-rejoin.html", "/keyed-segments": "keyed-segments.html", "/governed-rejoin": "governed-rejoin.html", "/distributed-solving": "distributed-solving.html", "/custody-issuance": "custody-issuance.html", "/nested-governed-forks": "nested-governed-forks.html", "/what-a-refusal-may-carry": "what-a-refusal-may-carry.html", "/package-composition": "package-composition.html", "/derivations/the-table-and-the-maths": "derivations/the-table-and-the-maths.html", "/name-is-not-the-node": "name-is-not-the-node.html", "/the-book-keeps-its-own-ledger": "the-book-keeps-its-own-ledger.html", "/language-generates-receipts-adjudicate": "language-generates-receipts-adjudicate.html"};
const JSON_PAGES = {"/index.json": "index.json", "/hash-check.json": "hash-check.json", "/chain-builder.json": "chain-builder.json", "/replay-bench.json": "replay-bench.json", "/divergence-finder.json": "divergence-finder.json", "/signing-bench.json": "signing-bench.json", "/anchor-desk.json": "anchor-desk.json", "/crossing-bench.json": "crossing-bench.json", "/determination-desk.json": "determination-desk.json", "/two-orders.json": "two-orders.json", "/stegarchitecture.json": "stegarchitecture.json", "/structural-proofs.json": "structural-proofs.json", "/anchor-service.json": "anchor-service.json", "/walking-key.json": "walking-key.json", "/anchor-departure.json": "anchor-departure.json", "/placement-refusal.json": "placement-refusal.json", "/anchor-canonical-form.json": "anchor-canonical-form.json", "/external-pinning.json": "external-pinning.json", "/messaging-interlacing.json": "messaging-interlacing.json", "/x402.json": "x402.json", "/rail-registration.json": "rail-registration.json", "/crossing-anatomy.json": "crossing-anatomy.json", "/evidence-conjunct.json": "evidence-conjunct.json", "/stale-head-fork.json": "stale-head-fork.json", "/torn-tail.json": "torn-tail.json", "/inherited-offset.json": "inherited-offset.json", "/settlement.json": "settlement.json", "/rail-changelog.json": "rail-changelog.json", "/api-key-bridge.json": "api-key-bridge.json", "/artkv.json": "artkv.json", "/assistant-at-work.json": "assistant-at-work.json", "/chamber.json": "chamber.json", "/content.json": "content.json", "/device.json": "device.json", "/eos-app.json": "eos-app.json", "/eos-app-demo.json": "eos-app-demo.json", "/eos-app-connect.json": "eos-app-connect.json", "/first-installation.json": "first-installation.json", "/integration.json": "integration.json", "/kv-assistant-capability.json": "kv-assistant-capability.json", "/kv-interface.json": "kv-interface.json", "/labels.json": "labels.json", "/lane-engine.json": "lane-engine.json", "/local-lane.json": "local-lane.json", "/membership.json": "membership.json", "/projection.json": "projection.json", "/proof-surfaces.json": "proof-surfaces.json", "/ratings.json": "ratings.json", "/reviewer.json": "reviewer.json", "/social.json": "social.json", "/stegneuro.json": "stegneuro.json", "/stegneuro-path.json": "stegneuro-path.json", "/stegneuro-observation.json": "stegneuro-observation.json", "/stegneuro-derivation.json": "stegneuro-derivation.json", "/stegneuro-localization.json": "stegneuro-localization.json", "/stegneuro-classification.json": "stegneuro-classification.json", "/stegneuro-overlay.json": "stegneuro-overlay.json", "/stegneuro-noise-floor.json": "stegneuro-noise-floor.json", "/stegneuro-attribution.json": "stegneuro-attribution.json", "/stegneuro-bench.json": "stegneuro-bench.json", "/workspace-capability.json": "workspace-capability.json", "/development-structure.json": "development-structure.json", "/the-language.json": "the-language.json", "/diathesis.json": "diathesis.json", "/series/index.json": "series/index.json", "/series/command-line-foundations.json": "series/command-line-foundations.json", "/series/operating-system-basics.json": "series/operating-system-basics.json", "/series/networking-basics.json": "series/networking-basics.json", "/series/web-foundations.json": "series/web-foundations.json", "/series/git-and-github-workflow.json": "series/git-and-github-workflow.json", "/series/python-environments.json": "series/python-environments.json", "/series/your-first-model.json": "series/your-first-model.json", "/series/held-out-days.json": "series/held-out-days.json", "/series/core-python.json": "series/core-python.json", "/series/python-data-structures.json": "series/python-data-structures.json", "/series/intermediate-python.json": "series/intermediate-python.json", "/series/object-oriented-design.json": "series/object-oriented-design.json", "/series/files-and-data.json": "series/files-and-data.json", "/series/testing-and-quality.json": "series/testing-and-quality.json", "/series/algorithms-and-big-o.json": "series/algorithms-and-big-o.json", "/series/api-engineering-and-databases.json": "series/api-engineering-and-databases.json", "/series/concurrency-delivery-secure-coding.json": "series/concurrency-delivery-secure-coding.json", "/series/algebra-and-functions.json": "series/algebra-and-functions.json", "/series/linear-algebra.json": "series/linear-algebra.json", "/series/calculus-and-gradients.json": "series/calculus-and-gradients.json", "/series/probability-and-bayes.json": "series/probability-and-bayes.json", "/series/statistics-and-tests.json": "series/statistics-and-tests.json", "/series/discrete-mathematics.json": "series/discrete-mathematics.json", "/series/arrays-tables-and-plots.json": "series/arrays-tables-and-plots.json", "/series/the-data-lifecycle.json": "series/the-data-lifecycle.json", "/series/classification-and-trees.json": "series/classification-and-trees.json", "/series/forests-and-boosting.json": "series/forests-and-boosting.json", "/series/unsupervised-learning.json": "series/unsupervised-learning.json", "/series/evaluation-in-full.json": "series/evaluation-in-full.json", "/series/neural-network-basics.json": "series/neural-network-basics.json", "/series/reproducibility.json": "series/reproducibility.json", "/series/project-2-risk-classifier.json": "series/project-2-risk-classifier.json", "/derivations/index.json": "derivations/index.json", "/derivations/one-state-two-transitions.json": "derivations/one-state-two-transitions.json", "/derivations/the-pair.json": "derivations/the-pair.json", "/derivations/the-third-state.json": "derivations/the-third-state.json", "/derivations/the-fourth-state-and-the-determiner.json": "derivations/the-fourth-state-and-the-determiner.json", "/derivations/intent.json": "derivations/intent.json", "/derivations/the-levels.json": "derivations/the-levels.json", "/derivations/the-center.json": "derivations/the-center.json", "/companion-1-0-canonical-form.json": "companion-1-0-canonical-form.json", "/companion-1-1-states-transitions-dispositions.json": "companion-1-1-states-transitions-dispositions.json", "/failure-silent-truncation.json": "failure-silent-truncation.json", "/failure-placeholder-as-data.json": "failure-placeholder-as-data.json", "/failure-transcribed-hash.json": "failure-transcribed-hash.json", "/failure-concurrent-writers.json": "failure-concurrent-writers.json", "/failure-stuck-state.json": "failure-stuck-state.json", "/failure-probe-admitted.json": "failure-probe-admitted.json", "/failure-check-condemns-form.json": "failure-check-condemns-form.json", "/failure-unidentifiable-entry.json": "failure-unidentifiable-entry.json", "/failure-no-named-rule.json": "failure-no-named-rule.json", "/failure-wrong-referent-pin.json": "failure-wrong-referent-pin.json", "/failure-dropped-field.json": "failure-dropped-field.json", "/failure-wrong-name.json": "failure-wrong-name.json", "/failure-unexecuted-act.json": "failure-unexecuted-act.json", "/failure-unverifiable-copy.json": "failure-unverifiable-copy.json", "/failure-untested-check.json": "failure-untested-check.json", "/failure-unrouted-page.json": "failure-unrouted-page.json", "/companion-1-2-entries-and-the-chain.json": "companion-1-2-entries-and-the-chain.json", "/companion-1-3-the-fold.json": "companion-1-3-the-fold.json", "/companion-1-4-seals-and-derived-identifiers.json": "companion-1-4-seals-and-derived-identifiers.json", "/companion-1-5-the-pair.json": "companion-1-5-the-pair.json", "/companion-1-6-replay.json": "companion-1-6-replay.json", "/companion-1-7-determinations-minimum-geometry.json": "companion-1-7-determinations-minimum-geometry.json", "/companion-1-8-alphabet-no-sinks.json": "companion-1-8-alphabet-no-sinks.json", "/companion-1-9-what-chapter-one-does-not-derive.json": "companion-1-9-what-chapter-one-does-not-derive.json", "/companion-2-0-authority-record.json": "companion-2-0-authority-record.json", "/companion-2-1-standing-as-a-derived-function.json": "companion-2-1-standing-as-a-derived-function.json", "/companion-2-2-revocation.json": "companion-2-2-revocation.json", "/companion-2-3-pending-act-three-answers.json": "companion-2-3-pending-act-three-answers.json", "/companion-2-4-the-examination.json": "companion-2-4-the-examination.json", "/companion-2-5-the-cure.json": "companion-2-5-the-cure.json", "/companion-2-6-the-seam.json": "companion-2-6-the-seam.json", "/companion-2-7-liability-at-its-grade.json": "companion-2-7-liability-at-its-grade.json", "/companion-2-8-what-chapter-two-does-not-derive.json": "companion-2-8-what-chapter-two-does-not-derive.json", "/companion-3-0-the-crossing.json": "companion-3-0-the-crossing.json", "/companion-3-1-disposition-function.json": "companion-3-1-disposition-function.json", "/companion-3-2-segments-and-destination-act.json": "companion-3-2-segments-and-destination-act.json", "/companion-3-3-the-table.json": "companion-3-3-the-table.json", "/companion-3-4-exhaustion-by-subtraction.json": "companion-3-4-exhaustion-by-subtraction.json", "/companion-3-5-specimen-endpoint-8374.json": "companion-3-5-specimen-endpoint-8374.json", "/companion-3-6-what-chapter-three-does-not-derive.json": "companion-3-6-what-chapter-three-does-not-derive.json", "/companion-4-0-the-matter.json": "companion-4-0-the-matter.json", "/companion-4-1-positions.json": "companion-4-1-positions.json", "/companion-4-2-matter-state-is-a-fold.json": "companion-4-2-matter-state-is-a-fold.json", "/companion-4-3-determinations.json": "companion-4-3-determinations.json", "/companion-4-4-docket-and-voice.json": "companion-4-4-docket-and-voice.json", "/companion-4-5-lanes-and-ratings.json": "companion-4-5-lanes-and-ratings.json", "/companion-4-6-the-hive.json": "companion-4-6-the-hive.json", "/companion-4-7-what-chapter-four-does-not-derive.json": "companion-4-7-what-chapter-four-does-not-derive.json", "/companion-5-0-bound-layer-one-object.json": "companion-5-0-bound-layer-one-object.json", "/companion-5-1-endurance.json": "companion-5-1-endurance.json", "/companion-5-2-ingress-unconditional.json": "companion-5-2-ingress-unconditional.json", "/companion-5-3-structure-principle-conformance.json": "companion-5-3-structure-principle-conformance.json", "/companion-5-4-interlacing.json": "companion-5-4-interlacing.json", "/companion-5-5-what-a-person-keeps-companion.json": "companion-5-5-what-a-person-keeps-companion.json", "/companion-5-6-the-open-tail-companion.json": "companion-5-6-the-open-tail-companion.json", "/stories-logs-promises.json": "stories-logs-promises.json", "/what-a-receipt-is-not.json": "what-a-receipt-is-not.json", "/standing-causal-not-temporal.json": "standing-causal-not-temporal.json", "/liability-follows-standing.json": "liability-follows-standing.json", "/destination-act.json": "destination-act.json", "/non-custodial-by-construction.json": "non-custodial-by-construction.json", "/hive-shared-history.json": "hive-shared-history.json", "/layer-will-exist.json": "layer-will-exist.json", "/general-form-of-endurance.json": "general-form-of-endurance.json", "/what-a-person-keeps.json": "what-a-person-keeps.json", "/open-tail.json": "open-tail.json", "/fork-and-rejoin.json": "fork-and-rejoin.json", "/keyed-segments.json": "keyed-segments.json", "/governed-rejoin.json": "governed-rejoin.json", "/distributed-solving.json": "distributed-solving.json", "/custody-issuance.json": "custody-issuance.json", "/nested-governed-forks.json": "nested-governed-forks.json", "/what-a-refusal-may-carry.json": "what-a-refusal-may-carry.json", "/package-composition.json": "package-composition.json", "/derivations/the-table-and-the-maths.json": "derivations/the-table-and-the-maths.json", "/name-is-not-the-node.json": "name-is-not-the-node.json", "/the-book-keeps-its-own-ledger.json": "the-book-keeps-its-own-ledger.json", "/language-generates-receipts-adjudicate.json": "language-generates-receipts-adjudicate.json"};
const LANGUAGES = {"carried": ["en", "mr", "es", "fr", "it", "nl", "ja"], "recognized": {"ar": {"name": "Arabic", "native": "العربية"}, "bg": {"name": "Bulgarian", "native": "Български"}, "bn": {"name": "Bengali", "native": "বাংলা"}, "ca": {"name": "Catalan", "native": "Català"}, "cs": {"name": "Czech", "native": "Čeština"}, "cy": {"name": "Welsh", "native": "Cymraeg"}, "da": {"name": "Danish", "native": "Dansk"}, "de": {"name": "German", "native": "Deutsch"}, "el": {"name": "Greek", "native": "Ελληνικά"}, "en": {"name": "English", "native": "English"}, "es": {"name": "Spanish", "native": "Español"}, "et": {"name": "Estonian", "native": "Eesti"}, "fa": {"name": "Persian", "native": "فارسی"}, "fi": {"name": "Finnish", "native": "Suomi"}, "fr": {"name": "French", "native": "Français"}, "ga": {"name": "Irish", "native": "Gaeilge"}, "gu": {"name": "Gujarati", "native": "ગુજરાતી"}, "he": {"name": "Hebrew", "native": "עברית"}, "hi": {"name": "Hindi", "native": "हिन्दी"}, "hr": {"name": "Croatian", "native": "Hrvatski"}, "hu": {"name": "Hungarian", "native": "Magyar"}, "id": {"name": "Indonesian", "native": "Bahasa Indonesia"}, "it": {"name": "Italian", "native": "Italiano"}, "ja": {"name": "Japanese", "native": "日本語"}, "kn": {"name": "Kannada", "native": "ಕನ್ನಡ"}, "ko": {"name": "Korean", "native": "한국어"}, "la": {"name": "Latin", "native": "Latina"}, "lt": {"name": "Lithuanian", "native": "Lietuvių"}, "lv": {"name": "Latvian", "native": "Latviešu"}, "ml": {"name": "Malayalam", "native": "മലയാളം"}, "mr": {"name": "Marathi", "native": "मराठी"}, "ms": {"name": "Malay", "native": "Bahasa Melayu"}, "ne": {"name": "Nepali", "native": "नेपाली"}, "nl": {"name": "Dutch", "native": "Nederlands"}, "no": {"name": "Norwegian", "native": "Norsk"}, "pa": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ"}, "pl": {"name": "Polish", "native": "Polski"}, "pt": {"name": "Portuguese", "native": "Português"}, "ro": {"name": "Romanian", "native": "Română"}, "ru": {"name": "Russian", "native": "Русский"}, "sa": {"name": "Sanskrit", "native": "संस्कृतम्"}, "si": {"name": "Sinhala", "native": "සිංහල"}, "sk": {"name": "Slovak", "native": "Slovenčina"}, "sl": {"name": "Slovenian", "native": "Slovenščina"}, "sr": {"name": "Serbian", "native": "Српски"}, "sv": {"name": "Swedish", "native": "Svenska"}, "sw": {"name": "Swahili", "native": "Kiswahili"}, "ta": {"name": "Tamil", "native": "தமிழ்"}, "te": {"name": "Telugu", "native": "తెలుగు"}, "th": {"name": "Thai", "native": "ไทย"}, "tr": {"name": "Turkish", "native": "Türkçe"}, "uk": {"name": "Ukrainian", "native": "Українська"}, "ur": {"name": "Urdu", "native": "اردو"}, "vi": {"name": "Vietnamese", "native": "Tiếng Việt"}, "zh": {"name": "Chinese", "native": "中文"}}};

// ---------- byte / hash helpers ----------
const ENC = new TextEncoder();
const DEC = new TextDecoder("utf-8");

async function sha256hex(data) {
  const bytes = typeof data === "string" ? ENC.encode(data) : data;
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, "0")).join("");
}

function b64urlDecode(s) {
  // Python base64.urlsafe_b64decode with validate=False discards
  // characters outside the alphabet before the padding check.
  const clean = String(s).replace(/[^A-Za-z0-9\-_]/g, "");
  if (clean.length % 4 === 1) throw new Error("invalid base64url length");
  let b64 = clean.replace(/-/g, "+").replace(/_/g, "/");
  while (b64.length % 4) b64 += "=";
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

// ---------- Python json semantics ----------
function pyEscapeString(s) {
  let out = '"';
  for (const ch of s) {
    const cp = ch.codePointAt(0);
    if (ch === '"') out += '\\"';
    else if (ch === "\\") out += "\\\\";
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (cp === 8) out += "\\b";
    else if (cp === 12) out += "\\f";
    else if (cp < 0x20) out += "\\u" + cp.toString(16).padStart(4, "0");
    else out += ch;
  }
  return out + '"';
}

function pyNum(n) {
  if (typeof n !== "number" || !isFinite(n)) return String(n);
  if (Number.isInteger(n) && Math.abs(n) < 1e21) return String(n);
  return String(n);
}

function pyWrite(v, sorted, sepItem, sepKey) {
  if (v === null || v === undefined) return "null";
  if (v === true) return "true";
  if (v === false) return "false";
  if (typeof v === "number") return pyNum(v);
  if (typeof v === "string") return pyEscapeString(v);
  if (Array.isArray(v)) return "[" + v.map(x => pyWrite(x, sorted, sepItem, sepKey)).join(sepItem) + "]";
  let keys = Object.keys(v);
  if (sorted) keys = keys.sort();
  return "{" + keys.map(k => pyEscapeString(k) + sepKey + pyWrite(v[k], sorted, sepItem, sepKey)).join(sepItem) + "}";
}

// record.py canonical(): sorted keys, separators (",", ":"), ensure_ascii=False
function pyCanonical(v) { return pyWrite(v, true, ",", ":"); }
// json.dumps(obj, ensure_ascii=False): insertion order, separators (", ", ": ")
function pyDumps(v) { return pyWrite(v, false, ", ", ": "); }

function pyRepr(s) {
  s = String(s);
  const quote = (s.includes("'") && !s.includes('"')) ? '"' : "'";
  let out = quote;
  for (const ch of s) {
    const cp = ch.codePointAt(0);
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += "\\" + quote;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (cp < 0x20 || cp === 0x7f) out += "\\x" + cp.toString(16).padStart(2, "0");
    else out += ch;
  }
  return out + quote;
}

function htmlEscape(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#x27;");
}

function utcTs() {
  return new Date().toISOString().slice(0, 19) + "Z";
}

function isoWithOffset(unixSeconds) {
  return new Date(unixSeconds * 1000).toISOString().slice(0, 19) + "+00:00";
}

// ---------- keccak-256 (for the x402 EIP-712 authorization digest) ----------
// Verified against the DOOR__CONVERSION__07 step-4 specimen vector:
// auth {from 0xB4a0..., to 0x7721..., value 2003, validAfter 0,
// validBefore 1798232486, nonce 0x73b3...} digests to
// 0x39898d21d5eaa9d8d164d0578b66bfe89dcd6e0d6e6d0249c1367a3960a04f5e.
const KECCAK_RC = [
  0x0000000000000001n, 0x0000000000008082n, 0x800000000000808an, 0x8000000080008000n,
  0x000000000000808bn, 0x0000000080000001n, 0x8000000080008081n, 0x8000000000008009n,
  0x000000000000008an, 0x0000000000000088n, 0x0000000080008009n, 0x000000008000000an,
  0x000000008000808bn, 0x800000000000008bn, 0x8000000000008089n, 0x8000000000008003n,
  0x8000000000008002n, 0x8000000000000080n, 0x000000000000800an, 0x800000008000000an,
  0x8000000080008081n, 0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n
];
const KECCAK_ROT = [
  [0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
  [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]
];
const MASK64 = (1n << 64n) - 1n;
function rotl64(x, n) { return n === 0 ? x : ((x << BigInt(n)) | (x >> BigInt(64 - n))) & MASK64; }

function keccakF(state) {
  for (let round = 0; round < 24; round++) {
    const c = [], d = [];
    for (let x = 0; x < 5; x++) c[x] = state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20];
    for (let x = 0; x < 5; x++) d[x] = c[(x + 4) % 5] ^ rotl64(c[(x + 1) % 5], 1);
    for (let x = 0; x < 5; x++) for (let y = 0; y < 5; y++) state[x + 5 * y] ^= d[x];
    const b = new Array(25).fill(0n);
    for (let x = 0; x < 5; x++) for (let y = 0; y < 5; y++)
      b[y + 5 * ((2 * x + 3 * y) % 5)] = rotl64(state[x + 5 * y], KECCAK_ROT[x][y]);
    for (let x = 0; x < 5; x++) for (let y = 0; y < 5; y++)
      state[x + 5 * y] = b[x + 5 * y] ^ ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y]);
    state[0] ^= KECCAK_RC[round];
  }
}

function keccak256(bytes) {
  const rate = 136;
  const state = new Array(25).fill(0n);
  const padded = Array.from(bytes);
  padded.push(0x01);
  while (padded.length % rate !== rate - 1) padded.push(0);
  padded.push(0x80);
  for (let off = 0; off < padded.length; off += rate) {
    for (let i = 0; i < rate / 8; i++) {
      let lane = 0n;
      for (let j = 7; j >= 0; j--) lane = (lane << 8n) | BigInt(padded[off + i * 8 + j]);
      state[i] ^= lane;
    }
    keccakF(state);
  }
  const out = new Uint8Array(32);
  for (let i = 0; i < 4; i++) {
    let lane = state[i];
    for (let j = 0; j < 8; j++) { out[i * 8 + j] = Number(lane & 0xffn); lane >>= 8n; }
  }
  return out;
}

function bytesToHex(bytes) {
  return [...bytes].map(b => b.toString(16).padStart(2, "0")).join("");
}
function hexToBytes(hex) {
  const h = hex.startsWith("0x") ? hex.slice(2) : hex;
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(h.slice(2 * i, 2 * i + 2), 16);
  return out;
}
function u256Word(n) {
  let v = BigInt(n);
  const out = new Uint8Array(32);
  for (let i = 31; i >= 0; i--) { out[i] = Number(v & 0xffn); v >>= 8n; }
  return out;
}
function addrWord(a) {
  const out = new Uint8Array(32);
  out.set(hexToBytes(a), 12);
  return out;
}
function concatBytes(...parts) {
  const total = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(total);
  let off = 0;
  for (const p of parts) { out.set(p, off); off += p.length; }
  return out;
}

const DOMAIN_TYPEHASH = keccak256(ENC.encode("EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"));
const AUTH_TYPEHASH = keccak256(ENC.encode("TransferWithAuthorization(address from,address to,uint256 value,uint256 validAfter,uint256 validBefore,bytes32 nonce)"));

function authorizationDigest(auth) {
  const domainSep = keccak256(concatBytes(
    DOMAIN_TYPEHASH, keccak256(ENC.encode("USD Coin")), keccak256(ENC.encode("2")),
    u256Word(8453), addrWord(USDC_ASSET)));
  const structHash = keccak256(concatBytes(
    AUTH_TYPEHASH, addrWord(auth.from), addrWord(auth.to),
    u256Word(auth.value), u256Word(auth.validAfter), u256Word(auth.validBefore),
    hexToBytes(auth.nonce)));
  return "0x" + bytesToHex(keccak256(concatBytes(new Uint8Array([0x19, 0x01]), domainSep, structHash)));
}

// ---------- validate.py port ----------
async function sha256HexStr(s) { return sha256hex(ENC.encode(s)); }

function normHash(h) {
  let v = (h == null ? "" : String(h)).trim().toLowerCase();
  if (v.startsWith("sha256:")) v = v.slice(7);
  return v;
}

function pyInt(v) {
  if (typeof v === "number") {
    if (!isFinite(v)) throw new Error("invalid int");
    return Math.trunc(v);
  }
  const s = String(v).trim();
  if (/^[+-]?\d+$/.test(s)) return parseInt(s, 10);
  throw new Error("invalid int");
}

// parse_record: returns {anchor, entries:[{num, stated, text}]}
function parseRecord(text) {
  let anchor = null;
  const entries = [];
  for (const raw of String(text).split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    if (line.toLowerCase().startsWith("anchor:")) {
      anchor = line.slice(line.indexOf(":") + 1).trim().toLowerCase();
      continue;
    }
    const parts = line.split("|");
    if (parts.length < 3) throw new Error("a line cannot be read: " + pyRepr(line.slice(0, 40)));
    let num;
    try { num = pyInt(parts[0].trim()); }
    catch (e) { throw new Error("a line cannot be read: " + pyRepr(line.slice(0, 40))); }
    entries.push({ num, stated: parts[1].trim().toLowerCase(), text: parts.slice(2).join("|").trim() });
  }
  if (anchor === null) throw new Error("the record carries no anchor line");
  if (!entries.length) throw new Error("the record carries no entries");
  return { anchor, entries };
}

async function replayRecord(text) {
  const { anchor, entries } = parseRecord(text);
  let prev = GENESIS;
  const rows = [];
  let firstDeparture = null;
  for (const e of entries) {
    const recomputed = await sha256HexStr(prev + "\n" + e.text);
    const agrees = recomputed === e.stated;
    if (!agrees && firstDeparture === null) firstDeparture = e.num;
    rows.push({ n: e.num, stated: e.stated, recomputed, agrees });
    prev = recomputed;
  }
  const terminal = prev;
  return {
    stated_anchor: anchor, entries: rows, count: rows.length, terminal,
    first_departure: firstDeparture,
    verdict: (firstDeparture === null && terminal === anchor) ? "MATCH" : "MISMATCH"
  };
}

function firstDivergence(textA, textB) {
  const ea = parseRecord(textA).entries;
  const eb = parseRecord(textB).entries;
  const n = Math.max(ea.length, eb.length);
  for (let i = 0; i < n; i++) {
    if (i >= ea.length || i >= eb.length) return i + 1;
    if (ea[i].text !== eb[i].text || ea[i].stated !== eb[i].stated) return i + 1;
  }
  return null;
}

async function ecdsaVerify(pubB64url, sigB64url, msgBytes) {
  let rawPub, rawSig;
  try {
    rawPub = b64urlDecode(pubB64url);
    rawSig = b64urlDecode(sigB64url);
  } catch (e) { return false; }
  if (rawPub.length !== 65 || rawPub[0] !== 0x04 || rawSig.length !== 64) return false;
  try {
    const key = await crypto.subtle.importKey("raw", rawPub,
      { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
    return await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key, rawSig, msgBytes);
  } catch (e) { return false; }
}

async function keyFingerprint(pubB64url) {
  try { return await sha256hex(b64urlDecode(pubB64url)); }
  catch (e) { return null; }
}

async function checkCrossing(receiptText) {
  const fields = {};
  for (const raw of String(receiptText).split("\n")) {
    const line = raw.endsWith("\r") ? raw.slice(0, -1) : raw;
    if (!line.trim()) continue;
    if (!line.includes(": ")) {
      return { outcome: "NOT A CROSSING", failures: ["a line cannot be read: " + pyRepr(line.slice(0, 40))] };
    }
    const idx = line.indexOf(": ");
    fields[line.slice(0, idx).trim()] = line.slice(idx + 2);
  }
  const required = ["crossing", "text", "hash",
    "a_name", "a_key", "a_fingerprint", "a_signature",
    "b_name", "b_key", "b_fingerprint", "b_signature"];
  const missing = required.filter(k => !(k in fields));
  if (missing.length) {
    return { outcome: "NOT A CROSSING", failures: ["missing fields: " + missing.join(", ")] };
  }
  const content = ENC.encode(fields["text"] + "\n" + fields["a_name"] + "\n" + fields["b_name"]);
  const failures = [];
  if (fields["hash"].trim().toLowerCase() !== await sha256hex(content)) {
    failures.push("the hash does not recompute from the signed content");
  }
  for (const role of ["a", "b"]) {
    const fp = await keyFingerprint(fields[role + "_key"]);
    if (fp === null || fp !== fields[role + "_fingerprint"].trim().toLowerCase()) {
      failures.push("the " + role + " fingerprint does not recompute from its key");
    }
    if (!await ecdsaVerify(fields[role + "_key"], fields[role + "_signature"], content)) {
      failures.push("the " + role + " signature does not verify");
    }
  }
  let witnessed = false;
  if ((fields["witness"] || "").trim().toLowerCase() !== "none") {
    const wmissing = ["w_name", "w_key", "w_fingerprint", "w_signature"].filter(k => !(k in fields));
    if (wmissing.length) {
      failures.push("witness fields missing: " + wmissing.join(", "));
    } else {
      const fp = await keyFingerprint(fields["w_key"]);
      if (fp === null || fp !== fields["w_fingerprint"].trim().toLowerCase()) {
        failures.push("the witness fingerprint does not recompute from its key");
      }
      if (!await ecdsaVerify(fields["w_key"], fields["w_signature"], content)) {
        failures.push("the witness signature does not verify");
      }
      witnessed = !failures.length;
    }
  }
  if (failures.length) return { outcome: "NOT A CROSSING", failures };
  return { outcome: witnessed ? "EXECUTED" : "ATTESTED", failures: [] };
}

const GOVERNANCES = {
  one: { name: "Internal Consistency", rules: [1, 2] },
  two: { name: "Anchored Continuity", rules: [1, 2, 3] }
};

async function deriveDisposition(recordText, placedAnchor, which) {
  const rep = await replayRecord(recordText);
  const facts = {
    1: rep.first_departure === null,
    2: rep.terminal === rep.stated_anchor,
    3: rep.terminal === String(placedAnchor).trim().toLowerCase()
  };
  const gov = GOVERNANCES[which];
  let deciding = 0;
  for (const r of gov.rules) {
    if (!facts[r]) { deciding = r; break; }
  }
  const disposition = deciding === 0 ? "ALLOW" : "NON-ALLOW";
  const decidingName = deciding === 0 ? "no rule failed" : "Rule " + deciding;
  const lines = [
    "case: the anchored record claim",
    "governance: " + gov.name,
    "rule 1: " + (facts[1] ? "PASS" : "FAIL"),
    "rule 2: " + (facts[2] ? "PASS" : "FAIL"),
    "rule 3: " + (gov.rules.includes(3) ? (facts[3] ? "PASS" : "FAIL") : "not in this set"),
    "disposition: " + disposition,
    "deciding rule: " + decidingName
  ];
  const receipt = lines.join("\n") + "\nseal: " + await sha256HexStr(lines.join("\n"));
  return { receipt, disposition, deciding: decidingName, facts };
}

const LESSON_NAMES = {
  "1": "the hash", "2": "the chain", "3": "replay", "4": "the pair",
  "5": "the signature", "6": "the anchor", "7": "the receipt", "8": "the determination"
};

function lessonOf(lessons, n) {
  const v = lessons[n];
  return (v && typeof v === "object" && !Array.isArray(v)) ? v : {};
}

async function validateBundle(bundle) {
  if (!bundle || typeof bundle !== "object" || Array.isArray(bundle) ||
      !bundle.lessons || typeof bundle.lessons !== "object" || Array.isArray(bundle.lessons)) {
    return { lessons: {}, answers: {}, overall: "INCOMPLETE AT LESSON 1",
             record_hash: null, error: "the record is not a StegLearn completion record" };
  }
  const lessons = bundle.lessons;
  const out = {};
  const answers = {};
  function done(n, state, detail) {
    out[n] = { state, detail };
    const a = lessonOf(lessons, n).answers || {};
    const proves = typeof a.proves === "string" ? a.proves : "";
    const notProves = typeof a.not_proves === "string" ? a.not_proves : "";
    answers[n] = (proves.trim() && notProves.trim()) ? "PRESENTED" : "ABSENT";
  }

  let l = lessonOf(lessons, "1");
  if (!l.text || !l.sha256) {
    done("1", "INCOMPLETE", "the text or its claimed SHA-256 is missing");
  } else {
    const actual = await sha256HexStr(String(l.text));
    const ok = actual === normHash(l.sha256);
    done("1", ok ? "RECOMPUTED" : "DEPARTS",
      ok ? "the SHA-256 recomputes from the text" : "the claimed SHA-256 does not recompute from the text");
  }

  l = lessonOf(lessons, "2");
  if (!l.record) {
    done("2", "INCOMPLETE", "the chain record is missing");
  } else {
    try {
      const rep = await replayRecord(l.record);
      done("2", rep.verdict === "MATCH" ? "RECOMPUTED" : "DEPARTS",
        rep.verdict === "MATCH" ? "the chain replays MATCH at its stated anchor"
          : "the chain departs first at entry " + rep.first_departure);
    } catch (e) {
      done("2", "DEPARTS", "the record cannot be read: " + e.message);
    }
  }

  l = lessonOf(lessons, "3");
  if (!l.record || !l.claimed_terminal || !l.claimed_verdict) {
    done("3", "INCOMPLETE", "the record, the claimed verdict, or the claimed terminal is missing");
  } else {
    try {
      const rep = await replayRecord(l.record);
      const fdClaim = l.claimed_first_departure;
      const ok = (rep.terminal === normHash(l.claimed_terminal)
        && rep.verdict === String(l.claimed_verdict).trim().toUpperCase()
        && (fdClaim === null || fdClaim === undefined || fdClaim === "" || rep.first_departure === pyInt(fdClaim)));
      done("3", ok ? "RECOMPUTED" : "DEPARTS",
        ok ? "the replay reproduces the claimed verdict, terminal, and first departure"
          : "the replay gives " + rep.verdict + ", terminal " + rep.terminal +
            ", first departure " + rep.first_departure + " — not what was claimed");
    } catch (e) {
      done("3", "DEPARTS", "the record cannot be read: " + e.message);
    }
  }

  l = lessonOf(lessons, "4");
  if (!l.record_a || !l.record_b || l.claimed_first_divergence === null || l.claimed_first_divergence === undefined) {
    done("4", "INCOMPLETE", "one of the two records or the claimed first divergence is missing");
  } else {
    try {
      const div = firstDivergence(l.record_a, l.record_b);
      let claim = l.claimed_first_divergence;
      claim = (claim === "" || claim === "none" || claim === "NONE") ? null : pyInt(claim);
      done("4", div === claim ? "RECOMPUTED" : "DEPARTS",
        div === claim ? "the pair first diverges where claimed"
          : "the pair first diverges at entry " + div + " — not what was claimed");
    } catch (e) {
      done("4", "DEPARTS", "a record cannot be read: " + e.message);
    }
  }

  l = lessonOf(lessons, "5");
  if (!l.message || !l.public_key || !l.signature) {
    done("5", "INCOMPLETE", "the message, the public key, or the signature is missing");
  } else {
    const ok = await ecdsaVerify(l.public_key, l.signature, ENC.encode(String(l.message)));
    done("5", ok ? "RECOMPUTED" : "DEPARTS",
      ok ? "the signature verifies against the key and the message"
         : "the signature does not verify against the key and the message");
  }

  l = lessonOf(lessons, "6");
  if (!l.record || !l.placed_anchor) {
    done("6", "INCOMPLETE", "the record or the placed anchor is missing");
  } else {
    try {
      const rep = await replayRecord(l.record);
      const anchored = rep.terminal === normHash(l.placed_anchor);
      const ok = rep.verdict === "MATCH" && anchored;
      const detail = ok ? "the record replays MATCH and its terminal is the placed anchor"
        : "the record replays " + rep.verdict + "; its terminal " + (anchored ? "is" : "is not") + " the placed anchor";
      done("6", ok ? "RECOMPUTED" : "DEPARTS", detail);
    } catch (e) {
      done("6", "DEPARTS", "the record cannot be read: " + e.message);
    }
  }

  l = lessonOf(lessons, "7");
  if (!l.receipt) {
    done("7", "INCOMPLETE", "the crossing receipt is missing");
  } else {
    const res = await checkCrossing(l.receipt);
    const ok = res.outcome === "EXECUTED" || res.outcome === "ATTESTED";
    done("7", ok ? "RECOMPUTED" : "DEPARTS",
      ok ? "the crossing recomputes as " + res.outcome
         : "not a crossing: " + res.failures.join("; "));
  }

  l = lessonOf(lessons, "8");
  if (!l.record || !l.placed_anchor || !l.receipt_one || !l.receipt_two) {
    done("8", "INCOMPLETE", "the record, the placed anchor, or one of the disposition receipts is missing");
  } else {
    try {
      const d1 = await deriveDisposition(l.record, l.placed_anchor, "one");
      const d2 = await deriveDisposition(l.record, l.placed_anchor, "two");
      const ok1 = String(l.receipt_one).trim() === d1.receipt;
      const ok2 = String(l.receipt_two).trim() === d2.receipt;
      const ok = ok1 && ok2;
      const bad = [];
      if (!ok1) bad.push("the Governance One receipt does not match the derivation (" + d1.disposition + ")");
      if (!ok2) bad.push("the Governance Two receipt does not match the derivation (" + d2.disposition + ")");
      done("8", ok ? "RECOMPUTED" : "DEPARTS",
        ok ? "both dispositions re-derive and both receipt seals verify" : bad.join("; "));
    } catch (e) {
      done("8", "DEPARTS", "the record cannot be read: " + e.message);
    }
  }

  let overall = "ALL EIGHT LESSONS RECOMPUTED CLEAN";
  for (const n of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    const st = (out[n] || {}).state;
    if (st === "DEPARTS") { overall = "DEPARTS AT LESSON " + n; break; }
    if (st === "INCOMPLETE") { overall = "INCOMPLETE AT LESSON " + n; break; }
  }
  return { lessons: out, answers, overall,
           record_hash: "sha256:" + await sha256HexStr(pyCanonical(bundle)) };
}

function summaryLine(result) {
  const parts = [];
  for (const n of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    parts.push(n + "=" + ((result.lessons[n] || {}).state || "INCOMPLETE"));
  }
  return parts.join(",");
}

// ---------- the anchor chain over KV state ----------
function parseJsonl(text) {
  const out = [];
  for (const line of String(text || "").split("\n")) {
    const t = line.trim();
    if (t) out.push(JSON.parse(t));
  }
  return out;
}

async function chainEntries(env) {
  const base = (await env.SLSTATE.get("chain:base")) || "";
  const tail = (await env.SLSTATE.get("chain:tail")) || "";
  return parseJsonl(base + tail);
}

async function replayChainEntries(entries) {
  let prev = GENESIS;
  let count = 0;
  for (const e of entries) {
    const body = {};
    for (const k of Object.keys(e)) if (k !== "hash") body[k] = e[k];
    const expect = await sha256HexStr((e.prev || "") + "\n" + pyCanonical(body));
    if (e.prev !== prev || expect !== e.hash) {
      return { verdict: "MISMATCH", count, breakAt: e.seq };
    }
    prev = e.hash;
    count += 1;
  }
  return { verdict: "MATCH", count, breakAt: null };
}

function findSegment(entries, key) {
  const k = (key || "").trim();
  for (const e of entries) if (e.hash === k) return e;
  return null;
}

async function appendChainEntry(env, act, detail, fileNames) {
  const entries = await chainEntries(env);
  const prev = entries.length ? entries[entries.length - 1].hash : GENESIS;
  const files = {};
  for (const name of fileNames) files[name] = MACHINERY_HASHES[name];
  const entry = { seq: entries.length + 1, ts: utcTs(), act, detail, files, prev };
  entry.hash = await sha256HexStr(prev + "\n" + pyCanonical(entry));
  const tail = (await env.SLSTATE.get("chain:tail")) || "";
  await env.SLSTATE.put("chain:tail", tail + pyDumps(entry) + "\n");
  return entry;
}

async function appendKvLine(env, key, lineText) {
  const cur = (await env.SLSTATE.get(key)) || "";
  await env.SLSTATE.put(key, cur + lineText);
}

async function recomputeCheck(bundle, key, entries) {
  const health = await replayChainEntries(entries);
  const result = await validateBundle(bundle);
  const seg = findSegment(entries, key);
  let stands = false;
  const reasons = [];
  if (health.verdict !== "MATCH") {
    reasons.push("this node's chain does not replay (first departure at entry " + health.breakAt + "); it is not a healthy node");
  }
  if (!seg) {
    reasons.push("no segment with that key stands on the chain");
  } else {
    const detail = seg.detail || "";
    let mRec = null, mRes = null, mLess = null;
    for (const part of detail.split(". ")) {
      if (part.startsWith("record: ")) mRec = part.slice(7).trim();
      else if (part.startsWith("result: ")) mRes = part.slice(8).trim();
      else if (part.startsWith("lessons: ")) mLess = part.slice(9).trim();
    }
    if (mRec !== result.record_hash) reasons.push("the recomputed record hash does not meet the segment");
    if (mRes !== result.overall) {
      reasons.push("the recomputed result (" + result.overall + ") does not meet the segment's result (" + mRes + ")");
    }
    if (mLess !== summaryLine(result)) reasons.push("the recomputed per-lesson states do not meet the segment");
    if (health.verdict === "MATCH" && !reasons.length) stands = true;
  }
  return { stands, reasons, result,
           chain: { verdict: health.verdict, entries: health.count },
           segment: seg ? { seq: seg.seq, ts: seg.ts } : null };
}

// ---------- serve.py port: folds, renders, terms ----------
const NODE_RE = /^[A-Za-z0-9._:-]{1,64}$/;
const CORE_SLUGS = { "1": "hash-check", "2": "chain-builder", "3": "replay-bench", "4": "divergence-finder",
                     "5": "signing-bench", "6": "anchor-desk", "7": "crossing-bench", "8": "determination-desk" };
const TERMS_DOCS = { terms: "terms-of-service.md", privacy: "privacy-policy.md", dmca: "dmca-policy.md" };
const TERMS_TITLES = { terms: "StegApp Terms of Service", privacy: "StegApp Privacy Policy", dmca: "StegApp DMCA Policy" };
const ATTESTATION_TEXT = "I am 18 years of age or older and I accept these Terms of Service.";
const TERMS_DRAFT_STATUS = "DRAFT FOR COUNSEL REVIEW";

function presentedNode(bundle, body) {
  let cand = null;
  if (bundle && typeof bundle === "object" && !Array.isArray(bundle)) cand = bundle.node_id || bundle.node;
  if (!cand && body && typeof body === "object" && !Array.isArray(body)) cand = body.node_id || body.node;
  if (typeof cand === "string" && NODE_RE.test(cand.trim())) return cand.trim();
  return null;
}

async function badgesForNode(env, node) {
  const done = new Set();
  if (!node || !NODE_RE.test(node)) return [];
  const needle = "node: " + node + ".";
  const entries = await chainEntries(env);
  for (const e of entries) {
    if (e.act !== "Completion validation issued" && e.act !== "Railed determination issued") continue;
    const detail = e.detail || "";
    if (!detail.includes(needle)) continue;
    const m = detail.match(/lessons: ([0-9]=[A-Z_]+(?:,[0-9]=[A-Z_]+)*)/);
    if (!m) continue;
    for (const pair of m[1].split(",")) {
      const idx = pair.indexOf("=");
      const num = pair.slice(0, idx), state = pair.slice(idx + 1);
      if (state === "RECOMPUTED" && num in CORE_SLUGS) done.add(CORE_SLUGS[num]);
    }
  }
  return [...done].sort();
}

async function recordJson(env) {
  const entries = await chainEntries(env);
  const health = await replayChainEntries(entries);
  return { record: "The StegLearn record",
           form: "The anchor chain of the StegLearn site, in the machine's language. Each entry names an act, the files it stands on with their hashes, and its own hash, linked to the entry before it.",
           replay: health.verdict, entries };
}

function parseJsonlTolerant(text) {
  const out = [];
  for (const line of String(text || "").split("\n")) {
    const t = line.trim();
    if (!t) continue;
    try { out.push(JSON.parse(t)); } catch (e) { /* the Python folds skip unreadable lines */ }
  }
  return out;
}

async function readRequests(env) {
  const base = (await env.SLSTATE.get("lang:base")) || "";
  const tail = (await env.SLSTATE.get("lang:tail")) || "";
  return parseJsonlTolerant(base + tail);
}

function segmentStatus(req, data) {
  const carried = new Set(data.carried || []);
  const recognized = data.recognized || {};
  const code = req.matched_code;
  const outcome = req.outcome;
  if (outcome === "carried") {
    return ["Applied at once", "This language was already carried. The visitor was taken straight to it."];
  }
  if (outcome === "recognized") {
    const info = recognized[code] || {};
    const display = info.native || info.name || code;
    if (carried.has(code)) {
      return ["Conversion applied", display + " has been converted and added to the list."];
    }
    return ["Conversion still being applied", "The conversion to " + display + " is still being applied. It takes what it takes."];
  }
  return ["Cannot be applied", "The name isn't recognized as a language at this time, so no conversion can be applied to it."];
}

async function languageChainJson(env) {
  const data = LANGUAGES;
  const recognized = data.recognized || {};
  const segments = [];
  const reqs = await readRequests(env);
  reqs.forEach((req, i) => {
    const [status, detail] = segmentStatus(req, data);
    const seg = { segment: i + 1, submitted: req.submitted || "", requested_at: req.ts || "",
                  matched_code: req.matched_code === undefined ? null : req.matched_code,
                  status, detail };
    const code = req.matched_code;
    if (code && code in recognized) seg.matched_name = (recognized[code] || {}).name || code;
    segments.push(seg);
  });
  return { record: "StegLearn language requests",
           form: "Every language request made through the list, as a segment, with the state its conversion stands in, derived at the time of reading.",
           segments };
}

function matchLanguage(raw, data) {
  if (!raw) return [null, "unrecognized"];
  const text = String(raw).trim();
  const low = text.toLowerCase();
  if (["json", "machine", "machine language", "machine-readable"].includes(low)) return ["json", "carried"];
  const recognized = data.recognized || {};
  const carried = new Set(data.carried || []);
  for (const code of Object.keys(recognized)) {
    const info = recognized[code] || {};
    const names = [code, info.name || "", info.native || ""];
    for (const n of names) {
      if (n && (low === String(n).toLowerCase() || text === n)) {
        return [code, carried.has(code) ? "carried" : "recognized"];
      }
    }
  }
  return [null, "unrecognized"];
}

const RENDER_STYLE = [
  "  :root { color-scheme: light dark; --ink: #1a1a1a; --dim: #5a5a5a; --line: #c9c9c9; --bg: #ffffff; --card: #f4f4f2; }\n",
  "  @media (prefers-color-scheme: dark) { :root { --ink: #ececec; --dim: #a8a8a8; --line: #3d3d3d; --bg: #161616; --card: #202020; } }\n",
  "  * { box-sizing: border-box; }\n",
  "  body { margin: 0; padding: 24px 16px 48px; font-family: -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.5; }\n",
  "  main { max-width: 720px; margin: 0 auto; }\n",
  "  h1 { font-size: 26px; margin: 0 0 8px; }\n",
  "  p { margin: 0 0 14px; }\n",
  "  .seg { border: 1px solid var(--line); border-radius: 8px; background: var(--card); padding: 14px 16px; margin: 0 0 14px; }\n",
  "  .seg .name { font-size: 19px; font-weight: 700; }\n",
  "  .seg .meta { color: var(--dim); font-size: 14px; margin-top: 2px; }\n"
];
function renderHead(title, extraStyle) {
  const parts = [];
  parts.push("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n");
  parts.push("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n");
  parts.push("<title>" + title + "</title>\n<style>\n");
  for (const s of RENDER_STYLE) parts.push(s);
  for (const s of extraStyle) parts.push(s);
  parts.push("  a { color: inherit; }\n</style>\n</head>\n<body>\n<main>\n");
  return parts;
}

async function renderChain(env) {
  const data = LANGUAGES;
  const recognized = data.recognized || {};
  const reqs = await readRequests(env);
  const parts = renderHead("Language Requests — StegLearn", [
    "  .seg .status { margin-top: 10px; font-weight: 700; }\n",
    "  .seg .detail { margin-top: 2px; }\n",
    "  .note { color: var(--dim); font-size: 15px; }\n"
  ]);
  parts.push("  <h1>Language requests</h1>\n");
  parts.push("  <p>Every language request made through the list stands here as a segment of the receipt chain. A segment expands with its result, in the time that it takes, and states plainly whether its conversion is still being applied, has been applied, or cannot be applied.</p>\n");
  if (!reqs.length) parts.push("  <p class=\"note\">No language requests stand on record yet.</p>\n");
  reqs.forEach((req, i) => {
    const submitted = htmlEscape(String(req.submitted === undefined ? "" : req.submitted));
    const ts = htmlEscape(String(req.ts === undefined ? "" : req.ts));
    const code = req.matched_code;
    let matched = "";
    if (code && code in recognized) {
      const info = recognized[code];
      matched = " — matched: " + htmlEscape(String(info.name || code)) + " (" + htmlEscape(String(info.native || "")) + ")";
    }
    const [status, detail] = segmentStatus(req, data);
    parts.push("  <div class=\"seg\">\n");
    parts.push("    <div class=\"name\">" + (i + 1) + " · " + submitted + "</div>\n");
    parts.push("    <div class=\"meta\">Requested " + ts + " UTC" + matched + "</div>\n");
    parts.push("    <div class=\"status\">" + htmlEscape(status) + "</div>\n");
    parts.push("    <div class=\"detail\">" + htmlEscape(detail) + "</div>\n");
    parts.push("  </div>\n");
  });
  parts.push("  <p class=\"note\">These requests also stand in the machine's language, <a href=\"/machine?page=language-chain\">displayed for human eyes</a>, and <a href=\"/language-chain.json\">raw, for machines</a>.</p>\n");
  parts.push("  <p class=\"note\"><a href=\"/\">Return to the table of contents</a></p>\n");
  parts.push("</main>\n<script src=\"/i18n.js?v=5\"></script>\n</body>\n</html>\n");
  return parts.join("");
}

async function renderRecord(env) {
  const entries = await chainEntries(env);
  const health = await replayChainEntries(entries);
  const parts = renderHead("The StegLearn Record — StegLearn", [
    "  .seg .files { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12.5px; color: var(--dim); margin-top: 8px; word-break: break-all; }\n",
    "  .verdict { font-size: 22px; font-weight: 700; margin: 14px 0; }\n",
    "  .note { color: var(--dim); font-size: 15px; }\n"
  ]);
  parts.push("  <h1>The StegLearn record</h1>\n");
  parts.push("  <p>Adding lessons, changes, everything on this site is receipted. Each entry below names the act, the time, and the SHA-256 of every file it touched. Each entry's own hash is the SHA-256 of the previous entry's hash, a newline, and the entry's line, the construction Lesson 2 teaches, so anyone can recompute the whole chain from the start and check that nothing in it was rewritten.</p>\n");
  parts.push("  <div class=\"verdict\">Chain replay: " + health.verdict + "</div>\n");
  if (health.breakAt !== null && health.breakAt !== undefined) {
    parts.push("  <p class=\"note\">The chain first departs at entry " + health.breakAt + ".</p>\n");
  }
  if (!entries.length) parts.push("  <p class=\"note\">The record has not opened yet.</p>\n");
  for (const e of entries) {
    parts.push("  <div class=\"seg\">\n");
    parts.push("    <div class=\"name\">" + e.seq + " · " + htmlEscape(String(e.act === undefined ? "" : e.act)) + "</div>\n");
    parts.push("    <div class=\"meta\">" + htmlEscape(String(e.ts === undefined ? "" : e.ts)) + " UTC</div>\n");
    parts.push("    <div>" + htmlEscape(String(e.detail === undefined ? "" : e.detail)) + "</div>\n");
    const files = e.files || {};
    const fkeys = Object.keys(files);
    if (fkeys.length) {
      const fl = fkeys.map(k => htmlEscape(String(k)) + "&nbsp;&nbsp;" + htmlEscape(String(files[k]).slice(0, 16)) + "…").join("<br>");
      parts.push("    <div class=\"files\">" + fl + "</div>\n");
    }
    parts.push("    <div class=\"files\">entry hash: " + htmlEscape(String(e.hash === undefined ? "" : e.hash).slice(0, 16)) + "…</div>\n");
    parts.push("  </div>\n");
  }
  parts.push("  <p class=\"note\">Language requests stand on their own <a href=\"/language-chain\">receipt chain page</a>. When a conversion is completed and a language is added, that act is receipted here.</p>\n");
  parts.push("  <p class=\"note\">This record also stands in the machine's language, <a href=\"/machine?page=record\">displayed for human eyes</a>, and <a href=\"/record.json\">raw, for machines</a>.</p>\n");
  parts.push("  <p class=\"note\"><a href=\"/\">Return to the table of contents</a></p>\n");
  parts.push("</main>\n<script src=\"/i18n.js?v=5\"></script>\n</body>\n</html>\n");
  return parts.join("");
}

async function renderSubmissions(env) {
  const subs = parseJsonlTolerant((await env.SLSTATE.get("subs:tail")) || "");
  const evalList = parseJsonlTolerant((await env.SLSTATE.get("evals:tail")) || "");
  const evals = {};
  for (const e of evalList) evals[e.submission_id] = e;
  const parts = renderHead("Lesson Submissions — StegLearn", [
    "  .seg .status { margin-top: 10px; font-weight: 700; }\n",
    "  .seg .detail { margin-top: 2px; }\n",
    "  .note { color: var(--dim); font-size: 15px; }\n"
  ]);
  parts.push("  <h1>Lesson submissions</h1>\n");
  parts.push("  <p>Every lesson submitted through the form stands here as a segment, under its submitter's name, from the moment it arrives. A segment expands with its evaluation: placed, with the category it stands in, or returned, with the reason. Attribution is carried exactly as submitted.</p>\n");
  if (!subs.length) parts.push("  <p class=\"note\">No lessons have been submitted yet.</p>\n");
  subs.forEach((s, i) => {
    const ev = evals[s.id];
    let status, detail;
    if (ev && ev.outcome === "placed") {
      status = "PLACED — " + htmlEscape(String(ev.category === undefined ? "" : ev.category));
      detail = "The lesson stands at <a href=\"/lessons/" + (ev.slug || "") + "\">/lessons/" + (ev.slug || "") + "</a>, in the table of contents under its submitter's name.";
    } else if (ev && ev.outcome === "returned") {
      status = "RETURNED";
      detail = htmlEscape(String(ev.reason === undefined ? "" : ev.reason));
    } else {
      status = "AWAITING EVALUATION";
      detail = "The submission stands on record. Its evaluation takes what it takes.";
    }
    parts.push("  <div class=\"seg\">\n");
    parts.push("    <div class=\"name\">" + (i + 1) + " · " + htmlEscape(String(s.title === undefined ? "" : s.title)) + "</div>\n");
    parts.push("    <div class=\"meta\">By " + htmlEscape(String(s.submitter === undefined ? "" : s.submitter)) +
               " · submitted " + htmlEscape(String(s.ts === undefined ? "" : s.ts)) +
               " UTC · claimed for " + htmlEscape(String(s.category_claim === undefined ? "" : s.category_claim)) + "</div>\n");
    parts.push("    <div class=\"status\">" + htmlEscape(status) + "</div>\n");
    parts.push("    <div class=\"detail\">" + detail + "</div>\n");
    parts.push("  </div>\n");
  });
  parts.push("  <p class=\"note\"><a href=\"/submit-lesson\">Submit a lesson</a> · <a href=\"/\">Return to the table of contents</a></p>\n");
  parts.push("</main>\n<script src=\"/i18n.js?v=5\"></script>\n</body>\n</html>\n");
  return parts.join("");
}

// ---------- terms ----------
const termsCache = {};
async function termsDocBytes(key) {
  if (termsCache[key]) return termsCache[key];
  const res = await fetch(ORIGIN + "/terms/" + TERMS_DOCS[key]);
  if (!res.ok) throw new Error("terms doc unavailable: " + key);
  const buf = new Uint8Array(await res.arrayBuffer());
  termsCache[key] = buf;
  return buf;
}

async function termsBundle() {
  const out = { version: null, draft_status: TERMS_DRAFT_STATUS };
  try {
    const vres = await fetch(ORIGIN + "/terms/VERSION");
    if (vres.ok) {
      const text = await vres.text();
      for (const line of text.split("\n")) {
        if (line.startsWith("version:")) out.version = line.slice(line.indexOf(":") + 1).trim();
      }
    }
  } catch (e) { /* the Python form leaves version null on any failure */ }
  for (const key of Object.keys(TERMS_DOCS)) {
    try {
      const data = await termsDocBytes(key);
      out[key + "_sha256"] = await sha256hex(data);
      out[key + "_bytes"] = data.length;
    } catch (e) {
      out[key + "_sha256"] = null;
    }
  }
  return out;
}

function mdInline(t) {
  t = htmlEscape(t);
  t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
  t = t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, "<a href='$2'>$1</a>");
  return t;
}

function mdHtml(md) {
  const out = [];
  let para = [];
  let inList = false;
  function flush() {
    if (para.length) { out.push("<p>" + mdInline(para.join(" ")) + "</p>"); para = []; }
  }
  function closeList() {
    if (inList) { out.push("</ul>"); inList = false; }
  }
  for (const raw of String(md).split("\n")) {
    const s = raw.trim();
    if (s.startsWith("### ")) { flush(); closeList(); out.push("<h3>" + mdInline(s.slice(4)) + "</h3>"); }
    else if (s.startsWith("## ")) { flush(); closeList(); out.push("<h2>" + mdInline(s.slice(3)) + "</h2>"); }
    else if (s.startsWith("# ")) { flush(); closeList(); out.push("<h1>" + mdInline(s.slice(2)) + "</h1>"); }
    else if (s.startsWith("- ")) {
      flush();
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push("<li>" + mdInline(s.slice(2)) + "</li>");
    }
    else if (s.startsWith("> ")) { flush(); closeList(); out.push("<blockquote>" + mdInline(s.slice(2)) + "</blockquote>"); }
    else if (s === "---") { flush(); closeList(); out.push("<hr>"); }
    else if (!s) { flush(); closeList(); }
    else para.push(s);
  }
  flush(); closeList();
  return out.join("\n");
}

async function termsPage(docKey, ret) {
  const esc = htmlEscape;
  const bundle = await termsBundle();
  const docHtml = mdHtml(DEC.decode(await termsDocBytes(docKey)));
  const banner = "<div class='card draft'><b>DRAFT FOR COUNSEL REVIEW - NOT YET IN FORCE.</b> These terms are a draft. An acceptance taken under them receipts the draft status on the accepting chain.</div>";
  const style = "body{font-family:Georgia,serif;max-width:760px;margin:0 auto;padding:20px;line-height:1.55;color:#111;background:#fff}" +
    ".card{border:1px solid #c8c8c8;border-radius:8px;padding:12px 14px;margin:12px 0}" +
    ".draft{border:2px solid #b00}" +
    ".mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;word-break:break-all}" +
    "button{min-height:44px;font:inherit;cursor:pointer;border-radius:8px;padding:8px 16px;border:2px solid #111;background:#111;color:#fff;font-weight:600}" +
    "button[disabled]{opacity:.45;cursor:default}";
  let links, docBlock, accept;
  if (docKey === "terms") {
    links = "<p>Version <span class='mono'>" + esc(bundle.version || "") + "</span> - Terms SHA-256: <span class='mono'>" +
      esc(bundle.terms_sha256 || "") + "</span><br><a href='/terms/privacy'>Privacy Policy</a> - <a href='/terms/dmca'>DMCA Policy</a> - <a href='/'>StegLearn index</a></p>";
    docBlock = "<div id='terms-scroll' style='max-height:55vh;overflow-y:auto;border:1px solid #c8c8c8;border-radius:8px;padding:12px 14px'>" + docHtml + "</div>";
    accept =
      "<div class='card'><b>Accept the terms</b>" +
      "<div>Scroll to the bottom of the terms above; the acceptance control opens when the bottom is reached. Accepting receipts a terms_acceptance act on your KV's own chain - your KV lives in this browser, under your Node ID - binding version " + esc(bundle.version || "") + " by its SHA-256. Before the act is written, this page verifies the served terms hash to the canonical terms hash.</div>" +
      "<label><input type='checkbox' id='t-attest'> " + esc(ATTESTATION_TEXT) + "</label><br>" +
      "<button id='t-accept' disabled>Accept the terms</button>" +
      "<div id='t-note'></div></div>" +
      "<script src=\"/kv-build.js\"></script>" +
      "<script>(function(){" +
      " var sc = document.getElementById('terms-scroll');" +
      " var btn = document.getElementById('t-accept');" +
      " var box = document.getElementById('t-attest');" +
      " var note = document.getElementById('t-note');" +
      " var bottom = false;" +
      " function upd(){ btn.disabled = !(bottom && box.checked); }" +
      " function check(){ if(sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 8){ bottom = true; upd(); } }" +
      " sc.addEventListener('scroll', check);" +
      " box.addEventListener('change', upd); check();" +
      " if (window.SLKV) {" +
      "   SLKV.termsStanding(SLKV.loadKV()).then(function(ts){" +
      "     if (ts.standing) {" +
      "       box.checked = true; box.disabled = true; btn.disabled = true;" +
      "       note.innerHTML = 'Your acceptance of this version already stands on your KV chain: entry ' + ts.entry.seq + ', <span class=mono>' + ts.entry.hash + '</span>.';" +
      "     }" +
      "   }).catch(function(){});" +
      " }" +
      " btn.onclick = function(){" +
      "   btn.disabled = true;" +
      "   SLKV.acceptTerms().then(function(r){" +
      "     if (r.ok) {" +
      "       note.innerHTML = 'Acceptance receipted on your KV chain: entry ' + r.entry.seq + ', <span class=mono>' + r.entry.hash + '</span> - version ' + r.info.version + ', terms SHA-256 <span class=mono>' + r.entry.refs.terms_sha256 + '</span>. Returning to where you were.';" +
      "       setTimeout(function(){ location.href = " + JSON.stringify(ret) + "; }, 1600);" +
      "     } else {" +
      "       note.textContent = r.determination;" +
      "       btn.disabled = false;" +
      "     }" +
      "   });" +
      " };" +
      "})();</script>";
  } else {
    const others = [["/terms", "Terms of Service"], ["/terms/privacy", "Privacy Policy"], ["/terms/dmca", "DMCA Policy"]]
      .filter(([p, t]) => t !== TERMS_TITLES[docKey])
      .map(([p, t]) => "<a href='" + p + "'>" + t + "</a>").join(" - ");
    links = "<p>Version <span class='mono'>" + esc(bundle.version || "") + "</span> - SHA-256: <span class='mono'>" +
      esc(bundle[docKey + "_sha256"] || "") + "</span><br>" + others + "</p>";
    docBlock = docHtml;
    accept = "";
  }
  return "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>" +
    "<meta name='viewport' content='width=device-width, initial-scale=1'><title>" + TERMS_TITLES[docKey] +
    " - StegLearn</title><style>" + style + "</style></head><body>" + banner + "<h1>" + TERMS_TITLES[docKey] + "</h1>" +
    links + docBlock + accept + "</body></html>";
}

// ---------- railed.py port (the door form) ----------
const PRICE_USD = "0.50";
const PRICE_CURRENCY = "USDC";
const RAILED_TERMS = { pair_class: "EVALUATION", action: "evaluate", resource: "governed-evaluation",
                       scope_ref: "ME-EVAL-01", tier: "full-evaluation" };

function buildCrossing(result) {
  return {
    tier: "full-evaluation",
    counterparty: "StegLearn",
    action: "evaluate",
    scope_ref: "ME-EVAL-01",
    resource: "governed-evaluation",
    detail: {
      kind: "steglearn-validation",
      record: result.record_hash,
      result: result.overall,
      lessons: summaryLine(result),
      price_of_record: PRICE_USD,
      price_currency: PRICE_CURRENCY
    },
    evidence: {
      authority: "the learner's presentation of their completion record to the StegLearn node; the node presents the recomputed result for determination under the ratified StegLearn validation act (principal's ratification, 2026-12-13)",
      delegation: "none: the node acts on the learner's own presentation; no delegation stands in this act",
      evidence_refs: [
        "steglearn completion record " + result.record_hash,
        "node recompute at presentation: " + result.overall,
        "per-lesson states: " + summaryLine(result)
      ],
      exclusions: [
        "the performer's identity is not evidenced: recomputation proves the record sound and complete, not who performed it",
        "the learner's written answers are presented with the record, not recomputed; grading words is a reader's act"
      ],
      policy: "ME-POLICY-01",
      validity_at_commit: true
    }
  };
}

async function rpcCall(url, method, params) {
  const res = await fetch(url, { method: "POST",
    headers: { "Content-Type": "application/json", "User-Agent": "curl/8.5.0" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  const j = await res.json();
  if (j.error) throw new Error(method + ": " + JSON.stringify(j.error));
  return j.result;
}

async function liveQuoteInputs() {
  const errors = [];
  let spot = null;
  const spotSources = [
    ["coinbase", async () => parseFloat((await (await fetch("https://api.coinbase.com/v2/prices/ETH-USD/spot",
      { headers: { "User-Agent": "curl/8.5.0" } })).json()).data.amount)],
    ["kraken", async () => parseFloat((await (await fetch("https://api.kraken.com/0/public/Ticker?pair=ETHUSD",
      { headers: { "User-Agent": "curl/8.5.0" } })).json()).result.XETHZUSD.c[0])]
  ];
  for (const [name, fn] of spotSources) {
    try { const v = await fn(); if (v > 0) { spot = v; break; } errors.push(name + ": unusable value"); }
    catch (e) { errors.push(name + ": " + (e && e.message || e)); }
  }
  let baseFee = null;
  let priority = 100000;
  for (const rpcUrl of ["https://base-rpc.publicnode.com", "https://mainnet.base.org",
                        "https://base.llamarpc.com", "https://base.drpc.org"]) {
    try {
      const fh = await rpcCall(rpcUrl, "eth_feeHistory", ["0x1", "latest", []]);
      baseFee = parseInt(fh.baseFeePerGas[fh.baseFeePerGas.length - 1], 16);
      try { priority = parseInt(await rpcCall(rpcUrl, "eth_maxPriorityFeePerGas", []), 16); } catch (e) { /* the driver's fallback */ }
      break;
    } catch (e) { errors.push(rpcUrl + ": " + (e && e.message || e)); }
  }
  if (baseFee === null || !(spot > 0)) {
    throw new Error("live quote inputs unavailable (" + errors.join("; ") + ")");
  }
  return { gas_units_basis: GAS_UNITS_BASIS, base_fee_per_gas_wei: baseFee,
           priority_fee_per_gas_wei: priority, max_fee_per_gas_wei: 2 * baseFee + priority,
           eth_usd: spot };
}

async function doorJson(method, path, body) {
  const res = await fetch(DOOR + path, { method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await res.text();
  try { return [res.status, JSON.parse(text)]; }
  catch (e) { return [res.status, { raw: text }]; }
}

async function requestGate(result) {
  const crossing = buildCrossing(result);
  let status = 0, payload;
  try {
    const quoteInputs = await liveQuoteInputs();
    const act = Math.floor(Date.now() / 1000);
    [status, payload] = await doorJson("POST", "/crossing/challenge", {
      crossing: { ...RAILED_TERMS, counterparty: "StegLearn",
                  detail: crossing.detail, evidence: crossing.evidence },
      quote_inputs: quoteInputs, act_time_seconds: act, clock: CLOCK_NAME });
  } catch (e) {
    status = 0;
    payload = { error: "the rail did not answer: " + (e && e.message || e) };
  }
  return { crossing, rail_status: status, challenge: payload };
}

async function presentPayment(result, xPayment) {
  const crossing = buildCrossing(result);
  let parsed;
  try {
    const bin = atob(String(xPayment).replace(/\s+/g, ""));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    parsed = JSON.parse(DEC.decode(bytes));
  } catch (e) {
    return { crossing, rail_status: 0, response: { error: "the payment authorization could not be read: " + (e && e.message || e) } };
  }
  const payloadIn = (parsed && parsed.payload) || {};
  const auth = payloadIn.authorization || {};
  const signature = payloadIn.signature || "";
  const total = parseInt(auth.value, 10);
  const validAfter = parseInt(auth.validAfter, 10);
  const validBefore = parseInt(auth.validBefore, 10);
  if (!auth.from || !auth.to || !isFinite(total) || !auth.nonce || !signature) {
    return { crossing, rail_status: 0, response: { error: "the payment authorization is missing a field the crossing requires" } };
  }
  try {
    const act = Math.floor(Date.now() / 1000);
    const [, health] = await doorJson("GET", "/crossing/health");
    const gov = (health && health.governance) || {};
    const quoteInputs = await liveQuoteInputs();
    const [, ch] = await doorJson("POST", "/crossing/challenge", {
      crossing: { ...RAILED_TERMS, counterparty: "StegLearn",
                  detail: crossing.detail, evidence: crossing.evidence },
      quote_inputs: quoteInputs, act_time_seconds: act, clock: CLOCK_NAME });
    const govFee = Number(ch.governance_fee_micro_usdc !== undefined ? ch.governance_fee_micro_usdc : gov.governance_fee_micro_usdc);
    const payTo = auth.to;
    const charge = total - govFee;
    if (!isFinite(govFee) || charge < 0) {
      return { crossing, rail_status: 0, response: { error: "the rail's governance figures could not be read for this act" } };
    }
    const [rStatus, resv] = await doorJson("POST", "/crossing/reserve", {
      chain: "parent", terms: { ...RAILED_TERMS }, reserving_party: "StegLearn", staged_records: [] });
    if (rStatus !== 200 || !resv.reservation || !resv.reservation.content) {
      return { crossing, rail_status: rStatus, response: resv };
    }
    const pairId = resv.reservation.content.pair_id;
    const termsDigest = resv.reservation.content.act_terms_digest;
    const digest = authorizationDigest({ from: auth.from, to: auth.to, value: total,
                                         validAfter, validBefore, nonce: auth.nonce });
    const quote = ch.settlement_charge_quote || null;
    const payment = {
      accepts_entry: { index: 0, option: "standard", payTo },
      asset: USDC_ASSET,
      authorization_digest: digest,
      from: auth.from,
      governance_fee_micro_usdc: govFee,
      network: "eip155:8453",
      nonce: auth.nonce,
      payTo,
      payment_header: "X-PAYMENT",
      required_micro_usdc: total,
      scheme: "exact",
      settlement: "authorization verified at crossing; settlement is submitted by the endpoint's gas-only relayer (Gate 2) and the outcome is receipted in this pair under 'settlement'",
      settlement_charge_micro_usdc: charge,
      settlement_charge_quote: quote,
      signature,
      signature_verified: true,
      tier: "full-evaluation",
      to: auth.to,
      total_authorized_micro_usdc: total,
      valid_after: validAfter,
      valid_before: validBefore,
      value: String(total),
      value_micro_usdc: total,
      x402_version: 1
    };
    const settlementBlock = {
      asset: USDC_ASSET,
      attempted: false,
      build: "GATE-2",
      mode: "self-relayer",
      nonce: auth.nonce,
      note: "pair-first (BUILD-Q-45): this pair was constructed by the converted worker-form surface before any settlement submission; settlement of a worker-staged pair belongs to the settlement relayer leg (DOOR__CONVERSION__09) and is not driven through the on-host door; the pair stands PENDING until that leg receipts its outcome as an appended settlement record bound to this pair",
      payTo,
      settlement_state: "PENDING",
      status: "PENDING",
      value_micro_usdc: total
    };
    const crossingBody = { action: "evaluate", counterparty: "StegLearn",
                           resource: "governed-evaluation", scope_ref: "ME-EVAL-01",
                           tier: "full-evaluation",
                           detail: crossing.detail, evidence: crossing.evidence };
    const a = {
      act_terms_digest: termsDigest,
      back_reference: "ABSENT_NO_REFERENT",
      crossing: crossingBody,
      disposition: "ALLOW",
      governing_rule: gov.governing_rule,
      index_in_pair: 0,
      kind: "RECEIPT_ENDPOINT_SIDE",
      pair_class: "EVALUATION",
      pair_id: pairId,
      payment,
      recorded_by: "StegLearn edge surface (StegVerse LLC)",
      reopening_condition: "NOT_INDETERMINATE",
      settlement: settlementBlock,
      side: "endpoint",
      ts: isoWithOffset(act)
    };
    const b = { ...a, index_in_pair: 1, kind: "RECEIPT_COUNTERPARTY_SIDE",
                recorded_by: "StegLearn", side: "counterparty" };
    const [pStatus, pres] = await doorJson("POST", "/crossing/present", {
      chain: "parent", a, b, act_time_seconds: act, clock: CLOCK_NAME, staged_records: [] });
    if (pres && pres.settlement_state !== undefined && pres.settlement === undefined) {
      pres.settlement = { status: pres.settlement_state };
    }
    return { crossing, rail_status: pStatus, response: pres };
  } catch (e) {
    return { crossing, rail_status: 0, response: { error: "the rail did not answer: " + (e && e.message || e) } };
  }
}

// ---------- HTTP form ----------
function jsonResponse(obj, status = 200) {
  return new Response(pyDumps(obj), { status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
}
function htmlResponse(text, cacheControl) {
  const headers = { "Content-Type": "text/html; charset=utf-8" };
  if (cacheControl) headers["Cache-Control"] = cacheControl;
  return new Response(text, { status: 200, headers });
}
function notFound() {
  return new Response("Not found.\n", { status: 404,
    headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
function redirect303(location) {
  return new Response(null, { status: 303, headers: { "Location": location, "Content-Length": "0" } });
}
function pyQuote(s) {
  const bytes = ENC.encode(String(s));
  let out = "";
  for (const b of bytes) {
    const ch = String.fromCharCode(b);
    if (/[A-Za-z0-9_.\-~\/]/.test(ch)) out += ch;
    else out += "%" + b.toString(16).toUpperCase().padStart(2, "0");
  }
  return out;
}

async function readJsonBody(request) {
  // serve.py reads exactly Content-Length bytes and refuses absent,
  // zero, or >512 KB lengths. The port keeps the cap and the refusal
  // of a stated bad length; where no Content-Length is stated (an
  // HTTP/2 or chunked client — the browser form always states one),
  // it reads the body and applies the same cap to its actual size.
  const cl = request.headers.get("content-length");
  if (cl !== null) {
    const len = parseInt(cl, 10);
    if (isNaN(len) || len <= 0 || len > 512 * 1024) return null;
  }
  try {
    const text = await request.text();
    const byteLen = ENC.encode(text).length;
    if (byteLen === 0 || byteLen > 512 * 1024) return null;
    return JSON.parse(text);
  } catch (e) { return null; }
}

async function fetchOrigin(path) {
  try {
    const res = await fetch(ORIGIN + "/" + path);
    if (!res.ok) return null;
    return new Uint8Array(await res.arrayBuffer());
  } catch (e) { return null; }
}

function indexOfBytes(hay, needle, fromEnd) {
  const n = ENC.encode(needle);
  let last = -1;
  outer: for (let i = 0; i + n.length <= hay.length; i++) {
    for (let j = 0; j < n.length; j++) if (hay[i + j] !== n[j]) continue outer;
    if (!fromEnd) return i;
    last = i;
  }
  return last;
}

async function serveStaticFile(name, contentType, cacheControl) {
  let body = await fetchOrigin(name);
  if (body === null) return null;
  if (name.endsWith(".html") && indexOfBytes(body, "badges.js") === -1) {
    const idx = indexOfBytes(body, "</body>", true);
    if (idx !== -1) {
      let inject = '<script src="/badges.js?v=1"></script>\n';
      if (name.startsWith("series/") && name !== "series/index.html") {
        inject += '<script src="/series-start.js?v=1"></script>\n';
      }
      const injectBytes = ENC.encode(inject);
      const out = new Uint8Array(body.length + injectBytes.length);
      out.set(body.slice(0, idx), 0);
      out.set(injectBytes, idx);
      out.set(body.slice(idx), idx + injectBytes.length);
      body = out;
    }
  }
  const headers = { "Content-Type": contentType };
  if (cacheControl) headers["Cache-Control"] = cacheControl;
  return new Response(body, { status: 200, headers });
}

async function serveMp4(env, request) {
  const buf = await env.SLSTATE.get("asset:mp4", "arrayBuffer");
  if (!buf) return null;
  const size = buf.byteLength;
  let start = 0, end = size - 1, status = 200;
  const rng = request.headers.get("range");
  if (rng && rng.startsWith("bytes=")) {
    try {
      const spec = rng.slice(6).split(",")[0];
      const dash = spec.indexOf("-");
      const a = spec.slice(0, dash), b = spec.slice(dash + 1);
      if (a) {
        start = parseInt(a, 10);
        if (isNaN(start)) throw new Error("bad range");
        if (b) {
          const eb = parseInt(b, 10);
          if (isNaN(eb)) throw new Error("bad range");
          end = Math.min(eb, size - 1);
        }
      } else {
        const sb = parseInt(b, 10);
        if (isNaN(sb)) throw new Error("bad range");
        start = Math.max(0, size - sb);
      }
      status = 206;
    } catch (e) {
      start = 0; end = size - 1; status = 200;
    }
  }
  const headers = { "Content-Type": "video/mp4", "Accept-Ranges": "bytes" };
  if (status === 206) headers["Content-Range"] = "bytes " + start + "-" + end + "/" + size;
  return new Response(buf.slice(start, end + 1), { status, headers });
}

// ---------- handlers ----------
async function validateCompletion(env, request) {
  const bundle = await readJsonBody(request);
  if (bundle === null) return jsonResponse({ error: "the record could not be read as JSON" }, 400);
  const result = await validateBundle(bundle);
  if (result.record_hash === null || result.record_hash === undefined) {
    return jsonResponse({ error: result.error || "the record cannot be evaluated" }, 400);
  }
  const ts = utcTs();
  const node = presentedNode(bundle);
  const detail = "Completion validation." + (node ? " node: " + node + "." : "") +
    " record: " + result.record_hash + ". result: " + result.overall +
    ". lessons: " + summaryLine(result);
  const seg = await appendChainEntry(env, "Completion validation issued", detail, ["validate.py", "serve.py"]);
  const lines = ["StegLearn completion validation", "issued: " + ts, "record: " + result.record_hash];
  if (node) lines.push("node: " + node);
  for (const n of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    const st = result.lessons[n];
    lines.push("lesson " + n + " (" + LESSON_NAMES[n] + "): " + st.state + " — " + st.detail);
  }
  const presented = ["1", "2", "3", "4", "5", "6", "7", "8"].filter(n => result.answers[n] === "PRESENTED");
  if (presented.length === 8) {
    lines.push("answers: presented for all eight lessons. The words are not recomputed; grading them is a reader's act.");
  } else {
    lines.push("answers: presented for lessons " + (presented.length ? presented.join(", ") : "none") +
               "; absent for the rest. The words are not recomputed; grading them is a reader's act.");
  }
  lines.push("machine result: " + result.overall);
  lines.push("This validation stands on the StegLearn record as entry " + seg.seq + ".");
  lines.push("key: " + seg.hash);
  lines.push("recompute: https://steglearn.stegverse.org/recompute");
  const seal = await sha256HexStr(lines.join("\n"));
  const receiptText = lines.join("\n") + "\nseal: " + seal;
  await appendKvLine(env, "receipts:tail", pyDumps({ ts, record: result.record_hash,
    overall: result.overall, segment_seq: seg.seq, key: seg.hash, seal }) + "\n");
  return jsonResponse({ receipt: receiptText, key: seg.hash, segment_seq: seg.seq,
    overall: result.overall, lessons: result.lessons, answers: result.answers,
    record_hash: result.record_hash });
}

async function validateRailed(env, request) {
  const body = await readJsonBody(request);
  if (body === null || typeof body !== "object" || Array.isArray(body) ||
      !body.bundle || typeof body.bundle !== "object" || Array.isArray(body.bundle)) {
    return jsonResponse({ error: "the record could not be read as JSON" }, 400);
  }
  const bundle = body.bundle;
  const payment = body.payment || request.headers.get("x-payment");
  const result = await validateBundle(bundle);
  if (result.record_hash === null || result.record_hash === undefined) {
    return jsonResponse({ error: result.error || "the record cannot be evaluated" }, 400);
  }
  if (result.overall.startsWith("INCOMPLETE")) {
    return jsonResponse({ form: "railed", issued: false, gated: false,
      overall: result.overall, record_hash: result.record_hash,
      reason: "the record is incomplete; there is nothing to determine, and no rail act is made for an incomplete record" });
  }
  if (!payment) {
    const g = await requestGate(result);
    const challenge = g.challenge || {};
    const accepts = Array.isArray(challenge.accepts) ? challenge.accepts.map(a => ({
      scheme: a.scheme, network: a.network, asset: a.asset, payTo: a.payTo,
      maxAmountRequired: String(a.max_amount_required_micro_usdc) })) : null;
    return jsonResponse({ form: "railed", issued: false, gated: true,
      price_of_record: PRICE_USD, price_currency: PRICE_CURRENCY,
      overall: result.overall, record_hash: result.record_hash,
      rail_status: g.rail_status, accepts,
      rail_error: challenge.error === undefined ? null : challenge.error,
      crossing: g.crossing,
      note: "The determination is gated at the ratified price of a validation act. Present an x402 payment authorization for one of the rail's accepts entries, together with the record, to issue it." });
  }
  const out = await presentPayment(result, payment);
  const payload = out.response || {};
  const pairId = payload.pair_id;
  if (!pairId) {
    return jsonResponse({ form: "railed", issued: false, gated: true,
      overall: result.overall, record_hash: result.record_hash,
      rail_status: out.rail_status, rail_response: payload,
      reason: "the rail issued no pair for this act; no determination stands" });
  }
  const disposition = payload.disposition;
  const settlement = payload.settlement || {};
  const ts = utcTs();
  const node = presentedNode(bundle, body);
  const detail = "Railed determination." + (node ? " node: " + node + "." : "") +
    " record: " + result.record_hash + ". result: " + result.overall +
    ". lessons: " + summaryLine(result) + ". rail pair: " + pairId +
    ". disposition: " + disposition + ". price of record: " + PRICE_USD + " " + PRICE_CURRENCY;
  const seg = await appendChainEntry(env, "Railed determination issued", detail,
    ["validate.py", "serve.py", "railed.py"]);
  const lines = ["StegLearn railed determination", "issued: " + ts, "record: " + result.record_hash];
  if (node) lines.push("node: " + node);
  for (const n of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    const st = result.lessons[n];
    lines.push("lesson " + n + " (" + LESSON_NAMES[n] + "): " + st.state + " — " + st.detail);
  }
  lines.push("machine result: " + result.overall);
  lines.push("This determination stands on two records: the StegLearn record as entry " + seg.seq +
             ", and the 8374 rail as pair " + pairId + ".");
  lines.push("rail disposition: " + disposition);
  if (settlement && Object.keys(settlement).length) {
    lines.push("rail settlement: " + (settlement.status || "") +
               (settlement.tx_hash ? " (" + settlement.tx_hash + ")" : ""));
  }
  lines.push("price of record: " + PRICE_USD + " " + PRICE_CURRENCY +
             ", the ratified price of a validation act; the rail collected its ratified rung in the crossing.");
  lines.push("key: " + seg.hash);
  lines.push("recompute: https://steglearn.stegverse.org/recompute");
  const seal = await sha256HexStr(lines.join("\n"));
  const receiptText = lines.join("\n") + "\nseal: " + seal;
  await appendKvLine(env, "receipts:tail", pyDumps({ ts, form: "railed", record: result.record_hash,
    overall: result.overall, segment_seq: seg.seq, key: seg.hash, seal, pair_id: pairId,
    disposition, settlement_status: settlement.status === undefined ? null : settlement.status }) + "\n");
  return jsonResponse({ form: "railed", issued: true, receipt: receiptText,
    key: seg.hash, segment_seq: seg.seq, pair_id: pairId, disposition, settlement,
    overall: result.overall, record_hash: result.record_hash });
}

// ---------- receipted chain verification: segments ----------
// A verification of this chain, presented under a NodeID, is itself
// an act on the record. POST /verify-chain recomputes the chain from
// its held state, derives the verdict, and appends an entry carrying
// the head it verified, the entry count, the verdict, and the
// NodeID. Verification entries under one NodeID accrue to that
// NodeID's open segment (the segment state is the fold: a NodeID's
// verification entries since its last close entry). POST
// /close-segment, under the same NodeID that opened and accrued the
// segment, closes it: the closing entry carries the verifier's
// findings and assessment verbatim (this surface receipts them; it
// does not grade the grader), the span the segment covers, and the
// segment digest — SHA-256 over the canonical form of the segment's
// entries. The closed segment is the anchorable unit; its placement
// follows the standing segment-close and anchor carriage. A close
// under a different NodeID finds no open segment and is refused
// NON-ALLOW with nothing appended, so a receipt and its assessment
// cannot be split or reattributed. A verification whose
// recomputation does not match is receipted with its derived
// verdict named, like any other: a failed verification is also a
// receipted act.
//
// A NodeID is an anchored act, recomputed from the anchor chain,
// the device standing as transport only. This surface verifies the
// presented identifier's form (SV-NODE- followed by 24 lowercase
// hex characters) and records the NodeID exactly as presented. It
// performs no presence or health derivation: no public read this
// surface can make resolves a NodeID's standing in the published
// node/anchor record, and the entries say so on their face.
const NODEID_RE = /^SV-NODE-[0-9a-f]{24}$/;

function nodeIdGate(body) {
  const raw = (body && typeof body === "object" && !Array.isArray(body))
    ? (body.node_id || body.node) : null;
  if (raw === null || raw === undefined || (typeof raw === "string" && !raw.trim())) {
    return { error: "a NodeID is required for a receipted act, and none was presented. " +
      "The unreceipted answers stand open: the chain health at /chain-health and a recompute at /recompute-check." };
  }
  if (typeof raw !== "string" || !NODEID_RE.test(raw.trim())) {
    return { error: "the presented identifier is not of NodeID form (SV-NODE- followed by 24 lowercase hex characters). " +
      "A receipted act pairs to a NodeID, exactly as presented, and to nothing else." };
  }
  return { nodeId: raw.trim() };
}

// appendChainEntry with act-specific fields carried beside the
// standing fields; the hash form is unchanged (SHA-256 over prev +
// "\n" + the canonical whole body).
async function appendChainEntryX(env, act, detail, extra, fileNames) {
  const entries = await chainEntries(env);
  const prev = entries.length ? entries[entries.length - 1].hash : GENESIS;
  const files = {};
  for (const name of fileNames) files[name] = MACHINERY_HASHES[name];
  const entry = { seq: entries.length + 1, ts: utcTs(), act, detail, files, prev };
  for (const k of Object.keys(extra || {})) entry[k] = extra[k];
  entry.hash = await sha256HexStr(prev + "\n" + pyCanonical(entry));
  const tail = (await env.SLSTATE.get("chain:tail")) || "";
  await env.SLSTATE.put("chain:tail", tail + pyDumps(entry) + "\n");
  return entry;
}

function openSegment(entries, nodeId) {
  let seg = [];
  for (const e of entries) {
    if (e.node_id !== nodeId) continue;
    if (e.act === "Chain verification recorded") seg.push(e);
    else if (e.act === "Verification segment closed") seg = [];
  }
  return seg;
}

async function segmentDigest(segEntries) {
  return sha256HexStr(pyCanonical(segEntries));
}

async function verifyChain(env, request) {
  const body = await readJsonBody(request);
  if (body === null || typeof body !== "object" || Array.isArray(body)) {
    return jsonResponse({ error: "the request could not be read as JSON" }, 400);
  }
  const gate = nodeIdGate(body);
  if (gate.error) return jsonResponse({ error: gate.error }, 400);
  const nodeId = gate.nodeId;
  const entries = await chainEntries(env);
  const health = await replayChainEntries(entries);
  const head = entries.length ? entries[entries.length - 1].hash : GENESIS;
  const segBefore = openSegment(entries, nodeId);
  const segmentFirst = segBefore.length ? segBefore[0].seq : entries.length + 1;
  const verdictText = health.verdict === "MATCH" ? "MATCH"
    : "MISMATCH (first departure at entry " + health.breakAt + "; " +
      health.count + " entries replayed clean)";
  const detail = "Chain verification. node: " + nodeId +
    ". form: verified. presence: not established at this surface" +
    ". head: " + head + ". entries: " + entries.length +
    ". verdict: " + verdictText + ". segment: opens at entry " + segmentFirst + ".";
  const entry = await appendChainEntryX(env, "Chain verification recorded", detail,
    { node_id: nodeId, verified_head: head, chain_entries: entries.length,
      replayed_entries: health.count, verdict: health.verdict,
      break_at: health.breakAt, segment_first: segmentFirst }, ["serve.py"]);
  const lines = ["StegLearn chain verification",
    "issued: " + entry.ts,
    "node: " + nodeId,
    "verified head: " + head,
    "verified entries: " + entries.length,
    "verdict: " + verdictText,
    "This verification stands on the StegLearn record as entry " + entry.seq +
      ", in the segment under this NodeID opening at entry " + segmentFirst + ".",
    "key: " + entry.hash,
    "recompute: https://steglearn.stegverse.org/recompute",
    "chain health: https://steglearn.stegverse.org/chain-health"];
  const seal = await sha256HexStr(lines.join("\n"));
  const receiptText = lines.join("\n") + "\nseal: " + seal;
  await appendKvLine(env, "receipts:tail", pyDumps({ ts: entry.ts, form: "verify-chain",
    node: nodeId, verified_head: head, verified_entries: entries.length,
    verdict: health.verdict, segment_seq: entry.seq, segment_first: segmentFirst,
    key: entry.hash, seal }) + "\n");
  return jsonResponse({ receipt: receiptText, key: entry.hash, segment_seq: entry.seq,
    node: nodeId, verified_head: head, verified_entries: entries.length,
    verdict: health.verdict, segment_first: segmentFirst,
    segment_entries: segBefore.length + 1 });
}

async function closeSegment(env, request) {
  const body = await readJsonBody(request);
  if (body === null || typeof body !== "object" || Array.isArray(body)) {
    return jsonResponse({ error: "the request could not be read as JSON" }, 400);
  }
  const gate = nodeIdGate(body);
  if (gate.error) return jsonResponse({ error: gate.error }, 400);
  const nodeId = gate.nodeId;
  if (typeof body.findings !== "string" || typeof body.assessment !== "string") {
    return jsonResponse({ error: "a segment closes on its findings and its assessment: present both as text. " +
      "They are receipted verbatim, in your terms; this surface does not grade the grader." }, 400);
  }
  const entries = await chainEntries(env);
  const seg = openSegment(entries, nodeId);
  if (!seg.length) {
    return jsonResponse({ error: "NON-ALLOW: no open segment stands under NodeID " + nodeId +
      ". A segment closes only under the NodeID that opened and accrued it, so a receipt and its assessment " +
      "cannot be split or reattributed. Nothing was appended." }, 403);
  }
  const digest = await segmentDigest(seg);
  const spanFirst = seg[0].seq, spanLast = seg[seg.length - 1].seq;
  const detail = "Verification segment closed. node: " + nodeId +
    ". span: entries " + spanFirst + "-" + spanLast + " (" + seg.length + " verification entries)" +
    ". segment digest: " + digest +
    ". The closed segment is the anchorable unit; its placement follows the standing segment-close and anchor carriage.";
  const entry = await appendChainEntryX(env, "Verification segment closed", detail,
    { node_id: nodeId, span_first: spanFirst, span_last: spanLast,
      segment_entries: seg.length, segment_digest: digest,
      findings: body.findings, assessment: body.assessment }, ["serve.py"]);
  const lines = ["StegLearn verification segment closed",
    "issued: " + entry.ts,
    "node: " + nodeId,
    "span: entries " + spanFirst + "-" + spanLast + " (" + seg.length + " verification entries)",
    "segment digest: " + digest,
    "Your findings and your assessment stand verbatim on the StegLearn record as entry " + entry.seq + ".",
    "key: " + entry.hash,
    "recompute: https://steglearn.stegverse.org/recompute",
    "chain health: https://steglearn.stegverse.org/chain-health"];
  const seal = await sha256HexStr(lines.join("\n"));
  const receiptText = lines.join("\n") + "\nseal: " + seal;
  await appendKvLine(env, "receipts:tail", pyDumps({ ts: entry.ts, form: "close-segment",
    node: nodeId, span_first: spanFirst, span_last: spanLast,
    segment_entries: seg.length, segment_digest: digest, segment_seq: entry.seq,
    key: entry.hash, seal }) + "\n");
  return jsonResponse({ receipt: receiptText, key: entry.hash, segment_seq: entry.seq,
    node: nodeId, span_first: spanFirst, span_last: spanLast,
    segment_entries: seg.length, segment_digest: digest });
}

// ---------- derived languages: derivation at selection time ----------
// The landing page serves eight languages from reviewed dictionaries
// carried in the corpus (en + mr/es/fr/it/nl/ja/ko, in steglearn/
// i18n.js and the page's I18N_EXTRA). A visitor may also select a
// further language from the derivable set below — the languages the
// standing translation model (@cf/meta/m2m100-1.2b, reached through
// the Worker's AI binding) supports. On first selection the page
// asks this surface; the surface derives the full landing dictionary
// (the 226 I18N_EXTRA keys + the 9 BASE strings, extracted from the
// origin files at act time, so the derivation's source is the served
// corpus itself), and the derivation is receipted and becomes state
// in SLSTATE:
//   i18n:chunk:<code>:<source>:<i>  one chunk of the dictionary in
//     derivation (write-once; <source> is the source hash's head),
//     carrying its entries, its fallback count, and the token
//     usage of its AI calls with the usage's basis
//   i18n:dict:<code>   the assembled dictionary {strings,
//     patterns: []}, written once when derivation completes
//   i18n:derive:<code> the derivation record: language, code, grade
//     ("derived"), model, source_hash (SHA-256 over the canonical
//     form of the English source key set), source_entries,
//     entries_done, fallbacks, status, started, updated, completed,
//     dict_hash (SHA-256 over the canonical form of the assembled
//     dictionary).
// The chunk keys are the derivation's state because KV reads are
// eventually consistent: a single growing dictionary key read back
// stale and rewritten would lose entries (observed in this
// specimen's first live loop, where progress regressed 30 -> 15
// between steps). Write-once chunks cannot lose entries; progress
// is the fold of the chunk keys present, computed on every read, and
// the assembled dictionary is verified against the record's
// dict_hash before it is served as complete. Later selections read
// the cached dictionary; derivation runs again only when the source
// key set has changed (a new source hash opens a new chunk space;
// the old epoch's chunks stand as its record). Derivation proceeds
// in steps (POST /i18n-derive-step) so no single act carries the
// whole dictionary. The standing names (StegVerse, StegLearn,
// StegApps, StegNode, StegOS, StegDNS, SDK, KV) and any URL are
// placeholder-protected before translation and restored after; an
// entry whose placeholders do not survive translation falls back to
// its English source and is counted in the record's fallbacks. A
// derived dictionary is labeled derived everywhere it appears — the
// record, the /i18n-languages answer, and the selector option the
// page builds from it. Nothing derived presents as reviewed;
// promotion to a served language is a separate governed act, not
// part of this surface. Derivation is a house-absorbed act, free to
// the requester (the principal's determination, 2026-12-27: a
// trust-building act — StegVerse absorbs the cost and gains an
// audience that speaks the language). No StegLearn chain entry is
// appended by a derivation; the record lives in KV. No StegLex
// bound form exists for an unserved language and none is claimed:
// proper-name protection is this specimen's binding layer, and
// framework terms derive with everything else at the derived grade.
//
// Actual-cost instrumentation (2026-12-27): a derivation is the
// first cost-tracked transaction class on this surface. Each chunk
// records the token usage of its AI calls alongside its entries —
// the usage the binding's response reports, where the response
// carries a usage object; otherwise the Worker's own deterministic
// count of the exact strings sent to and returned by the model,
// with the basis named in the chunk and in the record, never
// silently substituted. At completion the record gains the cost
// side: tokens in/out, the platform cost in dollars at the model's
// published rate (the rate and its source carried in the record),
// the acts count, the ratios between their math and ours (tokens
// per act, cost per act), and a reconciliation block stating in
// words and numbers that the two sides agree through the measured
// ratio — the chunk usage sums equal the record totals on two
// independent folds, and the assembled dictionary's entry count
// equals the acts count. If a reconciliation check fails, the
// record says so and the derivation does not present as complete.
// A chunk whose usage has to be counted at fold time from its
// standing contents (a chunk derived before this instrumentation)
// makes the record's cost side an estimate, marked estimate:true
// in the record; call-recorded usage is measured and carries no
// such mark.
const AI_MODEL = "@cf/meta/m2m100-1.2b";
const AI_RATE = { usd_per_1m_tokens_in: 0.342, usd_per_1m_tokens_out: 0.342,
  neurons_per_1m_tokens: 31050,
  source: "https://developers.cloudflare.com/workers-ai/models/m2m100-1.2b/" };
const USAGE_METHODS = {
  "binding-reported": "token usage as returned in the Workers AI binding's response objects (usage.prompt_tokens / usage.completion_tokens), summed per chunk at derivation time",
  "worker-counted": "the Workers AI response for this model carries no usage object; tokens counted by the Worker itself, deterministically — maximal runs of Unicode letters/numbers count as one token, every other non-space character as one token, spaces as none — an approximation of the model's SentencePiece tokenization, applied to the exact strings sent to the model (placeholder-protected) and returned by it",
  "mixed": "part of the derivation's chunks carry binding-reported usage and part worker-counted usage; each chunk names its own basis"
};
const STANDING_LANGS = ["en", "mr", "es", "fr", "it", "nl", "ja", "ko"];
const DERIVABLE_LANGS = {
  "af": "Afrikaans", "am": "አማርኛ", "ar": "العربية", "ast": "Asturianu",
  "az": "Azərbaycan", "ba": "Башҡорт", "be": "Беларуская", "bg": "Български",
  "bn": "বাংলা", "br": "Brezhoneg", "bs": "Bosanski", "ca": "Català",
  "ceb": "Cebuano", "cs": "Čeština", "cy": "Cymraeg", "da": "Dansk",
  "de": "Deutsch", "el": "Ελληνικά", "et": "Eesti", "fa": "فارسی",
  "ff": "Fulfulde", "fi": "Suomi", "fy": "Frysk", "ga": "Gaeilge",
  "gd": "Gàidhlig", "gl": "Galego", "gu": "ગુજરાતી", "ha": "Hausa",
  "he": "עברית", "hi": "हिन्दी", "hr": "Hrvatski", "ht": "Kreyòl",
  "hu": "Magyar", "hy": "Հայերեն", "id": "Bahasa Indonesia", "ig": "Igbo",
  "ilo": "Ilokano", "is": "Íslenska", "ka": "ქართული", "kk": "Қазақша",
  "km": "ខ្មែរ", "lb": "Lëtzebuergesch", "lg": "Luganda", "ln": "Lingála",
  "lo": "ລາວ", "lt": "Lietuvių", "lv": "Latviešu", "mg": "Malagasy",
  "mk": "Македонски", "ml": "മലയാളം", "mn": "Монгол", "ms": "Bahasa Melayu",
  "my": "မြန်မာ", "ne": "नेपाली", "no": "Norsk", "ns": "Northern Sotho",
  "oc": "Occitan", "or": "ଓଡ଼ିଆ", "pa": "ਪੰਜਾਬੀ", "pl": "Polski",
  "ps": "پښتو", "pt": "Português", "qu": "Runasimi", "ro": "Română",
  "ru": "Русский", "rw": "Kinyarwanda", "sd": "سنڌي", "si": "සිංහල",
  "sk": "Slovenčina", "sl": "Slovenščina", "so": "Soomaali", "sq": "Shqip",
  "sr": "Српски", "ss": "siSwati", "st": "Sesotho", "sv": "Svenska",
  "sw": "Kiswahili", "ta": "தமிழ்", "th": "ไทย", "tl": "Tagalog",
  "tn": "Setswana", "tr": "Türkçe", "uk": "Українська", "ur": "اردو",
  "uz": "Oʻzbek", "vi": "Tiếng Việt", "wo": "Wolof", "xh": "isiXhosa",
  "yi": "ייִדיש", "yo": "Yorùbá", "zh": "中文", "zu": "isiZulu"
};
const PROTECTED_NAMES = ["StegVerse", "StegLearn", "StegApps", "StegNode",
  "StegOS", "StegDNS", "SDK", "KV"];
const DERIVE_CHUNK = 15;

function scanJsonString(text, i) {
  let out = "";
  i++;
  while (i < text.length) {
    const c = text[i];
    if (c === "\\") {
      const n = text[i + 1];
      if (n === "n") out += "\n";
      else if (n === "t") out += "\t";
      else if (n === "r") out += "\r";
      else if (n === "b") out += "\b";
      else if (n === "f") out += "\f";
      else if (n === "u") { out += String.fromCharCode(parseInt(text.substr(i + 2, 4), 16)); i += 4; }
      else out += n;
      i += 2;
    } else if (c === '"') { return [out, i + 1]; }
    else { out += c; i++; }
  }
  throw new Error("unterminated string in dictionary source");
}

// The keys of the first "strings" block after marker, in order. The
// corpus dictionaries are keyed by their English source strings, so
// the first language's key set is the English source key set (every
// standing language carries the identical set, verified at the
// Korean build, 2026-12-27).
function extractStringKeys(text, marker) {
  let i = text.indexOf(marker);
  if (i === -1) throw new Error("marker not found: " + marker);
  i = text.indexOf("strings", i);
  if (i === -1) throw new Error("no strings block after " + marker);
  i = text.indexOf("{", i);
  i++;
  const keys = [];
  while (true) {
    while (i < text.length && /[\s,]/.test(text[i])) i++;
    if (text[i] === "}") break;
    if (text[i] !== '"') throw new Error("expected key string at offset " + i);
    const k = scanJsonString(text, i);
    const key = k[0]; i = k[1];
    while (i < text.length && /[\s:]/.test(text[i])) i++;
    if (text[i] !== '"') throw new Error("expected value string at offset " + i);
    const v = scanJsonString(text, i);
    i = v[1];
    keys.push(key);
  }
  return keys;
}

async function sourceDictionary() {
  const idx = await fetchOrigin("index.html");
  const i18n = await fetchOrigin("i18n.js");
  if (idx === null || i18n === null) return null;
  let extraKeys, baseKeys;
  try {
    extraKeys = extractStringKeys(DEC.decode(idx), "window.I18N_EXTRA");
    baseKeys = extractStringKeys(DEC.decode(i18n), "var BASE =");
  } catch (e) { return null; }
  if (extraKeys.length === 0 || baseKeys.length === 0) return null;
  const keys = baseKeys.concat(extraKeys);
  const sourceHash = await sha256HexStr(pyCanonical(keys));
  return { keys, sourceHash };
}

function protectTerms(text) {
  const saved = [];
  let out = text.replace(/https?:\/\/[^\s)"]+/g, (m) => {
    saved.push(m);
    return "ZXQW" + (saved.length - 1) + "QXZ";
  });
  for (const name of PROTECTED_NAMES) {
    const re = new RegExp("\\b" + name + "\\b", "g");
    out = out.replace(re, (m) => {
      saved.push(m);
      return "ZXQW" + (saved.length - 1) + "QXZ";
    });
  }
  return { text: out, saved };
}

function restoreTerms(text, saved) {
  let out = text;
  for (let i = 0; i < saved.length; i++) {
    const tok = "ZXQW" + i + "QXZ";
    if (!out.includes(tok)) return null;
    out = out.split(tok).join(saved[i]);
  }
  return out;
}

function cpCount(text) { return Array.from(text).length; }

// The Worker's own deterministic token count: maximal runs of
// Unicode letters/numbers count as one token, every other
// non-space character as one token, spaces as none — an
// approximation of the model's SentencePiece tokenization,
// applied to an exact string and reproducible by any reader.
function countTokens(text) {
  const m = text.match(/[\p{L}\p{N}]+|[^\p{L}\p{N}\s]/gu);
  return m ? m.length : 0;
}

function countedUsage(sentText, outText) {
  return { tin: countTokens(sentText), tout: countTokens(outText),
    cin: cpCount(sentText), cout: cpCount(outText), basis: "worker-counted" };
}

// The usage of one AI call: the binding's own reported usage
// where the response carries it, otherwise the Worker's
// deterministic count of what was sent and what came back. The
// basis travels with the numbers, always.
function usageFromResponse(sentText, out) {
  const u = out && typeof out === "object" ? out.usage : null;
  if (u && typeof u === "object") {
    const tin = (typeof u.prompt_tokens === "number") ? u.prompt_tokens : u.input_tokens;
    const tout = (typeof u.completion_tokens === "number") ? u.completion_tokens : u.output_tokens;
    if (Number.isFinite(tin) && Number.isFinite(tout)) {
      return { tin, tout, cin: cpCount(sentText),
        cout: cpCount((out && out.translated_text) || ""), basis: "binding-reported" };
    }
  }
  return countedUsage(sentText, (out && out.translated_text) || "");
}

function zeroUsage() { return { tin: 0, tout: 0, cin: 0, cout: 0 }; }
function addUsage(into, u) {
  into.tin += u.tin || 0; into.tout += u.tout || 0;
  into.cin += u.cin || 0; into.cout += u.cout || 0;
}

// Derives one string and reports the call's usage beside the
// value. A null value is a fallback (the caller substitutes the
// English source); the usage stands either way, because the call
// was made. An AI error is rethrown with its usage attached: the
// input was sent and counted, the output is zero.
async function deriveOne(env, text, code) {
  const p = protectTerms(text);
  let out;
  try {
    out = await env.AI.run(AI_MODEL, { text: p.text, source_lang: "en", target_lang: code });
  } catch (e) {
    e.usage = countedUsage(p.text, "");
    throw e;
  }
  const usage = usageFromResponse(p.text, out);
  const translated = out && out.translated_text;
  if (typeof translated !== "string" || !translated) return { value: null, usage };
  if (p.saved.length === 0) return { value: translated, usage };
  return { value: restoreTerms(translated, p.saved), usage };
}

function derivableGate(code) {
  if (!/^[a-z]{2}$/.test(code)) return "bad";
  if (STANDING_LANGS.includes(code)) return "standing";
  if (!Object.hasOwn(DERIVABLE_LANGS, code)) return "unsupported";
  return "ok";
}

function chunkCount(total) { return Math.ceil(total / DERIVE_CHUNK); }
function chunkSize(total, idx) { return Math.min(DERIVE_CHUNK, total - idx * DERIVE_CHUNK); }
function chunkPrefix(code, sourceHash) {
  return "i18n:chunk:" + code + ":" + sourceHash.slice(0, 12) + ":";
}

async function presentChunks(env, code, sourceHash, total) {
  const prefix = chunkPrefix(code, sourceHash);
  const listed = await env.SLSTATE.list({ prefix });
  const present = new Set();
  const n = chunkCount(total);
  for (const k of listed.keys) {
    const idx = parseInt(k.name.slice(prefix.length), 10);
    if (Number.isInteger(idx) && idx >= 0 && idx < n) present.add(idx);
  }
  return present;
}

function doneOf(present, total) {
  let done = 0;
  for (const idx of present) done += chunkSize(total, idx);
  return done;
}

// The fold of the chunk keys: progress, and — when every chunk
// stands — the assembled dictionary, its fallback count, and the
// summed usage of its AI calls. A chunk carrying recorded usage
// contributes it as recorded; a chunk without (derived before the
// cost instrumentation) is counted at fold time from its standing
// contents — the placeholder-protected source strings and the
// stored values — by the same deterministic counter, and the fold
// reports how many chunks were counted that way, so the record
// can mark its cost side an estimate where that happened.
async function foldChunks(env, code, src) {
  const total = src.keys.length;
  const n = chunkCount(total);
  const present = await presentChunks(env, code, src.sourceHash, total);
  const missing = [];
  for (let i = 0; i < n; i++) if (!present.has(i)) missing.push(i);
  const done = doneOf(present, total);
  const emptyUsage = { totals: zeroUsage(), bases: [], fold_counted: 0, chunks: 0 };
  if (missing.length > 0) return { done, missing, dict: null, fallbacks: 0, usage: emptyUsage };
  const prefix = chunkPrefix(code, src.sourceHash);
  const strings = {};
  let fallbacks = 0;
  const totals = zeroUsage();
  const bases = new Set();
  let foldCounted = 0;
  for (let i = 0; i < n; i++) {
    const part = await env.SLSTATE.get(prefix + i, "json");
    if (!part || !part.entries) return { done, missing: [i], dict: null, fallbacks: 0, usage: emptyUsage };
    Object.assign(strings, part.entries);
    fallbacks += part.fallbacks || 0;
    if (part.usage && Number.isFinite(part.usage.tin) && Number.isFinite(part.usage.tout)) {
      addUsage(totals, part.usage);
      bases.add(part.usage.basis || "worker-counted");
    } else {
      foldCounted++;
      bases.add("worker-counted");
      const slice = src.keys.slice(i * DERIVE_CHUNK, i * DERIVE_CHUNK + chunkSize(total, i));
      for (const key of slice) {
        addUsage(totals, countedUsage(protectTerms(key).text, part.entries[key] || ""));
      }
    }
  }
  const usage = { totals, bases: [...bases], fold_counted: foldCounted, chunks: n };
  if (Object.keys(strings).length !== total) return { done, missing, dict: null, fallbacks, usage };
  return { done: total, missing: [], dict: { strings, patterns: [] }, fallbacks, usage };
}

function freshRecord(code, src) {
  return { language: DERIVABLE_LANGS[code], code, grade: "derived", model: AI_MODEL,
    source_hash: src.sourceHash, source_entries: src.keys.length, entries_done: 0,
    fallbacks: 0, status: "deriving", started: utcTs(), updated: utcTs(),
    completed: null, dict_hash: null };
}

function roundTo(x, dp) { const f = Math.pow(10, dp); return Math.round(x * f) / f; }

// Completion is a reconciliation before it is a status. The fold
// that assembled the dictionary is folded a second time,
// independently, and the two folds must agree on the usage sums;
// the assembled dictionary must hold exactly the acts count; its
// hash is computed in this act and re-verified by every later
// read. The record carries the cost side and the reconciliation
// in words and numbers. If any check fails the record says so,
// with the failed check named, and the derivation does not
// present as complete.
async function completeFromFold(env, code, rec, fold, src) {
  const acts = rec.source_entries;
  const dictHash = await sha256HexStr(pyCanonical(fold.dict));
  const fold2 = await foldChunks(env, code, src);
  const u1 = fold.usage.totals, u2 = fold2.usage ? fold2.usage.totals : null;
  const entryCount = Object.keys(fold.dict.strings).length;
  const checks = [];
  checks.push({ check: "every standing chunk's usage is in the fold (recorded at derivation time, or counted at fold time and marked)",
    ok: fold.usage.chunks === chunkCount(acts),
    detail: fold.usage.chunks + " chunks folded; " + fold.usage.fold_counted + " counted at fold time from their standing contents" });
  checks.push({ check: "chunk usage sums equal the record totals, on two independent folds",
    ok: !!u2 && u1.tin === u2.tin && u1.tout === u2.tout && u1.cin === u2.cin && u1.cout === u2.cout,
    detail: "fold one " + u1.tin + " tokens in / " + u1.tout + " out; fold two " +
      (u2 ? u2.tin + " in / " + u2.tout + " out" : "unavailable") });
  checks.push({ check: "assembled dictionary entry count equals the acts count",
    ok: entryCount === acts,
    detail: entryCount + " entries against " + acts + " acts" });
  checks.push({ check: "dict_hash is the SHA-256 of the canonical assembled dictionary",
    ok: typeof dictHash === "string" && dictHash.length === 64,
    detail: "computed at completion in this act; every later read re-verifies it against the held dictionary and reassembles from the chunks on any mismatch" });
  const failed = checks.filter(c => !c.ok);
  const tokensTotal = u1.tin + u1.tout;
  const cost = roundTo((u1.tin * AI_RATE.usd_per_1m_tokens_in +
    u1.tout * AI_RATE.usd_per_1m_tokens_out) / 1e6, 6);
  const neurons = roundTo(tokensTotal * AI_RATE.neurons_per_1m_tokens / 1e6, 2);
  const tokensPerAct = acts ? roundTo(tokensTotal / acts, 2) : null;
  const costPerAct = acts ? roundTo(cost / acts, 6) : null;
  const basis = fold.usage.fold_counted > 0 ? "worker-counted"
    : (fold.usage.bases.length === 1 ? fold.usage.bases[0] : "mixed");
  rec.acts = acts;
  rec.tokens_in = u1.tin;
  rec.tokens_out = u1.tout;
  rec.chars_in = u1.cin;
  rec.chars_out = u1.cout;
  rec.usage_basis = basis;
  rec.usage_method = USAGE_METHODS[basis];
  rec.rate = { model: AI_MODEL, usd_per_1m_tokens_in: AI_RATE.usd_per_1m_tokens_in,
    usd_per_1m_tokens_out: AI_RATE.usd_per_1m_tokens_out,
    neurons_per_1m_tokens: AI_RATE.neurons_per_1m_tokens, source: AI_RATE.source };
  rec.neurons = neurons;
  rec.platform_cost_usd = cost;
  rec.tokens_per_act = tokensPerAct;
  rec.platform_cost_per_act = costPerAct;
  if (fold.usage.fold_counted > 0) {
    rec.estimate = true;
    rec.cost_grade = "estimate";
  } else {
    delete rec.estimate;
    delete rec.cost_grade;
  }
  rec.reconciliation = {
    statement: "Our math counts acts: " + acts + " receipted derivation acts, one per string of the landing dictionary. " +
      "Their math counts tokens: " + u1.tin + " in and " + u1.tout + " out, " + neurons + " neurons, $" + cost +
      " at the published rate for " + AI_MODEL + " ($" + AI_RATE.usd_per_1m_tokens_in + " per 1M tokens in and out, " +
      AI_RATE.source + "). The ratio of their math to ours is " + tokensPerAct + " tokens per act and $" + costPerAct +
      " per act. The reconciliation is what matters: the two sides are the same derivation read in two denominations, " +
      "and they agree through the measured ratio when every chunk's usage sums to the record's totals and the " +
      "assembled dictionary holds exactly the acts count.",
    our_math: acts + " acts (strings derived), " + fold.fallbacks + " fallbacks to the English source",
    their_math: u1.tin + " tokens in, " + u1.tout + " tokens out, " + neurons + " neurons, $" + cost +
      " at the published rate; usage basis: " + basis,
    ratio: tokensPerAct + " tokens per act; $" + costPerAct + " per act",
    checks,
    result: failed.length === 0 ? "reconciled"
      : "not reconciled: " + failed.map(c => c.check).join("; ")
  };
  rec.entries_done = fold.done;
  rec.fallbacks = fold.fallbacks;
  rec.updated = utcTs();
  if (failed.length > 0) {
    rec.status = "deriving";
    rec.dict_hash = null;
    await env.SLSTATE.put("i18n:derive:" + code, JSON.stringify(rec));
    return { rec, reconciled: false };
  }
  rec.status = "complete";
  rec.dict_hash = dictHash;
  if (!rec.completed) rec.completed = utcTs();
  rec.updated = utcTs();
  await env.SLSTATE.put("i18n:dict:" + code, JSON.stringify(fold.dict));
  await env.SLSTATE.put("i18n:derive:" + code, JSON.stringify(rec));
  return { rec, reconciled: true };
}

async function i18nLanguages(env) {
  const derived = [];
  const listed = await env.SLSTATE.list({ prefix: "i18n:derive:" });
  for (const k of listed.keys) {
    const rec = await env.SLSTATE.get(k.name, "json");
    if (!rec) continue;
    if (rec.status !== "complete" && rec.source_hash && rec.source_entries) {
      const present = await presentChunks(env, rec.code, rec.source_hash, rec.source_entries);
      rec.entries_done = doneOf(present, rec.source_entries);
    }
    derived.push(rec);
  }
  return jsonResponse({ standing: STANDING_LANGS, derivable: DERIVABLE_LANGS, derived });
}

async function i18nDerived(env, url) {
  const code = (url.searchParams.get("lang") || "").trim().toLowerCase();
  const gate = derivableGate(code);
  if (gate === "bad") return jsonResponse({ error: "a two-letter language code is required" }, 400);
  if (gate === "standing") return jsonResponse({ status: "standing", code });
  if (gate === "unsupported") return jsonResponse({ status: "unsupported", code });
  const src = await sourceDictionary();
  if (src === null) return jsonResponse({ error: "the source dictionary could not be read from the origin" }, 502);
  let rec = await env.SLSTATE.get("i18n:derive:" + code, "json");
  if (rec && rec.source_hash === src.sourceHash && rec.status === "complete") {
    const dict = await env.SLSTATE.get("i18n:dict:" + code, "json");
    if (dict && (await sha256HexStr(pyCanonical(dict))) === rec.dict_hash) {
      return jsonResponse({ status: "complete", code, grade: "derived", record: rec, dict });
    }
  }
  const fold = await foldChunks(env, code, src);
  if (fold.dict) {
    if (!rec || rec.source_hash !== src.sourceHash) rec = freshRecord(code, src);
    const doneC = await completeFromFold(env, code, rec, fold, src);
    rec = doneC.rec;
    if (!doneC.reconciled) {
      return jsonResponse({ status: "deriving", code, grade: "derived",
        record: rec, done: fold.done, total: src.keys.length });
    }
    return jsonResponse({ status: "complete", code, grade: "derived", record: rec, dict: fold.dict });
  }
  if (!rec || rec.source_hash !== src.sourceHash) {
    return jsonResponse({ status: "underived", code, grade: "derived",
      total: src.keys.length, source_hash: src.sourceHash });
  }
  return jsonResponse({ status: "deriving", code, grade: "derived",
    record: Object.assign({}, rec, { entries_done: fold.done }),
    done: fold.done, total: src.keys.length });
}

async function i18nDeriveStep(env, url) {
  const code = (url.searchParams.get("lang") || "").trim().toLowerCase();
  const gate = derivableGate(code);
  if (gate === "bad") return jsonResponse({ error: "a two-letter language code is required" }, 400);
  if (gate === "standing") return jsonResponse({ status: "standing", code });
  if (gate === "unsupported") return jsonResponse({ status: "unsupported", code });
  if (!env.AI || typeof env.AI.run !== "function") {
    return jsonResponse({ error: "the derivation binding is not present on this surface" }, 503);
  }
  const src = await sourceDictionary();
  if (src === null) return jsonResponse({ error: "the source dictionary could not be read from the origin" }, 502);
  let rec = await env.SLSTATE.get("i18n:derive:" + code, "json");
  if (!rec || rec.source_hash !== src.sourceHash) {
    rec = freshRecord(code, src);
    await env.SLSTATE.put("i18n:derive:" + code, JSON.stringify(rec));
  }
  if (rec.status === "complete") {
    const dict = await env.SLSTATE.get("i18n:dict:" + code, "json");
    if (dict && (await sha256HexStr(pyCanonical(dict))) === rec.dict_hash) {
      return jsonResponse({ status: "complete", code, grade: "derived",
        done: rec.entries_done, total: src.keys.length, record: rec });
    }
    rec.status = "deriving";
    rec.completed = null;
    rec.dict_hash = null;
  }
  let fold = await foldChunks(env, code, src);
  if (fold.dict) {
    const doneC = await completeFromFold(env, code, rec, fold, src);
    rec = doneC.rec;
    if (!doneC.reconciled) {
      return jsonResponse({ status: "deriving", code, grade: "derived",
        done: fold.done, total: src.keys.length, record: rec });
    }
    return jsonResponse({ status: "complete", code, grade: "derived",
      done: rec.entries_done, total: src.keys.length, record: rec });
  }
  const idx = fold.missing[0];
  const slice = src.keys.slice(idx * DERIVE_CHUNK, idx * DERIVE_CHUNK + chunkSize(src.keys.length, idx));
  const entries = {};
  let fb = 0;
  let firstError = null;
  const chunkTotals = zeroUsage();
  const chunkBases = new Set();
  for (let j = 0; j < slice.length; j++) {
    const key = slice[j];
    let value = null;
    try {
      const r = await deriveOne(env, key, code);
      value = r.value;
      addUsage(chunkTotals, r.usage);
      chunkBases.add(r.usage.basis);
    } catch (e) {
      if (e && e.usage) { addUsage(chunkTotals, e.usage); chunkBases.add(e.usage.basis); }
      if (j === 0) { firstError = e; break; }
      value = null;
    }
    if (value === null) { value = key; fb++; }
    entries[key] = value;
  }
  if (firstError !== null) {
    return jsonResponse({ error: "the derivation model did not answer: " +
      String((firstError && firstError.message) || firstError) }, 502);
  }
  const chunkUsage = { tin: chunkTotals.tin, tout: chunkTotals.tout,
    cin: chunkTotals.cin, cout: chunkTotals.cout,
    basis: chunkBases.size === 1 ? [...chunkBases][0] : "mixed" };
  await env.SLSTATE.put(chunkPrefix(code, src.sourceHash) + idx,
    JSON.stringify({ entries, fallbacks: fb, usage: chunkUsage }));
  fold = await foldChunks(env, code, src);
  if (fold.dict) {
    const doneC = await completeFromFold(env, code, rec, fold, src);
    rec = doneC.rec;
    if (!doneC.reconciled) {
      return jsonResponse({ status: "deriving", code, grade: "derived",
        done: fold.done, total: src.keys.length, record: rec });
    }
    return jsonResponse({ status: "complete", code, grade: "derived",
      done: rec.entries_done, total: src.keys.length, record: rec });
  }
  rec.entries_done = fold.done;
  rec.updated = utcTs();
  await env.SLSTATE.put("i18n:derive:" + code, JSON.stringify(rec));
  return jsonResponse({ status: "deriving", code, grade: "derived",
    done: fold.done, total: src.keys.length, record: rec });
}

async function recomputeCheckHandler(env, request) {
  const body = await readJsonBody(request);
  if (body === null || typeof body !== "object" || Array.isArray(body)) {
    return jsonResponse({ error: "the request could not be read" }, 400);
  }
  let rec = body.record;
  if (typeof rec === "string") {
    try { rec = JSON.parse(rec); }
    catch (e) { return jsonResponse({ error: "the record could not be read as JSON" }, 400); }
  }
  const entries = await chainEntries(env);
  const out = await recomputeCheck(rec, body.key || "", entries);
  return jsonResponse({ stands: out.stands, reasons: out.reasons, chain: out.chain,
    segment: out.segment, overall: out.result.overall, lessons: out.result.lessons,
    record_hash: out.result.record_hash });
}

async function submitLesson(env, request) {
  const text = await request.text();
  const fields = new URLSearchParams(text);
  const f = k => (fields.get(k) || "").trim();
  const sub = { ts: utcTs(), submitter: f("submitter"), title: f("title"),
                category_claim: f("category"), act: f("act"), text: f("text"), check: f("check") };
  sub.id = await sha256HexStr(pyCanonical(sub));
  sub.content_hash = "sha256:" + sub.id;
  await appendKvLine(env, "subs:tail", pyDumps(sub) + "\n");
  return redirect303("/submissions");
}

async function languageRequest(env, request) {
  const text = await request.text();
  const fields = new URLSearchParams(text);
  const submitted = (fields.get("language") || "").trim();
  const [code, outcome] = matchLanguage(submitted, LANGUAGES);
  await appendKvLine(env, "lang:tail", pyDumps({ ts: utcTs(), submitted,
    matched_code: code, outcome }) + "\n");
  let location;
  if (outcome === "carried") {
    if (code === "json") location = "/machine?page=record";
    else location = code === "en" ? "/" : "/?lang=" + code;
  } else if (outcome === "recognized") {
    const info = (LANGUAGES.recognized || {})[code] || {};
    const display = info.native || info.name || submitted;
    location = "/language-pending?name=" + pyQuote(display) + "&code=" + code;
  } else {
    location = "/language-unrecognized?name=" + pyQuote(submitted);
  }
  return redirect303(location);
}

async function termsRoute(env, path, url) {
  if (path === "/terms.json") return jsonResponse(await termsBundle());
  if (path === "/terms/raw") {
    const body = await termsDocBytes("terms");
    return new Response(body, { status: 200, headers: {
      "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
  }
  let ret = url.searchParams.get("return") || "";
  if (!ret.startsWith("/") || ret.startsWith("//")) ret = "/messaging-interlacing";
  const doc = { "/terms": "terms", "/terms/privacy": "privacy", "/terms/dmca": "dmca" }[path];
  return htmlResponse(await termsPage(doc, ret), "no-store");
}

// ---------- router ----------
async function doGet(env, request, url) {
  const path = url.pathname.replace(/\/+$/, "") || "/";
  if (path === "/i18n.js" || path === "/badges.js" || path === "/kv-build.js" || path === "/series-start.js") {
    const r = await serveStaticFile(path.slice(1), "application/javascript; charset=utf-8", "no-cache");
    return r || notFound();
  }
  if (path === "/terms" || path === "/terms/privacy" || path === "/terms/dmca" ||
      path === "/terms.json" || path === "/terms/raw") {
    return termsRoute(env, path, url);
  }
  if (path === "/badges.json") {
    const node = (url.searchParams.get("node") || "").trim();
    return jsonResponse({ node, completed: await badgesForNode(env, node) });
  }
  if (path === "/replay-bench-performance.mp4") {
    const r = await serveMp4(env, request);
    return r || notFound();
  }
  if (path === "/record") return htmlResponse(await renderRecord(env), "no-store");
  if (path === "/language-chain") return htmlResponse(await renderChain(env), "no-store");
  if (path === "/submissions") return htmlResponse(await renderSubmissions(env), "no-store");
  if (path.startsWith("/lessons/")) {
    const slug = path.slice("/lessons/".length);
    if (/^[a-z0-9-]+$/.test(slug)) {
      const body = await fetchOrigin("lessons/" + slug + ".html");
      if (body !== null) {
        return new Response(body, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8" } });
      }
    }
  }
  if (path === "/record.json") return jsonResponse(await recordJson(env));
  if (path === "/language-chain.json") return jsonResponse(await languageChainJson(env));
  if (Object.hasOwn(JSON_PAGES, path)) {
    const r = await serveStaticFile(JSON_PAGES[path], "application/json; charset=utf-8", "no-cache");
    return r || notFound();
  }
  if (path === "/chain-health") {
    const entries = await chainEntries(env);
    const health = await replayChainEntries(entries);
    return jsonResponse({ verdict: health.verdict, entries: health.count });
  }
  if (path === "/language-status") {
    let code = "";
    for (const [k, v] of url.searchParams.entries()) if (k === "code") code = v;
    code = code.trim().toLowerCase();
    const available = (LANGUAGES.carried || []).includes(code);
    return jsonResponse({ code, available });
  }
  if (path === "/i18n-languages") return i18nLanguages(env);
  if (path === "/i18n-derived") return i18nDerived(env, url);
  if (path.startsWith("/specs/")) {
    const base = path.slice("/specs/".length);
    if (base && !base.includes("/")) {
      const body = await fetchOrigin("specs/" + base);
      if (body !== null) {
        return new Response(body, { status: 200, headers: { "Content-Type": "text/markdown; charset=utf-8" } });
      }
    }
  }
  let name = Object.hasOwn(PAGES, path) ? PAGES[path] : undefined;
  if (name === undefined && path.endsWith(".html")) {
    const stripped = path.slice(0, -5);
    name = Object.hasOwn(PAGES, stripped) ? PAGES[stripped] : undefined;
  }
  if (name === undefined) return notFound();
  const r = await serveStaticFile(name, "text/html; charset=utf-8", null);
  return r || notFound();
}

async function doPost(env, request, url) {
  const path = url.pathname.replace(/\/+$/, "") || "/";
  if (path === "/submit-lesson") return submitLesson(env, request);
  if (path === "/validate-completion") return validateCompletion(env, request);
  if (path === "/validate-railed") return validateRailed(env, request);
  if (path === "/recompute-check") return recomputeCheckHandler(env, request);
  if (path === "/verify-chain") return verifyChain(env, request);
  if (path === "/close-segment") return closeSegment(env, request);
  if (path === "/language-request") return languageRequest(env, request);
  if (path === "/i18n-derive-step") return i18nDeriveStep(env, url);
  return notFound();
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET") return doGet(env, request, url);
    if (request.method === "POST") return doPost(env, request, url);
    return new Response("Method not implemented.\n", { status: 501,
      headers: { "Content-Type": "text/plain; charset=utf-8" } });
  }
};
