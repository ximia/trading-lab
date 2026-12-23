"""Offline checks for the #27 downtrend-mode study (lab/downtrend.py): stitching two downloads, the regime label,
and the entry/exit rules of the two dip families."""
import numpy as np
import pandas as pd
import pytest

from lab.downtrend import indicators, stitch, trades


def frame(closes, start="2020-01-01", adj_scale=1.0, lows=None, highs=None):
    days = pd.bdate_range(start, periods=len(closes)).date
    c = np.asarray(closes, dtype=float)
    return pd.DataFrame({"day": days, "open": c, "high": c + 1 if highs is None else highs,
                         "low": c - 1 if lows is None else lows, "close": c, "adjclose": c * adj_scale})


def test_stitch_rebuilds_one_adjusted_series_from_returns():
    old = frame([100, 101, 102], adj_scale=0.5)            # old file scales adjclose differently
    new = frame([104, 103], start="2020-01-08")
    d = stitch(old, new)
    assert len(d) == 5
    assert d.adj.iloc[2] / d.adj.iloc[0] == pytest.approx(102 / 100)
    assert d.adj.iloc[3] / d.adj.iloc[2] == pytest.approx(104 / 102)   # chained by raw closes across the gap
    assert d.adj.iloc[4] / d.adj.iloc[3] == pytest.approx(103 / 104)


def test_regime_needs_200_days_and_compares_with_the_average():
    up = list(np.linspace(100, 200, 205))
    d = indicators(stitch(frame(up[:1]), frame(up[1:], start="2020-01-02")))
    assert (d.regime.iloc[:199] == "none").all()
    assert d.regime.iloc[-1] == "above"
    down = list(np.linspace(200, 100, 205))
    d = indicators(stitch(frame(down[:1]), frame(down[1:], start="2020-01-02")))
    assert d.regime.iloc[-1] == "under"


def test_ibs_trade_enters_at_the_close_and_exits_on_high_ibs_or_time():
    closes = [100.0] * 210
    lows, highs = [c - 1 for c in closes], [c + 1 for c in closes]
    # day 205 closes at its low (IBS 0), day 206 closes mid-range, day 207 closes at its high (IBS 1)
    closes[205], lows[205], highs[205] = 95.0, 95.0, 97.0
    closes[206], lows[206], highs[206] = 96.0, 95.0, 97.0
    closes[207], lows[207], highs[207] = 98.0, 96.0, 98.0
    d = indicators(stitch(frame(closes[:1]), frame(closes[1:], start="2020-01-02", lows=lows[1:], highs=highs[1:])))
    tr = trades(d, "ibs", (0.2, 5), "all")
    first = tr.iloc[0]
    assert first.entry_day == d.day[205] and first.exit_day == d.day[207]
    assert first.ret == pytest.approx(98 / 95 - 1)
    assert first.regime == "under"                          # 95 is under the flat 100 average
    assert len(trades(d, "ibs", (0.2, 5), "above")) == 0    # same signal, filtered out above the average only
    timed = trades(d, "ibs", (0.2, 1), "all").iloc[0]       # max hold 1 day: out the next close
    assert timed.exit_day == d.day[206]


def test_rsi_trade_exits_on_the_first_close_above_the_5_day_average():
    closes = list(np.linspace(150, 160, 205)) + [150, 140, 145, 158]
    d = indicators(stitch(frame(closes[:1]), frame(closes[1:], start="2020-01-02")))
    tr = trades(d, "rsi", (10, 10), "all")
    assert len(tr) == 1
    t = tr.iloc[0]
    assert d.rsi2[d.day == t.entry_day].iloc[0] < 10
    assert t.exit_day == d.day.iloc[-1]                     # 158 is the first close back over the 5-day average
