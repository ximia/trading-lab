"""BACKLOG #35, an oil-shock guard for D's live IBS share part (evening research, Jan 1 2027, market closed).

Why: the US and Israel resumed strikes on Iran on Jan 1 2027; WTI rose 5.9% to $80.87 on Dec 31 and 41% in 2026.
Every open lab trade is long an index dip (B/D put credit spreads, D's IBS shares). Question: do index dip-buys do
worse right after oil has spiked? If they do, D could skip new IBS entries while oil is spiking (a rule change: C
approves). If they do better, the evidence says keep buying dips through the oil news.

Base rule (D's live IBS rule, unchanged; the exact day-by-day book of lab.ibs_guard.simulate "live"): IBS < 0.2 buys
at the close, sells at the first close with IBS > 0.8 or after 5 trading days; SPY, QQQ, IWM, DIA; $2,500 a trade;
at most 2 open; same-day entries in the live ticker order; returns from adjusted closes. The guard only blocks new
entries (via simulate's "randpause" hook: a blocked ticker-day takes no entry; exits are untouched).

Oil flag (fixed before any result): WTI front-month futures (Yahoo CL=F, data/futures/cl_daily.csv, from Aug 31 2000)
on the LAST oil close BEFORE the entry day (known before the trader runs: no look-ahead) is up more than X% versus the
oil close N oil trading days before that. A window with any close <= $1 (Apr 2020 negative prices) gives no flag.

Versions (all fixed before looking at any result): 10
    live         no guard
    oil N/X      skip a new IBS entry when the oil flag is on;  N in 5, 10, 20 trading days  x  X in 5, 10, 15 %   (9)

Discipline (CLAUDE.md):
    data   = lab.ibs_guard.load() (data/old + data/, cut at END = 2026-12-31) + data/futures/cl_daily.csv
    build  = entries 2000-10-02 .. 2016-12-31 (oil data needs ~21 closes of warm-up; same start for every version)
    unseen = entries 2017-01-01 .. 2026-12-31
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress (reported)
    book   = lab.ibs_guard.book_stats: trades, total $, PF ($), avg $, worst realized $ drawdown, score = total $ /
             |worst realized $ drawdown|
    pick   = among the 9 oil versions, on build at doubled cost: highest score (tie: higher total $)
    pass   = all of:
             1. build: the pick's score beats live's
             2. unseen: the pick's PF > 1.1, score > live's, and total $ >= 85% of live's (the guard must be cheap)
             3. nearby: more than half of the other 8 oil versions also have build score > live's AND unseen
                score > live's
             4. the effect is real: the live trades the pick's flag would have blocked (live book, entry on a flag
                day) have a lower average $ than the live trades on no-flag days, on build AND on unseen
    seen   = not fully fresh: D's IBS book on 1993-2026 was looked at in #31-#34. Oil was never used by the lab.
Context (not part of pass/fail): live IBS trades split by the oil flag for every N/X (count, avg $, PF) in both
periods; C's classic signal in shares (RSI(2) < 10 above the 200-day, exit at the first close over the 5-day average
or 10 days, lab.downtrend.trades) split the same way with N=10/X=10; whether the flag is on tonight.

    python -m lab.oil_guard      # prints tables, writes results/2027-01-01-oil-guard*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab import downtrend as dt
from lab import ibs_guard as ig
from lab.data import load_csv

OIL_FILE = "data/futures/cl_daily.csv"
COSTS = ig.COSTS
BUILD = ("2000-10 to 2016 (build)", date(2000, 10, 2), date(2017, 1, 1))
UNSEEN = ("2017-2026 (unseen)", date(2017, 1, 1), date(2027, 1, 1))
GRID = [(n, x) for n in (5, 10, 20) for x in (5, 10, 15)]
VERSIONS = [("live", None)] + [("oil", p) for p in GRID]
OUT = "results/2027-01-01-oil-guard"


def vname(kind, p):
    return "live" if kind == "live" else f"oil {p[0]}d/{p[1]}%"


def load_oil():
    o = load_csv(OIL_FILE).drop_duplicates("day", keep="last").sort_values("day").reset_index(drop=True)
    return o[["day", "close"]]


def oil_flags(oil, n, x):
    """Series indexed by oil day: True when that day's close is up more than x% vs n oil closes earlier."""
    c = oil.close.values
    flag = np.zeros(len(c), dtype=bool)
    for k in range(n, len(c)):
        w = c[k - n:k + 1]
        if np.all(w > 1.0):
            flag[k] = c[k] / c[k - n] - 1 > x / 100
    return pd.Series(flag, index=pd.to_datetime(oil.day))


