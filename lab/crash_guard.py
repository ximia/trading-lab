"""BACKLOG #31, crash guard for the downtrend share dips (evening research, Dec 28 2026).

Why: #27 (downtrend mode) passed in shares and was confirmed on 1993-2005, but in the 2000-02 crash QQQ's dips under
the 200-day kept failing: one ticker traded alone, fully invested, fell 30-55% before it recovered. #29 (a D share part
buying C's RSI(2) signal under the 200-day) waits on a guard that cuts that drawdown and keeps most of the profit.

Two base rules, entries only when the entry day's close is UNDER its 200-day average (as in #27), buy at the close,
one trade per ticker at a time, adjusted closes (dividends in):
    rsi   C's classic signal, the one #29 proposes: RSI(2) < 10; sell at the first close above the 5-day average or
          after 10 trading days
    ibs   D's live IBS rule (it already trades under the 200-day): IBS < 0.2; sell at the first close with IBS > 0.8
          or after 5 trading days
Guards (10, plus "none"), all fixed before looking at any result:
    depth X     skip a new entry when the close is more than X% under its 200-day         X in 10, 15, 20
    streak K/N  after K losing trades in a row on that ticker, skip new entries for N trading days
                                                                                          K in 2, 3; N in 10, 20
    stop S      sell at the close on the first day the close is S% or more under the entry price (the daily script
                runs near the close, so the stop is close-based; a gap can lose more than S)  S in 3, 5, 8
Versions tried: 2 base rules x 11 = 22.

Discipline (CLAUDE.md):
    build  = entries 1993-2016 (data/old 1993-2005 + 2006-2016, chained by daily returns): SPY from 1993, DIA 1998,
             QQQ 1999 (so the 2000-02 crash is in), IWM 2000; the 200-day needs ~10 months to start
    unseen = entries 2017-2026 (data/ files)
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress
    score  = per ticker: profit factor and the worst drawdown of that ticker traded alone, fully invested, compounding
             (the #27 / weekly Dec 26 measure); plus a $ view: $2,500 a trade, all 4 tickers, at most 2 open (D's IBS cap),
             worst drawdown of the summed P/L in dollars
    pick   = per base rule, among the 10 guards: those whose build median PF (4 tickers) is at least 90% of no guard's;
             of those, the one with the smallest worst single-ticker drawdown on build (tie: higher median PF)
    pass   = the pick on unseen data, doubled cost: median PF > 1.1, 3+ of 4 tickers profitable, worst single-ticker
             drawdown smaller than no guard's (unseen), and most (more than half) of the other settings of the same
             guard type also profitable unseen (median PF > 1.0) and also cutting the build drawdown vs no guard

    python -m lab.crash_guard     # prints tables, writes results/2026-12-28-crash-guard*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab import downtrend as dt
from lab.data import load_csv
from lab.weekly_robust import share_stats

TICKERS = dt.TICKERS
COSTS = {"doubled": 0.0002, "stress": 0.0005}
BUILD = ("1993-2016 (build)", date(1993, 1, 1), date(2017, 1, 1))
UNSEEN = ("2017-2026 (unseen)", date(2017, 1, 1), date(2027, 1, 1))
SUBS = [("2000-2002 (dot-com crash)", date(2000, 1, 1), date(2003, 1, 1)),
        ("2007-2009 (financial crisis)", date(2007, 7, 1), date(2009, 7, 1)),
        ("2020 (covid)", date(2020, 1, 1), date(2021, 1, 1)),
        ("2022 (bear market)", date(2022, 1, 1), date(2023, 1, 1))]
BASE = {"rsi": (10, 10), "ibs": (0.2, 5)}
GUARDS = ([("none", None)]
          + [("depth", x) for x in (10, 15, 20)]
          + [("streak", (k, n)) for k in (2, 3) for n in (10, 20)]
          + [("stop", s) for s in (3, 5, 8)])
TRADE_USD, MAX_OPEN = 2500, 2


def gname(kind, p):
    if kind == "none":
        return "none"
    if kind == "depth":
        return f"depth {p}%"
    if kind == "streak":
        return f"streak {p[0]} losses / {p[1]}d pause"
    return f"stop {p}%"


def chain(frames):
    """Chain several Yahoo daily files into one frame; the adjusted series is rebuilt from daily returns."""
    d = frames[0].copy()
    d["adjclose"] = d.adjclose
    for nxt in frames[1:]:
        d = dt.stitch(d, nxt)
        d["adjclose"] = d["adj"]
    if "adj" not in d:
        d["adj"] = d.adjclose
    return d.reset_index(drop=True)


def load_all():
    data = {}
    for t in TICKERS:
        files = [f"data/old/{t.lower()}_daily_1993_2005.csv", f"data/old/{t.lower()}_daily_2006_2016.csv",
                 f"data/{t.lower()}_daily.csv"]
        frames = [load_csv(f).drop_duplicates("day").sort_values("day").reset_index(drop=True) for f in files]
        data[t] = dt.indicators(chain(frames))
    return data


def trades(d, family, kind, p):
    """Non-overlapping 'under the 200-day' trades for one ticker with one guard."""
    adj, n = d.adj.values, len(d)
    rsi, sma5, sma200, ibs, reg = d.rsi2.values, d.sma5.values, d.sma200.values, d.ibs.values, d.regime.values
    th, hold = BASE[family]
    out, i, losses, pause_until = [], 0, 0, -1
    while i < n - 1:
        x = rsi[i] if family == "rsi" else ibs[i]
        sig = (not np.isnan(x)) and x < th and reg[i] == "under"
        if sig and kind == "depth" and adj[i] / sma200[i] - 1 < -p / 100:
            sig = False
        if sig and kind == "streak" and i <= pause_until:
            sig = False
        if not sig:
            i += 1
            continue
        j, why = i + 1, "time"
        while j < n - 1:
            if kind == "stop" and adj[j] <= adj[i] * (1 - p / 100):
                why = "stop"
                break
            if (adj[j] > sma5[j]) if family == "rsi" else (ibs[j] > 0.8):
                why = "rule"
                break
            if j - i >= hold:
                break
            j += 1
        r = adj[j] / adj[i] - 1
        out.append((d.day[i], d.day[j], r, j - i, why, round(100 * (adj[i] / sma200[i] - 1), 1)))
        if kind == "streak":
            losses = losses + 1 if r - COSTS["doubled"] <= 0 else 0
            if losses >= p[0]:
                pause_until, losses = j + p[1], 0
        i = j
    return pd.DataFrame(out, columns=["entry_day", "exit_day", "ret", "days", "exit", "vs200_pct"])


def in_per(tr, per):
    return tr[(tr.entry_day >= per[1]) & (tr.entry_day < per[2])]


def dollar_book(trs, cost):
    """$2,500 a trade across all 4 tickers, at most 2 open (first come, first served by entry day, ticker order):
    returns (trades taken, total $, worst $ drawdown of the summed P/L by exit day)."""
    if not len(trs):
        return 0, 0.0, 0.0
    order = {t: k for k, t in enumerate(TICKERS)}
    g = trs.assign(o=trs.ticker.map(order)).sort_values(["entry_day", "o"])
    taken, open_exits = [], []
    for r in g.itertuples():
        open_exits = [e for e in open_exits if e > r.entry_day]
        if len(open_exits) >= MAX_OPEN:
            continue
        open_exits.append(r.exit_day)
        taken.append((r.exit_day, TRADE_USD * (r.ret - cost)))
    tk = pd.DataFrame(taken, columns=["exit_day", "pnl"]).sort_values("exit_day")
    eq = tk.pnl.cumsum().values
    dd = (eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min()
    return len(tk), round(eq[-1], 2), round(min(dd, 0.0), 2)


def run(data):
    rows, books, alltr = [], [], []
    for family in BASE:
        for kind, p in GUARDS:
            g = gname(kind, p)
            per_t = {t: trades(d, family, kind, p).assign(ticker=t) for t, d in data.items()}
            trs = pd.concat(per_t.values(), ignore_index=True)
            alltr.append(trs.assign(family=family, guard=g))
            for per in [BUILD, UNSEEN] + SUBS:
                for cname, c in COSTS.items():
                    for t in TICKERS:
                        tt = in_per(per_t[t], per)
                        rows.append(dict(family=family, guard=g, kind=kind, period=per[0], cost=cname, ticker=t,
                                         **share_stats(tt.ret - c)))
                    n, tot, dd = dollar_book(in_per(trs, per), c)
                    books.append(dict(family=family, guard=g, kind=kind, period=per[0], cost=cname,
                                      book_trades=n, book_total_usd=tot, book_worst_dd_usd=dd))
    return pd.DataFrame(rows), pd.DataFrame(books), pd.concat(alltr, ignore_index=True)


def summary(t, b):
    g = t.groupby(["family", "guard", "kind", "period", "cost"])
    s = g.agg(median_pf=("pf", "median"), min_pf=("pf", "min"),
              tickers_profitable=("pf", lambda x: int((x > 1).sum())), trades=("n", "sum"),
              worst_dd_pct=("worst_dd_pct", "min"), median_dd_pct=("worst_dd_pct", "median")).reset_index()
    return s.merge(b, on=["family", "guard", "kind", "period", "cost"])


def choose(s):
    picks = {}
    for family in BASE:
        b = s[(s.family == family) & (s.period == BUILD[0]) & (s.cost == "doubled")]
        base_pf = b[b.guard == "none"].median_pf.iloc[0]
        ok = b[(b.guard != "none") & (b.median_pf >= 0.9 * base_pf)]
        picks[family] = ok.sort_values(["worst_dd_pct", "median_pf"], ascending=[False, False]).guard.iloc[0]
    return picks


def verdict(s, picks):
    lines = []
    for family, pick in picks.items():
        u = s[(s.family == family) & (s.period == UNSEEN[0]) & (s.cost == "doubled")].set_index("guard")
        bld = s[(s.family == family) & (s.period == BUILD[0]) & (s.cost == "doubled")].set_index("guard")
        row, none_u = u.loc[pick], u.loc["none"]
        kind = row.kind
        near = [g for g in u.index if u.loc[g].kind == kind and g != pick]
        near_ok = [g for g in near if u.loc[g].median_pf > 1.0 and bld.loc[g].worst_dd_pct > bld.loc["none"].worst_dd_pct]
        ok = (row.median_pf > 1.1 and row.tickers_profitable >= 3 and row.worst_dd_pct > none_u.worst_dd_pct
              and len(near_ok) > len(near) / 2)
        lines.append(dict(family=family, pick=pick, build_median_pf=bld.loc[pick].median_pf,
                          build_none_pf=bld.loc["none"].median_pf, build_worst_dd=bld.loc[pick].worst_dd_pct,
                          build_none_dd=bld.loc["none"].worst_dd_pct, unseen_median_pf=row.median_pf,
                          unseen_none_pf=none_u.median_pf, tickers_profitable=row.tickers_profitable,
                          unseen_worst_dd=row.worst_dd_pct, unseen_none_dd=none_u.worst_dd_pct,
                          nearby_ok=f"{len(near_ok)} of {len(near)}", verdict="PASS" if ok else "FAIL"))
    return pd.DataFrame(lines)


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    data = load_all()
    for t, d in data.items():
        x = d[d.regime != "none"]
        print(f"{t}: {x.day.min()} to {x.day.max()}, {len(x)} days with a 200-day, under it {100 * (x.regime == 'under').mean():.0f}%")
    t, b, trs = run(data)
    s = summary(t, b)
    t.to_csv("results/2026-12-28-crash-guard-tickers.csv", index=False)
    s.to_csv("results/2026-12-28-crash-guard-summary.csv", index=False)
    trs.to_csv("results/2026-12-28-crash-guard-trades.csv.gz", index=False)
    cols = ["family", "guard", "median_pf", "min_pf", "tickers_profitable", "trades", "worst_dd_pct", "median_dd_pct",
            "book_trades", "book_total_usd", "book_worst_dd_usd"]
    for per in (BUILD, UNSEEN):
        print(f"\n{per[0]}, doubled cost (0.02%):")
        print(s[(s.period == per[0]) & (s.cost == "doubled")][cols].to_string(index=False))
    picks = choose(s)
    print("\nPicked on build:", picks)
    v = verdict(s, picks)
    print("\nVerdict:\n", v.to_string(index=False))
    print("\nStress cost 0.05%, unseen:")
    print(s[(s.period == UNSEEN[0]) & (s.cost == "stress")][cols].to_string(index=False))
    for per in SUBS:
        print(f"\n{per[0]}, doubled cost:")
        print(s[(s.period == per[0]) & (s.cost == "doubled")][cols].to_string(index=False))
    qqq = t[(t.ticker == "QQQ") & (t.cost == "doubled") & t.period.isin([BUILD[0], UNSEEN[0], SUBS[0][0]])]
    print("\nQQQ alone, doubled cost:")
    print(qqq[["family", "guard", "period", "n", "win_pct", "avg_pct", "pf", "total_pct", "worst_dd_pct"]].to_string(index=False))
    return t, s, trs, picks, v


if __name__ == "__main__":
    main()
