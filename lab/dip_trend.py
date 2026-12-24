"""BACKLOG #28: B and D dip spreads only when the index is ABOVE its long average (the trend filter B and D lack).

B Loose (RSI(2) < 25, sell after 3 trading days, SPY + QQQ) and D's dip (RSI(2) < 30, 3 days, SPY/QQQ/IWM/DIA) open a
$5 put credit spread on any dip. C, the one strategy that passed everything, only buys dips above the 200-day. Live,
B's 4 and D's 3 dip spreads were all opened under the 200-day and all lost. Does a trend filter fix B and D?

Trades and contracts copy lab/d_dip_tickers.py (which copies lab/optreal.py): expiration the Friday closest to 14 days
(10-18), ~0.30-delta short put picked with Black-Scholes, long put $5 lower, skip if max risk > $450, close 2 trading
days before expiration, prices = Alpaca daily option bars at the close (every saved bar in data/options/*.csv; no new
data). The filter is applied INSIDE the signal loop (one position per ticker at a time), so a skipped dip can free a
later entry, as it would live.

  filters  none (the live rules) and close above its L-day average, L = 100 / 150 / 200 / 250, by 0% or 1%
           (8 filters; the backlog's idea is 200 / 0%, C's filter)
  build    entries 2024-02-20 .. 2025-12-31: the 8 filters are scored per strategy at doubled cost ($0.06 a leg,
           round trip) and the best build PF is the pick (16 versions compete: 8 filters x B, D)
  unseen   entries 2026-01-01 .. last priced entry: the pick vs no filter (the live rule) vs the skipped trades
  nearby   the pick's filter with RSI(2) < 25 / 30 / 35 x hold 2 / 3 / 4 days, and the other filters, on unseen data
  costs    real $0.03, doubled $0.06 (pass bar), live $0.16 a leg round trip (= the $32 a round trip measured on the
           first live fills, weekly review Dec 19)
  overlap  share of the kept trades entered on a day C signals too (RSI(2) < 10 above the 200-day)
  shares   the same dips on shares 2006-2016 (data/old, never used above), above vs under the 200-day, 0.02% cost

    python -m lab.dip_trend run          # writes results/2026-12-23-dip-trend-*.csv(.gz) and prints the tables
"""
import itertools
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

from lab.d_dip_tickers import FUTURE_HOLIDAYS, SHARE_COST, WIDTH, fmt, load, load_all_bars, price, st
from lab.data import load_csv
from lab.optreal import CLOSE_WITHIN, SHORT_DELTA, START, occ, pick_expiration, pick_strike
from lab.rsi2 import indicators

BUILD_END = date(2026, 1, 1)
STRATS = {"B": dict(tickers=["SPY", "QQQ"], thr=25, hold=3),            # live B Loose
          "D": dict(tickers=["SPY", "QQQ", "IWM", "DIA"], thr=30, hold=3)}  # live D dip
LENGTHS, MARGINS = (100, 150, 200, 250), (0.0, 0.01)
FILTERS = ["none"] + [f"above{L}" + ("+1%" if m else "") for L in LENGTHS for m in MARGINS]
THRESHOLDS, HOLDS = (25, 30, 35), (2, 3, 4)
LIVE_COST = 0.16
OUT = "results/2026-12-23-dip-trend"


def filt_mask(df, name):
    if name == "none":
        return pd.Series(True, index=df.index)
    L = int(name[5:].split("+")[0])
    m = 0.01 if name.endswith("+1%") else 0.0
    sma = df.adjclose.rolling(L).mean()
    return (df.adjclose > sma * (1 + m)) & sma.notna()


