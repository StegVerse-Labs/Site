# Anchor Lesson 2: Keyed Segments

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is the keyed segment: a segment whose interior is folded under its own ephemeral key, so the interior can be reconstructed only while the key stands, and the key's lifetime is derived from the cost of generating the segment against the cost of reconstructing it. Its record is two live runs: run 001 at SHA-256 segment resolution (fork at anchor 87, closes at 88 to 90, rejoin at 91) and run 002 at SHA-512 resolution (fork at 92, closes at 93 to 95, rejoin at 96). Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 9214a744ff0b056e3eb8360b6e4fc8bd49daa1c0320ae72895eac2a112545754).

## What this lesson teaches

The keyed interior: generation cost, reconstruction cost, and the derived key lifetime; retirement of the key and what still folds afterwards. The keyed-interior formulation is new work on this record; it is not presented as a claim of any filed patent text.

## Part 1 (free): reading

### A segment with an inside

In the fork-join form a segment's close is a digest of its content. In the keyed form the segment also has an interior: a small chain of entries folded under a key generated for that segment alone. The key is ephemeral. It is created with the segment, used to fold and to reconstruct the interior, and retired; after retirement the interior is KEY_ABSENT, while the segment's close, which never depended on holding the key, still folds into the rejoin and the chain still replays MATCH. A wrong key presented against the interior gives NON_MATCH: the interior does not open for a near key or a plausible key, only for its own.

The key's lifetime is not a policy number. It is derived: the cost of generating the segment's interior, counted in hash evaluations, against the cost of reconstructing it, at the segment's stated resolution. Run 001, at SHA-256 resolution, generated its three segments at costs 11, 16, and 26, with reconstruction costs equal at 11, 16, and 26, and derived lifetime upper bounds of 64.4, 96.1, and 160.9 microseconds. Run 002, the same act at SHA-512 resolution, generated at 10, 14, and 22 against reconstruction at 9, 13, and 21: each generation cost is exactly the reconstruction cost plus one, because in that run's accounting the key's own hash creation sits on the generation side. The lifetime did not scale by the naive throughput factor between the two resolutions; the record shows what it shows, and the lesson reports the measured figures, not the predicted ones.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| An interior folded under a per-segment ephemeral key, the close a commitment that outlives the key | An encrypted blob with its key in a key store, the store's retention a policy |
| A key lifetime derived from generation cost against reconstruction cost at a stated resolution | A TTL set by convention, in minutes or days, on a session or a token |
| Post-retirement state named KEY_ABSENT while the fold still verifies MATCH | A deleted key reported by the store that deleted it, on that store's word |
| Whether the key was ever copied outside the generating process: the record holds the close and no entry that settles it (ABSENT_NAMED) | No counterpart: a key store logs its own reads; it does not settle copies made outside it |

### The pieces, in words

Three segments in each run hold 2, 3, and 5 interior entries. Larger interiors cost more to generate and more to reconstruct, and live longer by the derived bound, in proportion. The derivation is the discipline: a key that protects a segment whose reconstruction is cheap is itself cheap to outlive, and the form says so in numbers instead of in adjectives like short-lived. Sole-instance and carriage-copy are declared on governed faces elsewhere in this set; the keyed runs are sole demonstrations, each key existing once, in the generating process, and nowhere else.

What retirement proves is narrow and the lesson keeps it narrow: after the key is gone, the interior cannot be reconstructed from the record, and the record still verifies entire. The close was always a commitment to the interior, not a copy of it. That is the whole construction: commitment on the record, content under a key whose lifetime is a derived figure, absence after retirement named as KEY_ABSENT rather than papered over.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. Run 001's seg-c holds 5 entries and costs 26 to generate. State its derived lifetime upper bound and the resolution of the run.

2. In run 002 every generation cost is the reconstruction cost plus one. What sits on the generation side to make that true?

3. A wrong key is presented to a retired segment's interior. What two things does the record still do, and what one thing does it not do?

4. Why is a derived lifetime a different kind of statement from a TTL?

5. The interior is KEY_ABSENT after retirement. What was the close, if not a copy of the interior?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.054 and 0.110 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 0.93 and 1.37 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: keyed interiors, costs, and retirement, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, runs.txt (both live runs' costs and lifetimes), into the instance.
2. Name it: its SHA-256, which must read 9214a744ff0b056e3eb8360b6e4fc8bd49daa1c0320ae72895eac2a112545754.
3. Write keyed.py: three keyed interiors of 2, 3, and 5 entries, folded under per-segment lab keys.
4. Run it: generation and reconstruction costs equal per segment (4, 7, 16 with the key-creation term), wrong key NON_MATCH.
5. Write retire.py: the keys retired, the interior absent, the closes still folding.
6. Run it: keys standing 0, post-retirement interior KEY_ABSENT, fold MATCH.
7. Write live.py: the two live runs read from the fixture.
8. Run it: run 001 costs 11, 16, 26 against 11, 16, 26; run 002 generation each exactly reconstruction plus one.
9. Write verify.py: the lab costs recounted by formula.
10. Run it: recount 4, 7, 16, agreement printed.
11. Write the lesson's card, keyed-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's keyed interiors fold and reconstruct under their own keys at the printed costs, that a wrong key does not open an interior, and that after retirement the closes still fold while the interior stands KEY_ABSENT.

It does not prove the live runs' keys were never copied; no record can settle that, and the counterpart table names the absence. It does not prove the lifetime derivation is the right derivation for any other substrate; the figures are this record's, at the stated resolutions, on this host's measurements.

## Assessment

1. State run 002's three generation and reconstruction costs, and the term that makes each pair differ by one.

2. What is a key's lifetime derived from, in this form?

3. What does a wrong key return, and what does the fold return after retirement?

4. What does KEY_ABSENT name, exactly?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
