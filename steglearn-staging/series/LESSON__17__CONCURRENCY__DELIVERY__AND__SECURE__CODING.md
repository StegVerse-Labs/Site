# Lesson 17: Concurrency, Delivery, and Secure Coding

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 17, the phase's closing lesson. It
binds the roadmap's remaining Phase 1 statements: Python's
concurrency basics (processes, threads, async/await, queues), its
continuous integration and delivery topic (GitHub Actions,
automated tests, dependency checks, reproducible builds), and its
secure-coding topic (input validation, output encoding, least
privilege, safe error messages, secrets management), and it
carries the delivery side of the roadmap's Project 1, including
the threat-model README the project requires.

Phase 1's assessment sentences land here and in the assessment
below: tests running automatically, no secrets in the record,
dependencies pinned, and every security decision explainable.

## What this lesson teaches

Concurrency with its failure shown, not described: a locked
counter standing at exactly 10,000, and the same work raced, with
a yield placed between the read and the write, landing at a few
thousand of 10,000 intended, the lost updates decided by an
interleaving that left no trace. Processes passing copies through
a queue; coroutines gathered in order; a service fetched
concurrently by a thread pool. Then delivery: the CI workflow
written as a file and read back as data, dependencies pinned at
exact versions, every module compiled. Then the secure-coding
five: a boundary guard refusing four names in four stated ways; a
secret generated inside its act so its value stands in no file and
no receipt; a safe public error with its detail in the log; and
the threat-model README, five sections, three threats with their
mitigations, drafted in the lab.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Many hands, one record, nothing leaked

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A lock | A lock makes a read-modify-write indivisible: while one thread holds it, others wait, and the total at the end is a fact instead of a hope. | A claim is the lock at the record scale: work is checked out by one lane, and the checkout stands in the record where every other lane can read it, so two lanes never grade the same item as theirs. The mapping: both make an indivisible interval visible, one in a running process, one in the record. |
| A process and a queue | Processes share nothing by default; they communicate by messages through a queue, each message a copy, so no shared memory exists to corrupt. | Lanes are separate chains that share nothing by default; what passes between them passes as filings on the record, each readable by all, none editable by another. The mapping: isolation by default, communication by stated messages, in an operating system and in the ecosystem alike. |
| Async and await | One thread, many waitings: a coroutine runs until it awaits, yields the thread to another, and resumes when its answer stands. The interleaving is written in the code, at the await points. | A lane's cadence is the same shape at the record scale: a lane works until it waits on another chain, and its next act begins when the awaited receipt stands. The mapping: both proceed by named waiting points, never by a second invisible hand. |
| Continuous integration | Every push runs the suite on a clean machine: the workflow file states the trigger, the steps, and the tools, and the run's result stands beside the commit it graded. | Every filing in the ecosystem is graded against the record it joins: conformance proved in the suite itself, receipts replayable by any lane. The mapping: both refuse to let work stand ungraded, and both put the grading where the work lands, not in a later ceremony. |
| A pinned dependency | requirements states exact versions: the build tomorrow resolves to the same code as the build today, and an unpinned dependency is a change no one made on purpose. | A suite's manifest pins its members by hash: the derivation is reproducible because every part is named by its content. The mapping: reproducibility is a property of stated versions and hashes, never of a machine's current mood. |
| Secrets management | A secret is read from the environment at run time, never written in source, never printed in a log; its value stands in no file in the repository, and a leaked one is cured by rotation, not deletion. | A credential in the ecosystem is sealed under a reference and released by a governed act: the record carries the reference and the release's receipt, never the value. The mapping: both keep the value out of every durable text, and both treat the reference, not the value, as the thing that travels. |
| The race's interleaving | The lost updates in a race are decided by an interleaving no one chose and nothing recorded: run it again and different updates are lost, and the program's own outputs cannot say which. | ABSENT_NAMED. A crossing's order is its position in the chain, stated and permanent; two acts never interleave, because each stands at one sequence with one predecessor. What the race leaves to a scheduler, the record states as a position. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- Threads share one memory inside one process; a race is two
  threads reading and writing one value with the update lost
  between the read and the write; a Lock restores the fact.
  Processes share nothing; multiprocessing's Queue passes copies
  of messages between them.
- asyncio runs coroutines on one thread: await names the yielding
  points, gather runs several to their answers, and an
  asyncio.Queue passes work in order.
- A CI workflow is a YAML file under .github/workflows: triggers
  (on push, on pull_request), jobs, and steps, each step a stated
  command whose failure fails the run. Dependencies are pinned
  with == in requirements.txt.
