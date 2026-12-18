# Lesson 14: Testing and Quality

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 14. This lesson joins two of the
roadmap's Phase 1 statements that belong together: its software-
engineering topic, the testing pyramid (unit, integration, end-to-
end, regression, and property-based tests; pytest, fixtures,
mocking, coverage, hypothesis), and its Python quality topic (type
hints, linting, formatting, logging, debugging). The join is
named: the roadmap binds both under the phase's quality machinery
and its assessment sentences, which ask for meaningful coverage on
core logic and tests running on every change.

One honesty stands on the face: this workstation carries no
pytest, hypothesis, or coverage tool, so the lesson performs the
same disciplines with the standard library (unittest, whose
TestCases run under pytest unchanged; the trace module for
coverage; a seeded generator for property checks) and says so
wherever the standard tool would stand.

## What this lesson teaches

The quality disciplines, performed in the debugging order: write
the suite; reproduce a planted bug as a failing test before fixing
anything, with a harness that asserts the failure itself; fixtures
as stated material; a mock whose pass is named on its face as
establishing nothing about the real dependency; coverage measured
and named a signal, not proof, at the roadmap's own framing; type
hints shown unenforced by the runtime; a linter's three findings
on a deliberately messy file; a log holding exactly the error it
should; and a seeded property check over 200 generated cases.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Proof-shaped habits for ordinary code

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A unit test | A small program that calls one unit with stated inputs and asserts the stated outputs. It runs in milliseconds and names the unit it grades. | A checker over a chain does the same at the record scale: it recomputes one stated property of the record and reports pass or fail against it. The mapping: both are small, named, repeatable gradings of one claim at a time. |
| A regression test | A test written when a bug is found, kept forever after: it proves the bug stays fixed, and it fails the day anyone reintroduces it. | A negative control in the proof library is the same discipline: the tampered case that must fail, re-run whenever the form changes, so the failure stays demonstrable. The mapping: both keep a past failure on the record as a standing guard, not as a story. |
| A fixture | Stated material a test is graded against: files, rows, or values prepared before the test and removed after, identical for every run. | A fixture pair on the record is stated material two parties grade against, frozen by hash before either runs. The mapping: both freeze the material in advance, so the grading is of the work, not of whoever prepared the ground that morning. |
| Coverage | The fraction of a program's lines a suite executed. The roadmap's own framing, kept here: 80 percent coverage on core logic is a signal, not a proof; an executed line is not a checked line. | A chain's replay coverage is the same signal with the same limit: every entry recomputed says the chain is consistent, and says nothing about whether the acts were wise. The mapping: both measures bound what was exercised, and neither grades what the exercise meant. |
| A property-based test | Instead of stated cases, a stated property and a generator: hundreds of generated inputs, and the property must hold on all of them, or the smallest failing case is reported. | A derivation graded over every case a chain presents is the same posture: the rule is stated once, and every crossing is a generated case against it. The mapping: state the invariant, then let volume try to break it. |
| Logging | A program's diary, written as it works: levels from DEBUG to ERROR, structured so a later reader can reconstruct what the program believed at each step. | The record is a diary that cannot be rewritten after the fact: each act's receipt is its log line, chained to the one before. The mapping: both exist so a later reader can reconstruct; the record form removes the diary's editability, which is the traditional form's standing weakness. |
| The mock's testimony | A test double answers in the dependency's place: the suite passes on the double's answers, and nothing in the run shows the real dependency was ever asked. Useful, and dangerous in exactly that way. | ABSENT_NAMED. No act in the record testifies for another. A determination grades the presented act itself; a stand-in's answer is a different act, attributed to the stand-in, and establishes nothing about the party it imitates. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- The pyramid, from its wide base: many unit tests (one function,
  stated inputs, asserted outputs), fewer integration tests
  (parts together, a real file, a real database), few end-to-end
  tests (the whole service, as a caller sees it), and regression
  tests kept from every bug ever found.
- A fixture is material prepared for a test, in unittest by setUp,
  and removed by tearDown. A mock, or double, replaces a
  dependency with stated answers; unittest.mock patches the name
  where it is looked up.
- Coverage counts executed lines over total lines; the trace
  module counts executions per line.
- Type hints annotate a function's contract; the runtime does not
  enforce them, and checkers like mypy or Pyright, named here as
  the roadmap names them, are what read them. A linter reads code
  for faults of form; a formatter rewrites form to one style;
  logging writes the diary at levels, and a debugger, named here,
  is how a human walks a failing run.
- The debugging discipline this lesson performs is the oldest
  one: reproduce the failure in a test first, then fix.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Write three unit tests for a tiny module and run them; state
   what each asserts.
