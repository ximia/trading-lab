"""BACKLOG #11 (evening research, Dec 7 2026): do the bots do worse around big scheduled events?

C's question (reel @teaguehib): skip "bad" days. Tested here as a SKIP RULE: "do not open a new trade when
<event> falls on <window>". Events come from official calendars (data/events/us_events.csv):
  fomc  FOMC decision day (last day of each scheduled meeting; 2 PM ET). federalreserve.gov meeting pages
  cpi   CPI release day (8:30 AM ET). bls.gov CPI release archive
  jobs  Employment Situation (jobs report) day (8:30 AM ET). bls.gov release archive
  any   any of the three
  hol   weeks with a weekday market closure (Thanksgiving, Christmas, New Year, July 4 ...), from the price data
Windows (entry is at the close of the entry day, like the live bots):
  eve       the event is on the NEXT trading day (the trade holds through it)
  day       the event is on the entry day (the trade opens after the news)
  eve+day   either
  next2     the event is on one of the next 2 trading days
  hol: week (entry day in a holiday week) and eve (the next weekday is a market holiday)
That is 4 x 4 + 2 = 18 skip versions per strategy, set before looking at any result.

Strategies (share moves, 2007-2026; SPY, QQQ, IWM spliced old+new files; DIA from 2017):
  classic (C, C2, CW signal), loose (B), wild (D dip), ibs (D shares). Costs 0.01% and 0.02% (doubled) per trade.
  Older period 2007-2018 picks candidates; newer period 2019-2026 was not used to pick anything.
Then, unseen instruments: real-option-priced trades Feb 2024-Nov 2026 (C, CW, C2, B, D dip) and D's SPY
first-hour breakout (hourly bars Dec 2024-Dec 2026), split the same way.

Rule chosen before looking (CLAUDE.md research discipline):
  candidate (older data, doubled cost, all tickers pooled): >= 15 skipped trades, skipped PF < 1.0, and
    kept PF at least 0.10 above the no-skip PF.
  pass: on 2019-2026 the same version still lifts PF (kept > no-skip), kept PF > 1.1, skipped PF < 1.0, most of
    its nearby versions (same event with the other windows, same window with the other events) also lift PF on
    2019-2026, and the option-priced trades do not contradict it (skipped not better than kept).

    python -m lab.event_days        # prints tables, writes results/2026-12-07-event-days*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

import lab.strategies as st
from lab.data import load_csv
from lab.rsi2 import indicators, rule_path
from lab.weekly_robust import share_stats

EVENTS = "data/events/us_events.csv"
SPLIT = date(2019, 1, 1)
COSTS = (0.0001, 0.0002)
SETS = ("fomc", "cpi", "jobs", "any")
WINDOWS = ("eve", "day", "eve+day", "next2")
OUT = "results/2026-12-07-event-days"


# ------------------------------------------------------------------ data
def load_events(path=EVENTS):
    ev = pd.read_csv(path)
    ev["date"] = pd.to_datetime(ev.date).dt.date
    sets = {t: set(ev.date[ev.type == t]) for t in ("fomc", "cpi", "jobs")}
    sets["any"] = sets["fomc"] | sets["cpi"] | sets["jobs"]
    return sets


def spliced(t):
    """Daily bars 2006-2026: the old file scaled so its adjusted closes join the new file's."""
    new = load_csv(f"data/{t.lower()}_daily.csv")
    try:
        old = load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv")
    except FileNotFoundError:
        return new.reset_index(drop=True)
    f_old = old.adjclose.iloc[-1] / old.close.iloc[-1]
    f_new = new.adjclose.iloc[0] / new.close.iloc[0]
    old = old.copy()
    old["adjclose"] = old.adjclose * f_new / f_old
    df = pd.concat([old[old.day < new.day.iloc[0]], new], ignore_index=True)
    return df.sort_values("day").reset_index(drop=True)


def holidays(days):
    """Weekday market closures between the first and last trading day, from the bars themselves."""
    have = set(days)
    allwd = pd.bdate_range(min(days), max(days)).date
    return {d for d in allwd if d not in have}


