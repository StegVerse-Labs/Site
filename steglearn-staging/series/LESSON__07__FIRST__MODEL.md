# Lesson 07: Your First Model

StegLearn pay-as-you-go series, Path A Phase 2 (Mathematics, Data
and Machine Learning), Lesson 07, and the first lesson of the
machine learning line. Phase 2 begins with the smallest honest
model there is, fitted against a record the learner already holds:
the mango stall dataset of the StegLearn Data Analytics track,
collected there at SHA-256
5e0c727c6ade55405bd2185b8d047dd0d9ee6269b2aedcdf7029acc4495131bc
and cleaned there at SHA-256
7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
On that track's Predict bench the fit already stands performed in
the open: slope 0.2037, intercept -12.0309, the model's mean
absolute error 1.90 kg against the naive baseline's 2.18 kg. This
lesson teaches what those numbers are, and then has the learner
produce them, receipted.

## What this lesson teaches

A model is a rule with numbers in it, and the numbers are chosen by
fitting the rule to a record by a stated method. The discipline is
everything around that sentence: the record named exactly, by its
hash; the method stated, so the fit recomputes; the fit measured
against the baseline it must beat, both figures standing; a
prediction marked with its position, inside the evidence or outside
it; and the confound named on the face, because a fit receipts that
two quantities moved together and never why.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### A model is a fit against a record

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| The dataset | A file on a disk, named by its filename and edited in place. A training run reads whatever stands in the file at run time, and two runs a week apart may fit two different datasets under one name. | The set is named by its content hash. The fit binds to that hash in its own receipt, so the exact bytes the model was fitted on stand named, and a set that differs by one value is a different set with a different name. |
| Training | Run the script; the figures print, scroll away, and live in a terminal or a notebook if they live anywhere. Rerun it after any change and the new figures replace the old with no record of the difference. | The training run is a receipted act. Its figures stand in the receipt, bound to the dataset hash they were fitted from, and a replay of the same record recomputes the identical figures, because nothing the fit read stood outside the record. |
| The model | An artifact file saved by the training process, versioned by filename and by hope. What data made it, and against what it was scored, is a comment in the training script if it is anywhere at all. | The model is a card in the record: its parameters, the hash of the set it was fitted on, and both error figures stand together, and the card itself is named by its content hash. A new instance restores the card as folded state; the model is what the record says it is. |
| The baseline | Often skipped entirely. When it appears, it is a number in a report the model file does not name, and a model that loses to it can still be shipped in silence. | The baseline is part of the verdict. A fit stands only against the named baseline it must beat, both error figures receipted side by side; a fit that does not beat its baseline receipts that it does not, in so many words, and the receipt is the outcome either way. |
| A prediction | A function call against the artifact. The answer comes back bare: a number, with nothing about where it stands relative to the data the model was fitted on. | A prediction is an act naming its input, its output, and its position: inside the observed range of the fitted data, or outside it, marked on the act itself. An extrapolation is never dressed as an interpolation, and a prediction the line cannot support sanely, a negative amount of mangoes, is noted on the act that produced it. |
| A causal claim | Slides and summaries routinely say price drives sales on the strength of a fit, and the sentence travels with the model wherever the model is quoted. | ABSENT_NAMED. The record has no entry that receipts a cause. The fit receipts that two quantities moved together, and by how much; why they moved stands absent from the chain, and the absence is named wherever the fit is quoted. In this lesson the confound stands on the face: through June the price and the calendar rose together, so the line cannot say which of the two the kilograms followed. |

### The pieces, in words

- A model, at this size, is a rule with numbers in it that were
  chosen by fitting the rule to a record. The rule here is a line:
  predicted kilograms = slope x price + intercept. Fitting means
  choosing the slope and intercept by a stated method, and the
  method here is least squares: among all lines, take the one
  whose squared errors against the recorded days sum smallest. An
  error is the distance between what the line says for a day and
  what the stall actually sold that day; squaring keeps over and
  under from cancelling, and punishes one large miss more than
  several small ones.
