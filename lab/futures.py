"""BACKLOG #12 (evening research, Dec 16 2026): micro futures versions of the lab's winners, for C's prop account.

The winners (IBS dip, RSI(2) classic, turn of the month, overnight after a down day) all hold past the close. C's prop
account (LucidFlex 25K) must be flat by 4:45 PM ET, but may trade from the 6:00 PM ET reopen. So two ways to trade them:

    swing      buy the futures at the 4 PM close of the signal day, sell at the close the rule exits. NOT allowed in
               the prop account (own account only)
    sessions   prop-legal: while the rule says "be long", buy each session's 6 PM ET open, sell at that session's
               4 PM ET settlement. Pays costs every session and misses 4 PM -> 6 PM (and Friday -> Sunday 6 PM)
    first      prop-legal: only the first session after the signal

Signals come from the matching ETF's cash-session daily bars (SPY -> MES, QQQ -> MNQ, IWM -> M2K, DIA -> MYM), known at
the 4 PM close. Prices come from Yahoo's continuous daily futures bars (open = 6 PM ET the evening before, close =
settlement; checked against hourly bars). Returns in % are turned into dollars at TODAY's index level for 1 micro.

Contract rolls: Yahoo switches contract on the third Friday of Mar/Jun/Sep/Dec or the Monday after, which puts a fake
jump (up to +2.8%) into that bar. Sessions from the Thursday before to the Tuesday after are left out of session trades;
swing trades use the ETF's own return on those days.

Versions, fixed before looking (10): ibs / classic / tom x swing / sessions / first, plus down x first.
Discipline: choose on 2007-2016 (ES, NQ, YM; median profit factor at doubled cost, separately for prop-legal and swing),
check on 2017-2026 (ES, NQ, RTY, YM). Pass = median PF > 1.1 at doubled cost, 3+ of 4 markets profitable, most nearby
settings profitable AND better than simply being long every session (index futures drift up: beating zero is not enough).
Warning: the signals themselves were already studied on ETF shares up to 2026, so only the futures execution is unseen.

    python -m lab.futures        # prints tables, writes results/2026-12-16-futures*.csv
"""
import datetime as dt
import os

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.rsi2 import indicators
from lab.weekly_robust import share_stats

MARKETS = {  # future: (ETF, micro, dollars per point, round-trip cost in dollars for 1 micro)
    "ES": ("SPY", "MES", 5.0, 3.50),   # $1.00 commission + 1 tick ($1.25) each way
    "NQ": ("QQQ", "MNQ", 2.0, 3.00),   # $1.00 + 2 ticks ($0.50) each way
    "RTY": ("IWM", "M2K", 5.0, 2.00),  # $1.00 + 1 tick ($0.50) each way
    "YM": ("DIA", "MYM", 0.5, 2.00),   # $1.00 + 1 tick ($0.50) each way
}
OLD = ("2007-2016 (older, build)", dt.date(2007, 1, 1), dt.date(2017, 1, 1), ("ES", "NQ", "YM"))
NEW = ("2017-2026 (newer, unseen)", dt.date(2017, 1, 1), dt.date(2027, 1, 1), ("ES", "NQ", "RTY", "YM"))
MAIN = {"ibs": (0.2, 0.8, 5), "classic": (10, 5, 10), "tom": (2, 3), "down": ()}
PROP = [("ibs", "sessions"), ("ibs", "first"), ("classic", "sessions"), ("classic", "first"), ("tom", "sessions"),
        ("tom", "first"), ("down", "first")]
SWING = [("ibs", "swing"), ("classic", "swing"), ("tom", "swing")]
NEARBY = {"ibs": [(lo, 0.8, h) for lo in (0.1, 0.2, 0.3) for h in (3, 5, 7)],
          "classic": [(r, s, 10) for r in (5, 10, 15) for s in (3, 5, 8)],
          "tom": [(e, x) for e in (1, 2, 3) for x in (2, 3, 4)],
          "down": [()]}


# ---------------------------------------------------------------- data
def third_friday(y, m):
    d = dt.date(y, m, 1)
    return d + dt.timedelta((4 - d.weekday()) % 7 + 14)


def in_roll(day):
    """True from the Thursday before to the Tuesday after the third Friday of Mar/Jun/Sep/Dec."""
    return day.month in (3, 6, 9, 12) and -1 <= (day - third_friday(day.year, day.month)).days <= 4


