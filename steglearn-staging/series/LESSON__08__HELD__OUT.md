# Lesson 08: The Held-Out Days

StegLearn pay-as-you-go series, Path A Phase 2 (Mathematics, Data
and Machine Learning), Lesson 08, and the second lesson of the
machine learning line. Lesson 07 fitted a line to the mango stall
dataset of the StegLearn Data Analytics track, collected at
SHA-256
5e0c727c6ade55405bd2185b8d047dd0d9ee6269b2aedcdf7029acc4495131bc
and cleaned at SHA-256
7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba,
and stated its verdict in the bench's discipline: on the training
rows, the line's mean absolute error 1.8964 kg beats the naive
baseline's 2.1790 kg. Lesson 07 also stated, on its face, what its
verdict did not carry: the errors receipted were training errors
over the fitted rows, no held-out day stood in the lesson, and a
claim about unseen data would need evidence its chain did not
carry. This lesson produces that evidence. It is not the evidence
the line's friends would have ordered, and the lesson teaches
from the result it actually gets.

## The split, stated on its face

The split rule is chronological, and it is fixed before any fit
in this lesson is run: sort the 18 cleaned rows by date; the 12
earliest days are the training set; the 6 latest days are the
held-out set. The claim this lesson tests is about later, unseen
days, so the held-out days must be later days, not a shuffled
sample of the same days the line was fitted on.

- Training set: 2026-06-01, 2026-06-02, 2026-06-03, 2026-06-04,
  2026-06-05, 2026-06-06, 2026-06-07, 2026-06-08, 2026-06-09,
  2026-06-11, 2026-06-12, 2026-06-14. Twelve rows. Written in the
  cleaned set's own serialization (the same header line, the same
  pipe-separated rows in date order, joined by newlines, no
  trailing newline), its SHA-256 is
  9012424700783b201bd170d48c27b3d9310929f38ad0c473b2cbcc6eeca2de9a.
- Held-out set: 2026-06-15, 2026-06-17, 2026-06-18, 2026-06-19,
  2026-06-20, 2026-06-21. Six rows. In the same serialization, its
  SHA-256 is
  1b2ae1ca2635bc41838bdeccbcbe43371f00f65ca60a7de44562f231cf576e62.

The two sets are disjoint and together they are the cleaned set;
each is named by its own hash, so a split that differed by one
row would be a different split with different names, and the
verdict below binds to these two hashes and no others. The fit in
this lesson reads the training set only. The held-out set is read
once, by the scoring act, after the fit stands receipted. The
baseline is the training set's mean, 13.5417 kg, predicted for
every held-out day: the baseline, like the line, is built from
training data only, so the contest on the held-out days is fair.

## What this lesson teaches

A training error grades how well a line describes the rows it was
fitted on. It cannot grade prediction, because the fit already
spent those rows choosing its numbers: least squares picked the
line that makes the training errors small, so small training
errors are partly the method keeping its own promise. A claim
about unseen data needs days the fit never read, scored after the
fit stands, against a baseline built without those days either.
That is a held-out evaluation, and its discipline is the whole
lesson: the split stated before the fit, each set named by its
hash, the fit reading one set only, the score read off the other,
and the verdict receipted in the same form whether the model wins
or loses. A receipt is not a verdict in the model's favor; it is
the record of the outcome, and an outcome the model loses is
receipted in exactly the words a win would be.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### A held-out set is evidence the fit never read

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| The split | A random shuffle in a notebook, seeded or not as the author remembered, described in prose if it is described at all. Rerun the notebook and a different split, a different fit, and a different score can stand under the same reported number. | The split is a stated rule over a hash-bound set, and each side of it is named by its own content hash. The fit receipt binds to the training hash; the scoring receipt binds to the held-out hash; a split that differed by one row is a different evaluation with different names, and the chain shows which one stood. |
| Training error | The headline number. A model card quotes the error on the data it was trained on as if it graded the model's future, and nothing on the card says the fit chose its numbers to make exactly that number small. | Training error is named as training error wherever it stands: a description of the fitted record, receipted as such, and never quoted as a prediction grade. In this lesson it stands at 1.8225 kg for the train-only line, beside the held-out figure it cannot substitute for. |
| Held-out error | Computed when a deadline allows, on a test set whose boundary with the training data lives in the author's memory. A disappointing test score can be quietly replaced by retraining on more of the data and reporting the new training number instead. | The held-out score is a receipted act that runs after the fit receipt stands, reading a set the fit never read, and its verdict stands in the chain in the same form win or lose. Retraining on the held-out days would be a new fit with a new training hash, visible as exactly that; the old verdict is not edited away. |
| Leakage | Test rows leak into training through a shared spreadsheet, a deduplication pass, or a feature computed over the whole file, and the leak is discovered, if ever, by a reader's suspicion. | Leakage is a disagreement between receipts: if a held-out row stood in the training set, the two set hashes and the cleaned set's hash would not reconcile, and the split act's own receipt names both sets. The check is arithmetic over named hashes, not trust in the author's care. |
| A losing verdict | Softened, reframed, or unpublished. The report says the model shows promise, quotes the training margin, and the held-out loss travels no further than the author's notebook. | The verdict is part of the record in the same words either way: BEATS_BASELINE or DOES_NOT_BEAT_BASELINE, with both error figures receipted beside it. In this lesson the verdict is DOES_NOT_BEAT_BASELINE, and it stands on the lesson's face, because the receipt is the outcome and the outcome is what the lesson teaches from. |
| Why the held-out days missed | Post-hoc storytelling: the write-up names a cause, a heat wave, a festival, a supply change, with the same confidence as its measured figures, and the story travels with the model. | ABSENT_NAMED. The record receipts that the line missed the held-out days, and by how much, day by day. Why those days sold what they sold stands absent from the chain: no receipt in it names a cause, and the absence is named wherever the miss is quoted. The confound stands on the face instead: through June the price and the calendar rose together, and the chronological split puts the highest prices in the held-out set, so the record cannot separate what the later days changed. |