# ------------------------------------------------------------------ tagging
def tagger(days, ev):
    """Function (entry_day) -> {version: True if this version would skip the entry}."""
    idx = {d: i for i, d in enumerate(days)}
    closed = holidays(days)
    hol_weeks = {(d.isocalendar()[0], d.isocalendar()[1]) for d in closed}

    def tags(d):
        i = idx[d]
        nxt = days[i + 1] if i + 1 < len(days) else None
        nxt2 = days[i + 2] if i + 2 < len(days) else None
        out = {}
        for s in SETS:
            e = ev[s]
            eve, day = nxt in e, d in e
            out[f"{s} eve"] = eve
            out[f"{s} day"] = day
            out[f"{s} eve+day"] = eve or day
            out[f"{s} next2"] = eve or (nxt2 in e)
        out["hol week"] = (d.isocalendar()[0], d.isocalendar()[1]) in hol_weeks
        nwd = (pd.Timestamp(d) + pd.offsets.BDay(1)).date()
        out["hol eve"] = nwd in closed
        return out
    return tags


VERSIONS = [f"{s} {w}" for s in SETS for w in WINDOWS] + ["hol week", "hol eve"]


# ------------------------------------------------------------------ share trades
def ibs_trades(d, low=0.2, high=0.8, max_hold=5):
    ibs = ((d.close - d.low) / (d.high - d.low)).replace([np.inf, -np.inf], np.nan).values
    out, i, n = [], 0, len(d)
    while i < n - 1:
        if not np.isnan(ibs[i]) and ibs[i] < low:
            j = i + 1
            while j < n - 1 and j - i < max_hold and not ibs[j] > high:
                j += 1
            out.append(dict(entry_day=d.day[i], exit_day=d.day[j], ret=d.adjclose[j] / d.adjclose[i] - 1))
            i = j
        else:
            i += 1
    return out


def share_trades():
    ev = load_events()
    rows = []
    for t in ("SPY", "QQQ", "IWM", "DIA"):
        df = spliced(t)
        start = date(2007, 1, 1) if t != "DIA" else date(2017, 1, 1)
        days = list(df.day)
        tags = tagger(days, ev)
        ind = indicators(df).reset_index(drop=True)
        trades = {}
        for strat, version in (("classic", "classic"), ("loose", "loose"), ("wild", "wild")):
            tr, _ = rule_path(ind, start, version)
            trades[strat] = [dict(entry_day=pd.Timestamp(x["entry_day"]).date(),
                                  exit_day=pd.Timestamp(x["exit_day"]).date(), ret=x["return_pct"] / 100) for x in tr]
        sub = df[df.day >= start].reset_index(drop=True)
        trades["ibs"] = ibs_trades(sub)
        for strat, tr in trades.items():
            for x in tr:
                rows.append(dict(strat=strat, ticker=t, **x, **tags(x["entry_day"])))
    out = pd.DataFrame(rows)
    out["period"] = np.where(out.entry_day < SPLIT, "2007-2018 (older)", "2019-2026 (newer)")
    return out


def pf(r):
    r = np.asarray(r, dtype=float)
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    return round(w / l, 2) if l > 0 else (np.inf if w > 0 else np.nan)


def compare(tr, value_col, costs, label_cols):
    """For each version: no-skip vs kept vs skipped stats. `costs` maps a name to a function(values)->P/L."""
    rows = []
    for keys, g in tr.groupby(label_cols):
        keys = keys if isinstance(keys, tuple) else (keys,)
        for cname, f in costs.items():
            base = f(g[value_col])
            for v in VERSIONS:
                m = g[v].values.astype(bool)
                kept, skip = base[~m], base[m]
                rows.append(dict(zip(label_cols, keys), cost=cname, version=v, n_all=len(base), pf_all=pf(base),
                                 n_skipped=int(m.sum()), pf_skipped=pf(skip),
                                 avg_skipped=round(float(np.mean(skip)), 4) if len(skip) else np.nan,
                                 n_kept=int((~m).sum()), pf_kept=pf(kept),
                                 avg_kept=round(float(np.mean(kept)), 4) if len(kept) else np.nan,
                                 lift=round(pf(kept) - pf(base), 2)))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ option-priced trades (Feb 2024 - Nov 2026)
