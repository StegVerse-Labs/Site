# Lesson 31: Reproducibility

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is reproducibility: random seeds, environment lockfiles, dataset versions, model versions, and experiment logs, the roadmap's list. Every earlier lesson in this phase has been quietly practising it (seeds in receipts, datasets under hashes, settings named); this lesson makes the practice itself the subject and receipts each piece.

## What this lesson teaches

Random seeds, environment lockfiles, dataset versions, model versions, and experiment logs, the roadmap's reproducibility list entire: sameness and difference made into hashable facts, and an experiment log kept in the chain's own form, verified by recompute.

## Part 1 (free): reading

### Sameness, as a hash

Fit Lesson 27's forest three times: twice at seed 7, once at seed 8. Hash the test scores each time. The two seed-7 hashes agree exactly (first sixteen characters 644475e84a02c599); the seed-8 hash differs (8e4dbda482f444df). Sameness and difference stop being impressions and become facts anyone can recompute. The version record then names every artifact the experiments depend on: the dataset by its SHA-256 (da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835), the generator code by its hash (5bd9376e...), the model code by its hash (60a5fd5c...), Python 3.12.3, NumPy 1.26.4. An experiment whose dependencies are named at this grain can be re-run; one named as 'the data' and 'the code' cannot, and the difference is the whole lesson.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A run's identity as the hash of its inputs, settings, and outputs, any later run compared against it exactly | A lockfile and a pinned environment in a build system |
| An experiment log as an append-only hash chain, each entry naming its run, the log verifying by recompute | An experiment tracker's run history, held in a service's database |
| A version as a content hash: the artifact is its name, and two artifacts with one name cannot differ silently | A semantic version label, which two different artifacts can share |
| The runs nobody logged: the record holds the runs that were entered and no entry enumerates the experiments that were tried and discarded (ABSENT_NAMED) | No counterpart: a tracker holds what was logged to it; the unlogged is outside every system |

### The pieces, in words

The experiment log is kept in the chain's own form on purpose: three entries (the logistic run at threshold 0.35 with test F1 0.5263, the forest at 0.25 with 0.1333, the boosting run at 0.30 with 0.4000), each hash-linked to its predecessor from a genesis of zeros, head bf7e2711..., and the verification act recomputes the chain from the file alone. An experiment log that can be edited silently is a notebook; one that cannot is a record. The StegVM chains the student has been building all series are the same construction at a larger grain, which is the point of the exercise: the student has been keeping a reproducibility log since Lesson 01 without being told its name.

Dataset versioning closes the loop: the verification act regenerates the risk set from its generator at seed 20260616 and lands on the dataset's hash exactly. A dataset that can be regenerated from stated code at a stated seed is versioned in the strongest available sense; a dataset that can only be copied is versioned by its hash alone, which is still a version, and Lesson 25's mango sets stand in that second, honest position.

Environment is the dependency most often left unnamed. Python 3.12.3 and NumPy 1.26.4 stand in this lesson's version record because Lesson 24's figures are those versions' figures; a different NumPy can legitimately produce different last digits, and a reproducibility claim that does not name its environment has a silent term of exactly the kind Lesson 27 charged against the unseeded forest.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. Two runs at seed 7 hash alike and seed 8 differs. State what the hash was taken over, and why hashing the scores beats eyeballing them.

2. List the five dependencies in the version record and state which two are code and which one is data.

3. The experiment log's head is bf7e2711... (first eight). State what a changed third entry would do to the head, and how a reader detects the change.

4. The mango sets are versioned by hash alone and the risk set by regeneration. State the difference and which is stronger.

5. A colleague reports F1 0.61 for 'the forest on the risk data'. List what you must ask before the figure can be checked.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.205 and 0.242 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.77 and 2.15 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the generator, loader, and model code into the instance.
2. Generate the set inside the instance and name it: SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write seeds.py: the forest fitted at seeds 7, 7, and 8, the scores hashed each time.
4. Run it: same seed, same hash; different seed, different hash, printed as facts.
5. Write versions.py: the version record over data, code, and environment.
6. Run it: every dependency named by its hash or its version.
7. Write log.py: the three-run experiment log in hash-chain form.
8. Run it: head bf7e2711..., the chain verifying inside the act.
9. Write verify.py: the log's chain recomputed from its file, and the dataset regenerated from its generator.
10. Run it: chain verifies, regenerated hash matches the version record, agreement printed.
11. Write the lesson's card, reproducibility-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the seed demonstration, the version record, the experiment log, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the seeded constructions are exactly repeatable, that the experiment log verifies by recompute, and that the dataset regenerates to its hash from its stated generator: reproducibility as performed acts, not as a policy.

It does not prove that any other environment reproduces these figures to the last digit; it names this environment so the claim's boundary is visible. It does not enumerate the runs that were never logged, its own included.

## Assessment

1. What was hashed in the seed demonstration, and what two facts did the hashes establish?

2. Name the version record's five entries and the kind of each.

3. How does the experiment log's form differ from a notebook's, and what does the difference buy?

4. Regeneration versus hash-only versioning: state both and rank them.

5. Which workstation act regenerates the dataset, and what does its match with the version record close?

6. This lesson's ABSENT_NAMED row concerns unlogged runs. Why can no system fill that row from inside itself?
