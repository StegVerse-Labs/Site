#!/usr/bin/env python3
"""Recheck establishment — StegVerse-Labs/Site.

The custody form of the two anchor chains is the projection:
recheck/projection/chain-ac.jsonl and chain-dcac.jsonl in this
repository, byte-identical to the Ecosystem KV custody projection
(CHAIN__AC__PROJECTION__01 / CHAIN__DCAC__PROJECTION__01, Drive ids
and hashes in the establishment log's genesis line).

Any state change of the published pages (recheck/data/*) is a
transition. This tool is the establishment act for that transition:

  check mode (default, what the dispatcher runs on push and on
  pull_request): replay the projection and the published data.
  Establishment holds iff, for each chain, the published chain
  replays MATCH and either equals the projection (AT_HEAD) or
  strictly extends it (EXTENDS: every projection entry stands at
  the same sequence with the same hash in the published chain).
  Anything else is DIVERGED and exits 1 - a published state that
  does not descend from the custody projection is not established.

  --write mode (whoever prepares a republication): after a passing
  check, advance the projection files to the published state and
  append the establishment receipt to
  recheck/projection/ESTABLISHMENT__LOG.jsonl. The same PR then
  carries the published data, the advanced projection, and the
  receipt; the dispatcher's green check-mode run on that PR is the
  workflow act that establishes the new state from the projection.

Derivation is each writer's own: entry hash is SHA-256 over the
canonical JSON of {seq, prev, payload} (keys sorted, separators
(',',':')), per ANCHOR__WRITER__RULE__01 and DCAC__RULE__01.
Stdlib only. No daemon, no workspace state, no network.

Claim carriage (cured 2026-12-26, DOOR__CONVERSION__08
Amendment 08): --write requires --claim-branch and
--claim-head. The batch's registered work claim
(data/session-work-claims.d/, the Site repository's pre-work
claim gate) is created by work_claim.py in the same act,
before the PR opens; a write without it is refused. Check
mode is unchanged.
"""
import hashlib, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'recheck' / 'data'
PROJ = ROOT / 'recheck' / 'projection'
CHAINS = [('Anchor chain', 'chain-ac.jsonl', False),
          ('DCAC', 'chain-dcac.jsonl', True)]
# Whole-chain documents published beside the parts.
DOCUMENTS = {'Anchor chain': 'ac-chain.json', 'DCAC': 'dcac-chain.json'}
# ac-chain.json mirrors the anchor service's export byte for byte, so its
# replay summary is refreshed at the service, not here. Reported, not refused,
# until then; remove the name once the export carries a current summary.
SUMMARY_REFRESH_OWED = {'Anchor chain'}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()


def entry_hash(e):
    return hashlib.sha256(canon({'seq': e['seq'], 'prev': e['prev'],
                                 'payload': e['payload']})).hexdigest()


def replay(entries):
    prev = 'GENESIS'
    for i, e in enumerate(entries, 1):
        if e['seq'] != i or e['prev'] != prev or entry_hash(e) != e['hash']:
            return False
        prev = e['hash']
    return True


def load_projection(fname):
    out = []
    with open(PROJ / fname) as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def load_published():
    manifest = json.loads((DATA / 'manifest.json').read_text())
    by_name = {}
    for chain in manifest['chains']:
        entries = []
        for part in chain['parts']:
            entries.extend(json.loads((DATA / part).read_text()))
        by_name[chain['name']] = entries
    return by_name


def compare(proj, pub):
    if not replay(pub):
        return 'PUBLISHED_REPLAY_FAIL'
    if not replay(proj):
        return 'PROJECTION_REPLAY_FAIL'
    if len(pub) == len(proj) and pub[-1]['hash'] == proj[-1]['hash']:
        return 'AT_HEAD'
    if len(pub) > len(proj) and all(pub[i]['hash'] == proj[i]['hash']
                                    for i in range(len(proj))):
        return 'EXTENDS'
    return 'DIVERGED'


def _flag(flag):
    argv = sys.argv
    return argv[argv.index(flag) + 1] if flag in argv else None


def _ensure_work_claim():
    """The establishment batch's registered work claim, created
    by work_claim.py in the same act as the write. Returns False
    (failing the write closed) if it cannot be ensured."""
    import work_claim
    try:
        status, cid = work_claim.ensure_establishment_claim(
            str(ROOT), sys.argv)
    except AssertionError as exc:
        print("WRITE REFUSED: work claim not ensured:", exc)
        return False
    print(f"[recheck] work claim {cid}: {status}")
    return True


def main():
    write = '--write' in sys.argv
    if write and (not _flag('--claim-branch')
                  or not _flag('--claim-head')):
        print("WRITE REFUSED: --claim-branch and --claim-head "
              "are required — an establishment act may not ship "
              "without its registered work claim (work_claim.py)")
        return 1
    published = load_published()
    states = {}
    ok = True
    for name, fname, _sorted in CHAINS:
        proj = load_projection(fname)
        pub = published[name]
        verdict = compare(proj, pub)
        states[name] = (verdict, proj, pub)
        print(f"{name}: projection {len(proj)} head "
              f"{proj[-1]['hash'] if proj else 'GENESIS'} | published "
              f"{len(pub)} head {pub[-1]['hash'] if pub else 'GENESIS'} "
              f"| {verdict}")
        if verdict not in ('AT_HEAD', 'EXTENDS'):
            ok = False
    if not ok:
        print("ESTABLISHMENT REFUSED: published state does not descend "
              "from the custody projection")
        return 1
    for name, fname in DOCUMENTS.items():
        doc = json.loads((DATA / fname).read_text())
        pub = published[name]
        if doc['entries'] != pub:
            print(f"ESTABLISHMENT REFUSED: {fname} carries "
                  f"{len(doc['entries'])} entries, the published {name} "
                  f"{len(pub)}")
            return 1
        summary = doc.get('replay', {})
        stated = (summary.get('entries'), summary.get('terminal_anchor'))
        if stated != (len(pub), pub[-1]['hash']):
            refused = name not in SUMMARY_REFRESH_OWED
            print(f"{'ESTABLISHMENT REFUSED' if refused else 'WARNING'}: "
                  f"{fname} replay summary states {stated[0]} entries, head "
                  f"{stated[1]}; the published {name} has {len(pub)}, head "
                  f"{pub[-1]['hash']}")
            if refused:
                return 1
    if write:
        log_path = PROJ / 'ESTABLISHMENT__LOG.jsonl'
        seq = sum(1 for _ in open(log_path)) + 1 if log_path.exists() else 1
        receipt = {'seq': seq,
                   'established_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                                   time.gmtime()),
                   'basis': 'published pages state change',
                   'chains': {}}
        for name, fname, sorted_keys in CHAINS:
            verdict, proj, pub = states[name]
            if verdict == 'EXTENDS':
                with open(PROJ / fname, 'w') as f:
                    for e in pub:
                        f.write(json.dumps(e, sort_keys=sorted_keys) + '\n')
            receipt['chains'][name] = {
                'from_entries': len(proj), 'to_entries': len(pub),
                'to_head': pub[-1]['hash'], 'verdict': verdict}
        with open(log_path, 'a') as f:
            f.write(json.dumps(receipt, sort_keys=True) + '\n')
        print(f"ESTABLISHED: projection advanced, receipt seq {seq} "
              f"appended to ESTABLISHMENT__LOG.jsonl")
        return 0 if _ensure_work_claim() else 1
    else:
        print("ESTABLISHMENT HOLDS: published state descends from the "
              "custody projection")
    return 0


if __name__ == '__main__':
    sys.exit(main())
