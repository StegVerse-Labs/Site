# Legal Briefs

A StegVerse service. Legal work, posted as briefs and receipted on
both sides. The build specification Codex produces the production
form from is `LEGAL__BRIEFS__BUILD__SPEC__01.json` in this tree.

## What it does

A client (or a bot acting for one) posts a brief: matter class,
jurisdiction, public scope, fee, deadline, required elements, and a
rubric fixed at posting. The fee is escrowed and **verified before
the brief is claimable** — disposition before exposure. A licensed
lawyer claims the brief; the claim is a disposition against named
predicates: license fields present, jurisdiction match, matter-class
eligibility **computed from the lawyer's receipted record**,
conflicts attested, capacity attested. The lawyer downloads the
matter documents by capability, delivers the work product, and the
delivery is graded mechanically against the posted spec. Escrow
releases on PASS and returns on FAIL; a failing grade stands on the
lawyer's record and can narrow their eligibility in that matter
class until cured by a supervised passing delivery.

This service performs no legal work. Postings carry scope, never
client confidences. Access needs no account anywhere except deposit
by traditional accounts; every other act uses the crossing ID plus
the holder's receipt-half hash as the capability.

## Pages

- `/` — the human-visible table of entries
- `/documents` — document upload / download
- `/proof` — proof of deposit and payment (`/proof/<brief_id>` JSON)

Machine surface: `/health`, `/offer`, `/chain/manifest.json`,
`/replay`, `/verify/<brief_id>`, `/lawyer/<bar_number>`.

## Form

Demand-instantiated: `legal-briefs.socket` only; the service is
never enabled; it dismisses itself after 120 s idle. State lives in
`state/` in this tree — dismissal or host loss loses nothing.

## Verify

```bash
python3 drill.py
```

Drills the full loop: posting (plus a NON-ALLOW posting), deposit,
a jurisdiction-mismatch NON-ALLOW claim, a conforming claim,
document round-trip by capability, a passing graded delivery with
escrow release, a failing delivery with escrow return, the failing
lawyer's eligibility narrowing, and a cure — closing with a full
chain replay and a tamper check on a copied chain.

## GEN 02 (2026-11-24) -- the landed design, built

GEN 01 is preserved as `legal_briefs_service.py.gen01`; its drill is
`drill.py` (36/36). GEN 02 (`legal_briefs_service.py`, drill
`drill_gen02.py`, **55/55 PASS**) carries the design Rigel landed
2026-11-24 00:58-01:31 CST:

- **Document escrow separation.** Document bytes live only in the
  separate Document Escrow component (`~/workspace/doc-escrow`,
  127.0.0.1:8807, localhost-only). The board's state holds hashes,
  escrow references, and release states -- the drill asserts no
  `.bin` ever appears under the board's state tree.
- **Enrollment binding.** `POST /enroll` binds a bar identity to a
  pay account: the account holder is the lawyer, or a firm account
  bound on the record by attestation (`payee_matches_lawyer`).
  Re-enrollment is a new binding version, never an edit.
- **The claim fee is the bar and ID check.** Claiming costs $6.00
  per brief (the verification line of the landed fee schedule),
  paid from the bound account. New claim predicates: `enrolled`,
  `identity_matches_enrollment`, `claim_fee_paid`,
  `payer_matches_bar_record`. Identity is re-proven at every claim.
- **Payee-matched settlement.** `/settle-confirm` RELEASED requires
  the destination to hash-match the claiming lawyer's enrolled
  account (`payee_match`); RETURNED requires the refund destination
  to be the deposit's source (`return_to_source`). Mismatches are
  receipted NON-ALLOW settlement pairs; the pending state holds.
- **Suite-class packets.** Every posting deposits an instructions
  member (spec, elements, rubric -- canonical JSON) into escrow;
  matter documents join the packet as deposited. At claim the
  packet seals and `packet_sha256` is bound into the claim pair.
  Post-claim uploads are chained packet addenda.
- **Release transitions.** Claim releases the packet to the lawyer;
  grading reads the deliverable in escrow under the grade grant
  (custody never moves); RELEASED releases the deliverable to the
  client; RETURNED returns it to the lawyer. Downloads are
  role-checked (client / lawyer capability) against release state.

## GEN 03 (2026-11-24) -- the eight-lane review cures

GEN 02 is preserved as `legal_briefs_service.py.gen02` (drill
`drill_gen02.py`, 55/55). GEN 03 (`legal_briefs_service.py`, drill
`drill_gen03.py`, 79/79) cures the convergent findings of the
eight-lane public review of GEN 02 (Grok Coordination, Codex,
ChatGPT, Claude Chat, Grok Chat, Gemini Chat, Gemini Tasks,
Coordinator surface):

- Capability tokens travel in request bodies, never URLs (the
  GEN 01/02 GET download put the token in the query string; that
  route now answers 405). Token inputs are masked password
  fields. POST /reissue rotates a capability against the current
  token, or recovers a client's lost capability against the
  deposit crossing's rail + reference; every re-issuance is a
  receipted capability pair and retires the old commitment.
- Every response carries the security header set (HSTS, strict
  CSP with externalized scripts/styles -- which also removes
  third-party script execution from the capability pages,
  nosniff, frame denial, referrer policy, no-store), and an
  http-scheme request at the edge is redirected to https before
  any route runs.
- Public verifiability at the ecosystem standard: /proof shows
  the live terminal anchor and links the chain manifest, the
  replay, the full export (/chain/export.json), and a standalone
  stdlib verifier (/verify.py, served from verify_template.py;
  it identifies itself as stegverse-chain-verifier/1.0 because
  the edge refuses the default Python-urllib agent).
- Copy states the true predicates: the claim fee's payment
  re-proves control of the enrolled, identity-bound pay account;
  bar standing is attested at enrollment and tracked through the
  graded record (Terms says "attestation, not verification";
  bar-directory verification remains the named hardening).
  A /terms page names the operator (StegVerse LLC), the fees,
  the custody, and the recovery paths; the board explains how
  posting and claiming work.
- A poster may withdraw an unclaimed brief (POST /withdraw):
  RETURN_PENDING through the ordinary settlement path, deposit
  back to source on a confirmed receipt. A claim must precede
  the brief's deadline (claim_before_deadline).
- Counsel questions raised by the review (referral-fee /
  fee-splitting rules, money transmission, IOLTA interaction)
  are NOT build items; they stand on the counsel list.
