# StegApp — Diathesis spec

- Entry: StegApp
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__APP__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegApp transition table GEN 01: the app level of the generation discipline. The app is generated from this table the way the node is generated from its table. An app is a face, not a holder: it is born by invocation, derives its face from the record it faces at query time and holds no state of its own, submits and crosses only through InTr hops to records the holder is already connected to, and stands only as the faced record stands. The CROSSING aspect carries the node table's cured HELD exits (GEN 04) upward unchanged.

## Table digest

- Recorded table_digest: `sha256:7e3d9276b4c203931cd8992a2cafb76adfed87313f3bb98ff49ccbc8e33871ab`
- Recomputed: `sha256:7e3d9276b4c203931cd8992a2cafb76adfed87313f3bb98ff49ccbc8e33871ab`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_app_gen01.py) carries.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_app_gen01.py — 66 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | A1 INVOCATION | EXISTENCE | PRESENT | an act invokes the app | PAIR(birth_receipt, record_binding) - the binding names the record the app faces | `sha256:aa32b7a43150f744f2f7c2b2abedbb8bbc3586bd2c90d46919d3cabd9e702874` |
| PRESENT | A6 RELEASE | EXISTENCE | ABSENT | the act completes | the release record; the faced record persists, the app held none of it | `sha256:504c409332aeaeb3340db54111fbf59b0e93cd18a4b1d637f970f9e5c1f62fc4` |

### INPUT

- Initial: `UNSUBMITTED`
- Terminals: `SUBMITTED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNSUBMITTED | A2 SUBMISSION | INPUT | SUBMITTED | none - submission is unconditional; the act enters only through an InTr hop | the submission record on the app chain | `sha256:bf27008e45733a142c5c9991eba1388ba5d20f14892f41d2e096b8dfb8adf745` |

### READABILITY

- Initial: `UNDERIVED`
- Terminals: `DERIVED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNDERIVED | A3 DERIVATION | READABILITY | DERIVED | query | the derivation record; the face is a pure derivation of the faced record and holds no state of its own | `sha256:94e2b723c1067a8de10d5c3eccb9684403ac8d349507f15d245bf166cab6bb03` |
| DERIVED | A3 DERIVATION | READABILITY | STALE | a transition lands on the faced record after the last derivation | the faced record's own transition record | `sha256:311b32910e31ea74d0d418a0001664076aeda1063969a72daf299c0fcc31c077` |
| STALE | A3 DERIVATION | READABILITY | DERIVED | re-query, by relative change against the last derivation | the derivation record | `sha256:b4003880bad251ed10a7fde0275d7c624776a976e1aa68e6da76026fe3e6bdc2` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | A4 CROSSING | CROSSING | OUTSIDE | governed door (InTr) admits, to a record the holder is already connected to; requires EXISTENCE=PRESENT | PAIR(receipt_out, receipt_in) | `sha256:1aa867c951c0457cd0c5985328fe55e894f00a2f4507c3c86fbca662418d463a` |
| INSIDE | A4 CROSSING | CROSSING | HELD | governed door denies; requires EXISTENCE=PRESENT | VARIABLE(segment_after_last_good_receipt) | `sha256:5ba95349b7dadb0f855a83be4b56bc596e0eeeb40f8c1752544106eff7e0b4aa` |
| HELD | A4 CROSSING | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=PRESENT | PAIR(receipt_out, receipt_in) | `sha256:4d54206e40c577a963714ad39ce40623c3d5421ea21dd44ee316d45cc0dd5df4` |
| HELD | A4 CROSSING | CROSSING | INSIDE | the held act is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:8e60d10cb28b7ec26d42fb4ac72db82649d217610035ec038b47c12755b0c289` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | A5 STANDING | STANDING | CLAIMED | a claim is asserted against the faced record | the claim record | `sha256:caceab9234ff30dae1ba2b2146b96d376730a099f51884600dd5684451718323` |
| CLAIMED | A5 STANDING | STANDING | STANDING | replay(faced_record) = MATCH - the app stands only as the record it faces stands | the replay itself | `sha256:08a5e040e2d085d3171534a544ec257efca35fd29b4811bd3fd2aacc71a8d9fd` |
| CLAIMED | A5 STANDING | STANDING | NOT_STANDING | replay(faced_record) != MATCH | the replay itself, with the break named | `sha256:d33118542c34e03de44f66cc563f4b7e21537103491c66c012b1776a70743be2` |

Authority NONE. restatement_events: 0.
