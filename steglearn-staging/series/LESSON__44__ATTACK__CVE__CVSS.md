# Lesson 44: Adversary Knowledge: MITRE ATT&CK, CVE and CVSS

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the last rows of the roadmap's frameworks table, JOINED in one lesson and named here: MITRE ATT&CK, the knowledge base of adversary tactics and techniques, and CVE and CVSS, the identifier and severity-scoring systems for vulnerabilities. Its fixture is three synthetic vulnerability rows with stated CVSS 3.1 vectors and exposures (SHA-256 57f76ecb639f3ad72c2a49ca853eaab19add4ad67ee1b5ac3b0431703d358806). The CVE identifiers in the fixture name the rows for the lesson; the vectors and exposures are the lesson's stated teaching values, and no external database is queried anywhere in this lesson.

## What this lesson teaches

The roadmap frameworks table's final rows, JOINED in one lesson and named on this face: MITRE ATT&CK as a knowledge base of adversary tactics and techniques, and CVE identifiers with CVSS severity scoring, ending in the roadmap's own caution performed as arithmetic: severity is not business risk, and the ranking changes when exposure is applied.

## Part 1 (free): reading

### Severity, computed; risk, decided

CVSS is a stated formula over a vector, and the lesson implements the CVSS 3.1 base score in full and runs it: the canonical network, low-complexity, no-privileges, no-interaction, full-impact vector scores 9.8, the value the specification's own examples carry, recomputed here from the formula's constants. The fixture's three rows score: v1 9.8, v2 9.8, v3 1.8. Then the roadmap's caution is performed, not quoted: severity is not identical to business risk. Applying a stated exposure weighting (internet-facing 2.0, internal 1.0) reorders the work: v1, at 9.8 and internet-facing, weights 19.6 and patches first; v2, at the same 9.8 but internal, weights 9.8; v3 weights 3.6. Two rows with identical severity stand a factor of two apart in the order that matters, and the only thing that separated them was a fact about the system, not about the vulnerability.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A severity score recomputed from its vector at a crossing, the formula's constants standing in the act | A CVSS calculator or a scanner's reported score, the same formula |
| A technique named in a shared adversary knowledge base, so two records mean the same behaviour by the same name | An ATT&CK mapping in an incident report or a detection rule |
| A patch order derived from severity and a stated exposure rule, both standing in the receipt | A risk-based prioritisation in a vulnerability programme, the same composition |
| The adversary's next technique: the knowledge base holds what has been observed and no entry for what has not yet been seen (ABSENT_NAMED) | No counterpart: ATT&CK is a record of the observed; the unobserved is absent from it by construction |

### The pieces, in words

ATT&CK, counted carefully, on the roadmap's own instruction to use it as a knowledge base and not a complete risk score. The lesson's eight stated rows name eight distinct tactics and six distinct techniques, and one technique, valid accounts, appears under two tactics, persistence and defence evasion, which is the base's central lesson in miniature: a technique's meaning depends on the adversary's purpose, its tactic, and a count of techniques is not a count of behaviours. The base organises what defenders have seen so that two teams can mean the same thing by the same name, exactly the catalogue service Lesson 42's OWASP lists perform for defects.

A CVE identifier does a smaller, stricter job: it gives one vulnerability one name that every record can share, so a fixture row, a scanner finding, and a patch note can be known to concern the same defect. The lesson's rows carry identifiers in that form; their standing here is as names for teaching rows, and the assessment asks what an identifier does and does not establish, which is: identity, not severity, not exposure, and not urgency.

The two systems also answer to each other: an ATT&CK technique observed in an incident is evidence about which vulnerabilities matter in this system, and a CVE's exposure weighting is a fact the technique record cannot supply. Neither is a risk score alone, which is the roadmap's caution generalised: knowledge bases name and organise; the system's own record decides.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the three base scores and which vector the canonical 9.8 belongs to, in words.

2. Apply the exposure weighting to the three rows and state the patch order.

3. v1 and v2 share a severity. State the fact that separates them in the patch order and which kind of fact it is (about the vulnerability or about the system).

4. In the ATT&CK count, state the distinct tactics, the distinct techniques, and the technique that appears under two tactics.

5. State what a CVE identifier establishes and two things it does not.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.138 and 0.194 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.23 and 1.28 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, vulns.txt (three rows, vectors, exposures), into the instance.
2. Name it: its SHA-256, which must read 57f76ecb639f3ad72c2a49ca853eaab19add4ad67ee1b5ac3b0431703d358806.
3. Write cvss.py: the CVSS 3.1 base score implemented from the formula.
4. Run it: v1 9.8, v2 9.8, v3 1.8.
5. Write attack.py: the ATT&CK rows counted by tactic and technique.
6. Run it: eight rows, eight distinct tactics, six distinct techniques, valid accounts under two tactics.
7. Write prioritise.py: severity composed with the stated exposure weighting.
8. Run it: v1 weights 19.6 and patches first, v2 9.8, v3 3.6.
9. Write verify.py: the canonical vector's score recomputed independently.
10. Run it: recount 9.8, agreement printed.
11. Write the lesson's card, scoring-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated CVSS 3.1 formula over the fixture's vectors yields the printed scores (the canonical vector at 9.8 among them) and that the stated exposure rule yields the printed patch order, recomputed in the verification act.

It does not prove anything about the real vulnerabilities the fixture's identifiers name; no database was queried and the vectors here are teaching values. It does not prove the exposure weighting is the right one; it is stated, and another programme's stated weighting would recompute from the same rows.

## Assessment

1. State the canonical vector's score and two of the formula's inputs that produce it.

2. Severity is not business risk. Perform the distinction: state the two 9.8 rows' weighted figures and the fact that separates them.

3. What does a CVE identifier establish, and what does it not?

4. A technique appears under two tactics. Name it, the two tactics, and the lesson it teaches about counting techniques.

5. In the workstation run, which act implements the scoring formula, and which act's receipt carries the patch order?

6. Name the ABSENT_NAMED row and why the knowledge base cannot contain the row that would fill it.
