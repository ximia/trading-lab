"""BACKLOG #21 (evening research, Dec 24 2026): should B and D skip a NEW dip trade when a big event is tomorrow?

The lead came from #11 (lab/event_days.py, Dec 7): B's and D's dip entries made the day BEFORE an FOMC decision, CPI or
jobs report (the trade holds through the news) looked worse on 2019-2026 shares and on option-priced trades. But it was
found AFTER looking, and on 2007-2018 shares the same trades made money. This test settles it with checks that were
fixed before running anything tonight:

  rule      skip a new B Loose (RSI(2) < 25) or D dip (RSI(2) < 30) entry when EVENT is on the next trading day
  versions  the lead "any eve" (FOMC, CPI or jobs tomorrow) and its 5 neighbours: fomc eve, cpi eve, jobs eve,
            any eve+day (event tomorrow or today), any next2 (event in the next 2 trading days)
            = 6 versions x 2 strategies = 12 (the 6 per strategy are reused as "nearby")
  step 1    BUILD 2007-2018, shares (SPY, QQQ, IWM; DIA from 2017), doubled cost 0.02%: candidate = >= 15 skipped
            trades, skipped PF < 1.0 and kept PF at least 0.10 above no skip (#11's rule, unchanged)
  step 2    UNSEEN instruments: 5 sector ETFs never used for this question (XLB, XLC, XLP, XLU, XLY; data/c2, entries
            2017-2026; XLC from 2019): same rule must hold (skipped PF < 1.0 and kept > no skip)
  step 3    option-priced B and D spreads Feb 2024-Dec 2026 (the #28 trade file, live rules, doubled cost): skipped
            trades must not beat the kept ones (2019-2026 shares and 2024-25 options were already seen by #11)
  step 4    luck check: how often does a RANDOM set of the same number of trades look as bad as the skipped ones?
            (10,000 draws; p < 0.10 on the unseen sector ETFs needed)
  pass      step 1 candidate AND steps 2-4 agree AND most neighbours lift kept PF on the unseen ETFs
  info      2019-2026 shares (seen by #11), live B/D spreads from the ledger (too few to decide anything)

    python -m lab.event_eve        # prints the tables, writes results/2026-12-24-event-eve*.csv
"""
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.event_days import load_events, pf, share_trades, tagger
from lab.rsi2 import indicators, rule_path

VERSIONS = ["any eve", "fomc eve", "cpi eve", "jobs eve", "any eve+day", "any next2"]
STRATS = {"loose": "B", "wild": "D"}
SECTORS = ("XLB", "XLC", "XLP", "XLU", "XLY")
COST = 0.0002                       # doubled share cost per round trip
DRAWS, SEED = 10_000, 21
OUT = "results/2026-12-24-event-eve"


def luck_p(values, mask, draws=DRAWS, seed=SEED):
    """Share of random subsets (same size as the skipped set) whose PF is as low as the skipped trades' PF."""
    v = np.asarray(values, dtype=float)
    m = np.asarray(mask, dtype=bool)
    k = int(m.sum())
    if k == 0 or k == len(v):
        return np.nan
    obs = pf(v[m])
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(draws):
        s = v[rng.choice(len(v), size=k, replace=False)]
        if pf(s) <= obs:
            hits += 1
    return round(hits / draws, 3)


def table(df, value, groups, luck=False):
    rows = []
    for keys, g in df.groupby(groups):
        keys = keys if isinstance(keys, tuple) else (keys,)
        vals = g[value].values
        for ver in VERSIONS:
            m = g[ver].values.astype(bool)
            row = dict(zip(groups, keys), version=ver, n_all=len(g), pf_all=pf(vals), n_skipped=int(m.sum()),
                       pf_skipped=pf(vals[m]), avg_skipped=round(float(vals[m].mean()), 5) if m.any() else np.nan,
                       pf_kept=pf(vals[~m]), avg_kept=round(float(vals[~m].mean()), 5) if (~m).any() else np.nan)
            row["lift"] = round(row["pf_kept"] - row["pf_all"], 2)
            if luck:
                row["luck_p"] = luck_p(vals, m)
            rows.append(row)
    return pd.DataFrame(rows)


def shares():
    """#11's share trades (SPY, QQQ, IWM, DIA; 2007-2026) for B's and D's rules, doubled cost."""
    t = share_trades()
    t = t[t.strat.isin(list(STRATS))].copy()
    t["ret_d"] = t.ret - COST
    return t


def sector_trades(tickers=SECTORS):
    ev = load_events()
    rows = []
    for t in tickers:
        df = load_csv(f"data/c2/{t.lower()}_daily.csv").reset_index(drop=True)
        tags = tagger(list(df.day), ev)
        ind = indicators(df).reset_index(drop=True)
        for strat in STRATS:
            tr, _ = rule_path(ind, date(2017, 1, 1), strat)
            for x in tr:
                tg = tags(pd.Timestamp(x["entry_day"]).date())
                rows.append(dict(strat=strat, ticker=t, entry_day=pd.Timestamp(x["entry_day"]).date(),
                                 ret_d=x["return_pct"] / 100 - COST, **{v: tg[v] for v in VERSIONS}))
    return pd.DataFrame(rows)


