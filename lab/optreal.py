"""BACKLOG #1: re-test the RSI-2 put credit spreads (A, B, C and D's dip) with REAL historical option prices.

Earlier studies priced the spreads with Black-Scholes and the VIX (results/2026-12-04-sizing.md) or with
share prices (results/2026-12-04-wild-d.md). Here every trade is priced with Alpaca's daily option bars
(history since Feb 2024): the close of the short and long put on the entry day and on the exit day.

Rules are the live ones, nothing is tuned:
  signals    lab.rsi2 rule paths: classic (A on SPY/QQQ, C on SPY/QQQ/IWM), loose (B on SPY/QQQ),
             wild (D on SPY/QQQ/IWM/DIA); entry and exit at the daily close
  contract   expiration: the Friday closest to 14 days (10-18; Thursday if Friday is a holiday). SPY/QQQ
             also have Mon-Thu expirations, but the bars show those are listed only ~11 days ahead, so
             at entry the 10-18 day choices are almost always the Fridays (as on Dec 4: Dec 18).
             Short put ~0.30 delta, long put W lower
             (A: $1; B, C, D: $5); close early when 2 trading days are left (lab.config)
  limits     skip an entry whose max risk breaks the per-spread limit (A $100, B/C/D $450)
The short strike is chosen with Black-Scholes (vol = VIX x the ticker's 60-day realized vol / SPY's),
because old option greeks aren't stored; the delta it really had is backed out of the bar price and reported.

    python -m lab.optreal plan  <scratch_dir>             # trades + symbol batches to fetch
    python -m lab.optreal price <scratch_dir> <files...>   # read saved get_option_bars outputs, score
    python -m lab.optreal price <dir> data/options/rsi2_put_bars.csv   # re-run from the saved bars
"""
import glob
import json
import math
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

from lab.data import load_csv
from lab.rsi2 import bs_put, indicators, pick_strike, rule_path

START = date(2024, 2, 20)            # Alpaca option bars start Feb 2024
SPLIT = date(2026, 1, 1)             # older part vs newer part (reported separately)
TICKERS = ["SPY", "QQQ", "IWM", "DIA"]
DAILY_EXP = {"SPY", "QQQ"}
STRATS = [  # key, version, tickers, width, max risk per spread
    ("A", "classic", ["SPY", "QQQ"], 1, 100),
    ("C", "classic", ["SPY", "QQQ", "IWM"], 5, 450),
    ("B", "loose", ["SPY", "QQQ"], 5, 450),
    ("D", "wild", ["SPY", "QQQ", "IWM", "DIA"], 5, 450),
]
COSTS = {"none": 0.0, "real": 0.03, "paper": 0.12}   # $ per leg, round trip (same as the sizing study)
SHORT_DELTA, TARGET_DTE, CLOSE_WITHIN = 0.30, 14, 2


def occ(t, exp, k):
    return f"{t}{exp:%y%m%d}P{int(round(k * 1000)):08d}"


def load():
    d = {t: indicators(load_csv(f"data/{t.lower()}_daily.csv")).reset_index(drop=True) for t in TICKERS}
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    for t, df in d.items():
        df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
    return d, vix


def pick_expiration(t, entry, tdays):
    if False:                                       # (daily expirations aren't listed 14 days ahead)
        e = entry + timedelta(days=TARGET_DTE)
    else:
        fridays = [entry + timedelta(days=n) for n in range(10, 19) if (entry + timedelta(days=n)).weekday() == 4]
        e = min(fridays, key=lambda x: (abs((x - entry).days - TARGET_DTE), x))
    while e not in tdays and e <= max(tdays):      # holiday: options expire the trading day before
        e -= timedelta(days=1)
    return e


