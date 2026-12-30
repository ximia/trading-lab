"""BACKLOG #32, turn of the month in SHARES as a D part (evening research, Dec 29 2026).

Why: research night #7 (Dec 5, lab/night_tests.py) found the turn of the month works on shares (2017-26 PF 1.34-2.00,
2007-16 1.04-1.26 at 0.01% cost) but fails as put spreads. D wants more every-day share parts. Before any proposal,
check the rule on data it never saw (1993-2005) and see how it fits next to D's live IBS part (2 open, $2,500 each).

Rule family (all fixed before looking at any result), adjusted closes (dividends in), SPY, QQQ, IWM, DIA:
    buy at the close E trading days before the month's last trading day (0 = the last day),
    sell at the close of trading day X of the next month.         E in 1, 2, 3, 4; X in 1, 2, 3, 4, 5 -> 20 versions
    The backlog's rule (fixed in advance, the one a D part would trade): E=2, X=3 (Dec 29 close -> Jan 6 close).

Discipline (CLAUDE.md):
    seen   = entries 2006-2026 (Dec 5 looked at 2007-26 with E 1-3, X 2-4): tune / pick here only
    unseen = entries 1993-2005 (data/old, never used for this rule): SPY from 1993, DIA 1998, QQQ 1999, IWM 2000
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress
    pick   = the version with the highest median PF (4 tickers) on seen data at doubled cost (tie: more trades)
    pass   = on unseen, doubled cost, BOTH the backlog rule and the pick: median PF > 1.1 and 3+ of 4 tickers
             profitable; and more than half of the pick's grid neighbours (E +/-1, X +/-1, diagonals) median PF > 1.0
D part ($ book, D's live IBS rule = IBS < 0.2, sell IBS > 0.8 or after 5 days, both regimes, $2,500 a trade):
    ibs        IBS alone, 2 open (live)
    shared     IBS + TOM (backlog rule) share the 2 open slots; same day: IBS first, then TOM by ticker order
               (SPY, QQQ, IWM, DIA); never two trades on one ticker at once
    spy_extra  IBS (2 open) + TOM on SPY only with its own $2,500 slot (D exposure up to $7,500 on $5,000 virtual)
    split      IBS (2 open) + TOM on all 4 at $625 each (its own $2,500)
    judge      per period (1993-2005, 2006-2016, 2017-2026), doubled cost: total $ and worst $ drawdown of the
               summed P/L by exit day. A D version is a candidate only if the TOM rule passes AND it adds $ vs IBS
               alone in all 3 periods AND its worst $ drawdown is at most 25% deeper than IBS alone's in each

    python -m lab.tom_shares      # prints tables, writes results/2026-12-29-tom-shares*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab import crash_guard as cg
from lab.weekly_robust import share_stats

TICKERS = cg.TICKERS                                    # SPY, QQQ, IWM, DIA
COSTS = {"doubled": 0.0002, "stress": 0.0005}
SEEN = ("2006-2026 (seen)", date(2006, 1, 1), date(2027, 1, 1))
UNSEEN = ("1993-2005 (unseen)", date(1993, 1, 1), date(2006, 1, 1))
SUBS = [("2006-2016", date(2006, 1, 1), date(2017, 1, 1)), ("2017-2026", date(2017, 1, 1), date(2027, 1, 1))]
BOOK_PERIODS = [UNSEEN, SUBS[0], SUBS[1]]
GRID = [(e, x) for e in (1, 2, 3, 4) for x in (1, 2, 3, 4, 5)]
LIVE = (2, 3)
TRADE_USD, MAX_OPEN = 2500, 2


def vname(v):
    return f"E{v[0]} X{v[1]}"


def _ym(days):
    return np.array([t.year * 12 + t.month - 1 for t in days])


def gap_months(d):
    """Month keys (year*12 + month-1) whose trading-day count looks short: a data gap (the two Yahoo files leave
    Dec 5-14 2016 out) would move the 'last day' or 'day X'. The first and last month of the file are partial."""
    c = pd.Series(_ym(d.day)).value_counts().sort_index()
    return {int(k) for k, n in c.iloc[1:-1].items() if n < 15}


def month_gaps(d):
    return [(k // 12, k % 12 + 1) for k in sorted(gap_months(d))]


def tom_trades(d, e, x):
    """One TOM trade per month boundary: (entry_day, exit_day, ret, days)."""
    ym = _ym(d.day)
    adj, days = d.adj.values, d.day.values
    gaps = gap_months(d)
    out = []
    months = np.unique(ym)
    for m0, m1 in zip(months[:-1], months[1:]):
        if m1 != m0 + 1 or m0 in gaps or m1 in gaps:        # skip a turn that touches a data gap (Nov/Dec 2016)
            continue
        a, b = np.flatnonzero(ym == m0), np.flatnonzero(ym == m1)
        if len(a) <= e or len(b) < x:
            continue
        i, j = a[-1 - e], b[x - 1]
        out.append((days[i], days[j], adj[j] / adj[i] - 1, j - i))
    return pd.DataFrame(out, columns=["entry_day", "exit_day", "ret", "days"])


def ibs_trades(d):
    """D's live IBS rule in both regimes (lab.downtrend.trades with regime 'all' would skip the first 200 days)."""
    adj, ibs, n = d.adj.values, d.ibs.values, len(d)
    out, i = [], 0
    while i < n - 1:
        if np.isnan(ibs[i]) or ibs[i] >= 0.2:
            i += 1
            continue
        j = i + 1
        while j < n - 1 and j - i < 5 and not ibs[j] > 0.8:
            j += 1
        out.append((d.day[i], d.day[j], adj[j] / adj[i] - 1, j - i))
        i = j
    return pd.DataFrame(out, columns=["entry_day", "exit_day", "ret", "days"])


