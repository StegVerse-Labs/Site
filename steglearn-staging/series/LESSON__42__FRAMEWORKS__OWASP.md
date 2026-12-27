# Lesson 42: Frameworks II: OWASP Top 10 and API Security Top 10

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the OWASP row of the roadmap's frameworks table: the OWASP Top 10 and the API Security Top 10, the catalogue of common web and API failure patterns that Lessons 37 and 38 taught one defect at a time. Its fixture is ten synthetic findings, seven web and three API (SHA-256 5daaddeb7706f4bb4a36196c9b9b11547d972130b894ba70938d910f5730be58).

## What this lesson teaches

The roadmap frameworks table's OWASP row entire, continuing the SPLIT named in Lesson 41: the OWASP Top 10 and API Security Top 10 read as a pattern catalogue, applied to a ten-finding fixture counted by category and ranked under a stated severity weighting.

## Part 1 (free): reading

### A catalogue is a shared vocabulary for defects

Counted by category, the fixture reads: A01 Broken Access Control 2, A03 Injection 2, A02 Cryptographic Failures 1, A07 Authentication Failures 1, A10 SSRF 1 on the web list; API1 Broken Object Level Authorisation 1, API3 Excessive Data Exposure 1, API7 Security Misconfiguration 1 on the API list. Ten findings, four at high severity. The catalogue's use is exactly this count: a team that names its findings in the shared vocabulary can compare two reviews, two releases, or two systems, because the categories hold still while the findings move. Lessons 37 and 38 supplied the referents: A03 is the injection lesson's subject, A01 and API1 are the same broken-access-control defect read for a page and for an object API, and A10 is Lesson 38's SSRF.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A finding named in a shared catalogue at the crossing where it is recorded, the category standing in the receipt | A scanner or review report tagged with OWASP categories, the same naming |
| A category count over a named fixture, so two counts can be compared like for like | A Top 10 coverage report in an assessment, the same count |
| A severity weighting stated as a rule on the face, its totals recomputed from the findings | A risk-scoring rubric in a vulnerability programme, the same stated rule |
| The defect the catalogue does not yet name: the record holds findings in the current categories and no entry for the pattern the next edition will add (ABSENT_NAMED) | No counterpart: a catalogue is revised on its own cycle; the unnamed pattern is absent from every tool built on the current edition too |

### The pieces, in words

Ranking under a stated rule: the lesson weights high 3, medium 2, low 1, and the weighted totals read A01 at 5, A03 at 4, A07 and API1 at 3 each, and the rest at 2 or 1, a total of 22. The weighting is a rule the face states, not a fact the findings contain; another programme may weight otherwise, and the receipts keep the raw severities so any other weighting can be recomputed from the same record. That separation, raw record below and stated rule above, is what makes two programmes' rankings comparable even when their rules differ.

The API list is read separately for the roadmap's reason: API failures concentrate where objects meet authorisation, and the fixture's API high finding is API1, the object-level form of A01. A catalogue read whole teaches the general patterns; read in its two lists, it teaches where each surface's defects cluster.

The catalogue also supplies Project 3's report vocabulary: its five weaknesses name themselves in this lesson's categories (A01 and API1 for access control, A07 for authentication failures, A03 for injection), so the project's before state can be read in the shared vocabulary by any reader who holds this lesson, without the project having to redefine its terms.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the category counts for the seven web findings and the three API findings.

2. Which lessons in this phase supply the referents for A03, A01, and A10?

3. Apply the weighting (high 3, medium 2, low 1) to A01's two findings (high and medium) and state its total.

4. State the total weighted score and the number of high findings.

5. Why are the raw severities kept in the record when a weighted total is printed?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.142 and 0.181 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.24 and 1.27 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, findings.txt (ten findings), into the instance.
2. Name it: its SHA-256, which must read 5daaddeb7706f4bb4a36196c9b9b11547d972130b894ba70938d910f5730be58.
3. Write owasp.py: the findings counted by category, web and API separately.
4. Run it: A01 and A03 at 2 each, ten findings in all.
5. Write rank.py: the stated weighting applied.
6. Run it: A01 weighted 5, total weighted 22.
7. Write apicheck.py: the API findings read separately.
8. Run it: three API findings, one high, ids f8 to f10.
9. Write verify.py: the totals recomputed independently.
10. Run it: recount 10 findings, 4 high, agreement printed.
11. Write the lesson's card, owasp-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated fixture counts and ranks as printed under the stated weighting, recomputed in the verification act.

It does not prove the catalogue is complete; its own ABSENT_NAMED row says the opposite. Category names and ordering are the OWASP projects' as the roadmap cites them; this lesson applies a stated subset and invents no categories.

## Assessment

1. State the two largest web categories and their counts.

2. API1 and A01 name closely related defects. State the relation in one sentence.

3. State the weighting rule, A01's weighted total, and the grand total.

4. How many findings are high severity, and which act recounts them?

5. In the workstation run, which act reads the API list separately, and why does the lesson keep the two lists' counts separate?

6. Name the ABSENT_NAMED row and what cycle it points to.
