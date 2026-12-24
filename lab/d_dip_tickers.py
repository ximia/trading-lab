"""BACKLOG #13: should D's dip part trade only SPY+QQQ (drop IWM and DIA)? Tested by the research rules.

The Dec 4 study (lab/optreal.py) found D's dip spreads made money on SPY+QQQ (PF 1.32 real cost) and lost on IWM+DIA
(0.90), but that split was picked after looking at all of Feb 2024 - Dec 2026. Here the ticker choice is made on the
older part only, and the newer part is the check:

  build    2024-02-20 .. 2025-12-31: every one of the 15 ticker sets of SPY/QQQ/IWM/DIA is scored at doubled cost
           (all 15 count as versions tried) and the best one is picked
  unseen   2026-01-01 .. 2026-12-18: the picked set vs all four (the live rule) vs the left-out tickers
  nearby   entry RSI(2) < 25 / 30 / 35 x hold 2 / 3 / 4 trading days on the picked set (the live rule is 30 / 3)
  shares   the same dip signal on shares, 2006-2016 (data/old), never used above: does the ticker split exist there?

Trades and contracts copy lab/optreal.py: expiration the Friday closest to 14 days out (10-18), ~0.30-delta short put
picked with Black-Scholes (vol = VIX x the ticker's 60-day realized vol / SPY's), long put $5 lower, skip if max risk
> $450, close 2 trading days before expiration, prices = Alpaca daily option bars at the close. Costs per leg, round
trip: $0.03 (real) and $0.06 (doubled, the pass bar). A trade needs real closes for both legs on the entry day.

    python -m lab.d_dip_tickers plan <scratch>                 # trades + contracts missing from data/options/*.csv
    python -m lab.d_dip_tickers bars <out.csv> <saved get_option_bars outputs...>   # compact fetched bars to CSV
    python -m lab.d_dip_tickers run  <scratch>                 # score everything, write results/ CSVs + tables
"""
import glob
import itertools
import json
import math
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.optreal import (CLOSE_WITHIN, SHORT_DELTA, START, _bars_from, bs_put, occ, pick_expiration,
                         pick_strike, price_on, stats)
from lab.rsi2 import indicators

TICKERS = ["SPY", "QQQ", "IWM", "DIA"]
BUILD_END = date(2026, 1, 1)          # entries before this = build; from it = unseen
LIVE = (30, 3)                        # D's live dip rule: RSI(2) < 30, sell after 3 trading days
THRESHOLDS, HOLDS = (25, 30, 35), (2, 3, 4)
WIDTH, CAP = 5, 450
COSTS = {"real": 0.03, "doubled": 0.06}
NEW_BARS = "data/options/ddip_put_bars.csv"
SHARE_COST = 0.0002                   # 0.02% a round trip on shares = doubled (lab.strategies uses 0.01%)
# Market holidays after the last bar in the data: optreal.pick_expiration only steps back from holidays it can see
FUTURE_HOLIDAYS = {date(2026, 12, 25), date(2027, 1, 1)}


def load():
    d = {t: indicators(load_csv(f"data/{t.lower()}_daily.csv")).reset_index(drop=True) for t in TICKERS}
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    for df in d.values():
        df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
    return d, vix


def dip_trades(df, start, thr, hold):
    """RSI(2) < thr at the close -> buy; sell at the close `hold` trading days later (one position at a time)."""
    out, pos = [], None
    for i in range(len(df)):
        r = df.iloc[i]
        if r.day < start:
            continue
        if pos is None:
            if r.rsi2 < thr:
                pos = i
        elif i - pos >= hold:
            out.append((pos, i))
            pos = None
    return out


