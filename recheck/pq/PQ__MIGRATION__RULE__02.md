# PQ MIGRATION RULE 02

Issued 2026-12-24, cure round 2, on round-2 findings R2-01 /
R2-02 / NEW-GAP-CW1. This rule supersedes the migration rule
text printed in the v1 and v2 PQ successor manifests (which
stand as filed; their rule text is corrected here, not edited).

## The defect in rule 01

Rule 01 said, in substance: the successor hash is anchored
while the legacy key is sound; on a legacy break, the migration
presenting the matching successor is the true one. "Presenting
the successor" meant presenting the successor PUBLIC key — a
value the manifests themselves publish. Presenting a public
value proves nothing about who holds the secret. Any reader
can present it.

## Rule 02

A migration is the true one only when its designation
statement carries a valid SLH-DSA (FIPS 205) signature, made
with the committed successor's secret key, over that
statement. The statement names, at minimum: the legacy key,
the designated successor key or address, the chain or rail,
and the standing head of the record at designation time.
Verification is against the successor public key whose
SHA-256 is the anchored commitment.

Presenting the successor public key, its hash, or this rule
proves nothing. Possession is proven only by a signature that
verifies.

## Proof of possession, in advance

So that a future migration can be checked against a working
key rather than a claim, every committed successor has signed
a proof-of-possession statement over its commitment and the
standing anchor/DCAC heads. Those signatures are published
with the manifests (proof-of-possession.json, anchored at the
act that issued this rule) and verify from the published
public keys. A lost or wrong secret would be visible there:
its signature would not verify.

## Specimens

The chain-native specimens' v2 migration path
(migrateBySuccessor / migrate_by_successor) checked only
sha256(public key) == commitment, with the public key
published. That gate is void and the v2 specimens successor
(PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01) is burned for preimage
gating. Specimen v3 replaces the gate: migration requires a
commitment-bound reveal of a sealed one-time migration secret
naming the new authority and the next successor commitment,
and the commitment rotates on use. The specimens are
research-grade and undeployed; nothing live ever depended
on the v2 gate.

## Custody note (R2-12)

The successors were generated in-process on the endpoint host
and sealed into the SKAP Vault by governed deposit in the
same process. They did not transit any browser ingress path.
Legacy and successor material for a rail are sealed as
separate specimens; retrieval of either is a governed,
receipted act.
