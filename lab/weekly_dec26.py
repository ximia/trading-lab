"""Weekly review Sat Dec 26, 2026: robustness checks the original tests (and the auditor) did not run.

  c2new6   C2 = C's exact rules on 6 NEW US equity ETFs never used for C's rules: SMH, XBI, KRE, XOP, IYR, XRT
           (liquid sector / industry funds). Real Alpaca daily option bars, same method as lab/c2_symbols.py and the
           Dec 12 c2new check (strike grids $0.5/$1 under $60, else $1/$2.5/$5; short ~0.30 delta, long $5 lower,
           Friday closest to 14 days, $450 cap), rule exit and TP 50%. Entries Feb 21 2024 - Dec 8 2026.
           Daily bars: data/c2/<ticker>_daily.csv (Yahoo, Jan 2023 - Dec 2026 only). SMH split 2:1 in May 2023, before
           the option window, so no trade spans a split.
  old27    BACKLOG #27 downtrend mode (shares) on 1993-2005: a period neither its build (2006-16) nor its unseen
           (2017-26) data touched, with the 2000-02 and 1998 selloffs in it. All 18 versions, under / above the
           200-day, doubled (0.02%) and stress (0.05%) cost. Data: data/old/<t>_daily_1993_2005.csv (Yahoo).
  old30    BACKLOG #30 E's watch triggers on 1993-2005, same VIX-priced model as lab/e_triggers.py (VIX 1993-2005 from
           Yahoo: data/old/vix_daily_1993_2005.csv), with the weekly "no skill" baselines. Model prices only: there
           were no listed SPY options before 2005, so this tests the trigger, not tradable fills.
  late26   BACKLOG #26 (C and CW priced at 3:30 PM ET): the same trades without their best 5 / 10, and a bootstrap
           (10,000 resamples) of the profit factor at doubled and at the live $32 cost.

    python -m lab.weekly_dec26            # prints every table; writes results/2026-12-26-weekly-*.csv
Bars: data/options/weekly_1226_put_bars.csv (compact copy of every option bar fetched for c2new6).
"""
import glob
import os
import sys
import tempfile
from datetime import date

import numpy as np
import pandas as pd

import lab.c2_symbols as c2
import lab.e_triggers as et
import lab.weekly_dec12 as w12
from lab import downtrend as dt
from lab.data import load_csv
from lab.optreal import load_bars, stats
from lab.weekly_robust import share_stats

NEW6 = ["SMH", "XBI", "KRE", "XOP", "IYR", "XRT"]
BARS = "data/options/weekly_1226_put_bars.csv"
LEG = {**w12.LEG, "live ($0.16)": 0.16}
OLD = ("1993-2005 (never used)", date(1993, 1, 1), date(2006, 1, 1))
OUT = "results/2026-12-26-weekly"


def score(credit, debit, days, label, extra=None):
    rows = []
    for cname, leg in LEG.items():
        s = stats([w12.pnl(c, d, leg) for c, d in zip(credit, debit)], days)
        rows.append(dict(test=label, cost=cname, **(extra or {}), **s))
    return rows


