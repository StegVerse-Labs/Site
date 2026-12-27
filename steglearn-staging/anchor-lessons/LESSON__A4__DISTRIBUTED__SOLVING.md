# Anchor Lesson 4: Distributed Solving

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is distributed solving (build W-10): the governed form with its values arriving as separate receipted submissions, held in separate custodies, so that no key is ever presented and no single act of presentation exists. Its record is three live forks: Fork D at anchor 121 terminating ALLOW at 134, Fork E at 135 terminating DENY at 148, and Fork F at 149 terminating FAIL_CLOSED at 158. Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 8975fb1fd654788ec5402b7d25fe45c41b3a56fd1a2b2c0718b4a3dfb7175418).

## What this lesson teaches

Segment value submissions as receipts, the terminal that reads only the record, the early-terminal refusal, and FAIL_CLOSED determinable from the closes alone over a partial submission set.

## Part 1 (free): reading

### No presentation act

In Lesson 3 the six keys were presented together and the solving happened in that act. Here each segment's value arrives on its own, as a SEGMENT_VALUE receipt on the chain, submitted from its own custody at its own time, in any order: Fork D's submissions stand at entries 128 to 133, in the order nonce, deny, failclosed, allow, notdeny, notallow, not the declaration order. No submission carries a key. A value is not a key: it is the iterated result, presented once, receipted, and thereafter read from the record like everything else. The terminal is then an act that reads only the record: it takes the submitted values from the chain, checks each against the commitment on the fork's face, derives exhaustion from the closes, and terminates. Nothing off the record enters the terminal, so any later reader recomputes the same terminal from the same record.

An early terminal is refused. Attempted after three of Fork D's six submissions, it returns DISTRIBUTED_SOLVING_INCOMPLETE and names the three segments not yet submitted, because the closes at that point do not determine exhaustion: the terminal waits on the complete set. A joint rejoin attempted on a distributed fork is likewise refused (REJOIN_SOLVING_FORM_DISTRIBUTED): the form declared at the fork is the only form that discharges it.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| Values arriving as individual receipts from separate custodies; the terminal reads only the record | Shares of a secret submitted to a combiner service that assembles and evaluates them |
| An early terminal refused, naming the unsubmitted segments, because exhaustion is not yet determined | A quorum check that reports how many shares are still outstanding |
| FAIL_CLOSED determinable from the closes alone over a partial set, the unsubmitted named | A timeout declaring failure when a deadline passes, the deadline a clock setting |
| Whether a custody submitted its value and nothing else alongside it: the record holds the submission and no entry that settles the custody's other acts (ABSENT_NAMED) | No counterpart: a combiner sees what arrives at it; it does not settle what else a share-holder did |

### The pieces, in words

Fork E terminates DENY at 148, naming its mismatched segment, in the same form as the joint case: distribution changes how values arrive, not what a mismatch is. Fork F is the lesson's sharpest case. It terminates FAIL_CLOSED at 158 over a partial submission set, naming four segments not_submitted: govF-deny, govF-notdeny, govF-nonce, and govF-failclosed. Exhaustion there is determinable from the closes alone: the submitted segments' work, read against the derived budget, already settles that the solving cannot complete, so the terminal does not wait for submissions that cannot change the outcome. The governor's segment is among the unsubmitted, and its absence is part of the determination, not a gap in it.

Custody separation is the form's reason to exist. In the joint form, whoever presents the keys holds, at that moment, everything. In the distributed form the values are dealt across custodies and arrive as receipts; there is no moment and no place where the whole set is presented by one hand. What the record gains is a submission per segment, each receipted, each recomputable; what it loses is nothing the terminal needed.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. Fork D's submissions arrived out of declaration order. Does order enter the terminal? Say what does enter it.

2. State what an early terminal returns, and the reason the form gives for refusing.

3. Fork F terminated over a partial set. Which four segments stand not_submitted, and why could the terminal proceed there but not in Fork D's early attempt?

4. What is the difference between a value and a key, in this form's terms?

5. What is gained, and what is lost, by removing the single presentation act?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.053 and 0.086 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 0.96 and 1.06 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: submissions as receipts, a terminal that reads the record, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, forks.txt (the three live distributed forks and Fork F's unsubmitted set), into the instance.
2. Name it: its SHA-256, which must read 8975fb1fd654788ec5402b7d25fe45c41b3a56fd1a2b2c0718b4a3dfb7175418.
3. Write distribute.py: values submitted one by one as SEGMENT_VALUE receipts on a miniature chain, an early terminal refused, then the terminal read from the chain alone.
4. Run it: submissions 6, early refusal naming three, terminal ALLOW, no key presented anywhere.
5. Write partial.py: the partial-set FAIL_CLOSED case, Fork F's form.
6. Run it: not_submitted named, four segments, disposition FAIL_CLOSED, determinable from the closes alone.
7. Write live.py: the three live forks read from the fixture.
8. Run it: D ALLOW at 134, E DENY at 148, F FAIL_CLOSED at 158.
9. Write verify.py: the submission count and the early-refusal form recounted.
10. Run it: recount 6, agreement printed.
11. Write the lesson's card, distributed-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's distributed miniature receipts each value separately, refuses an early terminal naming the missing segments, and terminates from the record alone; and that its partial-set case terminates FAIL_CLOSED naming the unsubmitted.

It does not prove the live custodies held only what they submitted; the record settles submissions, not custodies. It is demonstration scale, as the whole set is: three forks, one chain.

## Assessment

1. What does a SEGMENT_VALUE receipt carry, and what does it never carry?

2. State the early-terminal refusal and its reason, in the form's own terms.

3. Why could Fork F terminate over a partial set while Fork D's early terminal was refused?

4. From what does the distributed terminal read, and why does that make it recomputable by any reader?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
