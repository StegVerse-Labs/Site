# StegVerse Mail

Print-and-mail that receipts both sides of every transaction.

Upload a document, choose how it is mailed, see the whole price before
you pay, pay by card, USDC, or USDT. Every order crossing issues a
matched receipt pair -- one half held by the customer, one by the
service -- BEFORE any settlement. The disposition resolves first: on
NON-ALLOW nothing is settled, nothing is captured, there is no
settlement surface at all, and the pair is the proof. Fulfillment
transitions (printed / mailed / delivered) are receipted the same
way; the mailed receipt records the induction facility and the actual
USPS postage class purchased, so a speed tier exists on the label or
the record shows it was not bought.

Built 2026-11-23, at Rigel's direction, the night Have It Printed,
LLC charged his cards while its pages stated the cards had not been
charged. This service is the structural answer: a claim about a
transaction is either backed by its pair or it is not made.

## Form

Demand-instantiated, in the fleet's standing form: systemd holds only
the socket (127.0.0.1:8805); an arriving act (a page view, an order
crossing, a verify) instantiates the service, which dismisses itself
after 120 s idle. At rest it costs nothing. State -- orders, held
documents, the receipt chain -- lives on disk under `state/`; an
instance dismissal loses nothing. Registered in the fleet-restore
manifest, so VM-replacement waves restore the socket automatically.

## Routes

- `GET /` -- the order page
- `GET /offer` -- pricing and rails (offer.json, OFFER__SVMAIL__01)
- `GET /health`, `GET /replay`, `GET /chain/manifest.json`
- `GET /verify/<crossing_id>` -- pair state + recompute verdict
- `POST /order` -- the order crossing (issues the pair)
- `POST /settle` -- settlement confirmation (ALLOW orders only)
- `POST /fulfill` -- printed / mailed / delivered transitions

## Evidence

Drill (`drill.py`, run at build 2026-11-23): 28/28 PASS -- ALLOW pair
linked and recomputing, settlement + fulfillment transitions,
document deleted at the terminal state, NON-ALLOW pair issued with
the failed predicate named and settlement refused, full replay MATCH
(12 entries, 2 crossings, terminal anchor
3f6f1e256b0ad517a5f7f423fca150e344bd648569dc5c613603c4118b7414a9),
and a tampered chain copy localized at the tampered entry. Every real
order that crosses adds a pair to this replay-verifiable chain: the
usage record is itself evidence of the receipt-pair method doing
work.

## Public binding

mailed.stegverse.com -- placed by Codex 2026-11-23 22:51 CST (proxied
CNAME to the fleet tunnel 0aec1441-924f-4cb6-bcb8-b9c251511a6c,
ingress to http://127.0.0.1:8805) under
CODEX__TASK__CLOUDFLARE__BINDING__01 (hand-delivered by Rigel; the
task lives in this tree, outside the GitHub registry flow).
Coordinator-verified the same evening: local and public chain
manifests identical (12 entries, 2 pairs, terminal anchor
3f6f1e256b0ad517a5f7f423fca150e344bd648569dc5c613603c4118b7414a9),
/health and /offer 200 publicly, order page 200 text/html. A required
probe in the fleet-restore manifest now watches the public health
surface.

## Remainders (not built yet, stated plainly)
- Card rail: settlement is a recorded handoff state; live Stripe
  checkout wiring for the LLC account is the next integration step.
  USDC/USDT rails carry the live rails' payTo addresses; settlement
  confirmation is recorded via /settle (no on-chain watcher yet).
- Fulfillment: transitions are receipted via /fulfill; the routed
  print/induction partner hookup is the next build step.

## GEN 02 (2026-11-24) -- the eight-lane review cures

GEN 01 is preserved as `mail_service.py.gen01` (drill `drill.py`,
28/28, run against the live instance at build time). GEN 02
(`mail_service.py`, drill `drill_gen02.py`, 38/38 against an
isolated instance) cures the convergent findings of the eight-lane
public review of GEN 01:

- Transport: the full security header set on every response
  (HSTS, strict CSP with externalized CSS/JS -- which also
  removes third-party script execution from the order page),
  and an http-scheme request redirects to https (301 GET /
  308 POST) before any route runs. The GEN 01 form collected
  names, addresses and documents over cleartext with no headers.
- Pricing honesty: POST /quote counts the document's pages on
  the server and prices base + per-extra-page; the quote
  (document hash, pages, class, rail, total) is BOUND into the
  order (predicate quote_bound) -- the GEN 01 page displayed a
  1-page price for every document under a "whole price before
  you pay" headline. The quote also carries each rail's network
  cost: the customer's wallet pays it, never the service --
  USDC on Base under a cent; USDT on Tron burns ~6.4 TRX
  (~$2.00) / ~13 TRX (~$4.05) unstaked at the Nov 2026 chain
  parameters, nothing with staked or rented energy. The order
  process surfaces the cost and steers small orders to card or
  USDC (Rigel's direction: reducing the cost is part of the
  order process).
- Misuse surface: acceptable_use_accepted is an order predicate
  recorded in the pair (no threatening/fraudulent mail, no
  imitation official notices); at settlement, a USDC/USDT payer
  address is screened against the service's sanctions denylist
  (state/denylist.json; failed_predicate
  payer_sanctions_screen); the offer and terms state the
  unsolicited-transfer policy (a transfer outside an order is
  not an order).
- Consumer paper: /terms names the operator (StegVerse LLC),
  the network-fee incidence, retention for documents AND for
  names/addresses/payment references, and the fulfillment
  disclosure (early operation; orders may rest at RECEIVED;
  cancellation with full return to source until induction).
  POST /cancel (capability = the document hash from the
  customer's receipt pair) + POST /return-confirm implement the
  promised return. Postal tiers are filed as PRICE SCHEDULE 01
  Addendum 02.
- Discoverability: /status (human order lookup over /verify),
  /proof (live anchor + manifest/replay/export/verifier links),
  /chain/export.json, /verify.py (standalone verifier; it
  identifies as stegverse-chain-verifier/1.0 because the edge
  refuses the default Python-urllib agent),
  /.well-known/security.txt.
- Client: the FileReader race is closed (read-sequence guard;
  submit disabled until a quote returns), limits checked
  client-side as well as server-side, an idempotency key
  (hash of the order intent) is honored server-side -- a retry
  returns the same crossing; the same key with a different
  order is a 409. Sender address line 2 added. Plain-language
  pass on the human pages; the machine offer keeps the precise
  vocabulary.
- Composition: Legal Briefs /mail-forward now quotes first and
  carries the acceptable-use acceptance from the claim act.
