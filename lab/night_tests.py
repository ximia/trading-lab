"""Research night, Dec 5 2026 (C asked to test everything on the list now). Quick tests that need no new data
fetches beyond the older VIX file (data/old/vix_daily_2006_2016.csv):

  #6b  fear gauge, options: C, C2 and B trades (real option prices) split by the VIX close on the entry day
  #2   C exits: take profit when the spread can be bought back for half the credit, stop when it costs 2x the
       credit, replayed day by day on the saved real option bars (C and C2)
  #7   turn of the month, #6a VIX spike buy, #5 IBS dip: share moves, 2007-2016 (older) vs 2017-2026 (newer),
       SPY, QQQ, IWM (+ DIA on 2017-2026). Rules are the standard published ones, set before looking; nearby
       settings are reported to see whether the result depends on one lucky number.

    python -m lab.night_tests        # prints tables, writes results/2026-12-05-research-night*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.optreal import COSTS, load_bars, price_on, stats
from lab.weekly_robust import share_stats

REAL, DOUBLE = COSTS["real"], 2 * COSTS["real"]
C2_TICKERS = ["DIA", "XLK", "XLV", "XLI"]


# ------------------------------------------------------------------ option trades we already priced
def option_trades():
    t = pd.read_csv("results/real_option_trades.csv", parse_dates=["entry_day", "exit_day", "expiration"])
    t = t[(t.status == "ok") & t.strat.isin(["B", "C"])].copy()
    c2 = pd.read_csv("results/2026-12-05-c2-trades.csv", parse_dates=["entry_day", "exit_day", "expiration"])
    c2 = c2[(c2.status == "ok") & c2.ticker.isin(C2_TICKERS)].copy()
    c2["strat"] = "C2"
    c2["width"] = 5
    cols = ["strat", "ticker", "entry_day", "exit_day", "expiration", "short_sym", "long_sym", "credit",
            "exit_debit", "width"]
    out = pd.concat([t[cols], c2[cols]], ignore_index=True)
    for c in ("entry_day", "exit_day", "expiration"):
        out[c] = out[c].dt.date
    return out


def pnl(credit, debit, cost):
    return (credit - debit) * 100 - 2 * cost * 100


def vix_split(tr):
    vix = pd.concat([load_csv("data/old/vix_daily_2006_2016.csv"), load_csv("data/vix_daily.csv")])
    vix = vix.drop_duplicates("day").set_index("day").close
    tr = tr.copy()
    tr["vix"] = [float(vix.get(d, np.nan)) for d in tr.entry_day]
    rows = []
    for strat in ("C", "C2", "B"):
        g = tr[tr.strat == strat]
        for th in (18, 20, 22, 25):
            for side, m in (("VIX above", g.vix > th), ("VIX at/below", g.vix <= th)):
                gg = g[m]
                for cname, c in (("real", REAL), ("doubled", DOUBLE)):
                    s = stats(pnl(gg.credit, gg.exit_debit, c), gg.exit_day)
                    rows.append(dict(test="#6b VIX split", strat=strat, setting=f"{side} {th}", cost=cname,
                                     avg_credit=round(gg.credit.mean(), 2) if len(gg) else None, **s))
    return pd.DataFrame(rows)


def replay_exits(tr, bars, tp, stop, tdays):
    """P/L per trade with a take profit (debit <= (1 - tp) x credit) and/or a stop (debit >= stop x credit),
    checked at each daily close after entry; otherwise the rule exit as before."""
    out = []
    for r in tr.itertuples():
        exit_debit, exit_day = r.exit_debit, r.exit_day
        for d in [x for x in tdays if r.entry_day < x < r.exit_day]:
            s, _ = price_on(bars, r.short_sym, d)
            l, _ = price_on(bars, r.long_sym, d)
            if s is None or l is None:
                continue
            debit = max(s - l, 0.0)
            if (tp is not None and debit <= (1 - tp) * r.credit) or (stop is not None and debit >= stop * r.credit):
                exit_debit, exit_day = debit, d
                break
        out.append((exit_day, exit_debit))
    return out


def exits_test(tr):
    bars = load_bars(["data/options/rsi2_put_bars.csv", "data/options/c2_put_bars.csv"])
    tdays = sorted(set(load_csv("data/spy_daily.csv").day))
    rows = []
    variants = [("rule exit only (live)", None, None), ("TP 50%", 0.5, None), ("stop 2x", None, 2.0),
                ("TP 50% + stop 2x", 0.5, 2.0), ("TP 40%", 0.4, None), ("TP 60%", 0.6, None),
                ("stop 1.5x", None, 1.5), ("stop 3x", None, 3.0), ("TP 40% + stop 3x", 0.4, 3.0),
                ("TP 60% + stop 1.5x", 0.6, 1.5)]
    for strat in ("C", "C2"):
        g = tr[tr.strat == strat]
        for name, tp, stop in variants:
            res = replay_exits(g, bars, tp, stop, tdays)
            days = [x[0] for x in res]
            for cname, c in (("real", REAL), ("doubled", DOUBLE)):
                p = [pnl(cr, db, c) for cr, (_, db) in zip(g.credit, res)]
                s = stats(p, days)
                held = np.mean([sum(1 for x in tdays if e < x <= d) for e, d in zip(g.entry_day, days)])
                rows.append(dict(test="#2 C exits", strat=strat, setting=name, cost=cname,
                                 avg_days_held=round(held, 1), **s))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ share-move signals
def share_files():
    old = {t: load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv") for t in ("SPY", "QQQ", "IWM")}
    new = {t: load_csv(f"data/{t.lower()}_daily.csv") for t in ("SPY", "QQQ", "IWM", "DIA")}
    old = {t: d[(d.day >= date(2007, 1, 1)) & (d.day < date(2017, 1, 1))].reset_index(drop=True) for t, d in old.items()}
    new = {t: d[d.day >= date(2017, 1, 1)].reset_index(drop=True) for t, d in new.items()}
    vix = pd.concat([load_csv("data/old/vix_daily_2006_2016.csv"), load_csv("data/vix_daily.csv")])
    vix = vix.drop_duplicates("day").sort_values("day").set_index("day").close
    return old, new, vix


def trades_tom(d, entry_from_end, exit_day_n):
    """Buy at the close `entry_from_end` trading days before the month's last day (0 = last day),
    sell at the close of trading day `exit_day_n` of the next month."""
    d = d.copy()
    d["ym"] = [x.year * 12 + x.month for x in d.day]
    rets = []
    months = sorted(d.ym.unique())
    for m0, m1 in zip(months[:-1], months[1:]):
        a, b = d.index[d.ym == m0], d.index[d.ym == m1]
        if len(a) <= entry_from_end or len(b) < exit_day_n:
            continue
        i, j = a[-1 - entry_from_end], b[exit_day_n - 1]
        rets.append(d.adjclose[j] / d.adjclose[i] - 1)
    return rets


def trades_vix(d, vix, mult, hold):
    v = vix.reindex(d.day).astype(float).values
    v10 = pd.Series(v).rolling(10).mean().values
    rets, i = [], 0
    n = len(d)
    while i < n - hold:
        if not np.isnan(v10[i]) and v[i] > mult * v10[i]:
            rets.append(d.adjclose[i + hold] / d.adjclose[i] - 1)
            i += hold
        else:
            i += 1
    return rets


def trades_ibs(d, low_th, high_th, max_hold):
    ibs = ((d.close - d.low) / (d.high - d.low)).replace([np.inf, -np.inf], np.nan).values
    rets, i, n = [], 0, len(d)
    while i < n - 1:
        if not np.isnan(ibs[i]) and ibs[i] < low_th:
            j = i + 1
            while j < n - 1 and j - i < max_hold and not (ibs[j] > high_th):
                j += 1
            rets.append(d.adjclose[j] / d.adjclose[i] - 1)
            i = j
        else:
            i += 1
    return rets


def share_tests():
    old, new, vix = share_files()
    tests = {
        "#7 turn of month": (trades_tom, [(e, x) for e in (1, 2, 3) for x in (2, 3, 4)], (2, 3)),
        "#6a VIX spike buy": (trades_vix, [(m, h) for m in (1.1, 1.2, 1.3) for h in (3, 4, 5)], (1.2, 5)),
        "#5 IBS dip": (trades_ibs, [(lo, 0.8, h) for lo in (0.1, 0.2, 0.3) for h in (3, 5, 7)], (0.2, 0.8, 5)),
    }
    rows = []
    for name, (fn, grid, main) in tests.items():
        for params in grid:
            for per, data in (("2007-2016 (older)", old), ("2017-2026 (newer)", new)):
                for t, d in data.items():
                    args = (d, vix, *params) if fn is trades_vix else (d, *params)
                    r = np.array(fn(*args))
                    for cost in (0.0001, 0.0002):
                        rows.append(dict(test=name, setting=str(params), main=params == main, period=per, ticker=t,
                                         cost=cost, **share_stats(r - cost)))
    return pd.DataFrame(rows)


def main():
    tr = option_trades()
    v = vix_split(tr)
    e = exits_test(tr)
    s = share_tests()
    v.to_csv("results/2026-12-05-research-night-vix.csv", index=False)
    e.to_csv("results/2026-12-05-research-night-exits.csv", index=False)
    s.to_csv("results/2026-12-05-research-night-shares.csv", index=False)
    pd.set_option("display.width", 200)
    print(v[v.setting.str.endswith(" 20")].to_string())
    print(e.to_string())
    main_rows = s[s.main & (s.cost == 0.0001)]
    print(main_rows[["test", "period", "ticker", "n", "win_pct", "avg_pct", "pf", "worst_dd_pct"]].to_string())


if __name__ == "__main__":
    main()
