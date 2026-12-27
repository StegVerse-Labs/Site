# Derivation 5: Intent

StegLearn derivations line, staging first form. English-first.

Everything so far exists only once it is recorded: states, transitions, receipts, determinations. One element breaks that rule. Intent exists before the record: a state holds it toward a transition not yet made. This lesson constructs what can and cannot be known about intent: it is carried by the hop, it is known only by its crossings, and determinations judge acts, not claimed motives. From those three facts the lesson derives why coordination is possible at base level and orchestration is not.

Source of record: the elemental derivation recorded 2026-12-05 (the principal's derivation, worked in conversation from a single drawing made about two years earlier). The drawing is the principal's and is not reproduced here.

## The one element before the record

A state holds an intent toward a transition it has not made. The intent is real, it is the reason the crossing happens at all, and it appears in no record until the crossing occurs, because a record is made of crossings. The hop carries it: when the transition is proposed across a vicinity, the intent travels with the proposal, as a reference the crossing can name. But what any other state can know of the intent is only what the crossings show. A claimed motive is a statement; the pattern of a state's transitions is evidence. Where the two differ, the derivation is plain about which one a determination may use: determinations judge acts, not claimed motives, and a malicious intent, if it is read at all, is read off the transition pattern only.

## Coordination, not orchestration

Now the derivation pays out. Orchestration would require one state to direct the transitions of others from inside their intent, to hold their not-yet-made transitions as its own plan. But no state can hold another's intent: intent is held by the state whose transition it is, known elsewhere only after the fact, by crossings. So at base level orchestration is impossible, not forbidden, impossible, the way a two-state witness is impossible: the position it would require does not exist in the geometry. What exists instead is coordination: states proposing, observing, agreeing, and determining, each from its own intent, none inside another's.

The construction below makes the motive-invariance concrete. Two runs of the same acts, one labelled with a helpful claimed motive and one with a hostile one, produce identical dispositions, because the judge reads transitions and guards, never the label. Change the acts and the dispositions change; change only the claimed motive and nothing changes. That asymmetry is the whole lesson in one table.

## The construction

Construction and check form: Mechanically checked in this page: the page re-runs the stated judging rule over the act table twice, once per claimed motive, and verifies the two disposition sequences are identical, and that altering an act (not the motive) alters the sequence.

1. Write the act table: three transitions, each with its guard marked met or unmet. The judging rule: a crossing is ALLOW when its guard is met, DENY when it is not. The rule reads no motive field, because the act table has none.
2. Run the rule with the claimed motive labelled 'to help'. Record the disposition sequence.
3. Run it again with the claimed motive labelled 'to hinder'. Record the sequence. Compare: identical, position by position.
4. Control: flip one guard in the act table and re-run. The sequence changes at exactly that position. Acts move determinations; claimed motives do not.
5. Name the intent reference for the first act: the first 16 hexadecimal characters of the SHA-256 of the canonical record naming the holder, the intended transition, and the hop that would carry it. The reference can travel; the intent it names is known only when the crossing occurs.

```
Acts: A: REST->PRESENT (guard met); A: PRESENT->PRESENT (no change) (guard unmet); B: REST->PRESENT (guard met)
Run, claimed motive 'to help': ALLOW, DENY, ALLOW
Run, claimed motive 'to hinder': ALLOW, DENY, ALLOW
Sequences identical: true
Intent reference, first act: 2a59b4a587355348
```

## What this lesson proves

- That under a judging rule reading acts and guards, determinations are invariant under claimed motive, by direct re-run.
- That the base-level impossibility of orchestration follows from the position of intent: held by its own state, known elsewhere only by crossings, so the position an orchestrator would need does not exist in the geometry.

## What this lesson does not prove

- That intent never matters. It is the reason crossings happen; the lesson bounds only what a determination may read it from, and what one state can hold of another's.
- That coordination cannot be organised at higher levels. The derivation itself records that orchestration is born at the entity threshold, when a configuration is held as one state with one chain and one intent, and even then the entity orchestrates only itself. That threshold is named here, not constructed; it belongs to a later line.

## Assessment

1. Intent exists before the record. State one consequence of that single fact for what a receipt can ever contain.
2. In the construction, what changes the disposition sequence, and what provably does not? Give the control result.
3. A reviewer proposes scoring participants by their stated motives to catch bad intent early. Answer from the lesson: what may be read, and from what?
4. Why is orchestration impossible at base level rather than merely prohibited? Name the position that does not exist.
5. What does this lesson not prove about higher levels? Name the threshold it points to and the bound that holds even there.

Standing of this lesson: this is a performed lesson construction. Its hashes, counts, and figures are the lesson's own and are recomputable from the construction as stated; they are not a production chain and carry no production standing.