### The pieces, in words

- The train-only fit, by the least squares method of Lesson 07,
  over the twelve training rows: the mean price is 124.1667 and
  the mean kilograms 13.5417. The sum of products is 62.9167; the
  sum of squared price distances is 191.6667. The slope is the
  first divided by the second: 0.328261. The intercept places the
  line through the training means: 13.5417 - 0.328261 x 124.1667
  = -27.217391. So the fitted rule reads: predicted kilograms =
  0.328261 x price - 27.217391. Note what fitting on twelve days
  instead of eighteen did to the line: it is steeper than Lesson
  07's full-data line (slope 0.203704, intercept -12.030864),
  because the early June days it read rose faster, price against
  kilograms, than the month as a whole did. A fit is a function
  of the exact rows it read, which is why the rows stand named
  by hash.
- On its own training rows this line earns a familiar looking
  verdict: its training error is 1.8225 kg against the training
  baseline's 2.0486 kg, a margin of 0.2261 kg a day in the line's
  favor. That is the same shape of result Lesson 07 receipted,
  and it is worth exactly what Lesson 07 said it was worth: the
  line describes the twelve days it was fitted on better than
  their mean does. Nothing about the six later days follows from
  it. That is the point the held-out set exists to make, and
  this record makes it the hard way.
- Scored on the held-out days, the line errs by 2.6486 kg a day.
  The baseline, the training mean of 13.5417 kg predicted for
  every held-out day, errs by 2.4028 kg a day. The margin is
  -0.2458 kg a day: on the days it never read, the line does
  worse than predicting the training mean and ignoring price
  entirely. The verdict, in the form Lesson 07 established,
  is DOES_NOT_BEAT_BASELINE, stated on the held-out data, by
  this much. Read the per-day table before reaching for a moral:
  the line's worst misses are 2026-06-17 and 2026-06-18, where
  it predicts 17.0978 kg and the stall sold 12 and 13 kg; its
  best held-out day is 2026-06-20, predicted 18.7391 against
  19.5 sold. The misses are not noise around a good line; at
  the held-out prices the line's steep slope overshoots, which
  is what a slope fitted on a rising early month does when the
  later days stop rising at the same rate.
- Position sharpens the reading. The training prices run from
  120 to 130, so five of the six held-out days, every day at
  price 135 or 140, are extrapolations: the line read past its
  own evidence, on the days the evaluation most cares about.
  Only 2026-06-15, at price 130, is an interpolation, and it is
  the line's best held-out day bar one (error 0.9565 kg). The
  chronological split makes the price and calendar confound of
  Lesson 07 sharper, not softer: the held-out days are the
  latest days and the highest-price days at once, so this
  evaluation cannot separate the line failing on later days
  from the line failing at higher prices. Both readings stand
  on the same six rows, and the record holds nothing that
  separates them. Naming that is not a weakness of the lesson.
  It is the lesson, second verse.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper
and a calculator; the cleaned rows stand on the Data Analytics
track page, bound at the cleaned set's hash. Nothing additional is
presented, so under the series' boundary rule they are free, and
they are the same computations the workstation part receipts.

1. Verify the split by hand: list the 18 cleaned dates in order,
   mark the first 12 as training and the last 6 as held out, and
   confirm the two sets share no date and together cover all 18.
   State why the split rule had to be fixed before the fit ran,
   and what a split chosen after seeing the scores would be
   worth.
2. Recompute the train-only fit: from the 12 training rows, the
   mean price 124.1667, the mean kilograms 13.5417, the sum of
   products 62.9167, the sum of squared price distances
   191.6667, the slope 0.328261, and the intercept -27.217391.
   State which rows this fit read, and which it did not.
3. Score the held-out days one by one: predict each held-out day
   from the line (15.4565, 17.0978, 17.0978, 18.7391, 18.7391,
   18.7391 kg), take each day's absolute error (0.9565, 5.0978,
   4.0978, 3.7391, 0.7609, 1.2391), and average them. You should
   land at 2.6486 kg. State what makes these errors a different
   kind of evidence from the training errors of Lesson 07.
