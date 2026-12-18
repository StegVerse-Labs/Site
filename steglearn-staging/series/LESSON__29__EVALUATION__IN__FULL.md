# Lesson 29: Evaluation in Full

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is evaluation in full: train, validation, and test; cross-validation; precision, recall, F1, ROC-AUC, PR-AUC, and calibration; and the roadmap's important concepts joined to them, confusion matrices, the precision-recall trade-off, false-positive and false-negative costs, calibration, and performance by subgroup. Its data is the risk set, SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835, and its model throughout is Lesson 26's logistic fit, so the lesson grades one model every way the roadmap names.

## What this lesson teaches

Model evaluation entire: cross-validation, the ROC and precision-recall curves, calibration, performance by subgroup, and the cost of the two error kinds priced separately: the roadmap's evaluation bullet joined with its important-evaluation-concepts section, as one lesson because they are one subject.

## Part 1 (free): reading

### One model, graded every way

Cross-validation first: folds assigned by transaction number modulo 5, each fold scored by a model fitted without it, thresholds chosen on each fold's own training rows. The five F1 scores run 0.2857 to 0.7692, mean 0.5620; the AUCs mean 0.8319. The spread is the finding: a single split (Lesson 26's 0.5263) is one draw from this distribution, and quoting it without the spread overstates what is known. The curves next: ROC-AUC 0.8371 by the rank statistic and by the trapezoid rule, agreeing; PR-AUC 0.5880 against a positive rate of 0.2222, the baseline a random ranking would score. Calibration then asks whether the probabilities mean what they say: in the lowest bin the model predicts 0.0388 on average and 0.1250 of the rows are flagged, so its confidence at the low end is misplaced by a factor of three, while the top bins hold two rows each and can say almost nothing. By subgroup at threshold 0.35, night rows score precision 0.2500 and day rows 0.8000 at the same recall of 0.5000: the model's errors are not distributed evenly, and the record says where they fall.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| An evaluation as a determination over a named record: model, data hash, and method standing together in the receipt | An evaluation harness or a metrics dashboard |
| Calibration as a stated relation between predicted and observed rates, bin by bin, over the record | A reliability diagram in a model report |
| A cost table with the two error kinds priced separately, the prices stated on the face | A cost-sensitive threshold in a serving configuration |
| The cost of a false negative in the world: the record holds the counts and the lesson's stated prices, and no entry prices a missed fraud at any real institution (ABSENT_NAMED) | No counterpart: a runtime applies the prices it is given; where they come from is outside the evaluation |

### The pieces, in words

Accuracy is not enough, and the roadmap's own example is the proof: a fraud model predicting every transaction legitimate scores 99 percent accuracy at 1 percent prevalence and catches nothing. On this lesson's test rows the same trick scores 0.7778. Every metric in this lesson exists because accuracy hid something: precision hides recall, recall hides precision, AUC hides calibration, and the aggregate hides the subgroup. The evaluation is the set of figures together, or it is advertising.

Costs convert the confusion matrix into a decision. Price a false positive at 1 and a false negative at 10, stated on the face as this lesson does, and the totals over the test rows are 47 at threshold 0.20, 54 at 0.35, 73 at 0.50: under these prices the threshold Lesson 26 chose by F1 is not the cheapest, and 0.20 is. Neither answer is the right one in the abstract; the prices are the institution's, the counts are the record's, and the evaluation's duty is to keep the two visibly separate, which is why the prices are stated as prices and never baked into a metric's name.

Cross-validation's folds deserve their footnote: modulo-5 folds interleave the file order, so each fold's training rows surround its test rows in time. Lesson 08's chronological discipline would assign folds by blocks instead, and on a stream with drift the two give different answers. The lesson states its fold rule on the face so the choice is auditable, which is all that can be asked of any fold rule.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. The five fold F1 scores are 0.2857, 0.5882, 0.6667, 0.5000, 0.7692. Verify the mean 0.5620 and state what the spread adds to the single split's 0.5263.

2. PR-AUC is 0.5880 and the positive rate is 0.2222. State what a random ranking would score and why the comparison matters more for PR than for ROC.

3. In the lowest calibration bin, predicted 0.0388 against observed 0.1250. State in one sentence what the model is wrong about there.

4. Night precision 0.2500, day precision 0.8000, recall equal. State what an aggregate precision would have hidden.

5. At prices FP 1 and FN 10, verify the cost at threshold 0.35 from the confusion counts (FP 4, FN 5), and state whose prices these are.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.143 and 0.147 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 5.02 and 5.39 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the generator, loader, and model code into the instance.
2. Generate the set inside the instance and name it: SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write cv.py: the five folds, each scored by a model that never saw it.
4. Run it: F1 mean 0.5620, AUC mean 0.8319, folds spread 0.2857 to 0.7692.
5. Write curves.py: ROC-AUC by rank and by trapezoid, PR-AUC by the step rule.
6. Run it: 0.8371 by both paths, PR-AUC 0.5880.
7. Write calib.py: the five bins, the two subgroups, and the cost table at three thresholds.
8. Run it: lowest bin 0.0388 against 0.1250; night precision 0.2500 against day 0.8000; costs 47, 54, 73.
9. Write verify.py: the AUC recomputed by exact pair counting in rationals.
10. Run it: 293/350 = 0.8371, agreement printed.
11. Write the lesson's card, evaluation-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the three evaluation scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the named model, on the hash-bound rows, grades as printed under every named method, with the AUC recomputed three ways, and that its calibration and subgroup standings are as stated, warts receipted rather than smoothed.

It does not prove the model should be deployed, or that the stated prices are anyone's prices; it proves the counts the prices multiply. It does not prove the fold rule right; it states it.

## Assessment

1. State the cross-validation mean and spread for F1, and what they do to Lesson 26's single figure.

2. ROC-AUC was computed three ways across the lesson and the verification. Name two of the paths and their common value.

3. What is the lowest calibration bin's finding, in numbers?

4. State the subgroup finding and the aggregate figure that would have hidden it.

5. Under the stated prices, which of the three thresholds is cheapest, and which act's receipt carries the prices as prices?

6. The ABSENT_NAMED row prices something no record holds. State what it is, and who alone can supply it for a real deployment.
