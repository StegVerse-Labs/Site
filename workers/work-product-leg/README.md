# work-product-leg — the door route, production form

The work-product anchor leg as a route directory of the anchor-door
Worker: DOOR__CONVERSION__10 as amended 01–06 (Amendment 06 filed
2027-01-01, Ecosystem KV coordination folder, Drive
1MmUuCqwH894RDbL2HCQkKJRVSRg2XdxD). Registered build:
WORK-PRODUCT-ANCHOR-LEG-001 (StegVerse-Labs/.github, pairings on
issue #3657).

The owner's whole part is one act: **submit the media file.** The
automation derives the canonical manifest (work, owner NodeID and
attribution, both segments by hash, the rights section, the standing
offer), seals the full segment (AES-256-GCM), holds the key in custody,
and stages the anchor payload. The replayer's whole part is the owner's
named acts; on their receipted accomplishment the key releases, and
**every replay is receipted with its per-replay compensation to the
owner**. Ownership never moves; the replayer retains a capability.

## Assembly seam

This directory is a route module, not a standalone Worker. The merged
Worker's assembly imports `handleWorkProductLeg` from `src/index.js`
and mounts it at the leg's prefix; routes are suffix-matched
(`/submit`, `/acts`, `/release`, `/replay`, `/offer`, `/projection`),
so the mount point is the assembly's choice. The module also runs
standalone (default `fetch` export) for rehearsal. No workflow files
are added or touched (ST-002); deployment of the merged Worker follows
the standing route (TV/TVC) after merge.

Bindings (assembly-time):

- `WP_KV` — KV namespace holding the door's staging state (manifests,
  sealed segments, custody records, staging ledgers). Without it, an
  in-memory store serves rehearsal only.
- `NODEID_PROJECTION_URL` — the published NodeID projection document
  the NodeID adapter verifies submissions against (recomputation
  against published data, never a private registry). Staging form:
  `NODEID_PROJECTION_JSON` carries the same document inline.
- `AC_CHAIN_MANIFEST_URL` — the published anchor-chain manifest the
  anchor payload is staged against. Staging form: `AC_HEAD_JSON`.
- `WP_RAILS` — comma list of settlement rails actually wired at this
  node (e.g. `stripe,usdc`). The offer route advertises exactly these
  and no others (Amendment 06 §3).
- `STEGMESSAGE_URL` / `STEGMESSAGE_TOKEN` — see the seam below.

## Seams, named (not hidden)

- **Issuance.** The anchor payload is staged, not issued. Issuance runs
  through the standing establishment loop (DOOR__CONVERSION__06).
- **Custody.** `src/adapters/custody.js` ships the KV-backed staging
  form. Production custody is the SKAP form (Amendment 03: sealed,
  released per act, never standing in a service); the adapter's
  seal/open/status interface is the contract the SKAP form satisfies.
- **StegMessage transport.** Amendment 02 tracking is implemented as an
  outbox ledger inside the leg's own fold, so the tracking record
  exists whether or not the transport is configured. StegMessage's send
  API contract was not verified from published sources at build time;
  `STEGMESSAGE_URL` is therefore configuration to be bound when the
  published contract is read, and the adapter reports `outbox-only`
  until then. Nothing fakes a send. In staging form the released key
  returns on the release call itself; carriage of the key payload
  inside StegMessage binds with the same contract.
- **Snippet derivation.** The door binds the snippet by hash; it does
  not cut media. The submitting surface derives the intro snippet (the
  StegLearn lesson derives it in the browser) and submits it with the
  file. Server-side container derivation belongs to a media service,
  not to this route.
- **Settlement.** The module records settlement *intents* in the 8374
  crossing-intent form (`src/adapters/settlement.js`) and accomplishes
  acts on settlement evidence. It performs no live transfer and holds
  no credential.

## Amendment 06 surfaces implemented here

- The offer descriptor (`GET /offer`): derived description, standing
  terms, the price in force from the owner's NodeID price record
  (`core.js` `setPrice`/`priceInForce` — prices set per item by submit,
  prospective only), and only the wired rails.
- The owner's book (`GET /projection`): interactions, verified sales,
  and split totals per work, folded from the staging ledgers at read
  time.
- Replay-gated selling (`core.js` `reconcileAgreement`): a sale whose
  recorded legs diverge from its anchored split halts its segment by
  derivation (`SEGMENT_HALTED`); an appended cure restores it. No
  stored switch exists.

## The §11 build items (Amendment 06)

- **Cost component registry** (`src/costregistry.js`, §11b). The
  unified cost basis every derivation reads: `compute_unit_cost`,
  per-network `network_transaction_cost` and `dual_receipt_cost`, and
  `margin_pct`, each set by an act appended to the registry fold and
  superseding prospectively. A derivation names the registry head it
  derived against, so the basis in force at any past act recomputes
  identically — the contemporaneous rule (§9.2) as a replayable fact.
  Routes: `POST /cost-components`, `GET /basis`.
- **Universal conversion receipt** (`src/conversion.js`, §11a;
  §9.4–§9.6). A conversion in either direction issues one receipt
  carrying the §9.4 set complete as named — basis, network and its
  transaction costs, the dual receipt where issued, the margin, the
  amounts in and out and the Stegs retained or drawn, and the
  derivation as performed (STEG-CONVERSION-01, the pricing book's
  form). An incomplete set refuses at issue
  (CONVERSION_RECORD_INCOMPLETE). The record stands on the chain and
  in the unit itself (§9.5): unit records are range entries over the
  unit numbering, and verification cross-checks the two copies. A
  conversion closes a segment and opens the next (§9.6); custody is
  derived as exactly the units in a holder's open segments. Units are
  integral — a fractional derivation refuses (STEG_NOT_INTEGRAL),
  never rounds. Routes: `POST /convert`, `GET /conversion`,
  `GET /custody`.
- **Netting** (`src/netting.js`, §11c; §10). Receipted boundary flows
  (USDC/USDT in kind; USD payables) fold per epoch into one
  determination: conversion happens on the net flow
  (min(in-kind, payables)) or not at all, the remainder stays in
  kind, and any shortfall is the pool draw. One determination per
  epoch; a correction is a new epoch. The conversion act it names is
  a settlement intent, not a transfer. Routes:
  `POST /boundary-flows`, `POST /netting`.

Seams for these modules are the standing ones: their ledgers are door
staging ledgers whose production carriage is the establishment loop,
and registry component sets are operator acts staged the same way
until the registry's own anchored surface stands. The USD pool's
level derives from expected volume over these same flow folds (the
December mechanism's form); no pool value is set anywhere in this
module.

## Tests

`npm test` (node, no dependencies) rehearses the proof-of-shape demo's
11 checks against this production core, plus five production checks
(NodeID refusal, duplicate refusal, rail honesty, segment halt,
segment cure) and twenty-one §11 checks: basis derivation and refusal,
both conversion directions at moving bases with history never
re-priced, the §9.4 set complete, custody by derivation, segment
close/open refusals, the two-location cross-check under tamper, and
the netting determinations including the no-conversion epochs. The
run stands **37/37 PASS**, including final verification MATCH with
owner compensation 2 × 0.25 = 0.5 Steg.