def option_trades():
    ev = load_events()
    spy = load_csv("data/spy_daily.csv")
    days = list(spy.day)
    tags = tagger(days, ev)
    t = pd.read_csv("results/real_option_trades.csv")
    t = t[(t.status == "ok") & t.strat.isin(["B", "C", "D"])][["strat", "ticker", "entry_day", "pnl_real", "pnl_none"]]
    c2 = pd.read_csv("results/2026-12-05-c2-trades.csv")
    c2 = c2[(c2.status == "ok") & c2.ticker.isin(["DIA", "XLK", "XLV", "XLI"])][["ticker", "entry_day", "pnl_real", "pnl_none"]]
    c2["strat"] = "C2"
    cw = pd.read_csv("results/2026-12-05-research-night-options.csv")
    cw = cw[(cw.status == "ok") & (cw.idea == "C $10 wide")][["ticker", "entry_day", "pnl_real", "pnl_none"]]
    cw["strat"] = "CW"
    out = pd.concat([t, c2, cw], ignore_index=True)
    out["entry_day"] = pd.to_datetime(out.entry_day).dt.date
    out["pnl_double"] = out.pnl_none - 12.0          # $0.06 per leg round trip, 2 legs
    tg = pd.DataFrame([tags(d) for d in out.entry_day])
    out = pd.concat([out.reset_index(drop=True), tg], axis=1)
    out["period"] = np.where(out.entry_day < date(2026, 1, 1), "2024-2025", "2026")
    return out


# ------------------------------------------------------------------ D's SPY first-hour breakout
def breakout_trades():
    ev = load_events()
    days = st.by_day(st.load_intraday("data/spy_1h.csv"))
    daily = st.load_daily("data/spy_daily.csv")
    dl = list(load_csv("data/spy_daily.csv").day)
    tags = tagger(dl, ev)
    rows = []
    for cost in COSTS:
        st.COST = cost
        for dday, r in st.id_orb(days, daily, 1, "middle", "none", 2, "both"):
            if dday not in set(dl):
                continue
            tg = tags(dday)
            # the trade opens and closes on the event day itself: "day" is the only window that applies
            rows.append(dict(cost=cost, day=dday, ret=r, fomc=tg["fomc day"], cpi=tg["cpi day"],
                             jobs=tg["jobs day"], any=tg["any day"], hol=tg["hol week"]))
    st.COST = 0.0001
    out = pd.DataFrame(rows)
    out["period"] = np.where(out.day < date(2026, 2, 1), "built Dec24-Jan26", "unseen Feb-Dec26")
    return out


def breakout_table(b):
    rows = []
    for (cost, per), g in b.groupby(["cost", "period"]):
        for ev in ("fomc", "cpi", "jobs", "any", "hol"):
            m = g[ev].values.astype(bool)
            rows.append(dict(cost=cost, period=per, event=ev, n_all=len(g), pf_all=pf(g.ret),
                             n_event=int(m.sum()), pf_event=pf(g.ret[m]), n_other=int((~m).sum()),
                             pf_other=pf(g.ret[~m]), lift=round(pf(g.ret[~m]) - pf(g.ret), 2)))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ verdict
def verdict(shares, opts):
    """Apply the pre-set candidate/pass rule. Returns one row per strategy x version."""
    sh = shares[shares.cost == "doubled"]
    rows = []
    nearby = {}
    for v in VERSIONS:
        if v.startswith("hol"):
            nearby[v] = [x for x in ("hol week", "hol eve") if x != v]
        else:
            s, w = v.split(" ")
            nearby[v] = [f"{s} {x}" for x in WINDOWS if x != w] + [f"{x} {w}" for x in SETS if x != s]
    omap = {"classic": ["C", "CW", "C2"], "loose": ["B"], "wild": ["D"], "ibs": []}
    for strat in ("classic", "loose", "wild", "ibs"):
        old = sh[(sh.strat == strat) & (sh.period == "2007-2018 (older)")].set_index("version")
        new = sh[(sh.strat == strat) & (sh.period == "2019-2026 (newer)")].set_index("version")
        for v in VERSIONS:
            o, n = old.loc[v], new.loc[v]
            cand = o.n_skipped >= 15 and o.pf_skipped < 1.0 and o.lift >= 0.10
            near_ok = sum(new.loc[x].lift > 0 for x in nearby[v])
            ok_new = n.lift > 0 and n.pf_kept > 1.1 and n.pf_skipped < 1.0
            og = opts[(opts.strat.isin(omap[strat])) & (opts.cost == "doubled") & (opts.version == v)]
            opt_txt = "; ".join(f"{r.strat}: kept {r.pf_kept} / skipped {r.pf_skipped} (n {r.n_skipped})"
                                for r in og.itertuples())
            opt_ok = all((r.pf_skipped <= r.pf_kept) or r.n_skipped == 0 for r in og.itertuples())
            passed = bool(cand and ok_new and near_ok > len(nearby[v]) / 2 and opt_ok)
            rows.append(dict(strat=strat, version=v, older_skipped=int(o.n_skipped), older_pf_skipped=o.pf_skipped,
                             older_lift=o.lift, candidate=bool(cand), newer_skipped=int(n.n_skipped),
                             newer_pf_skipped=n.pf_skipped, newer_pf_kept=n.pf_kept, newer_lift=n.lift,
                             nearby_lifting_newer=f"{near_ok}/{len(nearby[v])}", options=opt_txt,
                             verdict="PASS" if passed else ("candidate, failed check" if cand else "-")))
    return pd.DataFrame(rows)


