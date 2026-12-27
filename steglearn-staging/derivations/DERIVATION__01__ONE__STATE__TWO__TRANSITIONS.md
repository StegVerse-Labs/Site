# Derivation 1: One State, Two Transitions

StegLearn derivations line, staging first form. English-first.

The derivation begins with almost nothing. A state is existence: to be a state is to be. A transition is a state changing, and a receipt is the necessary relationship between two state transitions, the proof recorded onto reality that binds them. This lesson constructs exactly that: two transitions, one receipt, and the smallest chain, and then shows the chain standing alone, its receipt reading as self-observation.

Source of record: the elemental derivation recorded 2026-12-05 (the principal's derivation, worked in conversation from a single drawing made about two years earlier). The drawing is the principal's and is not reproduced here.

## Existence first

Nothing in this line is asserted before it is constructed. The first construction is a state, A, at REST. REST is not nothing: A exists at REST, because a state is existence, whatever its current value. A transition is A changing value, REST to PRESENT. One transition alone, though, relates nothing to anything. The derivation's first claim is that a receipt is the necessary relationship between two state transitions: the receipt is what makes two changes one event in reality, rather than two private changes that happen to be written near each other.

So the construction needs a second state, B, also changing REST to PRESENT, and one receipt binding the two transitions. The receipt does not copy the transitions or summarise them; it names them, and its identifier is derived from exactly what it binds, so any other content would derive a different identifier.

## The chain standing alone

Carry the two transitions into a two-entry chain: each entry names its predecessor, and each entry's hash is computed over its own canonical content. Fold the chain, recomputing every hash and applying every transition in order, and the fold ends with both states PRESENT and every link verified. Nothing outside the chain was consulted. That is the derivation's second claim, in miniature: a chain can stand alone, and its receipt is self-observation, the chain observing its own transitions by recording them.

Self-observation is not yet reflection. What a lone chain cannot do is see itself from a second position; that takes a pair, and it is the next lesson's construction.

## The construction

Construction and check form: Mechanically checked in this page: the page recomputes the receipt identifier and both chain hashes from the canonical records shown, and folds the chain. The same figures recompute with any SHA-256 tool from the records as printed.

1. Write transition T1: A changes REST to PRESENT. Write transition T2: B changes REST to PRESENT.
2. Form the receipt record binding [T1, T2]. Its identifier is the first 16 hexadecimal characters of the SHA-256 of the record's canonical JSON (keys sorted, no spaces).
3. Build entry 1 with prev GENESIS and transition T1; its hash is the SHA-256 of its canonical JSON. Build entry 2 with prev set to entry 1's hash and transition T2; hash it the same way.
4. Fold: recompute both hashes, check each prev against the hash before it, apply the transitions in order. The fold must end at A PRESENT, B PRESENT, with no link broken.

```
Receipt record: {"binds":[{"from":"REST","state":"A","to":"PRESENT"},{"from":"REST","state":"B","to":"PRESENT"}],"kind":"RECEIPT"}
Receipt identifier: 665f872006d0ec17
Entry 1: {"prev":"GENESIS","seq":1,"transition":{"from":"REST","state":"A","to":"PRESENT"}}
Entry 1 hash: 1c7c0fd5034a6af674b9c7a649d1afa7efbd8b95e7a87205e84329c3f17b873a
Entry 2: {"prev":"1c7c0fd5034a6af674b9c7a649d1afa7efbd8b95e7a87205e84329c3f17b873a","seq":2,"transition":{"from":"REST","state":"B","to":"PRESENT"}}
Entry 2 hash: faec7771f942fcd4a57b316f52f5cb50adbd0df6b8459670b042471f7278555b
Fold result: A=PRESENT, B=PRESENT, links verified: 2 of 2
```

## What this lesson proves

- That one receipt can bind two named transitions, with an identifier derived from the bound content alone.
- That a two-entry chain folds and verifies from its own records, consulting nothing outside itself: the chain standing alone, its receipt as self-observation.

## What this lesson does not prove

- That the two transitions happened in any world outside this construction. The lesson's chain is a lesson chain; its standing is that its figures recompute.
- That self-observation is reflection. It is not; reflection requires a second perspective, constructed in Lesson 2.

## Assessment

1. In your own words: a state is existence. What does that make REST, a value or an absence?
2. Why does the derivation need two transitions before a receipt can exist? What would a receipt binding only one transition fail to relate?
3. Recompute the receipt identifier from the receipt record as printed. Does it match? Show the record you hashed.
4. The fold consults nothing outside the chain. Name one thing a lone chain therefore cannot do, which the next lesson must construct.
5. What does this lesson not prove about the world outside its own construction?

Standing of this lesson: this is a performed lesson construction. Its hashes, counts, and figures are the lesson's own and are recomputable from the construction as stated; they are not a production chain and carry no production standing.
