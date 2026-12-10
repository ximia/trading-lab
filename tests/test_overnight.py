"""Offline checks for the #8 overnight-hold study (lab/overnight.py): the night return math and the filters."""
import pandas as pd
import pytest

from lab.overnight import nights, pick


def frame():
    days = pd.bdate_range("2026-11-02", periods=4).date
    return pd.DataFrame({
        "day": days,
        "open": [100.0, 99.0, 101.0, 102.0],
        "high": [101.0, 100.0, 102.0, 103.0],
        "low": [98.0, 97.0, 100.0, 101.0],
        "close": [100.0, 98.0, 101.5, 102.5],
        # dividend: day 3 is the ex-date, so earlier adjclose values are scaled down by 1%
        "adjclose": [99.0, 97.02, 101.5, 102.5],
    })


def test_night_return_includes_dividend_and_drops_last_day():
    n = nights(frame())
    assert len(n) == 3                                    # no next open after the last day
    assert n.ret.iloc[0] == pytest.approx(99.0 / 100.0 - 1)
    # close 98 (factor 0.99) -> open 101 on the ex-date (factor 1.0)
    assert n.ret.iloc[1] == pytest.approx(101.0 / (98.0 * 0.99) - 1)


def test_filters_use_the_close_of_the_entry_day():
    n = nights(frame())
    assert list(pick(n, "down").day) == [n.day.iloc[1]]  # only day 2 closed down
    assert n.ibs.iloc[1] == pytest.approx((98 - 97) / 3)
    assert list(pick(n, "ibs<0.5").day) == [n.day.iloc[1]]
    assert len(pick(n, "every")) == 3
    assert len(pick(n, "trend")) == 0                     # fewer than 200 days: no trend yet
