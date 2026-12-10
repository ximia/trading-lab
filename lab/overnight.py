"""BACKLOG #8, overnight hold (evening research, Dec 9 2026): buy at the close, sell at the next open.

Idea: a large share of index ETF gains has come between the close and the next open. Execution would be a
market-on-close buy and a market-on-open sell (Alpaca time_in_force "cls" / "opg"), so the backtest uses the
official close and the next official open. Return per night (dividends included):
    open[t+1] * f[t+1] / (close[t] * f[t]) - 1,   f = adjclose / close

Versions, fixed before looking at any result (6):
    every     every night
    down      only after a down day (close below the previous close)
    ibs<0.3, ibs<0.5, ibs<0.7   only when the close sits in the lower part of the day's range (nearby settings)
    trend     only when the close is above its 200-day average

Discipline (CLAUDE.md): pick ONE version on older data (2007-2016: SPY, QQQ, IWM) = best median profit factor at
doubled cost; check it on newer, unseen data (2017-2026: SPY, QQQ, IWM, DIA). Costs 0.01% per round trip (lab
standard) and doubled 0.02%. Pass = unseen median PF > 1.1 at doubled cost, 3+ of 4 tickers profitable, and the
nearby IBS settings profitable too.

    python -m lab.overnight      # prints tables, writes results/2026-12-09-overnight*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.weekly_robust import share_stats

COSTS = {"real": 0.0001, "doubled": 0.0002}
VERSIONS = ["every", "down", "ibs<0.3", "ibs<0.5", "ibs<0.7", "trend"]
OLD = ("2007-2016 (older, build)", date(2007, 1, 1), date(2017, 1, 1))
NEW = ("2017-2026 (newer, unseen)", date(2017, 1, 1), date(2027, 1, 1))


def load(ticker, old):
    path = f"data/old/{ticker.lower()}_daily_2006_2016.csv" if old else f"data/{ticker.lower()}_daily.csv"
    return load_csv(path).drop_duplicates("day").sort_values("day").reset_index(drop=True)


def nights(d):
    """One row per night t -> t+1 with the overnight return, the next day's open-to-close return, and the
    filters known at the close of day t."""
    d = d.copy()
    f = d.adjclose / d.close
    out = pd.DataFrame({"day": d.day})
    out["ret"] = d.open.shift(-1) * f.shift(-1) / (d.close * f) - 1          # close t -> open t+1
    out["day_ret"] = d.close.shift(-1) / d.open.shift(-1) - 1                 # open t+1 -> close t+1 (comparison)
    out["c2c"] = d.adjclose.shift(-1) / d.adjclose - 1                        # close t -> close t+1 (buy and hold)
    rng = (d.high - d.low).replace(0, np.nan)
    out["ibs"] = (d.close - d.low) / rng
    out["down"] = d.close < d.close.shift()
    out["trend"] = d.adjclose > d.adjclose.rolling(200).mean()
    out["weekday"] = pd.to_datetime(out.day).dt.dayofweek
    # data sanity: next open must sit inside the next day's high-low range
    out["bad_open"] = (d.open.shift(-1) > d.high.shift(-1) + 1e-6) | (d.open.shift(-1) < d.low.shift(-1) - 1e-6)
    return out.dropna(subset=["ret"]).reset_index(drop=True)


def pick(n, version):
    if version == "every":
        return n
    if version == "down":
        return n[n.down]
    if version.startswith("ibs<"):
        return n[n.ibs < float(version[4:])]
    if version == "trend":
        return n[n.trend]
    raise ValueError(version)


def table():
    rows = []
    for per, lo, hi in (OLD, NEW):
        tickers = ("SPY", "QQQ", "IWM") if per == OLD[0] else ("SPY", "QQQ", "IWM", "DIA")
        for t in tickers:
            n = nights(load(t, old=per == OLD[0]))
            n = n[(n.day >= lo) & (n.day < hi) & ~n.bad_open]
            for v in VERSIONS:
                g = pick(n, v)
                for cname, c in COSTS.items():
                    rows.append(dict(period=per, ticker=t, version=v, cost=cname, nights_per_yr=round(len(g) / 10),
                                     **share_stats(g.ret - c)))
            # context, not a version: holding the shares all the time, and the daytime half
            rows.append(dict(period=per, ticker=t, version="(buy and hold)", cost="none", **share_stats(n.c2c)))
            rows.append(dict(period=per, ticker=t, version="(daytime only, open->close)", cost="real",
                             **share_stats(n.day_ret - COSTS["real"])))
    return pd.DataFrame(rows)


def by_year(version):
    rows = []
    for t in ("SPY", "QQQ", "IWM", "DIA"):
        n = nights(load(t, old=False))
        n = n[(n.day >= NEW[1]) & ~n.bad_open]
        g = pick(n, version)
        for y, gg in g.groupby(pd.to_datetime(g.day).dt.year):
            rows.append(dict(ticker=t, year=y, **share_stats(gg.ret - COSTS["doubled"])))
    return pd.DataFrame(rows)


def sanity():
    rows = []
    for t, old in (("SPY", True), ("QQQ", True), ("IWM", True), ("SPY", False), ("QQQ", False), ("IWM", False),
                   ("DIA", False)):
        n = nights(load(t, old))
        rows.append(dict(ticker=t, file="old" if old else "new", nights=len(n), bad_open=int(n.bad_open.sum()),
                         open_eq_prev_close=int((n.ret == 0).sum())))
    return pd.DataFrame(rows)


def main():
    pd.set_option("display.width", 220)
    s = sanity()
    print(s.to_string(index=False), "\n")
    t = table()
    t.to_csv("results/2026-12-09-overnight-versions.csv", index=False)
    # step 1: choose on the older period only
    old = t[(t.period == OLD[0]) & t.version.isin(VERSIONS) & (t.cost == "doubled")]
    med = old.groupby("version").pf.median().sort_values(ascending=False)
    print("Older period (build), doubled cost, median PF by version:\n", med.round(2).to_string(), "\n")
    chosen = med.index[0]
    print("Chosen on older data:", chosen, "\n")
    cols = ["period", "ticker", "version", "cost", "n", "nights_per_yr", "win_pct", "avg_pct", "pf", "total_pct",
            "worst_dd_pct"]
    print(t[t.cost.isin(["doubled", "none"]) | t.version.str.startswith("(")][cols].to_string(index=False), "\n")
    y = by_year(chosen)
    y.to_csv("results/2026-12-09-overnight-by-year.csv", index=False)
    print(f"Unseen period by year, version {chosen}, doubled cost:\n",
          y.pivot(index="year", columns="ticker", values="pf").round(2).to_string())
    return t, chosen


if __name__ == "__main__":
    main()
