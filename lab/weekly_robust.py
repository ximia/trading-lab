"""Weekly review robustness checks (Dec 5, 2026): checks the evening researcher did NOT run.

Ideas marked pass/weak this week and the extra checks:
  C Big (pass), B Loose (weak), A Small (weak)   real-option trades (results/real_option_trades.csv):
      1. doubled trading costs ($0.06 per leg round trip; researcher ran $0.03 and $0.12) + cost sweep
      2. another ticker: B's exact rules on IWM and DIA (same contracts D's study priced; matched by entry day)
      3. another period: the classic and loose signals on 2007-2016 share moves (data/old/, never used),
         SPY, QQQ, IWM, 0.01% and 0.02% costs (share moves only: no option prices exist before 2024)
  First-hour breakout (weak; D's breakout part)
      4. doubled costs (0.02% instead of 0.01%) on SPY, and another ticker (QQQ hourly, data/qqq_1h.csv)

Nothing is tuned: every check uses the live rules as they are.

    python -m lab.weekly_robust          # prints tables, writes results/2026-12-05-robustness.csv
"""
import numpy as np
import pandas as pd

import lab.strategies as st
from lab.data import load_csv
from lab.rsi2 import indicators, rule_path

TRADES = "results/real_option_trades.csv"
SPLIT = pd.Timestamp("2026-01-01").date()


def pstats(pnl, days=None):
    """Dollar P/L stats: trades, win %, avg, total, PF, worst drawdown (in time order if days given)."""
    p = pd.Series(np.asarray(pnl, dtype=float))
    if days is not None:
        p = pd.Series(p.values, index=pd.to_datetime(list(days))).sort_index()
    if len(p) == 0:
        return dict(n=0, win_pct=np.nan, avg=np.nan, total=0.0, pf=np.nan, worst_dd=0.0)
    w, l = p[p > 0].sum(), -p[p < 0].sum()
    eq = p.cumsum()
    dd = (eq - np.maximum(eq.cummax(), 0)).min()
    return dict(n=len(p), win_pct=round(100 * (p > 0).mean()), avg=round(p.mean(), 1), total=round(p.sum()),
                pf=round(w / l, 2) if l > 0 else np.inf, worst_dd=round(dd))


def real_trades():
    d = pd.read_csv(TRADES, parse_dates=["entry_day", "exit_day"])
    d = d[d.status == "ok"].copy()
    d["entry_day"] = d.entry_day.dt.date
    d["exit_day"] = d.exit_day.dt.date
    return d


def check_costs(d):
    rows = []
    groups = [("A", d[d.strat == "A"]), ("B", d[d.strat == "B"]), ("C", d[d.strat == "C"]),
              ("D", d[d.strat == "D"]), ("D SPY+QQQ", d[(d.strat == "D") & d.ticker.isin(["SPY", "QQQ"])])]
    for name, g in groups:
        for c in (0.03, 0.06, 0.09, 0.12):
            pnl = g.pnl_none - 2 * c * 100
            rows.append(dict(check="cost per leg round trip", idea=name, setting=f"${c:.2f}",
                             **pstats(pnl, g.exit_day)))
        for per, gg in (("older Feb24-Dec25", g[g.entry_day < SPLIT]), ("newer 2026", g[g.entry_day >= SPLIT])):
            rows.append(dict(check="doubled cost by period", idea=name, setting=per,
                             **pstats(gg.pnl_none - 12, gg.exit_day)))
    return rows


