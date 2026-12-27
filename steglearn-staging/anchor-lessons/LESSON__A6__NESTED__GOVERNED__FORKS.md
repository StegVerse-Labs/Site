# Anchor Lesson 6: Nested Governed Forks

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is the nested governed fork (build W-12, spec SPEC__NESTED__GOVERNED__FORK__01): a governed segment whose value is itself a complete governed fork, so forks contain forks, born of necessity and rejoining as closed rejoins. Its record runs from anchor 174 to the second refusals anchor at 257. Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 9e6b95ef951704ffab0aa186ce42b5338a34031bcab4252c0eac1afe8a6675c5).

## What this lesson teaches

The nested segment: no key of its own, its face commitment the child manifest's digest; the span identity; propagation of a child's disposition into the parent; and the lost-key forks standing on the record as a permanent specimen.

## Part 1 (free): reading

### Routines on a chain

A nested segment carries, instead of a span and a key, a complete child governed manifest, recursively, to a depth bound of 32. The nested segment has no key: its face commitment is the child manifest's digest, and its key id is that digest's first sixteen characters. Its declared span must equal the child fork's full work minus one, the span identity, checked at the door; a mismatch is refused (GOVERNED_NESTED_SPAN_MISMATCH). Its close declares the child's actual work minus one. The segment's presented value is the child terminal's digest, and it matches exactly when the child's disposition equals the disposition the parent declared for the segment and the child's work equals the required work. Two segments may never be nested: the carrier, whose value unseals the package, and the governor, whose solving is never delegated to a child. Both refusals stand on the record (refusals 21 and 22).

There is no call stack. The chain is the stack: a child fork is born when a segment needs it, runs as its own governed fork with its own closes and terminal, and its terminal is the value the parent segment presents. There is no hung program: a child that exhausts terminates FAIL_CLOSED like any fork, and that disposition propagates; the parent whose nested segment presents FAIL_CLOSED terminates DENY naming the segment. The live record shows the whole grammar: a depth-two joint run where parent Q (fork 188) terminates ALLOW at 211 over child R (189, NONCE at 204, work 31) over grandchild S (190, DENY at 197, work 17); a propagation run where child C2 (219) exhausts FAIL_CLOSED at 226 and parent P2 (227) terminates DENY at 234 naming the nested segment; and a distributed parent P3 (243) terminating ALLOW at 256 over joint child C3 (235, NONCE at 242, work 14). Package composition across levels is not defined in this form, and the lesson does not gesture at it.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A segment whose value is a child fork's terminal; the chain itself is the call stack | A subroutine call, its frame held in a process stack while it runs |
| A child's FAIL_CLOSED propagating to a parent DENY naming the segment | An exception propagating up a call stack to a handler that names the failing call |
| Forks left permanently unterminated by key loss, standing on the record as they stand | A crashed process whose in-memory state is gone, its partial work rolled back or discarded |
| Whether the lost keys of forks P and C exist anywhere else: the record holds the two forks and no entry that settles it (ABSENT_NAMED) | No counterpart: a crash report lists what the process held; it does not settle copies outside it |

### The pieces, in words

The record also holds the form's permanent caution, and this lesson names it exactly as recorded. The first nested driver issued parent P at entry 174 and child C at entry 175, and completed grandchild G (176 to 183, DENY, work 17), then crashed on a malformed carrier close, refused at the door at refusals entry 24. The issuer-generated keys of P and C were held only in the crashed process, and they are lost. Both forks stand unterminated, permanently: no terminal can be computed for them, no later act cures them, and the chain carries them as they stand. The continuation was run under fresh ids (Q, R, and S) rather than over their places. That is what key loss means in this form, receipted: not an error state to be repaired, but two open forks whose closes can never be solved, standing on the record beside the runs that completed.

A nested value arrives through its own door: a flat submission for a nested segment is refused (refusals 26), because the segment's value is its child's terminal, received through the nested submission form, and a parent whose child stands unterminated does not begin solving at all (refusals 25, GOVERNED_NESTED_CHILD_UNTERMINATED; nothing is dissipated). The discipline is the same at every level: the record, whole, or the solving does not start.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the span identity for a nested segment, and the refusal that enforces it.

2. Which two segments may never be nested, and why is each excluded?

3. Child C2 terminates FAIL_CLOSED. State the parent's terminal form and what it names.

4. Forks P and C stand at entries 174 and 175. State their status, exactly, and what completed beneath them before the crash.

5. Why is there no hung program in this form? Answer in terms of terminals, not time.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.055 and 0.140 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.06 and 1.67 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: a child fork as a segment's value, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, nested.txt (the live nested record, P and C first), into the instance.
2. Name it: its SHA-256, which must read 9e6b95ef951704ffab0aa186ce42b5338a34031bcab4252c0eac1afe8a6675c5.
3. Write nested.py: a child governed fork in miniature, its work computed, the span identity checked, its terminal presented as the parent segment's value.
4. Run it: child work 15, declared span 14, parent ALLOW over a DENY child as declared.
5. Write propagate.py: the FAIL_CLOSED child propagating to a parent DENY, and the span-mismatch refusal.
6. Run it: parent DENY naming the segment, one span refusal, carrier and governor never nested.
7. Write lostkeys.py: forks P and C read from the fixture, exactly as recorded.
8. Run it: P at 174 and C at 175 unterminated permanently, grandchild G terminal at 183.
9. Write verify.py: the span identity recomputed from the child spans alone.
10. Run it: recount work 15, span 14, agreement printed.
11. Write the lesson's card, nested-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's nested miniature computes a child's work, checks the span identity, presents the child's terminal as the parent segment's value, and propagates a FAIL_CLOSED child to a parent DENY naming the segment.

It does not prove the lost keys of P and C are gone from the world; it proves the record holds no route to their terminals, which is the statement the record can make. Package composition across nesting levels is not defined in the W-12 form and is not claimed here. The depth bound of 32 is implemented; no live specimen approaches it.

## Assessment

1. State the span identity and the two quantities it relates.

2. What is a nested segment's face commitment, and why does it have no key?

3. State the propagation rule for a FAIL_CLOSED child.

4. Give the exact standing of forks P and C, with their entry numbers, and the grandchild's terminal.

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
