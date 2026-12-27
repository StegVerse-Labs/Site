# Anchor Lesson 8: Package Composition Across Levels

This lesson stands in the StegLearn anchor lessons. The reading and the practice on your own device are free; the workstation part stands behind the resource gate described on this page. Its subject is package composition across levels (build W-13, spec SPEC__PACKAGE__COMPOSITION__01): the later form the nested spec named and did not define, in which a parent fork's recovered package may be the composition of its own flat package and the recovered packages of the child forks its nested segments name. Its record runs from anchor 258 to the third refusals anchor at 291, the chain standing at 291 entries and replaying MATCH. Nothing in this lesson touches any system but your own instance. The workstation fixture is written and hash-named inside the instance (SHA-256 dca97c55df387f54ba4e817e66bba25ef704ed542daf8e9904db2022fc1c6dce).

## What this lesson teaches

The compose declaration on the parent's face at issuance; the contribution rule (a child contributes exactly when its own terminal recovered its package); contributions bound by package digest and effective digest, so depth composes recursively; the composition act presenting only a SHA-256 digest; and no partial composition.

## Part 1 (free): reading

### Declared on the face, decided nowhere else

Composition is opt-in, per nested segment, declared on the parent's face at issuance: beside nested, the segment carries compose: true, and its face assignment carries compose: true beside nested: true. Nothing about composition is decided at solving or recovery time that the face did not declare. The declaration is validated at the door on both issuance paths: compose on a segment that is not nested is refused (GOVERNED_COMPOSE_NOT_NESTED, refusals entry 27, segment w13x-nonce), because composition is across levels and a flat segment has no child package; compose present with any value other than true is refused (GOVERNED_COMPOSE_MALFORMED, entry 28, segment w13y-nonce). The carrier and the governor are never nested, as under W-12, and a compose declaration does not change that. A fork whose face declares no compose segment behaves exactly as under W-12, and composition changes no disposition, no meter, and no terminal of any form.

A child fork contributes its package to its parent's composition exactly when the child's own terminal recovered its package: the child's governed terminal stands, and its rejoin's package record carries recovered: true. Every other child contributes nothing. The contribution is bound by digests the parent's record recomputes: the child's package_digest, its effective_digest (its composed package digest when a composition entry stands for the child, else its package_digest), the child fork and terminal entries it was read from, and a composition_ref that is the child's composition entry hash when the effective digest is a composed one, else null. Composition itself is a separate act after the parent's terminal, entry kind PACKAGE_COMPOSITION, presenting only the fork reference and the composed_package_digest, the SHA-256 of the composed bytes assembled in the recovering custody. The package bytes never cross the chain, as no package bytes cross in any form. In the live run, child C forks at 258 and terminates NONCE at 265 with its package recovered; parent P forks at 266, its NONCE segment nested on C with compose declared, and terminates ALLOW at 273; the composition act stands at 274, its composed digest b39aa3c153b391ca..., over 203 composed bytes assembled in custody.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| Composition declared per nested segment as compose: true on the parent's face at issuance, nothing decided at recovery time | A feature flag read at run time and set by whoever runs the recovery |
| A contribution bound by the child's package digest plus its effective (composed) digest, so depth composes recursively | A bundle manifest listing each part's digest, a composed part listed by its own bundle's digest |
| Composition as a separate act after the terminal, presenting only the composed SHA-256; bytes assembled in custody and never crossing the chain | An assembled archive uploaded to the record so later readers can inspect its bytes |
| Whether the composed bytes assembled in any other custody match the recovering custody's assembly before sealing: the record holds the composed digest and no entry that settles another custody's unpresented assembly (ABSENT_NAMED) | No counterpart: a published checksum lets a holder check a copy they hold; it does not settle assemblies never presented to anyone |

### The pieces, in words

Recursion is the same rule at every depth. A fork's effective package is its composed package when a composition entry stands for it, else the package its terminal recovered; a parent's contribution binds the child's effective digest, so a composed child package is itself the composition its own recovery produced, and depth composes to the nesting bound. The form's scratch proof runs fifty checks in fifty, the depth-3 composition among them. Order of acts matters and the record keeps it: a parent's composition binds the child's effective digest as it stands at the parent's composition act, and a child composition receipted afterwards does not move the parent's recorded contribution. The composed bytes are the framed concatenation, in declaration order: each part framed by its 8-byte big-endian length prefix, so two different partitions of the same bytes never compose to the same package, and declaration order governs which composition a digest names. When a composed package is itself sealed for carriage, the seal is the authenticated standard: an HMAC-SHA-512 tag under a tag key derived from the carrier key, verified before any plaintext is released; composition seals nothing on the chain and records digests only.