def dip_trades(df, start, thr, hold, ok):
    """RSI(2) < thr at the close AND the filter says yes -> buy; sell `hold` trading days later (one at a time)."""
    out, pos = [], None
    for i in range(len(df)):
        if df.day.iat[i] < start:
            continue
        if pos is None:
            if df.rsi2.iat[i] < thr and ok.iat[i]:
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
    for t, df in d.items():
        df["sma200"] = df.adjclose.rolling(200).mean()
        masks = {f: filt_mask(df, f) for f in FILTERS}
        for f, thr, hold in itertools.product(FILTERS, THRESHOLDS, HOLDS):
            for i, j in dip_trades(df, START, thr, hold, masks[f]):
                e_day, x_rule = df.day.iat[i], df.day.iat[j]
                exp_ = pick_expiration(t, e_day, tdays)
                while exp_ in FUTURE_HOLIDAYS:
                    exp_ = date.fromordinal(exp_.toordinal() - 1)
                left = [x for x in order if x <= exp_]
                forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
                x_day = min(x_rule, forced)
                ratio = float(np.clip(df.rv60.iat[i] / spy_rv[e_day], 0.7, 2.5))
                vol = float(vix.get(e_day, np.nan)) * ratio
                k = pick_strike(float(df.close.iat[i]), vol, (exp_ - e_day).days, SHORT_DELTA, "put")
                rows.append(dict(ticker=t, filt=f, thr=thr, hold=hold, entry_day=e_day, exit_day=x_day,
                                 forced=x_day < x_rule, expiration=exp_, dte=(exp_ - e_day).days,
                                 S_entry=round(float(df.close.iat[i]), 2),
                                 S_exit=round(float(df.loc[df.day == x_day, "close"].iloc[0]), 2),
                                 vol_est=round(vol, 2), short_k=k, long_k=k - WIDTH,
                                 short_sym=occ(t, exp_, k), long_sym=occ(t, exp_, k - WIDTH),
                                 rsi2=round(float(df.rsi2.iat[i]), 2),
                                 above200=bool(df.adjclose.iat[i] > df.sma200.iat[i]),
                                 c_day=bool(df.rsi2.iat[i] < 10 and df.adjclose.iat[i] > df.sma200.iat[i])))
    return pd.DataFrame(rows)


def score(pr):
    ok = pr[pr.status == "ok"].copy()
    ok["pnl_live"] = ((ok.credit - ok.exit_debit) * 100 - 2 * LIVE_COST * 100).round(2)
    return ok


def sel(ok, strat, filt, thr=None, hold=None, period=None):
    s = STRATS[strat]
    g = ok[ok.ticker.isin(s["tickers"]) & (ok.filt == filt) & (ok.thr == (thr or s["thr"]))
           & (ok.hold == (hold or s["hold"]))]
    return g if period is None else g[g.period == period]


