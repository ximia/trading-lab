"""BACKLOG #33, D's IBS part on more tickers or a bigger cap (evening research, Dec 30 2026).

Why: D's IBS part (live since Dec 7: SPY, QQQ, IWM, DIA; IBS < 0.2 buy at the close, sell at the first close with
IBS > 0.8 or after 5 trading days; ~$2,500 a trade, at most 2 open) is D's every-day lead, but it trades slowly
(4 closed trades in 3 weeks). The auditor's checks (Dec 23, Dec 29) showed the same IBS signal is profitable on the
SPDR sector ETFs. Question: does a bigger list of tickers, or more open slots, make the D BOOK better (more $ per $
of drawdown), or do the extra signals just pile onto the same down days (sector ETFs move together)?

Rule (D's live rule, unchanged in every version): IBS = (close - low) / (high - low) on the entry day; buy at the close
when IBS < 0.2; sell at the close of the first day with IBS > 0.8, or after 5 trading days; one trade per ticker at a
time; returns from adjusted closes (dividends in). Slots are filled first come, first served by entry day; on the same
day in ticker-list order (the live trader's order: index ETFs first, then sectors alphabetically). A slot whose trade
exits on a day is free for that day's entries (as in the earlier $ books, lab/crash_guard.py).

Versions (all fixed before looking at any result): 3 universes x 5 sizings = 15
    universes  idx4   SPY, QQQ, IWM, DIA (live)
               idx7   + XLK, XLV, XLI (C2's ETFs)
               idx13  + XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY (the 9 SPDR sectors with data from 2016;
                      XLC left out: it starts in June 2018)
    sizings    2 x $2,500 (live), 3 x $1,667, 4 x $1,250     (same $5,000 most at work = D's bankroll, no margin)
               3 x $2,500, 4 x $2,500                        (bigger cap: up to $7,500 / $10,000 at work = margin)
Nearby settings of the pick (reported, used for "most nearby"):
    the pick's universe with the other sizings of the same exposure class, the pick's sizing on the other two
    universes, the pick with IBS < 0.15 and < 0.25, and the pick with "lowest IBS first" instead of ticker order.

Discipline (CLAUDE.md):
    data   data/{spy,qqq,iwm,dia}_daily.csv (from Dec 22 2016) and data/c2/*_daily.csv (Yahoo, from 2016); every
           ticker cut at 2026-12-04, the last day all files share
    build  = entries 2017-01-03 .. 2021-12-31: pick here only
    unseen = entries 2022-01-01 .. 2026-12-04
    cost   = 0.02% per round trip (doubled lab standard, judged), 0.05% stress
    book   = the summed $ P/L of the trades taken, by exit day: trades, total $, profit factor ($), avg $ a trade,
             worst $ drawdown (realized, as in #31/#32), and score = total $ / |worst $ drawdown|
    pick   = on build at doubled cost, among versions with book PF > 1.1: highest score (tie: higher total $)
    pass   = the pick is not the live version, and on unseen at doubled cost: book PF > 1.1, total $ >= the live
             version's, score > the live version's; and more than half of its nearby settings (above) also have
             PF > 1.0 and a score above the live version's on unseen
    note   = the per-ticker IBS signal on sector ETFs 2017-26 has been SEEN (auditor checks Dec 23 and Dec 29, and
             research night #5 for the index ETFs); what is new here is the book: slots, sizing and overlap.
Extra (context, not part of pass/fail): per-ticker share stats by period; how often a signal found no free slot;
how many days 3+ tickers signal at once; the live version vs the pick by year.

    python -m lab.ibs_more      # prints tables, writes results/2026-12-30-ibs-more*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.weekly_robust import share_stats

IDX = ["SPY", "QQQ", "IWM", "DIA"]
SECT9 = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
UNIVERSES = {"idx4": IDX, "idx7": IDX + ["XLI", "XLK", "XLV"], "idx13": IDX + SECT9}
SIZINGS = {"2x2500": (2, 2500), "3x1667": (3, 5000 / 3), "4x1250": (4, 1250),
           "3x2500": (3, 2500), "4x2500": (4, 2500)}
SAME_EXPOSURE = ["2x2500", "3x1667", "4x1250"]
BIG_EXPOSURE = ["3x2500", "4x2500"]
LIVE = ("idx4", "2x2500")
COSTS = {"doubled": 0.0002, "stress": 0.0005}
END = date(2026, 12, 4)
BUILD = ("2017-2021 (build)", date(2017, 1, 1), date(2022, 1, 1))
UNSEEN = ("2022-2026 (unseen)", date(2022, 1, 1), date(2026, 12, 5))
OUT = "results/2026-12-30-ibs-more"


def load_all():
    data = {}
    for t in IDX + SECT9:
        f = f"data/{t.lower()}_daily.csv" if t in IDX else f"data/c2/{t.lower()}_daily.csv"
        d = load_csv(f).drop_duplicates("day").sort_values("day")
        d = d[(d.day <= END) & d.close.notna() & d.high.notna() & d.low.notna()].reset_index(drop=True)
        rng = (d.high - d.low).replace(0, np.nan)
        d["ibs"] = (d.close - d.low) / rng
        data[t] = d
    return data


def ibs_trades(d, low=0.2, high=0.8, hold=5):
    """D's live IBS rule on one ticker: (entry_day, exit_day, return incl. dividends, entry IBS, days)."""
    adj, ibs, n, out, i = d.adjclose.values, d.ibs.values, len(d), [], 0
    while i < n - 1:
        if np.isnan(ibs[i]) or ibs[i] >= low:
            i += 1
            continue
        j = i + 1
        while j < n - 1 and j - i < hold and not ibs[j] > high:
            j += 1
        out.append((d.day[i], d.day[j], adj[j] / adj[i] - 1, ibs[i], j - i))
        i = j
    return pd.DataFrame(out, columns=["entry_day", "exit_day", "ret", "ibs", "days"])


