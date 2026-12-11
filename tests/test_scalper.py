"""Offline checks for the #24 EMA/VWAP scalper study (lab/scalper.py): fills, stops, trailing, limits, signals."""
import numpy as np
import pandas as pd
import pytest

from lab import scalper as sc


def bars(prices, start="2025-03-03 15:00"):
    """prices: list of (open, low, close) per minute, UTC-naive timestamps like the option book."""
    ts = pd.date_range(start, periods=len(prices), freq="1min").values.astype("datetime64[ns]")
    o, lo, c = (np.array(x, dtype=float) for x in zip(*prices))
    return {"ts": ts, "open": o, "low": lo, "close": c}


def t0(b, k=0):
    return b["ts"][k]


FLAT = np.datetime64("2025-03-03T20:50", "ns")


def test_stop_fills_at_stop_level_and_costs_both_sides():
    b = bars([(2.00, 1.95, 1.98), (1.98, 1.40, 1.50), (1.50, 1.40, 1.45)])
    t = sc.run_trade(b, t0(b), FLAT, stop=0.25, lock=0.20, trail=0.10, level="none")
    assert t["entry"] == 2.00 and t["exit"] == pytest.approx(1.50) and t["why"] == "stop"
    assert t["pnl"] == pytest.approx(-50.0)
    r = sc.run_trade(b, t0(b), FLAT, stop=0.25, lock=0.20, trail=0.10, level="real")
    # 1% of 2.00 = 0.02 and 1% of 1.50 = 0.015 (min 0.01), + 0.0003 fees each side
    assert r["cost"] == pytest.approx((0.02 + 0.0003 + 0.015 + 0.0003) * 100, abs=0.01)


def test_gap_through_stop_fills_at_the_open():
    b = bars([(2.00, 1.95, 1.98), (1.20, 1.10, 1.15)])
    t = sc.run_trade(b, t0(b), FLAT, stop=0.25, lock=0.20, trail=0.10, level="none")
    assert t["exit"] == pytest.approx(1.20) and t["why"] == "stop"


def test_profit_lock_moves_stop_to_breakeven_then_trails_best_close():
    # closes 2.10, 2.50 (+25% -> locked), 2.60 (peak), then a dip to 2.30: trail 10% of 2.60 = 2.34
    b = bars([(2.00, 1.98, 2.10), (2.10, 2.05, 2.50), (2.50, 2.45, 2.60), (2.60, 2.30, 2.35)])
    t = sc.run_trade(b, t0(b), FLAT, stop=0.25, lock=0.20, trail=0.10, level="none")
    assert t["why"] == "trail" and t["exit"] == pytest.approx(2.34)
    # a lone high print never moves the peak: only closes do (bars carry no high here at all)


def test_breakeven_floor_after_lock():
    # locks at close 2.50 (+25%), trail 25% of 2.50 = 1.875 < entry, so the floor is break-even 2.00
    b = bars([(2.00, 1.98, 2.50), (2.50, 1.90, 1.95)])
    t = sc.run_trade(b, t0(b), FLAT, stop=0.40, lock=0.20, trail=0.25, level="none")
    assert t["exit"] == pytest.approx(2.00) and t["why"] == "trail"


def test_time_exit_and_late_or_missing_fill():
    b = bars([(2.00, 1.99, 2.01), (2.01, 2.00, 2.02), (2.02, 2.01, 2.03)], start="2025-03-03 20:48")
    t = sc.run_trade(b, t0(b), FLAT, stop=0.25, lock=0.20, trail=0.10, level="none")
    assert t["why"] == "time" and t["exit"] == pytest.approx(2.02)
    late = bars([(2.0, 2.0, 2.0)], start="2025-03-03 15:05")
    assert sc.run_trade(late, np.datetime64("2025-03-03T15:00", "ns"), FLAT, 0.25, 0.2, 0.1, "none") is None


def sig_frame(times, day="2025-03-03"):
    ts = pd.to_datetime([f"{day} {t}" for t in times]).tz_localize(sc.NY)
    return pd.DataFrame({"ts": ts, "day": ts.date, "dir": 1, "price": 500.0, "sym": "X",
                         "flat_at": pd.Timestamp(f"{day} 15:50", tz=sc.NY)})


def test_one_trade_at_a_time_and_daily_loss_limit():
    # option bars from 10:00 ET (15:00 UTC): every trade loses (low hits the stop on its entry bar)
    b = bars([(2.0, 1.0, 1.0)] * 60)
    book = {(pd.Timestamp("2025-03-03").date(), "X"): b}
    s = sig_frame(["09:59", "09:59", "10:05", "10:10", "10:15", "10:20"])
    t = sc.simulate(s, book, dict(expiry="0dte", stop=0.25, lock=0.2, trail=0.1), "none")
    assert len(t) == sc.MAX_LOSSES_PER_DAY            # duplicate 09:59 skipped (in a trade), then 3 losses stop the day
    assert (t.pnl < 0).all()


def test_signals_fire_only_on_a_new_line_up_inside_the_window():
    n = 200
    ts = pd.date_range("2025-03-03 09:30", periods=n, freq="1min").tz_localize(sc.NY)
    close = np.r_[np.linspace(500, 495, 100), np.linspace(495, 505, 100)]
    m = pd.DataFrame({"ts": ts, "open": close, "high": close + 0.1, "low": close - 0.1, "close": close,
                      "volume": 1000.0, "vwap": close})
    m = sc.prepare(m)
    s = sc.signals(m)
    assert set(s.dir) <= {1, -1}
    assert (s.ts.dt.strftime("%H:%M") >= "09:44").all()
    bull = s[s.dir > 0]
    assert len(bull) == 1                              # one up-turn, one new bull line-up
    row = m[m.ts == bull.ts.iloc[0]].iloc[0]
    assert row.ema9 > row.ema21 > row.ema50 and row.close > row.svwap
    prev = m[m.ts == bull.ts.iloc[0] - pd.Timedelta(minutes=1)].iloc[0]
    assert not prev.bull


def test_contract_symbols():
    d = pd.Timestamp("2025-03-04").date()               # Tuesday
    assert sc.contract(d, 1, 497.6, "0dte") == "QQQ250304C00498000"
    assert sc.contract(d, -1, 497.4, "weekly") == "QQQ250314P00497000"   # first Friday 5+ days out
    assert sc.contract(d, -1, 497.4, "weekly", thursday=True) == "QQQ250313P00497000"
    assert len(sc.versions()) == 24

