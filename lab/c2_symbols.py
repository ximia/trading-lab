"""BACKLOG #15: "C2" = C Big's exact rules on more symbols, priced with REAL option prices.

C asked (Dec 5): keep C as it is and test a copy on more symbols so it trades more often.
Same method as lab/optreal.py (results/2026-12-04-real-option-prices.md); nothing tuned:
  rules      classic RSI-2 (RSI(2) < 10 and close above the 200-day average; exit when the close is above the
             5-day average or after 10 days), entry/exit at the daily close, Feb 20 2024 - Nov 2026
  contract   Friday expiration closest to 14 days (10-18), short put ~0.30 delta, long put $5 lower, close with
             2 trading days left; skip if max risk > $450 or no credit (C's live limits)
  tickers    DIA, XLK, XLF, XLE, XLV, XLI, AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA (all new to the C rules:
             the whole window is unseen data for them)
Differences forced by the new tickers (not tuning):
  - splits: Yahoo closes are split-adjusted, so strikes use the real price of the day (close x later split
    ratios). A trade that spans a split is dropped (the contract symbol changes).
  - strike grid: stocks list strikes every $1, $2.50 or $5, so each short put is tried on all three grids and the
    one closest to the model strike with real prices on both legs is used.
  - vol estimate: VIX x (ticker's 60-day realized vol / SPY's), clipped 0.5-5 (optreal clipped 0.7-2.5, too
    tight for single stocks). The delta each short put really had is backed out of its price and reported.

    python -m lab.c2_symbols plan  <dir>              # trades, candidate contracts, fetch batches
    python -m lab.c2_symbols price <dir> [files...]   # score from saved get_option_bars outputs
    python -m lab.c2_symbols price <dir> data/options/c2_put_bars.csv   # re-run from the saved bars

Data: daily bars in data/c2/<ticker>_daily.csv (Yahoo, split-adjusted, 2016-2026; DIA from data/), option bars in
data/options/c2_put_bars.csv. Results: results/2026-12-05-c2-more-symbols.md.
"""
import glob
import json
import math
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.optreal import (COSTS, CLOSE_WITHIN, SHORT_DELTA, implied_put_delta, load_bars, occ, pick_expiration,
                         price_on, stats)
from lab.rsi2 import bs_put, indicators, pick_strike, rule_path

START = date(2024, 2, 20)
SPLIT_DAY = date(2026, 1, 1)
ETFS = ["DIA", "XLK", "XLF", "XLE", "XLV", "XLI"]
STOCKS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
TICKERS = ETFS + STOCKS
W, CAP = 5, 450
SPLITS = {"NVDA": [(date(2024, 6, 10), 10)], "XLK": [(date(2025, 12, 5), 2)], "XLE": [(date(2025, 12, 5), 2)]}


def daily(t, folder):
    p = os.path.join(folder, f"{t.lower()}_recent.csv")
    for alt in (f"data/c2/{t.lower()}_daily.csv", f"data/{t.lower()}_daily.csv"):
        if not os.path.exists(p):
            p = alt
    df = indicators(load_csv(p)).reset_index(drop=True)
    df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
    return df


def split_factor(t, day):
    f = 1
    for d, ratio in SPLITS.get(t, []):
        if day < d:
            f *= ratio
    return f


def spans_split(t, a, b):
    return any(a < d <= b for d, _ in SPLITS.get(t, []))


def grids(price):
    return [0.5, 1.0] if price < 60 else [1.0, 2.5, 5.0]


def snap(k, g):
    return round(round(k / g) * g, 2)


