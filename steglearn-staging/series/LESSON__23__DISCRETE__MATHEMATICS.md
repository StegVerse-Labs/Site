# Lesson 23: Discrete Mathematics

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is discrete mathematics: sets, relations, functions, logic, proofs, graphs, and combinatorics, in the roadmap's order. Its objects are the ecosystem's own: the state names of two StegArchitecture tables, and the shape of the workstation you are standing in.

## What this lesson teaches

Sets, relations, functions, logic, proofs, graphs, and combinatorics, worked on the ecosystem's own small objects: state-name sets, a truth table checked row by row, a graph of the workstation's own crossings, and a proof-shaped claim separated from a thousand checked instances.

## Part 1 (free): reading

### Sets, logic, and the shape of this workstation

Take two sets of state names, A = {ABSENT, PRESENT, STANDING, OPEN} and B = {PRESENT, STANDING, LINKED, BOUND}. Their union holds 6 names, their intersection {PRESENT, STANDING}: the names both tables share, which is the vocabulary question the language's extension turns on. A relation of three pairs in the lesson is not a function, because one input carries two outputs; a function is a relation with that case excluded. Logic is checked by exhaustion at this size: implication's truth table has 4 rows and exactly 1 false row, and the contrapositive agrees with the implication on all 4 rows, which at four rows is not an argument for the equivalence; it is the equivalence, enumerated. The workstation itself is a graph: nodes {GENESIS, SPINUP, ACT, TEARDOWN}, 6 directed edges, every node reachable from GENESIS. Combinatorics counts what enumeration cannot: choose 3 of 8 is 56, ten thousand four-digit codes, 120 orders of five.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A set of state names as a family's vocabulary, its intersections with other families computed and named | An enum or a type union in a programming language |
| A claim's truth evaluated row by row over its table, the table standing in the record | A boolean expression evaluated at runtime |
| A graph whose nodes are crossings and whose edges are receipts, reachability a property of the record | A call graph or a dependency graph in a build tool |
| The universal claim: a thousand checked instances receipt a thousand instances, and the for-all entry is a proof, which the chain does not hold (ABSENT_NAMED) | No counterpart: a test suite also checks instances; exhaustiveness is claimed only where the space is finite and enumerated |

### The pieces, in words

A proof is a different kind of object from a check, and the lesson keeps them apart on purpose. The sum of the first n odd numbers equals n squared: the workstation checks it mechanically for n from 1 to 1000 and all 1000 hold. That is evidence, and it is not a proof; the proof is the induction, a finite argument covering the infinitely many cases no enumeration reaches. The ecosystem runs on this distinction: a replay checks a chain's instances, and the claim that the construction is sound is a proof-shaped claim, graded differently and never borrowed from the count of checks that passed.

Relations deserve their plain statement: a relation is a set of pairs; a function is a relation where each first component appears once. The receipt chain is a function in exactly this sense: each sequence number carries one entry, and the day it carries two, the chain is broken, which is a discrete-mathematics statement before it is an engineering one.

Graphs turn structure into something countable. The workstation graph's out-degrees (GENESIS 1, SPINUP 2, ACT 2, TEARDOWN 1) say where the record can go next from each state, and reachability from GENESIS says the whole shape is one connected act, not fragments. Phase 4's security work is full of graphs wearing other names; the operations learned here are the ones used there.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper. Nothing additional is presented, so under the series' boundary rule they are free.

1. With A and B as in the reading, write out the union, the intersection, and the symmetric difference, and count each.

2. Is the relation {(1, a), (2, b), (1, c)} a function? State the property it fails.

3. Write implication's truth table and mark its one false row: which combination of truth values stands there?

4. Compute choose(8, 3) from the factorial definition and confirm 56.

5. The odd-sum claim held for 1000 values of n. State what a proof would add that the 1000 checks do not.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.140 and 0.150 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.74 and 1.87 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write sets.py: the two state-name sets, their operations, the relation test, and the counting.
2. Run it: union 6, intersection {PRESENT, STANDING}, choose(8, 3) = 56.
3. Write logic.py: implication's table, the contrapositive check, and the odd-sum enumeration to 1000.
4. Run it: 1 false row, contrapositive agreeing 4 of 4, all 1000 instances holding, named as checks and not as proof.
5. Write graph.py: the workstation's own graph, its degrees, and reachability from GENESIS.
6. Run it: 4 nodes, 6 edges, all reachable.
7. Write verify.py: the counts re-derived by brute-force enumeration, a second path.
8. Run it: agreement printed.
9. Write the lesson's card, discrete-card.json.
10. Run it.
11. Write the run record: the three constructions' outputs gathered into one file and counted.
12. Hash the state entire.

On completion the instance holds the three scripts, the verification, the card, and the run record. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves the set operations, the truth tables, and the graph counts by enumeration and by independent recount, and it proves the workstation's own shape is a connected graph of four nodes and six edges.

It does not prove the odd-sum theorem; it checks a thousand instances and says so. It does not prove that the two tables' shared names mean the same states; the intersection is a fact about names, and meaning is the extension's separate, harder question.

## Assessment

1. State the intersection of the two state-name sets and what it is a fact about.

2. What makes a relation fail to be a function, and where does the receipt chain rely on exactly that property?

3. Implication's table: how many rows, how many false, and which combination is the false one?

4. A thousand instances of the odd-sum claim hold. What stands between that and the theorem?

5. The workstation's graph: name its nodes, its edge count, and the reachability fact, and say which act's receipt carries them.

6. This lesson's ABSENT_NAMED row concerns a for-all claim. State the row's StegArchitecture form in your own words.
