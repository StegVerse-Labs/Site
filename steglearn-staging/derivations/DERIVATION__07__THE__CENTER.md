# Derivation 7: The Center

StegLearn derivations line, staging first form. English-first.

A tetrahedron has a center: the one point equally distant from all four vertices, where the four chains' records reconcile into the only, or every, reality that exists. This lesson constructs the center, proves by coordinates that no state can occupy it, and defines anchoring in the derivation's own terms: bringing a chain's head to the center.

Source of record: the elemental derivation recorded 2026-12-05 (the principal's derivation, worked in conversation from a single drawing made about two years earlier). The drawing is the principal's and is not reproduced here.

## The reconciling point

Take the regular tetrahedron of Lesson 6 with vertices at (1,1,1), (1,-1,-1), (-1,1,-1), and (-1,-1,1). Its center is the average of the four vertices, the origin, and the distance from the origin to each vertex is the same, the square root of 3. That equal distance is the geometric form of reconciliation: at the center, no chain is nearer than another; the four chains' heads are read together, and what they jointly derive is the reality the tetrahedron stands in. A reading taken from any vertex is a perspective; the center is the one position that is no vertex's perspective.

Now check occupation. The center, (0,0,0), is not among the vertices, and no transition of a state puts a state there: the vertices are where states stand, and the center is defined by all four jointly, so a state moving to it would have to stop being one of the four and become the relation among them. This is the anti-orchestration fact of Lesson 5 in geometric form. An orchestrator would have to occupy the position from which all chains are equally its object; the geometry has such a position, and it is unoccupiable by construction.

## Anchoring

Anchoring, in this grammar, is bringing a chain's head to the center: presenting the head where it is reconciled with the other chains' heads, under one center record derived from all of them. The construction derives a lesson head for each of the four chains and folds the four heads, sorted, into a single center record with its own derived identifier. A head that is not in the center record has not been anchored, however safely it is stored; a head in the record is anchored exactly to the extent the record reconciles it with the other three.

## The construction

Construction and check form: Mechanically checked in this page: the page recomputes the centroid and the four distances from the vertex coordinates, verifies the center is not a vertex, and recomputes the center record identifier from the four lesson heads as printed.

1. Write the four vertices: (1,1,1), (1,-1,-1), (-1,1,-1), (-1,-1,1).
2. Average them coordinate by coordinate. The centroid is (0, 0, 0).
3. Compute the distance from the centroid to each vertex: square root of 3, four times, equal.
4. Test occupation: is (0,0,0) one of the vertices? It is not, and no vertex coordinate set equals it.
5. Derive each chain's lesson head (first 16 hexadecimal characters of the SHA-256 of its canonical head record), sort the four heads, and derive the center record identifier from the record holding them.

```
Centroid: (0.0, 0.0, 0.0)
Distances to the four vertices: 1.732051, 1.732051, 1.732051, 1.732051 (all equal, sqrt(3))
Center among the vertices: no
chain-A head: b2fdd95a26057460
chain-B head: 3b295ccf78051c6c
chain-W head: dc8d69fdd8d6d2e3
chain-D head: 6a97add6a1c38808
Center record identifier: 2fe0c2ffb5347d35
```

## What this lesson proves

- That the tetrahedron's center is equidistant from all four vertices and is not a vertex: reconciliation has a position, and no state can occupy it, by coordinates.
- That anchoring can be stated as an exact operation on heads and a center record, with a derived identifier a reader can recompute.

## What this lesson does not prove

- That any production anchor service performs anchoring in exactly this form. The lesson fixes the derivation's definition; a service is graded against it separately, from its own record.
- That reconciliation at the center settles disagreements by authority. The center reconciles records; it issues no verdicts, which is precisely why no state needs to capture it.

## Assessment

1. Recompute the centroid from the four vertices. Then compute one distance in full and confirm it equals the square root of 3.
2. State the anti-orchestration argument in geometric form: what position would an orchestrator need, and why can no state hold it?
3. A chain's head is stored safely on three continents but never presented to a center record. In this lesson's terms, is it anchored? Why or why not?
4. From the four heads as printed, recompute the center record identifier. Show the sorted record you hashed.
5. What does the center not do, even though all four chains reconcile there?

Standing of this lesson: this is a performed lesson construction. Its hashes, counts, and figures are the lesson's own and are recomputable from the construction as stated; they are not a production chain and carry no production standing.
