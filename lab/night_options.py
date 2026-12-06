"""Research night, Dec 5 2026: real option prices for the ideas that passed on share moves, plus wider spreads.

  #5  IBS dip as a put credit spread: IBS < 0.2 at the close -> sell C's spread (Friday ~14 days, ~0.30-delta short,
      $5 wide, max risk $450); exit at the first close with IBS > 0.8 or after 5 days (or 2 days before expiry)
  #7  turn of the month as a put credit spread: enter at the close 2 trading days before the month's last day,
      exit at the close of the 3rd trading day of the next month; same contract rules
  #16 wider spreads: C's and B's exact trades (results/real_option_trades.csv), same short put, long put $10 lower
      instead of $5 (risk ~$900 a spread; C said more risk per trade is fine if it works)
Same method and costs as lab/optreal.py. Tickers SPY, QQQ, IWM, DIA; Feb 20 2024 - Nov 2026.

    python -m lab.night_options plan <dir>
    python -m lab.night_options price <dir> [bar files...]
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
from lab.rsi2 import pick_strike

START, END = date(2024, 2, 20), date(2026, 11, 30)
TICKERS = ["SPY", "QQQ", "IWM", "DIA"]
SAVED = ["data/options/rsi2_put_bars.csv", "data/options/c2_put_bars.csv", "data/options/night_put_bars.csv"]


def daily():
    d = {t: load_csv(f"data/{t.lower()}_daily.csv").reset_index(drop=True) for t in TICKERS}
    for df in d.values():
        df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
        df["ibs"] = ((df.close - df.low) / (df.high - df.low)).replace([np.inf, -np.inf], np.nan)
    return d


def signal_trades(df):
    """(idea, entry_day, rule_exit_day) for IBS and turn of the month, entries in [START, END]."""
    out = []
    days = list(df.day)
    n = len(df)
    i = 0
    while i < n - 1:                                    # IBS: one trade at a time
        if df.day[i] >= START and df.day[i] <= END and df.ibs[i] < 0.2:
            j = i + 1
            while j < n - 1 and j - i < 5 and not (df.ibs[j] > 0.8):
                j += 1
            out.append(("IBS", days[i], days[j]))
            i = j
        else:
            i += 1
    ym = [x.year * 12 + x.month for x in days]
    months = sorted(set(ym))
    for m0, m1 in zip(months[:-1], months[1:]):        # turn of the month
        a = [k for k in range(n) if ym[k] == m0]
        b = [k for k in range(n) if ym[k] == m1]
        if len(a) > 2 and len(b) >= 3 and START <= days[a[-3]] <= END:
            out.append(("TOM", days[a[-3]], days[b[2]]))
    return out


def plan(folder):
    d = daily()
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    tdays = sorted(set(d["SPY"].day))
    tset = set(tdays)
    rows = []
    for t, df in d.items():
        for idea, e_day, x_rule in signal_trades(df):
            r = df[df.day == e_day].iloc[0]
            exp_ = pick_expiration(t, e_day, tset)
            left = [x for x in tdays if x <= exp_]
            forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
            x_day = min(x_rule, forced)
            ratio = float(np.clip(r.rv60 / d["SPY"].loc[d["SPY"].day == e_day, "rv60"].iloc[0], 0.7, 2.5))
            vol = float(vix.get(e_day, np.nan)) * ratio
            dte = (exp_ - e_day).days
            k = pick_strike(float(r.close), vol, dte, SHORT_DELTA, "put")
            rows.append(dict(idea=idea, ticker=t, width=5, cap=450, entry_day=e_day, exit_day=x_day, expiration=exp_,
                             dte=dte, S_entry=round(float(r.close), 2), short_k=k, long_k=k - 5,
                             short_sym=occ(t, exp_, k), long_sym=occ(t, exp_, k - 5)))
    old = pd.read_csv("results/real_option_trades.csv", parse_dates=["entry_day", "exit_day", "expiration"])
    old = old[(old.status == "ok") & old.strat.isin(["B", "C"])]
    for r in old.itertuples():                          # wider: same short, long $10 lower
        rows.append(dict(idea=f"{r.strat} $10 wide", ticker=r.ticker, width=10, cap=950, entry_day=r.entry_day.date(),
                         exit_day=r.exit_day.date(), expiration=r.expiration.date(), dte=r.dte, S_entry=r.S_entry,
                         short_k=r.short_k, long_k=r.short_k - 10, short_sym=r.short_sym,
                         long_sym=occ(r.ticker, r.expiration.date(), r.short_k - 10)))
    tr = pd.DataFrame(rows).sort_values(["entry_day", "ticker", "idea"]).reset_index(drop=True)
    tr.to_csv(os.path.join(folder, "night_trades.csv"), index=False)
    saved = load_bars(SAVED + glob.glob(os.path.join(folder, "bars", "*")))
    need = {}
    for r in tr.itertuples():
        for s in (r.short_sym, r.long_sym):
            m = saved.get(s, {})
            if r.entry_day in m and r.exit_day in m:
                continue                                 # already have both days
            a, b = need.get(s, (r.entry_day, r.exit_day))
            need[s] = (min(a, r.entry_day), max(b, r.exit_day))
    syms = sorted(need, key=lambda s: (need[s][0], s))
    batches = [syms[i:i + 95] for i in range(0, len(syms), 95)]
    out = [{"symbols": ",".join(b), "start": str(min(need[s][0] for s in b)), "end": str(max(need[s][1] for s in b))}
           for b in batches]
    with open(os.path.join(folder, "night_batches.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(tr.groupby(["idea", "ticker"]).size().unstack(fill_value=0).to_string())
    print(f"{len(tr)} trades, {len(syms)} contracts to fetch, {len(out)} batches")


def price(folder, files):
    tr = pd.read_csv(os.path.join(folder, "night_trades.csv"), parse_dates=["entry_day", "exit_day", "expiration"])
    for c in ("entry_day", "exit_day", "expiration"):
        tr[c] = tr[c].dt.date
    bars = load_bars(SAVED + list(files))
    res = []
    for r in tr.itertuples():
        row = r._asdict()
        s_in, f1 = price_on(bars, r.short_sym, r.entry_day)
        l_in, f2 = price_on(bars, r.long_sym, r.entry_day)
        s_out, f3 = price_on(bars, r.short_sym, r.exit_day)
        l_out, f4 = price_on(bars, r.long_sym, r.exit_day)
        if None in (s_in, l_in, s_out, l_out) or f1 or f2:
            row["status"] = "no price"
            res.append(row)
            continue
        credit, debit = s_in - l_in, max(s_out - l_out, 0.0)
        risk = (r.width - credit) * 100
        row.update(credit=round(credit, 2), exit_debit=round(debit, 2), max_risk=round(risk))
        if credit <= 0 or risk > r.cap:
            row["status"] = "skipped"
            res.append(row)
            continue
        row["status"] = "ok"
        for name, c in {**COSTS, "double": 2 * COSTS["real"]}.items():
            row[f"pnl_{name}"] = round((credit - debit) * 100 - 2 * c * 100, 2)
        res.append(row)
    df = pd.DataFrame(res)
    df.to_csv(os.path.join(folder, "night_priced.csv"), index=False)
    return df


def report(df):
    ok = df[df.status == "ok"].copy()
    ok["period"] = np.where(ok.entry_day < date(2026, 1, 1), "2024-25", "2026")
    lines = []
    for idea, g in ok.groupby("idea"):
        r = {c: stats(g[f"pnl_{c}"], g.exit_day) for c in ("real", "double", "paper")}
        per = {p: stats(gg.pnl_real, gg.exit_day) for p, gg in g.groupby("period")}
        lines.append(dict(idea=idea, n=r["real"]["n"], win=r["real"]["win_pct"], avg=r["real"]["avg"],
                          total=r["real"]["total"], pf_real=r["real"]["pf"], pf_double=r["double"]["pf"],
                          pf_paper=r["paper"]["pf"], worst_dd=r["real"]["worst_dd"],
                          pf_2024_25=per.get("2024-25", {}).get("pf"), pf_2026=per.get("2026", {}).get("pf"),
                          avg_credit=round(g.credit.mean(), 2), avg_risk=round(g.max_risk.mean()),
                          break_even_leg=round(g.pnl_none.mean() / 200, 3)))
    by_t = []
    for (idea, t), g in ok.groupby(["idea", "ticker"]):
        s = stats(g.pnl_real, g.exit_day)
        by_t.append(dict(idea=idea, ticker=t, n=s["n"], avg=s["avg"], pf=s["pf"]))
    return pd.DataFrame(lines), pd.DataFrame(by_t), df.groupby(["idea", "status"]).size().unstack(fill_value=0)


if __name__ == "__main__":
    cmd, folder = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(folder, "bars"), exist_ok=True)
    if cmd == "plan":
        plan(folder)
    else:
        files = sys.argv[3:] or glob.glob(os.path.join(folder, "bars", "*"))
        df = price(folder, files)
        a, b, c = report(df)
        pd.set_option("display.width", 220)
        print(c.to_string())
        print(a.to_string())
        print(b.to_string())
