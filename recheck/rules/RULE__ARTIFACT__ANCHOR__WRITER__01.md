# DATED RULE ARTIFACT — ANCHOR WRITER

Identifier: ANCHOR__WRITER__RULE__01
Date: 2026-12-18
Issuer: StegVerse anchor chain writer (anchor_chain.py), adopted by the
entry that anchors this artifact's digest on the chain.
Standing: this artifact is the dated rule artifact named under
RECORD-SEARCHABILITY-CURES-001 CURE-2. From the adoption entry forward,
every entry this writer appends names this artifact in its
governing_rule field. Entries appended before adoption carry
ABSENT_NAMED and keep it; no standing entry is edited.

## The rules this writer enforces

R1 Canonical form. An entry is the canonical serialization of its
record: JSON with sorted keys, compact separators, ASCII-escaped
UTF-8. The entry hash is SHA-256 over the canonical form of
(seq, prev, payload). Replay recomputes every link from genesis;
a chain verifies only at MATCH.

R2 Dispositions. A governed act closes in exactly one disposition of
the standing alphabet: ALLOW, NOT_ALLOW, NOT_DENY, DENY, NONCE,
FAIL_CLOSED. There are no sinks; every disposition is receipted.

R3 Single-shot. A segment key is spent once. Consumption is a
receipted act; exhaustion is derived from the fold of receipts,
never asserted. A spent key presented again is refused.

R4 Governed fork and rejoin. Fork segment keys issue only from
custody issuance against a manifest the issuer holds. A rejoin
recomputes from exactly the declared segment closes; an
unterminated child blocks composition over its parent.

R5 Package composition. A composition entry is digest-bound to the
terminal entry of the child it composes. Composition over an
unterminated child is refused; a second composition over the same
child is refused. Both refusals are receipted.

R6 Refusals carry commitments, never values. A refusal record names
its failure code, its failed predicate, its back reference, its
governing rule, and its reopening condition. A refused value is
carried only as its SHA-256 commitment (the AC-13 cure form).

R7 Naming. Every entry and every refusal names its governing rule:
this artifact's identifier, or ABSENT_NAMED where no dated rule
artifact stood at the time of the act. The absence is named, never
filled retroactively.

## Carriage

This artifact stands beside the writer it governs
(anchor-chain/RULE__ARTIFACT__ANCHOR__WRITER__01.md in
StegVerse-Labs/kv-workspace-app; the operating copy beside the live
module). The writer loads it at import, verifies its SHA-256
against the pin the writer carries, and fails closed - it appends
nothing - if the artifact present beside it does not match the pin.
Its digest is anchored on the chain by the adoption entry and
carried on the face of witness generation GEN 03.