def in_per(tr, per):
    return tr[(tr.entry_day >= per[1]) & (tr.entry_day < per[2])]


def grid(data):
    rows, alltr = [], []
    for v in GRID:
        for t, d in data.items():
            tr = tom_trades(d, *v).assign(ticker=t, version=vname(v))
            alltr.append(tr)
            for per in [UNSEEN, SEEN] + SUBS:
                for cname, c in COSTS.items():
                    rows.append(dict(version=vname(v), e=v[0], x=v[1], period=per[0], cost=cname, ticker=t,
                                     **share_stats(in_per(tr, per).ret - c)))
    return pd.DataFrame(rows), pd.concat(alltr, ignore_index=True)


def summary(t):
    g = t.groupby(["version", "e", "x", "period", "cost"])
    return g.agg(median_pf=("pf", "median"), min_pf=("pf", "min"), tickers_profitable=("pf", lambda s: int((s > 1).sum())),
                 trades=("n", "sum"), median_avg_pct=("avg_pct", "median"), worst_dd_pct=("worst_dd_pct", "min")).reset_index()


def choose(s):
    b = s[(s.period == SEEN[0]) & (s.cost == "doubled")]
    return b.sort_values(["median_pf", "trades"], ascending=False).iloc[0][["e", "x"]].astype(int).pipe(tuple)


def neighbours(v):
    return [(e, x) for e in (v[0] - 1, v[0], v[0] + 1) for x in (v[1] - 1, v[1], v[1] + 1)
            if (e, x) != v and (e, x) in GRID]


def verdict(s, pick):
    u = s[(s.period == UNSEEN[0]) & (s.cost == "doubled")].set_index("version")
    seen = s[(s.period == SEEN[0]) & (s.cost == "doubled")].set_index("version")
    near = neighbours(pick)
    near_ok = [n for n in near if u.loc[vname(n)].median_pf > 1.0]
    lines, ok_all = [], True
    for label, v in (("backlog rule", LIVE), ("pick", pick)):
        r = u.loc[vname(v)]
        ok = r.median_pf > 1.1 and r.tickers_profitable >= 3
        ok_all &= bool(ok)
        lines.append(dict(which=label, version=vname(v), seen_median_pf=seen.loc[vname(v)].median_pf,
                          unseen_median_pf=r.median_pf, unseen_min_pf=r.min_pf, tickers_profitable=r.tickers_profitable,
                          unseen_trades=r.trades, unseen_worst_dd=r.worst_dd_pct, ok=ok))
    near_pass = len(near_ok) > len(near) / 2
    return pd.DataFrame(lines), f"{len(near_ok)} of {len(near)}", bool(ok_all and near_pass)


