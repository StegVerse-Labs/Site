# Lesson 39: Network Security

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is the roadmap's network-security bullet: segmentation, firewalls, DNS, TLS certificates, proxies, and secure remote access. Its fixture is a five-line firewall ruleset (SHA-256 3e1847e5307db4538f0e2c565060c8e7ca02ca4e3d986c0f7ced873737cea6e7). No packet is sent anywhere in this lesson; the network is a stated map and a stated ruleset, and every act decides against them.

## What this lesson teaches

The roadmap's network-security bullet entire: segmentation, firewalls, DNS, TLS certificates, proxies, and secure remote access, worked over a stated ruleset and zone map; the certificate is self-signed for localhost inside the instance, remote access is decided by the ruleset (SSH from the internet denied, from the admin network allowed), and proxies are taught in the reading with their decision form named.

## Part 1 (free): reading

### Zones, rules, and first match

Segmentation divides the map into zones so a crossing can be governed: the fixture's map places a web host in a DMZ, an API in an application zone, a database in a data zone, and a workstation in an office zone. Five flows are drawn over it; all five cross a zone line or leave the mapped zones, and one of them runs directly from the office zone to the data zone, the flow a segmentation review exists to find. The firewall is the boundary's rulebook, read first match wins: of five stated packets, three are allowed and two denied. The two instructive decisions are the remote-access pair: SSH from the internet is denied by an explicit rule, and SSH from the admin network is allowed by the rule that follows it, which is secure remote access stated as a source-bound decision rather than a port left open.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A flow drawn over a zone map and its crossing decided against a stated ruleset, the decision receipted | A firewall or security-group rule evaluation, the same first-match act |
| A name resolving to an address inside a stated range, the resolution standing in the record | A DNS zone file or a resolver answer, the same mapping |
| A certificate minted for a name inside the instance, its subject and names standing in the receipt | A CA-issued certificate for a public name, the same artefact with an issuer's vouching added |
| Traffic that never crossed this map: the record holds the stated flows and no entry for the flows nobody drew (ABSENT_NAMED) | No counterpart: a firewall logs the packets it saw; the undrawn flow is not in its log either |

### The pieces, in words

DNS is the map's naming layer, and its security is in what a name resolves to. The lesson's four synthetic internal names resolve three to the private 10.x range and one, old.internal, to a public address, which the act names as the finding: an internal name pointing outside the boundary is a flow nobody drew, discovered in the naming record. TLS certificates bind a name to a key: the workstation mints a self-signed certificate for localhost with the name carried as a subject alternative name, the same artefact Lesson 36 introduced, here read as network infrastructure: what a client checks before it trusts a channel to a name.

A proxy is an intermediary that makes requests on a client's behalf, and its security content is that the crossing becomes one governed place: policy, logging, and the allowlist decision of Lesson 38 all live naturally at a proxy, which is why the roadmap lists proxies beside firewalls. The lesson performs no proxying; it names the form, a stated intermediary deciding stated requests, and the assessment asks for the form rather than a deployment. Secure remote access, in the ruleset's own terms, is the pair of SSH decisions above plus the principle they encode: administration enters from a named network, through a governed crossing, or not at all.

The tools of the roadmap's network list that this lesson does not run, Wireshark among them, observe real traffic, and real traffic belongs to real networks with owners; the lesson's stated map is the form that can be taught without anyone else's packets. Observation of a network you own, with the zone map in hand, is the named remainder this lesson leaves for the learner's own environment.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold. Nothing additional is presented, so under the series' boundary rule they are free.

1. State the four zones and which flow the segmentation review exists to find.

2. Decide the five packets against the ruleset by hand, first match wins, and state the allowed and denied counts.

3. Which internal name resolves outside the private range, and why is that a finding rather than a curiosity?

4. What does a TLS certificate bind, and what does the workstation's certificate carry as its subject alternative name?

5. State what a proxy is and one security act that lives naturally at a proxy.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.140 and 0.149 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.52 and 2.64 seconds (PHASE3__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the fixture, rules.txt (the five-line ruleset), into the instance.
2. Name it: its SHA-256, which must read 3e1847e5307db4538f0e2c565060c8e7ca02ca4e3d986c0f7ced873737cea6e7.
3. Write segment.py: the zone map and its five flows.
4. Run it: four hosts zoned, five flows, one direct office-to-data flow.
5. Write firewall.py: first-match evaluation of the five packets.
6. Run it: allowed 3, denied 2; SSH denied from the internet, allowed from the admin network.
7. Write certdns.py: a self-signed localhost certificate with its SAN, and the DNS record check.
8. Run it: SAN names localhost; three names resolve privately, old.internal resolves outside.
9. Write verify.py: the two SSH and HTTPS decisions recomputed independently.
10. Run it: SSH from the internet denied, HTTPS allowed, agreement printed.
11. Write the lesson's card, network-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the fixture, the three scripts, the certificate artefacts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the stated ruleset and map decide the stated packets, flows, and names as printed, recomputed in the verification act.

It does not prove any real network is segmented or reachable as drawn; no packet was sent and no host was contacted. The certificate is self-signed for localhost and carries no trust beyond the instance.

## Assessment

1. State the allowed and denied counts and the rule order principle that decides them.

2. The two SSH packets receive opposite decisions. What differs between them, and what principle does the pair encode?

3. Name the DNS finding and the address range the other three names resolve into.

4. What does the certificate's SAN carry, and what would a CA add to the same artefact?

5. In the workstation run, which act receipts the ruleset's hash, and what does that hash let a later reader check about the decisions?

6. Name the ABSENT_NAMED row and what kind of flow it concerns.
