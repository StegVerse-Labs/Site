# Lesson 38: Web Vulnerabilities II: Access Control, XSS, CSRF, SSRF

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the second half of the roadmap's web-vulnerabilities bullet, SPLIT in two on the Phase 2 precedent and named here: broken access control, cross-site scripting (XSS), cross-site request forgery (CSRF), and server-side request forgery (SSRF). Lesson 37 carries the other half. Its fixture is four synthetic accounts (SHA-256 446fa0a8d2a82c215d9b3b9ee72e5ad594277bd13c6fc58dba8be40e38f6bc). The SSRF act parses URLs as strings and decides them against an allowlist; it fetches nothing, from anywhere.

## What this lesson teaches

The second half of the SPLIT of the roadmap's web-vulnerabilities bullet, named on this face: broken access control, cross-site scripting, cross-site request forgery, and server-side request forgery, each demonstrated on the lesson's own fixtures (URLs parsed as strings, never fetched) and closed by its standard fix.

## Part 1 (free): reading

### The server trusting the wrong party

Broken access control is the server failing to ask whose record this is. The lesson's vulnerable handler returns account a1 (ana's, balance 120) to bo, who asked for it by number; the fixed handler checks the owner first and returns 403 to bo and the record to ana, and a sweep of all four accounts finds zero cross-owner leaks for bo in the fixed form. XSS is the same trust error in the browser's direction: a script payload stored as data is neutralised by output encoding, the encoded form carrying the payload as visible text (the raw script tag is absent from the encoded output, which the act prints and checks).

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| An access decision made against the record's own owner field at the crossing, receipted with requester and owner | An authorisation middleware or a row-level policy, the same check |
| Output encoded at the crossing where data becomes a page, the encoding standing in the receipt | A templating engine's auto-escaping, the same act |
| A state-changing request carrying a token bound to its session, verified at the crossing | A CSRF token in a form or header, the same binding |
| What a fetched page would have done inside a third party's system: the record holds the allowlist decision and no entry from beyond it (ABSENT_NAMED) | No counterpart: a proxy logs the request it made; the remote system's internal acts are not in the log either |

### The pieces, in words

CSRF is a request the user did not intend, carried by credentials the browser sends automatically. The lesson's defence is a token bound to the session by a keyed hash: the token minted for bo's session is accepted for bo's session, a token from ana's session is not, and a missing token is not. The check is a comparison at the crossing where the state would change, which is where every defence in this lesson stands. SSRF is the server induced to fetch on an attacker's behalf; the lesson decides five URLs against a stated allowlist by parsing alone: the localhost health address on its stated port and one stated internal API address are allowed (2), and three are blocked (3), including a cloud metadata address, a localhost address on the wrong port, and a public address not on the list. No request is made to any of them; the decision is the lesson.

The four share one shape with Lesson 37's three, read from the other side: there, input became instruction; here, a party is trusted beyond its standing, the browser's automatic credentials, the server's fetch, the page's rendering of stored data, the handler's silence about ownership. The fixes share the shape too: a check, at the crossing, against a stated record.

The roadmap's safety rule governs the pair of lessons together: test only systems you own or have explicit written permission to assess. Lessons 37 and 38 obey it by construction, since every target in both is a fixture the lesson itself creates inside the learner's own instance, and the rule is assessed in both because it is the condition under which any of this material may be practised at all.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State what the vulnerable handler returned to bo, what the fixed handler returns, and the leak count of the fixed sweep.

2. Output encoding neutralises the script payload. State what the encoded output contains instead of a script tag, and where the encoding must happen.

3. The CSRF token from another session is rejected. What is the token bound to, and what comparison rejects it?

4. Of the five SSRF URLs, state the two allowed and the property the three blocked ones fail.

5. State the one shape the four vulnerabilities of this lesson share, in one sentence.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.138 and 0.146 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.46 and 2.18 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, accounts.txt (four synthetic accounts), into the instance.
2. Name it: its SHA-256, which must read 446fa0a8d2a82c215d9b3b9ee72e5ad594277bd13c6fc58dba8be40e38f6bc.
3. Write access.py: the vulnerable and fixed handlers and the leak sweep.
4. Run it: vulnerable returns ana's record to bo; fixed returns 403 to bo, the record to ana, zero leaks.
5. Write xss_csrf.py: output encoding of the payload and the session-bound CSRF token checks.
6. Run it: no raw script tag in the encoded output; own token accepted, other session's and missing rejected.
7. Write ssrf.py: the allowlist decision over five parsed URLs, fetching nothing.
8. Run it: allowed 2, blocked 3.
9. Write verify.py: the owner count and the encoding recomputed independently.
10. Run it: three accounts owned by others than bo, agreement printed.
11. Write the lesson's card, access-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that on the lesson's own fixtures the four vulnerabilities behave as printed and their standard fixes close them, with every count recomputed in the verification act.

It does not prove any live site carries or lacks these defects; nothing was fetched or tested outside the instance. It does not prove an allowlist is complete protection for a fetching service; the lesson decides URLs and deliberately performs no fetch.

## Assessment

1. State the fixed handler's answers to bo and to ana for account a1, and the sweep's leak count.

2. Where must output encoding happen to close XSS, and what does the encoded payload become?

3. A CSRF token is bound to what, and which two presentations of a token did the act reject?

4. The SSRF act fetched nothing. State how it decided, and the allowed and blocked counts.

5. In the workstation run, which act writes the allowlist, and what does its receipt let a later reader verify about the URLs it decided?

6. Name the ABSENT_NAMED row of this lesson's table and what stands beyond the allowlist that no receipt here can hold.
