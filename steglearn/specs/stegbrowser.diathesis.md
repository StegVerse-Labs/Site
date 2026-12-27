# StegBrowser — Diathesis spec

- Entry: StegBrowser
- Language: Diathesis
- Governing language generation: LANGUAGE SPEC GEN 03, filed 2026-12-15 under STEGOS-LANGUAGE-CONVERSION-001
- Source table: TRANSITION__TABLE__BROWSER__GEN01.json (transition table GEN 01)
- Generated mechanically from the source table by generate_entry_specs.py; no hand-authored content beyond the fixed spec form.

The source table's own description, verbatim:

> StegBrowser transition table GEN 01: the browser stage of the generation discipline. A browser is generated from this table the way the node and the app are generated from theirs. A browser presents records; it holds none. It is born when an act opens it; its tabs are state that survives closing because the tab record persists while the browser does not; a navigation is a governed crossing, asked unconditionally and admitted or held at the door; and it stands only as what it presents stands. The cured HELD exits carry upward unchanged.

## Table digest

- Recorded table_digest: `sha256:d718c1e136a3b4ffadd4f157974b91234b5076bb3c8de1079bf7146ae15b61f9`
- Recomputed: `sha256:d718c1e136a3b4ffadd4f157974b91234b5076bb3c8de1079bf7146ae15b61f9`
- Standing: EQUAL — the recorded field recomputes exactly under LANGUAGE SPEC GEN 02 §2, in the projection this table's own checker (check_table_browser_gen01.py) carries.

## Conformance standing

- Corpus baseline, 2026-12-15: check_table_browser_gen01.py — 66 PASS, 0 FAIL; TABLE CONFORMANT, 13 rows, 5 aspects.
- Row digests: recomputed from the canonical row bodies at generation time, 13/13 EQUAL to the stored fields.

## Aspects

### EXISTENCE

- Initial: `ABSENT`
- Terminals: `ABSENT`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| ABSENT | BR1 OPENING | EXISTENCE | OPEN | an act opens the browser | PAIR(birth_receipt, record_binding) - the binding names the records its tabs will face | `sha256:2eceb95f801bbafb4d1d6d19b06ff84b30e304a1766bfcba338b86f9c5a3e843` |
| OPEN | BR6 CLOSING | EXISTENCE | ABSENT | the act completes | the closing record; tab state persists as record, the browser does not | `sha256:3408d606ce6d5ca79f7caccfe3cd9b2bf144e7ae4ef43bbf95276438ad051c22` |

### INPUT

- Initial: `UNRECORDED`
- Terminals: `RECORDED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNRECORDED | BR2 REQUEST | INPUT | RECORDED | none - a navigation request is unconditional at ingress; governance binds its crossing, never its asking | the request record on the browser chain | `sha256:168be452204aad3e9519a5946052e2416f4cd5af09f1ea2e8118ada2ca752286` |

### READABILITY

- Initial: `UNDERIVED`
- Terminals: `DERIVED`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNDERIVED | BR3 TAB | READABILITY | DERIVED | query | the derivation record; a tab is state that survives closing - its record persists, its face is derived per query and holds nothing | `sha256:2bd071c5ec8e43ae6430f86acda579339b629bc3231013cd5673e70255fd1767` |
| DERIVED | BR3 TAB | READABILITY | STALE | a transition lands on a faced record after the last derivation | the faced record's own transition record | `sha256:08c725b83b6fc312deb33d5183af1a474a6c6407303dbdaada3971af729236e8` |
| STALE | BR3 TAB | READABILITY | DERIVED | re-query, by relative change against the last derivation | the derivation record | `sha256:135b46eab1d6d09f5a6ce0afdeb90f50782f5806f8c02a300b6294df74e18b69` |

### CROSSING

- Initial: `INSIDE`
- Terminals: `OUTSIDE`, `HELD`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| INSIDE | BR4 NAVIGATION | CROSSING | OUTSIDE | governed door (InTr) admits the navigation, to a destination the holder is connected to; requires EXISTENCE=OPEN | PAIR(receipt_out, receipt_in) | `sha256:39e5898fd3c5871ca8f5b0e52ca081b4974b23b867cd12eac296eea1b365e279` |
| INSIDE | BR4 NAVIGATION | CROSSING | HELD | governed door denies the navigation; requires EXISTENCE=OPEN | VARIABLE(segment_after_last_good_receipt) | `sha256:ce61f00aeec1d7ecfdec6bf732ad6a9540a10e01175694d98718b16532ca095d` |
| HELD | BR4 NAVIGATION | CROSSING | OUTSIDE | governed door (InTr) admits on re-presentation; requires EXISTENCE=OPEN | PAIR(receipt_out, receipt_in) | `sha256:11a8b97bb9b8648e77d41ad3ad13f683cfa6f8c2ffa958115d4e02b558f57260` |
| HELD | BR4 NAVIGATION | CROSSING | INSIDE | the held navigation is withdrawn by its assertor | the withdrawal record; the segment closes at the last good receipt | `sha256:ed0593fc97891cb4a36742d82ab7f0d28a27e421e2033996c7e7758cac3220f9` |

### STANDING

- Initial: `UNCLAIMED`
- Terminals: `STANDING`, `NOT_STANDING`

| From | Block | Element | To | Guard | Receipt | row_digest |
| --- | --- | --- | --- | --- | --- | --- |
| UNCLAIMED | BR5 STANDING | STANDING | CLAIMED | a claim is asserted against a presented record | the claim record | `sha256:ca50b46cf245ee0e4176a051848e544bb7abf65e727269630fc476dce7ddd192` |
| CLAIMED | BR5 STANDING | STANDING | STANDING | replay(presented_record) = MATCH - a browser presents; it stands only as what it presents stands | the replay itself | `sha256:8ea3d3560b3b045fb11b04e2e2d8a13588251e30d2034e6b8786458224fea58e` |
| CLAIMED | BR5 STANDING | STANDING | NOT_STANDING | replay(presented_record) != MATCH | the replay itself, with the break named | `sha256:88b9e7344458f0953e544e7152e9c52c9e96557098ac9ced8e87d68b49ddc5e3` |

Authority NONE. restatement_events: 0.
