# Lesson 33: Security Properties: The CIA Triad and Beyond

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Phase 3 of the roadmap, cybersecurity foundations, opens here. Its first bullet names six properties: confidentiality, integrity, availability, authenticity, accountability, and non-repudiation. Its subject is what those words mean when each is made into a check. Its record is a synthetic fixture of six records with owners and levels, written and hash-named inside the workstation (SHA-256 375289417933d8eb32a68232a71bedfe32ffcd5224989f8abff9159cedc16d7b). Nothing in this lesson touches any system but your own instance.

## What this lesson teaches

Confidentiality, integrity, and availability, plus authenticity, accountability, and non-repudiation, the roadmap's first Phase 3 bullet entire: each property stated as a check that can pass or fail over a named record, and each check run in the workstation.

## Part 1 (free): reading

### Properties are checks, not adjectives

Confidentiality is a decision rule: a user may read a record they own, or a record marked public, and nothing else. Against that rule the lesson runs eight stated attempts (ana reading her own restricted record, bo reaching for it, cy reading the public one) and the rule decides all eight correctly: 8 of 8. Integrity is a comparison: the fixture's SHA-256 is 37528941... and changing one owner name in a copy changes the hash to fbce53cb..., so the tamper is detected by recomputation, not by trust. Availability is a count: of 100 synthetic requests in the fixture's stated pattern, 97 succeed, an availability of 0.9700, a figure that names its own failures instead of hiding them in a promise.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A property stated as a check over a named record, the check and its outcome receipted together | A security property asserted in a policy document or a design review |
| Integrity as a hash recomputed at a crossing, the recomputation itself the evidence | A checksum or a file-integrity monitor reporting the same comparison |
| Accountability as a signed log whose entries name their actor, verifiable by any later reader | An audit log in a SIEM, the same construction at operational scale |
| Whether a property will hold tomorrow: the record holds today's checks and no entry that settles tomorrow's (ABSENT_NAMED) | No counterpart: a runtime monitors and alerts; it does not hold tomorrow either |

### The pieces, in words

Authenticity, accountability, and non-repudiation are one construction read three ways. The lesson signs five log entries with a keyed hash, each entry naming its actor: all five verify, 5 of 5. A forged entry, the same signature presented against a different action (read changed to delete), does not verify. Authenticity is the signature matching the entry; accountability is the actor named inside what was signed; non-repudiation is that the signer cannot later present the entry as someone else's work, because the verification any reader can redo binds the act to the key and the actor together.

The triad's three properties pull against each other, and the lesson says so plainly: the strictest confidentiality rule in the fixture (owner only, nothing public) would have decided the public record's reads as denials, and perfect availability (answer every request) would answer the three failed requests by inventing a success. A security property is a chosen trade, stated as a rule, and graded by its checks. That is the shape every later lesson in this phase keeps.

The six properties are the phase's checklist for every later lesson: each vulnerability in Lessons 37 and 38 is one of these properties failing, each framework in Lessons 41 to 44 is a way of organising their defence, and Project 3 is graded against them. A property that cannot be stated as a check cannot be graded, and a grade that cannot be recomputed is an opinion; this lesson's six checks are the phase's standing example of the difference.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the fixture's confidentiality rule in one sentence, and decide three attempts yourself: bo reads r3 (his own), cy reads r1 (ana's, restricted), ana reads r5 (public).

2. The availability count is 97 of 100. State the availability figure and what the other three requests are called in the record.

3. A hash changes when one name in the file changes. State what recomputation proves, and what it does not prove about who made the change.

4. Five signed entries verify and a forged action does not. Which of the three properties (authenticity, accountability, non-repudiation) does each of those two facts carry?

5. Name one pair of properties in this lesson that pull against each other, and the trade the fixture's rule chose.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.196 and 0.231 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.35 and 1.92 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, records.txt (six records with owners and levels), into the instance.
2. Name it: its SHA-256, which must read 375289417933d8eb32a68232a71bedfe32ffcd5224989f8abff9159cedc16d7b.
3. Write properties.py: the confidentiality rule and the eight stated attempts.
4. Run it: attempts 8, decisions correct 8; one public record, three restricted.
5. Write protect.py: the integrity hash, a one-name tampered copy, and the availability count.
6. Run it: tamper detected; 97 of 100 requests succeed, availability 0.9700.
7. Write nonrep.py: five keyed-hash signed log entries and a forged action.
8. Run it: signed 5, verified 5, forged action not verified, three actors named.
9. Write verify.py: the access decisions and the availability recounted independently.
10. Run it: recount 8, agreement printed.
11. Write the lesson's card, properties-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the six properties, stated as the lesson's rules over the hash-bound fixture, check as printed: the decisions, the tamper detection, the availability count, and the signature verifications all recompute.

It does not prove that any real system holds these properties; the fixture is six synthetic records, and the rules are the lesson's stated ones, not a standard's. It does not prove the signing key is safe; the key is a lab key, named as such.

## Assessment

1. State the confidentiality rule and the outcome count of the eight attempts.

2. What detected the tampered copy, and what exactly was compared?

3. State the availability figure, its numerator and denominator.

4. A forged action presented with a genuine signature failed verification. Which property does that failure protect, and whose name stood inside the signed entry?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check about the records the lesson graded?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
