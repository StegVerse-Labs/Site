# DATED RULE ARTIFACT — DIGITAL CURRENCY ANCHOR CHAIN (DCAC)

Identifier: DCAC__RULE__01
Date: 2026-12-18
Issuer: DCAC writer (dcac_chain.py), named in the chain's genesis
entry and in every entry and refusal from birth. No entry of this
chain ever carries an unnamed governing rule.

## Purpose

The DCAC is the anchor chain of the StegVerse financial rail. Light
purpose chains - the StegCoin transaction ledger, the payment rail
ledgers, metering chains - weld to it at their segment closes. It
holds commitments and digests only: no keys, no plaintext, no
personal information, no refused values.

## The rules this writer enforces

R1 Canonical form. Entries serialize as JSON with sorted keys,
compact separators, ASCII-escaped UTF-8. The entry hash is SHA-256
over the canonical form of (seq, prev, payload). Replay recomputes
every link from genesis; a chain verifies only at MATCH. This is
the anchor chain's fold, unchanged: one mathematics for every
StegVerse chain.

R2 Complete fields from birth. Every entry and every refusal
carries back_reference, governing_rule (this artifact), and
reopening_condition from the genesis entry forward. The legacy
exceptions of the older chain (its AC-12 genesis form) are not
repeated here.

R3 Refusals carry commitments, never values. A refusal record names
its failure code, its failed predicate, its back reference, its
governing rule, and its reopening condition. A refused value is
carried only as its SHA-256 commitment.

R4 Topology. This chain interlaces with light purpose chains only:
ledgers, segment chains, metering chains. It never interlaces
directly with another anchor chain. Anchor chains hold no acts of
their own; the acts live on the light chains, and each anchor meets
an act on the act's own chain. The StegVerse anchor chain and this
chain are spanned by the ledgers that weld to both, never by a
direct weld.

R5 Welding grades. A light chain welds at three grades: pinning
(its head or a segment close anchored here, one-directional),
interlacing proper (a dual receipt at a crossing whose standing
another party relies on), or no crossing (its internal acts stay
home). Pinning is per segment close, not per crossing.

R6 Witness generations. A witness export is a generation. A
generation name, once filed for one byte-set, is never reused for
another. Every generation's manifest carries the chain head it
exports and the digest of this rule artifact.

## Carriage

This artifact stands beside the writer it governs. The writer loads
it at import, verifies its SHA-256 against the pin it carries, and
fails closed - it appends nothing - if the artifact present beside
it does not match the pin. Its digest is anchored in the genesis
entry and carried on the face of witness generation GEN 01.
