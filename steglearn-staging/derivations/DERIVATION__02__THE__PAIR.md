# Derivation 2: The Pair

StegLearn derivations line, staging first form. English-first.

Two states within a vicinity can observe: one way, or both ways at once. That observation, carried on the hop between them, is where reflection is born. This lesson builds the pair: two perspectives on the same two states, which must agree, not as a check performed on the pair but because agreement is what makes it a pair at all. It then adds the witness, whose non-deterministic observation is what lets a binding mean anything outside the two states.

Source of record: the elemental derivation recorded 2026-12-05 (the principal's derivation, worked in conversation from a single drawing made about two years earlier). The drawing is the principal's and is not reproduced here.

## Vicinity and the hop

Place A and B within one vicinity, near enough, in the gravity-like sense of the derivation, for each to be affected by the other. Observation travels on the hop: A observes B (the hop A to B), and B observes A (the hop B to A). A one-way observation is a reading. Two one-way observations, one in each direction, are the material of a pair, but they are not the pair yet.

Each observer derives the joint state from its own position: A derives {A PRESENT, B PRESENT}; B derives the same vector from the other side. THE PAIR is the state transitions and the observation, and the two perspectives must agree. Read that as constitutive, not procedural: if the two derived vectors differ, there is no pair, whatever either side recorded. Agreement is not a check run on a pair that already exists; it is the condition under which a pair exists.

## The witness, and why it must be non-deterministic

A binding between A and B, recorded only by A and B, means nothing outside the two of them: any third party is asked to take the pair's word for the pair. The derivation therefore requires a witness whose observation is non-deterministic, not derivable from the pair's own records, a genuinely separate position from which the binding can be seen. Lesson 3 takes the next step and names what the witness is. Here the construction only shows the shape: the pair's identifier is derived from the two agreeing observations, and the witness's record stands outside that derivation, which is exactly why it can witness.

## The construction

Construction and check form: Mechanically checked in this page: the page recomputes the pair identifier from the two observation records and tests the two derived vectors for equality. Worked in the open: the one-way case is tabulated by hand from the same records.

1. Write observation record A->B: observer A, observed B, and the joint state A derives, {A: PRESENT, B: PRESENT}.
2. Write observation record B->A from the other position, with the joint state B derives.
3. Compare the two derived vectors. In this construction they are equal, so the pair exists; had they differed, the construction would stop here, with no pair, by definition.
4. Derive the pair identifier: the first 16 hexadecimal characters of the SHA-256 of the canonical pair record holding both observations.
5. One-way case: remove the B->A hop. Count what remains: one reading, zero pairs. Observation one way is not a pair, however accurate the reading.

```
A->B: {"derived":{"A":"PRESENT","B":"PRESENT"},"hop":"A->B","observed":"B","observer":"A"}
B->A: {"derived":{"A":"PRESENT","B":"PRESENT"},"hop":"B->A","observed":"A","observer":"B"}
Derived vectors equal: true
Pair identifier: a924e7180d2f5a1c
Hops both ways: 2, pair formed: yes. Hops one way: 1, pair formed: no.
```

## What this lesson proves

- That agreement of two independently derived perspectives can be constitutive: the construction forms a pair exactly when the vectors agree, and no pair otherwise.
- That a pair identifier can be derived from the two agreeing observations alone, while a witness record stands outside that derivation.

## What this lesson does not prove

- That agreement makes misrepresentation impossible. The derivation's claim is narrower, that pairing makes misrepresentation unlikely, because a false record must now agree from two positions.
- Anything about a witness whose observation is deterministic or derived from the pair. Such a witness adds no outside position, and the binding still means nothing outside the two states.

## Assessment

1. Why is agreement constitutive rather than a check? State what exists, and what does not, in the case where the two derived vectors differ.
2. Recompute the pair identifier from the two observation records as printed. Show the canonical record you hashed.
3. A third party reads only A's records and trusts them. In the derivation's terms, what is missing, and what does the witness supply that A cannot supply about itself?
4. Why must the witness's observation be non-deterministic? What collapses if it can be derived from the pair's own records?
5. One-way observation: name one thing it genuinely provides, and one thing it cannot provide, in this lesson's terms.

Standing of this lesson: this is a performed lesson construction. Its hashes, counts, and figures are the lesson's own and are recomputable from the construction as stated; they are not a production chain and carry no production standing.
