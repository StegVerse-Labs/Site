import hashlib, json, os, threading

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

class Chain:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.entries = []
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line: self.entries.append(json.loads(line))
    def append(self, entry):
        with self.lock:
            e = dict(entry)
            e['seq'] = len(self.entries) + 1
            e['prev_hash'] = self.entries[-1]['hash'] if self.entries else 'GENESIS'
            e['hash'] = hashlib.sha256(canon({k: v for k, v in e.items() if k != 'hash'})).hexdigest()
            with open(self.path, 'a') as f: f.write(json.dumps(e, sort_keys=True) + '\n')
            self.entries.append(e)
            return e
    def replay(self):
        prev = 'GENESIS'
        for i, e in enumerate(self.entries, 1):
            if e['seq'] != i or e['prev_hash'] != prev: return {'verdict': 'DIVERGED', 'at': i}
            h = hashlib.sha256(canon({k: v for k, v in e.items() if k != 'hash'})).hexdigest()
            if h != e['hash']: return {'verdict': 'DIVERGED', 'at': i}
            prev = e['hash']
        return {'verdict': 'MATCH', 'entries': len(self.entries),
                'terminal_anchor': self.entries[-1]['hash'] if self.entries else None}
