# GENESIS WELD CORRECTION 01 — what AC 296–300 / DCAC 5–9 pin

Filed 2026-12-24, cure round 2, on round-2 finding R2-04 (Claude
Opus re-audit; ChatGPT service_genesis FAIL; Grok concurring).
The entries stand as filed; this correction names what they pin.

## The finding

Anchor entries 296–300 and their DCAC twins 5–9 are labeled as
welds of each rail's "genesis terminal." Their digests are the
genesis terminals of the rails' harness service chains (the
PairChain mountings the rail services run), NOT the genesis
entries of the welded rail chains of record (the chains the
status faces now project as `chain` and export at /chain).
A reader who walks a welded rail chain looking for the welded
digest at its genesis does not find it there.

## The five pins, exactly

| weld | digest pinned | rail | welded chain's own genesis hash |
|---|---|---|---|
| AC 296 / DCAC 5 | da4d1d76dd2bd9eb… | Solana | 2dd4a19581c4b43b… |
| AC 297 / DCAC 6 | c2fb55f181bb3bef… | Ethereum | 1ac1f3ddcf4afb7c… |
| AC 298 / DCAC 7 | db4f5773ba4f9ca7… | Polygon | b2bd9602fe183156… |
| AC 299 / DCAC 8 | e458260cdebd568a… | Arbitrum | adb068b4130a4dde… |
| AC 300 / DCAC 9 | bbe7cfdaa01ec9b9… | BNB Chain | c174c217bf7cd9e8… |

Each pinned digest equals the terminal of that rail's service
chain as the status faces disclose it (`service_chain` block,
kept separate from the welded `chain` block since the wave-1
face cure). The harness chains are one-entry genesis chains;
through them no crossing has run.

## What pins the welded chains

The welded rail chains themselves are pinned by the later
welds — AC 309–313 / DCAC 15–19 at their four-entry heads, and
AC 326–328 / DCAC 31–33 (with 324/325 and DCAC 30 for Ethereum)
at their five-entry heads after the per-rail key designations.
From any pinned head the chain recomputes entry by entry to
its genesis, so each welded chain's genesis entry is covered
by the head welds. The genesis welds of 296–300 / 5–9 stand as
pins of the harness genesis terminals, and are to be read as
such from this correction forward.