def check_b_other_tickers(d):
    """B Loose rules (RSI(2) < 25, exit 3 days later) on IWM and DIA. D's study priced the same contracts
    (0.30 delta, ~14 days, $5 wide, $450 cap, 3-day exit) for every RSI(2) < 30 entry, so B's entries are
    looked up there by ticker and entry day."""
    rows = []
    dd = d[d.strat == "D"].set_index(["ticker", "entry_day"])
    allp = []
    for t in ("IWM", "DIA"):
        df = indicators(load_csv(f"data/{t.lower()}_daily.csv")).reset_index(drop=True)
        trades, _ = rule_path(df, pd.Timestamp("2024-02-20").date(), "loose")
        found = []
        for tr in trades:
            k = (t, pd.Timestamp(tr["entry_day"]).date())
            if k in dd.index:
                r = dd.loc[k]
                r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
                found.append(dict(exit_day=r.exit_day, pnl_none=r.pnl_none, entry_day=k[1]))
        f = pd.DataFrame(found)
        allp.append(f)
        for c in (0.03, 0.06):
            rows.append(dict(check="B rules on another ticker", idea="B", setting=f"{t} ${c:.2f}/leg",
                             signals=len(trades), **pstats(f.pnl_none - 2 * c * 100, f.exit_day)))
    f = pd.concat(allp)
    for c in (0.03, 0.06):
        rows.append(dict(check="B rules on another ticker", idea="B", setting=f"IWM+DIA ${c:.2f}/leg",
                         **pstats(f.pnl_none - 2 * c * 100, f.exit_day)))
    for per, g in (("IWM+DIA older Feb24-Dec25", f[f.entry_day < SPLIT]), ("IWM+DIA newer 2026", f[f.entry_day >= SPLIT])):
        rows.append(dict(check="B rules on another ticker", idea="B", setting=per + " $0.03/leg",
                         **pstats(g.pnl_none - 6, g.exit_day)))
    return rows


def share_stats(rets):
    r = np.asarray(rets, dtype=float)
    if len(r) == 0:
        return dict(n=0)
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    eq = np.cumprod(1 + r)
    return dict(n=len(r), win_pct=round(100 * (r > 0).mean()), avg_pct=round(100 * r.mean(), 3),
                total_pct=round(100 * (eq[-1] - 1), 1), pf=round(w / l, 2) if l > 0 else np.inf,
                worst_dd_pct=round(100 * (eq / np.maximum.accumulate(eq) - 1).min(), 1))


def check_old_period():
    """Classic (A, C) and loose (B) signals on never-used 2007-2016 data, share moves."""
    rows = []
    for t in ("SPY", "QQQ", "IWM"):
        df = indicators(load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv")).reset_index(drop=True)
        for version, who in (("classic", "A/C signal"), ("loose", "B signal")):
            trades, _ = rule_path(df, pd.Timestamp("2007-01-01").date(), version)
            tr = pd.DataFrame(trades)
            tr["entry_day"] = pd.to_datetime(tr.entry_day).dt.date
            for cost in (0.0001, 0.0002):
                for per, lo, hi in (("2007-2016", 2007, 2016), ("2007-2009", 2007, 2009), ("2010-2016", 2010, 2016)):
                    g = tr[(pd.to_datetime(tr.entry_day).dt.year >= lo) & (pd.to_datetime(tr.entry_day).dt.year <= hi)]
                    rets = g.return_pct / 100 - cost
                    rows.append(dict(check="older period, share moves", idea=who,
                                     setting=f"{t} {per} cost {cost:.2%}", **share_stats(rets)))
    return rows


def check_breakout():
    """Round-1 best breakout (first hour range, stop at the middle, target 2x risk, both sides)."""
    rows = []
    split = pd.Timestamp("2026-02-01").date()
    for t, path, dpath in (("SPY", "data/spy_1h.csv", "data/spy_daily.csv"),
                           ("QQQ", "data/qqq_1h.csv", "data/qqq_daily.csv")):
        days = st.by_day(st.load_intraday(path))
        daily = st.load_daily(dpath)
        for cost in (0.0001, 0.0002):
            st.COST = cost
            tr = st.id_orb(days, daily, 1, "middle", "none", 2, "both")
            for per, sel in (("built Dec24-Jan26", lambda x: x < split), ("unseen Feb-Dec26", lambda x: x >= split),
                             ("all", lambda x: True)):
                rets = [r for dday, r in tr if sel(dday)]
                rows.append(dict(check="first-hour breakout", idea="breakout (D wbo)",
                                 setting=f"{t} {per} cost {cost:.2%}", **share_stats(rets)))
        st.COST = 0.0001
    return rows


def main():
    d = real_trades()
    rows = check_costs(d) + check_b_other_tickers(d) + check_old_period() + check_breakout()
    out = pd.DataFrame(rows)
    out.to_csv("results/2026-12-05-robustness.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_rows", 500):
        for c, g in out.groupby("check", sort=False):
            print(f"\n## {c}")
            print(g.drop(columns="check").dropna(axis=1, how="all").to_string(index=False))


if __name__ == "__main__":
    main()