The failure form is as exact as the success. Child F forks at 275 and exhausts, terminating FAIL_CLOSED at 282, its package not recovered. Parent PF forks at 283, its nested segment w13pf-nonce declaring composition on F, and terminates DENY at 290 naming that segment. The composition act is then refused: PACKAGE_COMPOSITION_CONTRIBUTION_ABSENT, refusals entry 30, naming the segment and the child terminal's disposition. There is no partial composition: an absent declared contribution refuses the recovery, and the parent's terminal stands as recorded, because composition is a recovery act, not a disposition, and a refused composition leaves every terminal standing. A second composition act on P is likewise refused (PACKAGE_COMPOSITION_STANDS, entry 29): one composition per fork, as one terminal per fork. The third refusals anchor stands at entry 291, binding all 30 refusals at head 0f69cfaa..., and after all of it the chain replays MATCH at 291 entries, head f6b6bd37..., with fork-join verification MATCH and no package plaintext anywhere in the chain file.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. Where is composition declared, and what two refusals guard the declaration at the door?

2. State the contribution rule exactly: the two conditions under which a child contributes its package.

3. A child's composition entry stands. What is its effective_digest, and what does its parent's contribution record as composition_ref?

4. The composed bytes are a framed concatenation. What is the frame, and why does framing matter?

5. Child F terminated FAIL_CLOSED and parent PF terminated DENY. What does the composition act return, and what happens to PF's terminal?

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.052 and 0.056 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 0.92 and 0.98 seconds (ANCHOR__MEASUREMENTS.md, stegvm folder, this set). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

### The workstation: framed composition, recursion, and the absent contribution, receipted

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, composition.txt (the live W-13 record: both runs, the composition act, the refusal, the anchors), into the instance.
2. Name it: its SHA-256, which must read dca97c55df387f54ba4e817e66bba25ef704ed542daf8e9904db2022fc1c6dce.
3. Write compose.py: a miniature composition, own package and child package framed and concatenated in declaration order, only the digest presented.
4. Run it: contributions 1, the contribution binding package and effective digests equal, composition_ref null, order governing the digest.
5. Write recurse.py: composition to depth 3 through effective digests, and the absent-contribution refusal.
6. Run it: the child's effective digest is its composed digest, the parent binds it, and the FAIL_CLOSED child refuses PACKAGE_COMPOSITION_CONTRIBUTION_ABSENT naming w13pf-nonce.
7. Write live.py: the live W-13 record read from the fixture.
8. Run it: C NONCE at 265 recovered, P ALLOW at 273, composition at 274 over 203 bytes, the failure form and the refusal, chain 291 and refusals 30.
9. Write verify.py: the framed composition recomputed by an independent path.
10. Run it: recount contributions 1 and the composed bytes, agreement printed.
11. Write the lesson's card, composition-card.json, and run it: the figures standing with the fixture's hash.
12. Hash the state entire: every file in the lab, named by its SHA-256.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the lab's framed concatenation composes in declaration order under one digest, that a contribution binds a child's package digest and effective digest so the rule recurses to depth 3 in miniature, and that an unrecovered child contribution refuses the composition naming the segment while the parent terminal stands.

It does not prove the live composed bytes were assembled as the record's digest claims in any custody but the recovering one; the record binds the digest and the parts' digests, and the counterpart table names the absence. It is demonstration scale: the live record holds one composition at depth 2, and depth beyond it stands on the form's scratch proof and this lab's miniature, not on a live specimen.

## Assessment

1. State the declaration: where compose: true stands, and the two door refusals that guard it.

2. State the contribution rule and the five things a contribution binds.

3. What is a fork's effective package, in both cases?

4. Why does a child composition receipted after its parent's composition act not move the parent's recorded contribution?

5. In the workstation run, which act receipts the fixture's hash, and what does that let a later reader check?

6. This page's counterpart table holds one row marked ABSENT_NAMED. Which row, and why is there no counterpart to put in its place?
