# Lesson 35: Authentication and Authorisation

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the roadmap's identity bullet: authentication versus authorisation; sessions, MFA, OAuth and OIDC concepts, API keys, and service identities. Its fixture is four synthetic users with roles and MFA states (SHA-256 e09f56f13978f82f475904553032c4ad2bbaa17eb212b5d0fd49ae3f01bc8b65). The workstation constructions are the lesson's own stated ones; OAuth, OIDC, API keys, and service identities are taught in the reading and assessed, and their production forms are named as remainders on the face, on the Phase 1 precedent for named tools.

## What this lesson teaches

The roadmap's identity bullet entire: authentication against authorisation, sessions, MFA, OAuth and OIDC concepts, API keys, and service identities; the workstation half runs on stated constructions (salted slow hashing, a permission matrix, expiring session tokens, a counter-based second factor), with the delegated-authorisation forms read and named.

## Part 1 (free): reading

### Who you are is not what you may do

Authentication establishes who is acting; authorisation decides what that actor may do, and confusing the two is a defect class of its own. Passwords are never stored as themselves: the lesson stores a salted slow hash (PBKDF2 with SHA-256, 100,000 iterations, a stated lab salt) of a stated password, digest 748796e3...; the correct password verifies, a one-character-different password does not, and the plaintext appears nowhere in what is stored. Authorisation is a separate table: three roles with stated permission sets, and six checks decided 6 of 6 correctly, including the instructive one: bo is fully authenticated and is still denied the delete action, because editor does not carry it.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| An authorisation decision as a check against a stated permission record, receipted with the actor and the action | A policy engine or middleware check, the same decision at request time |
| A session as a receipted issuance with an expiry, its validity a comparison any reader can redo | A session store or a signed token with an exp claim, the same comparison |
| A second factor derived from a shared secret and a counter, the derivation standing in the record | A TOTP authenticator, the same construction on a time counter |
| What a delegated token was used for at a third party: the record holds the issuance and no entry from the third party's side of the crossing (ABSENT_NAMED) | No counterpart: an identity provider logs issuance; the relying party's use is in its own logs, not the issuer's |

### The pieces, in words

A session is authentication stretched over time, so it carries its own terms: the lesson's token for ana issued at counter 1000 is de7b9fe5..., it verifies for ana and not for bo, and with a stated lifetime of 900 the session is valid at time 1500 and invalid at 2000. Expiry is not a courtesy; it is the bound on how long a stolen token stays useful. The second factor is a derivation, not a possession claim: a keyed hash of a counter gives the six-digit code 759002 at counter 7, the same counter always gives the same code, and the next counter gives a different one, which is the whole mechanism of the authenticator apps the reading names, on a counter instead of a clock.

Delegated forms, read and named: OAuth is a framework for letting a client act for a user at a service without holding the user's password, its grant types and scopes the vocabulary of that delegation; OIDC adds an identity layer on top of it, an ID token that states who authenticated. An API key is a bearer credential for a service, simpler and weaker: whoever presents it is treated as the service, so its storage and rotation are its security. A service identity is the non-human counterpart of a user identity, the named actor under which a workload's acts stand. The workstation does not mint any of these against a real provider; it builds the primitives they are assembled from, and the assessment asks for the distinctions, not for a provider's screens.

The fixture's fourth line carries the quiet finding: two of the four users stand with MFA off, di and cy, which the matrix never mentions because authorisation does not ask it. Identity records hold more than decisions use, and reading a fixture whole, including the columns no act consumed, is part of the discipline this lesson teaches.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the difference between authentication and authorisation in one sentence each, with bo and the delete action as the example.

2. Why is a password stored as a salted slow hash rather than encrypted, and rather than as a fast hash? Answer in terms of what an attacker who steals the store can do in each case.

3. A session issued at 1000 with lifetime 900: state whether it is valid at 1500 and at 2000, and what expiry bounds.

4. The MFA code at counter 7 is 759002 and repeats for counter 7. Why is repeatability at the same counter required, and why must the counter move?

5. Name the four delegated or non-human forms in the reading (OAuth, OIDC, API key, service identity) and state what each one is for.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.141 and 0.148 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.42 and 1.44 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, users.txt (four users, roles, MFA states), into the instance.
2. Name it: its SHA-256, which must read e09f56f13978f82f475904553032c4ad2bbaa17eb212b5d0fd49ae3f01bc8b65.
3. Write passwords.py: the salted slow hash and its verifications.
4. Run it: digest 748796e3...; correct verifies, wrong does not, no plaintext stored.
5. Write authz.py: the permission matrix and the six checks.
6. Run it: 6 of 6 correct; bo authenticated and denied delete.
7. Write sessions.py: the session token, its expiry, and the counter-based second factor.
8. Run it: token de7b9fe5...; valid at 1500, invalid at 2000; MFA code 759002 at counter 7.
9. Write verify.py: the password digest and the matrix recounted independently.
10. Run it: digest recounted exactly, agreement printed.
11. Write the lesson's card, auth-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated constructions behave as printed: the slow hash verifies and rejects, the matrix decides, the token expires, and the second factor derives, all recomputed in the verification act.

It does not prove anything about a real identity provider; no OAuth or OIDC flow runs here, and the lab salt and lab keys are stated teaching values, not custody practice. A production form of delegated authorisation stands as a named remainder for this phase.

## Assessment

1. bo is authenticated and denied delete. Which of the two identity acts failed, and which succeeded?

2. State what is stored for the password, the construction's name, and its iteration count.

3. State the session's lifetime and its validity at 1500 and at 2000.

4. What does an API key's bearer form make its storage into, in one sentence?

5. In the workstation run, which act writes the permission matrix, and which act's receipt carries the digest that the verification act recounts?

6. Name the ABSENT_NAMED row and what record would have to exist for it to be filled.
