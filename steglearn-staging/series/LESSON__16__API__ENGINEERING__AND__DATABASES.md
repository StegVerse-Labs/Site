# Lesson 16: API Engineering and Databases

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 16. This lesson binds the roadmap's
two service topics, API engineering (endpoints, validation,
authentication, rate limits, error handling, OpenAPI) and
databases (SQL, schema design, constraints, indexes,
transactions, migrations), because the roadmap's Phase 1 project,
a reliable API service, is exactly their binding: a service whose
every route is guarded by validation and authentication, whose
data stands under constraints, and whose errors name their
predicates.

One honesty stands on the face: this workstation carries no
FastAPI or Flask, so the service is built on the standard
library's http.server, performing the same mechanics the
frameworks package (routing, status codes, JSON bodies, header
authentication) with the framework's conveniences absent and
named as absent.

## What this lesson teaches

A service built whole and graded live: a validator refusing four
bodies in four stated ways, including the boolean that Python
would quietly accept as an integer; the constrained, indexed
store under it; a server that authenticates by header key, answers
in stated shapes, and enforces its rate limit by folding the
request log at each presentation, holding no state in memory at
all; the limit reached in five graded answers; the OpenAPI
contract written as data and read back; and a migration applied
once and refused the second time, its ledger the reason.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### A service that answers under rules

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| Validation at the boundary | Every request body is checked against a schema before any logic runs: types, ranges, required fields. Bad input is refused at the door with the failed rule named, never discovered deep in the code. | A crossing validates its presentation against the stated form before grading: an act that does not meet the form is refused with the failed predicate, never graded on a hope. The mapping: check the presentation at the boundary, in the presenter's own terms, before anything downstream depends on it. |
| Authentication | A credential presented with the request, checked before the route runs: absent or wrong, the answer is 401 and no data moves. The check is the same for every caller. | An act is attributed to its Node ID and graded under that attribution: the presenter is named in the receipt, and an act under no identity is not graded at all. The mapping: both refuse to proceed on an unnamed presentation; the record form keeps the name in the receipt, where a server keeps it in a log the caller never sees. |
| A rate limit | A stated count per caller per window; past it, 429, and the answer names when the caller may return. It protects the service from any one caller's volume. | EOS stands as the lanes' rate limiter in the ecosystem's design: presentations per lane are counted against a stated bound, and the count is part of the record. The mapping: both make the limit a stated number applied at the boundary, not a mood the service is in. |
| Error handling | Errors are answers with status and structure: 404 names the missing thing, 422 names the invalid field, and the body carries the reason in a stated shape, never a stack trace. | A DENY carries its failed predicate in the receipt, in the record's stated shape, readable by any grader. The mapping: a refusal that names its predicate is an answer; a refusal that does not is an incident. |
| A schema with constraints | The database refuses what its schema forbids: UNIQUE, CHECK, foreign keys, transactions, and an index standing where the lookups are. The rules hold whoever writes the calling code. | The same rule as Lesson 13, now load-bearing for a service: the store under the routes enforces its constraints, so a route bug cannot write what the schema forbids. The mapping: the last guard is at the data, in a service and in a record alike. |
| A migration | Schema change as a stated, ordered act: each migration named, applied once, and recorded in a ledger table, so any database can state which changes it has taken. | A chain's generations are the same discipline: a form change lands as a new generation with its derivation recorded, and the old form stands as provenance. The mapping: change is an act on the record, applied once, named, and never silently edited into what already stood. |
| Server-resident state between requests | Ordinary and load-bearing in the traditional form: sessions, counters, and caches live in the standing server's memory, fast and invisible, gone when the process restarts, and unknowable to anyone reading only its answers. | ABSENT_NAMED. The service in this lesson holds no rate state in memory at all: the limit is folded from the request log at each presentation, so the state any grader needs stands in a file that can be read, replayed, and checked. Where the absent thing would have decided silently, the fold decides on the record. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- An API is a set of routes: a method and a path, GET to read,
  POST to create, each answering a status and a body, JSON in
  this lesson. Validation states the body's contract field by
  field and refuses outside it, including the quiet trap that
  True is an instance of int in Python and must be refused where
  a count is meant.
- Authentication here is a shared key in a header, the simplest
  form that demonstrates the shape; the roadmap's fuller forms
  (tokens, sessions, RBAC) are named as the production remainder.
- Status codes: 200 read, 201 created, 401 unauthenticated, 404
  absent, 422 invalid, 429 limited. An OpenAPI document is the
  service's contract written as data: paths, methods, and the
  responses each may give, readable by tools and graders alike.
- The database under the service is Lesson 13's SQLite with its
  constraints, plus an index on the column the routes look up. A
  migration is a named change with a ledger: applied once,
  recorded, and refused a second time.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Write the validator: a function that takes a dictionary and
   returns its problems as a list; feed it a good record, a
   missing name, a negative quantity, and a boolean quantity, and
   read the four answers.
