"""BACKLOG #27, downtrend mode (evening research, Dec 22 2026): do the lab's dip buys still pay in SHARES when
the index closes UNDER its 200-day average?

Why: C, C2 and CW only trade above the 200-day, so they sat idle Dec 4-18 2026 while SPY, QQQ, IWM and DIA were
under it. Put spreads under the 200-day failed before (#3 bear calls, B and D dips), so this asks the simpler
question in shares (cheap to trade, no option costs).

Two dip families, the lab's standard exits, buy at the close of the signal day, one trade per ticker at a time:
    rsi   RSI(2) < X at the close; sell at the first close above the 5-day average, or after H trading days
          X in (5, 10, 15), H in (5, 10, 15)          -> main version X=10, H=10 (C's classic rule, no trend filter)
    ibs   IBS = (close - low) / (high - low) < L; sell at the first close with IBS > 0.8, or after H days
          L in (0.1, 0.2, 0.3), H in (3, 5, 7)        -> main version L=0.2, H=5 (D's live IBS rule)
Regime = where the entry day's close sits vs its 200-day average (dividend-adjusted): "under" (the test),
"above" (comparison), "all" (no filter). Returns use adjusted closes (dividends in).

Discipline (CLAUDE.md), all fixed before looking at any result:
    build  = entries 2006-2016 (data/old files; the 200-day needs ~Oct 2006 to start), SPY, QQQ, IWM, DIA
    unseen = entries 2017-2026 (data/ files, warmed up with the old files)
    cost   = 0.01% per round trip (lab standard), doubled 0.02% (judged), stress 0.05% (wider spreads in a selloff)
    pick   = in each family, the "under" version with the best median profit factor across the 4 tickers on the
             build period at doubled cost (18 versions tried, 9 per family)
    pass   = the pick on unseen data: median PF > 1.1 at doubled cost, 3+ of 4 tickers profitable, and at least
             5 of the 8 nearby versions of its family profitable (median PF > 1.0 unseen, doubled cost)

    python -m lab.downtrend      # prints tables, writes results/2026-12-22-downtrend*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.weekly_robust import share_stats

TICKERS = ("SPY", "QQQ", "IWM", "DIA")
COSTS = {"real": 0.0001, "doubled": 0.0002, "stress": 0.0005}
BUILD = ("2006-2016 (build)", date(2006, 1, 1), date(2017, 1, 1))
UNSEEN = ("2017-2026 (unseen)", date(2017, 1, 1), date(2027, 1, 1))
GRID = {"rsi": [(x, h) for x in (5, 10, 15) for h in (5, 10, 15)],
        "ibs": [(lo, h) for lo in (0.1, 0.2, 0.3) for h in (3, 5, 7)]}
MAIN = {"rsi": (10, 10), "ibs": (0.2, 5)}
REGIMES = ("under", "above", "all")


def vname(family, params):
    return f"rsi<{params[0]} max{params[1]}d" if family == "rsi" else f"ibs<{params[0]} max{params[1]}d"


def stitch(old, new):
    """One daily frame from the 2006-2016 file and the 2016-2026 file. The two Yahoo downloads scale adjclose
    differently, so the adjusted series is rebuilt from each file's own daily returns (the first new bar is
    chained to the last old bar by raw closes: the files leave a gap of 7 trading days, Dec 5-14 2016)."""
    old = old[old.day < new.day.min()].reset_index(drop=True)
    r_old = (old.adjclose / old.adjclose.shift()).fillna(1.0).to_numpy(copy=True)
    r_new = (new.adjclose / new.adjclose.shift()).to_numpy(copy=True)
    r_new[0] = new.close.iloc[0] / old.close.iloc[-1] if len(old) else 1.0
    d = pd.concat([old, new], ignore_index=True)
    d["adj"] = 100 * np.cumprod(np.concatenate([r_old, r_new]))
    return d


def indicators(d):
    d = d.copy().reset_index(drop=True)
    delta = d.adj.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    d["rsi2"] = 100 - 100 / (1 + up / dn)
    d["sma5"] = d.adj.rolling(5).mean()
    d["sma200"] = d.adj.rolling(200).mean()
    rng = (d.high - d.low).replace(0, np.nan)
    d["ibs"] = (d.close - d.low) / rng
    d["regime"] = np.where(d.sma200.isna(), "none", np.where(d.adj < d.sma200, "under", "above"))
    return d


def trades(d, family, params, regime):
    """Non-overlapping trades: (entry_day, exit_day, return incl. dividends, days held, entry regime)."""
    adj, n = d.adj.values, len(d)
    rsi, sma5, ibs, reg = d.rsi2.values, d.sma5.values, d.ibs.values, d.regime.values
    th, hold = params
    out, i = [], 0
    while i < n - 1:
        sig = (rsi[i] < th) if family == "rsi" else (ibs[i] < th)
        ok = reg[i] != "none" and (regime == "all" or reg[i] == regime)
        if not (ok and sig and not np.isnan(rsi[i] if family == "rsi" else ibs[i])):
            i += 1
            continue
        j = i + 1
        while j < n - 1 and j - i < hold:
            done = adj[j] > sma5[j] if family == "rsi" else ibs[j] > 0.8
            if done:
                break
            j += 1
        out.append((d.day[i], d.day[j], adj[j] / adj[i] - 1, j - i, reg[i]))
        i = j
    return pd.DataFrame(out, columns=["entry_day", "exit_day", "ret", "days", "regime"])


def load_all():
    data = {}
    for t in TICKERS:
        old = load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv").drop_duplicates("day").sort_values("day")
        new = load_csv(f"data/{t.lower()}_daily.csv").drop_duplicates("day").sort_values("day")
        data[t] = indicators(stitch(old.reset_index(drop=True), new.reset_index(drop=True)))
    return data


def in_period(tr, per):
    return tr[(tr.entry_day >= per[1]) & (tr.entry_day < per[2])]


def table(data):
    rows, all_trades = [], []
    for family, grid in GRID.items():
        for params in grid:
            for regime in REGIMES:
                for t, d in data.items():
                    tr = trades(d, family, params, regime)
                    if regime == "under" or (regime != "under" and params == MAIN[family]):
                        all_trades.append(tr.assign(family=family, version=vname(family, params),
                                                    regime_filter=regime, ticker=t))
                    for per in (BUILD, UNSEEN):
                        g = in_period(tr, per)
                        yrs = (per[2].year - per[1].year) - (0.75 if per is BUILD else 0.0)
                        for cname, c in COSTS.items():
                            rows.append(dict(family=family, version=vname(family, params), main=params == MAIN[family],
                                             regime=regime, period=per[0], ticker=t, cost=cname,
                                             trades_per_yr=round(len(g) / yrs, 1),
                                             avg_days=round(g.days.mean(), 1) if len(g) else np.nan,
                                             **share_stats(g.ret - c)))
    return pd.DataFrame(rows), pd.concat(all_trades, ignore_index=True)


def summary(t):
    """Median PF and how many tickers are profitable, per version / regime / period / cost."""
    g = t.groupby(["family", "version", "main", "regime", "period", "cost"])
    s = g.agg(median_pf=("pf", "median"), min_pf=("pf", "min"), tickers_profitable=("pf", lambda x: int((x > 1).sum())),
              trades=("n", "sum"), median_avg_pct=("avg_pct", "median"), worst_dd_pct=("worst_dd_pct", "min"))
    return s.reset_index()


def choose(s):
    picks = {}
    for family in GRID:
        b = s[(s.family == family) & (s.regime == "under") & (s.period == BUILD[0]) & (s.cost == "doubled")]
        picks[family] = b.sort_values(["median_pf", "min_pf"], ascending=False).version.iloc[0]
    return picks


def verdict(s, picks):
    lines = []
    for family, v in picks.items():
        u = s[(s.family == family) & (s.regime == "under") & (s.period == UNSEEN[0]) & (s.cost == "doubled")]
        row = u[u.version == v].iloc[0]
        nearby = u[u.version != v]
        n_ok = int((nearby.median_pf > 1.0).sum())
        ok = row.median_pf > 1.1 and row.tickers_profitable >= 3 and n_ok >= 5
        lines.append(dict(family=family, pick=v, unseen_median_pf=row.median_pf, unseen_min_pf=row.min_pf,
                          tickers_profitable=row.tickers_profitable, trades=row.trades,
                          nearby_profitable=f"{n_ok} of {len(nearby)}", verdict="PASS" if ok else "FAIL"))
    return pd.DataFrame(lines)


def by_year(trs, version, regime, cost):
    g = trs[(trs.version == version) & (trs.regime_filter == regime)].copy()
    g = g[g.entry_day >= UNSEEN[1]]
    g["year"] = pd.to_datetime(g.entry_day).dt.year
    rows = []
    for (y, tk), gg in g.groupby(["year", "ticker"]):
        rows.append(dict(year=y, ticker=tk, **share_stats(gg.ret - cost)))
    for y, gg in g.groupby("year"):
        rows.append(dict(year=y, ticker="all 4", **share_stats(gg.ret - cost)))
    return pd.DataFrame(rows)


def regime_share(data):
    rows = []
    for t, d in data.items():
        for per in (BUILD, UNSEEN):
            g = d[(d.day >= per[1]) & (d.day < per[2]) & (d.regime != "none")]
            rows.append(dict(ticker=t, period=per[0], days=len(g), under_200_pct=round(100 * (g.regime == "under").mean())))
    return pd.DataFrame(rows)


def main():
    pd.set_option("display.width", 230)
    pd.set_option("display.max_rows", 400)
    data = load_all()
    print(regime_share(data).to_string(index=False), "\n")
    t, trs = table(data)
    s = summary(t)
    t.to_csv("results/2026-12-22-downtrend-versions.csv", index=False)
    s.to_csv("results/2026-12-22-downtrend-summary.csv", index=False)
    trs.to_csv("results/2026-12-22-downtrend-trades.csv", index=False)
    picks = choose(s)
    print("Picked on the build period (under the 200-day, doubled cost):", picks, "\n")
    cols = ["family", "version", "regime", "period", "median_pf", "min_pf", "tickers_profitable", "trades",
            "median_avg_pct", "worst_dd_pct"]
    show = s[(s.cost == "doubled") & (s.regime == "under")].sort_values(["family", "period", "version"])
    print("UNDER the 200-day, doubled cost, all 18 versions:\n", show[cols].to_string(index=False), "\n")
    main_rows = s[(s.cost == "doubled") & s.main].sort_values(["family", "period", "regime"])
    print("Main versions by regime, doubled cost:\n", main_rows[cols].to_string(index=False), "\n")
    v = verdict(s, picks)
    print("Verdict:\n", v.to_string(index=False), "\n")
    per_ticker = t[(t.cost == "doubled") & (t.regime == "under") & t.version.isin(picks.values())]
    print("Picks per ticker, under the 200-day, doubled cost:\n",
          per_ticker[["version", "period", "ticker", "n", "trades_per_yr", "win_pct", "avg_pct", "pf", "worst_dd_pct",
                      "avg_days"]].to_string(index=False), "\n")
    stress = s[(s.cost == "stress") & s.version.isin(picks.values()) & (s.regime == "under")]
    print("Picks at the 0.05% stress cost:\n", stress[cols].to_string(index=False), "\n")
    yrs = pd.concat([by_year(trs, p, "under", COSTS["doubled"]).assign(version=p) for p in picks.values()])
    yrs.to_csv("results/2026-12-22-downtrend-by-year.csv", index=False)
    print("Picks by year (unseen, under the 200-day, doubled cost), all 4 tickers pooled:\n",
          yrs[yrs.ticker == "all 4"][["version", "year", "n", "win_pct", "avg_pct", "pf", "total_pct"]].to_string(index=False))
    return t, s, trs, picks, v


if __name__ == "__main__":
    main()
