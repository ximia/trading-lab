"""BACKLOG #10 condor study: strike choice, settlement P/L, costs and the day table (offline)."""
from datetime import date

import numpy as np
import pandas as pd

from lab import condor as c


def test_strikes_and_symbols():
    k = c.strikes(700.4, 0.005, 5)
    assert k == {"sp": 696, "lp": 691, "sc": 704, "lc": 709}     # 700.4*0.995=696.9 -> 696; *1.005=703.9 -> 704
    s = c.symbols("SPY", date(2025, 3, 7), k)
    assert s["sp"] == "SPY250307P00696000" and s["lc"] == "SPY250307C00709000"


def test_pnl_inside_and_breached():
    k = {"sp": 696, "lp": 691, "sc": 704, "lc": 709}
    px = {"sp": 0.40, "lp": 0.05, "sc": 0.35, "lc": 0.04}       # credit 0.66
    win = c.condor_pnl(px, k, 700.0, "none")
    assert win["credit"] == 0.66 and win["value"] == 0 and win["pnl"] == 66.0
    lose = c.condor_pnl(px, k, 712.0, "none")                     # call side fully breached: value 5
    assert lose["value"] == 5.0 and lose["pnl"] == round((0.66 - 5) * 100, 2)
    part = c.condor_pnl(px, k, 693.5, "none")                     # put side partly: 696 - 693.5 = 2.5
    assert part["value"] == 2.5


def test_costs_real_and_doubled():
    k = {"sp": 696, "lp": 691, "sc": 704, "lc": 709}
    px = {"sp": 0.40, "lp": 0.05, "sc": 0.35, "lc": 0.04}
    real = c.condor_pnl(px, k, 700.0, "real")                     # 4 legs at the $0.01 minimum + $0.0005 fee
    assert real["cost"] == round(4 * 0.0105 * 100, 2) and real["pnl"] == round(66 - 4.2, 2)
    dbl = c.condor_pnl(px, k, 712.0, "doubled")                   # entry 4 x 0.021, exit sc 8 and lc 3 in the money
    exit_cost = (max(0.02 * 8, 0.02) + 0.001) + (max(0.02 * 3, 0.02) + 0.001)
    assert dbl["cost"] == round((4 * 0.021 + exit_cost) * 100, 2)


def _minutes(day, prices, start="09:30"):
    ts = pd.date_range(pd.Timestamp(f"{day} {start}", tz=c.NY), periods=len(prices), freq="1min")
    p = np.array(prices, dtype=float)
    return pd.DataFrame({"ts": ts, "open": p, "high": p + 0.05, "low": p - 0.05, "close": p, "volume": 100})


def test_day_table_filters_and_simulate():
    d1, d2 = date(2024, 3, 1), date(2024, 3, 4)
    m = pd.concat([_minutes(d1, [700.0] * 390), _minutes(d2, [700.0] * 150 + [720.0] * 240)])
    days = c.day_table(m)
    assert list(days.day) == [d1, d2]
    assert days.px_1000.iloc[0] == 700.0 and days.px_1200.iloc[1] == 720.0 and days.settle.iloc[1] == 720.0
    vix = pd.DataFrame({"day": [date(2024, 2, 29), date(2024, 3, 1)], "close": [15.0, 25.0]})
    days = c.add_filters(days, vix, events={d2})
    assert list(days.f_vix20) == [True, False] and list(days.f_noevent) == [True, False]
    assert days.f_orng.all()                                      # flat opening range
    v = dict(entry="10:00", dist=0.005, wing=5, filter="none")
    book = {}
    for d in (d1, d2):
        k = c.strikes(700.0, 0.005, 5)
        for leg, sym in c.symbols("SPY", d, k).items():
            book[(d, sym)] = (np.array(["10:01", "10:30"]), np.array([{"sp": .4, "lp": .05, "sc": .35, "lc": .04}[leg], 9.]))
    t, sk = c.simulate("SPY", days, book, v)
    assert len(t) == 2 and sk["no price"] == 0
    assert t.pnl_none.iloc[0] == 66.0                             # settles 700, inside 696-704
    assert t.pnl_none.iloc[1] == round((0.66 - 5) * 100, 2)       # settles 720, call side max loss
    t2, sk2 = c.simulate("SPY", days, book, dict(v, filter="vix20"))
    assert len(t2) == 1 and sk2["filtered"] == 1
    t3, sk3 = c.simulate("SPY", days, {}, v)                      # no option bars -> no trades
    assert t3.empty and sk3["no price"] == 2


def test_price_window_is_five_minutes():
    book = {(date(2024, 3, 1), "X"): (np.array(["10:06"]), np.array([1.0]))}
    assert c.price_at(book, date(2024, 3, 1), "X", "10:00") is None
    assert c.price_at(book, date(2024, 3, 1), "X", "10:05") == 1.0


def test_version_count():
    assert len(c.versions()) == 48
    assert len(c.neighbors(c.versions()[0])) == 1 + 2 + 1 + 3
