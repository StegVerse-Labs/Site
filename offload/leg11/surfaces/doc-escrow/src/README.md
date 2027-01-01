# Document Escrow

Custody for sensitive packages, held apart from every table that
references them -- the escrow-separation principle (Rigel,
2026-11-24, general form): the sensitive package is never stored
with the table; it is held in a separate location and released only
on the correct transition. Tables hold records -- hashes,
references, states -- never the assets themselves, whether the
asset is money or documents.

This component holds document bytes for Legal Briefs (and, by the
same pattern, any board). It knows deposits, release states, and
reads under grant -- nothing about briefs, grades, or money.

- Demand-instantiated: `doc-escrow.socket` on 127.0.0.1:8807 only;
  the service is static, never enabled, dismisses itself when idle.
- The socket binds 127.0.0.1:8807 on the node; the service's GET
  surface (records only, never bytes) is public at
  escrow.stegverse.com through the named tunnel (determined
  2026-12-03). Every POST carries the board's service token
  (`state/board_token.txt`, 0600); custody moves only there.
- Crossings: `POST /deposit` (deposit pair), `POST /release`
  (release pair: to lawyer / client / destroy), `POST /read`
  (read pair; grant must be in the document's released_to set, or
  the grade grant for a deliverable -- custody never moves for
  grading). `GET /verify/<ref>` returns metadata, never bytes.
- Its own hash chain (`state/chain.jsonl`) is the custody record:
  what was held, released to whom, and when -- recomputable by any
  reader without holding the bytes.

State: `state/docs/` (bytes), `state/meta/` (per-document records),
`state/chain.jsonl`.
