# Lesson 45: Project 3: Secure an Intentionally Vulnerable API

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. This is Project 3, the roadmap's Phase 3 project: secure an intentionally vulnerable API. Its requirements, as the roadmap states them: create a small lab API with deliberately introduced weaknesses in a local environment; identify and fix broken access control, weak authentication, injection, insecure file handling, and missing rate limits; and keep a before/after report with reproduction steps, remediation, and regression tests. The API is a fixture module written by the lesson's first act into your own instance (SHA-256 of the vulnerable module add3f2e531da26287b54f0caf17c03ccaf826c4c185c8cb275d71f1b7244fc24; seed accounts fixture 1a47a5003b288b225a2ea1902c09d3c23b3305b8e3ec853e7fe42557b7fe504d). It serves nothing, listens on nothing, and exists only as importable functions inside the lab. The roadmap's safety rule stands over the whole project: only test systems you own or have explicit written permission to assess, and this project's system is the one the lesson creates.

## What this lesson teaches

The roadmap's Phase 3 project entire: a small lab API with deliberately introduced weaknesses in a local environment, the five named weaknesses (broken access control, weak authentication, injection, insecure file handling, missing rate limits) found by an audit act, fixed, and held by regression tests, with a before and after report whose figures the workstation receipts. Project 3 assembles Lessons 35, 37, and 38 under one roof.

## Part 1 (free): reading

### Before: five weaknesses, each reproduced

The audit act imports the vulnerable module and reproduces each weakness as a count, not an impression. Broken access control: bo reads ana's account, because the handler never checks an owner. Weak authentication: passwords stand in plaintext in the module, login compares them directly, and a correct login returns a predictable token, the user's name with a prefix. Injection: the formatted query with the attacker string returns both of the table's rows. Insecure file handling: an upload named with a climbing path is stored without question. Missing rate limits: twenty rapid calls all succeed. The audit prints weaknesses_found 5, with the five names sorted: broken_access_control, injection, insecure_file_handling, missing_rate_limit, weak_authentication. That list is the project's before state, and every item in it was performed, not inferred.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A weakness reproduced by an act against the lab's own fixture, the reproduction standing as a receipt | A penetration-test finding with reproduction steps, the same evidence form |
| A fix written as a new module beside the vulnerable one, so before and after both stand in the record | A remediation commit, the vulnerable version remaining in history |
| Regression tests as acts that must keep passing, their run receipted each time | A CI test suite gating a merge, the same discipline |
| Weaknesses the audit did not look for: the report holds the five it reproduced and no entry enumerating a sixth it never tested (ABSENT_NAMED) | No counterpart: a test report covers its scope; what stands outside the scope is absent from every report form |

### The pieces, in words

After: the fixed module answers each reproduction with its Lesson 35, 37, or 38 fix. The owner check returns 403 to bo and the record to ana. Passwords stand as salted slow hashes (Lesson 35's construction), a wrong login returns nothing, and the token is a keyed hash, not a name with a prefix. The query is parameterised and the attacker string returns 0 rows. The upload handler rejects any name carrying a path. A rate limiter admits five calls and answers the sixth with 429. The regression suite holds all of it: eight tests, one per behaviour and its counter-case, run by the lesson's third script: Ran 8 tests, OK, exit 0. The verification act recounts the three headline checks independently and agrees.

The before/after report is the project's deliverable in the roadmap's form: for each weakness, the reproduction (the audit act and its printed result), the remediation (the fix in the fixed module), and the regression test that holds it (the named test in the suite). Phase 3 closes here, as Phase 2 closed on its project: the phase's lessons assembled under one roof, with the record, not the narrative, carrying the grade. Phase 4 of the roadmap, SI and ML security and trustworthy SI, builds on the secured-API discipline this project leaves: a system whose weaknesses are reproduced, fixed, and held by tests is the starting state its threat models assume.

One discipline of the project deserves its sentence: the vulnerable module is never edited into the fixed one. Both stand in the instance at the end, hash-named by the final act, so the before state remains reproducible after the after state exists. A fix that destroys its before picture has traded evidence for tidiness, and the project's record refuses the trade.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. List the roadmap's five named weaknesses for Project 3 and the reproduction of each, in one line each.

2. State which earlier lesson supplies each fix (access control, authentication, injection, file handling, rate limits), by lesson number.

3. State the fixed module's answers: bo reading a1, a wrong login, the injection string, a climbing upload name, a sixth rapid call.

4. The regression suite runs 8 tests for 5 weaknesses. Why more tests than weaknesses? State what the extra tests pin down.

5. State the roadmap's safety rule and how this project's design obeys it by construction.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.140 and 0.147 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.76 and 1.77 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the seed accounts and the vulnerable API module, api_vuln.py, into the instance: the weakness is an act of the lesson.
2. Name the seeds: their SHA-256, which must read 1a47a5003b288b225a2ea1902c09d3c23b3305b8e3ec853e7fe42557b7fe504d.
3. Write audit.py: the five reproductions against the vulnerable module.
4. Run it: weaknesses found 5, the five names printed.
5. Write api_fixed.py: the fixed API, one fix per finding.
6. Run it: 403 for bo, record for ana, wrong login refused, traversal rejected, injection 0 rows, sixth call 429.
7. Write tests.py: the eight regression tests, written and run by the act.
8. Run it: Ran 8 tests, OK, exit 0.
9. Write verify.py: the headline fixed checks recounted independently.
10. Run it: three checks true, agreement printed.
11. Write the lesson's card, project3-card.json, and run it: the before and after standing with the modules' hashes.
12. Hash the state entire.

On completion the instance holds both modules, the audit, the tests, the verification, and the card: the before and after report in executable form. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the vulnerable module exhibits the five named weaknesses under the audit's reproductions, that the fixed module closes each under the same reproductions, and that the eight regression tests pass against the fixed module, all inside the instance and all recomputed where the acts say so.

It does not prove the fixed module is secure; it proves the five reproduced weaknesses are closed and held, and the ABSENT_NAMED row names the rest. It does not prove anything about any other API, none of which was touched.

## Assessment

1. State the five weaknesses and the audit's count, and what made each a reproduction rather than an inference.

2. For two weaknesses of your choice, state the fix and the lesson (by number) that supplied it.

3. State the regression suite's size and result, and what a future change breaking a fix would do to its run.

4. The before/after report has three parts per weakness in the roadmap's form. Name them.

5. In the workstation run, which act writes the vulnerable module, and why is its presence in the record necessary for the after state to mean anything?

6. State the dataset and target discipline of this project: what systems were tested, and under what rule?
