#!/usr/bin/env python3
"""Digital Currency Anchor Chain (DCAC) writer.

The anchor chain of the StegVerse financial rail. Light purpose
chains (the StegCoin transaction ledger, the payment rail ledgers,
metering chains) weld to it at their segment closes. It holds
commitments and digests only.

The fold is the anchor chain's fold, unchanged: canonical JSON
(sorted keys, compact separators, ASCII-escaped UTF-8), entry hash
SHA-256 over the canonical form of (seq, prev, payload), replay
recomputes every link from genesis and verifies only at MATCH.

Governing rule: DCAC__RULE__01 (RULE__ARTIFACT__DCAC__01.md, dated
2026-12-18), loaded and digest-verified at import; the writer fails
closed on mismatch and names the artifact in every entry and every
refusal from the genesis entry forward.
"""

import hashlib
import json
import os
import threading
import time

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'state')
CHAIN = os.path.join(STATE, 'chain.jsonl')
REFUSALS = os.path.join(STATE, 'refusals.jsonl')
LOCK = threading.RLock()

RULE_ARTIFACT_ID = 'DCAC__RULE__01'
RULE_ARTIFACT_SHA256 = ('b20fba517f16ef9c25b681acae830997d0d6c8e53c33fbfdd'
                        '779ad30e92c521d')
RULE_ARTIFACT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'RULE__ARTIFACT__DCAC__01.md')
if os.path.exists(RULE_ARTIFACT_PATH):
    with open(RULE_ARTIFACT_PATH, 'rb') as _f:
        _digest = hashlib.sha256(_f.read()).hexdigest()
    if _digest != RULE_ARTIFACT_SHA256:
        raise RuntimeError('DCAC rule artifact digest mismatch: writer fails closed')
else:
    raise RuntimeError('DCAC rule artifact absent: writer fails closed')


def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()


def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()


def _read(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _replay(path):
    entries = _read(path)
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            return {'verdict': 'NON_MATCH', 'problem': f"prev mismatch at seq {e.get('seq')}", 'entries': len(entries)}
        if e.get('hash') != _entry_hash(e['seq'], e['prev'], e['payload']):
            return {'verdict': 'NON_MATCH', 'problem': f"hash mismatch at seq {e.get('seq')}", 'entries': len(entries)}
        prev = e['hash']
    return {'verdict': 'MATCH', 'entries': len(entries), 'terminal_anchor': prev}


def replay():
    return _replay(CHAIN)


def replay_refusals():
    return _replay(REFUSALS)


def _append(path, payload):
    entries = _read(path)
    seq = len(entries) + 1
    prev = entries[-1]['hash'] if entries else 'GENESIS'
    entry = {'seq': seq, 'prev': prev, 'payload': payload}
    entry['hash'] = _entry_hash(seq, prev, payload)
    os.makedirs(STATE, exist_ok=True)
    with open(path, 'a') as f:
        f.write(json.dumps(entry, sort_keys=True, separators=(',', ':')) + '\n')
    return entry


def _now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def genesis():
    """Write the genesis entry if the chain is empty. The genesis is a
    crossing record in Diathesis form: the chain's birth disposition,
    naming its purpose, its topology law, and its governing rule."""
    with LOCK:
        if _read(CHAIN):
            return {'ok': False, 'problem': 'chain already born'}
        payload = {
            'act': 'GENESIS',
            'chain': 'DCAC',
            'disposition': 'ALLOW',
            'purpose': ('Anchor chain of the StegVerse financial rail. Light purpose '
                        'chains (the StegCoin transaction ledger, the payment rail '
                        'ledgers, metering chains) weld to this chain at their '
                        'segment closes. Commitments and digests only.'),
            'topology': ('This chain interlaces with light purpose chains only and '
                         'never directly with another anchor chain (DCAC__RULE__01 R4).'),
            'digest': RULE_ARTIFACT_SHA256,
            'label': ('DCAC genesis: the Digital Currency Anchor Chain is born, '
                      'written in Diathesis, governed from its first entry by '
                      'DCAC__RULE__01 (2026-12-18).'),
            'issued_at': _now(),
            'payment': {'ref': None, 'standing': 'NONE'},
            'back_reference': 'GENESIS',
            'governing_rule': RULE_ARTIFACT_ID,
            'governing_rule_note': ('Dated rule artifact DCAC__RULE__01 (2026-12-18) '
                                    'governs this chain from its genesis entry; the '
                                    'writer loads the artifact and verifies its '
                                    'SHA-256 against its pin before naming it.'),
            'reopening_condition': 'NOT_INDETERMINATE',
        }
        entry = _append(CHAIN, payload)
        return {'ok': True, 'receipt': entry}


def issue(digest, label='', payment_ref=None):
    """Anchor a digest: a ledger segment close, a payment leg head, or
    any light-chain terminal a party relies on."""
    with LOCK:
        if not _read(CHAIN):
            return {'ok': False, 'problem': 'chain not born'}
        entries = _read(CHAIN)
        payload = {
            'act': 'ANCHOR',
            'digest': digest,
            'label': label,
            'issued_at': _now(),
            'payment': {'ref': payment_ref, 'standing': 'NONE' if payment_ref is None else 'CITED'},
            'back_reference': entries[-1]['hash'],
            'governing_rule': RULE_ARTIFACT_ID,
            'governing_rule_note': 'Governed by DCAC__RULE__01 (2026-12-18).',
            'reopening_condition': 'NOT_INDETERMINATE',
        }
        entry = _append(CHAIN, payload)
        return {'ok': True, 'receipt': entry}


def refuse(failure_code, failed_predicate, presented_digest, label=''):
    """Receipt a refused act on the refusals chain. The presented value
    is carried only as its SHA-256 commitment, never as the value."""
    with LOCK:
        entries = _read(REFUSALS)
        payload = {
            'act': 'REFUSAL',
            'failure_code': failure_code,
            'failed_predicate': failed_predicate,
            'presented_commitment': presented_digest,
            'label': label,
            'issued_at': _now(),
            'back_reference': entries[-1]['hash'] if entries else 'GENESIS',
            'governing_rule': RULE_ARTIFACT_ID,
            'governing_rule_note': 'Governed by DCAC__RULE__01 (2026-12-18).',
            'reopening_condition': 'Cure the named failed predicate and present again.',
        }
        entry = _append(REFUSALS, payload)
        return {'ok': True, 'receipt': entry}


def lookup(digest):
    return [e for e in _read(CHAIN) if e['payload'].get('digest') == digest]


if __name__ == '__main__':
    print(json.dumps({'replay': replay(), 'refusals': replay_refusals()}, indent=2))
