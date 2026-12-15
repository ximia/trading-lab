"""RSI(2) signal state on ex-dividend days (python -m pytest -q)."""
from datetime import date

import numpy as np
import pandas as pd

from lab.rsi2 import indicators, with_live_price


def history(n=230, ex_index=None, div=1.05, seed=3):
    """Daily bars with raw close and adjclose; a dividend goes ex on bar `ex_index` (older adjcloses lowered)."""
    rng = np.random.default_rng(seed)
    close = 250 * np.exp(np.cumsum(rng.normal(0, 0.008, n)))
    days = pd.bdate_range(end="2026-12-15", periods=n)
    d = pd.DataFrame({"ts": days.tz_localize("America/New_York"), "day": [x.date() for x in days],
                      "open": close, "high": close, "low": close, "close": close, "adjclose": close})
    if ex_index is not None:
        f = 1 - div / close[ex_index - 1]
        d.loc[:ex_index - 1, "adjclose"] = close[:ex_index] * f
    return d


def test_live_price_is_not_adjusted_for_todays_own_dividend():
    # Found Dec 15 2026: IWM went ex $1.05, the refreshed file's older adjcloses were lowered, and the live price
    # was lowered too, so the dividend counted as a price drop (RSI(2) 2.23 instead of 2.73).
    d = history(ex_index=229)
    today, price = d.day.iloc[-1], d.close.iloc[-1]
    assert today == date(2026, 12, 15)
    truth = indicators(d).iloc[-1]
    live = indicators(with_live_price(d.iloc[:-1], price, today)).iloc[-1]
    assert abs(live.rsi2 - truth.rsi2) < 1e-9 and abs(live.sma5 - truth.sma5) < 1e-9
    partial = indicators(with_live_price(d, price, today)).iloc[-1]        # today's partial bar already in the file
    assert abs(partial.rsi2 - truth.rsi2) < 1e-9


def test_replaying_an_old_day_uses_that_days_dividend_factor():
    d = history(ex_index=225)
    for i in (215, 224, 225, 229):                                         # before, day before, ex-day, after
        truth = indicators(d).iloc[i]
        back = indicators(with_live_price(d, d.close.iloc[i], d.day.iloc[i])).iloc[-1]
        assert abs(back.rsi2 - truth.rsi2) < 1e-9