def load_etf(ticker):
    parts = [load_csv(p) for p in (f"data/old/{ticker.lower()}_daily_2006_2016.csv", f"data/{ticker.lower()}_daily.csv")
             if os.path.exists(p)]
    d = pd.concat(parts).drop_duplicates("day", keep="last").sort_values("day").reset_index(drop=True)
    d = indicators(d)
    for n in (3, 8):
        d[f"sma{n}"] = d.adjclose.rolling(n).mean()
    d["ibs"] = (d.close - d.low) / (d.high - d.low).replace(0, np.nan)
    return d


def frame(fut, d=None):
    """ETF signal columns joined with that day's futures session (f_open = 6 PM ET the evening before)."""
    d = load_etf(MARKETS[fut][0]) if d is None else d
    f = load_csv(f"data/futures/{fut.lower()}_daily.csv")[["day", "open", "high", "low", "close"]]
    f.columns = ["day", "f_open", "f_high", "f_low", "f_close"]
    d = d.merge(f, on="day", how="left")
    roll = np.array([in_roll(x) for x in d.day])
    d["sess"] = np.where(roll, np.nan, d.f_close / d.f_open - 1)      # session return, None on roll days
    d["mae"] = np.where(roll, np.nan, np.minimum(d.f_low / d.f_open - 1, 0))
    c2c = d.f_close / d.f_close.shift() - 1                            # close -> close, for swing trades
    d["c2c"] = np.where(roll | c2c.isna(), d.adjclose / d.adjclose.shift() - 1, c2c)
    return d


# ---------------------------------------------------------------- signals: list of (entry row, exit row), both closes
def signal_trades(d, rule, params):
    n, out, i = len(d), [], 0
    if rule == "down":
        c = d.close.values
        return [(i, i + 1) for i in range(1, n - 1) if c[i] < c[i - 1]]
    if rule == "tom":
        before, after = params
        ym = np.array([x.year * 12 + x.month for x in d.day])
        for m in np.unique(ym)[:-1]:
            a, b = np.flatnonzero(ym == m), np.flatnonzero(ym == m + 1)
            if len(a) > before and len(b) >= after:
                out.append((a[-1 - before], b[after - 1]))
        return out
    if rule == "ibs":
        lo, hi, hold = params
        s = d.ibs.values
        while i < n - 1:
            if s[i] < lo:
                j = i + 1
                while j < n - 1 and j - i < hold and not s[j] > hi:
                    j += 1
                out.append((i, j))
                i = j
            else:
                i += 1
        return out
    if rule == "classic":
        rsi, sma, hold = params
        r, c, m, m200 = d.rsi2.values, d.adjclose.values, d[f"sma{sma}"].values, d.sma200.values
        while i < n - 1:
            if r[i] < rsi and c[i] > m200[i]:
                j = i + 1
                while j < n - 1 and j - i < hold and not c[j] > m[j]:
                    j += 1
                out.append((i, j))
                i = j
            i += 1
        return out
    raise ValueError(rule)


def legs(d, trades, style, lo, hi):
    """One row per position actually held: day, return before costs, worst intraday loss (sessions only)."""
    rows, sess, mae, c2c, day = [], d.sess.values, d.mae.values, d.c2c.values, d.day.values
    for i, j in trades:
        if not (lo <= day[i] < hi):
            continue
        if style == "swing":
            rows.append((day[j], np.prod(1 + c2c[i + 1:j + 1]) - 1, np.nan))
        else:
            for k in range(i + 1, (j if style == "sessions" else i + 1) + 1):
                if not np.isnan(sess[k]):
                    rows.append((day[k], sess[k], mae[k]))
    return pd.DataFrame(rows, columns=["day", "ret", "mae"])


# ---------------------------------------------------------------- costs and dollars
def today_value(fut, frames):
    """Dollar value of 1 micro at the last futures close in the data."""
    return float(frames[fut].f_close.dropna().iloc[-1]) * MARKETS[fut][2]


def cost_pct(fut, frames, mult=2):
    return mult * MARKETS[fut][3] / today_value(fut, frames)


def run(frames, period, rule, params, style, mult):
    name, lo, hi, futs = period
    rows = []
    for fut in futs:
        g = legs(frames[fut], signal_trades(frames[fut], rule, params), style, lo, hi)
        r = g.ret - cost_pct(fut, frames, mult)
        years = 10 if name == OLD[0] else 9.96
        rows.append(dict(period=name, market=fut, rule=rule, params=str(params), style=style, cost_x=mult,
                         per_yr=round(len(g) / years, 1), avg_usd=round(r.mean() * today_value(fut, frames), 2),
                         worst_dd_usd=worst_dd(r.values * today_value(fut, frames)), **share_stats(r)))
    return rows


