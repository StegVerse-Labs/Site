import json, os, subprocess, sys, tempfile, time, unittest, urllib.request

BASE = 'http://127.0.0.1:8809'
def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())

class T(unittest.TestCase):
    def test_flow(self):
        s, r = call('POST', '/receipts', {'act_id': 'TEST-ACT-1', 'kind': 'mail_order_settled',
            'summary': 'specimen', 'followups': [
                {'label': 'induction', 'kind': 'date', 'due_date': '2026-11-27'},
                {'label': 'delivery', 'kind': 'transition', 'condition': 'delivered recorded'}]})
        self.assertEqual(s, 201); self.assertEqual(len(r['followups']), 2)
        fid = r['followups'][0]['fid']
        s, r2 = call('POST', '/receipts', {'act_id': 'TEST-ACT-1', 'kind': 'mail_order_settled'})
        self.assertEqual(s, 200); self.assertTrue(r2['idempotent_replay'])
        s, o = call('GET', '/open')
        mine = [f for f in o['open_followups'] if f['act_id'] == 'TEST-ACT-1']
        self.assertEqual(len(mine), 2)
        self.assertEqual([f for f in mine if f['kind'] == 'date'][0]['due_state'], 'UPCOMING')
        s, d = call('POST', f'/followups/{fid}/discharge', {'evidence_ref': 'tracking#123'})
        self.assertEqual(s, 200)
        s, d2 = call('POST', f'/followups/{fid}/discharge', {'evidence_ref': 'again'})
        self.assertEqual(s, 409)
        s, st = call('GET', '/state'); self.assertEqual(st['followups_open'], 1)
        s, rp = call('GET', '/replay'); self.assertEqual(rp['verdict'], 'MATCH')

if __name__ == '__main__': unittest.main()
