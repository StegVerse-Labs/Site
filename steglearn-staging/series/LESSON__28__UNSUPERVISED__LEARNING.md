# Lesson 28: Unsupervised Learning

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is unsupervised learning: clustering, dimensionality reduction, and anomaly detection. Its data is the full risk set, SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835, all 150 rows, and its discipline is stated once and kept throughout: no fit in this lesson reads the flag. The label is read only after fitting, to grade what the structure found, which is the unsupervised analogue of Lesson 08's held-out discipline.

## What this lesson teaches

Clustering, dimensionality reduction, and anomaly detection, the roadmap's unsupervised scope, on all 150 risk rows with the label never read by any fit: k-means finds three groups, the first principal component turns out to be the amount axis wearing a disguise, and the five most anomalous rows carry four flags the scoring never saw.

## Part 1 (free): reading

### Structure without a label

K-means with k = 3 over standardized (amount, distance), seeded at 11, converges in 7 iterations to clusters of 44, 27, and 79 rows, inertia 125.6440. Read after the fit, the clusters have characters: the 27-row cluster averages amount 399.75 and flags at 0.4074; the 79-row cluster averages amount 95.00 and flags at 0.1139; the 44-row cluster is the far-flung one, distance averaging 39.77 km. Principal component analysis on the raw scales of (amount, distance, prior) returns a first component of [0.9999, -0.0105, 0.0004] explaining 0.9903 of the variance: the amount axis, essentially alone, because amount's raw variance dwarfs the others'. That is a lesson inside the lesson: on unstandardized scales, PCA reports the units, not the importance. Anomaly scoring closes the set: distance from the record's centre in standard units over all four features names transaction 79 (distance 7.2744, amount 1269.09) the most anomalous row in the set, and four of the five most anomalous rows are flagged, read only after the scoring, against a base rate of 0.2133.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A clustering as a derived partition of a named record, its seed and iteration count in the receipt | A k-means fit in a data stack, the same construction |
| A reduction whose components are stated as vectors over the record's own features | A PCA projection in a pipeline |
| An anomaly score as a distance from the record's centre, the centre and scales standing in the receipt | An outlier score from a monitoring system |
| The true number of clusters: the record holds the rows and every k is a choice made over them; no entry settles which k the world used (ABSENT_NAMED) | No counterpart: model selection over k is heuristic in a runtime too; the absence is named here |

### The pieces, in words

K-means alternates two acts: assign each row to its nearest centre, then move each centre to its rows' mean. Seven iterations sufficed here because the construction is deterministic once the seed fixes the starting centres; another seed can land in a different partition, which is why the seed stands in the receipt. Inertia, the total squared distance to the assigned centres, is the quantity the alternation monotonically reduces; it grades compactness, not correctness, there being no labels in the fit to be correct against.

PCA is Lesson 19's linear algebra with an ordering: the covariance matrix's eigenvectors, ranked by eigenvalue, are the directions of decreasing variance. Power iteration finds the first by repeated multiplication, and the verification act checks it against NumPy's eigendecomposition: eigenvalue 24791.31, agreement exact at the printed precision. The standardization warning bears repeating as method: Lesson 24 standardized before fitting for a reason, and this lesson deliberately does not, so the failure mode stands receipted where students can see it.

Anomaly detection is the unsupervised task with the clearest StegArchitecture shape: the record's centre and spread are derived from the record, a row's distance from them is a determination about that row, and the determination is receipted with the centre it was measured from. Four of five is a good score on this set; the fifth, transaction 74, is a large, far transaction the generator did not flag, and the lesson names it rather than tidying it away.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. The clusters hold 44, 27, and 79 rows. Confirm they exhaust the set, and state what k-means did with the flag during fitting.

2. The first principal component is [0.9999, -0.0105, 0.0004]. State which feature it is, in effect, and what property of the scales made it so.

3. Variance explained by the first component is 0.9903. State the two quantities whose ratio that is.

4. Four of the five most anomalous rows are flagged, against a base rate of 0.2133. State what the comparison is, and what it is not (it is not a precision; say why).

5. Inertia fell monotonically to 125.6440. State what inertia grades and what it cannot grade.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.146 and 0.172 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.71 and 1.74 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the generator, loader, and model code into the instance.
2. Generate the set inside the instance and name it: SHA-256 da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write cluster.py: k-means at k = 3, seed 11, the label read only after the fit.
4. Run it: sizes 44, 27, 79; inertia 125.6440; flag rates read after.
5. Write pca.py: the covariance and the first component by power iteration.
6. Run it: component [0.9999, -0.0105, 0.0004], variance explained 0.9903.
7. Write anomaly.py: the distance scores and the five most anomalous rows.
8. Run it: transaction 79 first at 7.2744; four of the five flagged, read after scoring.
9. Write verify.py: the eigendecomposition and the clustering recomputed under NumPy.
10. Run it: eigenvalue 24791.31, cluster sizes agreeing, printed.
11. Write the lesson's card, unsupervised-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated constructions, at their stated seeds, partition and score the hash-bound rows as printed, with PCA and the clustering reproduced under NumPy, and that the label played no part in any fit, which the scripts' order receipts.

It does not prove three is the right number of clusters, or that the anomalous five are the fraudulent five; it proves the scores and names the overlap. It does not prove the first component unimportant; it proves it is the amount axis, which is a fact about units.

## Assessment

1. State the cluster sizes and the post-fit flag rate of the 27-row cluster.

2. Why is the first principal component the amount axis here, and what change would give the other features a hearing?

3. What is inertia, and what does its monotone fall establish?

4. The anomaly list was graded against the flag after scoring. Why does the order matter, in the language of Lesson 08?

5. Which workstation acts receipt the seeds, and what becomes unverifiable about the clustering if its seed is dropped?

6. Name the ABSENT_NAMED row and state what kind of evidence, if any, could ever fill it.
