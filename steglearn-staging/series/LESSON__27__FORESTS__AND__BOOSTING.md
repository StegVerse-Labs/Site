# Lesson 27: Forests and Boosting

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the ensemble half of supervised learning: random forests and gradient boosting. Its data is the risk set of Lesson 26, SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835, same split, same features, so every figure here stands comparison with the single models on identical rows.

## What this lesson teaches

Random forests and gradient boosting, the roadmap's ensemble methods, fitted on the same risk rows as Lesson 26: the forest fits the training rows far better than anything else in the series and grades worst on the test rows, and the gap table is the lesson.

## Part 1 (free): reading

### The gap table

A random forest grows many trees on bootstrap samples of the training rows, each split choosing between a random subset of features, and averages their votes: here 25 depth-3 trees, 2 of 4 features per split, seed 7. On the training rows it is the best model in the series: F1 0.8444 at its train-chosen threshold of 0.25, accuracy 0.9333. On the test rows it is the worst: F1 0.1333, catching 1 of the 10 flagged rows, AUC 0.7429. Gradient boosting builds its ensemble the other way, 40 stumps fitted in sequence to the residuals of the logistic loss at shrinkage 0.3: training F1 0.6500, test F1 0.4000, AUC 0.7514. Set beside Lesson 26 (logistic 0.6364 to 0.5263; tree 0.5946 to 0.2857), the gap table's verdict is plain: on this test hash, no ensemble beats the logistic model, and the forest's training triumph is the measure of its memorization, not of its learning.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| An ensemble as a stated construction over the record: count, depth, seed, and sampling rule in the receipt | A forest or boosting library call with its hyperparameters |
| The train-to-test gap receipted as a figure in its own right, standing beside both scores | A generalization gap in an experiment report, when both sides are reported |
| Averaging as a crossing of many derived rules into one determination | Ensemble averaging or voting in a serving stack |
| Which tree in the forest was right: the record holds the votes and their average and no entry that grades a member against the world (ABSENT_NAMED) | No counterpart: a forest's members are not individually graded in a runtime either; the ensemble is the unit |

### The pieces, in words

Bagging and boosting are opposite tempers. Bagging (the forest) fits independent copies on resampled data and averages, which cancels the variance of individual trees; boosting fits each new member to the current ensemble's errors, which reduces bias and can chase noise. On 105 training rows with 22 positives, both tempers meet the same wall: there is not much signal, and capacity beyond the signal fits the accidents. The forest's 0.8444-to-0.1333 fall is the largest in the series, and it belongs on the face of the lesson, not in a footnote.

The threshold discipline of Lesson 26 is kept: each ensemble's threshold was chosen on its own training scores by the same stated rule. The forest's chosen 0.25 is low, because its training scores bunch; the rule is the same, the outcome is the model's own. Keeping the rule constant across lessons is what makes the gap table a comparison rather than four anecdotes.

A seed is part of the model. The forest at seed 7 is this forest; Lesson 31 shows the same construction at seed 8 producing different scores, hashably different. An ensemble quoted without its seed is a figure with a hidden term, like a rate without its denominator.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. From the gap table, rank the four models by training F1 and by test F1. State how the two rankings differ and which one a buyer should read.

2. The forest catches 1 of 10 flagged test rows at threshold 0.25. Compute its recall from the counts (TP 1, FN 9) and state its precision from TP 1, FP 4.

3. State, in one sentence each, how bagging and boosting differ in what each new tree is fitted to.

4. Why does averaging many trees reduce variance but not bias? Answer in the lesson's terms: what is averaged away, and what is common to all the trees.

5. The forest's seed is 7. State what changes and what does not when the seed changes, and which lesson receipts the demonstration.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.188 and 0.208 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 2.61 and 2.83 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the generator, loader, and model code into the instance.
2. Generate the set inside the instance and name it: SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write forest.py: 25 trees, bootstrap samples, 2-of-4 feature draws, seed 7.
4. Run it: training F1 0.8444, test F1 0.1333, AUC 0.7429.
5. Write boost.py: 40 stumps against the logistic residuals, shrinkage 0.3.
6. Run it: training F1 0.6500, test F1 0.4000, AUC 0.7514.
7. Write gap.py: all four models' training and test F1 side by side.
8. Run it: the gap table and its verdict, printed.
9. Write verify.py: the forest's AUC recomputed by the trapezoid rule over its ROC curve.
10. Run it: 0.7429 by rank and by trapezoid, agreement printed.
11. Write the lesson's card, ensembles-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the two ensemble scripts, the gap table, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that on this test hash the ensembles grade as printed, that the forest's train-to-test gap is the largest of the four models, and that the AUC survives recomputation by a second path.

It does not prove ensembles are inferior; on larger records the same constructions usually earn their capacity. It proves what they did on 105 training rows, which is the only claim a receipt supports.

## Assessment

1. State the four rows of the gap table from memory of the figures, and its verdict.

2. What is the forest fitted on, sample by sample, and what is averaged?

3. Boosting fits each stump to what, exactly?

4. The forest's threshold is 0.25 and the logistic model's 0.35. Were they chosen by the same rule? State the rule.

5. Which acts receipt the forest's seed, and what would be unverifiable if the seed were absent from them?

6. Name the ABSENT_NAMED row: what question about a forest can its record not answer?