# ------------------------------------------------------------------ C2 rules on 6 new ETFs
def c2new6(bar_files=None):
    c2.ETFS, c2.STOCKS, c2.TICKERS = NEW6, [], NEW6
    folder = tempfile.mkdtemp()
    c2.plan(folder)
    files = bar_files or [BARS]
    df = c2.price(folder, files)
    status = df.groupby(["ticker", "status"]).size().unstack(fill_value=0)
    ok = df[df.status == "ok"].copy()
    for c in ("entry_day", "exit_day"):
        ok[c] = pd.to_datetime(ok[c]).dt.date
    bars = load_bars(files)
    days = w12.tdays()
    tp = w12.take_profit(ok, bars, days)
    ok["tp_exit_day"], ok["tp_exit_debit"] = [x[0] for x in tp], [x[1] for x in tp]
    rows = []
    groups = [("6 new ETFs", ok)] + [(t, ok[ok.ticker == t]) for t in NEW6]
    for name, g in groups:
        if not len(g):
            continue
        rows += score(g.credit, g.exit_debit, g.exit_day, f"C2 rules, {name}")
        rows += score(g.credit, g.tp_exit_debit, g.tp_exit_day, f"C2 rules + TP 50%, {name}")
    for per, g in (("2024-25", ok[ok.entry_day < date(2026, 1, 1)]), ("2026", ok[ok.entry_day >= date(2026, 1, 1)])):
        rows += score(g.credit, g.tp_exit_debit, g.tp_exit_day, f"C2 rules + TP 50%, 6 new ETFs, {per}")
    liquid = ok[ok.ticker.isin(["SMH", "XBI", "XOP"])]
    rows += score(liquid.credit, liquid.tp_exit_debit, liquid.tp_exit_day, "C2 rules + TP 50%, SMH+XBI+XOP")
    return pd.DataFrame(rows), status, ok, df


def save_bars(files):
    bars = load_bars(files)
    rows = [dict(symbol=s, day=str(d), c=b["c"], vw=b.get("vw"), v=b.get("v")) for s, m in bars.items()
            for d, b in sorted(m.items())]
    pd.DataFrame(rows).sort_values(["symbol", "day"]).to_csv(BARS, index=False)
    print(f"saved {len(rows)} bars for {len(bars)} contracts -> {BARS}")


# ------------------------------------------------------------------ #27 on 1993-2005
def load_old(t):
    d = load_csv(f"data/old/{t.lower()}_daily_1993_2005.csv").drop_duplicates("day").sort_values("day")
    d = d.reset_index(drop=True)
    d["adj"] = d.adjclose
    return d


def old27():
    data = {t: dt.indicators(load_old(t)) for t in dt.TICKERS}
    rows, trs = [], []
    for family, grid in dt.GRID.items():
        for params in grid:
            for regime in ("under", "above"):
                for t, d in data.items():
                    tr = dt.in_period(dt.trades(d, family, params, regime), OLD)
                    trs.append(tr.assign(family=family, version=dt.vname(family, params), regime_filter=regime,
                                         ticker=t))
                    for cname in ("doubled", "stress"):
                        rows.append(dict(family=family, version=dt.vname(family, params),
                                         main=params == dt.MAIN[family], regime=regime, ticker=t, cost=cname,
                                         **share_stats(tr.ret - dt.COSTS[cname])))
    t = pd.DataFrame(rows)
    g = t.groupby(["family", "version", "main", "regime", "cost"])
    s = g.agg(median_pf=("pf", "median"), min_pf=("pf", "min"), tickers_profitable=("pf", lambda x: int((x > 1).sum())),
              trades=("n", "sum"), median_avg_pct=("avg_pct", "median"), worst_dd_pct=("worst_dd_pct", "min"))
    return t, s.reset_index(), pd.concat(trs, ignore_index=True)


def under_share():
    out = []
    for t in dt.TICKERS:
        d = dt.indicators(load_old(t))
        d = d[d.regime != "none"]
        out.append(dict(ticker=t, first=d.day.min(), days=len(d), under_pct=round(100 * (d.regime == "under").mean())))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ #30 on 1993-2005