def plan(folder):
    spy = indicators(load_csv("data/spy_daily.csv")).reset_index(drop=True)
    spy["rv60"] = np.log(spy.close).diff().rolling(60).std() * math.sqrt(252)
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    tdays = sorted(set(spy.day))
    tset = set(tdays)
    rows = []
    for t in TICKERS:
        df = daily(t, folder)
        trades, _ = rule_path(df, START, "classic")
        for tr in trades:
            e_day, x_rule = date.fromisoformat(tr["entry_day"]), date.fromisoformat(tr["exit_day"])
            exp_ = pick_expiration(t, e_day, tset)
            left = [x for x in tdays if x <= exp_]
            forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
            x_day = min(x_rule, forced)
            r = df[df.day == e_day].iloc[0]
            f_in, f_out = split_factor(t, e_day), split_factor(t, x_day)
            S = float(r.close) * f_in
            S_x = float(df.loc[df.day == x_day, "close"].iloc[0]) * f_out
            ratio = float(np.clip(r.rv60 / spy.loc[spy.day == e_day, "rv60"].iloc[0], 0.5, 5.0))
            vol = float(vix.get(e_day, np.nan)) * ratio
            dte = (exp_ - e_day).days
            k_model = pick_strike(S, vol, dte, SHORT_DELTA, "put")
            cands = sorted({snap(k_model, g) for g in grids(S)})
            rows.append(dict(ticker=t, group="ETF" if t in ETFS else "stock", entry_day=e_day, exit_day=x_day,
                             exit_reason="expiry-2d" if x_day < x_rule else tr["reason"], expiration=exp_, dte=dte,
                             S_entry=round(S, 2), S_exit=round(S_x, 2), vol_est=round(vol, 2), k_model=k_model,
                             cands=";".join(f"{k:g}" for k in cands),
                             split_span=spans_split(t, e_day, x_day)))
    tr = pd.DataFrame(rows).sort_values(["entry_day", "ticker"]).reset_index(drop=True)
    tr.to_csv(os.path.join(folder, "c2_trades.csv"), index=False)
    need = {}
    for _, r in tr[~tr.split_span].iterrows():
        for k in (float(x) for x in r.cands.split(";")):
            for s in (occ(r.ticker, r.expiration, k), occ(r.ticker, r.expiration, k - W)):
                a, b = need.get(s, (r.entry_day, r.exit_day))
                need[s] = (min(a, r.entry_day), max(b, r.exit_day))
    have = set(load_bars(glob.glob(os.path.join(folder, "bars", "*"))))
    syms = sorted([s for s in need if s not in have], key=lambda s: (need[s][0], s))
    batches, cur = [], []
    for s in syms:                       # <= 100 symbols, windows of at most ~45 days so pages stay small
        if cur and (len(cur) == 100 or (need[s][1] - need[cur[0]][0]).days > 45):
            batches.append(cur)
            cur = []
        cur.append(s)
    if cur:
        batches.append(cur)
    out = [{"symbols": ",".join(b), "start": str(min(need[s][0] for s in b)), "end": str(max(need[s][1] for s in b))}
           for b in batches]
    with open(os.path.join(folder, "c2_batches.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(tr)} signals ({tr.split_span.sum()} span a split), {len(syms)} contracts to fetch, {len(out)} batches")
    print(tr.groupby("ticker").size().to_string())
    return tr


def price(folder, files):
    tr = pd.read_csv(os.path.join(folder, "c2_trades.csv"), parse_dates=["entry_day", "exit_day", "expiration"])
    for c in ("entry_day", "exit_day", "expiration"):
        tr[c] = tr[c].dt.date
    bars = load_bars(files)
    res = []
    for _, r in tr.iterrows():
        row = r.to_dict()
        if r.split_span:
            row["status"] = "dropped (split)"
            res.append(row)
            continue
        best = None
        for k in sorted((float(x) for x in r.cands.split(";")), key=lambda k: abs(k - r.k_model)):
            ss, ls = occ(r.ticker, r.expiration, k), occ(r.ticker, r.expiration, k - W)
            s_in, f1 = price_on(bars, ss, r.entry_day)
            l_in, f2 = price_on(bars, ls, r.entry_day)
            if s_in is not None and l_in is not None and not f1 and not f2:
                best = (k, ss, ls, s_in, l_in)
                break
        if best is None:
            row["status"] = "no price"
            res.append(row)
            continue
        k, ss, ls, s_in, l_in = best
        s_out, f3 = price_on(bars, ss, r.exit_day)
        l_out, f4 = price_on(bars, ls, r.exit_day)
        if s_out is None or l_out is None:
            row["status"] = "no exit price"
            res.append(row)
            continue
        credit = s_in - l_in
        debit = max(s_out - l_out, 0.0)
        risk = (W - credit) * 100
        T = r.dte / 365
        dlt = implied_put_delta(r.S_entry, k, T, s_in)
        row.update(short_k=k, long_k=k - W, short_sym=ss, long_sym=ls, short_in=s_in, long_in=l_in,
                   short_out=s_out, long_out=l_out, exit_flags=",".join(x for x in (f3, f4) if x),
                   credit=round(credit, 2), exit_debit=round(debit, 2), max_risk=round(risk),
                   short_delta_real=round(dlt, 3) if dlt is not None else None)
        if credit <= 0 or risk > CAP:
            row["status"] = "skipped (limit)" if credit > 0 else "skipped (no credit)"
            res.append(row)
            continue
        row["status"] = "ok"
        for name, c in {**COSTS, "double": 2 * COSTS["real"]}.items():
            row[f"pnl_{name}"] = round((credit - debit) * 100 - 2 * c * 100, 2)
        res.append(row)
    df = pd.DataFrame(res)
    df.to_csv(os.path.join(folder, "c2_priced.csv"), index=False)
    return df


def report(df):
    ok = df[df.status == "ok"].copy()
    ok["period"] = np.where(ok.entry_day < SPLIT_DAY, "2024-25", "2026")
    out = {"status": df.status.value_counts().to_dict()}
    rows = []
    for name, g in [("All 13", ok), ("ETFs", ok[ok.group == "ETF"]), ("Stocks", ok[ok.group == "stock"])] + \
            [(t, ok[ok.ticker == t]) for t in TICKERS]:
        r = dict(name=name)
        for c in ("real", "double", "paper"):
            s = stats(g[f"pnl_{c}"], g.exit_day)
            r[c] = s
        for per in ("2024-25", "2026"):
            gg = g[g.period == per]
            r[per] = stats(gg.pnl_real, gg.exit_day)
        rows.append(r)
    out["rows"] = rows
    out["delta_real"] = ok.short_delta_real.describe().round(3).to_dict()
    out["credit"] = ok.credit.describe().round(2).to_dict()
    out["break_even_per_leg"] = round(ok.pnl_none.mean() / 200, 3) if len(ok) else None
    return out


if __name__ == "__main__":
    cmd, folder = sys.argv[1], sys.argv[2]
    if cmd == "plan":
        plan(folder)
    else:
        files = sys.argv[3:] or glob.glob(os.path.join(folder, "bars", "*"))
        df = price(folder, files)
        print(json.dumps(report(df), indent=1, default=str))
