#!/usr/bin/env python3
"""Tests for the GEN 04 evaluation + liquidity extension.

unittest-style (no pytest in the VM). The service is imported
against a throwaway LB_STATE; the Document Escrow client is
stubbed (custody is the escrow component's own test surface).
Run: python3 -m unittest test_evaluation_liquidity -v
"""
import hashlib
import importlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

DEADLINE = "2030-01-01T00:00:00Z"
MILESTONES = [
    {"id": "M1", "title": "Validity review of the judgment",
     "required_reviewer_class": "counsel"},
    {"id": "M2", "title": "Engineering question: meter accuracy",
     "required_reviewer_class": "engineer"},
    {"id": "M3", "title": "Drafted filing",
     "required_reviewer_class": "counsel"},
]


def load_service(state_dir):
    os.environ["LB_STATE"] = state_dir
    os.environ["LB_PORT"] = "8899"
    for mod in ("legal_briefs_service", "chain"):
        sys.modules.pop(mod, None)
    svc = importlib.import_module("legal_briefs_service")

    def fake_deposit(brief_ref, role, filename, data, released_to):
        sha = hashlib.sha256(data).hexdigest()
        return {"escrow_ref": "ESCREF-" + sha[:12], "sha256": sha,
                "bytes": len(data)}

    svc.escrow_deposit = fake_deposit
    svc.escrow_release = lambda ref, to: True
    svc.escrow_read = lambda ref, grant: b"stub"
    return svc


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="lb-test-")
        self.svc = load_service(self.dir)

    # -- flow helpers ------------------------------------------------
    def enroll(self, name="Lena One", bar="TX-1001", jur="TX"):
        code, r = self.svc.do_enroll({
            "lawyer": {"name": name, "bar_number": bar,
                       "jurisdiction": jur},
            "pay_account": {"holder_name": name,
                            "account_ref": "acct-" + bar,
                            "kind": "lawyer"}})
        self.assertEqual(code, 201, r)
        return r

    def account(self, funds=None):
        code, r = self.svc.do_account_create(
            {"client_ref": "specimen-client"})
        self.assertEqual(code, 201, r)
        aid, tok = r["account_id"], r["capability_token"]
        if funds:
            code, r2 = self.svc.do_account_deposit({
                "account_id": aid, "rail": "usdc",
                "rail_ref": "dep-1", "amount_cents": funds})
            self.assertEqual(code, 200, r2)
        return aid, tok

    def post(self, aid=None, funded=None, fee=75000):
        body = {
            "client_ref": "specimen-client",
            "matter_class": "filing_review", "jurisdiction": "TX",
            "scope_summary": "Filing review of application "
                             "64/198,910, filed November 14, 2026; "
                             "case 11CV2501600 cross-reference.",
            "fee_cents": fee, "deadline_utc": DEADLINE,
            "required_elements": ["question_presented",
                                  "authorities", "analysis",
                                  "conclusion"],
            "deliverable_spec": "PDF memo, all elements present",
            "acceptance_test": "All required elements present and "
                               "each authority cited to the record",
            "milestones": MILESTONES,
            "rail": "usdc"}
        if aid:
            body["account_id"] = aid
        if funded is not None:
            body["funded_amount_cents"] = funded
        code, r = self.svc.do_post(body)
        self.assertEqual(code, 201, r)
        return r["brief_id"], r

    def open_brief(self, brief_id):
        code, r = self.svc.do_deposit(
            {"brief_id": brief_id, "rail_ref": "dep-ref-1"})
        self.assertEqual(code, 200, r)
        return r

    def claim(self, brief_id, name="Lena One", bar="TX-1001"):
        code, r = self.svc.do_claim({
            "brief_id": brief_id,
            "lawyer": {"name": name, "bar_number": bar,
                       "jurisdiction": "TX"},
            "conflicts_attested": True, "capacity_attested": True,
            "claim_fee": {"amount_cents": 600, "rail": "usdc",
                          "rail_ref": "fee-1", "payer_name": name}})
        self.assertEqual(code, 201, r)
        return r["capability_token"]


