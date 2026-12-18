# Lesson 41: Frameworks I: NIST CSF 2.0 and the SSDF

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the first part of the roadmap's security frameworks table, SPLIT across Lessons 41 to 44 and named here: this lesson JOINS the table's two NIST rows, the Cybersecurity Framework 2.0 (govern, identify, protect, detect, respond, recover) and the Secure Software Development Framework, as the governance pair. Lessons 42, 43, and 44 take OWASP, STRIDE, and the ATT&CK and CVE/CVSS rows. Its fixture is sixteen control rows, twelve CSF and four SSDF (SHA-256 dd7681a92974a9967dc411762de4ffbe628dca0b35a4712899a87e58445e324b).

## What this lesson teaches

The first lesson of a SPLIT of the roadmap's frameworks table, named on this face: the NIST Cybersecurity Framework 2.0 and the NIST Secure Software Development Framework, JOINED in one lesson as the table's two governance rows, read as counting disciplines over a sixteen-row control fixture.

## Part 1 (free): reading

### A framework is a counting discipline

Read as a checklist with states, the CSF's six functions count as follows over the fixture: Govern 2 of 2, Identify 2 of 2, Protect 1 of 2, Detect 1 of 2, Respond 2 of 2, Recover 1 of 2: nine of twelve implemented. The framework's content is the shape: an organisation that can count itself by function can see that its detection and recovery stand thinner than its governance, which is a different and more useful statement than a single maturity number. The gaps are the output: training under Protect, anomaly review under Detect, and recovery testing under Recover stand unimplemented, each named with its function.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A framework applied as a count over the record's own rows, each row's state standing in the receipt | A framework assessment in a GRC tool or a spreadsheet, the same count |
| A gap named with the function it belongs to, so the remainder is addressable | A finding in an assessment report, the same naming |
| Two frameworks' rows standing in one record, their counts kept separate | A crosswalk between frameworks in a compliance tool |
| Whether an implemented control works: the record holds its state as claimed and no entry that tests the control against an event (ABSENT_NAMED) | No counterpart: an assessment records implementation; effectiveness is a separate exercise in either world |

### The pieces, in words

The SSDF rows count beside the CSF rows, kept separate because the two frameworks govern different objects: the CSF organises an organisation's security outcomes, the SSDF organises practices inside a software lifecycle (Lesson 40's stages, under framework names). Of the fixture's four SSDF practices, three stand implemented and one, release integrity under Prepare the Organisation's neighbours, stands as the gap: the act of vouching for what a release contains, which is Lesson 40's release stage wearing its framework name. Across all sixteen rows: twelve implemented, four gaps, an implemented share of 0.7500.

The lesson's caution is the roadmap's own shape: a framework organises, it does not assure. The counts say where claims stand; the ABSENT_NAMED row says what a count cannot say, that a control marked implemented has never been tested here against the event it exists for. Frameworks earn their place by making remainders addressable, as the four named gaps now are.

Governance, the CSF 2.0 addition that this fixture counts first, is the function the earlier CSF editions were criticised for lacking a home for: who owns the counting itself. In this series' terms it is the seat that states the scales, keeps the record, and names the gaps, and its 2 of 2 in the fixture is the one count the rest of the lesson depends on being honest.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the six CSF functions and the implemented count of each over the fixture.

2. Name the three CSF gaps with their functions.

3. State the SSDF count and its one gap, and what that gap vouches for.

4. Across all sixteen rows, state implemented, gaps, and the implemented share.

5. State, in one sentence, what a framework count cannot say about a control.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.136 and 0.144 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.28 and 1.35 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, controls.txt (sixteen rows), into the instance.
2. Name it: its SHA-256, which must read dd7681a92974a9967dc411762de4ffbe628dca0b35a4712899a87e58445e324b.
3. Write csf.py: the six functions counted.
4. Run it: GV 2 of 2, ID 2 of 2, PR 1 of 2, DE 1 of 2, RS 2 of 2, RC 1 of 2; nine of twelve.
5. Write gaps.py: every unimplemented row named with its framework.
6. Run it: four gaps, implemented share 0.7500.
7. Write ssdf.py: the SSDF rows counted separately.
8. Run it: four practices, three implemented, release integrity the gap.
9. Write verify.py: the row and implemented counts recomputed independently.
10. Run it: recount 16 rows, 12 implemented, agreement printed.
11. Write the lesson's card, frameworks-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated fixture counts as printed under both frameworks, recomputed in the verification act.

It does not prove any organisation conforms to either framework; the fixture is sixteen synthetic rows with stated states, and conformance is an assessor's determination, not a count this lesson makes.

## Assessment

1. State the six CSF functions and which three stand at 1 of 2.

2. Name the four gaps across both frameworks.

3. What object does each framework govern, and why are their counts kept separate?

4. State the implemented share over all sixteen rows.

5. In the workstation run, which act names the gaps, and what does its receipt make each gap into, in the lesson's word?

6. Name the ABSENT_NAMED row and the separate exercise it points to.
