"""Offline checks for the #28 trend-filter study (lab/dip_trend.py): the filter mask and the filtered dip loop."""
import os
import tempfile

import numpy as np
import pandas as pd

from lab.dip_trend import FILTERS, dip_trades, filt_mask


def frame(closes, rsi, start="2020-01-01"):
    days = pd.bdate_range(start, periods=len(closes)).date
    return pd.DataFrame({"day": days, "adjclose": np.asarray(closes, float), "rsi2": np.asarray(rsi, float)})


def test_filters_are_the_eight_plus_none():
    assert FILTERS[0] == "none" and len(FILTERS) == 9
    assert "above200" in FILTERS and "above150+1%" in FILTERS


def test_mask_needs_the_full_average_and_applies_the_margin():
    closes = [100.0] * 100 + [100.5, 102.0]
    df = frame(closes, [50] * len(closes))
    m = filt_mask(df, "above100")
    assert not m.iloc[:99].any()                     # no 100-day average yet
    assert m.iloc[-2] and m.iloc[-1]                 # 100.5 and 102 are over a ~100 average
    m1 = filt_mask(df, "above100+1%")
    assert not m1.iloc[-2] and m1.iloc[-1]           # 100.5 is not 1% over; 102 is
    assert filt_mask(df, "none").all()


def test_filtered_loop_skips_a_dip_and_can_take_a_later_one():
    rsi = [50, 10, 10, 50, 50, 50, 50]
    ok = pd.Series([True, False, True, True, True, True, True])
    df = frame([100] * 7, rsi)
    # day 1 dips but the filter says no; day 2 dips with the filter on -> entry day 2, exit 3 days later
    assert dip_trades(df, df.day.iat[0], 25, 3, ok) == [(2, 5)]
    # without the filter the day-1 dip is taken and blocks day 2
    assert dip_trades(df, df.day.iat[0], 25, 3, pd.Series(True, index=df.index)) == [(1, 4)]


def test_saved_bar_loader_skips_intraday_files():
    from lab import d_dip_tickers
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "data", "options"))
        pd.DataFrame({"symbol": ["X"], "day": ["2024-03-01"], "c": [1.0], "vw": [1.0], "v": [5]}).to_csv(
            os.path.join(tmp, "data", "options", "a_put_bars.csv"), index=False)
        pd.DataFrame({"symbol": ["X"], "day": ["2024-03-01"], "start": ["15:30"], "c": [9.0], "v": [1]}).to_csv(
            os.path.join(tmp, "data", "options", "b_put_bars30.csv"), index=False)
        cwd = os.getcwd()
        try:
            os.chdir(tmp)
            bars = d_dip_tickers.load_all_bars()
        finally:
            os.chdir(cwd)
    assert len(bars["X"]) == 1 and list(bars["X"].values())[0]["c"] == 1.0
