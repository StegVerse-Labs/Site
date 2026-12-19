# DCAC KV — Two-Platform Form, GEN 01

The Digital Currency Anchor Chain's own KV, installed on two
independent platforms in the same form. The DCAC owns the account
identity (its door key); a KV stands installed in each storage;
each copy's projection supplies the genesis announcement and the
most recent endpoint; the whole is recomputable and validatable
at any time by anyone holding a copy.

Contents: identity.json (the DCAC's KV identity and door
address), INSTALLATION__RECORD__01.json (the form of record; its
SHA-256 is anchored on the DCAC itself at the entry named in
identity.json), chain.jsonl and refusals.jsonl (the record),
RULE__ARTIFACT__DCAC__01.md (the governing rule), dcac_chain.py
(the writer, which fails closed without the rule artifact at its
pinned digest), verify.py (the standalone verifier),
PROJECTION.json (the two points).

Validate: run verify.py. It recomputes the fold from genesis;
MATCH, with the terminal equal to the projection's endpoint and
the installation record's digest agreeing, validates the copy.
The two platform copies validate each other when both points
agree across platforms.

No private key material is carried in this package. The DCAC's
door key stands in the DCAC's own custody only.

## The banner (BANNER__01)

This KV banners the anchor chain and the DCAC. The banner
(BANNER.json) keeps, for each chain, the genesis point, the
creation anchor point — the banner's creation digest anchored
into that chain at the entries named in the banner — and the
most recent endpoint, which advances by state transition diff
only (banner.py: refresh records the fold-verified segment
between the standing point and the current head and issues a
new banner generation; verify_banner.py checks a banner
against the chains). The chains live so long as one KV
projection carrying the banner is accessible.
