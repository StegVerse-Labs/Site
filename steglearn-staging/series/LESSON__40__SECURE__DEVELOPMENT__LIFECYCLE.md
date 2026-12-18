# Lesson 40: The Secure Development Lifecycle

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the roadmap's secure development lifecycle bullet: design review, threat modelling, code review, dependency scanning, testing, and incident response. Its fixture is a seven-stage manifest (SHA-256 2a58ad40d2314ac2a939ee413eb1d43f81d76e97eba54030070f571cdcab38c5), the stages being the bullet's six with release standing between testing and response as the manifest's own seventh line, named here. Threat modelling stands in this lesson as a stage marked done and is taught in full as Lesson 43 (STRIDE), a join named on both faces.

## What this lesson teaches

The roadmap's secure-development-lifecycle bullet entire: design review, threat modelling, code review, dependency scanning, testing, and incident response, worked as a seven-stage checklist with the scanning and response acts run; threat modelling is carried here as a stage and in full as Lesson 43, the join named on both faces.

## Part 1 (free): reading

### Security as stages with states

The manifest reads: design review done, threat modelling done, code review done, dependency scanning done, testing done, release pending, incident response pending: 5 of 7, a coverage of 0.7143. The two pending stages are the lesson's honest centre. A lifecycle is not a poster of stages; it is a record of which stages stand in which state for this release, and the two that stand pending are exactly the two whose absence is discovered latest and paid for most: nothing has been released, and no response has been rehearsed. The checklist's value is that it says so before either fact announces itself.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A stage standing in a stated state in the release's own record, the state receipted as it changes | A pipeline gate or a release checklist in a tracker, the same state |
| A dependency list checked for pinning at a crossing, the unpinned entry named in the receipt | A lockfile audit or pip-audit in CI, the same check with a vulnerability feed added |
| A response timeline receipted step by step, its durations computed from the record | An incident timeline in a post-incident review, the same arithmetic |
| The defect no stage caught: the record holds the stages' states and no entry that enumerates what passed through all of them (ABSENT_NAMED) | No counterpart: a pipeline reports its gates; what evaded every gate is found later, elsewhere |

### The pieces, in words

Dependency scanning, run: the lesson's four stated dependencies are three pinned to exact versions and one, numpy, unpinned, and the act names it. An unpinned dependency is a future version admitted without a decision, which is the supply-chain form of the lesson's theme. Pattern scanning, run beside it: a sample written by the act itself is searched for three stated risky patterns and two are found, a call to eval and a weak MD5 hash, which is code review in its mechanical first form: stated patterns, counted findings, a human deciding what they mean.

Incident response, run as a timeline: detection at minute 0, triage at 25, containment at 70, eradication at 190, recovery at 320, review at 1440. Time to contain is 70 minutes and time to recover 320, computed from the record's own stamps, and the review lands within the day the lesson sets for it. The durations are the response's gradeable content: a response that cannot state its own times cannot be improved on evidence, only on impression.

The lifecycle also frames the phase itself: Phase 3 was designed (Lessons 33 and 34), threat-modelled (Lesson 43, built after this lesson and joined to it), reviewed and scanned in its acts (every verification act in the phase is this lesson's testing stage performed), and its incident stage is the correction record its bundle report carries. The checklist is not only the subject; it is the build's own shape.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the manifest's seven stages with their states, the done count, and the coverage figure.

2. Which dependency is unpinned, and what does unpinned admit?

3. The pattern scan finds two of three patterns. Name them and state what a human still has to decide about each.

4. Compute time to contain and time to recover from the timeline stamps.

5. The two pending stages are release and incident response. State why the lesson calls them the pair whose absence is discovered latest.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.138 and 0.156 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.27 and 1.33 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, manifest.txt (seven stages with states), into the instance.
2. Name it: its SHA-256, which must read 2a58ad40d2314ac2a939ee413eb1d43f81d76e97eba54030070f571cdcab38c5.
3. Write stages.py: the checklist counted.
4. Run it: stages 7, done 5, pending release and incident response, coverage 0.7143.
5. Write scan.py: the pinning check and the pattern scan over a sample the act writes.
6. Run it: four dependencies, three pinned, numpy unpinned; two pattern findings.
7. Write incident.py: the response timeline and its durations.
8. Run it: contain at 70 minutes, recover at 320, review within a day.
9. Write verify.py: the done count recomputed independently.
10. Run it: recount 5 of 7, agreement printed.
11. Write the lesson's card, lifecycle-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the sample, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated manifest, dependency list, sample, and timeline yield the printed counts and durations, recomputed in the verification act.

It does not prove the done stages were done well; a stage's state is a claim the lesson receipts, and its quality is review's work, not the checklist's. The pattern scan is a stated-pattern form, not the named tools (Bandit, Semgrep, pip-audit) the roadmap lists, whose operation stands as a named remainder.

## Assessment

1. State the coverage figure and the two pending stages.

2. Name the unpinned dependency and the two pattern findings.

3. State time to contain and time to recover, and the stamps they are computed from.

4. Threat modelling stands in this lesson as one stage and in full elsewhere. Name the lesson and the method it teaches.

5. In the workstation run, which act writes the scanned sample, and why does the lesson have the act create its own sample rather than scan a file it was given?

6. Name the ABSENT_NAMED row and what it says about what a lifecycle record can hold.
