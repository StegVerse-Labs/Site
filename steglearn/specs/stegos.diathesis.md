# StegOS — Diathesis spec

- Entry: StegOS
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__OS__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegOS transition table GEN 01: the OS stage of the generation discipline. An OS is generated from this table the way the levels below it are generated from theirs. An OS hosts acts; it is not a residence. It is booted by an act that needs a host and shuts down when the act completes - no process outlives its act, and what persists is the record, never the OS. Its process table is a derivation from its chain at query time. Dispatch of a hosted act is a governed crossing. And it stands only as the records of the acts it hosted stand. The cured HELD exits carry upward unchanged.

## Table digest

- Recorded table_digest: `sha256:cd6363fc877c83a96c46f5b452366db2719a39ef1373d077e6860194936dcafb`
- Recomputed: `sha256:cd6363fc877c83a96c46f5b452366db2719a39ef1373d077e6860194936dcafb`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_os_gen01.py) carries.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_os_gen01.py — 66 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | O1 BOOT | EXISTENCE | RUNNING | an act needs a host | PAIR(boot_receipt, record_binding) - the binding names the record the hosted acts will stand on | `sha256:cfef3c09dce1beb6c2c2abbb620cb614d7ac56c8a6b24078ea09cfa3e9d993e5` |
| RUNNING | O6 SHUTDOWN | EXISTENCE | ABSENT | the act completes | the shutdown record; no process outlives its act, and what persists is the record, never the OS | `sha256:a8da9a297598018c733b0f8d85fc37dfb824aaa7dba106b7c9436bf134f3817c` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | O2 SUBMISSION | INPUT | RECORDED | none - submission of work to the OS is unconditional at ingress; governance binds admission and dispatch, never the asking | the submission record on the OS chain | `sha256:28a96b2900e2ec297afa3c2143403032c2084dfdc5a3e605a53b1e247daf8f35` |

### READABILITY

- Initial: `UNREAD`
- Terminals: `CURRENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNREAD | O3 STATE | READABILITY | CURRENT | query | the derivation record; the process table is a derivation from the chain at query time, never a held structure | `sha256:8d60eb5a2ddc2c743ba6f7e6835cc9b052a11f227ce7bae5630732454525748f` |
| CURRENT | O3 STATE | READABILITY | STALE | a transition lands after the last read | the transition's own record | `sha256:4dc00fab20a698996c2cbf30b1c9383c2b14fa5713e4e6c6ca8165e7f30152b4` |
| STALE | O3 STATE | READABILITY | CURRENT | re-query - known by relative change against last read | the derivation record | `sha256:411c00478362329a7110d2181a8e86fd1f2dbbc78b1a1c02fe52cd34a6c87096` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | O4 DISPATCH | CROSSING | OUTSIDE | governed door (InTr) admits the dispatch of a hosted act; requires EXISTENCE=RUNNING | PAIR(receipt_out, receipt_in) | `sha256:0221612b380906aa16b4a59e1acd3bba1781fc9fd49cff512791264c5451c079` |
| INSIDE | O4 DISPATCH | CROSSING | HELD | governed door denies the dispatch; requires EXISTENCE=RUNNING | VARIABLE(segment_after_last_good_receipt) | `sha256:f31349fe4c33665b7bf0b415ecdca16f2f45d30f15bbe8e95cdd869d2320bfbb` |
| HELD | O4 DISPATCH | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=RUNNING | PAIR(receipt_out, receipt_in) | `sha256:34b8b860e129549dc1cb92c4a8e9552879dd3f3e9ef97566190df9513593d34e` |
| HELD | O4 DISPATCH | CROSSING | INSIDE | the held dispatch is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:a1dcdd1d42282b4e37e87a1460356f9dcee038840ad8b7df4352787783e03cdc` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | O5 STANDING | STANDING | CLAIMED | a claim is asserted against the hosted records | the claim record | `sha256:66431545e387cee22659908e8ae5efda16ca251a54131eac8db1a793c1312144` |
| CLAIMED | O5 STANDING | STANDING | STANDING | replay(hosted_records) = MATCH - an OS stands only as the records of the acts it hosted stand | the replay itself | `sha256:3796ca64d406af5e8ab7328d6abdc65ddd448a6d64810ee2d5248f1ffed79884` |
| CLAIMED | O5 STANDING | STANDING | NOT_STANDING | replay(hosted_records) != MATCH | the replay itself, with the break named | `sha256:a9bc39fe553763a35bf3970cfb5a1a283f938a1dacb3f1a6b94377376e14f9a0` |

Authority NONE. restatement_events: 0.