- Secure coding, in the roadmap's five terms: validate input at
  the boundary (Lesson 16's discipline, here applied to names);
  encode output for its context; run with least privilege (this
  workstation's acts run with a pinned, minimal environment);
  answer errors safely (the public answer names no internals; the
  detail goes to the log); and manage secrets as the table
  states.
- A threat model names assets, threats, and mitigations in
  writing, in the project's own README, which this lesson drafts.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present (the CI act is a file you write and read back; no account
is needed). Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Lock a counter: four threads adding 2,500 each under a lock;
   state the total and what made it a fact.
2. Race it: the same work with a yield between read and write and
   no lock; state the totals you got and what decided them.
3. Write the workflow: a CI file that runs a test suite on push
   and on pull_request; read it back as data and count its steps.
4. Guard a name: a validator that accepts a plain name and refuses
   climbing, separators, overlength, and emptiness, each with its
   reason.
5. Hunt the secret: write a program that reads its key from the
   environment, run it with a generated key, then search your
   files for the key's value and state where it does not stand.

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
length (14 receipts standing) measured 65 to 73 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.13 to
0.14 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write and run threads.py: four threads, 2,500 increments each,
   under a Lock: the counter stands at exactly 10,000. The lock
   made the total a fact, not a hope.
2. Write and run race.py: the same work with no lock and a yield
   between the read and the write. Two runs land at a few
   thousand of 10,000 intended (2,504 and 2,501 in the staging
   scratch runs; the totals are the scheduler's and will differ
   on every run). The act's own line stands in the output: of
   10,000 intended, the interleave decided, and it left no trace.
3. Write and run proc.py: two processes and one queue: the
   squares 0 to 81 arrive whole, in order, as copies; nothing was
   shared but the messages.
4. Write and run async.py: three coroutines gathered in their
   stated order; a queue drained in the order it was fed.
5. Write and run client.py: a server standing only inside the
   act, three paths fetched concurrently by a thread pool, the
   answers sorted; the server dismissed by the same act that
   raised it.
6. Write the CI workflow at .github/workflows/ci.yml and read it
   back as data: workflow ci; jobs ['test']; steps 5. The
   workflow is a file in the lab, graded like any other file.
7. Pin the dependencies: requirements.txt states requests and
   pyyaml at exact versions; deps.py reads it back: two pinned,
   none unpinned.
8. Compile every module in the lab with py_compile: every module
   compiles; the workflow file listed in place.
9. Write and run guard.py: five names, five verdicts: 'notes'
   accepted; '..' refused for climbing; 'a/b' refused for the
   separator; forty-one characters refused as too long; the empty
   name refused as empty. Each refusal carries its reason.
10. Write uses_key.py and run the secret act: the key is generated
    inside the act itself, so its value stands in no command
    text, no receipt, and no file; the program reports the key
    presented, at length 16; the grep afterward finds the
    variable's name in exactly one place, the environment read.
11. Write and run errors.py: the good record answers its name;
    the broken one gets the safe public answer (the request could
    not be completed); the detail stands in errors.log, counted
    by grep: exactly 1 ERROR line.
12. Write the README and hash the lab: five sections standing
    (Setup, Usage, Tests, Known limitations, Threat model), the
    threat model naming three threats with their mitigations;
    the lab's files, the workflow among them, hashed into the
    receipt.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the
same rule the core lessons' badges already follow. Then the
instance is torn down. What you keep is the record: your receipts,
which any later instance replays, and which a grader can recompute
without trusting the instance, this page, or this lesson.

Phase 1 closes here. Its assessment sentences, answered from the
record of Lessons 09 to 17: the core logic of the phase's services
carries its coverage signal (Lesson 14 measured 83 percent on its
module and named the number a signal, not proof); the tests of
Lesson 14 are written to run automatically on each change under
Lesson 17's workflow; no secret stands in any act's text or output
(Lesson 17's secret act generated its key inside the act, so the
value stands in no receipt); dependencies stand pinned and
documented (Lesson 17's requirements act); and every route,
constraint, and security decision of Lesson 16's service is
explained on that lesson's face. What remains of the roadmap's
Project 1 is assembly under one roof, named in the bundle report's
remainders.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are
exactly the acts performed, under the named Node ID, with the
exits and output hashes shown; that the workstation's state at any
point is the fold of those receipts, reproducible by replay on a
fresh instance; and that the price of the gated part is the sum of
the stack shown at the gate.

What it does not prove: that the learner's repository is safe. The
workflow was written and read back, not run by GitHub; the race's
totals are the scheduler's and will differ on every run, which is
the lesson, not a defect; and the threat model is a draft of three
threats, not an assessment of a real service. It does not prove
the staging prototype is the production workstation: the
prototype's instance is an isolated directory on one host, and the
production provisioning is a named remainder.

## Assessment

1. State the mapping for a claim: what interval does a lock make
   indivisible, what does a checkout make visible, and where does
   each stand to be read?
2. Which row of the table records an absence instead of a mapping,
   and what states an act's order in the record, where the absent
   thing would have decided it silently?
3. The race lost most of its updates though every thread ran the
   same correct-looking lines. From the pieces: between which two
   operations was the update lost, and what single change made
   the locked run exact?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The secret act's receipt is among them. What does its
   output establish about the key, exactly, and under whose Node
   ID do the acts stand attributed?
6. Phase 1 closes. State its assessment sentences back as your own
   standing: coverage as a signal with its number named; tests
   running on every change; no secret in the record; dependencies
   pinned; and for Lesson 16's service, one route, one constraint,
   and one security decision, each with its reason.
