#!/usr/bin/env python3
"""Registered work-claim carriage for SKAP establishment PRs.

The Site repository's pre-work claim gate
(scripts/site_handoff_orchestrator.py — enforced on every pull
request by the Site Handoff Orchestrator's `reconcile` check and
by the Ecosystem Heartbeat Orchestration workflow's
`validate-heartbeat-contract` job, which runs the same
orchestrator) requires each PR branch to resolve to exactly one
ACTIVE claim in the session work-claim registry
(data/session-work-claims.json plus the append-only fragments in
data/session-work-claims.d/*.json), the claim's `branch` equal to
the PR branch and its `handoff` naming a file that exists in the
repository.

The SKAP establishment carriage shipped without claims from its
first PR (DOOR__CONVERSION__08 step 2, 2026-12-25 ~17:00 CST):
12 establishment PRs and ~35 failed checks on those two gates,
all merged while red. The recheck/chain8374 establishment
carriage carried no claims either (PR #1786 failed both checks
the same way). This module is the cure, built into the
establishment tools themselves — prepare_from_projection.py and
establish.py both call it — so no establishment batch can ship
without its claim:

  ensure_claim(...) writes the branch's claim fragment into
  data/session-work-claims.d/ in the same working tree the
  establishment batch is prepared in, before the PR opens. It is
  idempotent (a second tool in the same batch verifies the
  fragment the first one wrote) and fails closed if another
  active claim already owns the branch, if the claim id is
  already taken, or if a dependency surface is already actively
  claimed by a different claim.

  release_claim(...) terminalizes the claim, after the PR
  merges, IN ITS OWN fragment: state -> RELEASED_COMPLETE with
  the merge evidence (pull_request, release_commit,
  claim_released_at, archive_eligible), every other field
  preserved — the exact delta the orchestrator's
  terminalization-only PR route accepts
  (validate_terminal_claim_delta). The registry's
  sparse-tombstone overlay is a different mechanism and is not
  the PR-gate route; it is not used.

The claim's handoff is the standing mirror handoff for this
surface, docs/SKAP_SIGNING_ESTABLISHMENT_MIRROR_HANDOFF.md, and
its handoff_revision is that file's SHA-256 in the working tree.

CLI:
  work_claim.py ensure --root R --branch B --claim-id ID
      --task-id T --work-key K --goal G --surfaces s1,s2
      --paths p1,p2 [--worker W] [--expires E] [--next-task N]
  work_claim.py release --root R --claim-id ID
      --pull-request N --release-commit SHA
  work_claim.py resolve --root R --branch B
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

FRAGMENT_TYPE = "stegverse_session_work_claim_registry_fragment"
REPOSITORY = "StegVerse-Labs/Site"
HANDOFF = "docs/SKAP_SIGNING_ESTABLISHMENT_MIRROR_HANDOFF.md"
ACTIVE_STATES = {"CLAIMED", "CLAIMED_FOR_IMPLEMENTATION",
                 "CLAIMED_FOR_VALIDATION", "CLAIMED_FOR_INTEGRATION",
                 "MACHINE_OWNED"}
DEFAULT_EXPIRES = (
    "Terminalize on merge of the establishment PR (the claim "
    "terminalized in its own fragment, carrying pull_request, "
    "release_commit, claim_released_at); or release by exact "
    "six-field disposition without completion claim.")
DEFAULT_EVIDENCE = [
    "skap-establishment.validate and "
    "skap-custody-establishment.validate green on the PR",
    "Site Handoff Orchestrator (reconcile) and Ecosystem "
    "Heartbeat Orchestration (validate-heartbeat-contract) "
    "green on the PR, verified by check-run readback",
    "Published chain verifiers MATCH at the advanced heads",
]
DEFAULT_BOUNDARIES = [
    "No claim/orchestration gate relaxation",
    "Establishment data, projections, receipts and the claim "
    "registry only; no workflow files (ST-002)",
    "One active claim per establishment branch",
]
DEFAULT_NEXT_TASK = (
    "Next act of the DOOR__CONVERSION__06 sequence per the "
    "governing record DOOR__CONVERSION__08")
CHAIN_PATHS = {
    "op": ["skap/data/export.ndjson",
           "skap/data/manifest.json",
           "skap/projection/export.ndjson",
           "skap/projection/ESTABLISHMENT__LOG.jsonl"],
    "custody": ["skap/custody/data/export.ndjson",
                "skap/custody/data/manifest.json",
                "skap/custody/projection/export.ndjson",
                "skap/custody/projection/ESTABLISHMENT__LOG.jsonl"],
}


def standard_paths(chains):
    out = []
    for chain in ("op", "custody"):
        if chain in chains:
            out.extend(CHAIN_PATHS[chain])
    return out


def _claims_dir(root):
    return os.path.join(root, "data", "session-work-claims.d")


def _fragment_path(root, claim_id):
    return os.path.join(_claims_dir(root), claim_id + ".json")


def _loaded_claims(root):
    """Claims visible in this working tree: the canonical
    registry (if present) plus every fragment present. The full
    registry validation runs in CI on the PR; the checks here are
    scoped to this claim (branch ownership, id uniqueness,
    dependency-surface collision)."""
    claims = []
    canonical = os.path.join(root, "data",
                             "session-work-claims.json")
    if os.path.exists(canonical):
        claims.extend(json.load(open(canonical)).get("claims", []))
    cdir = _claims_dir(root)
    if os.path.isdir(cdir):
        for name in sorted(os.listdir(cdir)):
            if name.endswith(".json"):
                doc = json.load(open(os.path.join(cdir, name)))
                claims.extend(doc.get("claims", []))
    return claims


def _handoff_revision(root):
    path = os.path.join(root, HANDOFF)
    assert os.path.isfile(path), \
        f"handoff file missing from tree: {HANDOFF}"
    blob = open(path, "rb").read()
    return (hashlib.sha256(blob).hexdigest()
            + "; standing handoff for the SKAP establishment "
              "surface")


def ensure_claim(root, *, branch, claim_id, task_id, work_key,
                 goal, surfaces, paths, worker,
                 role="IMPLEMENTATION", expires=DEFAULT_EXPIRES,
                 evidence=DEFAULT_EVIDENCE,
                 boundaries=DEFAULT_BOUNDARIES,
                 next_task=DEFAULT_NEXT_TASK):
    """Write (or verify) the branch's claim fragment. Returns
    (status, claim_id) with status 'created' or 'verified'.
    Raises AssertionError, failing the calling tool closed, on
    any collision or inconsistency."""
    frag_path = _fragment_path(root, claim_id)
    frag_rel = "data/session-work-claims.d/" + claim_id + ".json"
    wanted_paths = sorted(set(paths) | {frag_rel, HANDOFF})
    if os.path.exists(frag_path):
        doc = json.load(open(frag_path))
        assert doc.get("registry_fragment_type") == FRAGMENT_TYPE
        rows = [c for c in doc.get("claims", [])
                if c.get("claim_id") == claim_id]
        assert len(rows) == 1, f"{claim_id}: fragment malformed"
        claim = rows[0]
        assert claim["branch"] == branch, \
            f"{claim_id}: fragment branch {claim['branch']} " \
            f"!= {branch}"
        assert claim["state"] in ACTIVE_STATES, \
            f"{claim_id}: state {claim['state']} not active"
        missing = set(wanted_paths) - set(claim["claimed_paths"])
        assert not missing, \
            f"{claim_id}: claimed_paths missing {sorted(missing)}"
        return "verified", claim_id
    for other in _loaded_claims(root):
        if other.get("terminalization_override_of"):
            continue
        if other.get("claim_id") == claim_id:
            raise AssertionError(
                f"claim id {claim_id} already carried by another "
                "fragment or the canonical registry")
        if other.get("state") not in ACTIVE_STATES:
            continue
        assert other.get("branch") != branch, \
            f"branch {branch} already actively claimed by " \
            f"{other.get('claim_id')}"
        shared = set(surfaces) & set(
            other.get("dependency_surface_keys", []))
        assert not shared, \
            f"dependency surfaces {sorted(shared)} already " \
            f"actively claimed by {other.get('claim_id')}"
    claim = {
        "claim_id": claim_id,
        "session_worker_id": worker,
        "task_id": task_id,
        "originating_goal": goal,
        "repository": REPOSITORY,
        "branch": branch,
        "role": role,
        "state": "CLAIMED_FOR_IMPLEMENTATION",
        "normalized_work_key": work_key,
        "dependency_surface_keys": list(surfaces),
        "claimed_paths": wanted_paths,
        "handoff": HANDOFF,
        "handoff_revision": _handoff_revision(root),
        "claim_created_at": datetime.now(
            timezone.utc).isoformat(),
        "claim_expires_when": expires,
        "expected_evidence": list(evidence),
        "collision_boundaries": list(boundaries),
        "next_task_after_release": next_task,
        "credential_authority": "TV/TVC",
        "credential_requirement": "NONE_IN_SITE_SOURCE_OR_CI",
        "github_token_runtime_authority": "NONE",
        "non_tv_tvc_secret_or_token_used": False,
        "authority_effect": False,
        "activation_effect": False,
    }
    doc = {"registry_fragment_type": FRAGMENT_TYPE,
           "repository": REPOSITORY, "claims": [claim]}
    os.makedirs(_claims_dir(root), exist_ok=True)
    with open(frag_path, "w") as f:
        f.write(json.dumps(doc, indent=2) + "\n")
    return "created", claim_id


def ensure_establishment_claim(root, argv):
    """The establishment tools' claim act: parse the --claim-*
    flags and ensure the batch's claim. Both prepare and
    establish call this, so the claim exists from the batch's
    first tool act and is verified by every later one."""
    def flag(name):
        return argv[argv.index(name) + 1] if name in argv else None
    branch = flag("--claim-branch")
    pair = flag("--claim-pair")
    assert branch and pair, \
        "--claim-branch and --claim-pair are required"
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    paths = (flag("--claim-paths").split(",")
             if flag("--claim-paths")
             else standard_paths(["op", "custody"]))
    surfaces = (flag("--claim-surfaces").split(",")
                if flag("--claim-surfaces")
                else ["site:skap-signing-establishment",
                      "site:skap-custody-establishment"])
    return ensure_claim(
        root, branch=branch,
        claim_id=f"MUSE-SKAP-ESTABLISHMENT-{pair}-{day}",
        task_id=f"DOOR-CONVERSION-08-SKAP-ESTABLISHMENT-{pair}",
        work_key="door-conversion-08-skap-establishment-"
                 + pair.lower(),
        goal=("DOOR__CONVERSION__08 — the SKAP signing leg of "
              "DOOR__CONVERSION__06; offload F08 "
              "(OFFLOAD-F08-MACHINE-ECONOMY-ENDPOINT)"),
        surfaces=surfaces, paths=paths,
        worker="MUSE:SKAP-ESTABLISHMENT:" + day)


def release_claim(root, *, claim_id, pull_request, release_commit):
    """Terminalize a merged claim IN ITS OWN fragment: state ->
    RELEASED_COMPLETE with the merge evidence (pull_request,
    release_commit, claim_released_at, archive_eligible), every
    other field preserved. That is the exact delta the
    orchestrator's terminalization-only PR route accepts
    (validate_terminal_claim_delta: protected fields unchanged,
    exactly one claim changed, evidence present). Returns
    (status, path)."""
    path = _fragment_path(root, claim_id)
    assert os.path.isfile(path), \
        f"claim fragment not found: {path}"
    doc = json.load(open(path))
    rows = [c for c in doc.get("claims", [])
            if c.get("claim_id") == claim_id]
    assert len(rows) == 1, f"{claim_id}: fragment malformed"
    claim = rows[0]
    if claim["state"] not in ACTIVE_STATES:
        assert claim.get("pull_request") == int(pull_request), \
            f"{claim_id}: already terminal with other evidence"
        return "verified", path
    claim["state"] = "RELEASED_COMPLETE"
    claim["pull_request"] = int(pull_request)
    claim["release_commit"] = release_commit
    claim["claim_released_at"] = datetime.now(
        timezone.utc).isoformat()
    claim["archive_eligible"] = True
    with open(path, "w") as f:
        f.write(json.dumps(doc, indent=2) + "\n")
    return "terminalized", path


def resolve(root, branch):
    """The orchestrator's branch-claim resolution, locally:
    exactly one active claim must carry the branch."""
    rows = [c for c in _loaded_claims(root)
            if c.get("state") in ACTIVE_STATES
            and c.get("branch") == branch
            and not c.get("terminalization_override_of")]
    return rows


def _arg(argv, flag, required=True):
    if flag in argv:
        return argv[argv.index(flag) + 1]
    assert not required, f"{flag} is required"
    return None


def main(argv):
    root = _arg(argv, "--root")
    cmd = argv[1]
    if cmd == "ensure":
        surfaces = _arg(argv, "--surfaces").split(",")
        paths = _arg(argv, "--paths").split(",")
        status, cid = ensure_claim(
            root, branch=_arg(argv, "--branch"),
            claim_id=_arg(argv, "--claim-id"),
            task_id=_arg(argv, "--task-id"),
            work_key=_arg(argv, "--work-key"),
            goal=_arg(argv, "--goal"), surfaces=surfaces,
            paths=paths,
            worker=_arg(argv, "--worker", required=False)
            or "MUSE:SKAP-ESTABLISHMENT",
            expires=_arg(argv, "--expires", required=False)
            or DEFAULT_EXPIRES,
            next_task=_arg(argv, "--next-task", required=False)
            or DEFAULT_NEXT_TASK)
        print(f"work claim {cid}: {status}")
        return 0
    if cmd == "release":
        status, path = release_claim(
            root, claim_id=_arg(argv, "--claim-id"),
            pull_request=int(_arg(argv, "--pull-request")),
            release_commit=_arg(argv, "--release-commit"))
        print(f"work claim release: {status} ({path})")
        return 0
    if cmd == "resolve":
        rows = resolve(root, _arg(argv, "--branch"))
        print(json.dumps(rows, indent=2))
        return 0 if len(rows) == 1 else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
