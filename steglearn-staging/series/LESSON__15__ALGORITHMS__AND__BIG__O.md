# Lesson 15: Algorithms and Big-O

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 15. This lesson takes the roadmap's
software-engineering topic of data structures and algorithms:
arrays, hash maps, linked lists, trees, graphs, sorting,
searching, recursion, and Big-O. Every act in the lesson counts.
Where earlier lessons asked whether the output was right, this
one asks what the output cost, in operations, as the input grows,
because that count, and not the machine, is what decides whether a
program survives its own success.

## What this lesson teaches

Algorithmic cost, counted exactly: linear and binary search with
their comparison counts side by side; the hash map's one lookup
against the scan's ten thousand; a linked list built, inserted
into, and deleted from; a search tree whose in-order walk reads
sorted; a graph walked in the two disciplines of Lesson 10; two
sorts over the same reversed input, 1,770 comparisons against 184;
recursion with its call count exploding and then collapsing under
memoization; and the Big-O families read off computed counts, the
lesson closing with a choice among structures made from counts
alone, before any code ran.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Counting operations instead of admiring outputs

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| Linear search | Look at each element until the target appears: n comparisons in the worst case, and the count is the whole story. | Verifying a chain by folding every entry is the same honest linear work: the grader touches each receipt once, and the cost of verification is the length of the record. The mapping: both are linear because every element must be seen; neither pretends otherwise. |
| Binary search | On a sorted array, halve the field each step: about log2 n comparisons, bought by the precondition that the data stands sorted. | An anchor names a point in a chain so a grader can start from a verified position instead of the genesis: the same purchase, a precondition (the anchor's own verification) paid once, then logarithmic reach. The mapping: both trade a maintained precondition for a smaller count. |
| A hash map | A key is hashed to its bucket and the value read directly: one lookup by construction, independent of how many entries stand. | Content addressing is the same move: an entry is named by its hash, and the name resolves to the content directly, however long the chain stands. The mapping: the name is computed from the content, so finding is not searching. |
| Recursion and memoization | A function that calls itself on a smaller problem. Naive Fibonacci recomputes the same subproblems until the call count explodes; memoization stores each answer once and the count collapses. | A fold with materialized state is the same economy: the folded state is kept, so a new instance replays to the standing state instead of re-deriving every consequence from the genesis each time. The mapping: store what was computed, keyed by the question, and never pay for the same answer twice. |
| A tree and a graph | A tree is a hierarchy with one path to each node; a graph is nodes and edges with many paths, walked breadth-first by levels or depth-first by plunging. | A derivation is a tree over the record: a determination rests on entries, which rest on earlier entries, and a grader walks the derivation to its grounds. The mapping: both are walked, not scanned, and the walk's order is part of the method. |
| Sorting | Bubble sort compares neighbors and swaps: n squared comparisons on reversed input. Merge sort divides, sorts, and merges: n log n. Same input, same sorted output, counts an order of magnitude apart. | Two derivations of the same state can carry different costs the same way: the fold that replays every receipt against one that resumes from a materialized snapshot. The mapping: the answer does not grade the method; the count does. |
| The asymptotic limit itself | Big-O speaks of the limit as n grows without bound: a statement about infinity, proved by algebra, never by running the program. | ABSENT_NAMED. The record holds only finite folds: every chain that stands has a stated length, and every measured cost in this series is a count over a finite record. A growth claim is a derivation a reader can check, presented as one; it is never a fact the record contains. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- An array is a sequence with position access; a hash map trades
  the positions for keys. A linked list is nodes, each holding a
  value and the next node: insertion at the head is one rewiring,
  and finding is a walk.
- A binary search tree keeps smaller values left and larger
  right, so an in-order walk reads them sorted. A graph is
  vertices and edges; breadth-first search visits by distance
  using a queue, depth-first by depth using a stack, the two
  disciplines of Lesson 10 returning as walking orders.
- Sorting: bubble sort's comparisons on n reversed items are
  n(n-1)/2 exactly; merge sort splits the list in halves, sorts
  each, and merges with at most one comparison per element per
  level.
- Recursion needs a base case and a smaller call; memoization is
  a dictionary the recursion checks before computing.
- Big-O names growth families: constant 1, logarithmic log n,
  linear n, n log n, quadratic n squared; the counts in this
  lesson are computed exactly, and the family is read off the
  count's shape.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Count a linear search: instrument a scan of 1,000 values to
   print its comparison count for the last element and for an
   absent one; state the worst case as a formula.
2. Count a binary search on the same data, sorted; compare the two
   counts and name the precondition that bought the difference.
3. Build a three-node linked list, insert at the head, delete from
   the middle, and print the chain after each act.
4. Sort twice: bubble-sort a reversed list of 60 with counters on,
   then merge-sort it, and state both comparison counts.
5. Break a recursion: count the calls of naive Fibonacci at
   n = 18, then memoize it and count again; state what the
   dictionary bought.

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
length (14 receipts standing) measured 72 to 105 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.17 to
0.21 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write and run linear.py: over the values 0 to 999, the last
   found in exactly 1,000 comparisons; an absent value also costs
   1,000. (True, 1000) and (False, 1000): the count is the story.
2. Write and run binary.py: over 1,000 sorted values, the largest
   found in 10 comparisons; an absent value in 9. The precondition
   that bought the difference is named in the act's own text.
3. Write and run hashmap.py: the linear scan to the last of 10,000
   entries costs 10,000 comparisons; the hash lookup answers in
   one, by construction, and returns the same value.
4. Write and run linked.py: the chain prints 3 -> 5 -> 7; 1
   inserted at the head; 5 deleted; the chain prints after each
   act.
5. Write and run tree.py: the in-order walk reads
   ['d', 'b', 'e', 'a', 'c', 'f'], the keys sorted by the walk;
   nodes 6; height 3.
6. Write and run graph.py: breadth-first A, B, C, D, E;
   depth-first A, B, D, C, E; the orders differ because the
   disciplines differ.
7. Write and run bubble.py: 60 reversed values sorted in 1,770
   comparisons and 1,770 swaps, both exactly n(n-1)/2.
8. Write and run merge.py: the same input sorted in 184
   comparisons, printed beside bubble's 1,770.
9. Write and run recur.py: factorial 10 is 3,628,800; Fibonacci
   18 is 2,584, computed in 8,361 naive calls and 35 memoized
   calls.
10. Write and run bigo.py: the counts computed, not measured, at
    n = 10, 100, 1000: n log2 n reads 33, 664, 9965; n squared
    reads 100, 10000, 1000000; growth is arithmetic.
11. Write and run choose.py: the million-record decision made from
    counts alone: linear 1,000,000, binary 20, hash 1; the choice
    stated with its reason, before any code ran.
12. Hash the lab: the eleven files' SHA-256 hashes standing in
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

What it does not prove: that these counts hold on other machines
or other inputs. The counts are properties of the algorithms,
computed and counted on the stated inputs; timings would be
properties of a machine, which is why the lesson counts operations
and never times them. It does not prove the staging prototype is
the production workstation: the prototype's instance is an
isolated directory on one host, and the production provisioning is
a named remainder.

## Assessment

1. State the mapping for a hash map: what replaces searching, in
   the table and in the record, and what is the name computed
   from?
2. Which row of the table records an absence instead of a mapping,
   and what does every cost claim in this series actually stand
   on, where the absent thing would have spoken?
3. Bubble and merge answered the same sorted list. From the
   counts: what graded the methods, if not the answer?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The recur.py receipt is among them. What do its two
   call counts establish about memoization, and under whose Node
   ID do the acts stand attributed?
6. A grader must verify a chain of a million entries tonight and a
   chain of ten. State the count each verification costs, the
   structure that could reduce the first, and the precondition it
   must maintain.
