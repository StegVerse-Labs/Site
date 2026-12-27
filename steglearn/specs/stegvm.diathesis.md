# StegVM — Diathesis spec

- Entry: StegVM
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__VM__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegVM transition table GEN 01: the VM stage of the generation discipline. A VM is generated from this table the way the levels below it are generated from theirs. A VM is an ephemeral instance that exists when called: provisioned by the act that needs a machine, born from a restore record it is bound to at provision, and gone between acts. Replacement is a first-class transition, not a disaster: it is detected by relative change, work downstream reads SHADOWED until re-derivation, and the reborn machine stands as the same logical VM because the record, not the machine, is the continuity. Standing is by replay of the hosted records, and it survives replacement for the same reason. The cured HELD exits carry upward unchanged.

## Table digest

- Recorded table_digest: `sha256:7cc28a81f9a6cba19c4d9f956d68e7e9dea8dd03e616da8350b1e9292f737d76`
- Recomputed: `sha256:7cc28a81f9a6cba19c4d9f956d68e7e9dea8dd03e616da8350b1e9292f737d76`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_vm_gen01.py) carries.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_vm_gen01.py — 66 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | V1 PROVISION | EXISTENCE | PROVISIONED | an act needs a machine | PAIR(provision_receipt, record_binding) - the binding names the restore record the machine is born from and must re-derive | `sha256:af12d6efb99625ad63892ecc533683274cb6a2a62dd770c69b6240b5da78d223` |
| PROVISIONED | V6 RELEASE | EXISTENCE | ABSENT | the act completes or the machine is replaced | the release record; the machine holds nothing between acts - what stands is the record it can be reborn from | `sha256:2f224a01210ec552281002cb95ed1bbb9836401ba1bec0d67695d1ad62b91fda` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | V2 DEMAND | INPUT | RECORDED | none - a demand is unconditional at ingress; it summons the instance, governance binds what the instance does | the demand record on the VM chain | `sha256:3858c378686cb7d7109fff0fdca565e4002e2b7d4cb0fcec0253e54531164b9f` |

### READABILITY

- Initial: `UNREAD`
- Terminals: `CURRENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNREAD | V3 REPLACEMENT | READABILITY | CURRENT | query | the derivation record; machine state is derived from the restore record and live probes at query time, never held | `sha256:80cf126062b0d49a5436bbc3813af3c1a3d5e87b0db5945b88f1c68a44836a49` |
| CURRENT | V3 REPLACEMENT | READABILITY | REPLACED | a replacement is detected by relative change - the boot identity differs from the record | the detection record naming the changed identity; work downstream of the change reads SHADOWED until re-derivation | `sha256:86d369aa8a40132d14a2c80d809524063bc1be5f91a477fde5b6223d0a796fbf` |
| REPLACED | V3 REPLACEMENT | READABILITY | CURRENT | re-derivation from the restore record replays MATCH | the derivation record; the reborn machine stands as the same logical VM because the record, not the machine, is the continuity | `sha256:113fb90f54ca1b3f9d442ecbaaa48d265eaae8c67f4fb1dec650eb468de11719` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | V4 BOUNDARY | CROSSING | OUTSIDE | governed door (InTr) admits the crossing; requires EXISTENCE=PROVISIONED | PAIR(receipt_out, receipt_in) | `sha256:f23e3d2dab31871c068ceec8a1ccba5e8128203b69dfc7829268dde43d47aebb` |
| INSIDE | V4 BOUNDARY | CROSSING | HELD | governed door denies the crossing; requires EXISTENCE=PROVISIONED | VARIABLE(segment_after_last_good_receipt) | `sha256:ec8494cad2349753f4b7eb2e3c3f4b2e79044cb3e16d19461ae79a39baa683de` |
| HELD | V4 BOUNDARY | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=PROVISIONED | PAIR(receipt_out, receipt_in) | `sha256:ec045b224c494f69eb2c3f9be89cd6a12dd1d9c4254fc928d0d433c298767665` |
| HELD | V4 BOUNDARY | CROSSING | INSIDE | the held crossing is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:5d6c86f2fb28f8b20775da309ac9b4919f33f6e6afbbdcf16a578475b65d66a7` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | V5 STANDING | STANDING | CLAIMED | a claim is asserted against the hosted records | the claim record | `sha256:89680a9119612fde81430f779239201daf83d8b1f7b4e50ba67f01149432627b` |
| CLAIMED | V5 STANDING | STANDING | STANDING | replay(hosted_records) = MATCH - a VM stands only as the records of the acts it hosted stand, and standing survives replacement because it was never the machine's | the replay itself | `sha256:3cb1a0fc9c9d0be5dd7e5f85c3b33e2b7c1853d1957bf975dd89df659ccc8c80` |
| CLAIMED | V5 STANDING | STANDING | NOT_STANDING | replay(hosted_records) != MATCH | the replay itself, with the break named | `sha256:f54778d48d3ca639a1357ea0c5c96af66b89a5e2be03b474642c69cbeef9c332` |

Authority NONE. restatement_events: 0.
