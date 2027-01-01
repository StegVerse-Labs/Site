#!/usr/bin/env python3
"""Tests for the universal action-window envelope.

unittest-style (no pytest in the VM). Three layers:
  - the USPS business calendar, computed by rule (federal
    holidays, observance shifts, operating days);
  - the envelope itself, at explicit moments (the pure
    compute_action_window -- deterministic, no clock);
  - the order path in-process, with the module-level
    now-provider stubbed (the GEN 04 test pattern): the
    block must ride the response, the stored order record,
    and the order view identically, ALLOW and NON-ALLOW
    alike.

Run: python3 -m unittest test_action_window -v
"""
import base64
import importlib
import os
import sys
import tempfile
import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import action_window as aw

CT = ZoneInfo("America/Chicago")

SENDER = {"name": "Rigel Randolph", "line1": "124 Chattanooga Ct",
          "line2": "", "city": "Belton", "state": "TX",
          "zip": "76513"}
RECIP = {"name": "A. Recipient", "line1": "1 University Way",
         "line2": "", "city": "Lubbock", "state": "TX",
         "zip": "79409"}


def at(year, month, day, hh=10, mm=0):
    return datetime(year, month, day, hh, mm, tzinfo=CT)


def pdf1():
    return (b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Page /Parent 9 0 R >>\nendobj\n"
            b"trailer\n%%EOF\n")


DOC1 = base64.b64encode(pdf1()).decode()


class TestCalendar(unittest.TestCase):
    def test_eleven_holidays_by_rule(self):
        names = set(aw.federal_holidays(2026).values())
        self.assertEqual(len(names), 11)

    def test_thanksgiving_2026_is_nov_26(self):
        # Fourth Thursday of November 2026.
        self.assertEqual(date(2026, 11, 26).weekday(), 3)
        self.assertEqual(aw.holiday_name(date(2026, 11, 26)),
                         "Thanksgiving Day")
        self.assertFalse(aw.is_operating_day(date(2026, 11, 26)))

    def test_floating_holidays_2026(self):
        cases = {
            date(2026, 1, 19): "Martin Luther King Jr. Day",
            date(2026, 2, 16): "Presidents' Day",
            date(2026, 5, 25): "Memorial Day",
            date(2026, 9, 7): "Labor Day",
            date(2026, 10, 12): "Columbus Day",
        }
        for d, name in cases.items():
            self.assertEqual(aw.holiday_name(d), name, d)

    def test_fixed_holidays_2026(self):
        cases = {
            date(2026, 1, 1): "New Year's Day",
            date(2026, 6, 19): "Juneteenth",
            date(2026, 11, 11): "Veterans Day",
            date(2026, 12, 25): "Christmas Day",
        }
        for d, name in cases.items():
            self.assertEqual(aw.holiday_name(d), name, d)

    def test_observance_shift_saturday_to_friday(self):
        # July 4, 2026 is a Saturday: the federal observance
        # (and the closure) is Friday, July 3.
        self.assertEqual(date(2026, 7, 4).weekday(), 5)
        self.assertEqual(aw.holiday_name(date(2026, 7, 3)),
                         "Independence Day")
        self.assertFalse(aw.is_operating_day(date(2026, 7, 3)))
        self.assertIsNone(aw.holiday_name(date(2026, 7, 4)))

    def test_observance_shift_across_year_boundary(self):
        # Jan 1, 2022 was a Saturday: observed Fri Dec 31, 2021.
        self.assertEqual(aw.holiday_name(date(2021, 12, 31)),
                         "New Year's Day")

    def test_saturday_not_a_holiday_is_operating(self):
        d = date(2026, 11, 28)  # the Saturday after Thanksgiving
        self.assertEqual(d.weekday(), 5)
        self.assertIsNone(aw.holiday_name(d))
        self.assertTrue(aw.is_operating_day(d))
        self.assertEqual(aw.carrier_status(d), "operating")

    def test_sunday_is_closed_sunday(self):
        d = date(2026, 11, 29)
        self.assertEqual(d.weekday(), 6)
        self.assertEqual(aw.carrier_status(d), "closed_sunday")
        self.assertFalse(aw.is_operating_day(d))