2. Reproduce a bug: write a function with a planted fault, write
   the test that catches it, run the suite and read the failure,
   then fix and watch it pass.
3. Use a fixture: a test whose setUp writes a small file and whose
   test reads it through the code under test; state what the
   fixture guarantees.
4. Double a dependency: patch a function with a stated answer, run
   the test, and state in one sentence what the pass does not
   establish.
5. Check a property: generate a hundred random lists with a fixed
   seed and assert sorted output is non-decreasing with the same
   length; state the seed's role in the run's repeatability.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your
Node ID: an additional resource, presented for this lesson. Under
the boundary rule, as free as it can be up to the point where
additional resources must be presented for the lesson, the payment
stands here, inside the lesson, at the act that needs the resource,
with its cost stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts,
  teardown. 14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the
  workstation acts and issues the completion receipt. 1 full
  evaluation at 0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain
length (14 receipts standing) measured 70 to 92 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.14 to
0.17 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
production term converts measured machine time at the provisioner's
metered rate when the production provisioner stands; in this
staging bundle the term is carried as measured, with its
measurement named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus
the measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing
StegLearn validation act (graded validation of the lesson's
receipts) is priced at $0.50, as it is across StegLearn. It is not
part of this lesson's gate; it is named here so the stack hides
nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is
the determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived
only in the instance.

The twelve receipted command acts:

1. Write calc.py: the module under test, add, divide with its
   refusal, and clamp.
2. Write test_calc.py: four unit tests over calc.
3. Run the suite: four tests, each ok, under unittest (whose
   TestCases run under pytest unchanged, stated on the face
   because pytest does not stand on this host).
4. Write buggy.py, its catching test, and expect_fail.py, the
   harness that asserts the suite fails exactly once.
5. Run the harness: tests run 1, failures 1, errors 0; the suite
   caught the bug, as written to do. The harness exits 0 only on
   that exact failure count.
6. Write and run the fixture test: setUp writes the numbers file
   (3, 5, 2) in a temporary directory; readsum reads it through
   the code under test; the total is 10; tearDown removes the
   directory.
7. Write and run the mock test: the double answers 42 in the real
   function's place; the suite passes; the act's own output line
   states the limit: the double answered; the real function never
   ran.
8. Write and run cover.py: trace counts calc.py's executions
   under the suite: 12 code lines, 10 executed, 83 percent,
   printed beside its own caption: a signal, not proof.
9. Write and run typed.py: the hints read back as data; the
   checked call answers 5; the unchecked call, two strings into
   an int-annotated function, answers '34'; the runtime enforced
   nothing.
10. Write make_mess.py and lint.py, and run the lint: messy.py
    stands with its faults placed deliberately; the findings are
    3: line 1 trailing whitespace, line 2 too long at 94
    characters, line 3 trailing whitespace.
11. Write and run logged.py: the good division prints 5.0; the
    refused one returns None and writes exactly one ERROR line to
    app.log, counted by grep: 1.
12. Write and run prop.py, and hash the lab: the seeded generator
    (seed 2026) makes 200 cases; the sorted property holds on all
    of them, failures 0; the lab's files hashed into the receipt.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the
same rule the core lessons' badges already follow. Then the
instance is torn down. What you keep is the record: your receipts,
which any later instance replays, and which a grader can recompute
without trusting the instance, this page, or this lesson.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are
exactly the acts performed, under the named Node ID, with the
exits and output hashes shown; that the workstation's state at any
point is the fold of those receipts, reproducible by replay on a
fresh instance; and that the price of the gated part is the sum of
the stack shown at the gate.

What it does not prove: that the learner's code is correct. A
suite proves the assertions it contains over the cases it ran; the
lesson's own coverage act states the limit on its face. Nor does
it demonstrate pytest, hypothesis, coverage.py, ruff, or mypy in
operation: those tools do not stand on this host, the disciplines
were performed with the standard library, and running the named
tools themselves is a remainder. It does not prove the staging
prototype is the production workstation: the prototype's instance
is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for coverage: what does the number bound in a
   test suite, what does replay coverage bound on a chain, and
   what does neither grade?
2. Which row of the table records an absence instead of a mapping,
   and to whom is a stand-in's answer attributed in the record,
   where a mock's answer is credited to the suite?
3. The expect_fail harness exits 0 only when the suite fails
   exactly once. From the pieces: what kind of test is the
   catching test, once the bug is fixed and the test is kept?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The coverage act's receipt is among them. What do its
   lines establish about calc.py, exactly, and under whose Node ID
   do the acts stand attributed?
6. A suite passes with a dependency doubled throughout. State what
   stands proven about the program, and what the first integration
   test must do that no unit test in the suite did.
