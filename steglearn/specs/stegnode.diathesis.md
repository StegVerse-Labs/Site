# StegNode — Diathesis spec

- Entry: StegNode
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__GEN05.json (transition table GEN 05)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegNode transition table GEN 05. GEN 04's rows stand verbatim - no trajectory changes. GEN 05 adds the declaration layer whose absence CC-B's strict structural testing measured (KV__1135__CC-B): of 85 structural mutations, six survived GEN 04 - deletion of CROSSING INSIDE->OUTSIDE, CROSSING HELD->OUTSIDE, CROSSING HELD->INSIDE, STANDING CLAIMED->STANDING, STANDING CLAIMED->NOT_STANDING, and undeclaring HELD as a terminal of CROSSING. Gaps G-1 (no required-transition declarations) and G-4 (HELD's exits and terminal standing structurally unbound). GEN 05 declares, per aspect, the exit set of every from-state in CC-B's form (aspect, from, required_to[]), and binds every terminal state to its structural role. HELD->INSIDE is declared as what it is: a withdrawal by the assertor, one of HELD's declared exits - not a door refusal. The checker enforces the mirror exactly: declared exits equal row exits for every from-state, every terminal is bound, every binding resolves. GEN 04 is preserved untouched; its digest-bound integrity (85/85) stands, and its segments stand as filed.

## Table digest

- Recorded table_digest: `sha256:c96bb790ad7cef1f81ea005d5ec780808991a0265503dcccbf4ef0faf4d7a5ca`
- Recomputed: `sha256:c96bb790ad7cef1f81ea005d5ec780808991a0265503dcccbf4ef0faf4d7a5ca`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_gen05.py) carries.

This table carries the declaration layer (exit_declarations and terminal_bindings in every aspect), and its recorded digest is computed over the projection including that layer, as its checker recomputes it. The four-key projection of LANGUAGE SPEC GEN 02 §2 alone — aspect, initial, terminals, rows — yields `sha256:fcd31cd3ceab9c7dcbba1128297605927c86fe766525db3feca0d69fc2363042` for this table. The difference is the declaration layer, named here; the recorded field stands as recorded and is not corrected or altered.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_gen05.py — 103 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

Exit declarations:

- `ABSENT` requires: `BORN`
- `BORN` requires: `ABSENT`

Terminal bindings:

- `ABSENT`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | B1 GENESIS | EXISTENCE | BORN | an act needs the node | PAIR(birth_receipt, identity_binding) | `sha256:626131dac8e9a20203e3d6a2eb2510753eb45de9f7462fc42dcbc55e5b7ed487` |
| BORN | B6 RELEASE | EXISTENCE | ABSENT | the act completes | RELEASE record; the record and the doors persist | `sha256:d31b726c636f4f83d6ba9c0d862aa42a290991445c66cf49ee890d61912f3c82` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

Exit declarations:

- `UNRECORDED` requires: `RECORDED`

Terminal bindings:

- `RECORDED`: exits none

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | B2 INGRESS | INPUT | RECORDED | none - ingress is unconditional | ingress record | `sha256:e3bb33f2cbf8c2d87ced07ada009b650efc2824e916b0781b5f559038b823679` |

### READABILITY

- Initial: `UNREAD`
- Terminals: `CURRENT`

Exit declarations:

- `UNREAD` requires: `CURRENT`
- `CURRENT` requires: `STALE`
- `STALE` requires: `CURRENT`

Terminal bindings:

- `CURRENT`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNREAD | B3 STATE | STATE | CURRENT | query | delta record; heartbeat observes, triggers nothing | `sha256:f05f2fdcdcc8f1b5f7d780ce82296f4245f19d70930bac7e53e3407b07c4eb62` |
| CURRENT | B3 STATE | STATE | STALE | a transition lands after the last read | the transition's own record | `sha256:2deffce49c7acdade779a0b2a1b2bddef7844e359049ab8fcf1ffe6477715076` |
| STALE | B3 STATE | STATE | CURRENT | re-query - known by relative change against last read | delta record | `sha256:51806f7f5403df04245520d86969b8690a986c26509aa52776eab4c88c764e1e` |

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
| INSIDE | B4 CROSSING | CROSSING | OUTSIDE | governed door (InTr) admits; requires EXISTENCE=BORN | PAIR(receipt_out, receipt_in) | `sha256:02d12e846cd42aaf27cb3072ffb63d095b6e4edf01ce6923eaaf33401c39729f` |
| INSIDE | B4 CROSSING | CROSSING | HELD | governed door denies; requires EXISTENCE=BORN | VARIABLE(segment_after_last_good_receipt) | `sha256:52c8b5af86754d3e06a56bb6a86a0d92ab34e63475386ad3f136a843a6d960a3` |
| HELD | B4 CROSSING | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=BORN | PAIR(receipt_out, receipt_in) | `sha256:c2e3eaaed1a713cf4ce52433dd9d01bdebcff01ca41aa65ab0fed35c01df9c70` |
| HELD | B4 CROSSING | CROSSING | INSIDE | the held act is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:a4ad4233e6c3a23b28dd0543c419b027cc39735b64ea12a47d7b288696710564` |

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
| UNCLAIMED | B5 STANDING | STANDING | CLAIMED | a claim is asserted against the record | the claim record | `sha256:aed144622f24acde6e6074ae7ad91176c5cf26e8ee70990227d8f9c1606a56a8` |
| CLAIMED | B5 STANDING | STANDING | STANDING | replay(chain) = MATCH | the replay itself | `sha256:3c44d87fd196d674abb5d2b2acfa80a12dc30fb2367ff47005ebabb959d7db48` |
| CLAIMED | B5 STANDING | STANDING | NOT_STANDING | replay(chain) != MATCH | the replay itself, with the break named | `sha256:5d0e7d0ef8e86434e6c2c0305b225937e4bf02345f014304ef186acb71767475` |

Authority NONE. restatement_events: 0.