class TestEnvelope(unittest.TestCase):
    def test_before_cutoff_operating_day(self):
        block = aw.compute_action_window(at(2026, 11, 25, 10, 0))
        self.assertEqual(block["submitted_at"],
                         "2026-11-25T10:00:00-06:00")
        self.assertEqual(block["cutoff_local"], "17:00")
        self.assertTrue(block["made_cutoff"])
        self.assertEqual(block["carrier"], "USPS")
        self.assertEqual(block["carrier_status"], "operating")
        self.assertEqual(block["expected_action"],
                         "Induction today, Wed Nov 25")
        self.assertEqual(block["next_open_window"], {
            "date": "2026-11-25", "opens_local": "00:00",
            "closes_local": "17:00"})
        self.assertNotIn("alternatives", block)

    def test_after_cutoff_wednesday_before_thanksgiving(self):
        # Wed Nov 25, 17:30 CT: past the cutoff, and Thursday
        # is Thanksgiving -- the next window is Friday Nov 27.
        block = aw.compute_action_window(at(2026, 11, 25, 17, 30))
        self.assertFalse(block["made_cutoff"])
        self.assertEqual(block["carrier_status"], "operating")
        self.assertEqual(
            block["expected_action"],
            "Induction on the next USPS operating day, Fri Nov 27")
        self.assertEqual(block["next_open_window"]["date"],
                         "2026-11-27")
        alts = block["alternatives"]
        self.assertEqual(len(alts), 1)
        self.assertEqual(alts[0]["lane"], "courier")
        self.assertIn("certified mail remains the safe harbor",
                      alts[0]["legal_standing"])

    def test_at_cutoff_exactly_is_missed(self):
        block = aw.compute_action_window(at(2026, 11, 25, 17, 0))
        self.assertFalse(block["made_cutoff"])

    def test_on_thanksgiving(self):
        block = aw.compute_action_window(at(2026, 11, 26, 10, 0))
        self.assertEqual(block["carrier_status"],
                         "closed_holiday:Thanksgiving Day")
        self.assertFalse(block["made_cutoff"])
        self.assertEqual(block["next_open_window"]["date"],
                         "2026-11-27")
        self.assertIn("alternatives", block)

    def test_on_sunday_next_window_monday(self):
        block = aw.compute_action_window(at(2026, 11, 29, 10, 0))
        self.assertEqual(block["carrier_status"], "closed_sunday")
        self.assertFalse(block["made_cutoff"])
        self.assertEqual(block["next_open_window"]["date"],
                         "2026-11-30")
        self.assertEqual(
            block["expected_action"],
            "Induction on the next USPS operating day, Mon Nov 30")

    def test_saturday_before_cutoff(self):
        block = aw.compute_action_window(at(2026, 11, 28, 9, 0))
        self.assertTrue(block["made_cutoff"])
        self.assertEqual(block["expected_action"],
                         "Induction today, Sat Nov 28")


class TestOrderEnvelope(unittest.TestCase):
    """In-process order path with the now-provider stubbed."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="mail-aw-test-")
        os.environ["SVMAIL_STATE"] = self.dir
        os.environ["SVMAIL_PORT"] = "8899"
        # Dead ledger port: accounting stays best-effort and
        # records its failure on the order; the order is
        # never altered by it.
        os.environ["SVMAIL_LEDGER_URL"] = "http://127.0.0.1:9"
        for mod in ("mail_service", "ledger_accounting", "chain",
                    "action_window"):
            sys.modules.pop(mod, None)
        self.svc = importlib.import_module("mail_service")
        self.aw = sys.modules["action_window"]
        self._orig_now = self.aw.now_local

    def tearDown(self):
        self.aw.now_local = self._orig_now

    def stub_now(self, moment):
        self.aw.now_local = lambda: moment

    def place(self):
        code, q = self.svc.do_quote({
            "document_b64": DOC1, "document_name": "notice.pdf",
            "mail_class": "letter", "rail": "card"})
        self.assertEqual(code, 200, q)
        return self.svc.do_order({
            "document_b64": DOC1, "document_name": "notice.pdf",
            "sender": SENDER, "recipient": RECIP,
            "mail_class": "letter", "rail": "card",
            "quote_id": q["quote_id"], "aup_accepted": True})

    def test_after_cutoff_block_rides_response_record_view(self):
        self.stub_now(at(2026, 11, 25, 17, 30))
        code, r = self.place()
        self.assertEqual(code, 201, r)
        block = r["action_window"]
        self.assertFalse(block["made_cutoff"])
        self.assertEqual(block["submitted_at"],
                         "2026-11-25T17:30:00-06:00")
        self.assertEqual(block["next_open_window"]["date"],
                         "2026-11-27")
        self.assertEqual(block["alternatives"][0]["lane"],
                         "courier")
        stored = self.svc.load_order(r["crossing_id"])
        self.assertEqual(stored["action_window"], block)
        view = self.svc.crossing_state(r["crossing_id"])
        self.assertEqual(view["action_window"], block)

    def test_before_cutoff_block_has_no_alternatives(self):
        self.stub_now(at(2026, 11, 25, 10, 0))
        code, r = self.place()
        self.assertEqual(code, 201, r)
        self.assertTrue(r["action_window"]["made_cutoff"])
        self.assertNotIn("alternatives", r["action_window"])

    def test_nonallow_response_carries_the_block_too(self):
        self.stub_now(at(2026, 11, 26, 10, 0))  # Thanksgiving
        code, r = self.svc.do_order({
            "document_b64": DOC1, "document_name": "notice.pdf",
            "sender": SENDER, "recipient": RECIP,
            "mail_class": "letter", "rail": "card",
            "quote_id": "", "aup_accepted": True})
        self.assertEqual(code, 422, r)
        self.assertEqual(r["disposition"], "NON-ALLOW")
        self.assertEqual(r["action_window"]["carrier_status"],
                         "closed_holiday:Thanksgiving Day")


if __name__ == "__main__":
    unittest.main()
