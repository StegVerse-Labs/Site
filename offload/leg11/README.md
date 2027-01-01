# Offload Leg 11 — B4 / B5 / B6 package

**Program:** Offload Completion 01 (census filing `CENSUS__AND__PROGRAM__OFFLOAD__COMPLETION__01`, Ecosystem KV coordination folder).
**Issue:** StegVerse-Labs/Site#1949. **Build carriage:** PR #1951.

This directory is the Leg 11 build: the per-surface dispositions for the B4 SVAI
seat, the B5 member-services cluster, and the B6 sales/coordination cluster,
executed as repository carriage.

- `DISPOSITIONS__B4_B5_B6__01.md` / `.json` — one disposition per surface
  (25 surfaces): REPO_FORM (source + install path carried here),
  PARTICIPATION_INSTALL (B4: carried as an install package for a lane's own
  surface), or RETIRED_ON_RECORD (no consumer on the record; source archived,
  no installer). Each entry names its consumer evidence, its state heads at
  carriage (the fold basis), and exactly what its coordinator-run absence
  window still needs.
- `surfaces/<package>/` — per-surface packages: `src/` (runtime source,
  byte-identical to the workspace originals, hashed in `SURFACE.<name>.json`),
  `systemd/` unit templates (workspace path rendered as `__LEG11_WORKSPACE__`
  at install), and `install.sh` (absent for the retired surface, by design).
  State, credentials, escrowed bytes, member data, and model weights are
  never carried; their recorded heads and asset identities are.
- `verify_leg11.py` — the package self-check (stdlib only): disposition
  completeness against the issue's named surface set, per-surface manifest
  verification, package MANIFEST verification, credential-shape scan.
  Declared as the `offload-leg11-package` task in the repo's
  `declared-tasks.yaml` (ST-002: a new check is a declared task, never a new
  workflow file).
- `MANIFEST.json` — SHA-256 + size for every file in this package.

**What this build is not:** no absence window was run from here. Discharge of
each function is the coordinator-run VM-down window against this merged
package, graded from the published record, per the discharge split stated on
issue #1949. Surfaces whose consumers live in other legs' scopes (kv-assistant
/ Leg 7, the GEN 16/17 faces and system-state-hub / Leg 9) are carried here as
the source of record, with the convergence named in their dispositions.
