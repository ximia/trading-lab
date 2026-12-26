"""Offline checks for lab/e_triggers.py (BACKLOG #30): trigger detection, E's spread shape, exits."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from lab import e_shape as es
from lab import e_triggers as et

CAL = dict(ratio=0.85, b=-1.7, c=1.7, d=-0.02)


def frame(closes, start=date(2020, 1, 1)):
    days = [start + timedelta(days=i) for i in range(len(closes))]
    c = np.array(closes, dtype=float)
    return pd.DataFrame(dict(day=days, close=c, adj=c, high=c + 1, low=c - 1, open=c))


def test_bull50_needs_a_fresh_cross_above_the_50_day_and_the_200_day_filter():
    # long uptrend (above the 200-day), dip under the 50-day, then one close back over it
    up = list(np.linspace(100, 200, 260))
    dip = list(np.linspace(199, 185, 15))
    back = [186, 187, 230]
    df = frame(up + dip + back + [231, 232])
    s = et.signals(df, "bull50")
    assert [i for i, *_ in s if i >= 275] == [277]
    i, kind, lvl = s[-1]
    assert kind == "C" and lvl == min(df.low.iloc[275:278])          # swing = lowest low of the last 3 days
    # same shape under a falling 200-day: no bull50 signal
    down = frame(list(np.linspace(300, 150, 260)) + dip + back)
    assert [x for x in et.signals(down, "bull50") if x[0] >= 260] == []


def test_bear20_fires_only_under_the_200_day():
    falling = list(np.linspace(300, 150, 260)) + [152, 154, 156, 158, 160, 162, 140]
    s = et.signals(frame(falling + [139, 138]), "bear20")
    assert s and s[-1][0] == len(falling) - 1 and s[-1][1] == "P"


def test_live_shape_costs_half_its_width_and_the_long_leg_is_060_delta():
    S, T, q = 700.0, 45 / 365, 0.012
    cv = et.curve(15.0, CAL)
    for kind in "CP":
        kl = et.long_strike(S, T, kind, cv, q)
        assert abs(abs(es.delta(S, kl, T, es.vol_at(S, kl, T, kind, cv), kind, q)) - 0.60) < 0.002
        k = et.short_strike(S, T, kind, cv, q, kl)
        cost = es.price(S, kl, T, kind, cv, q) - es.price(S, k, T, kind, cv, q)
        assert abs(cost / abs(k - kl) - et.COST_FRAC) < 0.002
        assert (k > kl) if kind == "C" else (k < kl)


def test_exits_take_profit_on_a_rally_and_wrong_price_on_a_drop():
    days = [date(2021, 3, 1) + timedelta(days=i) for i in range(60)]
    vix = pd.Series([15.0] * 60, index=pd.Index(days, name="day"))
    rally = frame([700 + 4 * i for i in range(60)], start=days[0])
    tr = et.model_trade(rally, 0, "C", 690.0, vix, CAL, 0.012)
    assert tr["why"] == "take profit" and tr["ret"] >= 0.5
    drop = frame([700, 699, 698, 689, 688] + [688] * 55, start=days[0])
    tr = et.model_trade(drop, 0, "C", 690.0, vix, CAL, 0.012)
    assert tr["why"] == "wrong price" and tr["exit"] == days[3] and -0.5 < tr["ret"] < 0
    flat = frame([700] * 60, start=days[0])
    tr = et.model_trade(flat, 0, "C", None, vix, CAL, 0.012)
    assert tr["why"] == "10 days left"
    # no VIX past the file's end: the trade can't be priced
    short_vix = vix.iloc[:20]
    assert et.model_trade(flat, 0, "C", None, short_vix, CAL, 0.012) is None