def share_check():
    """Live B and D dips on shares 2006-2016, split by close vs the 200-day at entry (no filter in the loop)."""
    rows = []
    for strat, s in STRATS.items():
        for t in s["tickers"]:
            df = indicators(load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv")).reset_index(drop=True)
            allok = pd.Series(True, index=df.index)
            for i, j in dip_trades(df, df.day.iat[0], s["thr"], s["hold"], allok):
                if np.isnan(df.sma200.iat[i]):
                    continue
                rows.append(dict(strat=strat, ticker=t, entry_day=df.day.iat[i],
                                 side="above" if df.adjclose.iat[i] > df.sma200.iat[i] else "under",
                                 ret=df.adjclose.iat[j] / df.adjclose.iat[i] - 1 - SHARE_COST))
    return pd.DataFrame(rows)


def pf(x):
    x = pd.Series(x, dtype=float)
    w, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(w / l, 2) if l > 0 else float("inf")


def run():
    tr = build_trades()
    pr = price(tr, load_all_bars())
    pr["period"] = np.where(pr.entry_day < BUILD_END, "build", "unseen")
    ok = score(pr)
    last = ok.entry_day.max()
    pr.to_csv(f"{OUT}-trades.csv.gz", index=False)  # ~4 MB plain: kept gzipped
    L = [f"Priced entries {START} .. {last}; build < {BUILD_END}, unseen after. Trades / avg $ / PF.", ""]

    # coverage of the live rules
    L += ["## Coverage (live rules, no filter)", "", "| Strat | Signals | Priced | No price | Skipped (cap / credit) |",
          "| --- | --- | --- | --- | --- |"]
    for k, s in STRATS.items():
        g = pr[pr.ticker.isin(s["tickers"]) & (pr.filt == "none") & (pr.thr == s["thr"]) & (pr.hold == s["hold"])]
        L.append(f"| {k} | {len(g)} | {(g.status == 'ok').sum()} | {(g.status == 'no price').sum()} | "
                 f"{g.status.str.startswith('skipped').sum()} |")

    # 1. the 8 filters (+ none) per strategy, picked on build at doubled cost
    vers, picks = [], {}
    for k in STRATS:
        for f in FILTERS:
            b, u = sel(ok, k, f, period="build"), sel(ok, k, f, period="unseen")
            sb, su = st(b), st(u)
            vers.append(dict(strat=k, filt=f, build_n=sb.get("n", 0), build_avg=sb.get("avg"), build_pf=sb.get("pf"),
                             build_pf_real=st(b, "pnl_real").get("pf"), build_dd=sb.get("worst_dd"),
                             unseen_n=su.get("n", 0), unseen_avg=su.get("avg"), unseen_pf=su.get("pf"),
                             unseen_pf_real=st(u, "pnl_real").get("pf"), unseen_pf_live=st(u, "pnl_live").get("pf"),
                             unseen_dd=su.get("worst_dd")))
        cand = [v for v in vers if v["strat"] == k and v["filt"] != "none"]
        picks[k] = max(cand, key=lambda v: (v["build_pf"] or 0))["filt"]
    vers = pd.DataFrame(vers)
    vers.to_csv(f"{OUT}-versions.csv", index=False)
    L += ["", "## 1. Filters: build (picks) vs unseen, doubled cost", "",
          "| Strat | Filter | Build doubled | Build real PF | Build worst DD | Unseen doubled | Unseen real PF | "
          "Unseen live-cost PF | Unseen worst DD |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in vers.itertuples():
        mark = " (pick)" if picks[r.strat] == r.filt else (" (live)" if r.filt == "none" else "")
        L.append(f"| {r.strat} | {r.filt}{mark} | {r.build_n} / {(r.build_avg or 0):+.1f} / {r.build_pf} | "
                 f"{r.build_pf_real} | {r.build_dd} | {r.unseen_n} / {(r.unseen_avg or 0):+.1f} / {r.unseen_pf} | "
                 f"{r.unseen_pf_real} | {r.unseen_pf_live} | {r.unseen_dd} |")

    # 2. what the filter skips: live-rule trades split by above/under the 200-day at entry
    L += ["", "## 2. Live rules split by close vs 200-day at entry (no filter; doubled cost)", "",
          "| Strat | Side | Build | Unseen | All | All at live cost |", "| --- | --- | --- | --- | --- | --- |"]
    for k in STRATS:
        g = sel(ok, k, "none")
        for side, h in (("above", g[g.above200]), ("under", g[~g.above200])):
            L.append(f"| {k} | {side} | {fmt(st(h[h.period == 'build']))} | {fmt(st(h[h.period == 'unseen']))} | "
                     f"{fmt(st(h))} | {fmt(st(h, 'pnl_live'))} |")

    # 3. nearby on unseen for each pick
    near = []
    for k, f in picks.items():
        for thr, hold in itertools.product(THRESHOLDS, HOLDS):
            g = sel(ok, k, f, thr, hold)
            b, u = g[g.period == "build"], g[g.period == "unseen"]
            near.append(dict(strat=k, filt=f, thr=thr, hold=hold, build=fmt(st(b)), unseen=fmt(st(u)),
                             build_pf=st(b).get("pf"), unseen_pf=st(u).get("pf"), unseen_n=st(u).get("n", 0),
                             unseen_pf_real=st(u, "pnl_real").get("pf"), unseen_pf_live=st(u, "pnl_live").get("pf")))
    near = pd.DataFrame(near)
    near.to_csv(f"{OUT}-nearby.csv", index=False)
    L += ["", "## 3. Nearby settings with the picked filter (doubled cost)", "",
          "| Strat | Filter | RSI(2) < | Hold | Build | Unseen | Unseen real PF | Unseen live PF |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in near.itertuples():
        L.append(f"| {r.strat} | {r.filt} | {r.thr} | {r.hold} | {r.build} | {r.unseen} | {r.unseen_pf_real} | "
                 f"{r.unseen_pf_live} |")

    # 4. overlap with C for the picks (all periods)
    L += ["", "## 4. Overlap with C (kept trades entered on a C signal day: RSI(2) < 10 above the 200-day)", ""]
    for k, f in picks.items():
        g = sel(ok, k, f)
        cd = g[g.c_day]
        L.append(f"- {k} {f}: {len(cd)} of {len(g)} kept trades on C days; C-day trades {fmt(st(cd))}, "
                 f"the rest {fmt(st(g[~g.c_day]))} (doubled cost)")

    # 5. shares 2006-2016
    sh = share_check()
    sh.to_csv(f"{OUT}-shares.csv", index=False)
    L += ["", "## 5. Shares 2006-2016 (never used above), 0.02% a round trip: trades / avg % / PF", "",
          "| Strat | Ticker | Above the 200-day | Under the 200-day |", "| --- | --- | --- | --- |"]
    for (k, t), g in sh.groupby(["strat", "ticker"], sort=False):
        a, u = g[g.side == "above"].ret, g[g.side == "under"].ret
        L.append(f"| {k} | {t} | {len(a)} / {100 * a.mean():+.2f} / {pf(a)} | {len(u)} / {100 * u.mean():+.2f} / {pf(u)} |")
    for k in STRATS:
        g = sh[sh.strat == k]
        a, u = g[g.side == "above"].ret, g[g.side == "under"].ret
        L.append(f"| {k} | all | {len(a)} / {100 * a.mean():+.2f} / {pf(a)} | {len(u)} / {100 * u.mean():+.2f} / {pf(u)} |")
    text = "\n".join(L)
    print(text)
    print("picks:", picks)
    return pr, ok, vers, near, sh, picks


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
