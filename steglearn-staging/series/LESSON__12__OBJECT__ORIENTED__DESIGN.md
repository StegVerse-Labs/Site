# Lesson 12: Object-Oriented Design

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 12. The roadmap's fourth Python
topic is object-oriented programming and design: classes,
composition, interfaces and protocols, dataclasses, and the SOLID
basics. A class is a decision about what travels together: the
data a thing carries and the operations that belong with it.
Design is the discipline of making those decisions so a program
can change in one place without breaking in ten.

## What this lesson teaches

The object mechanisms, performed, and the design discipline
measured by behavior: a class with its instances; composition over
inheritance; a protocol satisfied by shape by two unrelated
classes; a frozen dataclass whose equality and hash derive from
its content; a before-and-after pair proving a single-
responsibility refactor preserved behavior line for line; and
name mangling demonstrated as a renaming, not a lock, which is
where the lesson's absence row comes from.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Bundling state with the operations that own it

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A class and an instance | A class defines fields and methods once; each instance carries its own field values and answers the class's methods. The class is the program's statement of what a thing of this kind is. | A record kind is stated the same way: the entry kinds of a chain, with their fields, are the chain's statement of what can stand in it. The mapping: both define the kinds before any instance of them stands, and both judge an instance against its kind's statement. |
| Composition over inheritance | A Notebook has Notes; it is not a kind of Note. Composition assembles capabilities from parts; inheritance takes a parent's whole shape, wanted or not. | A suite is composed of members under a manifest; it is not a subclass of a template, it is derived from one, with the derivation recorded. The mapping: assemble from named parts whose identities stay visible, rather than inheriting a shape whose parts hide inside it. |
| An interface, a protocol | A protocol names the methods a thing must answer, without naming its class. Code written against the protocol accepts anything that satisfies it, checked by shape, not by descent. | A crossing names the evidence it accepts by its predicate, not by who presents it: any presenter whose act satisfies the predicate is graded on the act. The mapping: in both forms the contract is the shape of the answer, and identity or lineage is not the contract. |
| A dataclass | A class whose equality, hashing, and printing are derived from its fields: two instances with the same field values are equal, and frozen=True makes them unchangeable, fit to be keys and set members. | A receipt's identity is derived from its content the same way: the hash is computed from the entry, and two presentations of the same content are the same entry. The mapping: identity derived from content, not assigned by a registry, is what makes equality checkable by any holder. |
| Single responsibility | One class, one reason to change. A class that stores, formats, and decides will be edited for three masters and broken for each in turn. | One act, one disposition: a crossing grades one presentation and receipts one outcome, and a component that both proposes and grades its own proposal is refused by the form. The mapping: separate the parts that change for different reasons, in a program and in a record alike. |
| Dependency inversion | High-level code depends on the protocol, not on the concrete class: the report depends on something renderable, not on the Note class by name. | A determination depends on the record's predicates, not on the presenter's machinery: the grader reads the chain, not the instance that wrote it. The mapping: depend on the stated contract, so either side can be rebuilt without the other's permission. |
| State hidden by encapsulation | A double underscore asks the runtime to keep a field private: name mangling renames it, convention protects it, and the object's interior is treated as its own affair, invisible to the rest of the program. | ABSENT_NAMED. Within the record nothing is hidden by a naming convention. An act's inputs, outputs, and exit stand in its receipt for any grader to read; what is protected is protected by custody and scope, named as such, never by a prefix that merely asks to be respected. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- A class is defined with class; __init__ sets the instance's
  fields from the arguments; methods take self first and work on
  the instance's own fields. Composition is a field whose value
  is another object: the Notebook's list of Notes.
- A protocol, from the typing module, is a class of method
  signatures; a class satisfies it by having those methods, with
  no inheritance declared.
- A dataclass, from the dataclasses module, generates equality and
  representation from the fields; frozen=True refuses assignment
  after creation and makes instances hashable, and an assignment
  attempt raises FrozenInstanceError.
- Name mangling: an identifier with two leading underscores is
  rewritten to include the class name, so v.__code fails and
  v._Vault__code succeeds; the lesson demonstrates that this is a
  renaming, not a lock.
- The SOLID basics, in the order this lesson uses them: single
  responsibility, open for extension and closed for modification,
  Liskov substitution (a subtype must answer where its parent
  answered), interface segregation, and dependency inversion.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Define a small class with two fields and one method that
   summarizes the instance; make two instances and print both
   summaries.
2. Compose: a holder class whose field is a list of the first
   class's instances, with a method that counts them and one that
   lists their titles.
3. Satisfy a protocol: declare a one-method protocol, write two
   unrelated classes that answer it, and pass both to one function
   typed against the protocol.
4. Freeze a record: a frozen dataclass with three fields; show two
   equal instances comparing equal, and catch the refusal when
   you try to change a field.
5. Test the privacy: a class with a double-underscore field; try
   to read it by the plain name, read the error, then read it by
   its mangled name, and state what the underscores actually did.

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
length (14 receipts standing) measured 65 to 97 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.13 to
0.19 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write note.py: the Note class, a title and a body, and a
   summary method that counts the body's characters.
2. Run note.py: two summaries stand: chains (29 chars), scopes
   (30 chars).
3. Write compose.py: the Notebook, holding Notes by composition.
4. Run compose.py: the two summaries again, then count 3 and the
   three titles named: chains, scopes, records.
5. Write proto.py: the Renderable protocol, and TextNote and
   CountCard, two classes that satisfy it by shape alone.
6. Run proto.py: both render through one function that asks only
   for the protocol; neither class inherits it.
7. Write record.py: the frozen dataclass Record, name and qty.
8. Run record.py: equal by content True; same hash True; the
   assignment refused, FrozenInstanceError caught and named.
9. Write before.py: ReportAll, one class storing, formatting, and
   deciding, three jobs in one body.
10. Write after.py: Store, Formatter, and Report, the same work
    in three classes of one job each.
11. Run both: the outputs agree line for line: Ana: 14, Bao: 9,
    total: 23, twice. The refactor preserved the behavior; that
    agreement, receipted, is what a refactor owes.
12. Write and run hidden.py, and hash the lab: the check passes
    True and fails False; the plain name raises AttributeError,
    its message quoted (the name is mangled, not hidden); the
    mangled name answers 1234; the lab's six files hashed into
    the receipt.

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

What it does not prove: that the learner's designs are good.
Design quality shows over change, not in one run; the receipts
prove the mechanisms behave as stated, and the before-and-after
pair proves only that this refactor preserved this behavior. It
does not prove the staging prototype is the production
workstation: the prototype's instance is an isolated directory on
one host, and the production provisioning is a named remainder.

## Assessment

1. State the mapping for a protocol: what does code written
   against a protocol accept, and what does a crossing accept, and
   what is not the contract in either?
2. Which row of the table records an absence instead of a mapping,
   and by what named means is a thing protected in the record
   where the absent convention would have merely asked?
3. The frozen Record's two instances compare equal and hash equal.
   From the pieces: what are equality and identity derived from,
   in the dataclass and in a receipt?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The act running before.py and after.py stands among
   them. What does its output establish about the refactor, and
   under whose Node ID do the acts stand attributed?
6. A class stores records, formats them, and decides which may be
   shown. Name the principle it violates, and state the
   ecosystem's version of the same violation.
