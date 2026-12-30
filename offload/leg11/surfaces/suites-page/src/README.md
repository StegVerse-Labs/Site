# Suites on-ramp (Q-67) — suites.stegverse.org host origin

The third component of the 0R10N15 purview: the automated
suite-generation on-ramp, built to the spec of record
`CODEX__SUITES__PAGE__INSTRUCTIONS__01` (the same instructions the
Codex lane holds; non-author validation is that lane's remainder).

- `suites_service.py` — the page + pipeline service on
  127.0.0.1:8804 (systemd `suites-page.service`; restore with
  `install.sh`). Routes: `/` the page (stage status and pricing
  rendered from live checks and the LIVE 8374 offer), `/health`,
  `/status.json`, `POST /intake` (S1–S5), `/runs/<id>` delivery
  (+ `/bundle.zip`, `/analysis.json`), `/registry.json`,
  `/chain/replay` (this service's receipt-pair chain),
  `/specimen/lantern/{log,releases,coverage}` (the hosted specimen
  framework's public evidence surfaces).
- `specimen_product.py` — the hosted specimen suite's x402 product
  origin on 127.0.0.1:8899 (systemd
  `suites-specimen-product.service`), registered on the 8374 router
  by the pipeline's connection step. Specimen-only payTo in
  `state/specimen_product_key.json` (0600).
- `state/` — intake records (verbatim), run records, generated
  suites, the receipt-pair chain (`chain.jsonl`), the registry of
  delivered suites, and the specimen-suite pointer. Generated
  suites are work product: each proves conformance in-suite.

The pipeline wraps the existing Q-67 generator
(`~/workspace/0r10n15-generator`) — it does not reimplement it:
S3 is `generator.pipeline.generate`, S4 registration is
`generator.connect.register_product`, and every post-generation
suite mutation follows the same staged discipline (snapshot,
write, rebind manifest, re-install proof, independent CONFORMANT
gate, restore byte-for-byte on failure).

PUBLIC BINDING STATE: suites.stegverse.org has no DNS record and
no ingress rule on the Cloudflare named tunnel (established by
public DNS query at build time). The binding is a two-operation
composite for a lane holding a scoped Cloudflare API token (the
Codex lane placed the sibling bindings), or for the principal via
the Cloudflare connector consent flow. Until it lands, the page
is live at the host origin only and labels that state on its
face. See SUITES__PAGE__BUILD__RECORD__01 (KV + #3443).
