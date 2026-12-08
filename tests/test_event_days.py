"""Offline checks for the big-event-days test (lab/event_days.py, BACKLOG #11)."""
from datetime import date

import pandas as pd

from lab.event_days import VERSIONS, holidays, load_events, tagger


def _days():
    # Mon Nov 23 - Fri Dec 4, 2026 trading days; Thanksgiving Thu Nov 26 closed
    return [d for d in pd.bdate_range("2026-11-23", "2026-12-04").date if d != date(2026, 11, 26)]


def test_windows_and_holidays():
    days = _days()
    ev = {"fomc": {date(2026, 12, 2)}, "cpi": set(), "jobs": {date(2026, 12, 4)}}
    ev["any"] = ev["fomc"] | ev["cpi"] | ev["jobs"]
    tags = tagger(days, ev)
    assert holidays(days) == {date(2026, 11, 26)}
    t = tags(date(2026, 12, 1))                    # FOMC is the next trading day
    assert t["fomc eve"] and not t["fomc day"] and t["fomc eve+day"] and t["fomc next2"]
    t = tags(date(2026, 12, 2))                    # FOMC day itself
    assert t["fomc day"] and not t["fomc eve"]
    t = tags(date(2026, 12, 2))                    # jobs report two trading days later
    assert t["jobs next2"] and not t["jobs eve"]
    t = tags(date(2026, 11, 25))                   # day before Thanksgiving, in a holiday week
    assert t["hol eve"] and t["hol week"]
    assert not tags(date(2026, 11, 30))["hol week"]
    assert set(t) == set(VERSIONS)


def test_event_file_loads():
    ev = load_events()
    assert date(2026, 10, 28) in ev["fomc"]         # last FOMC decision before December 2026
    assert date(2026, 11, 10) in ev["cpi"]
    assert date(2026, 12, 4) in ev["jobs"]
    assert ev["any"] >= ev["fomc"] | ev["cpi"] | ev["jobs"]
