# Anchor Lesson 7: What a Refusal May Carry (The AC-13 Cure)

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is a defect and its cure: the anchor service's refusal records once retained the very values they refused, and the AC-13 cure generation changed what a refusal may carry to a commitment in place of the value. The finding was the one MAJOR in the independent lane assessment of the anchor chain (ANCHOR-CHAIN-ASSESSMENT-001), and the cure stands in the module and in the GEN 02 witness bundle. Nothing in this lesson touches any system but your own instance, and the lesson's lab value is synthetic; no refused value from the live record is reproduced here. The workstation fixture is written and hash-named inside the instance (SHA-256 2b5d89982eb6c68a32c82f9d9afea253302658dcec5fadd137e9ffb43982fd28).

## What this lesson teaches

The retention defect, stated exactly; the sanitizer's rule (value-bearing keys, strings of 32 or more characters, commitment of the decoded bytes); redaction as an export act in GEN 02; and what stands unchanged: the historical refusals as recorded, under custody.

## Part 1 (free): reading

### The defect, stated exactly

A refusal is a receipt: it binds that a request was presented and turned away, and it names the predicate. Before the cure, the refusal record carried the refused request entire, including any value the request presented. The assessment's finding, reproduced from the record before curing: refusal 18's retained value, hashed, equals the govF-deny commitment standing on chain entry 149 (8aaeb20b...), while entry 158, Fork F's terminal, lists govF-deny among the not_submitted. The record therefore contradicted itself in a way anyone could compute: a segment the terminal declared never submitted had its value sitting in a refusal, recoverable by anyone who could read the refusals chain and run one hash. A refusal that retains the refused value is not a receipt of a refusal; it is a second, unguarded copy of the thing the form exists to keep off the record. The same retention stood at refusals 17 and 26.

The cure has two halves, and the lesson keeps them separate because they are different acts. In the module, every refused request now passes through a sanitizer before it is recorded: under the value-bearing keys (value, key, seed, secret), any string of 32 or more characters is recorded only as a marker, REJECTED_VALUE_WITHHELD, its commitment (SHA-256 of the decoded bytes when the string is hex, else of its UTF-8 bytes), and its byte count. Digests and commitments already in a request are not value-bearing and pass through unchanged. The refusal still binds that a value was presented and rejected, and a verifier can still check a presented value against the recorded commitment; what the record no longer does is hand the value to every reader.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A refusal recording a commitment to the refused value, the value withheld by form | A rejection notice in an audit log that quotes the rejected payload for context |
| Redaction as an export act: the export redacts, the recorded hashes stand, the fold still verifies | A redacted document release, the redactions marked, the original retained under custody |
| A cure generation governing future writes while historical entries stand as recorded | A schema migration that rewrites stored rows into the new form in place |
| Whether GEN 01's lane-facing circulation reached any reader who retained a copy: the record holds its circulation scope and no entry that settles copies (ABSENT_NAMED) | No counterpart: a distribution list names recipients; it does not settle what recipients kept |

### The pieces, in words

The second half is the witness export. GEN 01 of the witness bundle carried the refused values at refusals 17, 18, and 26; its circulation was lane-facing only, and no public placement of either generation has occurred. GEN 02 supersedes it for distribution: the same refusals are redacted in the export only, to the same commitment form, while their recorded entry hashes stand as recorded, so the refusals fold and its anchors still verify, and the GEN 02 verifier reports the export as REDACTED with the redacted seqs named (17, 18, 26). The live refusals chain is unchanged and stands under custody: historical refusals 1 to 26 stand exactly as recorded, because the record is append-only and a cure generation governs what is written and distributed from its landing forward; it does not rewrite what stands. That restraint is part of the lesson. The defect is cured by changing the form and the export, not by editing history into a shape that hides the defect ever stood.

The general form is the takeaway, and it reaches beyond refusals: any record whose purpose is to bind that something was presented must be checked for whether it also carries the thing presented. Commitments bind without carrying. Where a record must carry content, that is a different act with its own custody; where it must only bind, a commitment is the whole of what it may hold.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the contradiction the assessment found, in terms of entries 149, 158, and refusal 18.

2. Which keys are value-bearing under the cure, and what length threshold applies?

3. A refused request carries a 64-character hex digest that is a commitment, not a value. Does the sanitizer redact it? Say why, from the rule.

4. GEN 02 redacts refusals 17, 18, and 26 in the export. What happens to their entry hashes, and what does the verifier report?

5. Why do historical refusals 1 to 26 stand as recorded instead of being rewritten by the cure?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.053 and 0.123 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.07 and 1.21 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: retention, sanitization, and the redacted export, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, finding.txt (the live finding's figures and the GEN 02 form), into the instance.
2. Name it: its SHA-256, which must read 2b5d89982eb6c68a32c82f9d9afea253302658dcec5fadd137e9ffb43982fd28.
3. Write sanitize.py: a synthetic lab value refused, recorded first in the old form, then through the sanitizer.
4. Run it: the old form retains the value and its hash is the commitment; the new form withholds it, commitment matching, 32 bytes.
5. Write export.py: a miniature 26-entry refusals chain, its GEN 02 style export redacting entries 17, 18, and 26.
6. Run it: fold MATCH, export REDACTED, redacted seqs named, entry hashes standing as recorded.
7. Write live.py: the live finding read from the fixture.
8. Run it: entry 149's commitment, the entry 158 contradiction, the GEN 02 redacted set.
9. Write verify.py: the lab commitment recomputed by an independent path.
10. Run it: recount commitment and 32 bytes, agreement printed.
11. Write the lesson's card, ac13-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's old form retains a refused value recoverable by one hash, that the sanitizer's form withholds the value while recording a commitment a verifier can check, and that a redacted export can name its redactions while the recorded hashes and fold stand.

It does not prove the live GEN 01 export reached no one; its circulation was lane-facing, and copies are not the record's to settle, as the counterpart table names. It does not reproduce any live refused value, by design. The cure governs the module's refusals from its landing; it is not a claim about any other service's logs.

## Assessment

1. State the AC-13 finding's contradiction, with its three record locations.

2. State the sanitizer's rule: the keys, the threshold, and the three things recorded in a value's place.

3. How is the commitment computed for a hex string, and for a non-hex string?

4. What does the GEN 02 verifier report for the export, and which seqs does it name?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