def flag_on_days(flags, days):
    """For each ticker day, the flag of the last oil close strictly BEFORE that day (False before oil data)."""
    f = flags.copy()
    f.index = f.index + pd.Timedelta(days=1)            # a close on day k is usable from day k+1 on
    s = f.reindex(f.index.union(pd.to_datetime(days))).ffill()
    return s.reindex(pd.to_datetime(days)).fillna(False).astype(bool).values


def blocked_for(data, oil, n, x):
    fl = oil_flags(oil, n, x)
    return {t: flag_on_days(fl, d.day) for t, d in data.items()}


def run(data, oil):
    rows, alltr = [], []
    for kind, p in VERSIONS:
        v = vname(kind, p)
        blocked = None if kind == "live" else blocked_for(data, oil, *p)
        for cname, c in COSTS.items():
            tr, eq = (ig.simulate(data, "live", None, c) if kind == "live"
                      else ig.simulate(data, "randpause", blocked, c))
            if cname == "doubled":
                alltr.append(tr.assign(version=v))
            for per in (BUILD, UNSEEN):
                rows.append(dict(version=v, kind=kind, period=per[0], cost=cname, **ig.book_stats(tr, eq, per)))
    return pd.DataFrame(rows), pd.concat(alltr, ignore_index=True)


def split_live(data, oil, live_tr):
    """Live IBS trades split by the oil flag on their entry day, for every N/X, in both periods."""
    rows = []
    for n, x in GRID:
        fl = oil_flags(oil, n, x)
        on = {}
        for t, d in data.items():
            on[t] = dict(zip(d.day, flag_on_days(fl, d.day)))
        f = np.array([on[r.ticker][r.entry_day] for r in live_tr.itertuples()])
        for per in (BUILD, UNSEEN):
            m = (live_tr.entry_day >= per[1]).values & (live_tr.entry_day < per[2]).values
            for lab_, sel in (("flag", m & f), ("no flag", m & ~f)):
                t = live_tr[sel]
                w, l_ = t.pnl[t.pnl > 0].sum(), -t.pnl[t.pnl <= 0].sum()
                rows.append(dict(setting=f"{n}d/{x}%", period=per[0], group=lab_, trades=len(t),
                                 avg_usd=round(t.pnl.mean(), 2) if len(t) else np.nan,
                                 pf=round(w / l_, 2) if l_ > 0 else np.nan, total_usd=round(t.pnl.sum(), 2)))
    return pd.DataFrame(rows)


def c_classic_split(data, oil, n=10, x=10, cost=0.0002):
    """Context: C's classic signal in shares ($2,500 a trade, every signal, no cap) split by the oil flag."""
    fl = oil_flags(oil, n, x)
    rows = []
    for t, d in data.items():
        tr = dt.trades(d, "rsi", (10, 10), "above")
        on = dict(zip(d.day, flag_on_days(fl, d.day)))
        tr["flag"] = [on[e] for e in tr.entry_day]
        tr["pnl"] = 2500 * (tr.ret - cost)
        rows.append(tr.assign(ticker=t))
    tr = pd.concat(rows, ignore_index=True)
    out = []
    for per in (BUILD, UNSEEN):
        m = (tr.entry_day >= per[1]) & (tr.entry_day < per[2])
        for lab_, sel in (("flag", m & tr.flag), ("no flag", m & ~tr.flag)):
            t = tr[sel]
            w, l_ = t.pnl[t.pnl > 0].sum(), -t.pnl[t.pnl <= 0].sum()
            out.append(dict(period=per[0], group=lab_, trades=len(t), avg_usd=round(t.pnl.mean(), 2) if len(t) else np.nan,
                            pf=round(w / l_, 2) if l_ > 0 else np.nan))
    return pd.DataFrame(out)


def choose(s):
    b = s[(s.period == BUILD[0]) & (s.cost == "doubled") & (s.kind == "oil")]
    return b.sort_values(["score", "total_usd"], ascending=[False, False]).version.iloc[0]


