"""BACKLOG #9 opening range breakout study: range, signal, entry, stop/target, filters, costs (offline)."""
import numpy as np
import pandas as pd

from lab import orb_vwap as o


def _day(day, bars, start="09:30", vol=1000):
    """bars: list of (open, high, low, close). 5-minute bars from 09:30."""
    ts = pd.date_range(pd.Timestamp(f"{day} {start}", tz=o.NY), periods=len(bars), freq="5min")
    a = np.array(bars, dtype=float)
    return pd.DataFrame({"ts": ts, "open": a[:, 0], "high": a[:, 1], "low": a[:, 2], "close": a[:, 3],
                         "volume": vol, "vwap": (a[:, 1] + a[:, 2] + a[:, 3]) / 3})


FLAT = [(100.5, 100.8, 100.2, 100.5)] * 70


def test_prepare_bar_numbers_and_vwap():
    m = o.prepare(_day("2021-03-01", [(100, 101, 99, 100.5), (100.5, 102, 100, 101.5)] + FLAT))
    assert list(m.k[:3]) == [0, 1, 2] and m.hm.iloc[0] == "09:30"
    first = (101 + 99 + 100.5) / 3
    assert abs(m.svwap.iloc[0] - first) < 1e-9
    assert abs(m.svwap.iloc[1] - (first + (102 + 100 + 101.5) / 3) / 2) < 1e-9   # equal volumes


def test_long_breakout_held_to_close():
    bars = [(100, 101, 99, 100.5), (100.5, 101.6, 100.4, 101.5), (101.6, 102, 101.2, 101.8)] + \
           [(102, 102.5, 101.5, 102)] * 70
    m = o.prepare(_day("2021-03-01", bars))
    t = o.day_trade(m, dict(rng=5, filt="none", exit="eod"))
    assert t["side"] == 1 and t["signal"] == "09:35"            # bar 2 closes 101.5 over the 101 range high
    assert t["entry"] == 101.6 and t["stop"] == 99 and t["why"] == "close" and t["exit"] == 102
    assert abs(t["gross"] - (102 / 101.6 - 1)) < 1e-12


def test_stop_and_target_and_gap():
    up = [(100, 101, 99, 100.5), (100.5, 101.6, 100.4, 101.5), (102, 102.2, 101.8, 102.1)]
    m = o.prepare(_day("2021-03-01", up + [(102, 102.3, 98.5, 99)] + FLAT))
    assert o.day_trade(m, dict(rng=5, filt="none", exit="eod"))["why"] == "stop"
    t = o.day_trade(m, dict(rng=5, filt="none", exit="eod"))
    assert t["exit"] == 99                                       # stop at the range low, bar opened above it
    g = o.prepare(_day("2021-03-01", up + [(98, 98.5, 97, 97.5)] + FLAT))
    assert o.day_trade(g, dict(rng=5, filt="none", exit="eod"))["exit"] == 98   # gapped through: fills at the open
    # 2r: entry 102, stop 99 -> target 108; stop wins if both are inside one bar
    tg = o.prepare(_day("2021-03-01", up + [(102.5, 108.5, 102.4, 108)] + FLAT))
    t = o.day_trade(tg, dict(rng=5, filt="none", exit="2r"))
    assert t["why"] == "target" and t["exit"] == 108
    both = o.prepare(_day("2021-03-01", up + [(102.5, 108.5, 98, 100)] + FLAT))
    assert o.day_trade(both, dict(rng=5, filt="none", exit="2r"))["why"] == "stop"


def test_short_side_and_range_length():
    bars = [(100, 101, 99, 99.5), (99.5, 100, 98.8, 99.2), (99.2, 99.6, 98.5, 98.6), (98.4, 98.6, 97.9, 98)] + \
           [(98, 98.2, 97.8, 98)] * 70
    m = o.prepare(_day("2021-03-01", bars))
    t5 = o.day_trade(m, dict(rng=5, filt="none", exit="eod"))
    # 09:35 closes 99.2 (not under the 99 low); 09:40 closes 98.6 -> short at the 09:45 open
    assert t5["side"] == -1 and t5["signal"] == "09:40" and t5["entry"] == 98.4 and t5["stop"] == 101
    t15 = o.day_trade(m, dict(rng=15, filt="none", exit="eod"))  # 15-min range = first 3 bars (low 98.5)
    assert t15["side"] == -1 and t15["signal"] == "09:45" and t15["entry"] == 98.0 and t15["stop"] == 101


