# Lesson 24: Arrays, Tables, and Plots

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the roadmap's data tooling: NumPy arrays with broadcasting and vectorisation, pandas for tabular data, and Matplotlib for plots. This lesson uses the libraries themselves, at the versions the host carries, named here as they are named in the receipts: NumPy 1.26.4, pandas 2.1.4, Matplotlib 3.6.3, on Python 3.12.3.

## What this lesson teaches

NumPy arrays, broadcasting, and vectorisation; pandas tables; and a Matplotlib plot drawn from the rows alone: the roadmap's data tooling, used for real, with the libraries' versions named on the face and the grouped rates recomputed by the standard library as the check.

## Part 1 (free): reading

### The record, vectorised

Load the cleaned mango set as an array of shape (18, 2) and the whole of Lesson 07's arithmetic becomes a handful of expressions: center the prices (the centered values sum to zero, which is what centering means), divide by the standard deviation to get z-scores (the first day's is -1.1785), and the slope falls out of one dot-product expression: 0.203704, intercept -12.030864, MAE 1.8964. Vectorisation is not a style; it is the same mathematics with the loop moved into the library, where it runs faster and reads shorter, and the agreement with the hand arithmetic is the receipt that nothing changed in the moving. Pandas then takes the risk set as a table of 150 rows: grouped by the derived night feature, day rows flag at 0.1651 (18 of 109) and night rows at 0.3415 (14 of 41), against an overall rate of 0.2133. The plot closes the lesson: the 18 days scattered, the fitted line drawn through them, the line standing at 11.3951 kg at price 115 and 17.5062 at 145, points outside the fitted range, drawn anyway and readable as what they are.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A computation expressed once over the whole record, the expression standing in the receipt | A vectorised NumPy expression, the same form in a data stack |
| A grouped rate computed over a hash-bound table, the grouping stated on the face | A groupby aggregation in pandas, the same operation |
| A plot drawn from the rows alone, its line's values at named points stated beside it | A chart in a notebook or a dashboard |
| What the chart makes a viewer believe: the record holds the drawing and its data and no entry that settles the impression it leaves (ABSENT_NAMED) | No counterpart: a plotting library draws; it does not receipt the reading of the drawing |

### The pieces, in words

Broadcasting is the rule that lets a scalar meet an array: subtract the mean (one number) from the prices (eighteen numbers) and the mean is stretched across the array. The rule is small and its consequences are the whole style of array programming: operations are stated over whole records at once, which is also the StegArchitecture habit, a crossing stated over a chain rather than a step inside a process.

A dataframe is a table with its columns named and typed, and the groupby is its characteristic act: split by a column's values, aggregate, combine. The night split is the lesson's example, and its result (0.3415 against 0.1651) is the same dependence Lesson 21 counted in a contingency table, obtained here by the tool a practitioner actually reaches for. The verification act recomputes the grouped rates with the standard library alone, so the library's answer is checked by arithmetic that shares no code with it.

A plot is an argument. The scatter shows the record; the line shows the model; the space between them shows the error. Drawing the line past the data's range is permitted and marked: at 115 and 145 the line's values are extrapolations at both ends, and the plot does not hide that the points stop at 120 and 140.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free; where an act names the libraries, a machine without them can do the same arithmetic by hand from the track page's rows.

1. Center three prices by hand: [120, 125, 130] has mean 125; write the centered values and confirm they sum to zero.

2. The first day's z-score is -1.1785. Using mean 128.3333 and standard deviation 7.0711, verify it from the day's price, 120.

3. From the grouped counts (night: 14 flags of 41; day: 18 of 109), compute both rates and the overall rate 32/150.

4. The fitted line at price 135 reads 15.4667 kg. Using slope 0.203704 and intercept -12.030864, verify, and state whether 135 is inside the fitted range.

5. State what the scatter shows, what the line shows, and what the space between them shows, in one sentence each.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.161 and 0.175 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 3.26 and 3.32 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set and the risk set's generator and loader into the instance.
2. Generate the risk set inside the instance and name both sets by their SHA-256: 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba and da8ca5ad44cd91db9934aa06a8c5249dab048aca96a819e581e5c0f934350835.
3. Write arrays.py: the load, the centering, the z-scores, the vectorised fit.
4. Run it under NumPy 1.26.4: slope 0.203704, MAE 1.8964, the loop's answer from expressions.
5. Write tables.py: the risk table, the derived night column, the grouped rates.
6. Run it under pandas 2.1.4: night 0.3415, day 0.1651.
7. Write plots.py: the scatter and the line, saved as mango-fit.png.
8. Run it under Matplotlib 3.6.3: the line at 115 reads 11.3951, at 145 reads 17.5062.
9. Write verify.py: the grouped rates recomputed with the standard library alone.
10. Run it: the rates agree with the library's, printed.
11. Write the lesson's card, arrays-card.json, and run it: versions, hashes, and rates standing together.
12. Hash the state entire, the plot included.

On completion the instance holds the three scripts, the plot, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the named library versions, on this host, reproduce the series' hand arithmetic and that the grouped rates survive recomputation by code that shares nothing with the libraries.

It does not prove the libraries correct in general, or these versions current; it receipts what these versions did on this data. It does not prove the plot persuades anyone of anything; see the absent row.

## Assessment

1. What does broadcasting do in the centering act, stated plainly?

2. The vectorised slope equals Lesson 07's. Why is that equality the point of the act?

3. State the night and day flag rates and the counts they stand on.

4. The line is drawn to 115 and 145. What are those two readings, positionally?

5. Which act receipts the library versions, and why do the versions belong in the receipt at all?

6. The verification shares no code with the libraries. What would it mean if it had shared code, for the value of its agreement?
