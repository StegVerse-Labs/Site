# Anchor Lesson 1: Fork and Rejoin

This lesson stands in the StegLearn anchor lessons, the set derived from the anchor chain builds. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the fork-join form (build W-8): one anchored receipt that generates two or more segments, segment closes that carry the fork's hash as their generation reference, and one rejoin whose digest is recomputed from exactly the declared closes. Its record is the live specimen at anchor entries 81 to 84: fork at 81, closes at 82 and 83, rejoin at 84, the whole chain replaying MATCH. Nothing in this lesson touches any system but your own instance; the live chain is read, never written. The workstation fixture is written and hash-named inside the instance (SHA-256 30558fee52bfe8ebece0d6b3afb26aad8364f2d2712901c18f34ac3060c942f6).

## What this lesson teaches

The fork, the generation reference on each close, and the rejoin digest: how one act becomes several segments and becomes one act again, with no partial rejoin.

## Part 1 (free): reading

### One receipt, several segments

A segment fork is an anchored receipt that declares two or more named segments. A fork of one segment is refused at the door (FORK_SEGMENT_COUNT_LT_2): a single segment needs no fork, and the form refuses to pretend otherwise. Each segment then closes on its own, and its close carries generation_ref, the fork's hash, naming the receipt that generated it. The close's back reference is that pin: a forked act carries its pin at its head by construction, not by a later cross-reference someone must trust.

The rejoin is one anchored receipt whose digest is SHA-256 of the canonical form of the fork reference and the declared closes, in declaration order. It is recomputed from the closes alone: a reader holding only the closes and the fork recomputes the digest and compares. There is no partial rejoin. A rejoin attempted while a declared segment stands unclosed is refused (REJOIN_SEGMENT_UNCLOSED) and the refusal names the missing segment. A second rejoin of the same fork is refused (REJOIN_ALREADY_ANCHORED); the first terminal stands. Six refusal cases were receipted in the specimen run, on the refusals chain, where refusals live.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A fork declaring its segments on its face, closes carrying the fork's hash as generation_ref | A task split into subtasks tracked in a project tool, the linkage held by the tool |
| A rejoin digest recomputed from exactly the declared closes, no partial rejoin admitted | A merge that requires all branches present before it will run |
| A refusal receipted on its own chain, naming the missing segment | An error log entry for a failed merge, kept by the same system that failed |
| Whether a segment that never closes was abandoned or is still in flight: the record holds the fork and no close, and no entry that settles which (ABSENT_NAMED) | No counterpart: a tracker shows a stale task; it does not settle abandonment either |

### The pieces, in words

The live specimen is small enough to hold entire: entry 81 declares seg-a and seg-b; entry 82 closes seg-a with digest a7db834a...; entry 83 closes seg-b with digest e502fcb0...; entry 84 is the rejoin, digest 70b01441.... The fork's own digest is b73b59bb.... After the rejoin the specimen act was dissolved: the segments were ephemeral, born by the act that needed them and closed by their anchors, and between the closes nothing needed to exist. That ephemerality is the point of the form. A segment is the unit of build, of anchoring, and of examination.

Declaration order matters and is stated, not sorted away: the rejoin digest folds the closes in the order the fork declared them, so two forks declaring the same segments in different orders are different forks with different rejoins. The form's discipline is that everything the rejoin depends on is on the fork's face or in the closes it names; nothing is carried in a process, a memory, or a message between lanes.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State, in one sentence, what generation_ref on a close names, and what a reader can check with it.

2. A fork declares seg-a, seg-b, seg-c. Closes stand for seg-a and seg-c. What does a rejoin attempt return, and what does it name?

3. Why is a one-segment fork refused rather than issued as a trivial case?

4. The rejoin digest folds closes in declaration order. Two forks declare the same segments in opposite orders. Are their rejoin digests the same? Say why.

5. After the live specimen's rejoin, the act was dissolved. What, exactly, remains on the record?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.052 and 0.055 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 0.94 and 1.00 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: a fork, two closes, one rejoin, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, fork.txt (the live specimen's seqs and digests), into the instance.
2. Name it: its SHA-256, which must read 30558fee52bfe8ebece0d6b3afb26aad8364f2d2712901c18f34ac3060c942f6.
3. Write forkjoin.py: a miniature chain, a fork declaring seg-a and seg-b, both closes carrying generation_ref.
4. Run it: fork at seq 1, closes 2, rejoin at seq 4, the digest recomputed from the closes alone.
5. Write refusals.py: the one-segment fork, the partial rejoin, and the second rejoin, each refused by name.
6. Run it: refusals 3, the missing segment named seg-b.
7. Write live.py: the live specimen read from the fixture.
8. Run it: fork 81, closes 82 and 83, rejoin 84.
9. Write verify.py: the rejoin digest recomputed by an independent path.
10. Run it: recount closes 2, agreement printed.
11. Write the lesson's card, forkjoin-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the fork-join form, as the lab implements it, checks as printed: the closes carry the generation reference, the rejoin digest recomputes from the closes alone, and the three refusals name their predicates.

It does not prove the live chain's entries say what the fixture says they say; the fixture is a reading of the record, and the record itself, replayed, is the evidence. It does not prove anything about segments at production scale; the specimen is two segments at demonstration scale.

## Assessment

1. What does a segment close carry that ties it to its fork, and what is that field called?

2. State the three refusal predicates of this lesson and what each names.

3. From what, exactly, is the rejoin digest recomputed?

4. Why does declaration order enter the digest?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
