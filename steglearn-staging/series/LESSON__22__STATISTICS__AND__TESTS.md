# Lesson 22: Statistics: Means, Spread, and Tests

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is statistics: mean, variance, sampling, confidence intervals, and hypothesis tests, in the roadmap's order. Its data is the cleaned mango set, SHA-256 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba, eighteen days standing in for every question the stall's June raises.

## What this lesson teaches

Mean, variance, sampling, confidence intervals, and hypothesis tests, over the mango record: a bootstrap interval built by resampling the rows, and a permutation test whose honest answer is that the record shows no difference, stated as a result and not as a failure.

## Part 1 (free): reading

### Summaries, and what they throw away

The cleaned kilograms have mean 14.1111 and median 13.7500; the two differ because the distribution leans. Variance comes in two honest forms: dividing the squared deviations by the count gives the population variance 6.8488 (a description of these 18 days), and dividing by one less gives the sample variance 7.2516, standard deviation 2.6929 (an estimate aimed at the days not in the record). The range runs 9.5 to 19.5. A summary is a compression with a stated loss: the mean throws away the shape, the median throws away the magnitudes, and naming what each throws away is part of quoting either.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A summary computed over a named record and receipted with the record's hash | A statistics call over a dataframe held in memory |
| An interval derived by resampling the record itself, the resampling seeded and receipted | A bootstrap in a notebook, the same construction |
| A test whose result, including a null result, stands as a determination with its p-value | A significance test reported in a paper or a dashboard |
| The population itself: the record holds 18 days and every statement about all days is derived, never contained (ABSENT_NAMED) | No counterpart: a runtime summarizes the sample it is handed; the population is not in its memory either |

### The pieces, in words

A confidence interval answers: if this record is a sample, where does the quantity plausibly stand. The bootstrap builds the answer from the record alone: resample 18 days with replacement, take the mean, repeat 2000 times at seed 42, and read the middle 95 percent of the resampled means: [12.9444, 15.3889]. The interval is a property of the resampling, receipted with its seed; another seed moves its edges slightly, and that wobble is itself part of the honest statement.

A hypothesis test asks a narrower question and must be allowed to answer no. Split the record into its first and second halves by file order: means 13.7222 and 14.5000, an observed difference of 0.7778 kg. Shuffle the halves' labels 5000 times at seed 7 and count how often a shuffled difference is at least that large: 2877 times, p = 0.5754. Under the stated rule, this record shows no evidence that the halves differ. That is a result, receipted like any other; a test that cannot say no is not a test, and a lesson that hides its null results teaches its readers to hide theirs.

Sampling is the quiet assumption under both constructions: the 18 days are treated as drawn from the stall's season. They were not drawn at random; they are consecutive. The lesson states the assumption because the interval and the p-value inherit it, and a figure is only ever as good as the assumption standing under it, named.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper and a calculator. Nothing additional is presented, so under the series' boundary rule they are free.

1. The first three days sold 12.5, 14, and 11.5 kg. Compute their mean and median by hand and state which is larger, and why.

2. For those three days, compute the population variance and the sample variance, and state what each is aimed at.

3. The bootstrap interval is [12.9444, 15.3889]. Does it contain the sample mean 14.1111? State what the interval is a statement about.

4. The permutation test returns p = 0.5754. State in one sentence what was counted 2877 times, and what conclusion the lesson draws.

5. Name the sampling assumption under both constructions and one way the record violates its letter.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.138 and 0.154 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.53 and 1.64 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set into the instance, byte for byte.
2. Name it: its SHA-256, which must read 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
3. Write stats.py: mean, median, both variances, the range.
4. Run it: mean 14.1111, sample standard deviation 2.6929.
5. Write boot.py: 2000 resamples at seed 42 and the interval they draw.
6. Run it: [12.9444, 15.3889].
7. Write perm.py: the halves, the observed difference, 5000 shuffles at seed 7.
8. Run it: 2877 as extreme, p = 0.5754, no evidence of a difference.
9. Write verify.py: every summary recomputed through the statistics module, a second implementation.
10. Run it: agreement printed.
11. Write the lesson's card, statistics-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the summaries, the interval, and the test recompute from the hash-bound rows at their stated seeds, by two implementations, and that the permutation test's null result is a receipted determination, not an absence of one.

It does not prove that the halves truly do not differ; it proves this record does not show it. It does not prove the interval covers the season's mean; it states the resampling construction that produced it.

## Assessment

1. Mean 14.1111, median 13.7500: what makes them differ, and what does each throw away?

2. State the two variances and what each is aimed at.

3. How was the interval [12.9444, 15.3889] built, and what moves its edges?

4. p = 0.5754: what was counted, and what does the lesson conclude, exactly?

5. Which workstation act receipts the bootstrap's seed, and why does the seed belong in the receipt?

6. The population is this lesson's ABSENT_NAMED row. State what the record holds instead, and under what assumption the record speaks about the population at all.
