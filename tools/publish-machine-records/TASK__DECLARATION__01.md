# TASK DECLARATION — Machine-records publication (FU-000033, Site issue #2010)

Directory-referent task under ST-002: the capability lives in this directory
(`tools/publish-machine-records/`); no workflow file is added or edited.
Any runner with a checkout of this repository can perform it.

## The task

Keep the two 8374 machine-readable records standing as anchored records in
this repository's published tree, so their content is derivable from the
repo and not only from the serving faces on the coordinator VM:

- `publish.py` fetches https://8374.stegverse.org/offer and
  https://8374.stegverse.org/router/catalog and places the bytes at
  `data/machine-records/offer.json` and `data/machine-records/router-catalog.json`,
  writing `data/machine-records/RECORDS__MANIFEST__01.json` with each
  record's source, fetch time, size, and SHA-256.
- A run is a refresh: it supersedes the placed generation and the manifest
  says so by its fetch times. The catalog is a living record — it
  regenerates from current router state — so a placed generation is a
  snapshot of record, and the manifest never claims the live face still
  equals it.

## Discharge

A run whose placed bytes recompute to the manifest's hashes, receipted by
the lane that ran it. The first run places both records; the carriage that
opened this task placed the offer record and the manifest generation
recording the catalog's identified state, because the catalog's 369,451
bytes exceed the connector contents route's per-call payload limit — the
first checkout run completes the pair.
