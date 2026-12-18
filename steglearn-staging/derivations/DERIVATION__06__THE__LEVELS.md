# Derivation 6: The Levels

StegLearn derivations line, staging first form. English-first.

The derivation now names its levels, and each name is a definition earned by an earlier lesson. A NODE is the enablement of state transitions by vicinity. An APP is two vicinities that agree, from the most basic form up to the triad. A BROWSER is the fourth state crossing the same node, and its shape is the tetrahedron. This lesson constructs each level from the pieces already built, and counts the tetrahedron honestly: four faces, at most four apps in the simple browser, one faced and three held as tabs.

Source of record: the elemental derivation recorded 2026-12-05 (the principal's derivation, worked in conversation from a single drawing made about two years earlier). The drawing is the principal's and is not reproduced here.

## Node and app

NODE: the enablement of state transitions by vicinity. A node is not a machine and not a place in the administrative sense; it is the fact that states within a vicinity can transition and be observed transitioning, Lessons 1 and 2 generalised. Where there is no vicinity there are no hops, and without hops nothing else in this line exists.

APP: two vicinities that agree. At its most basic, two positions whose observations of a crossing derive the same joint state, the pair of Lesson 2 read as a level. At its fullest basic form, the triad: three states, witnessed crossings, the app symmetric in an equilateral triangle, each vertex a state, each edge a hop, agreement constitutive at every edge. An app is not a program in this grammar; it is an agreement that stands.

## Browser: the tetrahedron

BROWSER: the fourth state crossing the same node, Lesson 4's determiner position read as a level. Four states in mutual vicinity form a tetrahedron: every pair joined by an edge, every triple bounding a face. Count from the construction: 4 vertices, 6 edges, 4 faces, and the Euler count for the solid, 4 - 6 + 4 = 2, as it must be. Each face is a triad, an app in the sense above, so the simple browser holds at most four apps: one faced, the face the browser currently presents, and three held as tabs, present and addressable but not faced. Beyond the simple browser, tetrahedra compose, sharing faces, and the composition count is as concrete as the single solid's: two tetrahedra sharing one face stand on 5 distinct vertices, not 8.

## The construction

Construction and check form: Mechanically checked in this page: the page enumerates the edges and faces from the four-vertex set by combination, verifies the counts and the Euler figure, and verifies the shared-face composition count.

1. Take four states in mutual vicinity: S1, S2, S3, S4.
2. Enumerate the edges: every pair of vertices. Count them: 6.
3. Enumerate the faces: every triple of vertices. Count them: 4. Each face is a triad, an app; mark one as faced and three as tabs.
4. Verify the solid: vertices - edges + faces = 4 - 6 + 4 = 2.
5. Compose: join a second tetrahedron on one shared face. Distinct vertices: 4 + 4 - 3 shared = 5.

```
Vertices: S1, S2, S3, S4 (4)
Edges: S1S2, S1S3, S1S4, S2S3, S2S4, S3S4 (6)
Faces: S1S2S3, S1S2S4, S1S3S4, S2S3S4 (4)
Euler: 4 - 6 + 4 = 2
Faced faces: 1; held as tabs: 3
Two tetrahedra sharing a face: 5 distinct vertices
```

## What this lesson proves

- That the level definitions are constructible from the earlier lessons' pieces: vicinity (node), agreement (app), the fourth state at the same node (browser).
- That the simple browser's capacity is a count, not a metaphor: four faces, one faced, three as tabs, and composition beyond it by shared faces with exact vertex counts.

## What this lesson does not prove

- That any shipped software bearing these names implements this geometry. The lesson defines the levels in the derivation's grammar; grading a product against them is a separate act with its own evidence.
- That four is a limit on browsers generally. It is the count for the simple tetrahedron; composition is the derivation's own way past it.

## Assessment

1. Define NODE, APP, and BROWSER in the derivation's terms, one sentence each, without using the words program, server, or window.
2. From the four-vertex set, enumerate the faces yourself and count them. Which face would you face, and what are the other three, in the browser's terms?
3. Verify the Euler figure from the construction's counts. What would a different result have meant for the construction?
4. Two tetrahedra share an edge instead of a face. How many distinct vertices? (Derive it the same way: shared vertices are counted once.)
5. What does this lesson not prove about products that carry these level names?

Standing of this lesson: this is a performed lesson construction. Its hashes, counts, and figures are the lesson's own and are recomputable from the construction as stated; they are not a production chain and carry no production standing.