2. Build the store: the constrained table with its index, seeded
   with three rows; attempt the duplicate and the negative and
   read the database's own refusals.
3. Sketch the contract: write the OpenAPI document for two paths
   as JSON and read its paths and POST responses back from the
   parsed document.
4. Fold a limit: given a request log of method, key, and status
   lines, write the counter that decides whether a sixth POST
   from one key is refused; state where the count lives.
5. Migrate once: a script that adds a column and records itself in
   a ledger table; run it twice and state what the second run
   answered, and why that answer is the correct one.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your
Node ID: an additional resource, presented for this lesson. Under
the boundary rule, as free as it can be up to the point where
additional resources must be presented for the lesson, the payment
stands here, inside the lesson, at the act that needs the resource,
with its cost stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts,
  teardown. 14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the
  workstation acts and issues the completion receipt. 1 full
  evaluation at 0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain
length (14 receipts standing) measured 65 to 69 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.13 to
0.14 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
production term converts measured machine time at the provisioner's
metered rate when the production provisioner stands; in this
staging bundle the term is carried as measured, with its
measurement named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus
the measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing
StegLearn validation act (graded validation of the lesson's
receipts) is priced at $0.50, as it is across StegLearn. It is not
part of this lesson's gate; it is named here so the stack hides
nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is
the determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived
only in the instance.

The twelve receipted command acts:

1. Write and run validate.py: four bodies, four verdicts. The
   good record passes with an empty problem list; the missing
   name, the negative quantity, and the boolean quantity are each
   refused with their rule named.
2. Write and run store.py: the records table, UNIQUE on name, a
   CHECK on qty, an index on qty; the objects standing are the
   table, its index, and the unique index; three seed rows stand.
3. Write and run constrain.py: the duplicate name refused (UNIQUE
   constraint failed: records.name); the negative refused (CHECK
   constraint failed: qty >= 0); three rows standing.
4. Write server.py: the service on the standard library's
   http.server, on this machine only; authentication by the
   X-Key header; every answer appended to requests.log; the rate
   limit folded from that log at each POST, five per key.
5. Start the server and grade it: without the key, 401, the body
   carrying the failed predicate; with the key, 200 and the three
   records as JSON.
6. Create through the service: the ruler POSTed, 201, id 4; a
   negative quantity POSTed, 422, the predicate in the body.
7. Read through the service: record 1 answered, 200; record 99
   refused, 404, the predicate named.
8. Reach the limit: five POSTs answer 201, 201, 201, 429, 429.
   Two POSTs already stood from act 6; the limit is five; the
   count was folded from the log, not held in memory.
9. Write openapi.json and read it back: the paths are /records
   and /records/{id}; the POST's responses are named: 201, 401,
   422, 429. The contract is data, graded like anything else.
10. Write and run client.py, the caller's view: GET answers 200
    with 7 records standing (three seeds, the ruler, three of the
    five bulk POSTs); its own POST meets the standing limit: 429,
    rate limited.
11. Stand the server down and read the log: no answer afterward;
    requests.log stands at 13 lines, the session's whole traffic,
    every answer the service gave standing in one file.
12. Write and run migrate.py, and hash the lab: the unit column
    applied once (applied: 0001_add_unit); run again inside the
    same act and refused as already applied; the columns read
    back with unit standing; the lab's files hashed into the
    receipt.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the
same rule the core lessons' badges already follow. Then the
instance is torn down. What you keep is the record: your receipts,
which any later instance replays, and which a grader can recompute
without trusting the instance, this page, or this lesson.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are
exactly the acts performed, under the named Node ID, with the
exits and output hashes shown; that the workstation's state at any
point is the fold of those receipts, reproducible by replay on a
fresh instance; and that the price of the gated part is the sum of
the stack shown at the gate.

What it does not prove: that the service is secure or production-
shaped. The key is a teaching key, shared and printed in the
lesson; TLS, token authentication, RBAC, and a framework's
validation machinery are named remainders, and the roadmap's
Project 1 assembles them under a threat model, which Lesson 17
closes. It does not prove the staging prototype is the production
workstation: the prototype's instance is an isolated directory on
one host, and the production provisioning is a named remainder.

## Assessment

1. State the mapping for validation: where is a request body
   checked, where is a presentation checked, and what does each
   refusal carry?
2. Which row of the table records an absence instead of a mapping,
   and from what standing material is the rate decision folded,
   where the absent thing would have held it?
3. The boolean quantity was refused though True is an integer in
   Python. From the pieces: whose rule refused it, and where does
   that rule stand so no route can bypass it?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The limit act's receipt is among them. What do its
   five status lines establish about the count, and under whose
   Node ID do the acts stand attributed?
6. The server stands down at the lesson's end and its memory is
   gone. State what a grader can still establish about the
   session, and the file it stands in.