- The arithmetic, on the cleaned set of 18 days, is short enough
  to hold whole. The mean price is 128.33 and the mean kilograms
  14.11. The sum of products, each day's price distance from its
  mean times its kilograms distance from its mean, is 183.33; the
  sum of squared price distances is 900. The slope is the first
  divided by the second: 0.2037. The intercept places the line
  through the means: 14.11 - 0.2037 x 128.33 = -12.0309. So the
  fitted rule reads: predicted kilograms = 0.2037 x price -
  12.0309. Every one of those figures is a named computation over
  the hash-bound cleaned rows, and the Predict bench on the data
  track shows the same arithmetic with every row's fitted value
  and error tabulated.
- A fit is meaningless until it is measured against the rule it
  must beat, and the baseline here is the naive one: predict the
  mean, 14.11 kg, for every day, ignoring price entirely. Scored
  by mean absolute error, the average distance between prediction
  and actual, the baseline errs by 2.18 kg a day. The line errs
  by 1.90 kg a day. On these training rows the line beats the
  baseline by 0.28 kg a day: that margin, and nothing grander, is
  what the fit has earned. The errors are training errors,
  measured on the same rows the line was fitted to; they say the
  line describes this record better than the mean does. They do
  not say the line will predict July, and this lesson's verdict
  is stated in exactly the bench's discipline: beats the baseline,
  on this data, by this much.
- Two more disciplines ride on every prediction. Position: the
  fitted prices run from 120 to 140, so a prediction at a price
  inside that range is interpolation, the line read between its
  own evidence, and a prediction outside it is extrapolation, the
  line extended on its own shape past anything it was fitted on;
  at 160 the line says 20.56 kg, and that figure is the shape
  extended, not a reading of the stall. And sanity: the line
  crosses zero at a price of about 59, so below that it predicts
  a negative amount of mangoes, which is the line announcing the
  edge of its own sense. The confound stands over all of it:
  price and the calendar rose together through June, so this
  record, by itself, cannot separate what price did from what
  the season did. Naming that is not a weakness of the lesson.
  It is the lesson.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper
and a calculator; the cleaned rows stand on the Data Analytics
track page, bound at the cleaned set's hash. Nothing additional is
presented, so under the series' boundary rule they are free, and
they are the same computations the workstation part receipts.

1. Recompute the means: add the 18 prices and divide by 18; add
   the 18 kilograms and divide by 18. State what a mean
   summarizes, and what it throws away.
2. Run the baseline by hand: predict 14.11 kg for every day, take
   each day's absolute error, and average them. You should land
   at 2.18 kg. State what the baseline knows about price, which
   is nothing, and why a model must beat it to earn its keep.
3. Check the line on two days: for 2026-06-06 (price 130, actual
   18 kg) the line says 14.45 kg, an error of 3.55; for
   2026-06-11 (price 120, actual 9.5 kg) it says 12.41 kg, an
   error of 2.91. Verify both, and state what an error is a
   distance between.
4. Predict and mark position: at price 135 the line says 15.47
   kg; at price 160 it says 20.56 kg. State which is
   interpolation and which extrapolation, and what the second
   figure actually is.
5. Name the confound in your own words: what rose together in
   June, what the fit cannot separate because of it, and what
   data, that this log does not hold, would separate them.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your Node
ID: an additional resource, presented for this lesson. Under the
boundary rule, as free as it can be up to the point where additional
resources must be presented for the lesson, the payment stands here,
inside the lesson, at the act that needs the resource, with its cost
stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts, teardown.
  14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the workstation
  acts and issues the completion receipt. 1 full evaluation at
  0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain length
