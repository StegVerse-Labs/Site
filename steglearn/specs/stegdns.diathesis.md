# StegDNS — Diathesis spec

- Entry: StegDNS
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__DNS__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegDNS transition table GEN 01: the DNS stage of the generation discipline, born with the GEN 05 declaration layer in force. A DNS is generated from this table the way the levels below it are generated from theirs. A name is not an address owned and not a residence: it is a binding, born by a registration that names the record it resolves to. A resolution is a derivation at query time from the binding record - never a cached answer carried past the record's move. When the bound record moves, the move is detected by relative change against the bound head and the name reads STALE, its resolutions SHADOWED, until re-derivation. Between acts the name holds nothing; what stands is the binding record. Standing is by replay of the record the name names.

## Table digest

- Recorded table_digest: `sha256:155023ee17f4f3953dbb711368ef043cd48ec2eee0b5bf9fc4f7fbcbe9e1c1d6`
- Recomputed: `sha256:155023ee17f4f3953dbb711368ef043cd48ec2eee0b5bf9fc4f7fbcbe9e1c1d6`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_dns_gen01.py) carries.

This table carries the declaration layer (exit_declarations and terminal_bindings in every aspect), and its recorded digest is computed over the projection including that layer, as its checker recomputes it. The four-key projection of LANGUAGE SPEC GEN 02 §2 alone — aspect, initial, terminals, rows — yields `sha256:f64272e61aba0942b605ebe3202025b75f5ddc5bf653934eaa3e7d0c3c33449f` for this table. The difference is the declaration layer, named here; the recorded field stands as recorded and is not corrected or altered.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_dns_gen01.py — 103 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

Exit declarations:

- `ABSENT` requires: `BOUND`
- `BOUND` requires: `ABSENT`

Terminal bindings:

- `ABSENT`: exits declared

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | D1 REGISTER | EXISTENCE | BOUND | an act registers a name | PAIR(registration_receipt, record_binding) - the binding names the record the name resolves to and the head it was bound at | `sha256:5f4c624ccdd28dbb8f8d8244386b62bb19a996af5cd9080979b42c90a8136da9` |
| BOUND | D6 RELEASE | EXISTENCE | ABSENT | the act completes | the release record; the name holds nothing between acts - what stands is the binding record it can be re-registered from | `sha256:9cb3b6a52c0d7c5433e5b379eb6d617f358ec72df854bd7e09ed5fdcf8fc783e` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

Exit declarations:

- `UNRECORDED` requires: `RECORDED`

Terminal bindings:

- `RECORDED`: exits none

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | D2 SUBMISSION | INPUT | RECORDED | none - submission of a name is unconditional at ingress; governance binds registration and resolution | the submission record on the DNS chain | `sha256:2a9644a349ca17d2b2cc9b12b301217feeb474457927b40f5d9be8d0bcd4774c` |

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
| UNREAD | D3 RESOLUTION | READABILITY | CURRENT | query | the resolution record; a resolution is derived from the binding record at query time, never carried as a cached answer | `sha256:dc1bb8873024d231bf4023c68de3e07abf2adfa82a61725845d6fb268bb1e47c` |
| CURRENT | D3 RESOLUTION | READABILITY | STALE | the bound record moves after the last resolution | the staleness record; the move is detected by relative change against the bound head, and resolutions downstream read SHADOWED until re-derivation | `sha256:4f7eb21b3ef78ee722614b67ecfedd5fd95da95612f184380b2cfe3a0fe7fbeb` |
| STALE | D3 RESOLUTION | READABILITY | CURRENT | re-query - re-derivation against the bound record | the re-resolution record; the name is current again only as the bound record now stands | `sha256:c944aaec5f7d16068257cf3a2960da753974de4c631aad7ac0c9536407810c34` |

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
| INSIDE | D4 SERVING | CROSSING | OUTSIDE | governed door (InTr) admits the resolution; requires EXISTENCE=BOUND | PAIR(receipt_out, receipt_in) at the serving boundary | `sha256:a97e19bd31682de550c3d3cb6cfc563220036f79700a8e4ba74f496055cb781d` |
| INSIDE | D4 SERVING | CROSSING | HELD | governed door denies the resolution; requires EXISTENCE=BOUND | the hold record; a denied resolution is HELD, not lost | `sha256:596295d4f62df55ed7d031552754d5489605da93e8efdda9a596879e6e757e52` |
| HELD | D4 SERVING | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=BOUND | PAIR(receipt_out, receipt_in) at the serving boundary | `sha256:7b63d9096040cac1b3ba11a80e7788725b8fcd8a88b762303fd3f754ce0a0eb1` |
| HELD | D4 SERVING | CROSSING | INSIDE | the binding is withdrawn by its assertor | the withdrawal record; withdrawal is the assertor act, not a door refusal | `sha256:bf102c861478b2166ad070bf5d10013c7466a8ec38c62944b95ca6244b74e06b` |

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
| UNCLAIMED | D5 STANDING | STANDING | CLAIMED | a claim is asserted against the record | the claim record | `sha256:13cbc6d0a0d23be5cfe45931c0b14805449aa234c4eb2ccbf838e5689b5d1515` |
| CLAIMED | D5 STANDING | STANDING | STANDING | replay(binding_record) = MATCH | the standing derivation; a name stands only as the record it names stands | `sha256:4f1a44920604f25213d8f44b1ed9424f93acd6d76cf273049418cd962f1fad75` |
| CLAIMED | D5 STANDING | STANDING | NOT_STANDING | replay(binding_record) != MATCH | the not-standing derivation; a name bound to a record that does not replay does not stand | `sha256:a9cb63680d8d0f464ad3684849bf1f41b694a51354c51a1a04776aacfefb7445` |

Authority NONE. restatement_events: 0.
