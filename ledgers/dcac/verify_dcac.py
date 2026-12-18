#!/usr/bin/env python3
"""Independent DCAC witness verifier. Recomputes both folds from the
exported records alone; trusts nothing in the manifest."""
import hashlib, json, sys

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()

def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()

def replay(path):
    entries = []
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
    except FileNotFoundError:
        return {'verdict': 'NON_MATCH', 'problem': 'missing file', 'entries': 0}
    prev, problems = 'GENESIS', []
    for e in entries:
        if e.get('prev') != prev:
            problems.append(f"prev mismatch at seq {e.get('seq')}")
        if e.get('hash') != entry_hash(e['seq'], e['prev'], e['payload']):
            problems.append(f"hash mismatch at seq {e.get('seq')}")
        if e['payload'].get('governing_rule') != 'DCAC__RULE__01':
            problems.append(f"governing_rule not named at seq {e.get('seq')}")
        prev = e['hash']
    return {'verdict': 'MATCH' if not problems else 'NON_MATCH',
            'entries': len(entries), 'head': prev, 'problems': problems}

def main():
    chain = replay(sys.argv[1])
    refusals = replay(sys.argv[2])
    verdict = 'MATCH' if chain['verdict'] == refusals['verdict'] == 'MATCH' else 'NON_MATCH'
    print(json.dumps({'verdict': verdict, 'chain_entries': chain['entries'],
                      'chain_head': chain['head'], 'refusals_entries': refusals['entries'],
                      'refusals_head': refusals['head'],
                      'problems': chain['problems'] + refusals['problems']}, indent=2))
    sys.exit(0 if verdict == 'MATCH' else 1)

if __name__ == '__main__':
    main()