def plan(out_dir, have=()):
    d, vix = load()
    tdays = set(d["SPY"].day)
    order = sorted(tdays)
    rows = []
    for key, version, tickers, W, cap in STRATS:
        for t in tickers:
            df = d[t]
            trades, _ = rule_path(df, START, version)
            for tr in trades:
                e_day = date.fromisoformat(tr["entry_day"])
                x_rule = date.fromisoformat(tr["exit_day"])
                r = df[df.day == e_day].iloc[0]
                exp_ = pick_expiration(t, e_day, tdays)
                # forced close: 2 trading days before expiration
                left = [x for x in order if x <= exp_]
                forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
                x_day = min(x_rule, forced)
                ratio = float(np.clip(r.rv60 / d["SPY"].loc[d["SPY"].day == e_day, "rv60"].iloc[0], 0.7, 2.5))
                vol = float(vix.get(e_day, np.nan)) * ratio
                dte = (exp_ - e_day).days
                k = pick_strike(float(r.close), vol, dte, SHORT_DELTA, "put")
                rows.append(dict(strat=key, version=version, ticker=t, width=W, cap=cap, entry_day=e_day,
                                 exit_day=x_day, exit_reason="expiry-2d" if x_day < x_rule else tr["reason"],
                                 expiration=exp_, dte=dte, S_entry=round(float(r.close), 2),
                                 S_exit=round(float(df.loc[df.day == x_day, "close"].iloc[0]), 2),
                                 vol_est=round(vol, 2), short_k=k, long_k=k - W,
                                 short_sym=occ(t, exp_, k), long_sym=occ(t, exp_, k - W)))
    tr = pd.DataFrame(rows).sort_values(["entry_day", "ticker", "strat"]).reset_index(drop=True)
    os.makedirs(out_dir, exist_ok=True)
    tr.to_csv(os.path.join(out_dir, "optreal_trades.csv"), index=False)
    # symbol batches (<= 100 symbols, tight date windows)
    need = {}
    for _, r in tr.iterrows():
        for s in (r.short_sym, r.long_sym):
            a, b = need.get(s, (r.entry_day, r.exit_day))
            need[s] = (min(a, r.entry_day), max(b, r.exit_day))
    syms = sorted([s for s in need if s not in have], key=lambda s: need[s][0])
    batches = [syms[i:i + 100] for i in range(0, len(syms), 100)]
    out = [{"symbols": ",".join(b), "start": str(min(need[s][0] for s in b)), "end": str(max(need[s][1] for s in b))}
           for b in batches]
    with open(os.path.join(out_dir, "optreal_batches.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(tr)} trades, {len(syms)} contracts, {len(batches)} batches")
    print(tr.groupby(["strat", "ticker"]).size().unstack(fill_value=0))
    return tr, out


def _bars_from(path):
    raw = open(path).read()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if isinstance(obj, list):                       # [{"type": "text", "text": "..."}]
        for item in obj:
            if isinstance(item, dict) and "text" in item:
                try:
                    obj = json.loads(item["text"])
                    break
                except json.JSONDecodeError:
                    continue
    data = obj.get("data", obj) if isinstance(obj, dict) else {}
    return data.get("bars", {}) if isinstance(data, dict) else {}


BARS_CSV = "data/options/rsi2_put_bars.csv"     # compact copy of every bar used (symbol, day, c, vw, v)


def load_bars(files):
    out = {}
    for p in files:
        if p.endswith(".csv"):
            for r in pd.read_csv(p).itertuples():
                out.setdefault(r.symbol, {})[date.fromisoformat(r.day)] = {"c": r.c, "vw": r.vw, "v": r.v}
            continue
        for sym, bars in _bars_from(p).items():
            m = out.setdefault(sym, {})
            for b in bars:
                m[date.fromisoformat(b["t"][:10])] = b
    return out


def price_on(bars, sym, day):
    """Close on `day`; if the contract didn't trade that day, the last close before it (flag 'stale')."""
    m = bars.get(sym, {})
    if day in m:
        return m[day]["c"], ""
    prev = [x for x in m if x < day]
    if prev:
        return m[max(prev)]["c"], "stale"
    return None, "missing"


def implied_put_delta(S, K, T, price, r=0.04, q=0.013):
    lo, hi = 0.01, 3.0
    if price <= max(K - S, 0) + 1e-4:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if bs_put(S, K, T, mid, r, q) > price:
            hi = mid
        else:
            lo = mid
    vol = (lo + hi) / 2
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    return -math.exp(-q * T) * 0.5 * (1 + math.erf(-d1 / math.sqrt(2)))


def stats(pnl, days):
    p = pd.Series(np.asarray(pnl, dtype=float), index=pd.to_datetime(list(days))).sort_index()
    if len(p) == 0:
        return dict(n=0)
    wins, losses = p[p > 0].sum(), -p[p < 0].sum()
    eq = p.cumsum()
    return dict(n=len(p), win_pct=round(100 * (p > 0).mean()), avg=round(p.mean(), 1), total=round(p.sum()),
                pf=round(wins / losses, 2) if losses > 0 else float("inf"), worst_dd=round((eq - eq.cummax()).min()))


def price(out_dir, files):
    tr = pd.read_csv(os.path.join(out_dir, "optreal_trades.csv"), parse_dates=["entry_day", "exit_day", "expiration"])
    for c in ("entry_day", "exit_day", "expiration"):
        tr[c] = tr[c].dt.date
    bars = load_bars(files)
    res = []
    for _, r in tr.iterrows():
        s_in, f1 = price_on(bars, r.short_sym, r.entry_day)
        l_in, f2 = price_on(bars, r.long_sym, r.entry_day)
        s_out, f3 = price_on(bars, r.short_sym, r.exit_day)
        l_out, f4 = price_on(bars, r.long_sym, r.exit_day)
        flags = {f for f in (f1, f2, f3, f4) if f}
        row = r.to_dict()
        row.update(short_in=s_in, long_in=l_in, short_out=s_out, long_out=l_out, flags=",".join(sorted(flags)))
        # model price (what the earlier studies did): Black-Scholes with the same vol estimate, for every trade,
        # so the trades without real prices can be compared with the ones that have them
        T, v = r.dte / 365, r.vol_est / 100
        Tx = max((r.expiration - r.exit_day).days, 0) / 365
        m_cr = bs_put(r.S_entry, r.short_k, T, v) - bs_put(r.S_entry, r.long_k, T, v)
        m_db = bs_put(r.S_exit, r.short_k, Tx, v) - bs_put(r.S_exit, r.long_k, Tx, v)
        row["model_pnl"] = round((m_cr - m_db) * 100, 2)
        if "missing" in flags or f1 or f2:           # need real entry prices for both legs
            row["status"] = "no price"
            res.append(row)
            continue
        credit = s_in - l_in
        debit = max(s_out - l_out, 0.0)
        risk = (r.width - credit) * 100
        row.update(credit=round(credit, 2), exit_debit=round(debit, 2), max_risk=round(risk))
        dlt = implied_put_delta(r.S_entry, r.short_k, T, s_in)
        row["short_delta_real"] = round(dlt, 3) if dlt is not None else None
        if credit <= 0 or risk > r.cap:
            row["status"] = "skipped (limit)" if credit > 0 else "skipped (no credit)"
            res.append(row)
            continue
        row["status"] = "ok"
        for name, c in COSTS.items():
            row[f"pnl_{name}"] = round((credit - debit) * 100 - 2 * c * 100, 2)
        res.append(row)
    df = pd.DataFrame(res)
    df.to_csv(os.path.join(out_dir, "optreal_priced.csv"), index=False)
    return df


def summarize(df):
    ok = df[df.status == "ok"].copy()
    ok["period"] = np.where(ok.entry_day < SPLIT, "2024-02..2025-12", "2026")
    lines = []
    lines.append("| Strategy | Trades priced | Win % | Avg real | Total real | PF real | Worst DD real | "
                 "Avg paper | PF paper | Avg model | PF model |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for key in ["A", "B", "C", "D"]:
        g = ok[ok.strat == key]
        s = stats(g.pnl_real, g.exit_day)
        sp = stats(g.pnl_paper, g.exit_day)
        sm = stats(g.model_pnl - 2 * COSTS["real"] * 100, g.exit_day)
        if s["n"] == 0:
            continue
        lines.append(f"| {key} | {s['n']} | {s['win_pct']} | {s['avg']:+} | {s['total']:+} | {s['pf']} | {s['worst_dd']} | "
                     f"{sp['avg']:+} | {sp['pf']} | {sm['avg']:+} | {sm['pf']} |")
    by = []
    for (key, t, per), g in ok.groupby(["strat", "ticker", "period"]):
        s = stats(g.pnl_real, g.exit_day)
        by.append(dict(strat=key, ticker=t, period=per, **s))
    return "\n".join(lines), pd.DataFrame(by)


def checks(df, files):
    """Robustness: VWAP instead of the last trade, nearby hold periods (2/4 days) for the 3-day exits,
    break-even cost, and D without its weaker tickers. All at the 'real' cost unless noted."""
    bars = load_bars(files)
    ok = df[df.status == "ok"].copy()
    tdays = sorted(set(load_csv("data/spy_daily.csv").day))
    cost = 2 * COSTS["real"] * 100
    out = []

    def px(sym, day, field="c"):
        m = bars.get(sym, {})
        prev = [x for x in m if x <= day]
        return m[max(prev)][field] if prev else None

    # 1) VWAP pricing (the day's average trade price instead of the last trade)
    for key in "ABCD":
        g = ok[ok.strat == key]
        pnl = []
        for _, r in g.iterrows():
            v = [px(r.short_sym, r.entry_day, "vw"), px(r.long_sym, r.entry_day, "vw"),
                 px(r.short_sym, r.exit_day, "vw"), px(r.long_sym, r.exit_day, "vw")]
            if None not in v:
                pnl.append(((v[0] - v[1]) - max(v[2] - v[3], 0)) * 100 - cost)
        s = stats(pnl, range(len(pnl))) if pnl else dict(n=0)
        out.append(dict(check="VWAP prices", strat=key, **s))
    # 2) hold 2 or 4 days instead of 3 (B and D), same contracts, capped by the expiry close
    for key in "BD":
        g = ok[ok.strat == key]
        for hold in (2, 3, 4):
            pnl, days = [], []
            for _, r in g.iterrows():
                i = tdays.index(r.entry_day)
                forced = [x for x in tdays if x <= r.expiration][-1 - CLOSE_WITHIN]
                xd = min(tdays[min(i + hold, len(tdays) - 1)], forced)
                so, lo = px(r.short_sym, xd), px(r.long_sym, xd)
                if so is None or lo is None:
                    continue
                pnl.append((r.credit - max(so - lo, 0)) * 100 - cost)
                days.append(xd)
            out.append(dict(check=f"hold {hold} days", strat=key, **stats(pnl, days)))
    # 3) D on SPY+QQQ only
    g = ok[(ok.strat == "D") & ok.ticker.isin(["SPY", "QQQ"])]
    out.append(dict(check="D on SPY+QQQ only", strat="D", **stats(g.pnl_real, g.exit_day)))
    g = ok[(ok.strat == "D") & ok.ticker.isin(["IWM", "DIA"])]
    out.append(dict(check="D on IWM+DIA only", strat="D", **stats(g.pnl_real, g.exit_day)))
    res = pd.DataFrame(out)
    # 4) break-even cost: $ per leg, round trip, that takes the average trade to zero
    be = (ok.groupby("strat").pnl_none.mean() / 200).round(3).rename("break_even_per_leg_rt")
    return res, be


if __name__ == "__main__":
    cmd, out_dir = sys.argv[1], sys.argv[2]
    if cmd == "plan":
        plan(out_dir, set(load_bars(glob.glob(os.path.join(out_dir, "bars", "*")))))
    else:
        files = sys.argv[3:] or glob.glob(os.path.join(out_dir, "bars", "*")) or [BARS_CSV]
        df = price(out_dir, files)
        print(df.status.value_counts().to_string())
        table, by = summarize(df)
        print(table)
        print(by.to_string())
        by.to_csv(os.path.join(out_dir, "optreal_by_ticker_period.csv"), index=False)
        res, be = checks(df, files)
        print(res.to_string())
        print(be.to_string())
        res.to_csv(os.path.join(out_dir, "optreal_checks.csv"), index=False)