def all_trades(data, low=0.2):
    return {t: ibs_trades(d, low=low).assign(ticker=t) for t, d in data.items()}


def book(per_t, universe, sizing, cost, per, order="ticker"):
    """Slots filled first come, first served; same day by ticker-list order (or lowest IBS first)."""
    tickers = UNIVERSES[universe]
    slots, usd = SIZINGS[sizing]
    trs = pd.concat([per_t[t] for t in tickers], ignore_index=True)
    trs = trs[(trs.entry_day >= per[1]) & (trs.entry_day < per[2])]
    rank = {t: k for k, t in enumerate(tickers)}
    trs = trs.assign(o=trs.ticker.map(rank) if order == "ticker" else trs.ibs)
    trs = trs.sort_values(["entry_day", "o"])
    taken, open_exits, blocked = [], [], 0
    for r in trs.itertuples():
        open_exits = [e for e in open_exits if e > r.entry_day]
        if len(open_exits) >= slots:
            blocked += 1
            continue
        open_exits.append(r.exit_day)
        taken.append((r.entry_day, r.exit_day, r.ticker, usd * (r.ret - cost)))
    tk = pd.DataFrame(taken, columns=["entry_day", "exit_day", "ticker", "pnl"]).sort_values("exit_day")
    eq = tk.pnl.cumsum().values
    dd = min((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min(), 0.0) if len(eq) else 0.0
    win, loss = tk.pnl[tk.pnl > 0].sum(), -tk.pnl[tk.pnl <= 0].sum()
    total = float(eq[-1]) if len(eq) else 0.0
    return dict(universe=universe, sizing=sizing, order=order, period=per[0], signals=len(trs), trades=len(tk),
                blocked=blocked, total_usd=round(total, 2), pf=round(win / loss, 2) if loss > 0 else np.inf,
                avg_usd=round(total / len(tk), 2) if len(tk) else 0.0, worst_dd_usd=round(dd, 2),
                score=round(total / -dd, 2) if dd < 0 else np.inf), tk


def grid(per_t):
    rows = []
    for u in UNIVERSES:
        for s in SIZINGS:
            for per in (BUILD, UNSEEN):
                for cname, c in COSTS.items():
                    r, _ = book(per_t, u, s, c, per)
                    rows.append(dict(cost=cname, **r))
    return pd.DataFrame(rows)


def choose(g):
    b = g[(g.period == BUILD[0]) & (g.cost == "doubled") & (g.pf > 1.1)]
    b = b.sort_values(["score", "total_usd"], ascending=False)
    return (b.iloc[0].universe, b.iloc[0].sizing) if len(b) else None


def nearby(pick, data, per_t):
    u, s = pick
    cls = SAME_EXPOSURE if s in SAME_EXPOSURE else BIG_EXPOSURE
    rows = []
    for s2 in cls:
        if s2 != s:
            rows.append((f"{u} {s2}", book(per_t, u, s2, COSTS["doubled"], UNSEEN)[0]))
    for u2 in UNIVERSES:
        if u2 != u:
            rows.append((f"{u2} {s}", book(per_t, u2, s, COSTS["doubled"], UNSEEN)[0]))
    for low in (0.15, 0.25):
        rows.append((f"{u} {s} IBS<{low}", book(all_trades(data, low), u, s, COSTS["doubled"], UNSEEN)[0]))
    rows.append((f"{u} {s} lowest-IBS-first", book(per_t, u, s, COSTS["doubled"], UNSEEN, order="ibs")[0]))
    return pd.DataFrame([dict(setting=k, **v) for k, v in rows])


def verdict(g, pick, near):
    def row(u, s):
        return g[(g.universe == u) & (g.sizing == s) & (g.period == UNSEEN[0]) & (g.cost == "doubled")].iloc[0]
    live = row(*LIVE)
    if pick is None:
        return "FAIL: no version has book PF > 1.1 on build", live, None
    p = row(*pick)
    near_ok = int(((near.pf > 1.0) & (near.score > live.score)).sum())
    checks = [("not the live version", pick != LIVE), ("unseen PF > 1.1", p.pf > 1.1),
              ("unseen total $ >= live", p.total_usd >= live.total_usd), ("unseen score > live", p.score > live.score),
              (f"nearby {near_ok} of {len(near)} beat live (PF > 1, score)", near_ok > len(near) / 2)]
    ok = all(c for _, c in checks)
    text = ("PASS" if ok else "FAIL") + ": " + "; ".join(f"{k} {'yes' if c else 'NO'}" for k, c in checks)
    return text, live, p


def per_ticker(per_t):
    rows = []
    for t, tr in per_t.items():
        for per in (BUILD, UNSEEN):
            x = tr[(tr.entry_day >= per[1]) & (tr.entry_day < per[2])]
            rows.append(dict(ticker=t, period=per[0], **share_stats(x.ret - COSTS["doubled"])))
    return pd.DataFrame(rows)


def crowding(per_t, universe, per):
    trs = pd.concat([per_t[t] for t in UNIVERSES[universe]], ignore_index=True)
    trs = trs[(trs.entry_day >= per[1]) & (trs.entry_day < per[2])]
    n = trs.groupby("entry_day").size()
    return dict(universe=universe, period=per[0], signal_days=len(n), signals=int(n.sum()),
                days_3plus=int((n >= 3).sum()), days_5plus=int((n >= 5).sum()), max_one_day=int(n.max()))


def by_year(per_t, versions):
    rows = []
    for u, s in versions:
        _, tk = book(per_t, u, s, COSTS["doubled"], (None, date(2017, 1, 1), date(2026, 12, 5)))
        for y, g in tk.groupby(pd.to_datetime(tk.exit_day).dt.year):
            rows.append(dict(version=f"{u} {s}", year=y, trades=len(g), total_usd=round(g.pnl.sum(), 2)))
    return pd.DataFrame(rows).pivot(index="year", columns="version", values="total_usd").reset_index()


def main():
    data = load_all()
    per_t = all_trades(data)
    g = grid(per_t)
    pick = choose(g)
    near = nearby(pick, data, per_t) if pick else pd.DataFrame()
    text, live, p = verdict(g, pick, near)
    pt = per_ticker(per_t)
    crowd = pd.DataFrame([crowding(per_t, u, per) for u in UNIVERSES for per in (BUILD, UNSEEN)])
    years = by_year(per_t, [LIVE] + ([pick] if pick and pick != LIVE else []) + [("idx13", "2x2500")])
    pd.set_option("display.width", 200)
    cols = ["universe", "sizing", "trades", "blocked", "total_usd", "pf", "avg_usd", "worst_dd_usd", "score"]
    for per in (BUILD, UNSEEN):
        for cname in COSTS:
            print(f"\n## {per[0]}, {cname} cost")
            print(g[(g.period == per[0]) & (g.cost == cname)][cols].to_markdown(index=False))
    print(f"\nPick (build, doubled): {pick}")
    if len(near):
        print("\n## Nearby settings of the pick, unseen, doubled\n" + near[["setting"] + cols[2:]].to_markdown(index=False))
    print(f"\nVerdict: {text}")
    print("\n## Per ticker (IBS rule alone, doubled)\n" + pt.to_markdown(index=False))
    print("\n## Crowding (signals on the same day)\n" + crowd.to_markdown(index=False))
    print("\n## $ by exit year, doubled\n" + years.to_markdown(index=False))
    g.to_csv(OUT + ".csv", index=False)
    near.to_csv(OUT + "-nearby.csv", index=False)
    pt.to_csv(OUT + "-tickers.csv", index=False)
    crowd.to_csv(OUT + "-crowding.csv", index=False)
    years.to_csv(OUT + "-years.csv", index=False)
    return g, pick, near, text



def order_luck(per_t, versions, draws=300, seed=33):
    """Added AFTER the main results (not part of pass/fail): same-day signals filled in a random order instead of
    ticker order, many draws, to see how much the book depends on which signal gets the slot."""
    rng = np.random.default_rng(seed)
    rows = []
    for u, s in versions:
        for per in (BUILD, UNSEEN):
            for k in range(draws):
                pt = {t: tr.assign(ibs=rng.random(len(tr))) for t, tr in per_t.items()}
                r, _ = book(pt, u, s, COSTS["doubled"], per, order="ibs")
                rows.append(dict(version=f"{u} {s}", period=per[0], total_usd=r["total_usd"], pf=r["pf"],
                                 worst_dd_usd=r["worst_dd_usd"], score=r["score"]))
    d = pd.DataFrame(rows)
    q = d.groupby(["version", "period"]).agg(
        total_p10=("total_usd", lambda x: round(x.quantile(0.1))), total_med=("total_usd", lambda x: round(x.median())),
        total_p90=("total_usd", lambda x: round(x.quantile(0.9))), pf_med=("pf", "median"),
        dd_med=("worst_dd_usd", lambda x: round(x.median())), score_p10=("score", lambda x: round(x.quantile(0.1), 2)),
        score_med=("score", lambda x: round(x.median(), 2)), score_p90=("score", lambda x: round(x.quantile(0.9), 2)))
    return q.reset_index(), d


OLD = [("1993-2005 (old, never used for sizing)", date(1993, 1, 1), date(2006, 1, 1)),
       ("2006-2016 (old, never used for sizing)", date(2006, 1, 1), date(2017, 1, 1))]


def old_sizing_check():
    """Added AFTER the main results (not part of pass/fail): the 4 index ETFs only (no sector data before 2016),
    D's live 2 x $2,500 vs 3 x $1,667 / 4 x $1,250, on 1993-2016 (data/old chained to data/, as in lab/crash_guard)."""
    from lab import crash_guard as cg
    raw = cg.load_all()
    per_t = {}
    for t, d in raw.items():
        d = d[d.day < date(2017, 1, 1)].assign(adjclose=lambda x: x.adj).reset_index(drop=True)
        per_t[t] = ibs_trades(d).assign(ticker=t)
    rows = []
    for per in OLD:
        for s in SAME_EXPOSURE + BIG_EXPOSURE:
            for cname, c in COSTS.items():
                r, _ = book(per_t, "idx4", s, c, per)
                rows.append(dict(cost=cname, **r))
    return pd.DataFrame(rows)


def extras():
    """The two checks added after the main results (order luck, 1993-2016 sizing)."""
    data = load_all()
    per_t = all_trades(data)
    vs = [("idx4", "2x2500"), ("idx7", "2x2500"), ("idx13", "2x2500"), ("idx4", "4x1250"), ("idx7", "3x1667")]
    q, d = order_luck(per_t, vs)
    print("\n## Extra (after looking): same-day signals in random order, 300 draws, doubled\n" + q.to_markdown(index=False))
    for u, s in vs[1:]:
        for per in (BUILD, UNSEEN):
            a = d[(d.version == f"{u} {s}") & (d.period == per[0])].score.values
            b = d[(d.version == "idx4 2x2500") & (d.period == per[0])].score.values
            print(f"{u} {s} {per[0]}: {100 * (a > np.median(b)).mean():.0f}% of draws beat the live median score")
    o = old_sizing_check()
    cols = ["period", "cost", "sizing", "trades", "blocked", "total_usd", "pf", "avg_usd", "worst_dd_usd", "score"]
    print("\n## Extra (after looking): index ETFs only, 1993-2016\n" + o[cols].to_markdown(index=False))
    q.to_csv(OUT + "-order-luck.csv", index=False)
    o.to_csv(OUT + "-old-sizing.csv", index=False)


if __name__ == "__main__":
    main()
    extras()
