# Lesson 03: Networking Basics

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 03. Phase 0 bundle: this lesson takes the
roadmap's networking basics topic: IP address, DNS, ports, TCP vs
UDP, HTTP and HTTPS, request and response, and TLS at a conceptual
level.

## What this lesson teaches

A network is how machines present work to each other and answer.
Every act in this lesson reduces to one shape: something is
addressed, a presentation travels to it, and an answer comes back.
Phase 0 asks for the working vocabulary of that shape: what an
address is, how names become addresses, what a port selects, what
the two great transports promise differently, and what it means that
one common conversation (HTTP) rides inside an encrypted one (TLS).

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### How machines present work to each other

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| An address | An IP address locates a machine on a network, so packets can be routed to it. It answers the question: where? | A Node ID names the actor on the record, so acts can be attributed. It answers the question: whose? The mapping: both are names that make traffic addressable, and the two questions are different questions, which is why the ecosystem carries both kinds of name and never confuses them. |
| DNS | A resolver turns a name into an address at the moment you ask. The answer can change tomorrow; the name is a standing question. | A hash turns content into its name permanently. Resolution in the record is recompute, not lookup: the same input names the same content on any machine, at any time, with nothing to ask. |
| Ports | A number at an address selects which service receives what arrives: 443 for HTTPS, 53 for DNS, 22 for SSH. The address locates the machine; the port selects the handler. | A crossing's rung and kind select what a presented act is evaluated as: a receipt crossing or a full evaluation. The mapping: both are small numbers carried with a presentation that route it to its handler. |
| TCP and UDP | TCP promises ordered delivery, complete, or a reported failure. UDP promises nothing: a packet is sent and may or may not arrive. Programs choose per need. | A receipt crossing is a pair: a presentation and its outcome. A presentation whose pair has not stood is visibly incomplete on the record, to anyone, at query time. The mapping: the pair is the record's form of a delivery guarantee, TCP's promise kept as a state of the record rather than a property of a connection. |
| Request and response | A client composes a request, a server composes a response, and both sides then forget the exchange unless one of them kept a log. | The answer to a crossing is its pair, receipted. Forgetting is not available: the presentation and the response stand together, attributed, permanently. |
| TLS | A session is negotiated between two machines: keys are exchanged, the channel is encrypted, and the other end's identity is checked against a certificate. The security lives in the channel and lasts as long as the session. | ABSENT_NAMED. There is no standing channel to secure. Each act carries its own hash binding to the act before it, so integrity is per-act and perpetual rather than per-session. Session security has no counterpart where there is no session; the absence is recorded here rather than mapped. |

### The pieces, in words

- An IP address is a number that locates an interface on a network:
  four octets in IPv4 (like 198.18.24.139), longer in IPv6. Your
  machine has at least two: the loopback address 127.0.0.1, which is
  itself, and the address the local network knows it by.
- DNS is the naming service layered over addresses: it answers
  "what address does this name mean right now?" Your machine asks a
  resolver, named in /etc/resolv.conf, and caches the answer
  briefly.
- A port is a number from 0 to 65535 carried in every packet's
  header. Well-known services stand at well-known ports, listed in
  /etc/services on your own machine.
- TCP and UDP are the two transports, numbered in /etc/protocols.
  TCP builds a connection, numbers the bytes, acknowledges them,
  and resends what is lost. UDP sends datagrams and keeps no
  promises. DNS usually rides UDP because a lost answer can simply
  be asked for again; the web rides TCP because a page must arrive
  whole.
- HTTP is a conversation of requests and responses in plain text
  form: a request line naming a method and a path, headers, and
  sometimes a body; then a response with a status line, headers,
  and a body. Lesson 04 takes this conversation apart.
- HTTPS is HTTP carried inside TLS. TLS adds two things: encryption,
  so the path between the machines cannot read the conversation,
  and authentication, so the answering machine proves it is the one
  the name means, by certificate. The padlock in a browser is this
  pair of facts, and only this pair.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold: a laptop, a
school machine, or Termux on a phone (Termux: install the dnsutils
package for dig, or use nslookup where it stands). Nothing
additional is presented, so under the series' boundary rule they
are free, and they are the same acts the workstation part receipts.

