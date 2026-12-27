# Lesson 37: Web Vulnerabilities I: Injection, Traversal, Deserialisation

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the first half of the roadmap's web-vulnerabilities bullet, SPLIT in two on the Phase 2 precedent and named here: this lesson takes injection, path traversal, and insecure deserialisation, the vulnerabilities that arrive through untrusted input; Lesson 38 takes broken access control, XSS, CSRF, and SSRF. Its fixture is four synthetic seed rows for an in-memory database built inside the instance (SHA-256 f1907a17041efc718e11bcf1d6562787f9ff2b571a40c5a0a1739850c3027175). Every demonstration runs against the lesson's own fixtures in your own instance; no act touches any other system.

## What this lesson teaches

The first half of a SPLIT of the roadmap's web-vulnerabilities bullet, named on this face: injection, path traversal, and insecure deserialisation, the three that arrive through untrusted input. Each is demonstrated against the lesson's own in-memory or in-instance fixtures and then closed by its standard fix, with the before and after counts receipted.

## Part 1 (free): reading

### Input that becomes instruction

Injection is data read as code. The lesson builds a four-row table in memory and asks it two ways for a name supplied by an attacker string, quote OR quote-one-equals-one: built into the query text by string formatting, the query returns all 4 rows, because the input changed the query's structure; bound as a parameter, the same input returns 0 rows, because a parameter can only ever be a value, and an ordinary name returns its 1 row. The fix is not filtering the input; it is the structural separation of code from data, and the counts are the whole lesson: 4, 0, 1.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A query whose code and data cross as separate, named parts, the separation standing in the receipt | A parameterised query or an ORM binding, the same separation |
| A requested path decided by containment arithmetic over the record of what the lab holds | A static-file handler with a document root, the same containment check |
| A deserialisation format chosen for what it cannot express, the choice named in the record | A JSON or schema-bound codec in place of a native object format |
| Whether input from the world carries an instruction this record has not seen: the record holds the fixtures it created and no entry describing inputs not yet written (ABSENT_NAMED) | No counterpart: a runtime validates the inputs it receives; the next input is not in its validation log either |

### The pieces, in words

Path traversal is the same confusion in a filesystem. Four synthetic requested names are decided by path arithmetic alone, nothing outside the lab is read: notes.txt, which the lab holds, is allowed; two names that climb out of the lab's files directory are blocked; and a missing name is blocked. Allowed 1, blocked 3. The check is containment: the resolved path must stand inside the stated root, a comparison of paths, not a search for dot-dot sequences, which is why it also refuses the merely missing file on the same rule.

Insecure deserialisation is the confusion in its strongest form: a format that rebuilds objects can rebuild behaviour. The lesson's own script creates a pickle whose loading runs the instruction it carries, and loading it inside the instance creates the marker file it names: pickle_load_created_file True, an act performed by data. The same content carried as JSON loads as keys and values only, and creates nothing. The pickle is created by the lesson, in the instance, and harms nothing but a marker file in a lab directory; it stands as the smallest complete specimen of why untrusted bytes are never fed to a format that can express execution.

The roadmap's hands-on list stands behind this lesson's form: curl, browser developer tools, and the deliberately vulnerable practice lab are its named instruments, and this lesson's lab is that practice form, self-created and self-contained. The named external tools (OWASP ZAP and Burp Suite among them) stand as a remainder for authorised environments, named in Lesson 45's report terms.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the three counts of the injection demonstration (vulnerable, parameterised attacker input, parameterised ordinary name) and what structural fact separates the first from the other two.

2. Why is filtering for quote characters a weaker fix than parameter binding? Answer in terms of code and data.

3. The traversal check allows 1 of 4 names. State the containment rule and why the missing file is refused by the same rule.

4. The pickle load created a file. What property of the format made that possible, and what property of JSON made its load create nothing?

5. Name the common shape of all three vulnerabilities in this lesson, in one sentence.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.140 and 0.154 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.26 and 1.31 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, seeds.txt (four synthetic user rows), into the instance.
2. Name it: its SHA-256, which must read f1907a17041efc718e11bcf1d6562787f9ff2b571a40c5a0a1739850c3027175.
3. Write injection.py: the in-memory table, the formatted query, and the parameterised queries.
4. Run it: vulnerable 4 rows, parameterised attacker input 0, ordinary name 1.
5. Write traversal.py: the containment decision over four synthetic names.
6. Run it: allowed 1, blocked 3.
7. Write deser.py: the lesson's own pickle and its JSON counterpart.
8. Run it: the pickle load creates its marker file; the JSON load creates nothing.
9. Write verify.py: the parameterised count and the traversal decision recomputed independently.
10. Run it: recount 0 rows, traversal blocked, agreement printed.
11. Write the lesson's card, injection-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the marker the pickle created, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that on the lesson's own fixtures the three vulnerabilities behave as printed and their standard fixes close them: the counts, the containment decisions, and the deserialisation contrast all recompute.

It does not prove any other system is vulnerable or safe; no other system was touched. It does not prove parameter binding is the only correct defence in depth; it is the structural fix this lesson teaches, with validation as a second layer the reading names.

## Assessment

1. State the injection counts 4, 0, and 1 and what each query did differently.

2. The traversal rule is containment, not pattern search. State the rule and one name it blocks that contains no dot-dot sequence.

3. What did the pickle load do, and who created the pickle?

4. Why is the JSON load's creating nothing a property of the format and not of the data?

5. In the workstation run, which act creates the in-memory database, and under whose Node ID do its receipts stand?

6. This lesson is half of a split roadmap bullet. Name the split, and which four vulnerabilities the other half carries.
