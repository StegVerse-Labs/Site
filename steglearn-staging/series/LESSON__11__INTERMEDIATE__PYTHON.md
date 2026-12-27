# Lesson 11: Intermediate Python: Exceptions, Modules, and Generators

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 11. The roadmap's third Python topic
is the intermediate layer: exceptions, modules, packages,
comprehensions, iterators, and generators. These are the
mechanisms that decide how a program fails, how it is divided into
parts other programs can use, and how it works on sequences too
long to hold at once. A program that cannot say how it refuses is
not finished; a program in one file is not yet software.

## What this lesson teaches

The intermediate mechanisms, performed: division under the
four-part guard, with the finally clause writing the attempt's
record in all cases; a package built and imported by its dotted
name; the three comprehensions; a generator suspended between
yields and resumed exactly there; an iterator class ending in
StopIteration; and a custom exception, the program's refusal in
its own vocabulary.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Refusals, parts, and lazy sequences

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| An exception | A refusal raised at the point a condition fails, carrying a type and a message, caught by whichever handler the program placed. Uncaught, it ends the program and prints its trace. | A DENY is a refusal issued at a crossing, carrying its failed predicate, so the refusal itself is a record with the reason named. The mapping: both refuse at the point of failure and carry the reason with them; the record form keeps the refusal where a program keeps only the branch it took after catching. |
| try, except, else, finally | The four-part shape of guarded work: attempt; on refusal, handle; on success, proceed; in all cases, the closing act runs. finally is where the record of the attempt gets written, success or not. | A crossing has the same shape: the presentation is attempted, graded, and receipted in all cases, the receipt written whether the disposition is ALLOW or DENY. The mapping: the closing act that always runs is where both forms put their honesty. |
| A module and a package | A module is one file of definitions; a package is a folder of modules under one name. Import is how a program states what it depends on, at its head, where a reader can see it. | A suite carries a manifest that names its members with their hashes: the same statement of what the whole depends on, at its head, checkable by a reader. The mapping: both make the parts list part of the artifact; the record form makes each part verifiable by hash, not just by name. |
| A comprehension | A fold or a map written inside the brackets of the collection it builds: [f(x) for x in xs if p(x)]. One expression states the source, the test, and the transform. | A fold over a chain written as one derivation: the state at a point is the fold of the receipts to that point, stated as a single rule. The mapping: both compress a loop into a statement of what the whole is, and both are read by expanding them back into the loop they abbreviate. |
| An iterator | An object that answers next values one at a time under a protocol: __iter__ and __next__, ending in StopIteration. The consumer never holds the whole sequence. | A chain is read the same way by a grader: entry by entry, each verified against the one before, the whole never trusted at once. The mapping: both replace holding everything with producing each piece on demand, in order, with the end named. |
| A custom exception | A class of refusal the program defines for its own conditions, so its handlers can distinguish its refusals from the runtime's. | A failed predicate is the same discipline: the ecosystem's refusals carry ecosystem predicates, named in the record's own vocabulary, distinguishable from a transport error. The mapping: a refusal in the domain's own terms is gradeable; a generic crash is not. |
| A generator suspended mid-iteration | Ordinary inside a running program: a generator pauses at each yield, holding its local state and its place in the sequence, resumable exactly where it stopped, for as long as the process lives. | ABSENT_NAMED. Nothing in the record suspends. A derivation that stops mid-fold leaves the receipts it stood on and the point it reached; a later act re-folds from the record, it does not resume a paused machine. Suspension is a state held by a process, and between acts no process stands. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- An exception is raised with raise and caught with except; the
  try block attempts, except handles the named kinds, else runs
  when no refusal came, and finally runs in all cases, which is
  where closing acts belong.
- A module is a file; import names it; from names one of its
  definitions. A package is a folder with an __init__.py, and its
  modules are imported by dotted name.
- A comprehension builds a list, a set, or a dictionary in one
  expression: a transform, a source, and an optional test.
- An iterator is any object with __next__; a class becomes
  iterable by defining __iter__ and __next__ and raising
  StopIteration at the end.
- A generator is a function with yield: calling it builds nothing,
  each next resumes it to the next yield, and its memory is the
  size of its working, not of the sequence. Laziness is the point:
  a generator over a million squares holds one square at a time.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Guard a division: write a function that divides and refuses
   zero with a named message, inside a try whose finally prints
   that the attempt was recorded; call it three ways and read the
   order of the lines.
2. Make a package: a folder with an empty __init__.py and one
   module of small functions; import it from a second file by its
   dotted name and use a function.
3. Write the three comprehensions: squares as a list, even squares
   as a dictionary, word lengths as a sorted list; expand one back
   into a loop and check they agree.
4. Walk a generator by hand: take the first three values of a
   squares generator with next, then the next three with a loop;
   state where the generator was between the two takings.
5. Build an iterator class: a countdown that yields its numbers
   down to 1 and then stops; state the exception that ends it and
   who raises it.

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
length (14 receipts standing) measured 68 to 71 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.14 to
0.15 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write risky.py: division under the four-part guard, the attempt
   recorded in finally.
2. Run risky.py: attempt recorded, 5.0; attempt recorded, the
   refusal named (division by zero); attempt recorded, 3.0. The
   recording precedes each outcome because finally runs in all
   cases.
3. Write the package: an empty textkit/__init__.py, the package
   marker.
4. Write textkit/tools.py: word_count, unique_words,
   longest_word.
5. Write and run main.py against the package: the sentence about
   the record holds 11 words; 5 unique, named in sorted order;
   longest 'record'.
6. Write comp.py: the three comprehensions.
7. Run comp.py: squares [0, 1, 4, 9, 16, 25]; even squares
   {0: 0, 2: 4, 4: 16}; lengths sorted [3, 4, 5, 6]; doubled
   [0, 2, 4, 6].
8. Write gen.py: the squares generator, taken in two takings.
9. Run gen.py: first three [0, 1, 4]; next three [9, 16, 25]
   summing to 50; the generator stood suspended between the
   takings, inside the one process that ran it.
10. Write iter.py: the Countdown class, iterable by protocol.
11. Run iter.py: tick 3, tick 2, tick 1, then the end named:
    iteration ended by StopIteration.
12. Write and run validate.py, and hash the lab: the nameless
    record caught with its message (record has no name); the named
    one accepted; the lab's files, the package's included, hashed
    into the receipt.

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

What it does not prove: that the learner's own programs refuse
well. These receipts prove the named refusals fired with the named
messages; the design of refusals in new code is the assessment's
subject, and Lesson 14 returns to it under test. It does not prove
the staging prototype is the production workstation: the
prototype's instance is an isolated directory on one host, and the
production provisioning is a named remainder.

## Assessment

1. State the mapping for finally: what runs there in a program,
   and what is written at a crossing in all cases, under either
   disposition?
2. Which row of the table records an absence instead of a mapping,
   and what does a later act do instead of resuming, when a
   derivation stopped halfway?
3. The generator's second taking began at 9, not at 0. From the
   pieces: what held the place between the takings, and what is
   the generator's memory proportional to?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The risky.py run's receipt is among them. What does
   its output establish about the order of the attempt line and
   the refusal, and under whose Node ID do the acts stand
   attributed?
6. A program reads a file that may not exist, in code with no
   handler anywhere. State what the reader of the failure gets in
   the traditional form, and what a grader gets when the same
   refusal is a crossing's DENY.
