# Lesson 18: Algebra and Functions

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the algebra under everything that follows: functions, equations, exponents, and logarithms, worked on a record you already hold, the mango stall's cleaned set of 18 days, SHA-256 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.

## What this lesson teaches

Equations, functions, exponents, and logarithms, in the roadmap's order, worked on the mango record: a function as a rule with a domain, a loss as a function of the fit, standardization as a change of units, and growth read in doubling periods. Every figure is recomputed in the workstation by exact fractions.

## Part 1 (free): reading

### Functions, and what a loss is

A function is a rule that takes an input from a stated set, its domain, and returns one output. Lesson 07's line is a function: price in, predicted kilograms out. Two disciplines ride on every function in this series. The first is position: inside the domain the record supports, the function is read between its evidence; outside it, the function is extended on its own shape. The second is that a function of the fit itself, the loss, is what fitting minimizes: mean absolute error and mean squared error are two different functions of the same line, and they do not have to agree about which line is best. On the cleaned set the fitted line's MAE is 1.8964 kg and its MSE is 4.7740, against the predict-the-mean baseline's 2.1790 and 6.8488; the worst single day, 2026-06-06, carries 0.1466 of the line's whole MSE, which is what squaring does: it lets one bad day speak louder than several ordinary ones.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A function stated as a rule over a named record, its domain the record's own range | A function in code, a formula evaluated wherever it is called |
| A prediction marked as inside or outside the record it was derived from | Interpolation and extrapolation, the same distinction in numerical work |
| A loss as a function of the fit, minimized at a crossing and receipted with its value | A loss function minimized by an optimizer, its value logged |
| A value outside the record: the record names the prediction's position and holds no entry that makes the outside value known (ABSENT_NAMED) | No counterpart: a runtime returns the extrapolated number with the same face as an interpolated one |

### The pieces, in words

Exponents and logarithms are one fact read in two directions. Two to the tenth is 1024; a quantity growing at 5 percent a period doubles in log(2)/log(1.05) periods, which is 14.2067: after 14 periods it stands at 1.9799 of itself, after 15 at 2.0789. Growth questions in this ecosystem are usually doubling questions: how many receipts until a chain is twice as long, how many periods until a cost doubles. The logarithm is the tool that answers them, and it is also the tool inside the logistic model of Lesson 26, where a probability is turned into a quantity that can grow without bound in both directions.

Standardization is algebra with a purpose: subtract the mean, divide by the spread, and a quantity is re-expressed in units of its own variation. The mango prices have mean 128.3333 and population standard deviation 7.0711. Refit the line against standardized price and the slope becomes 1.440403: one standard deviation of price, about 7.07 rupees, carries about 1.44 kg of predicted sales. The line is the same line; the units changed, and with them what the slope says at a glance. Lesson 20 will show a second reason to standardize: descent methods move badly on badly scaled axes.

An equation is a question: for which input does the function take a stated value. The fitted line reaches zero kilograms at a price of about 59.06, found by solving 0.203704 x price - 12.030864 = 0. Below that price the line predicts a negative amount of mangoes, which is the algebra announcing the edge of the model's sense. Solving is not a ritual; it is how a model's boundary is located and stated.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper and a calculator; the cleaned rows stand on the Data Analytics track page, bound at the cleaned set's hash. Nothing additional is presented, so under the series' boundary rule they are free.

1. Evaluate the line at three prices: 120, 130, and 140. You should get 12.41, 14.45, and 16.49 kg. State which of the three are interpolations.

2. Compute one day's two errors: for 2026-06-06 (price 130, actual 18 kg) the absolute error is 3.5493 and the squared error is 12.5978. State what squaring does to a day that is already the worst.

3. Solve the equation: at what price does the line predict exactly 15 kg? Divide carefully and state whether the answer sits inside the fitted range.

4. Doubling: at 5 percent growth a period, use the two powers 1.05^14 = 1.9799 and 1.05^15 = 2.0789 to bracket the doubling time, then state the logarithm's exact answer, 14.2067 periods.

5. Standardize one price: convert 140 to its z-score against mean 128.3333 and standard deviation 7.0711. You should get about 1.65. State what the z-score's unit is.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.327 and 0.478 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 2.74 and 3.35 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set into the instance, byte for byte.
2. Name it: its SHA-256, which must read 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
3. Write funcs.py: the line as a function, its errors, and both loss functions, MAE and MSE, for the line and for the baseline.
4. Run it: line MAE 1.8964, MSE 4.7740; baseline MAE 2.1790, MSE 6.8488.
5. Write growth.py: powers, the doubling bracket, and the logarithm's answer.
6. Run it: 2^10 = 1024; doubling at 5 percent in 14.2067 periods.
7. Write loss.py: the loss as a function of the fit, the worst day's share of the MSE, and the slope refit on standardized price, 1.440403.
8. Run it.
9. Write verify.py: the whole lesson recomputed in exact fractions.
10. Run it: exact slope 11/54, exact MAE 1.8964, agreement printed.
11. Write the lesson's card, algebra-card.json, and run it: the figures standing with the dataset's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the three scripts, the verification, and the card, every figure derived from the hash-bound rows. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the algebra of the series' first fit (functions, losses, growth, standardization) recomputes exactly, in fractions, from the hash-bound rows, and that the two loss functions' different treatment of one bad day is a property of the functions, visible in the numbers.

It does not prove that either loss is the right one for any purpose; that is a decision a loss is chosen under, not a fact algebra supplies. It does not prove anything about prices outside 120 to 140.

## Assessment

1. A prediction at price 160 is what kind of act, and what exactly is the figure it returns?

2. The worst day carries 0.1466 of the line's MSE but a much smaller share of its MAE. Which property of squaring produces that, in your own words?

3. State the doubling time at 5 percent growth and the two powers that bracket it.

4. The slope is 0.203704 on raw price and 1.440403 on standardized price. Is it the same line? Say what changed.

5. In the workstation run, which act's receipt carries the dataset's hash, and what does that hash let any later reader do?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
