# CLOSE LABEL CORRECTION 01 — what AC 339–342 / DCAC 43–46 claimed early

Filed 2026-12-24, cure round 3 wave D, on round-3 finding R3-13
(Claude round 3). The entries stand as filed; this correction
names the one phrase in their labels that ran ahead of the
evidence.

## The labels

The four twin segment closes at AC 339–342 / DCAC 43–46 (the
four EVM rails at their 9-entry heads, cure round 2 wave B)
carry the purpose phrase "(R2-06/R2-07 discharged)".

## What the evidence order actually was

- R2-06 (a receipt-rung crossing under the designated keys on
  each rail) had in fact run before the closes were issued.
  That half of the phrase was accurate when written.
- R2-07 (signed designation confirmations) stood at five
  signatures per rail: the outgoing shared payer (ECDSA), both
  designated keys (ECDSA), and both designated keys' SLH-DSA
  successors. The outgoing shared keys' own committed SLH-DSA
  successors had not signed. The designation was therefore not
  confirmed in full, and "R2-07 discharged" ran ahead of the
  evidence at the hour the closes were issued.

## The cure

On 2026-12-24, cure round 3 wave D (finding R3-06), the
outgoing payer's committed successor (39fef31833bf72bd2281…)
and the outgoing receptor's committed successor
(653b156859b91e1232…), the latter standing in the identical
position, signed the designation statement's stored canonical
bytes on each rail. The signatures stand verified at seq 10 of
each rail chain as KEY_DESIGNATION_SUCCESSOR_CONFIRM entries:

- ethereum head 326c6530cf537a82e3142202c3d506a9b667aefa3d2810bddac6a7aead74dcb5
- polygon head 51adde765e25e6db1d6dd234c2608a133a8e87831b11d7e6e4110542cd8de889
- arbitrum head 76e7cfbce34d6be385494cfdee8cb295d0e1f6d2dce0975f0f3c34df4a1c2d7a
- bsc head 2ee20ddb4ea27c2dc1d2254f02f791c3a2b6c742f562fcc14e99e8dec5a41c73

Fresh twin closes at the 10-entry heads supersede the
339–342 generation for these segments: AC 352–355 /
DCAC 55–58. R2-07 stands discharged from the wave D act, not
from the earlier closes' labels.