(14 receipts standing) measured 67 to 70 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.14 to 0.15 s
(stegvm/ML__MEASUREMENTS.md, measured 2026-12-16). The production
term converts measured machine time at the provisioner's metered
rate when the production provisioner stands; in this staging bundle
the term is carried as measured, with its measurement named, and is
not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus the
measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing StegLearn
validation act (graded validation of the lesson's receipts) is
priced at $0.50, as it is across StegLearn. It is not part of this
lesson's gate; it is named here so the stack hides nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is the
determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived only
in the instance.

The twelve receipted command acts:

1. Write the collected set exactly as collected, mess included,
   and count its lines: the provenance the fit descends from,
   standing in the instance as it stood on the track.
2. Hash the collected set: the anchor stands in the record at
   5e0c727c, the hash the track's Collect bench issued.
3. Write the cleaned set: the 18 rows the fit will read, exactly
   the canonical text the track's Clean bench issued.
4. Hash the cleaned set: the fit's binding, at 7c677837. Every
   later figure in this lesson is a computation over the set this
   hash names, and no other.
5. Write fit.py: the least squares fit in plain Python, no
   dependencies, reading the cleaned set and printing its figures.
6. Run the fit: the figures stand in the receipt: 18 rows, the
   dataset hash it read, mean price 128.3333, mean kilograms
   14.1111, sum of products 183.3333, sum of squares 900, slope
   0.203704, intercept -12.030864. The bench's rounded figures,
   produced here by your own act, under your Node ID.
7. Write score.py: the scoring act, which refits and scores.
8. Run the scoring: the verdict figures stand: model error
   1.8964 kg, baseline error 2.1790 kg, margin 0.2826 kg, and the
   verdict in words, BEATS_BASELINE.
9. Write predict.py and run it at price 130: 14.4506 kg, marked
   INTERPOLATION, the observed range named beside it.
10. Run predict.py at price 160: 20.5617 kg, marked EXTRAPOLATION.
    The same script, the same line; the position marking is the
    difference, and it stands on the act.
11. Write card.py and run it: model.json issues, the model card:
    both dataset hashes, the slope and intercept, both error
    figures, the observed range, standing together in one file.
12. Name the trained state: the three scripts, the card, and the
    cleaned set hashed in one act, so the whole trained state
    stands named by content.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson. Note what replay
carries here: the scripts and the model card stand in the manifest
as the files they are, so a new instance materializes the trained
state entire, and re-running the fit on the restored set recomputes
the identical slope and intercept, because the record, not the
instance, was the state all along.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the model predicts anything beyond this
record. The errors receipted are training errors over the fitted
rows; no held-out day stands in this lesson, and a claim about July
would need evidence this chain does not carry. It does not prove
that price causes kilograms: the confound stands named on the
lesson's face and no receipt in the chain receipts a cause. It does
not prove least squares is the right form for this stall, only that
this fit, by this method, over this hash-bound set, beats this
baseline by this margin. It does not prove the learner understands
fitting: the receipts prove performance, not comprehension; the
assessment below is where comprehension is presented, and graded
validation of it is the separate $0.50 act. It does not prove the
staging prototype is the production workstation: the prototype's
instance is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for the dataset: what names a dataset in the
   traditional form, what names it in the StegArchitecture form,
   and what happens to the fit's standing in each form when one
   value in the set changes.
2. Which row of the table records an absence instead of a mapping,
   and what exactly does the chain receipt about the fitted line,
   where the absent thing would have stood?
3. In the workstation, suppose a learner edits one cleaned row
   after act 6 and re-runs fit.py. From the form: which receipts
   no longer agree with each other, and what does the disagreement
   establish, without anyone inspecting the learner's honesty?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The model card's hash stands in the twelfth act. What
   does that hash name, what would a different slope on a grader's
   recompute establish, and under whose Node ID do the acts stand
   attributed?
6. State this lesson's verdict in its own discipline: what the
   line beat, on what data, by how much, and then state two
   claims about the stall that the verdict does not entitle
   anyone to make, naming the confound in one of them.
