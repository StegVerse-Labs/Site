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

## Tests

`npm test` (node, no dependencies) rehearses the proof-of-shape demo's
11 checks against this production core, plus five production checks:
NodeID refusal, duplicate refusal, rail honesty, segment halt, segment
cure. At filing of this directory the run stands **16/16 PASS**,
including final verification MATCH with owner compensation
2 × 0.25 = 0.5 Steg.
