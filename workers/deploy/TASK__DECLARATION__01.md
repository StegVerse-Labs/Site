# TASK DECLARATION — Worker deployment mechanism (FU-000018)

Directory-referent task under ST-002: the capability lives in this directory
(`workers/deploy/`); no workflow file is added or edited by this task. Any
runner with a checkout of this repository and the two environment values
below can perform it — a lane, an Actions runner if a dispatch door is later
provisioned through the repo's own governance, or a local shell.

## The task

Keep the Cloudflare Worker scripts that serve StegVerse names deployable
from this repository, and keep the repository's sources proven against the
account:

- `deploy_worker.py verify <name|all>` — the deployed bytes' SHA-256 equals
  the repo file's, per `deploy_map.json`. This is the standing check.
- `deploy_worker.py fetch <name>` — write the deployed bytes into the repo
  path named in the map. This is the carriage route for the three scripts
  whose only standing copy is the deployed bytes (stegnode-projection,
  stegverse-kv-review-v3-8a901fd, site) and for the deployed generation of
  chain-exports (which lands at `workers/crossing-door/chain-exports.deployed.js`,
  a distinct labeled generation beside its build tree — never merged with it).
- `deploy_worker.py deploy <name>` — put the repo file on the account, then
  verify by readback hash. Deploys run only from `main`: the carriage branch
  merges first, so what deploys is what the record holds.

## Inputs — CORRECTED 2026-12-31 (the principal's TV/TVC correction)

The credential for these acts is never provisioned to a runner and never
stands as a secret anywhere. Credential authority is TV/TVC only
(StegVerse-Labs/TV production-authority notice, 2026-08-26): TV hands
bounded material to TVC, TVC injects the ephemeral secret/workflow material
at act time, and the act runs inside that boundary. `CLOUDFLARE_API_TOKEN`
and `CLOUDFLARE_ACCOUNT_ID` reach `deploy_worker.py` only as ephemeral
environment material injected for the single act, and are gone with it.
The acts themselves are filed as StegVerse-Labs/TVC issue #583; this
declaration's earlier standing-secret form is withdrawn. Until an act runs
under that form, `plan` runs token-free and prints the repo state of every
script in the map.

## Discharge

A run that ends with every named script EQUAL (verify), a fetched file whose
hash is printed into `WORKER__SOURCES__MANIFEST__01` (fetch), or a deploy
whose readback hash equals the repo file's (deploy) — receipted by the lane
that ran it. A DIFFER or a failed readback is a non-discharge and is reported
as one, with the two hashes.
