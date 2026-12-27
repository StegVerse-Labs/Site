# StegApp Privacy Policy

**DRAFT FOR COUNSEL REVIEW - NOT YET IN FORCE**

Version: TERMS-DRAFT-2026-12-16-v1

This policy describes what StegVerse collects, what resides on StegVerse infrastructure, and what StegVerse can and cannot see, for the StegApp service in its current built form. It is written to the system as built, not to the system as designed: where the current form and the architecture's direction differ, this policy says so plainly.

## 1. The two doors, and what each holds

StegApp is reached through two doors, and they hold data differently.

**The StegLearn door.** A learner's KV lives in the learner's own browser, in browser storage (localStorage) keyed by the learner's Node ID. Its contents - the learner's chain, content, and keys - stay on the learner's device. Only digests and validation segments reach the StegLearn site chain. StegVerse cannot see learner KV content on this door: there is no server copy to see.

**The StegApp door.** Messenger nodes and installed KVs on this door are hosted on StegVerse infrastructure in the Service's current first form. Their chains and content stores reside on our servers. Open message bodies reside in the node's content store. Escrowed message bodies are locked, and in this form the escrow custody keys are held on the origin server - which means escrowed content is operator-accessible as built, and we state that plainly rather than claim otherwise. The architecture's direction is that all data on-chain stands as a projection from the user's own KV, with custody in the user's container; until a surface reaches that form, this policy describes the hosted form it is actually in.

## 2. What is collected

- **Node identifiers.** A node ID is generated when a node is established or a KV is installed. It is the account. No name, email address, or personal information is asked for or required to establish a node.
- **Chain acts.** The receipted record of acts on each chain: act identifiers, kinds, parties (node IDs), timestamps, summaries, and references, including content digests.
- **Content.** Message and post bodies, held by digest in the content store of the node or org whose chain receipts them, on the door described in Section 1.
- **Commons posts.** A post to an org commons is held in the org's content store and is visible to the org's members and, in public-read form, to anyone the org's surface serves.
- **Validation segments.** On the StegLearn door, the digests and validation outcomes receipted on the site chain when a learner performs a validated act.
- **Payment records.** The rails' own records of crossings: amounts, addresses, and receipts on the payment chains. These are chain records, and they are public to the chains' readers by the chains' own form.

## 3. What StegVerse cannot see

- **Learner KV contents on the StegLearn door** (Section 1): they never leave the learner's browser.
- **SKAP values.** Credentials placed in SKAP are sealed. A sealed value is released only as a governed release at the moment of use, and its plaintext is not retained after the release completes.
- **Private keys generated in a user's container.** A key generated in your KV is generated there and never crosses to us.
- **Card data.** No card number or bank credential ever touches StegVerse. Card payments are held by the payment processor (Stripe); crypto payments move wallet to wallet on the rails.

## 4. What StegVerse can see, stated plainly

On the StegApp door's current hosted form, the operator of the infrastructure can technically access hosted node chains, hosted content stores, and - as Section 1 states - escrowed bodies, because the custody keys are held on the origin in this form. Access is not a product feature and is not used to read user content in the ordinary course; it is a fact of the current custody form, and it is disclosed here because the policy's duty is to the form as built. The StegLearn door carries no equivalent access.

## 5. No sale of personal information

We do not sell personal information. We do not share personal information for cross-context behavioral advertising. We disclose records only as the service's own acts require (a message to its recipient, a post to its org), as law requires (including reports under 18 USC 2258A), or to protect the Service against abuse named in the Terms of Service.

## 6. Retention: chains are append-only

The chains are append-only records, and this policy does not pretend otherwise. On request, a hosted content body can be removed from the hosted content stores; the digest receipt of the act that carried it persists on the chain as a record, because a chain that silently rewrites its history is no longer the record the Service exists to keep. What removal means, exactly: the body no longer reads from our stores; the receipt - the digest, the act, the parties, the time - remains.

## 7. Children

The Service is 18 and over only (Terms of Service, Section 1). We do not knowingly collect data from any person under 18. If we gain actual knowledge that a user is under 18, we terminate the access and delete the data known to be that minor's data from the hosted stores, subject to records the law requires us to preserve.

## 8. Security incidents

If a breach of system security occurs involving personal information, we will notify affected individuals as Texas law requires (Texas Business and Commerce Code, Section 521.053), without unreasonable delay and in no case later than the statute's deadline, and we will notify the Texas Attorney General where the statute requires it.

## 9. Your choices

You may stop using the Service at any time. You may request removal of hosted content bodies under Section 6, and ask what records we hold for a node ID, at the contact below. Because the node ID is the only credential, a request must present the node ID it concerns.

## 10. Changes and contact

This policy is versioned with the Terms of Service; a material change requires re-acceptance under the Terms. Privacy contact: stegverse@gmail.com.

**DRAFT FOR COUNSEL REVIEW - NOT YET IN FORCE**