def sector_check(versions=("jobs eve+day", "any eve")):
    """Follow-up picked AFTER looking (flagged in the write-up): the two versions that looked weak for the dip
    rules, on 5 sector ETFs never used in this test (data/c2, 2017-2026), doubled cost."""
    ev = load_events()
    rows = []
    for t in ("XLK", "XLV", "XLI", "XLF", "XLE"):
        df = load_csv(f"data/c2/{t.lower()}_daily.csv").reset_index(drop=True)
        tags = tagger(list(df.day), ev)
        ind = indicators(df).reset_index(drop=True)
        for strat in ("classic", "loose", "wild"):
            tr, _ = rule_path(ind, date(2017, 1, 1), strat)
            for x in tr:
                tg = tags(pd.Timestamp(x["entry_day"]).date())
                rows.append(dict(strat=strat, ticker=t, ret=x["return_pct"] / 100 - 0.0002,
                                 **{v: tg[v] for v in versions}))
    r = pd.DataFrame(rows)
    out = []
    for s, g in r.groupby("strat"):
        for v in versions:
            m = g[v].values.astype(bool)
            out.append(dict(strat=s, version=v, n_all=len(g), pf_all=pf(g.ret), n_skipped=int(m.sum()),
                            pf_skipped=pf(g.ret[m]), pf_kept=pf(g.ret[~m]), lift=round(pf(g.ret[~m]) - pf(g.ret), 2)))
    return pd.DataFrame(out)


def main():
    pd.set_option("display.width", 250)
    tr = share_trades()
    shares = compare(tr, "ret", {"real": lambda r: r.values - 0.0001, "doubled": lambda r: r.values - 0.0002},
                     ["strat", "period"])
    base = tr.groupby(["strat", "period"]).ret.agg(["count", lambda r: pf(r - 0.0002)])
    print("Share-move trades (doubled cost PF):\n", base, "\n")
    o = option_trades()
    opts = compare(o, "pnl_real", {"real": lambda r: r.values, "doubled": lambda r: o.loc[r.index, "pnl_double"].values},
                   ["strat"])
    opts_per = compare(o, "pnl_real", {"doubled": lambda r: o.loc[r.index, "pnl_double"].values}, ["strat", "period"])
    b = breakout_trades()
    bt = breakout_table(b)
    v = verdict(shares, opts)
    shares.to_csv(f"{OUT}-shares.csv", index=False)
    pd.concat([opts.assign(period="Feb2024-Nov2026"), opts_per]).to_csv(f"{OUT}-options.csv", index=False)
    bt.to_csv(f"{OUT}-breakout.csv", index=False)
    v.to_csv(f"{OUT}-verdict.csv", index=False)
    print(v.to_string(index=False))
    print("\nCandidates:", int(v.candidate.sum()), "of", len(v), "| PASS:", int((v.verdict == "PASS").sum()))
    print("\nBreakout:\n", bt.to_string(index=False))
    sc = sector_check()
    sc.to_csv(f"{OUT}-sectors.csv", index=False)
    print("\nSector ETFs (follow-up, picked after looking):\n", sc.to_string(index=False))
    return tr, shares, o, opts, bt, v


if __name__ == "__main__":
    main()