def build_trades():
    d, vix = load()
    tdays = set(d["SPY"].day)
    order = sorted(tdays)
    spy_rv = d["SPY"].set_index("day").rv60
    rows = []
    for t in TICKERS:
        df = d[t]
        for thr, hold in itertools.product(THRESHOLDS, HOLDS):
            for i, j in dip_trades(df, START, thr, hold):
                e_day, x_rule = df.day.iloc[i], df.day.iloc[j]
                exp_ = pick_expiration(t, e_day, tdays)
                while exp_ in FUTURE_HOLIDAYS:
                    exp_ = date.fromordinal(exp_.toordinal() - 1)
                left = [x for x in order if x <= exp_]
                forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
                x_day = min(x_rule, forced)
                ratio = float(np.clip(df.rv60.iloc[i] / spy_rv[e_day], 0.7, 2.5))
                vol = float(vix.get(e_day, np.nan)) * ratio
                k = pick_strike(float(df.close.iloc[i]), vol, (exp_ - e_day).days, SHORT_DELTA, "put")
                rows.append(dict(ticker=t, thr=thr, hold=hold, entry_day=e_day, exit_day=x_day,
                                 forced=x_day < x_rule, expiration=exp_, dte=(exp_ - e_day).days,
                                 S_entry=round(float(df.close.iloc[i]), 2),
                                 S_exit=round(float(df.loc[df.day == x_day, "close"].iloc[0]), 2),
                                 vol_est=round(vol, 2), short_k=k, long_k=k - WIDTH,
                                 short_sym=occ(t, exp_, k), long_sym=occ(t, exp_, k - WIDTH)))
    return pd.DataFrame(rows)


def load_all_bars():
    """Every saved daily option bar in data/options/*.csv (symbol, day, c, vw, v).
    Intraday files (a `start` column, e.g. *_bars30.csv from Dec 19/21) are skipped: they are not daily closes."""
    out = {}
    for p in sorted(glob.glob("data/options/*.csv")):
        df = pd.read_csv(p)
        if "start" in df.columns or "vw" not in df.columns:
            continue
        for r in df.itertuples():
            out.setdefault(r.symbol, {})[date.fromisoformat(r.day)] = {"c": r.c, "vw": r.vw, "v": r.v}
    return out