def test_no_signal_after_noon_and_no_entry_past_stop():
    late = [(100, 101, 99, 100)] + [(100, 100.8, 99.2, 100)] * 30 + [(100, 101.5, 100, 101.4)] + FLAT
    m = o.prepare(_day("2021-03-01", late))                      # breakout bar starts 12:05
    assert o.day_trade(m, dict(rng=5, filt="none", exit="eod")) is None
    past = [(100, 101, 99, 100.5), (100.5, 101.6, 100.4, 101.5), (98.5, 102, 98, 101)] + FLAT
    m = o.prepare(_day("2021-03-01", past))                      # next bar opens under the 99 stop
    assert o.day_trade(m, dict(rng=5, filt="none", exit="eod")) is None


def test_filters():
    bars = [(100, 101, 99, 100.5), (100.5, 101.6, 100.4, 101.5)] + [(101.6, 102, 101.2, 101.8)] * 70
    m = o.prepare(_day("2021-03-01", bars))
    # session VWAP at the signal bar is ~100.6, above the 100 midpoint: vwap filter allows the long
    assert o.day_trade(m, dict(rng=5, filt="vwap", exit="eod"))["signal"] == "09:35"
    m2 = m.copy()
    m2["svwap"] = 99.5                                           # VWAP under the midpoint: no long
    assert o.day_trade(m2, dict(rng=5, filt="vwap", exit="eod")) is None
    m3 = m.copy()
    m3["rvol"] = np.nan                                          # no volume history: vol filter never passes
    assert o.day_trade(m3, dict(rng=5, filt="vol", exit="eod")) is None
    m3.loc[m3.hm == "09:40", "rvol"] = 2.0                       # a later breakout bar with a volume burst
    t = o.day_trade(m3, dict(rng=5, filt="both", exit="eod"))
    assert t["signal"] == "09:40" and t["entry"] == 101.6


def test_rvol_uses_previous_days_only():
    days = pd.bdate_range("2021-03-01", periods=12)
    m = pd.concat([_day(d.date(), FLAT[:6], vol=1000 if i < 11 else 3000) for i, d in enumerate(days)])
    p = o.prepare(m)
    last = p[p.day == days[-1].date()]
    assert np.allclose(last.rvol, 3.0)                           # 3000 vs the previous days' 1000
    assert p[p.day == days[0].date()].rvol.isna().all()


def test_costs_and_nearby():
    t = pd.DataFrame({"day": [pd.Timestamp("2022-01-03").date()], "gross": [0.001], "entry": [470.0]})
    assert abs(o.net(t, "doubled")[0] - (0.001 - 0.0004)) < 1e-12
    ratio = pd.Series([10.0], index=pd.to_datetime(["2022-01-03"]))
    assert abs(o.net(t, "fut2x", "SPY", ratio)[0] - (0.001 - 7.0 / (5 * 4700))) < 1e-12
    nb = o.nearby(dict(rng=15, filt="none", exit="eod"))
    assert len(nb) == 2 + 3 + 1 and len(o.versions()) == 24


def test_study_runs_end_to_end(tmp_path, monkeypatch):
    rng = np.random.default_rng(1)
    frames = []
    for d in list(pd.bdate_range("2021-10-01", periods=40)) + list(pd.bdate_range("2022-02-01", periods=40)):
        p = 100 * np.exp(np.cumsum(rng.normal(0, 0.002, 78)))
        bars = [(x, x * 1.001, x * 0.999, x * (1 + rng.normal(0, 0.0005))) for x in p]
        frames.append(_day(d.date(), bars, vol=int(rng.integers(500, 2000))))
    m = o.prepare(pd.concat(frames))
    monkeypatch.setattr(o, "MIN_TRADES_TO_PICK", 1)
    res, pick, passed = o.study({"SPY": m, "QQQ": m}, str(tmp_path / "x"))
    assert len(res) == 24 * 3 * 2 and pick["rng"] in o.RANGES and isinstance(passed, bool)
    assert (tmp_path / "x-summary.txt").exists()
