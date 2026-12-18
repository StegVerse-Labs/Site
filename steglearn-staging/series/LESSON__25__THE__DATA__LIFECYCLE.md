# Lesson 25: The Data Lifecycle

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the data lifecycle: collection, labelling, cleaning, splitting, leakage, lineage, and retention, the roadmap's list, worked on the two datasets the series holds: the mango stall's collected and cleaned sets, and the risk set of Lessons 21 and 24.

## What this lesson teaches

Collection, labelling, cleaning, splitting, leakage, lineage, and retention, as one lifecycle: the track's own cleaning recomputed from the collected set to its hash, a leakage demonstration in which a feature built from the label scores a perfect and worthless 1.0000, and the split stated as a record.

## Part 1 (free): reading

### Lineage you can recompute

The mango sets carry their lineage in their hashes: collected SHA-256 5e0c727c6ade55405bd2185b8d047dd0d9ee6269b2aedcdf7029acc4495131bc (21 data rows), cleaned SHA-256 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba (18 rows), joined by five stated rules: R1 exact duplicates, remove the later copy; R2 missing values, drop the row; R3 malformed numbers, repair to the number plainly meant; R4 date formats, rewrite to YYYY-MM-DD; R5 impossible values, drop. This lesson's verification act reimplements the five rules independently and lands on the cleaned hash exactly. That is what lineage means when it is more than a diagram: the cleaned set is derivable from the collected set by stated rules, and the derivation recomputes. A lineage claim that cannot be recomputed is a story about data, told by whoever holds it.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| Lineage as a derivation that recomputes: rules stated, input and output hash-bound, the recompute receipted | A lineage graph in a data catalog, drawn from pipeline metadata |
| Leakage named as a failed predicate: a feature whose derivation reads the label, the derivation standing in the record | A leakage check in a review, when the feature's provenance is written down at all |
| A split as a stated rule over a named set, both halves hash-bound | A train_test_split call with a seed, its halves held in memory |
| The data that was never collected: the record holds what crossed and no entry enumerates what the collection never asked (ABSENT_NAMED) | No counterpart: a pipeline processes the data it receives; the uncollected is outside its frame entirely |

### The pieces, in words

Leakage is the lifecycle's characteristic failure, and it is demonstrated, not described. Add to the risk features a fifth, review_minutes, defined as 30 when the transaction is flagged and 2 when it is not: a feature manufactured from the label itself, as happens in real pipelines whenever a field is recorded after the outcome it predicts. The same logistic fit of Lesson 26, run honestly, scores F1 0.5263 on the test rows; with the leaking feature it scores 1.0000. The perfect score is the leak's signature, not the model's triumph: the model has learned to read the answer key. Every defence is provenance: a feature whose derivation is stated can be checked for reading the label, and a feature whose derivation is not stated cannot.

Splitting is a lifecycle act with rules of its own: the risk set splits by file order, first 105 train, last 45 test, the halves disjoint and exhaustive, each hash-bound (train 684e38161f6c66d66f376b1f9e07d9aa53e3877d698b60b4f23907d7e7efb24d, test ad650ed269b179b03d923193f096845800667f56529e15edc9506f5bd833c70e). Lesson 08 taught why the split must precede the fit and why the test rows stay untouched until scoring; this lesson adds the bookkeeping: a split that is not stated cannot be audited for the one leak that matters most, test rows inside the training set.

Retention closes the lifecycle: what is kept, and what a drop must receipt. This lesson keeps the full set, the generator, and the split hashes, and drops nothing; the retention record says so, and states the rule for any future drop: a retention decision that drops rows must receipt what it dropped and under which rule. Labelling stands inside the same discipline: the risk set's flag is assigned by the generator's stated rule, so its labels' provenance is the code, readable by anyone, which is more than most labelled sets can say.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. The collected set has 21 data rows and the cleaned set 18. Account for the three missing rows by rule: which rules removed or merged rows, and how many each?

2. A field 'days_to_resolve' is recorded when a support ticket closes. State whether it may be used to predict the ticket's category, and why, in the lesson's terms.

3. The leaked model scores 1.0000. State why the perfect score is evidence against the pipeline rather than for the model.

4. Write the split rule for the risk set in one sentence, including how disjointness could be checked by a reader holding only the two hashes and the full set.

5. State the retention rule this lesson sets for any future drop.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.149 and 0.153 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 2.22 and 2.63 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write both mango sets and the risk generator and loader into the instance.
2. Generate the risk set and name all three sets by their SHA-256: collected, cleaned, risk.
3. Write lineage.py: the two hashes, the row counts, and the five rules stated.
4. Run it: 21 rows in, 18 out, rules R1 to R5 on the record.
5. Write leak.py: the honest fit and the leaked fit, same code, one feature's difference.
6. Run it: honest F1 0.5263, leaked F1 1.0000.
7. Write split.py: the split rule, the disjoint and exhaustive checks, and the retention record.
8. Run it: 105 and 45, disjoint true, exhaustive true.
9. Write verify.py: the five cleaning rules reimplemented independently over the collected set.
10. Run it: the recompute lands on the cleaned hash exactly, printed as matches_filed_cleaned true.
11. Write the lesson's card, lifecycle-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the lineage, the demonstration, the split record, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the cleaned set is derivable from the collected set by the five stated rules, recomputed independently to the hash, and that a label-derived feature inflates this pipeline's test score from 0.5263 to 1.0000, which is what leakage costs when it is not caught.

It does not prove any other dataset's lineage, or that this pipeline is free of subtler leaks; it proves the one leak it constructed is caught by reading the feature's derivation, which is the method, not a guarantee.

## Assessment

1. State the five cleaning rules and the two hashes they join.

2. What makes review_minutes a leaking feature, stated as a property of its derivation?

3. Why is a test F1 of 1.0000 treated in this lesson as a defect signal?

4. The split's two checks are disjoint and exhaustive. What leak does each exclude?

5. In the workstation run, which act performs the independent reimplementation of the cleaning, and what exactly does its agreement establish that the track's own cleaning run did not?

6. Name this lesson's ABSENT_NAMED row and one collection decision that would change what it hides.
