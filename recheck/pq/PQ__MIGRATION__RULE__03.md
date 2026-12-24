# PQ MIGRATION RULE 03

Issued 2026-12-24, cure round 3, on round-3 findings R3-01 /
NEW-GAP-R3-1 (the v3 specimen migration is front-runnable at
the moment of use) and R3-05 (rule 02 does not say which of
two valid migrations wins, and a contract can disagree with
the rule). This rule supersedes rule 02 for the chain-native
specimens and states the winner rule in the same terms the
v4 specimen contracts enforce. Rule 02 stands for the rail
successor designations it already covers.

## What round 3 found in v3

Specimen v3 staged a migration by a commitment anyone could
overwrite, with no minimum age, and completed it by revealing
a one-time secret in public transaction data. An observer of
a pending reveal could overwrite the staged commitment, or
commit to their own authority and reveal the same secret
first. The secret was a bearer instrument at the moment of
use, and the printed rule said nothing about which of two
competing completions wins.

## Rule 03 — the designation statement

A specimen migration is designated by a statement of exactly
these bytes, in this order:

    "STEGVERSE SPECIMEN MIGRATION DESIGNATION V4" (UTF-8)
    || migrationKeyHash (32 bytes: the SHA-256 of the sealed
       one-time migration secret)
    || newAuthority (20 bytes)
    || nextSuccessorCommitment (32 bytes)
    || nextMigrationKeyHash (32 bytes)
    || rotations (the contract's rotation count at staging,
       as a 32-byte big-endian integer)

The committed successor signs the statement with SLH-DSA
(FIPS 205). The signature, the successor public key, and the
secret are revealed together at migration; the public key's
SHA-256 must equal the standing successor commitment, and
any reader can verify the signature over the statement
reconstructed from the revealed terms and the contract's
own state. Presenting the public key, its hash, the secret,
or this rule proves nothing by itself.

## Rule 03 — staging, and which migration wins

A migration is staged by a commitment that binds: the
secret, the new authority, the next successor commitment,
the next migration key hash, the SHA-256 of the successor's
signature over the designation statement, the chain, the
contract, and the rotation count.

1. While a commitment is staged, no second commitment can
   be staged. There is at most one candidate migration.
2. A reveal counts only after a minimum commit age, so a
   commitment staged in reaction to an observed reveal is
   always too young to complete against it — and by rule 1
   it cannot be staged at all while the observed migration
   stands.
3. The winner is the migration whose reveal matches the
   staged commitment: the secret hashes to the standing
   migration key hash, the revealed public key hashes to
   the standing successor commitment, the revealed signature
   hashes to the signature hash bound in the commitment, and
   the recomputed commitment equals the staged one. Any
   other reveal is not a migration under this rule, whoever
   sends it and whatever it carries.
4. Copying a valid reveal verbatim executes the staged
   migration, to the staged authority. It cannot redirect
   it. A copied reveal is the migration, not a theft of it.
5. A rotation by the standing authority voids a staged
   commitment (the commitment binds the rotation count);
   the migration must be re-staged. Voiding exposes nothing:
   a commitment reveals neither the secret nor the signature.
6. An expired commitment may be cleared by anyone. Clearing
   exposes nothing and moves nothing.
7. On completion, both commitments rotate and the secret is
   dead. The same secret can never migrate twice.

The contract and this rule are one statement in two forms:
the contract enforces the bindings and the timing; the
signature's validity is verified by readers against the
revealed public key, exactly as the proof-of-possession
package is verified. A migration whose signature does not
verify over the designation statement is not true under
this rule even if a contract accepted the reveal's hashes,
and a contract that accepts a reveal this rule excludes is
defective under this rule.

## Specimens

Specimen v4 implements this rule (EVM and Tron byte-identical
contract; Solana program mirroring the same bindings with
SHA-256 throughout and slots in place of blocks). The v3
specimens stand as filed; their migration path does not
satisfy this rule and they are not deployed anywhere. The
specimens are research-grade; nothing live depends on any
specimen migration path.