def worst_dd(usd):
    eq = np.cumsum(usd)
    return round(float((eq - np.maximum(np.maximum.accumulate(eq), 0)).min())) if len(eq) else 0


def baseline(frames, period, mult):
    """Long every session (no signal): the bar a session rule has to beat."""
    name, lo, hi, futs = period
    rows = []
    for fut in futs:
        d = frames[fut]
        g = d[(d.day >= lo) & (d.day < hi)].dropna(subset=["sess"])
        r = g.sess - cost_pct(fut, frames, mult)
        rows.append(dict(period=name, market=fut, rule="(every session)", params="", style="sessions", cost_x=mult,
                         avg_usd=round(r.mean() * today_value(fut, frames), 2),
                         worst_dd_usd=worst_dd(r.values * today_value(fut, frames)), **share_stats(r)))
    return rows


def edge_vs_random(d, g, sims=5000, seed=12):
    """How often does a random pick of the same number of sessions do at least as well as the rule's sessions?"""
    lo, hi = g.day.min(), g.day.max()
    pool = d[(d.day >= lo) & (d.day <= hi)].sess.dropna().values
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(pool, len(g), replace=False).mean() for _ in range(sims)])
    return dict(rule_bp=round(g.ret.mean() * 1e4, 1), every_bp=round(pool.mean() * 1e4, 1),
                luck_pct=round(100 * float((means >= g.ret.mean()).mean()), 1))


def monday_check(frames, rule, style):
    """Data check added after seeing results: Yahoo's daily open for some Monday sessions (Sunday 6 PM ET) is off by up to
    0.5% against hourly bars, so show the pick with and without Monday sessions."""
    rows = []
    for per in (OLD, NEW):
        for fut in per[3]:
            g = legs(frames[fut], signal_trades(frames[fut], rule, MAIN[rule]), style, per[1], per[2])
            r, mon = g.ret - cost_pct(fut, frames), np.array([x.weekday() == 0 for x in g.day])
            for name, m in (("all", mon | ~mon), ("no Mondays", ~mon), ("Mondays", mon)):
                rows.append(dict(period=per[0], market=fut, rule=rule, style=style, sessions=name, **share_stats(r[m])))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- prop evaluation (LucidFlex 25K rules, Dec 2026)
def evaluation(pnl, low, target=1250.0, max_loss=1000.0, lock_at=1100.0, lock_floor=100.0, best_day=0.40):
    """Play sessions in order. pnl = session result in dollars, low = worst open loss in dollars (<= 0).
    Floor = highest end-of-day balance - max_loss, stops trailing at lock_floor once the balance passed lock_at.
    Pass = profit at the target with no single day over 40% of it. Returns (result, sessions used)."""
    bal, peak, best = 0.0, 0.0, 0.0
    for k, (p, m) in enumerate(zip(pnl, low), 1):
        floor = lock_floor if peak >= lock_at else peak - max_loss
        if bal + min(m, p) <= floor:
            return "fail", k
        bal += p
        best = max(best, p)
        peak = max(peak, bal)
        if bal >= target and best <= best_day * bal:
            return "pass", k
    return "open", len(pnl)


def eval_table(frames, fut, g, label, sizes=(1, 2, 3, 5), mult=2, zero_edge=False):
    v, c = today_value(fut, frames), cost_pct(fut, frames, mult)
    ret = g.ret.values - c
    if zero_edge:
        ret = ret - ret.mean()
    rows = []
    for q in sizes:
        res = [evaluation(ret[s:] * v * q, (g.mae.values[s:] - c) * v * q) for s in range(len(g))]
        done = [(r, k) for r, k in res if r != "open"]
        p = [k for r, k in done if r == "pass"]
        rows.append(dict(rule=label, market=MARKETS[fut][1], micros=q, starts=len(done), unfinished=len(res) - len(done),
                         pass_pct=round(100 * len(p) / len(done)) if done else None,
                         median_sessions_to_pass=int(np.median(p)) if p else None))
    return rows


