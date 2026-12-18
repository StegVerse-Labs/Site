# Anchor Lesson 3: The Governed Rejoin

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is the governed rejoin (build W-9, spec SPEC__GOVERNED__REJOIN__01): a fork dealt the complete disposition set at key generation, six segments, one per disposition, whose rejoin is a solving, not a merge. Its record is three live forks: Fork A at anchor 97 terminating ALLOW at 104, Fork B at 105 terminating DENY at 112, and Fork C at 113 terminating FAIL_CLOSED at 120. Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 7ea2b366daf3f33bc6756baa5809d3fb7b94a3202596c1c383aa0f33f755a818).

## What this lesson teaches

The governed form entire: six segments dealt the complete disposition set, values as iterated hashes to a depth set by each close, commitments on the fork's face, the budget derived from the manifest at the attempt, the FAIL_CLOSED segment as governor, and the three terminal forms only.

## Part 1 (free): reading

### Six segments, one solving

A governed fork declares six segments, one for each disposition in the complete set: ALLOW, NOT_ALLOW, DENY, NOT_DENY, NONCE, and FAIL_CLOSED. NONCE is a carried, intended member of the set, at parity cost, not an error. At key generation each segment is dealt a key; the segment's value is an iterated hash, HMAC-SHA-512 from the key, iterated SHA-512 to a depth of the close's span count plus one, the plus one being the key's own hash creation. The fork's face carries the segments' labels and commitments in the clear; it never carries a value or a key. One segment is the carrier: the package is sealed to its value, and the package's release is its carrier's solving. Which segment carries is declared on the face, as is whether the package is a sole instance or a carriage copy: Fork A is a sole instance, Fork B a carriage copy.

Exhaustion is derived, never committed. The budget is computed from the manifest at the attempt: the sum, over the five non-governor segments, of each segment's declared span plus one. Fork A's budget derives to 19 and its solving spends exactly 19. Fork B derives 16 and terminates DENY at 112, naming its mismatched segment, because a presented value did not match its commitment; its package stands unrecovered. Fork C derives a budget of 17 against a required 21 and terminates FAIL_CLOSED at 120. The FAIL_CLOSED segment is the governor: unmetered, it is the control boundary necessary for rejoin, the rate limiter of the form. All six dispositions are calculated at the rejoin, simultaneously, and must match; the carrier segment's disposition characterizes the rejoin.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| Dispositions dealt as keyed, committed segments at generation, solved simultaneously at the rejoin | A policy engine evaluating rules at request time against a standing rule set |
| Exhaustion derived from the manifest at the attempt, the FAIL_CLOSED segment as the governor | A rate limiter with a configured quota, the quota a number in a config file |
| The package sealed to the carrier segment's value; release is the carrier's solving | An encrypted payload with its key held by a key service, released on a policy decision |
| Whether the six keys were generated exactly as the face declares: the record holds commitments and no entry that settles the generation act itself (ABSENT_NAMED) | No counterpart: a key ceremony is attested by its participants; the attestation is not a recomputation |

### The pieces, in words

There are exactly three terminal forms. ALLOW: every presented value matches its commitment within the derived budget, and the carrier's value unseals the package. DENY: a presented value does not match, the terminal names the segment, and nothing is released. FAIL_CLOSED: the required work exceeds the derived budget, exhaustion is reached, and the governor's segment is where the solving stops. A governed fork admits no plain rejoin (refused, REJOIN_GOVERNED_FORM), no solving on fewer than six keys (GOVERNED_KEYS_INCOMPLETE, nothing dissipated, the fork stands unterminated), and no second attempt (GOVERNED_REJOIN_TERMINAL_STANDS, the first terminal is final). Fork A's record carries all three refusals beside its terminal, at refusals 12, 13, and 14.

Segment count grades the form: one segment is the lowest grade, and six, the complete disposition space, is the highest. That grading is why this lesson's fork carries six segments where Lesson 1's carried two: the governed form is the fork-join form with the complete space dealt at generation, so that whatever the act's outcome is, its segment already stands, keyed and committed, before the act is attempted.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. Fork A's declared spans are 3, 2, 4, 2, 3, and 2, the last being the governor's. Derive its budget and state the rule you used.

2. Fork C required 21 against a budget of 17. State its terminal form and which segment is the boundary where solving stops.

3. A governed fork is presented with five of its six keys. What happens, and what is the fork's state afterwards?

4. Fork B's package stands unrecovered although its digest matches. Which terminal form is that, and what does the terminal name?

5. What does NONCE's presence in the dealt set, at parity cost, say about what the set is for?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.054 and 0.064 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.02 and 1.40 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: a governed solving in miniature, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, manifest.txt (Fork A's manifest and the three live terminals), into the instance.
2. Name it: its SHA-256, which must read 7ea2b366daf3f33bc6756baa5809d3fb7b94a3202596c1c383aa0f33f755a818.
3. Write governed.py: the six-segment miniature, values iterated from lab keys, commitments computed, the budget derived.
4. Run it: budget 19, spend equals budget, package recovered, disposition ALLOW.
5. Write outcomes.py: the DENY case naming its segment, and the FAIL_CLOSED case at required 21 against budget 17.
6. Run it: mismatched segment named, FAIL_CLOSED at exhaustion, the governor the boundary.
7. Write live.py: the three live forks read from the fixture.
8. Run it: A ALLOW at 104, B DENY at 112, C FAIL_CLOSED at 120.
9. Write verify.py: the budget re-derived from the fixture alone.
10. Run it: recount budget 19, agreement printed.
11. Write the lesson's card, governed-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's governed miniature derives its budget from its manifest, solves to ALLOW when every value matches, names its segment on DENY, and terminates FAIL_CLOSED when required work exceeds the derived budget.

It does not prove the live forks' keys were generated as their faces declare; commitments bind values, not generation ceremonies. It is demonstration scale: six segments, one chain, one host. Endpoint compromise and implementation error are outside what any of these lessons prove, here as everywhere in the set.

## Assessment

1. Derive Fork A's budget from its spans, stating the governor's treatment.

2. Name the three terminal forms and the condition of each.

3. What is the depth of a segment's value, and what is the plus one?

4. What refuses a solving attempted with five keys, and what is dissipated in that attempt?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