def option_trades(path="results/2026-12-23-dip-trend-trades.csv.gz"):
    """Option-priced B and D dip spreads (live rules, no filter) from #28, tagged with the event windows."""
    ev = load_events()
    days = list(load_csv("data/spy_daily.csv").day)
    tags = tagger(days, ev)
    t = pd.read_csv(path)
    t = t[(t.filt == "none") & (t.hold == 3) & (t.status == "ok")].copy()
    b = t[(t.thr == 25) & t.ticker.isin(["SPY", "QQQ"])].assign(strat="loose")
    d = t[t.thr == 30].assign(strat="wild")
    o = pd.concat([b, d], ignore_index=True)
    o["entry_day"] = pd.to_datetime(o.entry_day).dt.date
    tg = pd.DataFrame([{v: tags(x)[v] for v in VERSIONS} for x in o.entry_day])
    o = pd.concat([o.reset_index(drop=True), tg], axis=1)
    o["period"] = np.where(o.entry_day < date(2026, 1, 1), "2024-2025", "2026")
    return o


def live_trades(path="ledger/trades.csv"):
    ev = load_events()
    days = list(load_csv("data/spy_daily.csv").day)
    tags = tagger(days, ev)
    led = pd.read_csv(path)
    led = led[led.strategy_tag.isin(["lps", "wdip"]) & led.pnl_usd.notna()].copy()
    led["entry_day"] = pd.to_datetime(led.opened).dt.date
    led["strat"] = led.strategy_tag.map({"lps": "loose", "wdip": "wild"})
    led["pnl"] = led.pnl_usd.astype(float)
    tg = pd.DataFrame([{v: tags(x)[v] for v in VERSIONS} for x in led.entry_day])
    return pd.concat([led.reset_index(drop=True), tg], axis=1)


def verdict(build, sect, opts):
    rows = []
    for strat in STRATS:
        for ver in VERSIONS:
            b = build[(build.strat == strat) & (build.version == ver)].iloc[0]
            s = sect[(sect.strat == strat) & (sect.version == ver)].iloc[0]
            o = opts[(opts.strat == strat) & (opts.version == ver)].iloc[0]
            cand = b.n_skipped >= 15 and b.pf_skipped < 1.0 and b.lift >= 0.10
            sect_ok = s.pf_skipped < 1.0 and s.lift > 0
            opt_ok = not (o.n_skipped and o.pf_skipped > o.pf_kept)
            luck_ok = s.luck_p < 0.10
            near = sect[(sect.strat == strat) & (sect.version != ver)]
            near_ok = int((near.lift > 0).sum())
            passed = bool(cand and sect_ok and opt_ok and luck_ok and near_ok > len(near) / 2)
            rows.append(dict(strat=strat, bot=STRATS[strat], version=ver,
                             build_skipped=int(b.n_skipped), build_pf_skipped=b.pf_skipped, build_lift=b.lift,
                             candidate=bool(cand), sectors_skipped=int(s.n_skipped),
                             sectors_pf_skipped=s.pf_skipped, sectors_lift=s.lift, sectors_luck_p=s.luck_p,
                             options_skipped=int(o.n_skipped), options_pf_skipped=o.pf_skipped,
                             options_pf_kept=o.pf_kept, nearby_lifting_sectors=f"{near_ok}/{len(near)}",
                             verdict="PASS" if passed else ("candidate, failed a check" if cand else "FAIL (build)")))
    return pd.DataFrame(rows)


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    sh = shares()
    sh_tab = table(sh, "ret_d", ["strat", "period"], luck=True)
    print("Shares SPY/QQQ/IWM/DIA, doubled cost (2007-2018 = build; 2019-2026 = seen by #11):")
    print(sh_tab.to_string(index=False), "\n")
    se = sector_trades()
    se_tab = table(se, "ret_d", ["strat"], luck=True)
    print("UNSEEN sector ETFs XLB/XLC/XLP/XLU/XLY 2017-2026, doubled cost:")
    print(se_tab.to_string(index=False), "\n")
    se_by = table(se, "ret_d", ["strat", "ticker"])
    op = option_trades()
    op_tab = table(op, "pnl_doubled", ["strat"], luck=True)
    op_per = table(op, "pnl_doubled", ["strat", "period"])
    print("Option-priced B/D spreads Feb 2024-Dec 2026, doubled cost ($):")
    print(op_tab.to_string(index=False), "\n")
    print(op_per[op_per.version == "any eve"].to_string(index=False), "\n")
    lv = live_trades()
    print("Live B/D spreads (ledger):")
    print(lv[["opened", "strategy_tag", "ticker", "pnl", "any eve", "fomc eve", "cpi eve", "jobs eve"]].to_string(index=False), "\n")
    build = sh_tab[sh_tab.period == "2007-2018 (older)"]
    v = verdict(build, se_tab, op_tab)
    print("Verdict:")
    print(v.to_string(index=False))
    sh_tab.to_csv(f"{OUT}-shares.csv", index=False)
    pd.concat([se_tab.assign(ticker="all"), se_by], ignore_index=True).to_csv(f"{OUT}-sectors.csv", index=False)
    pd.concat([op_tab.assign(period="all"), op_per], ignore_index=True).to_csv(f"{OUT}-options.csv", index=False)
    v.to_csv(f"{OUT}-verdict.csv", index=False)
    return v


if __name__ == "__main__":
    main()
