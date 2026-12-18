# Lesson 36: Cryptographic Basics

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the roadmap's cryptography bullet: hashing, encryption, digital signatures, key exchange, and TLS concepts. Its fixture is one line of text, written and hash-named inside the instance (SHA-256 e958a42d6f3ceb2d26233735783cea9532684d05a4a5aaca5f02a1de48007744). Every act is local: the only certificate is self-signed for localhost inside the instance, and no network connection is made anywhere in this lesson.

## What this lesson teaches

The roadmap's cryptography bullet entire: hashing, encryption, digital signatures, key exchange, and TLS concepts. The workstation runs hashing, a keyed signature, key derivation, symmetric encryption, and a self-signed localhost certificate; key exchange and the asymmetric signature form are taught in the reading with their absence from the acts named.

## Part 1 (free): reading

### Four different acts that all get called crypto

Hashing is one-way summarising: SHA-256 of the fixture is e958a42d..., and changing a single digit in the message (40 to 41) produces 6973a563..., a hash differing in 59 of its 64 hex positions, the avalanche effect that makes a hash a fingerprint rather than a summary with slack. Encryption is reversible under a key: the lesson encrypts the fixture with AES-256 in CBC mode through the pinned environment's OpenSSL (a stated lab passphrase, no salt, so the ciphertext is deterministic and its SHA-256, 16323392..., is a citable figure), and decryption returns the original byte for byte. A signature binds a key to a message: the lesson's keyed hash (HMAC with SHA-256, the symmetric form, named as such on this face) is cebcd0a3... for the fixture; the genuine message verifies and a tampered amount does not. Key derivation stretches a passphrase into a key of stated length: the derived key's hex runs 64 characters.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A hash computed at a crossing and standing as the record's name for its content | A checksum, a content address, or a git blob name, the same act |
| A signature verified at a crossing, the verification recomputed by the reader | A TLS handshake's signatures or a signed release artefact, verified the same way |
| A key derived under stated parameters, the parameters standing with the derivation | A KDF in a password store or a key hierarchy, the same construction |
| The secrecy of a key that never crosses: the record can hold a key's fingerprint and no entry that proves the key itself never left its holder (ABSENT_NAMED) | No counterpart: a runtime holds keys in memory or an HSM; non-disclosure is not a log entry in either |

### The pieces, in words

The asymmetric forms are read, and their absence from the acts is named rather than gestured at. A digital signature in its usual form uses a private key to sign and a public key to verify, so verification needs no shared secret; the workstation's HMAC form shares one secret between signer and verifier, which teaches the verification discipline and not the custody asymmetry. Key exchange is the protocol act of arriving at a shared secret over a channel both parties assume is overheard, the Diffie-Hellman construction and its elliptic-curve forms; it is a multi-party protocol and this lesson's single instance does not perform it. TLS is the composition the reading assembles: a handshake that authenticates a certificate, exchanges keys, and then encrypts the session, which is why the workstation's last act mints the certificate such a handshake would present.

That certificate is self-signed for localhost, subject and issuer both CN = localhost, generated inside the instance with a 2048-bit key and a stated 30-day life. Self-signing is the honest lab form: the certificate's mathematics is real, and its trust is exactly nothing beyond the instance, because no authority vouches for it. The lesson's point stands in that contrast: a certificate's cryptography and a certificate's trust are two different properties, and TLS presents both at once.

The four acts also divide by what protects them: a hash is protected by the mathematics of its construction, an encryption by the secrecy of its key, a signature by the custody of its key, and a derivation by the cost of its parameters. Naming which protection each act leans on is the beginning of judging any real construction that claims the same names.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the fixture's SHA-256 and how many hex positions differ after one digit changes, and what that property is called.

2. Which of the four acts (hash, encryption, signature, derivation) is reversible, and under what?

3. The tampered message fails signature verification. State what was changed and what the verifier compared.

4. State the difference between the lesson's HMAC signature and an asymmetric signature, in terms of who holds what.

5. The lab certificate is self-signed. State its subject, and why its trust is nothing beyond the instance even though its mathematics is real.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.134 and 0.142 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.72 and 1.98 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, message.txt (one line), into the instance.
2. Name it: its SHA-256, which must read e958a42d6f3ceb2d26233735783cea9532684d05a4a5aaca5f02a1de48007744.
3. Write hash.py: the hash, the one-digit change, and the avalanche count.
4. Run it: 59 of 64 hex positions differ; the same input gives the same hash.
5. Write sign.py: the keyed signature, its verification, the tamper, and key derivation.
6. Run it: signature cebcd0a3...; genuine verifies, tampered does not.
7. Write tls.py: AES-256 encryption and decryption, then a self-signed localhost certificate.
8. Run it: ciphertext SHA-256 16323392...; decryption returns the original; subject and issuer both CN = localhost.
9. Write verify.py: the hash, the signature, and the round trip recomputed independently.
10. Run it: all three recount, agreement printed.
11. Write the lesson's card, crypto-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the certificate artefacts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated constructions behave as printed on the hash-bound fixture: the avalanche count, the signature's acceptance and rejection, and the encryption round trip all recompute in the verification act.

It does not prove the lab passphrase or lab keys are safe to use anywhere; they are stated teaching values. It does not perform key exchange or an asymmetric signature, and it does not establish trust in the self-signed certificate, which has none beyond the instance by construction.

## Assessment

1. State the avalanche count and what input change produced it.

2. Hashing and encryption differ in reversibility. State the difference and what each is for.

3. The signature in the acts is the symmetric form. Name it, and state what the asymmetric form changes about who must hold a secret.

4. What does TLS compose, in the reading's three parts?

5. In the workstation run, which act mints the certificate, and what two names does it carry as subject and issuer?

6. Which row of the counterpart table is ABSENT_NAMED, and why can no log entry fill it?
