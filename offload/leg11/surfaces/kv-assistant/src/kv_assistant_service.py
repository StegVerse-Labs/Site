#!/usr/bin/env python3
"""KV Assistant GEN 01 - member receipts + follow-up register.

Every act a member performs through ecosystem services writes its
receipt here (append-only, hash-chained, paired assistant/member),
and every open follow-up the act creates stands as state readable
at query time. No polling runtime: due-ness is computed when read,
from the delta between the follow-up's terms and now.
"""
import json, os, re, secrets, socket, sys, threading, time
from datetime import datetime, date
from http.server import BaseHTTPRequestHandler, HTTPServer
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chain import Chain

STATE = os.environ.get('KVA_STATE', os.path.expanduser('~/workspace/kv-assistant/state'))
os.makedirs(STATE, exist_ok=True)
chain = Chain(os.path.join(STATE, 'kv_assistant_chain.jsonl'))
TZ = ZoneInfo('America/Chicago')

def now_iso(): return datetime.now(TZ).isoformat(timespec='seconds')
def today(): return datetime.now(TZ).date()

def fold():
    receipts, followups = {}, {}
    for e in chain.entries:
        if e.get('side') != 'assistant': continue
        if e['kind'] == 'receipt':
            receipts[e['act_id']] = e
            for fu in e.get('followups', []):
                followups[fu['fid']] = {**fu, 'act_id': e['act_id'], 'status': 'OPEN'}
        elif e['kind'] == 'followup_discharge' and e['fid'] in followups:
            followups[e['fid']]['status'] = 'DISCHARGED'
            followups[e['fid']]['discharged_ref'] = e.get('evidence_ref')
            followups[e['fid']]['discharged_at'] = e['ts']
    return receipts, followups

def due_view(fu):
    v = dict(fu)
    if fu['kind'] == 'date' and fu.get('due_date'):
        d = date.fromisoformat(fu['due_date'])
        v['days_until'] = (d - today()).days
        v['due_state'] = 'OVERDUE' if v['days_until'] < 0 else ('DUE_TODAY' if v['days_until'] == 0 else 'UPCOMING')
    else:
        v['due_state'] = 'ON_TRANSITION' if fu['kind'] == 'transition' else 'AWAITING_ACT'
    return v

def append_pair(kind, payload):
    base = {'kind': kind, 'ts': now_iso(), **payload}
    a = chain.append({**base, 'side': 'assistant'})
    m = chain.append({**base, 'side': 'member'})
    return a, m

LAST_ACT = [time.time()]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def handle_one_request(self):
        LAST_ACT[0] = time.time()
        super().handle_one_request()
    def _send(self, code, obj):
        body = json.dumps(obj, indent=1).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}')
    def do_GET(self):
        receipts, followups = fold()
        if self.path == '/health':
            return self._send(200, {'status': 'ok', 'service': 'kv-assistant', 'entries': len(chain.entries)})
        if self.path == '/replay':
            return self._send(200, chain.replay())
        if self.path == '/open':
            open_fu = [due_view(f) for f in followups.values() if f['status'] == 'OPEN']
            open_fu.sort(key=lambda f: (f.get('due_date') or '9999', f['fid']))
            return self._send(200, {'open_followups': open_fu, 'count': len(open_fu), 'as_of': now_iso()})
        if self.path == '/state':
            open_fu = [due_view(f) for f in followups.values() if f['status'] == 'OPEN']
            return self._send(200, {
                'receipts': len(receipts), 'followups_open': len(open_fu),
                'followups_discharged': sum(1 for f in followups.values() if f['status'] == 'DISCHARGED'),
                'due_now': [f for f in open_fu if f['due_state'] in ('OVERDUE', 'DUE_TODAY')],
                'next_dated': min((f for f in open_fu if f['kind'] == 'date' and f.get('due_date')),
                                  key=lambda f: f['due_date'], default=None),
                'chain': chain.replay(), 'as_of': now_iso()})
        m = re.match(r'^/receipts/(.+)$', self.path)
        if m:
            r = receipts.get(m.group(1))
            if not r: return self._send(404, {'error': 'no such receipt'})
            fus = [due_view(f) for f in followups.values() if f['act_id'] == m.group(1)]
            return self._send(200, {'receipt': r, 'followups': fus})
        return self._send(404, {'error': 'not found'})
    def do_POST(self):
        receipts, followups = fold()
        if self.path == '/receipts':
            b = self._body()
            act = b.get('act_id')
            if not act: return self._send(400, {'error': 'act_id required'})
            if act in receipts:
                return self._send(200, {'act_id': act, 'idempotent_replay': True, 'receipt': receipts[act]})
            fus = []
            for fu in b.get('followups', []):
                fid = 'FU-%06d-%s' % (len(followups) + len(fus) + 1, secrets.token_hex(4).upper())
                fus.append({'fid': fid, 'label': fu['label'], 'kind': fu['kind'],
                            'due_date': fu.get('due_date'), 'condition': fu.get('condition')})
            payload = {'act_id': act, 'act_kind': b.get('kind'), 'summary': b.get('summary'),
                       'parties': b.get('parties'), 'amount': b.get('amount'),
                       'refs': b.get('refs', {}), 'followups': fus}
            a, m = append_pair('receipt', payload)
            return self._send(201, {'act_id': act, 'idempotent_replay': False,
                                    'pair': {'assistant': a['hash'], 'member': m['hash']},
                                    'followups': fus})
        m = re.match(r'^/followups/(FU-[A-Z0-9-]+)/discharge$', self.path)
        if m:
            fid = m.group(1); b = self._body()
            fu = followups.get(fid)
            if not fu or fu['status'] != 'OPEN':
                append_pair('followup_discharge_refused', {'fid': fid, 'reason': 'not_open'})
                return self._send(409, {'error': 'follow-up not open', 'fid': fid})
            a, mm = append_pair('followup_discharge',
                                {'fid': fid, 'act_id': fu['act_id'], 'evidence_ref': b.get('evidence_ref')})
            return self._send(200, {'fid': fid, 'status': 'DISCHARGED',
                                    'pair': {'assistant': a['hash'], 'member': mm['hash']}})
        return self._send(404, {'error': 'not found'})

def main():
    fds = os.environ.get('LISTEN_FDS')
    if fds and int(fds) > 0:
        s = socket.fromfd(3, socket.AF_INET, socket.SOCK_STREAM)
        srv = HTTPServer(('127.0.0.1', 8809), H, bind_and_activate=False)
        srv.socket = s; srv.server_address = s.getsockname()
    else:
        srv = HTTPServer(('127.0.0.1', 8809), H)
    if fds:
        idle = float(os.environ.get('KVA_IDLE_EXIT_SECONDS', '120'))
        def watchdog():
            while True:
                time.sleep(5)
                if time.time() - LAST_ACT[0] > idle: os._exit(0)
        threading.Thread(target=watchdog, daemon=True).start()
    srv.serve_forever()

if __name__ == '__main__': main()
