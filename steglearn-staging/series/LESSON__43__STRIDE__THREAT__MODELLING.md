# Lesson 43: STRIDE Threat Modelling

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is STRIDE threat modelling, the roadmap frameworks table's STRIDE row: spoofing, tampering, repudiation, information disclosure, denial of service, and elevation of privilege, brainstormed systematically per component. This is also the full form of the threat-modelling stage Lesson 40's manifest carried as one line, a join named on both faces. Its fixture is three components of a synthetic system (browser, API, database) with stated likelihoods and impacts (SHA-256 5eb26acc44658b1d79d46685c3b2082153aa6cc84c28341bcc3fed3935c76219).

## What this lesson teaches

The roadmap frameworks table's STRIDE row entire, and the full form of the stage Lesson 40 carried as a line, the join named on both faces: the six STRIDE categories applied per component over a three-component fixture, ranked under the series' risk product, and met category by category with named control classes.

## Part 1 (free): reading

### Six questions asked of every component

STRIDE's discipline is enumeration: for each component, ask all six category questions, so the threats found are a function of the method and not of the modeller's mood. Three components times six categories gives 18 enumerated threats. Each component carries its Lesson 34 risk product: the API at 20 (4 by 5), the browser at 12 (3 by 4), the database at 10 (2 by 5), so the enumeration's highest-scored surface is the API at 20, and the ranking act sorts the components in that order. A threat model that cannot state its enumeration rule cannot say what it might have missed; this one can: any component not in the fixture, and any category outside the six.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A threat enumerated at a crossing between a component and a category, standing in the record with its score | A threat-model document or a modelling tool's threat list, the same enumeration |
| A control class named per category, so coverage of the six is itself countable | A mitigations column in a threat-model report, the same naming |
| A ranking computed from the record's own stated scores, recomputed by the reader | A risk-ranked threat list in a review, the same product rule |
| The threat in none of the six categories: the record holds the enumeration and no entry outside its own six questions (ABSENT_NAMED) | No counterpart: a method enumerates what it asks; the unasked question is absent from every method's output |

### The pieces, in words

Each category is a question with a grammar. Spoofing asks who else could claim this identity; tampering, what could be changed without detection (Lesson 33's integrity check is its answer's form); repudiation, what act could later be denied (Lesson 33's signed log is the counter-form); information disclosure, what could be read by the wrong party; denial of service, what could be made unavailable; elevation of privilege, who could gain a standing they were not given (Lesson 35's matrix is where that standing is stated). The phase's earlier lessons are the control vocabulary this method reaches for.

Mitigation, counted: the lesson names a control class for each of the six categories, strong authentication for spoofing, integrity checks and signatures for tampering, signed audit logs for repudiation, encryption and least privilege for disclosure, rate limits and quotas for denial of service, and authorisation checks with least privilege for elevation: 6 of 6 categories met. Coverage of categories is not coverage of threats, and the face says so: each enumerated threat still needs its own control decision, of which the category's class is only the heading.

A model is also a remainder list: the enumeration's output, ranked, with a control class per category, is a set of named next acts, each small enough to be checked out and discharged on its own. That is the use the roadmap intends for the method inside a lifecycle: Lesson 40's stage marked done produces, in this lesson's full form, work items, not a document to shelve.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the six STRIDE categories and the enumeration count for three components.

2. Compute the three component scores and state the ranking.

3. For the API, write one concrete threat under each of two categories of your choice.

4. State the control class named for repudiation and for denial of service.

5. Category coverage is 6 of 6. State what that does not yet decide, in one sentence.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.139 and 0.163 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.30 and 1.47 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, components.txt (three components with scores), into the instance.
2. Name it: its SHA-256, which must read 5eb26acc44658b1d79d46685c3b2082153aa6cc84c28341bcc3fed3935c76219.
3. Write stride.py: the six categories applied per component.
4. Run it: three components, 18 threats enumerated, maximum score 20.
5. Write rank.py: the components ranked by the risk product.
6. Run it: api 20, browser 12, db 10.
7. Write mitigate.py: a control class named per category.
8. Run it: six categories, six met with a named control class.
9. Write verify.py: the threat count and the API score recomputed independently.
10. Run it: recount 18 threats, API 20, agreement printed.
11. Write the lesson's card, stride-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated enumeration over the hash-bound fixture produces 18 threats, the printed ranking, and full category coverage of control classes, recomputed in the verification act.

It does not prove the three-component fixture is any real system, or that the six categories exhaust what can go wrong with one; the ABSENT_NAMED row is the method's own limit, stated.

## Assessment

1. State the enumeration rule and the count it produces here.

2. State the component ranking with scores.

3. Which earlier lessons supply the counter-forms for tampering and repudiation? Name the lessons by number.

4. State the control classes for spoofing and for elevation of privilege.

5. In the workstation run, which act receipts the enumeration, and what can a reader state about what the model might have missed, from its rule?

6. Name the ABSENT_NAMED row and why it is a limit of every method, not only this one.
