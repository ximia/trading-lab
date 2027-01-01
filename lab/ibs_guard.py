"""BACKLOG #34, a cheaper crash guard for D's live IBS share part (evening research, Dec 31 2026).

Why: #31 (Dec 28) found that skipping IBS dips when the index is more than 10% under its 200-day ("depth 10%") cuts
the 2000-02 drawdown a lot, but it also skipped deep dips that made money (2017-26 profit -39% in the under-200 book).
#34 asks for cheaper insurance for D's LIVE IBS part, which trades in both regimes (above and under the 200-day):
    (a) pause a ticker N trading days after K losing IBS trades in a row on it, or
    (b) trade half size ($1,250) while the index is more than X% under its 200-day.
It only matters if C wants a guard on D's IBS part; #31's depth 10% is the candidate it must beat.

Base rule (D's live IBS rule, unchanged in every version): IBS = (close - low) / (high - low); buy at the close when
IBS < 0.2; sell at the close of the first day with IBS > 0.8, or after 5 trading days; SPY, QQQ, IWM, DIA; one trade
per ticker; $2,500 a trade; at most 2 open; same-day entries in the live ticker order (SPY, QQQ, IWM, DIA); a trade
that exits on a day frees its slot (and its ticker) for that day's entries, as in the #31-#33 books; returns from
adjusted closes (dividends in). Entries start once the ticker's 200-day average exists (same start in every version).
The book is simulated day by day, so a guard that skips a trade can let a later signal take the slot (as live would).
D's daily loss stop and $4,000 floor are left out (no version reaches them at this size in a way that differs).

Versions (all fixed before looking at any result): 14
    live          no guard
    depth10       #31's candidate: skip a new entry when the ticker's close is more than 10% under its 200-day
    streak K/N    after K losing trades in a row on a ticker (trades the book took, P/L after cost <= 0), skip that
                  ticker's new entries for the next N of its trading days after the exit; the count then restarts
                  K in 2, 3, 4  x  N in 10, 20, 40                                                     (9 versions)
    half X        $1,250 instead of $2,500 when the ticker's close is more than X% under its 200-day (still one
                  slot)   X in 5, 10, 15                                                               (3 versions)

Discipline (CLAUDE.md):
    data   = lab.crash_guard.load_all(): data/old 1993-2005 + 2006-2016 + data/ (SPY from 1993, DIA 1998, QQQ 1999,
             IWM 2000), chained by daily returns; cut at END = 2026-12-31 so later refreshes change nothing
    build  = entries 1993-2016: pick here only
    unseen = entries 2017-2026
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress (reported)
    book   = the $ P/L of the trades taken: trades, total $, profit factor ($), avg $ a trade, worst realized $
             drawdown (summed P/L by exit day, as in #31-#33), score = total $ / |worst realized $ drawdown|;
             the worst daily mark-to-market $ drawdown is reported as context
    pick   = among the 12 new versions (streak, half), on build at doubled cost: highest score (tie: higher total $)
    pass   = all of:
             1. build: the pick's score beats both live's and depth10's
             2. unseen: book PF > 1.1, total $ >= 85% of live's (cheap insurance), total $ > depth10's, and worst
                realized $ drawdown no deeper than live's
             3. the insurance pays in BOTH old crashes: worst realized $ drawdown shallower than live's in
                2000-2002 and in Jul 2007 - Jun 2009
             4. nearby: more than half of the other settings of the same guard type (8 streak or 2 half) also have a
                build score above live's and an unseen total $ >= 85% of live's
    seen   = not fully fresh: D's IBS book on 1993-2026 was looked at in #32/#33, and #31 already saw "streak 3/20" on
             the under-the-200-day book (kept 2017-26 PF 2.40 vs 2.43, cut the 1993-2016 $ drawdown -$1,536 -> -$873);
             that is why #34 tests every K/N around it, in the full (both regimes) book, and asks for both crashes.
Extra (context, not part of pass/fail): by-year $ for live / depth10 / the pick; trades skipped or halved; stress cost.
Added AFTER the first run (context only, can't turn a FAIL into a pass): a luck check for the pick, the same number of
pauses per ticker started after random trades of the live book on the build years (300 draws).

    python -m lab.ibs_guard      # prints tables, writes results/2026-12-31-ibs-guard*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab import crash_guard as cg

TICKERS = ["SPY", "QQQ", "IWM", "DIA"]
END = date(2026, 12, 31)
COSTS = {"doubled": 0.0002, "stress": 0.0005}
BUILD = ("1993-2016 (build)", date(1993, 1, 1), date(2017, 1, 1))
UNSEEN = ("2017-2026 (unseen)", date(2017, 1, 1), date(2027, 1, 1))
SUBS = [("1993-2005", date(1993, 1, 1), date(2006, 1, 1)),
        ("2006-2016", date(2006, 1, 1), date(2017, 1, 1)),
        ("2000-2002 (dot-com crash)", date(2000, 1, 1), date(2003, 1, 1)),
        ("2007-2009 (financial crisis)", date(2007, 7, 1), date(2009, 7, 1)),
        ("2020 (covid)", date(2020, 1, 1), date(2021, 1, 1)),
        ("2022 (bear market)", date(2022, 1, 1), date(2023, 1, 1))]
CRASHES = [SUBS[2][0], SUBS[3][0]]
TRADE_USD, HALF_USD, MAX_OPEN, LOW, HIGH, HOLD = 2500, 1250, 2, 0.2, 0.8, 5
VERSIONS = ([("live", None), ("depth10", 10)]
            + [("streak", (k, n)) for k in (2, 3, 4) for n in (10, 20, 40)]
            + [("half", x) for x in (5, 10, 15)])


def vname(kind, p):
    if kind in ("live", "depth10"):
        return kind
    if kind == "streak":
        return f"streak {p[0]}/{p[1]}"
    return f"half {p}"


def load():
    data = cg.load_all()
    out = {}
    for t in TICKERS:
        d = data[t]
        d = d[d.day <= END].reset_index(drop=True)
        out[t] = d
    return out


def simulate(data, kind, p, cost):
    """Day-by-day D IBS book. Returns (trades DataFrame, daily mark-to-market equity Series)."""
    days = sorted(set().union(*[set(d.day) for d in data.values()]))
    idx = {t: {dy: k for k, dy in enumerate(d.day)} for t, d in data.items()}
    arr = {t: (d.adj.values, d.ibs.values, d.sma200.values) for t, d in data.items()}
    open_pos, trades, equity = {}, [], []
    losses = {t: 0 for t in TICKERS}
    pause_until = {t: -1 for t in TICKERS}
    realized, pauses = 0.0, []
    blocked = p if kind == "randpause" else None
    for dy in days:
        # exits first (at today's close)
        for t in list(open_pos):
            j = idx[t].get(dy)
            if j is None:
                continue
            i, size, why0 = open_pos[t]
            adj, ibs, _ = arr[t]
            held = j - i
            if held >= 1 and (ibs[j] > HIGH or held >= HOLD):
                r = adj[j] / adj[i] - 1
                pnl = size * (r - cost)
                realized += pnl
                trades.append((t, data[t].day[i], dy, size, r, pnl, held, "rule" if ibs[j] > HIGH else "time",
                               round(100 * (adj[i] / arr[t][2][i] - 1), 1)))
                del open_pos[t]
                if kind == "streak":
                    losses[t] = losses[t] + 1 if pnl <= 0 else 0
                    if losses[t] >= p[0]:
                        pause_until[t], losses[t] = j + p[1], 0
                        pauses.append((t, j))
        # entries in ticker order
        for t in TICKERS:
            if t in open_pos or len(open_pos) >= MAX_OPEN:
                continue
            i = idx[t].get(dy)
            if i is None:
                continue
            adj, ibs, sma200 = arr[t]
            if np.isnan(sma200[i]) or np.isnan(ibs[i]) or not ibs[i] < LOW:
                continue
            depth = adj[i] / sma200[i] - 1
            size = TRADE_USD
            if kind == "depth10" and depth < -p / 100:
                continue
            if kind == "streak" and i <= pause_until[t]:
                continue
            if kind == "randpause" and blocked[t][i]:
                continue
            if kind == "half" and depth < -p / 100:
                size = HALF_USD
            open_pos[t] = (i, size, None)
        # mark to market
        unreal = 0.0
        for t, (i, size, _) in open_pos.items():
            j = idx[t].get(dy)
            if j is not None:
                unreal += size * (arr[t][0][j] / arr[t][0][i] - 1)
            else:
                unreal += 0.0
        equity.append(realized + unreal)
    tr = pd.DataFrame(trades, columns=["ticker", "entry_day", "exit_day", "size", "ret", "pnl", "days", "exit",
                                       "vs200_pct"])
    tr.attrs["pauses"] = pauses
    return tr, pd.Series(equity, index=days)


def book_stats(tr, eq, per):
    t = tr[(tr.entry_day >= per[1]) & (tr.entry_day < per[2])].sort_values("exit_day")
    if not len(t):
        return dict(trades=0, total_usd=0.0, pf=np.nan, avg_usd=np.nan, worst_dd_usd=0.0, mtm_dd_usd=0.0,
                    score=np.nan, half_trades=0)
    cum = t.pnl.cumsum().values
    dd = float(min((cum - np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]).min(), 0.0))
    e = eq[(eq.index >= per[1]) & (eq.index < per[2])]
    e = e - e.iloc[0]
    mtm = float(min((e.values - np.maximum.accumulate(np.concatenate([[0.0], e.values]))[1:]).min(), 0.0))
    wins, losses = t.pnl[t.pnl > 0].sum(), -t.pnl[t.pnl <= 0].sum()
    tot = float(t.pnl.sum())
    return dict(trades=len(t), total_usd=round(tot, 2), pf=round(wins / losses, 3) if losses > 0 else np.inf,
                avg_usd=round(tot / len(t), 2), worst_dd_usd=round(dd, 2), mtm_dd_usd=round(mtm, 2),
                score=round(tot / abs(dd), 3) if dd < 0 else np.inf, half_trades=int((t["size"] < TRADE_USD).sum()))


def run(data):
    rows, alltr = [], []
    for kind, p in VERSIONS:
        v = vname(kind, p)
        for cname, c in COSTS.items():
            tr, eq = simulate(data, kind, p, c)
            if cname == "doubled":
                alltr.append(tr.assign(version=v))
            for per in [BUILD, UNSEEN] + SUBS:
                rows.append(dict(version=v, kind=kind, period=per[0], cost=cname, **book_stats(tr, eq, per)))
    return pd.DataFrame(rows), pd.concat(alltr, ignore_index=True)


def choose(s):
    b = s[(s.period == BUILD[0]) & (s.cost == "doubled") & s.kind.isin(["streak", "half"])]
    return b.sort_values(["score", "total_usd"], ascending=[False, False]).version.iloc[0]


def verdict(s, pick):
    d = s[s.cost == "doubled"].set_index(["version", "period"])
    g = lambda v, per, col: d.loc[(v, per), col]
    B, U = BUILD[0], UNSEEN[0]
    lines, ok = [], []
    c1 = g(pick, B, "score") > g("live", B, "score") and g(pick, B, "score") > g("depth10", B, "score")
    lines.append(f"1. build score {g(pick, B, 'score'):.2f} vs live {g('live', B, 'score'):.2f}, depth10 "
                 f"{g('depth10', B, 'score'):.2f}: {'yes' if c1 else 'NO'}")
    lu = g("live", U, "total_usd")
    c2 = (g(pick, U, "pf") > 1.1 and g(pick, U, "total_usd") >= 0.85 * lu
          and g(pick, U, "total_usd") > g("depth10", U, "total_usd")
          and g(pick, U, "worst_dd_usd") >= g("live", U, "worst_dd_usd"))
    lines.append(f"2. unseen PF {g(pick, U, 'pf'):.2f}, total ${g(pick, U, 'total_usd'):,.0f} vs live ${lu:,.0f} "
                 f"({100 * g(pick, U, 'total_usd') / lu:.0f}%), depth10 ${g('depth10', U, 'total_usd'):,.0f}; "
                 f"worst DD ${g(pick, U, 'worst_dd_usd'):,.0f} vs live ${g('live', U, 'worst_dd_usd'):,.0f}: "
                 f"{'yes' if c2 else 'NO'}")
    c3 = all(g(pick, c, "worst_dd_usd") > g("live", c, "worst_dd_usd") for c in CRASHES)
    lines.append("3. crashes worst DD: " + "; ".join(
        f"{c} ${g(pick, c, 'worst_dd_usd'):,.0f} vs live ${g('live', c, 'worst_dd_usd'):,.0f}" for c in CRASHES)
        + f": {'yes' if c3 else 'NO'}")
    kind = d.loc[(pick, B), "kind"]
    near = [v for v in s.version.unique() if v != pick and d.loc[(v, B), "kind"] == kind]
    good = [v for v in near if g(v, B, "score") > g("live", B, "score") and g(v, U, "total_usd") >= 0.85 * lu]
    c4 = len(good) > len(near) / 2
    lines.append(f"4. nearby {len(good)} of {len(near)} ({', '.join(good) or 'none'}): {'yes' if c4 else 'NO'}")
    ok = c1 and c2 and c3 and c4
    lines.append(f"VERDICT: {'PASS (candidate)' if ok else 'FAIL'} for {pick}")
    return ok, lines


def by_year(alltr, versions):
    t = alltr[alltr.version.isin(versions)].copy()
    t["year"] = pd.to_datetime(t.exit_day).dt.year
    return t.pivot_table(index="year", columns="version", values="pnl", aggfunc="sum").round(0)


def luck(data, pick, draws=300, seed=34):
    """Added AFTER the first run (context, cannot turn a FAIL into a pass): are the pick's pauses better than the same
    number of 40-day pauses per ticker started after random trades of the live book (build years)?"""
    k, n = int(pick.split()[1].split("/")[0]), int(pick.split("/")[1])
    c = COSTS["doubled"]
    tr, eq = simulate(data, "streak", (k, n), c)
    real = book_stats(tr, eq, BUILD)
    crash = book_stats(tr, eq, SUBS[2])
    starts = [(t, j) for t, j in tr.attrs["pauses"]]
    idx = {t: {dy: q for q, dy in enumerate(d.day)} for t, d in data.items()}
    bstarts = [(t, j) for t, j in starts if data[t].day[j] < BUILD[2]]
    count = {t: sum(1 for x, _ in bstarts if x == t) for t in TICKERS}
    live_tr, _ = simulate(data, "live", None, c)
    lb = live_tr[live_tr.exit_day < BUILD[2]]
    exits = {t: [idx[t][dy] for dy in lb[lb.ticker == t].exit_day] for t in TICKERS}
    rng = np.random.default_rng(seed)
    scores, dds = [], []
    for _ in range(draws):
        blocked = {}
        for t in TICKERS:
            b = np.zeros(len(data[t]), dtype=bool)
            for j in rng.choice(exits[t], size=count[t], replace=False) if count[t] else []:
                b[j + 1:j + n + 1] = True
            blocked[t] = b
        rtr, req = simulate(data, "randpause", blocked, c)
        scores.append(book_stats(rtr, req, BUILD)["score"])
        dds.append(book_stats(rtr, req, SUBS[2])["worst_dd_usd"])
    scores, dds = np.array(scores), np.array(dds)
    return dict(pick=pick, build_pauses=count, pick_build_score=real["score"],
                random_median_score=round(float(np.median(scores)), 3),
                p_score=round(float((scores >= real["score"]).mean()), 3),
                pick_2000_02_dd=crash["worst_dd_usd"], random_median_2000_02_dd=round(float(np.median(dds)), 2),
                p_dd=round(float((dds >= crash["worst_dd_usd"]).mean()), 3))


def main():
    data = load()
    s, alltr = run(data)
    pick = choose(s)
    ok, lines = verdict(s, pick)
    cols = ["version", "trades", "total_usd", "pf", "avg_usd", "worst_dd_usd", "mtm_dd_usd", "score", "half_trades"]
    for per in [BUILD, UNSEEN] + SUBS:
        print(f"\n## {per[0]} (doubled cost 0.02%)")
        print(s[(s.period == per[0]) & (s.cost == "doubled")][cols].to_string(index=False))
    print(f"\nPick on build: {pick}")
    print("\n".join(lines))
    yr = by_year(alltr, ["live", "depth10", pick])
    print("\n## $ by exit year (doubled)\n" + yr.to_string())
    s.to_csv("results/2026-12-31-ibs-guard-summary.csv", index=False)
    alltr[alltr.version.isin(["live", "depth10", pick])].to_csv(
        "results/2026-12-31-ibs-guard-trades.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    yr.to_csv("results/2026-12-31-ibs-guard-by-year.csv")
    lk = luck(data, pick)
    print("\n## Luck check (added after the first run)\n" + "\n".join(f"{a}: {b}" for a, b in lk.items()))
    pd.DataFrame([lk]).to_csv("results/2026-12-31-ibs-guard-luck.csv", index=False)
    return s, alltr, pick, ok, lines


if __name__ == "__main__":
    main()
