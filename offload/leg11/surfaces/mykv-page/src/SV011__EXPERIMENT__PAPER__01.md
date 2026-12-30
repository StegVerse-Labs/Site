# Determination by Reconstruction: The SV-011 Experiment

**StegVerse paper series — companion to the EC9 papers (*When AI Services Fail*)**
Rigel Randolph · StegVerse · November 29, 2026

---

## Abstract

When an AI service acts, what survives the act? In conventional systems, a log the operator wrote, in a form the operator chose, on infrastructure the operator controls. The SV-011 experiment asked whether a capability's installation and exercise can instead be *determined* after the fact — established from a record that reconstructs the event byte-for-byte, without trusting the runtime, the operator, or any narrative either produces. A capability was installed into a resident substrate by a ledgered state transition, exercised at a boundary where both ALLOW and DENY occurred under a single execution, and reconstructed from the ledger alone. The experiment was performed three times in three distinct execution forms; the frozen identity of the first success was identical across all three. This paper describes the mechanisms the experiment required — installation as a transition, the worker as the executable form, the paired record produced by the transition itself, and reconstruction as the proof standard — and states precisely what the result does and does not claim.

## 1. The question

The EC9 papers examine what happens when AI services fail: the records fragment, the accounts diverge, and the question "what happened" becomes a contest of narratives. The SV-011 experiment is the constructive counterpart. It asks whether an AI capability event can be constituted so that the question "what happened" has a mechanical answer — one a third party can recompute rather than a story they must believe.

The experiment's subject is SV-011, a determination chamber: a bounded environment in which a capability is installed into a resident, exercised against a governed boundary, and judged entirely by the record the exercise produces.

## 2. Mechanisms

Four mechanisms had to exist before the experiment could run. Each is stated here in its general form; the experiment is their first joint demonstration.

**2.1 Installation as a transition.** A capability is not copied into a resident. It is installed by a state transition ledgered in the resident's own record, binding the installed apparatus by hash. What the installation leaves behind is not files but a *capability standing*: a projection of the ledger, recomputable from it at any time. The code never becomes part of the resident's identity; the resident is its record, and the standing is what the record proves.

**2.2 The worker as the executable form.** The architecture's executable is a worker: bounded, handoff-driven, receipt-writing, and exiting after one transition. A worker does not persist, accumulate, or narrate. It crosses once, writes its pair, and is done. Execution is therefore enumerable: every act in the system is a transition some worker performed and receipted.

**2.3 The paired record, produced by the transition.** Every transition writes a pair of records — one for each side of the crossing — produced *by* the transition itself, from its trigger, not reported afterward by an observer. A crossing stands while both sides replay to the same state. This is the distinction the experiment turns on: a record that is a byproduct of the event's constitution, rather than a description of the event composed later.

**2.4 Reconstruction as the proof standard.** A result is proven by rebuilding it from the record alone — the resident, its standings, and its products — and obtaining byte-identical output. Anything that cannot be reconstructed is not claimed. This standard is stricter than verification of a log: the record must be *sufficient*, not merely consistent.

## 3. The experiment

Phase 5 of SV-011 was performed three times, in three execution forms, on November 29, 2026.

**Run 1 — the executor form.** A resident boundary was exercised directly. The ALLOW path produced a five-receipt chain — ingress accepted, dispatched, consumed, result bound, egress emitted — and the DENY path was left unconsumed, as a denial must be. The bundle was reconstructed from its record: RECONSTRUCTED.

**Run 2 — the bridge worker form.** The same boundary was exercised through the worker circuit, in dispatcher order: materialization completed, then the boundary completed, with the ALLOW set and the DENY both occurring under one task execution. At first success, a capsule was frozen, fixing the success identity by hash.

**Run 3 — the installation form.** A fresh root was installed by transition (the install itself ledgered as an INSTALL_CAPABILITY transition), the boundary exercised, and the capsule consulted again. It reported the first success as already frozen — with the success identity **identical** to Run 2's. The resident was then reconstructed from the install ledger alone: RECONSTRUCTED, byte-for-byte.

The determinism across forms is the experimental result. Three different execution paths — direct, worker-mediated, and install-born — produced one frozen identity for the same capability event. The identity is a property of the record grammar, not of the path taken through it.

## 4. The apparatus the ecosystem had to grow

The experiment did not run on SV-011 alone. It required, and therefore demonstrated, a surrounding apparatus:

- **A capability registry with an evaluator.** The generation capability depends on a sovereign local model capability; the registry states the dependency, and the ecosystem's evaluator (StegCore's admissibility evaluator — the canonical one; no parallel evaluator was built) flipped each capability to ACTIVATED only as its blockers resolved, in dependency order. The local model was stood up on the node's own weights, hash-verified at launch, on a single consumer device.
- **A generation binding.** The generated standing was bound as a state transition in the resident's ledger — prior state plus trigger yielding next state plus paired receipt — and the two admitted files were placed into the SV-011 organization, where the standing now lives.
- **A coordination system of record.** Every step above was filed, paired, and read back across the ecosystem's coordination surfaces, so the experiment's own conduct satisfies the standard it demonstrates.

## 5. What the result does not claim

Precision about the negative space is part of the result.

- **Not output quality.** In the executor's live firing, the generated content was placeholder text: the invocation carried an envelope and no source material, so filler was the only output any model could have produced. The experiment claims determination and reconstruction of the event — never the quality of generated content.
- **Not production federation.** The runs were resident-local. A production inter-organization hop has not been ledgered, and stands gated on its own record; the hop appears in this paper as mechanism, not as a production claim. (The first demonstrated hop in the ecosystem's record is the self-characterization experiment, by the principal's determination.)
- **Not statistics.** Three runs, one apparatus, one operator: an existence proof with determinism across forms. The claim is that such determination is *possible and mechanical*, not that it is common.

## 6. Evidence

Every load-bearing claim above resolves to a public, recomputable artifact:

- The resident standing, placed in the SV-011 organization (SV-011/.github, commit `1b74a6d3…`): the generation standing projection and its mirror handoff, byte-identical to the ledger-bound originals.
- The capability activations: StegCore pull request #269, merged (`dd43bd2a…`), flipping both capabilities to ACTIVATED with their evaluation transitions recorded in StegVerse-Labs/.github.
- The experiment records, filed in the Ecosystem KnowledgeVault coordination folder with stored size and MD5 readbacks, and paired on the coordination surface (StegVerse-Labs/.github #3477).
- The mechanisms as standing capabilities: the Ecosystem SDK and the SDK Suite (current generation), where installation, the hop, the watch, and reconstruction are carried as themselves and exercised from the suite's own tree.

## 7. Conclusion

The SV-011 experiment establishes a narrow, load-bearing fact: a capability event in an AI system can be constituted so that what happened is determinable afterward, mechanically, from a record that reconstructs it. The runtime is not the body of the event. The record is. Systems built on that inversion do not need to be trusted in order to be checked — and in an economy of entities, human and machine, that must transact without sharing an operator, being checkable without trust is the property everything else is built on.

---

*StegVerse paper series. Patent pending: U.S. Provisional Application No. 64/198,910 (PAT-003), filed November 14, 2026.*
