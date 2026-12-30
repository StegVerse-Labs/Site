#!/usr/bin/env python3
"""The universal action-window envelope for Mailed submissions.

Every order response carries the same message, computed from a
USPS business calendar and a declared induction cutoff: when the
submission arrived, whether it made today's induction window,
when the carrier next acts if it did not, and -- when the window
is missed or the carrier is closed -- the courier lane stated as
declared option data.

Calendar rules (computed for any year, never a table of dates):
USPS operating days are Monday-Saturday excluding the 11 US
federal holidays. Fixed-date holidays carry the federal
observance shift (a holiday falling on Saturday is observed the
preceding Friday; on Sunday, the following Monday), and the
OBSERVED date is the closure. Thanksgiving is the fourth
Thursday of November. All times are America/Chicago.

OPERATOR PARAMETERS (declared by the operator, not discovered
facts -- the operator sets them and this module obeys them):
  INDUCTION_CUTOFF_LOCAL   the daily induction cutoff, local
                           time, on operating days. Default
                           "17:00"; override with the
                           SVMAIL_INDUCTION_CUTOFF_LOCAL env var.
  WINDOW_OPENS_LOCAL       when an operating day's induction
                           window opens: the start of the day.
  OPERATOR_CLOSED_DATES    extra weekday closures the operator
                           declares (e.g. a national day of
                           mourning); these report carrier
                           status "closed_weekday". Env var
                           SVMAIL_OPERATOR_CLOSED_DATES,
                           comma-separated ISO dates.

The clock is injectable: now_local() is the module-level
now-provider, and tests stub it. compute_action_window() takes
an explicit moment and is pure.

The courier alternative is DECLARED OPTION DATA. No courier
integration exists; the block states the lane's terms so the
customer sees the option and its standing honestly, per route,
never assumed.
"""

import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("America/Chicago")
CARRIER = "USPS"

# -- operator parameters (declared, not discovered) -----------
INDUCTION_CUTOFF_LOCAL = os.environ.get(
    "SVMAIL_INDUCTION_CUTOFF_LOCAL", "17:00")
WINDOW_OPENS_LOCAL = "00:00"
OPERATOR_CLOSED_DATES = frozenset(
    d.strip() for d in os.environ.get(
        "SVMAIL_OPERATOR_CLOSED_DATES", "").split(",") if d.strip())

# -- the courier lane, as declared option data -----------------
COURIER_ALTERNATIVE = {
    "lane": "courier",
    "availability": "any time, any day, per courier schedule",
    "pricing": "per courier pricing schedule",
    "selection": "price, reliability, availability",
    "signature": "signature on delivery, retained by the courier",
    "legal_standing": "per-route determination: where a statute "
                      "names certified mail as the service "
                      "method, certified mail remains the safe "
                      "harbor; courier standing is stated per "
                      "route, never assumed",
}


def now_local():
    """The service clock (America/Chicago). Tests stub this
    provider to place submissions at chosen moments."""
    return datetime.now(LOCAL_TZ)


# -- the federal holiday calendar, by rule ----------------------
_FIXED_HOLIDAYS = (
    (1, 1, "New Year's Day"),
    (6, 19, "Juneteenth"),
    (7, 4, "Independence Day"),
    (11, 11, "Veterans Day"),
    (12, 25, "Christmas Day"),
)


def _nth_weekday(year, month, weekday, n):
    """The n-th weekday (Mon=0) of a month."""
    first = date(year, month, 1)
    return first + timedelta(
        days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year, month, weekday):
    """The last weekday (Mon=0) of a month."""
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed(d):
    """Federal observance shift for a fixed-date holiday:
    Saturday -> preceding Friday; Sunday -> following Monday."""
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(year):
    """{observed_date: name} for the 11 US federal holidays of
    `year`. An observed date may fall in the adjacent year
    (Jan 1 on a Saturday is observed Dec 31 of the year
    before); holiday_name() checks the years around a date."""
    out = {}
    for month, day, name in _FIXED_HOLIDAYS:
        out[_observed(date(year, month, day))] = name
    out[_nth_weekday(year, 1, 0, 3)] = "Martin Luther King Jr. Day"
    out[_nth_weekday(year, 2, 0, 3)] = "Presidents' Day"
    out[_last_weekday(year, 5, 0)] = "Memorial Day"
    out[_nth_weekday(year, 9, 0, 1)] = "Labor Day"
    out[_nth_weekday(year, 10, 0, 2)] = "Columbus Day"
    out[_nth_weekday(year, 11, 3, 4)] = "Thanksgiving Day"
    return out


def holiday_name(d):
    """The federal holiday whose observed closure is date `d`,
    or None."""
    for year in (d.year - 1, d.year, d.year + 1):
        name = federal_holidays(year).get(d)
        if name:
            return name
    return None


def carrier_status(d):
    """USPS status on a local date: operating, closed_sunday,
    closed_holiday:<Name>, or closed_weekday (an operator-
    declared weekday closure that is not a federal holiday)."""
    if d.weekday() == 6:
        return "closed_sunday"
    name = holiday_name(d)
    if name:
        return "closed_holiday:" + name
    if d.isoformat() in OPERATOR_CLOSED_DATES:
        return "closed_weekday"
    return "operating"


def is_operating_day(d):
    return carrier_status(d) == "operating"


def next_operating_day(d):
    """The first USPS operating day strictly after date `d`."""
    nxt = d + timedelta(days=1)
    for _ in range(370):
        if is_operating_day(nxt):
            return nxt
        nxt += timedelta(days=1)
    raise AssertionError("no operating day within a year")


# -- the envelope ------------------------------------------------
def _cutoff_time():
    hh, mm = INDUCTION_CUTOFF_LOCAL.split(":")
    return time(int(hh), int(mm))


def _fmt_day(d):
    return "%s %s %d" % (d.strftime("%a"), d.strftime("%b"), d.day)


def compute_action_window(moment):
    """The action-window block for a submission at `moment`
    (an aware datetime; naive is read as America/Chicago)."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=LOCAL_TZ)
    moment = moment.astimezone(LOCAL_TZ)
    d = moment.date()
    status = carrier_status(d)
    made = status == "operating" and \
        moment.time() < _cutoff_time()
    if made:
        window_date = d
        expected = "Induction today, " + _fmt_day(d)
    else:
        window_date = next_operating_day(d)
        expected = ("Induction on the next USPS operating day, "
                    + _fmt_day(window_date))
    block = {
        "submitted_at": moment.isoformat(),
        "cutoff_local": INDUCTION_CUTOFF_LOCAL,
        "made_cutoff": made,
        "carrier": CARRIER,
        "carrier_status": status,
        "expected_action": expected,
        "next_open_window": {
            "date": window_date.isoformat(),
            "opens_local": WINDOW_OPENS_LOCAL,
            "closes_local": INDUCTION_CUTOFF_LOCAL,
        },
    }
    if not made:
        # The window was missed or the carrier is closed: the
        # courier lane rides the same envelope, as declared
        # option data (no courier integration exists).
        block["alternatives"] = [dict(COURIER_ALTERNATIVE)]
    return block


def current_action_window():
    """The action-window block for a submission right now."""
    return compute_action_window(now_local())
