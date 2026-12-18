# Lesson 26: Classification and Decision Trees

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is supervised classification: regression's sibling, in which the output is a category. Its data is the risk set, SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835, 150 synthetic transactions with four features (amount; night, derived as hour before 5; distance in kilometres; prior count) and a flag to predict, split by file order into 105 training rows and 45 test rows (hashes 684e38161f6c66d66f376b1f9e07d9aa53e3877d698b60b4f23907d7e7efb24d and ad650ed269b179b03d923193f096845800667f56529e15edc9506f5bd833c70e). Regression stands in Lessons 07 and 08; this lesson and the next take up the rest of the roadmap's supervised scope.

## What this lesson teaches

Supervised classification on the risk set: logistic regression fitted by the descent of Lesson 20, a decision tree grown by Gini cost, the majority baseline standing under both, and the comparison graded in Lesson 07's discipline, at a threshold chosen on the training rows by a rule stated before the test was scored.

## Part 1 (free): reading

### Two classifiers and the rule they must beat

The baseline first, as always: predict legitimate for every test row and the accuracy is 0.7778, with nothing caught: 0 of the 10 flagged rows. Logistic regression fits a probability by the descent of Lesson 20, on standardized features, gradient descent at rate 0.1 for 2000 epochs from zero: weights [1.1107, 1.0429, 0.3511, 1.7248] over [amount, night, distance, prior], bias -2.2155. A probability is not yet a decision; the operating threshold is chosen on the training rows only, by the stated rule (the grid threshold maximizing training F1), and it selects 0.35. At 0.35 on the test rows: 5 true positives, 4 false positives, 5 false negatives, 31 true negatives; precision 0.5556, recall 0.5000, F1 0.5263, accuracy 0.8000, ROC-AUC 0.8371. The decision tree, grown to depth 3 by Gini cost, splits first on amount at 540.11 and scores F1 0.2857 on the test rows, below the logistic model and barely above catching nothing. The verdict, in Lesson 07's form: the logistic model beats the baseline and the tree on F1, on this test hash, by these amounts, and no further.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A classifier as a derived rule over a named record, its threshold chosen under a stated rule and receipted | A trained model artifact with a decision threshold set in serving code |
| A confusion matrix as the crossing's own account: what was flagged, what was missed, counted | A confusion matrix in an evaluation report, the same counts |
| A fit whose every setting (rate, epochs, standardization) stands in the receipt beside its weights | Hyperparameters in a training script or an experiment tracker |
| The world's labelling rule: the record's flags were assigned by a stated generator, and no entry in it says how any real stream assigns its flags (ABSENT_NAMED) | No counterpart: ground truth in a runtime is whatever the labels say; their provenance is outside the training job |

### The pieces, in words

Logistic regression is Lesson 18's logarithm at work: the model fits a linear score and squashes it through the logistic function into a probability, so the score is the log of the odds. The weights are therefore readable: prior count's 1.7248 is the largest, so each standard deviation of prior flags moves the log-odds most. Readable is not the same as true; the weights describe this fit on this data, and the test figures grade how much of that description survives contact with unseen rows.

A decision tree is a sequence of questions, each split chosen to reduce the Gini impurity of the rows it separates. Its first question, amount at most 540.11, sends the great bulk of rows left. A tree's virtue is that its whole rule can be read aloud; its vice, visible in the gap between its training F1 of 0.5946 and its test F1 of 0.2857, is that it memorizes the training rows' accidents along with their structure. Lesson 27 builds two machines whose entire purpose is to tame that vice, and receipts what the taming costs.

The threshold rule deserves its own sentence because it is where evaluations quietly cheat. Choosing the threshold on the test rows would grade the model with the answer key open; choosing it on the training rows, by a rule stated before the test is scored, keeps the test a test. At the unexamined default of 0.50 the same model scores F1 0.3750, so the choice of threshold is worth 0.15 of F1 here, and it is part of the model, not a footnote to it.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. From the test confusion counts (TP 5, FP 4, FN 5, TN 31), compute precision, recall, and accuracy by hand and check against the reading.

2. The baseline catches 0 of 10 flagged rows at accuracy 0.7778. State what its recall and F1 are, and what accuracy alone concealed.

3. The tree's first split is amount at 540.11. State what a split is, and what Gini cost chooses between two candidate splits.

4. Threshold 0.35 was chosen on the training rows. State the rule that chose it and why the test rows were excluded from the choosing.

5. The logistic weights rank prior count first. State what a weight in a logistic model multiplies, and what the ranking does not establish.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.151 and 0.166 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 2.46 and 2.51 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the set's generator, loader, and the shared model code, mlib.py, into the instance.
2. Generate the set inside the instance and name it: SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write logi.py: the logistic fit, the train-chosen threshold, and the test grading.
4. Run it: weights [1.1107, 1.0429, 0.3511, 1.7248], threshold 0.35, test F1 0.5263, AUC 0.8371.
5. Write tree.py: the depth-3 tree and its root split.
6. Run it: root split amount at 540.11; test F1 0.2857.
7. Write compare.py: baseline, logistic, and tree side by side.
8. Run it: the verdict in Lesson 07's form, printed.
9. Write verify.py: the logistic fit recomputed vectorised under NumPy, a second implementation of the same descent.
10. Run it: the same weights to four decimals, agreement printed.
11. Write the lesson's card, classification-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the generator, the model code, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the two classifiers, fitted at stated settings on the hash-bound training rows, grade as printed on the hash-bound test rows, with the logistic fit reproduced by an independent implementation.

It does not prove the logistic model is the better classifier in general; it proves its standing on this test hash. It does not prove the features are the right ones, or that the generator's world resembles any real stream.

## Assessment

1. State the test confusion counts for the logistic model at 0.35 and derive its precision and recall.

2. What does the majority baseline score, and what does it catch?

3. The threshold came from the training rows under a stated rule. Name the rule and the failure it forecloses.

4. The tree reads aloud easily and scores worse. State its root split and the train-to-test gap in its F1.

5. In the workstation run, which act receipts the threshold's choosing, and how would a reader verify the test rows played no part in it?

6. Whose Node ID do the lesson's receipts stand under, and what does the verification act add that the fitting acts do not?
