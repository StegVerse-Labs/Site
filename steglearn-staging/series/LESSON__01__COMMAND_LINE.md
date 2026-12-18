# Lesson 01: Command Line Foundations

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 01. Staging slice 01: this lesson is the first of
the series and the one that runs the whole loop end to end, free
reading and on-device practice, then a resource gate, then a
provisioned workstation, then a per-lesson completion receipt, a
badge, and teardown.

## What this lesson teaches

The command line is the first practice territory of Phase 0: the place
where a learner first directs a machine act by act and reads what the
machine says back. This lesson teaches the working set: where you
stand (pwd), what stands here (ls), moving (cd), making and removing
(mkdir, rm), copying and renaming (cp, mv), reading (cat), searching
(grep, find), permissions (chmod), watching processes (ps), fetching
(curl), and joining acts together (pipes and redirection).

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline keeps
its own terms; the mapping is what lets two disciplines talk about the
same machinery on named ground. Where no counterpart exists, the
column records the absence and says so: ABSENT_NAMED. Nothing is
forced into a mapping it does not have.

## Part 1 (free): reading

### The two forms of a working session

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A session | A long-lived shell process holds your place in its own memory: current directory, variables, history. Close the process and the place is gone. | The session is a fold of receipted acts under your Node ID. Your place is the last acts standing on the record: spin up a new instance and it replays the receipts to the last one, and you stand exactly where the record stands. |
| Files | Mutable contents on a disk, changed in place. What a file said an hour ago is gone unless something copied it. | Contents are named by their hash. Each change is an act with a receipt naming the content it produced, so the current tree is a fold of the acts, and any earlier state the receipts name can be materialized again. |
| Your identity at the machine | A username and an environment the process inherited, invisible in the work itself. | The Node ID presented at spin-up, carried on every receipt the session produces. Attribution is part of the act, not a log kept elsewhere. |
| Exit codes | A number handed back to whatever launched the command, checked or ignored as that caller pleases. | Part of the act's receipt: the command, its exit, and the hash of what it output stand together, and downstream acts grade against them. |
| A standing process between acts | Normal: daemons and servers sit resident, holding state, waiting. | ABSENT_NAMED. Between acts there is no standing process and no resident state. What persists is the record; an instance is born by the act that needs it and dies with it. The absence is the form, recorded here rather than mapped to a counterpart it does not have. |

### The working set, in words

- pwd prints the working directory: the directory your acts address
  when they name no other. ls lists what stands in it.
- cd changes it. mkdir makes a directory; rm removes; both are acts
  with consequences, and rm has no undo in the traditional form, which
  is one reason the receipted form receipts before it forgets nothing.
- cp copies, mv moves or renames. cat reads a file whole. grep
  searches contents line by line; find searches the tree by name and
  property.
- chmod changes who may read, write, or execute a file: the
  machine's own small governance, stated in the file's mode.
- ps shows the processes standing now. curl fetches from an address
  and shows what answers.
- A pipe (|) hands one act's output to the next act's input;
  redirection (>) writes output into a file. Joining small acts is
  the command line's whole method.

## Part 2 (free): practice on your own device

These five acts run in any terminal you already have: a laptop, a
school machine, or Termux on a phone. Nothing additional is
presented, so under the series' boundary rule they are free, and they
are the same acts the workstation part receipts.

1. Stand somewhere and look: pwd, then ls. Name, in one sentence,
   where you are standing and what stands there.
2. Make a tree: mkdir -p practice/notes, then cd into it and pwd
   again. State what changed.
3. Write with redirection: use printf to write two lines naming what
   pwd and ls do into practice/notes/commands.txt, then cat the file
   back.
4. Search what you wrote: grep -c for a word that appears in both
   lines, then sha256sum the file. The hash names the content; change
   one character and re-run, and watch the name change.
5. Join two acts: ls piped to a count (ls | wc -l). State what the
   pipe carried and what the second act did with it.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your Node
ID: an additional resource, presented for this lesson. Under the
boundary rule, as free as it can be up to the point where additional
resources must be presented for the lesson, the payment stands here,
inside the lesson, at the act that needs the resource, with its cost
stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts, teardown.
  14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the workstation
  acts and issues the completion receipt. 1 full evaluation at
  0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host the
workstation's spin-up with full replay measured 72 to 122 ms of wall
time across chain lengths from 0 to 401 receipts, and a full teardown
and spin-up cycle about 0.2 s (stegvm/TIMEOUT__EVALUATION.md, measured
2026-12-16). The production term converts measured machine time at
the provisioner's metered rate when the production provisioner
stands; in this staging slice the term is carried as measured, with
its measurement named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus the
measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this slice; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing StegLearn
validation act (graded validation of the lesson's receipts) is priced
at $0.50, as it is across StegLearn. It is not part of this lesson's
gate; it is named here so the stack hides nothing.

In this staging slice the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the live
face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is the
determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new instance
up replays the receipts to the last available receipt, so the
instance is stateless and the record is the state; teardown destroys
the instance and loses nothing, because nothing lived only in the
instance.

The twelve receipted command acts are the practice acts of Part 2,
performed in the workstation and carried further: pwd and ls; mkdir;
cd; the printf write; cat; grep; sha256sum; a cp backup of the file;
find over the tree; chmod on the notes file; a final ls -la. Each act
stands on your chain with its command, its exit, and the hash of its
output.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this lesson
turns to Completed for your Node ID on that receipt, the same rule
the core lessons' badges already follow. Then the instance is torn
down. What you keep is the record: your receipts, which any later
instance replays, and which a grader can recompute without trusting
the instance, this page, or this lesson.

A first form of this workstation stands demonstrated in staging
(stegvm/DEMO__RECEIPTS.md): spin-up, the first acts, teardown, a
second spin-up replaying to the last receipt, and the folded state
matching the pre-teardown state, MATCH.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the learner understands the command
line. The receipts prove performance, not comprehension; the
assessment below is where comprehension is presented, and graded
validation of it is the separate $0.50 act. It does not prove the
staging prototype is the production workstation: the prototype's
instance is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for a session: what holds your place in the
   traditional form, and what holds it in the StegArchitecture form?
2. Which row of the table records an absence instead of a mapping,
   and why is the absence recorded rather than filled?
3. In Part 2, act 4: your file's hash changed after you changed one
   character. What, exactly, does the hash name, and what would two
   identical hashes on two different machines establish?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. Which receipts are the spin-up and the teardown, what
   does the completion receipt bind to, and under whose Node ID do
   the acts stand attributed?
6. A learner tears down the workstation mid-lesson and spins up a
   new instance. State, from the form, where they resume and what, if
   anything, was lost.