def verdict(s, sp, pick):
    d = s[s.cost == "doubled"].set_index(["version", "period"])
    g = lambda v, per, col: d.loc[(v, per), col]
    B, U = BUILD[0], UNSEEN[0]
    lines = []
    c1 = g(pick, B, "score") > g("live", B, "score")
    lines.append(f"1. build score {g(pick, B, 'score'):.2f} vs live {g('live', B, 'score'):.2f}: {'yes' if c1 else 'NO'}")
    lu = g("live", U, "total_usd")
    c2 = (g(pick, U, "pf") > 1.1 and g(pick, U, "score") > g("live", U, "score")
          and g(pick, U, "total_usd") >= 0.85 * lu)
    lines.append(f"2. unseen PF {g(pick, U, 'pf'):.2f}, score {g(pick, U, 'score'):.2f} vs live "
                 f"{g('live', U, 'score'):.2f}, total ${g(pick, U, 'total_usd'):,.0f} vs live ${lu:,.0f} "
                 f"({100 * g(pick, U, 'total_usd') / lu:.0f}%): {'yes' if c2 else 'NO'}")
    near = [vname("oil", p) for p in GRID if vname("oil", p) != pick]
    good = [v for v in near if g(v, B, "score") > g("live", B, "score") and g(v, U, "score") > g("live", U, "score")]
    c3 = len(good) > len(near) / 2
    lines.append(f"3. nearby {len(good)} of {len(near)} ({', '.join(good) or 'none'}): {'yes' if c3 else 'NO'}")
    setting = pick.split(" ")[1]
    q = sp[sp.setting == setting].set_index(["period", "group"])
    c4 = all(q.loc[(per, "flag"), "avg_usd"] < q.loc[(per, "no flag"), "avg_usd"] for per in (B, U))
    lines.append("4. blocked live trades worse: " + "; ".join(
        f"{per} flag ${q.loc[(per, 'flag'), 'avg_usd']:.2f} ({q.loc[(per, 'flag'), 'trades']}) vs no flag "
        f"${q.loc[(per, 'no flag'), 'avg_usd']:.2f} ({q.loc[(per, 'no flag'), 'trades']})" for per in (B, U))
        + f": {'yes' if c4 else 'NO'}")
    ok = c1 and c2 and c3 and c4
    lines.append(f"VERDICT: {'PASS (candidate)' if ok else 'FAIL'} for {pick}")
    return ok, lines


def tonight(oil):
    c = oil.close.values
    out = {"last oil day": str(oil.day.iloc[-1]), "WTI close": round(float(c[-1]), 2)}
    for n in (5, 10, 20):
        out[f"vs {n} closes before"] = f"{100 * (c[-1] / c[-1 - n] - 1):+.1f}%"
    return out


def main():
    data, oil = ig.load(), load_oil()
    s, alltr = run(data, oil)
    pick = choose(s)
    live_tr = alltr[alltr.version == "live"].drop(columns="version")
    sp = split_live(data, oil, live_tr)
    ok, lines = verdict(s, sp, pick)
    cols = ["version", "trades", "total_usd", "pf", "avg_usd", "worst_dd_usd", "mtm_dd_usd", "score"]
    for per in (BUILD, UNSEEN):
        for cname, c in COSTS.items():
            print(f"\n## {per[0]} ({cname} cost {100 * c:.2f}%)")
            print(s[(s.period == per[0]) & (s.cost == cname)][cols].to_string(index=False))
    print(f"\nPick on build: {pick}")
    print("\n".join(lines))
    print("\n## Live IBS trades split by the oil flag (doubled cost)\n" + sp.to_string(index=False))
    cc = c_classic_split(ig.load(), oil)
    print("\n## Context: C's classic signal in shares, split by oil 10d/10%\n" + cc.to_string(index=False))
    tn = tonight(oil)
    print("\n## Tonight\n" + "\n".join(f"{a}: {b}" for a, b in tn.items()))
    s.to_csv(f"{OUT}-summary.csv", index=False)
    sp.to_csv(f"{OUT}-split.csv", index=False)
    cc.to_csv(f"{OUT}-c-classic.csv", index=False)
    return s, sp, cc, pick, ok, lines, tn


if __name__ == "__main__":
    main()