# ---------------------------------------------------------------- main
def main():
    pd.set_option("display.width", 230, "display.max_rows", 400, "display.max_columns", 30)
    frames = {f: frame(f) for f in MARKETS}
    print("1 micro today:", {MARKETS[f][1]: round(today_value(f, frames)) for f in MARKETS},
          "| doubled cost %:", {MARKETS[f][1]: round(100 * cost_pct(f, frames), 4) for f in MARKETS})
    rows = []
    for per in (OLD, NEW):
        for mult in (1, 2):
            for rule, style in PROP + SWING:
                rows += run(frames, per, rule, MAIN[rule], style, mult)
            rows += baseline(frames, per, mult)
    t = pd.DataFrame(rows)
    t.to_csv("results/2026-12-16-futures-versions.csv", index=False)
    t = t[t.n > 0]
    med = t[t.cost_x == 2].groupby(["period", "rule", "style"]).agg(
        pf=("pf", "median"), worst_pf=("pf", "min"), avg_pct=("avg_pct", "median"), per_yr=("per_yr", "median"))
    print("\nMedian over markets, doubled cost:\n", med.round(3).to_string())
    old = t[(t.period == OLD[0]) & (t.cost_x == 2)].groupby(["rule", "style"]).pf.median()
    pick_prop = old[old.index.isin(PROP)].idxmax()
    pick_swing = old[old.index.isin(SWING)].idxmax()
    print("\nChosen on 2007-2016: prop-legal =", pick_prop, "| swing =", pick_swing)

    near = []
    for rule, style in (pick_prop, pick_swing):
        for params in NEARBY[rule]:
            for per in (OLD, NEW):
                near += run(frames, per, rule, params, style, 2)
    near = pd.DataFrame(near)
    near.to_csv("results/2026-12-16-futures-nearby.csv", index=False)
    for rule, style in (pick_prop, pick_swing):
        x = near[(near.rule == rule) & (near["style"] == style)]
        print(f"\nNearby settings, {rule} {style}, doubled cost, PF:\n",
              x.pivot_table(index="params", columns=["period", "market"], values="pf").round(2).to_string())

    mon = monday_check(frames, *pick_prop)
    mon.to_csv("results/2026-12-16-futures-mondays.csv", index=False)
    print("\nProp-legal pick with and without Monday sessions, PF at doubled cost:\n",
          mon.pivot_table(index=["period", "market"], columns="sessions", values="pf").round(2).to_string())

    cols = ["market", "n", "per_yr", "win_pct", "avg_usd", "pf", "worst_dd_usd"]
    for rule, style in (pick_prop, pick_swing):
        x = t[(t.rule == rule) & (t["style"] == style)]
        print(f"\n{rule} {style}:\n", x[["period", "cost_x"] + cols].to_string(index=False))
    print("\nEvery session, long, no signal:\n", t[t.rule == "(every session)"][["period", "cost_x"] + [c for c in cols if c != "per_yr"]].to_string(index=False))

    lucky, evals = [], []
    for fut in NEW[3]:
        for rule, style in PROP:
            g = legs(frames[fut], signal_trades(frames[fut], rule, MAIN[rule]), style, NEW[1], NEW[2])
            lucky.append(dict(market=fut, rule=rule, style=style, n=len(g), **edge_vs_random(frames[fut], g)))
    lucky = pd.DataFrame(lucky)
    lucky.to_csv("results/2026-12-16-futures-vs-random.csv", index=False)
    print("\nRule's sessions vs random sessions 2017-2026, before costs (bp = 0.01%):\n", lucky.to_string(index=False))
    d = frames["ES"]
    every = d[(d.day >= NEW[1]) & (d.day < NEW[2])].dropna(subset=["sess"])
    every = pd.DataFrame({"day": every.day, "ret": every.sess, "mae": every.mae})
    for rule, style in PROP:
        g = legs(d, signal_trades(d, rule, MAIN[rule]), style, NEW[1], NEW[2])
        evals += eval_table(frames, "ES", g, f"{rule} {style}")
    evals += eval_table(frames, "ES", every, "(every session)")
    evals += eval_table(frames, "ES", every, "(every session, edge removed = pure luck)", zero_edge=True)
    evals = pd.DataFrame(evals)
    evals.to_csv("results/2026-12-16-futures-eval.csv", index=False)
    print("\nLucidFlex 25K evaluation replay on MES, doubled cost, every possible start 2017-2026:\n", evals.to_string(index=False))
    return t, near, lucky, evals


if __name__ == "__main__":
    main()
