"""Offline tests for lab/futures.py (BACKLOG #12)."""
import datetime as dt

import numpy as np
import pandas as pd

from lab import futures as fu


def test_third_friday_and_roll_window():
    assert fu.third_friday(2026, 12) == dt.date(2026, 12, 18)
    assert fu.in_roll(dt.date(2026, 12, 17)) and fu.in_roll(dt.date(2026, 12, 21)) and fu.in_roll(dt.date(2026, 12, 22))
    assert not fu.in_roll(dt.date(2026, 12, 16)) and not fu.in_roll(dt.date(2026, 12, 23))
    assert not fu.in_roll(dt.date(2026, 11, 20))


def toy():
    days = [x.date() for x in pd.bdate_range("2026-01-05", periods=8)]
    return pd.DataFrame(dict(day=days, close=[10, 9, 10, 11, 12, 13, 14, 15.0],
                             ibs=[.5, .1, .5, .9, .5, .1, .5, .5],
                             sess=[0, 0, .01, .02, .03, .04, np.nan, .06],
                             mae=[0, 0, -.01, -.02, -.03, -.04, np.nan, -.06],
                             c2c=[0, 0, .015, .025, .03, .04, .05, .06]))


def test_ibs_trades_and_styles_use_only_sessions_after_the_signal():
    d = toy()
    tr = fu.signal_trades(d, "ibs", (0.2, 0.8, 5))
    assert tr == [(1, 3), (5, 7)]                       # signal at close 1, IBS > 0.8 at close 3; second runs to the end
    lo, hi = d.day.iloc[0], dt.date(2027, 1, 1)
    sessions = fu.legs(d, tr, "sessions", lo, hi)
    assert list(sessions.ret) == [.01, .02, .06]        # the roll day (nan) is left out, the signal day is not traded
    assert list(fu.legs(d, tr, "first", lo, hi).ret) == [.01]
    swing = fu.legs(d, tr, "swing", lo, hi)
    assert np.allclose(swing.ret, [1.015 * 1.025 - 1, 1.05 * 1.06 - 1])


def test_down_day_rule():
    assert fu.signal_trades(toy(), "down", ()) == [(1, 2)]


def test_evaluation_pass_fail_and_consistency():
    # five +$300 days: +$1,250 is reached on day 5 and no day is over 40%
    assert fu.evaluation([300] * 6, [0] * 6) == ("pass", 5)
    # one +$1,300 day is over 40% of the profit: keep trading until it is not
    assert fu.evaluation([1300, 500, 500, 1000], [0] * 4) == ("pass", 4)
    # an open loss that touches the floor fails the account even if the day closes green
    assert fu.evaluation([100], [-1000]) == ("fail", 1)
    # floor trails the best end-of-day balance: +600 then -1,000 fails at -400, not at -1,000
    assert fu.evaluation([600, -1000], [0, -1000]) == ("fail", 2)
    # once past +$1,100 the floor locks at +$100
    assert fu.evaluation([1200, -1050], [0, -1050])[0] == "open"
    assert fu.evaluation([1200, -1100], [0, -1100])[0] == "fail"


def test_saved_futures_bars_are_clean():
    for f in fu.MARKETS:
        d = fu.load_csv(f"data/futures/{f.lower()}_daily.csv")
        assert d.day.is_monotonic_increasing and not d.day.duplicated().any()
        assert (d.high >= d.low).all() and len(d) > 2300
