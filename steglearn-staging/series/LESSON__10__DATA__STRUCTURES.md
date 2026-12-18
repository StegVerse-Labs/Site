# Lesson 10: Python Data Structures

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 10. Lesson 09 named single values;
this lesson teaches the roadmap's second Python topic, the
structures that hold many: strings, lists, tuples, sets,
dictionaries, and the two disciplines built from lists, the stack
and the queue. Every program past a page long is mostly the care
of collections: how records are kept, found, ordered, and
combined. The lesson works one small dataset throughout, a stall's
daily scores, so every structure is judged on the same material.

## What this lesson teaches

The working collections of Python, performed on one dataset:
parsing CSV text into record tuples; folding a list to its total,
mean, and top under a key; set operations answering membership
questions; one list serving under the stack discipline and the
queue discipline in turn; and the alias, the shared mutable object
behind two names, met directly and then refused by a copy. The
closing act recomputes the dataset's summary from the file, so the
lesson ends where a grader would: at the fold.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Keeping many values, and finding them again

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A list | An ordered, changeable sequence. Items stand by position; append adds at the end; the order is the order the program made. | A chain is an ordered sequence of receipts, each standing by its sequence number, append-only at the head. The mapping: order is part of the content in both; a list in memory can be rewritten in place, and a chain cannot, which is why the chain can be graded later and the list cannot. |
| A tuple and immutability | A tuple is a sequence that cannot change after creation. Code that holds a tuple knows no one will quietly edit it. | A receipt is immutable the same way: written once, and any later act refers to it by hash rather than editing it. The mapping: immutability is what lets a holder rely on a value without watching it. |
| A dictionary | Key to value: a name looks up its entry directly. The dictionary is how a program keeps records with fields. | A record is looked up by its identifier the same way: the pair ID names the pair, the hash names the entry. The mapping: both replace searching with naming; the record form adds that the thing named cannot be swapped under its name. |
| A set | An unordered collection of distinct values, with membership, intersection, and difference as its native operations. | A fold over a chain answers set questions the same way: which Node IDs appear, which pairs two chains share, which entries one chain holds that another lacks. The mapping: the operations are identical; the record form performs them over material that cannot be edited while the question is asked. |
| A stack and a queue | A stack serves last-in first; a queue serves first-in first. Both are disciplines over a sequence: which item is served next is decided by the discipline, not by the items. | A work queue in the ecosystem is claimed first-in first under its governance, and a lane takes the head, never a favorite from the middle. The mapping: a serving discipline stated in advance is what makes the next item determinable by any reader, in a data structure and in a queue of work alike. |
| Sorting and aggregation | sorted orders a collection by a key; sum, min, max, and len fold it to a single value. The fold discards the items and keeps the answer. | A fold of receipts is the same operation with the items kept: the state is the fold of the chain, and any intermediate fold can be recomputed because nothing was discarded. The mapping: aggregation answers from the whole; the record form keeps the whole, so the answer can be re-derived, not just believed. |
| Aliasing | Ordinary and invisible: two names bound to the same mutable object. Append through one name and the other name's value changes too, with no line anywhere saying so. | ABSENT_NAMED. Nothing in the record aliases. A later act names the entry it means by hash; copying a reference copies the name of the content, never a second handle on a thing that can change under it. An act that would change content writes a new entry, and the old one stands. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- A string is a sequence of characters, and it is a sequence like
  a list: indexing takes one character, slicing takes a run, and
  len counts. A list is ordered and changeable: append, insert,
  remove, and indexing from either end. A tuple is ordered and
  fixed.
- A dictionary maps keys to values: d[key] reads, assignment
  writes, .items() walks the pairs, and a missing key raises
  KeyError unless .get() is asked, which answers None or a default
  instead.
- A set holds distinct values: add, in, and the operators & for
  intersection, | for union, and - for difference.
- A stack is a list used at one end only, append and pop; a queue
  is a list served from the front, or collections.deque where the
  front must be fast.
- sorted takes a key function; max and min take one too, and on a
  tie they answer the first item that stands. Every structure is
  chosen by the questions the program will ask of it: order,
  lookup, uniqueness, or serving discipline.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Make the dataset: write five name and score lines into a small
   file, read it back, and split each line into a pair; state what
   split returns.
2. Fold it: compute the total, the mean, and the top score with a
   key; state what max answers when two scores tie.
3. Ask set questions: from two lists of names, compute who appears
   in both, in either, and in only the first; state which operator
   did each.
4. Serve both ways: push three items on a stack and pop them;
   enqueue three and serve them; state the orders and the
   discipline that decided each.
5. Meet the alias: bind two names to one list, append through the
   second, and read the first; then copy the list and repeat;
   state the difference between binding and copying.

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
length (14 receipts standing) measured 66 to 79 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.14 to
0.16 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write the dataset: scores.csv, five names and scores under a
   header (Ana 14, Bao 9, Cy 17, Dee 12, Eli 17).
2. Write parse.py: CSV in, record tuples out, the score converted
   to an integer by the reader.
3. Run parse.py: 5 records; first ('Ana', 14); last ('Eli', 17).
4. Write transform.py: the fold over the records.
5. Run transform.py: total 69, mean 13.8, top ('Cy', 17), Cy
   standing first among the two 17s; the names sorted.
6. Write sets.py: two visiting lists and the set questions.
7. Run sets.py: 6 visits, 4 unique; both ['Cy']; either four
   names; passed only ['Ana', 'Dee'].
8. Write stackqueue.py: one list under both disciplines.
9. Run stackqueue.py: the stack pops 'third' and stands at two;
   the queue serves 'Ana' and leaves two waiting.
10. Write alias.py: two names on one list, then a copy.
11. Run alias.py: a grows through b and does not grow through c;
    b is a answers True; c is a answers False.
12. Write and run digest.py, and hash the lab: records 5, total
    69, mean 13.8, top Cy 17, recomputed from the file, with the
    lab's files' hashes standing in the receipt.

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

What it does not prove: that the learner will choose the right
structure in a program of their own. The receipts prove these
structures behaved as stated on this dataset; the choice under new
questions is the assessment's subject. It does not prove the
staging prototype is the production workstation: the prototype's
instance is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for a fold: what does an aggregation keep and
   discard in the traditional form, and what does the record's
   fold keep that changes the answer's standing?
2. Which row of the table records an absence instead of a mapping,
   and by what name does a later act refer to content where the
   absent thing would have given it a second handle?
3. The top score is a tie at 17. From the pieces: which name does
   max answer, and what decides it?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The alias act's receipt is among them. What do its
   output lines establish about b and c, and under whose Node ID
   do the acts stand attributed?
6. A program must serve requests in the order they arrived, and
   another must unwind its most recent step first. Name the
   discipline each needs, and the queue in the ecosystem whose
   claiming follows one of them.