1. Find yourself: hostname -I in a terminal, or your device's
   network settings. State your machine's address on its network,
   and the address that always means the machine itself.
2. Resolve a name: nslookup example.com, or dig +short
   example.com. State the address the name resolved to, and who
   answered.
3. Read the port table: find http, https, ssh, and domain in
   /etc/services (or any port reference). State each port number
   and the transport it rides.
4. Make one request by hand: curl -s -o /dev/null -w
   '%{http_code}' https://example.com. State the status code, the
   port the request went to, and the two things TLS added to the
   trip.
5. Sort your own traffic: name one thing your device did today that
   rode TCP and one that rode UDP, and state in one sentence why
   each chose its transport.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your Node
ID: an additional resource, presented for this lesson. Under the
boundary rule, as free as it can be up to the point where additional
resources must be presented for the lesson, the payment stands here,
inside the lesson, at the act that needs the resource, with its cost
stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts, teardown.
  14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the workstation
  acts and issues the completion receipt. 1 full evaluation at
  0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain length
(14 receipts standing) measured 75 to 174 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.16 to 0.27 s
(stegvm/BUNDLE__MEASUREMENTS.md, measured 2026-12-16). The
production term converts measured machine time at the provisioner's
metered rate when the production provisioner stands; in this
staging bundle the term is carried as measured, with its measurement
named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus the
measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing StegLearn
validation act (graded validation of the lesson's receipts) is
priced at $0.50, as it is across StegLearn. It is not part of this
lesson's gate; it is named here so the stack hides nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is the
determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived only
in the instance.

The twelve receipted command acts:

1. Stand somewhere: hostname, and the addresses this instance
   answers to.
2. Ask who resolves: /etc/resolv.conf, the resolver the instance
   asks.
3. Resolve two names: localhost, which always answers, and
   example.com, answered by the resolver or recorded as not
   answered from this instance.
4. Resolve with the DNS tool itself: dig +short example.com, or the
   recorded absence of an answer.
5. Read the port table: http, https, ssh, and domain in
   /etc/services, with their numbers.
6. Read the transport table: tcp and udp in /etc/protocols, with
   their numbers.
7. Listen to your own machine: the sockets standing open, ss -tln.
8. Read the connection table's own form: the first lines of
   /proc/net/tcp, the kernel's statement of the same facts.
9. Prove the loopback: two pings to 127.0.0.1, the machine answering
   itself.
10. Make a real request: curl to https://example.com, its status
    code and its time recorded, or the recorded fact that no answer
    came from this instance.
11. Write the port note: three lines in net-lab/ports.txt naming a
    port, its service, and its transport, then read it back.
12. Keep the answer: the fetched page saved beside the port note,
    the folder listed, and the note hashed. The answer stands as a
    file in the manifest, named by its content.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the learner understands networking.
The receipts prove performance, not comprehension; the assessment
below is where comprehension is presented, and graded validation of
it is the separate $0.50 act. It does not prove the staging
prototype is the production workstation: the prototype's instance is
an isolated directory on one host, and the production provisioning
is a named remainder. The network acts answer from the staging
host's reach; an act that records "not answered from this instance"
is a true receipt of that instance's reach, not a failed act.

## Assessment

1. State the mapping for an address: what question does an IP
   address answer, what question does a Node ID answer, and why
   does the ecosystem refuse to make one name do both jobs?
2. Which row of the table records an absence instead of a mapping,
   and what stands per-act where the absent thing would have stood
   per-session?
3. DNS and a hash both turn one thing into another. State the
   difference between the two turnings, and which of them a grader
   can recompute without asking anyone.
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The dig act stands among them, and its output records
   the address example.com resolved to in that instance. Under
   whose Node ID does that answer stand attributed, and what would
   the same act receipted on a different day establish if the
   address had changed?
6. A presentation stands on a rail with no outcome yet. In this
   lesson's terms: which transport's promise does the record's
   pairing rule answer to, and what does the lone presentation
   state, visibly, until its pair stands?