def old30():
    data = {t: load_old(t) for t in et.TICKERS}
    v = load_csv("data/old/vix_daily_1993_2005.csv").drop_duplicates("day").sort_values("day")
    vix = v.set_index("day").close
    cal = et.calibrate()
    allt = []
    for trig in et.TRIGGERS:
        for wrong in et.WRONG:
            tr = et.run_version(data, vix, cal, trig, wrong)
            allt.append(tr.assign(version=f"{trig}/{wrong}"))
    for kind in "CP":
        for wrong in et.WRONG:
            sigs = {t: et.weekly(data[t], kind) for t in et.TICKERS}
            b = et.run_version(data, vix, cal, None, wrong, sigs=sigs)
            allt.append(b.assign(version=f"weekly-{'bull' if kind == 'C' else 'bear'}/{wrong}"))
    trades = pd.concat(allt, ignore_index=True)
    rows = []
    for ver, g in trades.groupby("version", sort=False):
        row = dict(version=ver, **et.stats(g))
        for cst in ("real", "live"):
            row[f"pf_{cst}"] = et.stats(g, f"pnl_{cst}")["pf"]
        for t in et.TICKERS:
            row[f"pf_{t}"] = et.stats(g[g.ticker == t]).get("pf")
        yrs = pd.to_datetime(g.entry).dt.year
        row["losing_years"] = int(sum(1 for _, gg in g.groupby(yrs) if gg.pnl_doubled.sum() < 0))
        row["years"] = int(yrs.nunique())
        rows.append(row)
    return pd.DataFrame(rows), trades


# ------------------------------------------------------------------ #26 without best trades + bootstrap
def late26(draws=10000, seed=26):
    t = pd.read_csv("results/2026-12-21-c-late-trades.csv")
    t = t[t.timing == "3:30 PM"].copy()
    ok = t.status == "ok"                  # "all 81" = the Dec 21 study's fair row: late price if priced, else close
    t["gross_all"] = np.where(ok, t.credit_late - t.debit_late, t.credit_close - t.debit_close) * 100
    t["gross_ok"] = np.where(ok, t.credit_late - t.debit_late, np.nan) * 100
    rng = np.random.default_rng(seed)
    rows = []
    for (strat, which), g in [((s, w), gg) for s, gg in t.groupby("strat") for w in ("all", "ok")]:
        gross = g[f"gross_{which}"].dropna().to_numpy()
        for cname, leg in (("doubled", 0.06), ("live ($0.16)", 0.16)):
            p = np.sort(gross - 2 * leg * 100)[::-1]

            def pf(x):
                loss = -x[x < 0].sum()
                return round(float(x[x > 0].sum() / loss), 2) if loss else np.inf
            boot = np.array([pf(rng.choice(p, len(p))) for _ in range(draws)])
            rows.append(dict(strategy=strat, trades="all 81" if which == "all" else "priced at 3:30", cost=cname,
                             n=len(p), pf=pf(p), avg=round(p.mean(), 1),
                             pf_wo_best5=pf(p[5:]), pf_wo_best10=pf(p[10:]), avg_wo_best5=round(p[5:].mean(), 1),
                             boot_p5=round(float(np.percentile(boot, 5)), 2),
                             boot_share_pf_below_1=round(float((boot < 1).mean()), 3)))
    return pd.DataFrame(rows)


def main(scratch=None):
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    if scratch:
        save_bars(glob.glob(os.path.join(scratch, "bars", "*")))
    cols = ["test", "cost", "n", "win_pct", "avg", "total", "pf", "worst_dd"]
    a, st, ok, alltr = c2new6()
    print("C2 rules on 6 new ETFs, status:\n", st.to_string(), "\n")
    print(a[a.cost.isin(["real", "doubled", "x3 ($0.09)", "paper"])][cols].to_string(index=False), "\n")
    print("real short-put delta:", ok.short_delta_real.describe().round(3).to_dict(), "\n")
    a.to_csv(f"{OUT}-c2-new6.csv", index=False)
    alltr.to_csv(f"{OUT}-c2-new6-trades.csv", index=False)

    t27, s27, tr27 = old27()
    print(under_share().to_string(index=False), "\n")
    print(s27.to_string(index=False), "\n")
    s27.to_csv(f"{OUT}-downtrend-1993-2005.csv", index=False)
    t27.to_csv(f"{OUT}-downtrend-1993-2005-tickers.csv", index=False)

    r30, tr30 = old30()
    print(r30.to_string(index=False), "\n")
    r30.to_csv(f"{OUT}-e-triggers-1993-2005.csv", index=False)

    l26 = late26()
    print(l26.to_string(index=False))
    l26.to_csv(f"{OUT}-c-late-robust.csv", index=False)
    return a, s27, r30, l26


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