class TestEvaluation(Base):
    def test_issued_at_posting_and_reissued_on_transitions(self):
        self.enroll()
        bid, posted = self.post()
        ev1 = posted["evaluation"]
        self.assertEqual(ev1["function_version"], "EVAL-v1")
        self.assertIsNone(ev1["supersedes"])
        self.assertTrue(ev1["dimensions"]["D1_completeness"]
                        ["complete"])
        self.assertTrue(ev1["dimensions"]["D2_scope_hygiene"]
                        ["pass"])
        self.assertGreaterEqual(
            ev1["dimensions"]["D3_anchoring"]["anchor_count"], 2)
        self.assertTrue(ev1["dimensions"]["D4_determinacy"]
                        ["determinate"])
        opened = self.open_brief(bid)
        ev2 = opened["evaluation"]
        self.assertEqual(ev2["supersedes"], ev1["issue_id"])
        self.claim(bid)
        brief = self.svc.load_brief(bid)
        ev3 = brief["evaluation"]
        self.assertEqual(ev3["supersedes"], ev2["issue_id"])
        self.assertEqual(len(brief["evaluations"]), 3)
        self.assertEqual(ev3["dimensions"]["D6_state"]["state"],
                         "CLAIMED")

    def test_calculated_fee_includes_headroom(self):
        bid, posted = self.post()
        bd = posted["evaluation"]["dimensions"]["D5_calculated_fee"]
        calc = bd["calculated_fee"]
        # filing_review base 40000 + 4 elements*2500 + 3
        # milestones*5000 = 65000; headroom 25% = 16250.
        self.assertEqual(calc["subtotal_cents"], 65000)
        self.assertEqual(calc["expense_headroom_cents"], 16250)
        self.assertEqual(calc["total_cents"], 81250)
        self.assertEqual(posted["calculated_fee_cents"], 81250)

    def test_evaluation_never_blocks_posting(self):
        # A thin brief (no anchors, no milestones) still posts;
        # the evaluation merely grades it lower.
        code, r = self.svc.do_post({
            "client_ref": "c", "matter_class": "demand_letter",
            "jurisdiction": "TX", "scope_summary": "A letter.",
            "fee_cents": 5000, "deadline_utc": DEADLINE,
            "required_elements": ["letter"],
            "deliverable_spec": "A letter", "rail": "usdc"})
        self.assertEqual(code, 201, r)
        self.assertLess(r["evaluation"]["score"], 90)


class TestAccounts(Base):
    def test_balance_only_after_completion(self):
        self.enroll()
        aid, tok = self.account(funds=100000)
        view = self.svc.account_view(self.svc.load_account(aid))
        self.assertEqual(view["funds_cents"], 100000)
        self.assertIsNone(view["balance_cents"])
        bid, posted = self.post(aid=aid, funded=81250)
        self.open_brief(bid)
        ltok = self.claim(bid)
        view = self.svc.account_view(self.svc.load_account(aid))
        self.assertIsNone(view["balance_cents"])
        self.assertEqual(view["estimated_balance_cents"],
                         100000 - 81250)
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "completion"})
        self.assertEqual(code, 200, r)
        view = self.svc.account_view(self.svc.load_account(aid))
        self.assertIsNotNone(view["balance_cents"])
        self.assertEqual(view["settled_disbursed_cents"], 81250)
        self.assertEqual(view["funds_cents"], 100000 - 81250)

    def test_escrow_separate_from_funds(self):
        aid, tok = self.account(funds=100000)
        bid, _ = self.post(aid=aid, funded=50000)
        before = self.svc.account_view(
            self.svc.load_account(aid))["funds_cents"]
        self.open_brief(bid)
        esc = self.svc.load_escrow(bid)
        self.assertIsNotNone(esc)
        self.assertEqual(esc["amount_cents"], 50000)
        self.assertEqual(esc["fee_cents"], 175)
        after = self.svc.account_view(self.svc.load_account(aid))
        # Escrow funds never enter (or leave) account funds; the
        # escrow's own compute fee is recorded on the account.
        self.assertEqual(after["funds_cents"], before)
        self.assertEqual(after["escrow_fees_cents"], 175)

    def test_withdrawal_respects_commitment(self):
        self.enroll()
        aid, tok = self.account(funds=100000)
        bid, _ = self.post(aid=aid, funded=81250)
        self.open_brief(bid)
        self.claim(bid)
        # Committed = 81250; only 18750 is withdrawable.
        code, r = self.svc.do_account_withdraw({
            "account_id": aid, "token": tok, "amount_cents": 50000})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"], "funds_uncommitted")
        code, r = self.svc.do_account_withdraw({
            "account_id": aid, "token": tok, "amount_cents": 18750})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["account"]["funds_cents"], 81250)


