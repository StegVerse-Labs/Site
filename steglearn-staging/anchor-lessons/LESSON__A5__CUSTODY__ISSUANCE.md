# Anchor Lesson 5: Custody Issuance and the Refusals Anchor

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is custody issuance (build W-11): governed keys generated inside a custody, so the fork's assembler never sees a key at all, and the refusals anchor, the entry that pins a prefix of the refusals chain onto the main chain. Its record is Fork G at anchor 159 terminating ALLOW at 172, solved distributed from custody contributions, and the first refusals anchor at entry 173, binding 20 refusals. Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 d85f9639f1f23670bc936b5f74c05dbd442266e1003cb5a68b39f0d095e3b1c7).

## What this lesson teaches

Custody-generated issuance: the contribution as (segment, key_id, commitment) and nothing more; the wrong-key contribution determined at solving, not at issuance; and the REFUSALS_ANCHOR entry binding a refusals prefix.

## Part 1 (free): reading

### Keys the assembler never sees

In the earlier lessons the issuer generated the keys and the fork was assembled from them, which means one hand held every key at generation. Custody issuance removes that hand. A custody contribution generates the segment's key inside the custody and returns exactly three things: the segment id, a key id, and the value's commitment. The fork is assembled from six such contributions; its face carries key ids and commitments, and the record of the assembly holds no key material and no package plaintext, both checked in the demonstration record (key_material_on_chain: false; package_plaintext_on_chain: false). Solving is then distributed in Lesson 4's form: each custody submits its segment's value as a receipt, and the terminal reads the record. Fork G terminates ALLOW at 172 with its package recovered, its budget derived at 19 like Fork A's.

A wrong key contributed in custody is indistinguishable at issuance, by design. The contribution's commitment is recorded like any other; nothing at the door can tell a wrong key from a right one, because the commitment binds whatever value the key produces. The determination waits for solving, where the value the wrong key produces does not match the segment's declared disposition, and the terminal is DENY naming the segment. Issuance refusals exist, but they are form refusals: an incomplete contribution set (GOVERNED_CONTRIBUTIONS_MALFORMED, refusals entry 19) and a duplicate contribution (GOVERNED_CONTRIBUTION_DUPLICATE, entry 20). Correctness of a key is a solving fact, not an issuance fact, and the form keeps the two apart.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| Keys generated inside a custody; the assembler receives segment, key_id, and commitment only | An HSM generating keys internally and exporting only public identifiers and digests |
| A wrong key indistinguishable at issuance and determined as DENY at solving | A bad share accepted at enrolment and detected only when reconstruction is attempted |
| A refusals prefix pinned onto the main chain by count and head hash | A transparency log whose signed tree head is published in a second, wider medium |
| Whether a custody generated its key as the form prescribes, inside itself: the record holds the contribution and no entry that settles the generation's interior (ABSENT_NAMED) | No counterpart: an HSM's attestation is a vendor's statement, not a recomputation a reader can run |

### The pieces, in words

The refusals chain is a second chain, with its own fold, carrying every refused act the service has turned away. Until this build it stood beside the main chain, verifiable but unpinned by it. The REFUSALS_ANCHOR entry closes that gap: an entry on the main chain whose payload names the refusals chain's entry count and head hash at the moment of anchoring. The first stands at entry 173, binding 20 refusals; a second stands at entry 257, binding all 26. Later refusals extend their own chain without moving the pinned prefix: a reader verifies the anchor by replaying the refusals chain to the pinned count and comparing heads. A rewrite of the pinned refusals breaks the anchor, which is the point: the refusals are the service's record of what it refused, and after this build that record is itself anchored.

The package seal in this build is the authenticated form: an HMAC-SHA-512 tag verified before any plaintext is released. The earlier lessons' XOR-only seal is a demonstration form, named as such in its spec; the custody build is where the authenticated seal becomes the standard the package carries.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the three fields of a custody contribution, and the two things the demonstration record checks are absent from the chain.

2. Why can a wrong key not be refused at issuance, and where is it determined instead?

3. Name the two issuance refusals in Fork G's record and what each is about.

4. The first refusals anchor binds 20 refusals at entry 173. A twenty-first refusal is then recorded. What happens to the anchor, and how does a reader verify it?

5. What changed about the package seal in this build, and what was the earlier form called?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.054 and 0.080 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 0.95 and 1.36 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: custody contributions and a pinned refusals prefix, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, contributions.txt (Fork G's six live contributions and the anchor figures), into the instance.
2. Name it: its SHA-256, which must read d85f9639f1f23670bc936b5f74c05dbd442266e1003cb5a68b39f0d095e3b1c7.
3. Write custody.py: contributions generated inside a custody function, the assembler recording three fields only.
4. Run it: contributions 6, issuance custody_generated, no key material on the assembler record.
5. Write solve.py: distributed solving from custody, and the wrong-key case determined at solving.
6. Run it: terminal ALLOW, package recovered, the wrong key named at solving, not at issuance.
7. Write anchor.py: a miniature refusals chain of 20, its prefix pinned by an anchor entry, then extended.
8. Run it: anchor binds 20, the prefix still pinned after extension, verify MATCH.
9. Write verify.py: the contributions recounted from the fixture, key ids unique.
10. Run it: recount 6, agreement printed.
11. Write the lesson's card, custody-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's fork assembles from contributions carrying no key material, solves to ALLOW from custody submissions, and that its refusals anchor pins a prefix that still verifies after the refusals chain extends.

It does not prove any real custody generated its key in isolation; the record binds contributions, not interiors. The live Fork G is one fork at demonstration scale, and its custodies in the demonstration were functions in one process, named as such in its record (all custodies held in the demonstration's custody map).

## Assessment

1. State the contribution's three fields and what the fork assembler never receives.

2. Where is a wrong key determined, and why can it not be determined earlier?

3. What does a REFUSALS_ANCHOR entry carry, and how is it verified?

4. The second refusals anchor stands at entry 257. How many refusals does it bind?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
