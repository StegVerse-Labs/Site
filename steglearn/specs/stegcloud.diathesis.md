# StegCloud — Diathesis spec

- Entry: StegCloud
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__CLOUD__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegCloud transition table GEN 01: the cloud stage of the generation discipline, and the first stage table born with the GEN 05 declaration layer (exit declarations and terminal bindings) in force. A cloud is generated from this table the way the levels below it are generated from theirs. A cloud is not a place and not a residence: it is capacity born by placement. An act that needs capacity beyond one machine summons the pool; placement is a governed crossing; the capacity picture is a derivation at query time from the records of the machines pooled, never resident state. A member loss is localized on a named member (StegNeuro) and work downstream of it reads SHADOWED until re-derivation. Between acts the cloud holds nothing - what stands is the placement record. Standing is by replay of the placement records and the hosted records they name.

## Table digest

- Recorded table_digest: `sha256:17d04ed9b8a03120659482a64cb4c82c1282a0e96018ecaa43717b2d6af98ae2`
- Recomputed: `sha256:17d04ed9b8a03120659482a64cb4c82c1282a0e96018ecaa43717b2d6af98ae2`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_cloud_gen01.py) carries.

This table carries the declaration layer (exit_declarations and terminal_bindings in every aspect), and its recorded digest is computed over the projection including that layer, as its checker recomputes it. The four-key projection of LANGUAGE SPEC GEN 02 §2 alone — aspect, initial, terminals, rows — yields `sha256:ca547cd8c97525eb47c24ef76688dbb4c0a9a3ac9627d01689cc6c673a98d2fc` for this table. The difference is the declaration layer, named here; the recorded field stands as recorded and is not corrected or altered.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_cloud_gen01.py — 103 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

Exit declarations:

- `ABSENT` requires: `POOLED`
- `POOLED` requires: `ABSENT`

Terminal bindings:

- `ABSENT`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | C1 SUMMON | EXISTENCE | POOLED | an act needs capacity beyond one machine | PAIR(summon_receipt, pool_binding) - the binding names the member records the pool is born from and must re-derive | `sha256:e3a76188104d2dffe598c415e4992d776571a9775c8f1f92525a5c7191e3c1e3` |
| POOLED | C6 DISSOLVE | EXISTENCE | ABSENT | the act completes | the dissolve record; the cloud holds nothing between acts - what stands is the placement record it can be reborn from | `sha256:9a2dc8f164d3ffbefc00df835a1ff8fd632882e3503248a1aa281503c8b308a4` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

Exit declarations:

- `UNRECORDED` requires: `RECORDED`

Terminal bindings:

- `RECORDED`: exits none

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | C2 DEMAND | INPUT | RECORDED | none - a demand for capacity is unconditional at ingress; it summons the pool, governance binds placement | the demand record on the cloud chain | `sha256:952530084804d9206334a005100893628257b300b9dcb32c403832818f525bce` |

### READABILITY

- Initial: `UNREAD`
- Terminals: `CURRENT`

Exit declarations:

- `UNREAD` requires: `CURRENT`
- `CURRENT` requires: `DEGRADED`
- `DEGRADED` requires: `CURRENT`

Terminal bindings:

- `CURRENT`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNREAD | C3 CAPACITY | READABILITY | CURRENT | query | the derivation record; capacity is derived from the member records at query time, never carried as resident state | `sha256:7f1cca0c3d62d4a1d115822e3c721e12e0a4591ccd38fa99d9e544a6266ee636` |
| CURRENT | C3 CAPACITY | READABILITY | DEGRADED | a member loss is localized on a named member | the degradation record (StegNeuro): the loss is localized to the named member segment; work downstream of it reads SHADOWED until re-derivation | `sha256:21c2ceb817f0115d7234c9d61f97fe136d4c385f159eb99c75c9d3db624aca99` |
| DEGRADED | C3 CAPACITY | READABILITY | CURRENT | re-derivation from the member records after the lost member replays clean or is re-placed | the re-derivation record; capacity is known by relative change against the member records | `sha256:94aaf05ed1d06304a14617d721adcd080b41992843a473b826e4361ddbb20f06` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

Exit declarations:

- `INSIDE` requires: `HELD`, `OUTSIDE`
- `HELD` requires: `INSIDE`, `OUTSIDE`

Terminal bindings:

- `OUTSIDE`: exits none
- `HELD`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | C4 PLACEMENT | CROSSING | OUTSIDE | governed door (InTr) admits the placement; requires EXISTENCE=POOLED | PAIR(receipt_out, receipt_in) at the placement boundary | `sha256:d1f1c1705041bf1909800dffba9154bc055453c14d4cb5fec7e14aa8bdf5608a` |
| INSIDE | C4 PLACEMENT | CROSSING | HELD | governed door denies the placement; requires EXISTENCE=POOLED | the hold record; a denied placement is HELD, not lost | `sha256:de804954f230c6cd35ce8e6f86e3a16f107624910e6b0b9aed1dd4e4d76ca589` |
| HELD | C4 PLACEMENT | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=POOLED | PAIR(receipt_out, receipt_in) at the placement boundary | `sha256:524bc9d01540b60869766abeafc00790c589150d0cef6a795741325336f81c44` |
| HELD | C4 PLACEMENT | CROSSING | INSIDE | the placed act is withdrawn by its assertor | the withdrawal record; withdrawal is the assertor act, not a door refusal | `sha256:645b99c8f66af3552f225df0de3b434b35b92315b33bd0b65d48b74e7c72959c` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

Exit declarations:

- `UNCLAIMED` requires: `CLAIMED`
- `CLAIMED` requires: `NOT_STANDING`, `STANDING`

Terminal bindings:

- `STANDING`: exits none
- `NOT_STANDING`: exits none

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | C5 STANDING | STANDING | CLAIMED | a claim is asserted against the record | the claim record | `sha256:2bbbd8ee63fee53e31f80d3460b423b1632843ee6578856249c26366280cc9fc` |
| CLAIMED | C5 STANDING | STANDING | STANDING | replay(placement_records) = MATCH | the standing derivation; the cloud stands only as the records of what it placed stand | `sha256:7e293cfb8635ae720f9f39cf6ce3d9be17d16eae35adae088fcd0266ec0dd821` |
| CLAIMED | C5 STANDING | STANDING | NOT_STANDING | replay(placement_records) != MATCH | the not-standing derivation; a pool whose placement records do not replay does not stand | `sha256:bf7811b2a97eb0ecb957c8dedcc702184ec06f28356b900374ee76bc6abfed96` |

Authority NONE. restatement_events: 0.
