# StegNetwork — Diathesis spec

- Entry: StegNetwork
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__NETWORK__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegNetwork transition table GEN 01: the network stage of the generation discipline. A network is generated from this table the way the levels below it are generated from theirs. The network is the one intended dependency - the thing that connects the nodes - and it is still not a residence: a path is born for a crossing and dies at its receipt. Path state, including degradation, is a derivation at query time: a loss is localized on a named segment (StegNeuro), work downstream of it reads SHADOWED, and the shadow lifts only for work after the segment replays clean. Transit is a governed crossing. And the network stands only as the records of what it carried stand. The cured HELD exits carry upward unchanged.

## Table digest

- Recorded table_digest: `sha256:da55f6bc0702024f6dab5ec0b2a410cd8e7fdca0750b7d1a9f72ce50512dac58`
- Recomputed: `sha256:da55f6bc0702024f6dab5ec0b2a410cd8e7fdca0750b7d1a9f72ce50512dac58`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_network_gen01.py) carries.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_network_gen01.py — 66 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | N1 LINK | EXISTENCE | LINKED | an act needs a path | PAIR(link_receipt, record_binding) - the binding names the record the carried acts will stand on | `sha256:05f15327fba5b0ecc2e2696fa0952b2ab188260a233493ed1f4b5efd9765f5f0` |
| LINKED | N6 UNLINK | EXISTENCE | ABSENT | the act completes | the unlink record; no path persists between crossings - the network is the dependency, never a residence | `sha256:d0e40329018ceb5cf6610d66db3b0399bac8b8aef570a5d7b8f012fb9fc18c63` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | N2 TRANSMISSION | INPUT | RECORDED | none - a transmission request is unconditional at ingress; governance binds its transit, never its asking | the request record on the network chain | `sha256:1c798fdcd1bd62964fdeb32014ed0dc5edc360ee6adcd70eb2d0bfcc05d10dcb` |

### READABILITY

- Initial: `UNREAD`
- Terminals: `CURRENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNREAD | N3 SIGNAL | READABILITY | CURRENT | query | the derivation record; path state is derived from the chain at query time, never held | `sha256:40ce06b05150a20a4f0fc440ad918c345fa3a56db6aae76880325c4a56a1e502` |
| CURRENT | N3 SIGNAL | READABILITY | DEGRADED | a loss is localized on a named segment (StegNeuro) | the localization record naming the segment; work downstream of the loss reads SHADOWED until the segment replays clean | `sha256:bfd7e9643854f34d629fba355d0890f3a553e3229126080f4be3f30768ec6d73` |
| DEGRADED | N3 SIGNAL | READABILITY | CURRENT | re-query after the degraded segment replays MATCH | the derivation record; the shadow lifts only for work after the last good receipt | `sha256:a641fb957e92c2a2f9711202b0c8f615b9c36f9093ae9ceebce4cf2b36bc24d9` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | N4 TRANSIT | CROSSING | OUTSIDE | governed door (InTr) admits the transit; requires EXISTENCE=LINKED | PAIR(receipt_out, receipt_in) | `sha256:3aafa1a63b9b140357c03ed47fe0b48d33227f2053f6aa58a2090a573c43be1f` |
| INSIDE | N4 TRANSIT | CROSSING | HELD | governed door denies the transit; requires EXISTENCE=LINKED | VARIABLE(segment_after_last_good_receipt) | `sha256:896bd60bd1e335c926e02a051b10325b472355c1a64719ddd405fe8a19421ff6` |
| HELD | N4 TRANSIT | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=LINKED | PAIR(receipt_out, receipt_in) | `sha256:722da5e52643dfc91926db7023d73e2fa90fcc57ac9e77242e6f336b17c5e986` |
| HELD | N4 TRANSIT | CROSSING | INSIDE | the held transit is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:27320d1a4494e75d52b3ab2f903694c3b21916973d491f92a7204357962a5771` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | N5 STANDING | STANDING | CLAIMED | a claim is asserted against the carried records | the claim record | `sha256:f44af081882d004dee0b12ea6e8dba09e7d9235e93a32ec51cb0bcb94d0a086e` |
| CLAIMED | N5 STANDING | STANDING | STANDING | replay(carried_records) = MATCH - a network stands only as the records of what it carried stand | the replay itself | `sha256:a60f5024972ebed2ee09764c3d4f5f55ea8abdac96e6448fb32bad2f8b483a89` |
| CLAIMED | N5 STANDING | STANDING | NOT_STANDING | replay(carried_records) != MATCH | the replay itself, with the break named | `sha256:159df0d8e99109e1d2fd3ae8021c4b5a023490a0cab1d26e427bab91b8bd93d0` |

Authority NONE. restatement_events: 0.
