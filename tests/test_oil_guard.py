"""BACKLOG #35 oil guard: the flag uses only oil closes from BEFORE the entry day, and skips bad windows."""
from datetime import date

import pandas as pd

from lab import oil_guard as og


def _oil(closes, start="2024-01-01"):
    days = pd.bdate_range(start, periods=len(closes)).date
    return pd.DataFrame({"day": days, "close": closes})


def test_flag_needs_more_than_x_percent_over_n_closes():
    oil = _oil([100, 100, 100, 111, 105])
    f = og.oil_flags(oil, 3, 10)
    assert list(f.values) == [False, False, False, True, False]


def test_flag_on_days_uses_the_previous_oil_close_only():
    oil = _oil([100, 100, 100, 111, 105])           # Mon Jan 1 .. Fri Jan 5 2024; the spike closes Thu Jan 4
    f = og.oil_flags(oil, 3, 10)
    days = [date(2024, 1, 4), date(2024, 1, 5), date(2024, 1, 8)]
    # Thu: the spike is that day's close, not known yet -> no flag; Fri: known -> flag; Mon: Fri's close is not a spike
    assert list(og.flag_on_days(f, days)) == [False, True, False]


def test_negative_prices_give_no_flag():
    oil = _oil([20, 10, -30, 15, 25])
    f = og.oil_flags(oil, 2, 5)
    assert not f.values[2:].any()


def test_days_before_oil_data_are_not_flagged():
    oil = _oil([100, 120], start="2024-03-01")
    f = og.oil_flags(oil, 1, 5)
    assert list(og.flag_on_days(f, [date(2024, 2, 1), date(2024, 3, 5)])) == [False, True]