4. Run the held-out baseline by hand: predict the training mean,
   13.5417 kg, for every held-out day, average the absolute
   errors, and land at 2.4028 kg. Then state the verdict in its
   full form: what lost, to what, on what data, by how much.
5. Mark position and name the confound: which held-out days are
   extrapolations past the training price range of 120 to 130,
   and what rose together through June so that this evaluation
   cannot separate failing on later days from failing at higher
   prices. State what data, that this log does not hold, would
   separate them.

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
(14 receipts standing) measured 68 to 76 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.16 to 0.17 s
(stegvm/ML08__MEASUREMENTS.md, measured 2026-12-16). The production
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
3. Write the cleaned set: the 18 rows the split will divide,
   exactly the canonical text the track's Clean bench issued.
4. Hash the cleaned set: the split's binding, at 7c677837. Every
   later figure in this lesson is a computation over a subset of
   the set this hash names, and no other.
5. Write split.py and run it: the split act. It sorts the cleaned
   rows by date, writes the training set (the 12 earliest days)
   and the held-out set (the 6 latest days) in the cleaned set's
   own serialization, and prints the rule, both row counts, both
   date ranges, and both set hashes: train 90124247, held-out
   1b2ae1ca.
6. Hash both split sets: the two names the rest of the lesson
   binds to, standing in the record side by side.
7. Write fit_train.py and run it: the least squares fit in plain
   Python, reading the training set only. The figures stand in
   the receipt: 12 rows, the training hash it read, mean price
   124.1667, mean kilograms 13.5417, sum of products 62.9167,
   sum of squares 191.6667, slope 0.328261, intercept
   -27.217391. The held-out set stands in the instance, unread
   by this act; the receipt's manifest shows the fit read the
   training file, and the scoring has not yet run.
8. Write score_holdout.py: the scoring act, which refits on the
   training set and scores on the held-out set only.
9. Run the scoring: the verdict figures stand: held-out rows 6,
   baseline value 13.5417 kg, held-out model error 2.6486 kg,
   held-out baseline error 2.4028 kg, margin -0.2458 kg, and the
   verdict in words, DOES_NOT_BEAT_BASELINE.
10. Write table.py and run it: the per-day held-out table, each
    day's prediction, absolute error, baseline absolute error,
    and position marking, INTERPOLATION for 2026-06-15 and
    EXTRAPOLATION for the five later, higher-price days.
11. Write card.py and run it: holdout-card.json issues, the
    held-out card: all four dataset hashes, the split rule, both
    date lists, the train-only parameters, both training error
    figures, both held-out error figures, the margin, and the
    verdict, standing together in one file.
12. Name the fitted and scored state: the five scripts, the card,
    and both split sets hashed in one act, so the whole state
    stands named by content.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson. Note what replay
carries here: the scripts, both split sets, and the card stand in
the manifest as the files they are, so a new instance materializes
the fitted and scored state entire, and re-running the fit and the
scoring on the restored sets recomputes the identical held-out
figures, verdict included, because the record, not the instance,
was the state all along.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; that the fit receipted read the training set named at
90124247 and the scoring receipted read the held-out set named at
1b2ae1ca, two disjoint subsets of the cleaned set named at
7c677837; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the line predicts anything beyond
these six held-out days. The held-out error is an error over six
June days of one stall, still inside the same month and the same
record the training days came from; it does not prove performance
on July, on any other stall, or in any other season, and it does
not prove the negation either, that no line could predict this
stall. It does not prove that price causes kilograms, or that it
does not: the confound stands named on the lesson's face, the
chronological split makes it sharper because the held-out days
are the highest-price days, and no receipt in the chain receipts
a cause in either direction. It does not prove the training mean
is a good predictor in general, only that on these six days it
erred less than this line did. It does not prove least squares
is the wrong form for this stall, only that this fit, by this
method, over this training hash, loses to this baseline on this
held-out hash by this margin. It does not prove the learner
understands held-out evaluation: the receipts prove performance,
not comprehension; the assessment below is where comprehension is
presented, and graded validation of it is the separate $0.50 act.
It does not prove the staging prototype is the production
workstation: the prototype's instance is an isolated directory on
one host, and the production provisioning is a named remainder.

## Assessment

1. State the mapping for the split: what names each side of the
   split in the traditional form, what names each side in the
   StegArchitecture form, and what a one-row change to the
   held-out set does to the evaluation's standing in each form.
2. Which row of the table records an absence instead of a mapping,
   and what exactly does the chain receipt about the held-out
   misses, where the absent thing would have stood?
3. In the workstation, suppose a learner moves one held-out row
   into the training file after act 7 and re-runs fit_train.py.
   From the form: which receipts no longer agree with each other,
   and what does the disagreement establish, without anyone
   inspecting the learner's honesty?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The held-out card's hash stands in the twelfth act.
   What does that hash name, what would a different held-out
   margin on a grader's recompute establish, and under whose
   Node ID do the acts stand attributed?
6. State this lesson's verdict in its own discipline: what lost,
   to what, on what data, by how much, and then state two claims
   about the stall that the verdict does not entitle anyone to
   make, naming the confound in one of them.
