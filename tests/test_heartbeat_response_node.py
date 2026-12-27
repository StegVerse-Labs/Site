import io
import unittest
from unittest import mock
from urllib.error import HTTPError, URLError
from scripts import process_heartbeat_response_node as node
from scripts.process_heartbeat_response_node import authority_is_false, make_receipts, select_message

class HeartbeatResponseNodeTests(unittest.TestCase):
    def setUp(self):
        self.authority={"execution":False,"activation":False,"publication":False,"custody":False,"release":False}
        self.message={"message_id":"msg-00000001","exchange_id":"ex-00000001","source_org":"StegVerse-Labs","destination_org":"StegVerse-Labs","stage":"SENT","detail_class":"AWARENESS","retention_class":"PROJECT","authority":self.authority}
        self.config={"organization":"StegVerse-Labs","supported_detail_classes":["MEMORY","ACTION","AWARENESS","AUTHORITY","EVIDENCE","BLOCKER","CAPABILITY","CONTEXT"],"response_detail_class":"CAPABILITY"}
    def test_select(self): self.assertEqual(select_message({"messages":[self.message]},"StegVerse-Labs")["message_id"],"msg-00000001")
    def test_authority_escalation_rejected(self):
        m=dict(self.message); m["authority"]=dict(self.authority,execution=True)
        with self.assertRaises(ValueError): select_message({"messages":[m]},"StegVerse-Labs")
    def test_received_and_responded(self):
        r,s=make_receipts(self.message,self.config,"2026-08-07T15:00:00Z")
        self.assertEqual((r["stage"],s["stage"]),("RECEIVED","RESPONDED")); self.assertTrue(authority_is_false(r["authority"])); self.assertFalse(s["classification"]["action_admitted"])
    def test_missing_fails_closed(self):
        with self.assertRaises(ValueError): select_message({"messages":[]},"StegVerse-Labs")
    def fetch(self,error,url=None):
        with mock.patch.object(node,"urlopen",side_effect=error): return node.fetch_outbox(url or node.load_json(node.CONFIG)["outbox_url"])
    def test_passing_network_error_reads_the_checked_out_outbox(self):
        for error in (HTTPError("u",503,"x",{},io.BytesIO()),URLError("reset"),TimeoutError()):
            with self.subTest(str(error)): self.assertEqual(select_message(self.fetch(error),"StegVerse-Labs")["stage"],"SENT")
    def test_other_errors_still_fail(self):
        with self.assertRaises(HTTPError): self.fetch(HTTPError("u",404,"x",{},io.BytesIO()))
        for url in ("https://raw.githubusercontent.com/StegVerse-Labs/Other/main/README.md",node.OWN_MAIN+"missing.json",node.OWN_MAIN+"../outside.json"):
            with self.subTest(url), self.assertRaises(URLError): self.fetch(URLError("reset"),url)
if __name__=="__main__": unittest.main()