def plan(scratch):
    tr = build_trades()
    bars = load_all_bars()
    need = {}
    for r in tr.itertuples():
        for s in (r.short_sym, r.long_sym):
            have = bars.get(s, {})
            if r.entry_day in have and r.exit_day in have:
                continue
            a, b = need.get(s, (r.entry_day, r.exit_day))
            need[s] = (min(a, r.entry_day), max(b, r.exit_day))
    syms = sorted(need, key=lambda s: need[s][0])
    batches, cur = [], []
    for s in syms:                                  # <= 100 symbols, windows of at most ~3 months
        if cur and (len(cur) == 100 or (need[s][0] - need[cur[0]][0]).days > 90):
            batches.append(cur)
            cur = []
        cur.append(s)
    if cur:
        batches.append(cur)
    out = [{"symbols": ",".join(b), "start": str(min(need[s][0] for s in b)),
            "end": str(max(need[s][1] for s in b))} for b in batches]
    os.makedirs(scratch, exist_ok=True)
    tr.to_csv(os.path.join(scratch, "ddip_trades.csv"), index=False)
    with open(os.path.join(scratch, "ddip_batches.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(tr)} trades over {len(THRESHOLDS) * len(HOLDS)} settings x 4 tickers; "
          f"{len(syms)} contracts missing a needed bar; {len(out)} batches")
    return tr, out


def compact(out_csv, files):
    rows = []
    for p in files:
        for sym, bl in _bars_from(p).items():
            for b in bl:
                rows.append(dict(symbol=sym, day=b["t"][:10], c=b["c"], vw=b.get("vw"), v=b.get("v")))
    new = pd.DataFrame(rows)
    if os.path.exists(out_csv):
        new = pd.concat([pd.read_csv(out_csv), new])
    new = new.drop_duplicates(["symbol", "day"], keep="last").sort_values(["symbol", "day"])
    new.to_csv(out_csv, index=False)
    print(f"{out_csv}: {len(new)} bars, {new.symbol.nunique()} contracts")


def price(tr, bars):
    res = []
    for r in tr.itertuples():
        s_in, f1 = price_on(bars, r.short_sym, r.entry_day)
        l_in, f2 = price_on(bars, r.long_sym, r.entry_day)
        s_out, f3 = price_on(bars, r.short_sym, r.exit_day)
        l_out, f4 = price_on(bars, r.long_sym, r.exit_day)
        row = r._asdict()
        row.pop("Index", None)
        row["flags"] = ",".join(sorted({f for f in (f1, f2, f3, f4) if f}))
        if f1 or f2 or s_out is None or l_out is None:
            row["status"] = "no price"
            res.append(row)
            continue
        credit = s_in - l_in
        risk = (WIDTH - credit) * 100
        # a $5 spread can't cost more than $5 to close: leg closes printed at different times can say more
        row.update(credit=round(credit, 2), exit_debit=round(min(max(s_out - l_out, 0.0), WIDTH), 2),
                   max_risk=round(risk), debit_over_width=bool(s_out - l_out > WIDTH))
        if credit <= 0 or risk > CAP:
            row["status"] = "skipped (limit)" if credit > 0 else "skipped (no credit)"
            res.append(row)
            continue
        row["status"] = "ok"
        for name, c in COSTS.items():
            row[f"pnl_{name}"] = round((credit - row["exit_debit"]) * 100 - 2 * c * 100, 2)
        res.append(row)
    df = pd.DataFrame(res)
    df["period"] = np.where(df.entry_day < BUILD_END, "build", "unseen")
    return df


def st(g, col="pnl_doubled"):
    return stats(g[col], g.exit_day) if len(g) else dict(n=0)


def fmt(s):
    if not s.get("n"):
        return "0 trades"
    pf = "no losses" if s["pf"] == float("inf") else s["pf"]
    return f"{s['n']} / {s['avg']:+.1f} / {pf}"


def share_check():
    """Same dip signal on shares, 2006-2016 (data/old): per ticker, doubled share cost."""
    rows = []
    for t in TICKERS:
        df = indicators(load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv")).reset_index(drop=True)
        for thr, hold in itertools.product(THRESHOLDS, HOLDS):
            rets = [df.adjclose.iloc[j] / df.adjclose.iloc[i] - 1 - SHARE_COST
                    for i, j in dip_trades(df, df.day.iloc[0], thr, hold)]
            r = pd.Series(rets)
            w, l = r[r > 0].sum(), -r[r < 0].sum()
            rows.append(dict(ticker=t, thr=thr, hold=hold, n=len(r), avg_pct=round(100 * r.mean(), 3),
                             pf=round(w / l, 2) if l > 0 else float("inf")))
    return pd.DataFrame(rows)


def run(scratch):
    tr = build_trades()
    pr = price(tr, load_all_bars())
    os.makedirs("results", exist_ok=True)
    pr.to_csv("results/2026-12-18-d-dip-tickers-trades.csv", index=False)
    live = pr[(pr.thr == LIVE[0]) & (pr.hold == LIVE[1])]
    ok = live[live.status == "ok"]
    lines = ["## Coverage (live rule 30 / 3)", "", "| Ticker | Signals | Priced | No price | Over the cap / no credit |",
             "| --- | --- | --- | --- | --- |"]
    for t in TICKERS:
        g = live[live.ticker == t]
        lines.append(f"| {t} | {len(g)} | {(g.status == 'ok').sum()} | {(g.status == 'no price').sum()} | "
                     f"{g.status.str.startswith('skipped').sum()} |")
    # 1. ticker choice on build only
    sets = []
    for n in range(1, 5):
        for combo in itertools.combinations(TICKERS, n):
            b = ok[(ok.period == "build") & ok.ticker.isin(combo)]
            u = ok[(ok.period == "unseen") & ok.ticker.isin(combo)]
            sb, su = st(b), st(u)
            sets.append(dict(set="+".join(combo), build_n=sb.get("n", 0), build_avg=sb.get("avg"),
                             build_pf=sb.get("pf"), build_pf_real=st(b, "pnl_real").get("pf"),
                             unseen_n=su.get("n", 0), unseen_avg=su.get("avg"), unseen_pf=su.get("pf"),
                             unseen_pf_real=st(u, "pnl_real").get("pf"), unseen_dd=su.get("worst_dd")))
    sets = pd.DataFrame(sets).sort_values("build_pf", ascending=False).reset_index(drop=True)
    sets.to_csv("results/2026-12-18-d-dip-tickers-sets.csv", index=False)
    pick = sets.iloc[0]["set"].split("+")
    lines += ["", "## 1. Ticker sets: build 2024-02..2025-12 (picks) vs unseen 2026, doubled cost",
              "Trades / avg $ / PF. Sorted by build PF; the top row is the pick.", "",
              "| Set | Build doubled | Build real PF | Unseen doubled | Unseen real PF | Unseen worst DD |",
              "| --- | --- | --- | --- | --- | --- |"]
    for r in sets.itertuples():
        lines.append(f"| {r.set} | {r.build_n} / {r.build_avg:+.1f} / {r.build_pf} | {r.build_pf_real} | "
                     f"{r.unseen_n} / {(r.unseen_avg or 0):+.1f} / {r.unseen_pf} | {r.unseen_pf_real} | {r.unseen_dd} |")
    # 2. per ticker by period
    lines += ["", "## 2. Per ticker, live rule (trades / avg $ / PF)", "",
              "| Ticker | Build real | Build doubled | Unseen real | Unseen doubled |", "| --- | --- | --- | --- | --- |"]
    for t in TICKERS:
        g = ok[ok.ticker == t]
        b, u = g[g.period == "build"], g[g.period == "unseen"]
        lines.append(f"| {t} | {fmt(st(b, 'pnl_real'))} | {fmt(st(b))} | {fmt(st(u, 'pnl_real'))} | {fmt(st(u))} |")
    # 3. nearby settings on the picked set
    near = []
    allok = pr[(pr.status == "ok") & pr.ticker.isin(pick)]
    for thr, hold in itertools.product(THRESHOLDS, HOLDS):
        g = allok[(allok.thr == thr) & (allok.hold == hold)]
        b, u = g[g.period == "build"], g[g.period == "unseen"]
        near.append(dict(thr=thr, hold=hold, all_doubled=fmt(st(g)), build_doubled=fmt(st(b)), unseen_doubled=fmt(st(u)),
                         all_pf=st(g).get("pf"), unseen_pf=st(u).get("pf"), unseen_real_pf=st(u, "pnl_real").get("pf")))
    near = pd.DataFrame(near)
    near.to_csv("results/2026-12-18-d-dip-tickers-nearby.csv", index=False)
    lines += ["", f"## 3. Nearby settings on {'+'.join(pick)} (trades / avg $ / PF, doubled cost)", "",
              "| RSI(2) < | Hold | All | Build | Unseen | Unseen real PF |", "| --- | --- | --- | --- | --- | --- |"]
    for r in near.itertuples():
        lines.append(f"| {r.thr} | {r.hold} | {r.all_doubled} | {r.build_doubled} | {r.unseen_doubled} | {r.unseen_real_pf} |")
    # 4. shares 2006-2016
    sh = share_check()
    sh.to_csv("results/2026-12-18-d-dip-tickers-shares.csv", index=False)
    lines += ["", "## 4. Shares 2006-2016 (never used above), 0.02% a round trip: trades / avg % / PF", "",
              "| Ticker | " + " | ".join(f"{a}/{b}" for a, b in itertools.product(THRESHOLDS, HOLDS)) + " |",
              "| --- |" + " --- |" * 9]
    for t in TICKERS:
        g = sh[sh.ticker == t]
        lines.append(f"| {t} | " + " | ".join(f"{r.n} / {r.avg_pct:+.2f} / {r.pf}" for r in g.itertuples()) + " |")
    text = "\n".join(lines)
    with open(os.path.join(scratch, "ddip_tables.md"), "w") as f:
        f.write(text + "\n")
    print(text)
    return pr, sets, near, sh


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "plan":
        plan(sys.argv[2])
    elif cmd == "bars":
        compact(sys.argv[2], sys.argv[3:])
    elif cmd == "run":
        run(sys.argv[2])