class TestDispositions(Base):
    def funded_claimed(self):
        self.enroll()
        self.enroll(name="Omar Two", bar="TX-2002")
        aid, tok = self.account(funds=100000)
        bid, _ = self.post(aid=aid, funded=81250)
        self.open_brief(bid)
        ltok = self.claim(bid)
        return bid, ltok

    def test_partial_priced_from_milestone(self):
        bid, ltok = self.funded_claimed()
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "partial",
            "milestone_id": "M1"})
        self.assertEqual(code, 200, r)
        # (81250 - 16250 headroom) / 3 milestones = 21667.
        self.assertEqual(r["disposition_record"]["amount_cents"],
                         21667)
        brief = self.svc.load_brief(bid)
        m1 = [m for m in brief["milestones"] if m["id"] == "M1"][0]
        self.assertEqual(m1["status"], "COMPLETE")

    def test_cap_enforced(self):
        bid, ltok = self.funded_claimed()
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "partial",
            "milestone_id": "M1", "amount_cents": 90000})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"], "cap_not_exceeded")
        brief = self.svc.load_brief(bid)
        self.assertEqual(brief["disbursed_cents"], 0)

    def test_deliberation_requires_second_counsel(self):
        bid, ltok = self.funded_claimed()
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "deliberation",
            "second_counsel": {"bar_number": "TX-9999"}})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"],
                         "second_counsel_enrolled")
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "deliberation",
            "second_counsel": {"bar_number": "TX-2002"}})
        self.assertEqual(code, 200, r)
        # 20% of the 40000 base = 8000.
        self.assertEqual(r["disposition_record"]["amount_cents"],
                         8000)

    def test_full_sequence_and_cap(self):
        bid, ltok = self.funded_claimed()
        for kind, kw in (("partial", {"milestone_id": "M1"}),
                         ("deliberation",
                          {"second_counsel": {"bar_number":
                                               "TX-2002"}})):
            code, r = self.svc.do_disposition(
                dict({"brief_id": bid, "token": ltok, "kind": kind},
                     **kw))
            self.assertEqual(code, 200, r)
        # 21667 + 8000 = 29667 disbursed; a 60000 partial would
        # breach the 81250 funded cap and must be refused.
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "partial",
            "milestone_id": "M2", "amount_cents": 60000})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"], "cap_not_exceeded")
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "completion"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["disposition_record"]["amount_cents"],
                         81250 - 29667)
        brief = self.svc.load_brief(bid)
        self.assertEqual(brief["state"], "WORK_COMPLETED")
        self.assertEqual(brief["disbursed_cents"], 81250)


class TestMilestoneExit(Base):
    def test_exit_only_at_milestone_and_requeue(self):
        self.enroll()
        aid, tok = self.account(funds=100000)
        bid, _ = self.post(aid=aid, funded=81250)
        self.open_brief(bid)
        ltok = self.claim(bid)
        # Exit before any milestone: refused.
        code, r = self.svc.do_exit({
            "brief_id": bid, "token": ltok, "milestone_id": "M1"})
        self.assertEqual(code, 422)
        self.assertEqual(r["failed_predicate"],
                         "milestone_exit_only")
        code, r = self.svc.do_disposition({
            "brief_id": bid, "token": ltok, "kind": "partial",
            "milestone_id": "M1"})
        self.assertEqual(code, 200, r)
        code, r = self.svc.do_exit({
            "brief_id": bid, "token": ltok, "milestone_id": "M1"})
        self.assertEqual(code, 200, r)
        self.assertEqual(r["state"], "OPEN")
        inc = {(m["id"], m["required_reviewer_class"])
               for m in r["incomplete_milestones"]}
        self.assertEqual(inc, {("M2", "engineer"),
                               ("M3", "counsel")})
        brief = self.svc.load_brief(bid)
        self.assertIsNone(brief["claim"])
        self.assertEqual(len(brief["claim_history"]), 1)
        # Re-queued: claimable again.
        self.claim(bid)


class TestBoard(Base):
    def test_board_rows_and_detail_recomputed(self):
        self.enroll()
        aid, tok = self.account(funds=100000)
        bid, _ = self.post(aid=aid, funded=81250)
        self.open_brief(bid)
        rows = self.svc.board_rows()
        row = [x for x in rows if x["brief_id"] == bid][0]
        self.assertEqual(row["funded_cents"], 81250)
        self.assertEqual(row["calculated_fee_cents"], 81250)
        self.assertEqual(row["receipt_chain"], "/board/" + bid)
        det = self.svc.board_detail(bid)
        self.assertEqual(det["chain_verdict"], "MATCH")
        kinds = {e["kind"] for e in det["receipt_chain"]}
        self.assertIn("posting_pair", kinds)
        self.assertIn("deposit_pair", kinds)
        self.assertIsNotNone(det["escrow"])


if __name__ == "__main__":
    unittest.main()
