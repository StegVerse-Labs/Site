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

## Inputs

- `CLOUDFLARE_API_TOKEN` — a token with Workers Scripts read/edit on the
  account, held wherever the runner keeps secrets (an Actions secret, a lane
  vault). Never in the repo.
- `CLOUDFLARE_ACCOUNT_ID` — the account id.

Provisioning those two values is this task's one standing predicate. Until
they are provisioned, `plan` runs token-free and prints the repo state of
every script in the map.

## Discharge

A run that ends with every named script EQUAL (verify), a fetched file whose
hash is printed into `WORKER__SOURCES__MANIFEST__01` (fetch), or a deploy
whose readback hash equals the repo file's (deploy) — receipted by the lane
that ran it. A DIFFER or a failed readback is a non-discharge and is reported
as one, with the two hashes.