def book(tr_ibs, tr_tom, mode, cost, per):
    """Dollar book by mode (see the docstring). Returns trades taken by part, total $, worst $ drawdown, blocked counts."""
    order = {t: k for k, t in enumerate(TICKERS)}
    ibs = in_per(tr_ibs, per).assign(part="ibs", usd=TRADE_USD)
    tom = in_per(tr_tom, per).assign(part="tom")
    if mode == "spy_extra":
        tom = tom[tom.ticker == "SPY"].assign(usd=TRADE_USD)
    elif mode == "split":
        tom = tom.assign(usd=TRADE_USD / 4)
    else:
        tom = tom.assign(usd=TRADE_USD)
    rows = [ibs] if mode == "ibs" else [ibs, tom]
    g = pd.concat(rows, ignore_index=True)
    g = g.assign(o=g.ticker.map(order), p=(g.part == "tom").astype(int)).sort_values(["entry_day", "p", "o"])
    taken, slots, own, held = [], [], [], {}
    blocked = {"tom_cap": 0, "tom_ticker": 0, "ibs_cap": 0, "ibs_ticker": 0}
    for r in g.itertuples():
        slots = [s for s in slots if s[0] > r.entry_day]
        own = [s for s in own if s[0] > r.entry_day]
        busy = {s[1] for s in slots} | {s[1] for s in own}
        if r.ticker in busy:
            blocked[f"{r.part}_ticker"] += 1
            continue
        if r.part == "ibs" or mode == "shared":
            if len(slots) >= MAX_OPEN:
                blocked[f"{r.part}_cap"] += 1
                continue
            slots.append((r.exit_day, r.ticker))
        else:
            own.append((r.exit_day, r.ticker))
        taken.append((r.exit_day, r.part, r.usd * (r.ret - cost)))
    tk = pd.DataFrame(taken, columns=["exit_day", "part", "pnl"]).sort_values("exit_day", kind="stable")
    eq = tk.pnl.cumsum().values
    dd = (eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min() if len(eq) else 0.0
    by = tk.groupby("part").pnl
    w, l = tk.pnl[tk.pnl > 0].sum(), -tk.pnl[tk.pnl <= 0].sum()
    return dict(mode=mode, period=per[0], cost="doubled" if cost == COSTS["doubled"] else "stress",
                ibs_trades=int((tk.part == "ibs").sum()), tom_trades=int((tk.part == "tom").sum()),
                ibs_usd=round(by.sum().get("ibs", 0.0), 2), tom_usd=round(by.sum().get("tom", 0.0), 2),
                total_usd=round(eq[-1], 2) if len(eq) else 0.0, pf=round(w / l, 2) if l > 0 else np.inf,
                worst_dd_usd=round(min(dd, 0.0), 2), **{f"blocked_{k}": v for k, v in blocked.items()})


def books(data):
    ibs = pd.concat([ibs_trades(d).assign(ticker=t) for t, d in data.items()], ignore_index=True)
    tom = pd.concat([tom_trades(d, *LIVE).assign(ticker=t) for t, d in data.items()], ignore_index=True)
    out = [book(ibs, tom, m, c, per) for per in BOOK_PERIODS for c in COSTS.values()
           for m in ("ibs", "shared", "spy_extra", "split")]
    return pd.DataFrame(out), ibs, tom


def book_verdict(b, tom_pass):
    d = b[b.cost == "doubled"]
    lines = []
    for m in ("shared", "spy_extra", "split"):
        adds, dd_ok = [], []
        for per in BOOK_PERIODS:
            x = d[(d["mode"] == m) & (d.period == per[0])].iloc[0]
            base = d[(d["mode"] == "ibs") & (d.period == per[0])].iloc[0]
            adds.append(x.total_usd > base.total_usd)
            dd_ok.append(x.worst_dd_usd >= 1.25 * base.worst_dd_usd)
        lines.append(dict(mode=m, adds_usd_all_3=all(adds), adds_in=f"{sum(adds)} of 3", dd_ok_all_3=all(dd_ok),
                          dd_ok_in=f"{sum(dd_ok)} of 3", candidate=bool(tom_pass and all(adds) and all(dd_ok))))
    return pd.DataFrame(lines)


def by_year(tom, cost):
    t = tom.assign(year=[x.year for x in tom.entry_day], net=tom.ret - cost)
    y = t.groupby(["ticker", "year"]).net.sum().unstack(0)
    return y


def luck(data, per, cost, draws=2000, seed=29):
    """ADDED AFTER THE FIRST RUN (a skeptic's check, it can only weaken the result): the backlog rule's trades vs
    the same number of trades with the same holding days on RANDOM entry days in the same period (the market's
    drift alone). p = share of random draws whose PF is at least the rule's PF."""
    rng = np.random.default_rng(seed)
    rows = []
    for t, d in data.items():
        tr = in_per(tom_trades(d, *LIVE), per)
        if not len(tr):
            continue
        idx = np.flatnonzero((d.day >= per[1]) & (d.day < per[2]))
        adj, hold = d.adj.values, tr.days.values
        rule_pf = share_stats(tr.ret - cost)["pf"]
        pfs = np.empty(draws)
        for k in range(draws):
            i = rng.choice(idx[: len(idx) - hold.max() - 1], size=len(hold))
            r = adj[i + hold] / adj[i] - 1 - cost
            w, l = r[r > 0].sum(), -r[r <= 0].sum()
            pfs[k] = w / l if l > 0 else np.inf
        rows.append(dict(ticker=t, period=per[0], trades=len(tr), rule_pf=rule_pf,
                         random_median_pf=round(float(np.median(pfs)), 2), p_luck=round(float((pfs >= rule_pf).mean()), 3)))
    return pd.DataFrame(rows)


def december(tom, cost):
    """Context only (E holds a SPY call spread over this turn): the Dec -> Jan trades of the backlog rule."""
    t = tom[[x.month == 12 for x in tom.entry_day]]
    return t.groupby("ticker").apply(lambda g: pd.Series(share_stats(g.ret - cost)))


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    data = cg.load_all()
    for t, d in data.items():
        print(f"{t}: {d.day.min()} to {d.day.max()}, {len(d)} days; short months (data gaps): {month_gaps(d)}")
    t, trs = grid(data)
    s = summary(t)
    t.to_csv("results/2026-12-29-tom-shares-tickers.csv", index=False)
    s.to_csv("results/2026-12-29-tom-shares-summary.csv", index=False)
    cols = ["version", "median_pf", "min_pf", "tickers_profitable", "trades", "median_avg_pct", "worst_dd_pct"]
    for per in (SEEN, UNSEEN) + tuple(SUBS):
        print(f"\n{per[0]}, doubled cost (0.02%):")
        print(s[(s.period == per[0]) & (s.cost == "doubled")][cols].to_string(index=False))
    pick = choose(s)
    print("\nPicked on seen data:", vname(pick))
    v, near, tom_pass = verdict(s, pick)
    print(v.to_string(index=False))
    print(f"Pick's neighbours profitable on unseen (median PF > 1.0): {near}")
    print("TOM signal verdict:", "PASS" if tom_pass else "FAIL")
    print("\nStress cost 0.05%, unseen:")
    print(s[(s.period == UNSEEN[0]) & (s.cost == "stress")][cols].to_string(index=False))
    lv = t[(t.version == vname(LIVE)) & (t.cost == "doubled")]
    print("\nBacklog rule by ticker, doubled cost:")
    print(lv[["ticker", "period", "n", "win_pct", "avg_pct", "pf", "total_pct", "worst_dd_pct"]].to_string(index=False))
    b, ibs, tom = books(data)
    b.to_csv("results/2026-12-29-tom-shares-books.csv", index=False)
    print("\nD $ books ($2,500 a trade), doubled and stress cost:")
    print(b.to_string(index=False))
    bv = book_verdict(b, tom_pass)
    print("\nD part verdict:\n", bv.to_string(index=False))
    y = by_year(tom, COSTS["doubled"])
    y.to_csv("results/2026-12-29-tom-shares-years.csv")
    print("\nBacklog rule, net return by year (sum of 12 trades), doubled cost; years profitable per ticker:")
    print((y > 0).sum().to_string(), "of", y.notna().sum().to_string())
    print(y.tail(10).round(4).to_string())
    lk = pd.concat([luck(data, per, COSTS["doubled"]) for per in BOOK_PERIODS], ignore_index=True)
    lk.to_csv("results/2026-12-29-tom-shares-luck.csv", index=False)
    print("\nLuck check (added after the first run): backlog rule vs random entry days, same holds, doubled cost:")
    print(lk.to_string(index=False))
    print("\nContext: Dec -> Jan trades of the backlog rule, doubled cost:")
    print(december(tom, COSTS["doubled"]).to_string())
    return s, v, b, bv


if __name__ == "__main__":
    main()
