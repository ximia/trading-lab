"""Weekly review Sat Dec 19, 2026: robustness checks the original tests (and last week's review) did not run.

  c2late    C2's 77 priced trades (DIA, XLK, XLV, XLI; results/2026-12-05-c2-trades.csv) priced with the LAST
            TRADE AT OR BEFORE 3:30 PM ET (Alpaca 30-minute option bars) on entry, exit and take-profit days,
            instead of the daily close. The live trader acts ~3:20-3:40 PM ET, so this is closer to what it can
            get. Same contracts, same entry/exit days, same $450 cap; signals still use the daily close.
  overlap   C2 next to C (and CW): how often they enter on the same days, and the worst drawdown of C2 alone,
            C alone and the live lineup together (one person's money), doubled cost.
  cwfill    CW ($10 wide): the 6 of C's 81 trades that had no price for the deeper put are priced from the two
            listed neighbor strikes ($1 above and below, real daily closes) instead of last week's assumptions
            ("cautious" / "harsh" fill-in). Also how thinly the deeper put traded (daily volume on entry days).

    python -m lab.weekly_dec19                 # re-run from the saved bars; writes results/2026-12-19-weekly-*.csv
    python -m lab.weekly_dec19 <scratch_dir>   # first run: also saves the fetched bars into data/options/
Bars: data/options/weekly_1219_put_bars30.csv (30-minute bars, only the trade days used) and
data/options/weekly_1219_put_bars.csv (daily bars of the CW neighbor strikes).
"""
import glob
import json
import os
import sys
from datetime import date, time

import numpy as np
import pandas as pd

import lab.weekly_dec12 as w12
from lab.optreal import load_bars, occ, price_on, stats
from lab.rsi2 import bs_put

NY = "America/New_York"
BARS30 = "data/options/weekly_1219_put_bars30.csv"
BARS_NB = "data/options/weekly_1219_put_bars.csv"
LEG = w12.LEG                       # $ per leg, round trip: real 0.03, doubled 0.06, x3 0.09, paper 0.12
CUTOFF = time(15, 0)                # 30-min bar starting at or before 15:00 ET ends by 15:30 ET
C2_TICKERS = ["DIA", "XLK", "XLV", "XLI"]


def pnl(credit, debit, leg):
    return (credit - debit) * 100 - 2 * leg * 100


def score(credit, debit, days, label, extra=None):
    rows = []
    for cname, leg in LEG.items():
        rows.append(dict(test=label, cost=cname, **(extra or {}), **stats([pnl(c, d, leg) for c, d in zip(credit, debit)], days)))
    return rows


# ------------------------------------------------------------------ 30-minute bars
def bars30_from_json(files):
    rows = []
    for f in files:
        for sym, bars in json.load(open(f))["data"]["bars"].items():
            for b in bars:
                rows.append((sym, b["t"], b["c"], b["v"]))
    df = pd.DataFrame(rows, columns=["symbol", "t", "c", "v"]).drop_duplicates(["symbol", "t"])
    ts = pd.to_datetime(df.t, utc=True).dt.tz_convert(NY)
    df["day"] = ts.dt.date.astype(str)
    df["start"] = ts.dt.strftime("%H:%M")
    return df[["symbol", "day", "start", "c", "v"]].sort_values(["symbol", "day", "start"])


def load_bars30(path=BARS30):
    df = pd.read_csv(path)
    out = {}
    for r in df.itertuples():
        out.setdefault(r.symbol, {}).setdefault(date.fromisoformat(r.day), []).append((r.start, r.c, r.v))
    return out


def late(b30, sym, day, stale_ok=False):
    """Last trade at or before 3:30 PM ET on `day` (close of the last 30-min bar starting by 15:00).
    stale_ok: if none that day, the last 3:30-or-earlier price of an earlier day (exit days, like price_on)."""
    m = b30.get(sym, {})
    bars = [b for b in m.get(day, []) if b[0] <= CUTOFF.strftime("%H:%M")]
    if bars:
        return bars[-1][1], ""
    if stale_ok:
        prev = sorted(d for d in m if d < day)
        for d in reversed(prev):
            bb = m[d]                         # any bar of an earlier day: its last trade
            if bb:
                return bb[-1][1], "stale"
    return None, "missing"


def c2_trades():
    t = pd.read_csv("results/2026-12-05-c2-trades.csv")
    t = t[(t.status == "ok") & t.ticker.isin(C2_TICKERS)].copy()
    for c in ("entry_day", "exit_day"):
        t[c] = pd.to_datetime(t[c]).dt.date
    return t.reset_index(drop=True)


def c2late(b30, bars, days):
    t = c2_trades()
    res = []
    for r in t.itertuples():
        row = dict(ticker=r.ticker, entry_day=r.entry_day, exit_day=r.exit_day, short_sym=r.short_sym,
                   long_sym=r.long_sym, credit_close=r.credit, debit_close=r.exit_debit)
        s_in, _ = late(b30, r.short_sym, r.entry_day)
        l_in, _ = late(b30, r.long_sym, r.entry_day)
        s_out, f3 = late(b30, r.short_sym, r.exit_day, stale_ok=True)
        l_out, f4 = late(b30, r.long_sym, r.exit_day, stale_ok=True)
        if None in (s_in, l_in, s_out, l_out):
            row["status"] = "no 3:30 price"
        else:
            credit = round(s_in - l_in, 2)
            risk = (5 - credit) * 100
            row.update(credit_330=credit, debit_330=round(max(s_out - l_out, 0.0), 2), risk_330=round(risk),
                       exit_flags_330=";".join(x for x in (f3, f4) if x))
            row["status"] = "ok" if credit > 0 and risk <= 450 else "skipped (cap/credit at 3:30)"
            # take profit at 3:30 prices: first day after entry where both legs traded by 3:30 and debit <= half
            tp_day, tp_debit = r.exit_day, row["debit_330"]
            for d in [x for x in days if r.entry_day < x < r.exit_day]:
                s, _ = late(b30, r.short_sym, d)
                lg, _ = late(b30, r.long_sym, d)
                if s is None or lg is None:
                    continue
                if max(s - lg, 0.0) <= 0.5 * credit:
                    tp_day, tp_debit = d, round(max(s - lg, 0.0), 2)
                    break
            row.update(tp_day_330=tp_day, tp_debit_330=tp_debit)
        res.append(row)
    df = pd.DataFrame(res)
    # close-priced take profit on the same trades (the live rule as backtested on Dec 5)
    tp = w12.take_profit(t, bars, days)
    df["tp_day_close"] = [x[0] for x in tp]
    df["tp_debit_close"] = [x[1] for x in tp]
    ok = df[df.status == "ok"]
    rows = []
    rows += score(df.credit_close, df.debit_close, df.exit_day, "C2 at the close, rule exit (all 77)")
    rows += score(df.credit_close, df.tp_debit_close, df.tp_day_close, "C2 at the close, TP 50% (all 77)")
    rows += score(ok.credit_close, ok.debit_close, ok.exit_day, "C2 at the close, rule exit (same trades)")
    rows += score(ok.credit_close, ok.tp_debit_close, ok.tp_day_close, "C2 at the close, TP 50% (same trades)")
    rows += score(ok.credit_330, ok.debit_330, ok.exit_day, "C2 at 3:30 PM, rule exit")
    rows += score(ok.credit_330, ok.tp_debit_330, ok.tp_day_330, "C2 at 3:30 PM, TP 50% (live rule)")
    for per, m in (("2024-25", ok.entry_day < date(2026, 1, 1)), ("2026", ok.entry_day >= date(2026, 1, 1))):
        g = ok[m]
        rows += score(g.credit_330, g.tp_debit_330, g.tp_day_330, f"C2 at 3:30 PM, TP 50%, {per}")
        rows += score(g.credit_close, g.tp_debit_close, g.tp_day_close, f"C2 at the close, TP 50% (same trades), {per}")
    for tk in C2_TICKERS:
        g = ok[ok.ticker == tk]
        rows += score(g.credit_330, g.tp_debit_330, g.tp_day_330, f"C2 at 3:30 PM, TP 50%, {tk}")
    return pd.DataFrame(rows), df


# ------------------------------------------------------------------ C2 next to C and CW
def daily_pnl(credit, debit, days, leg):
    s = pd.Series([pnl(c, d, leg) for c, d in zip(credit, debit)], index=pd.to_datetime(list(days)))
    return s.groupby(level=0).sum()


def worst_dd(series):
    eq = series.sort_index().cumsum()
    return round((eq - eq.cummax()).min())


def overlap(c2df, bars, days):
    c = pd.read_csv("results/real_option_trades.csv")
    c = c[(c.strat == "C") & (c.status == "ok")].copy()
    for col in ("entry_day", "exit_day"):
        c[col] = pd.to_datetime(c[col]).dt.date
    cw = pd.read_csv("results/2026-12-19-weekly-cw-priced.csv") if os.path.exists("results/2026-12-19-weekly-cw-priced.csv") else None
    c2 = c2df
    c_days, c2_days = set(c.entry_day), set(c2.entry_day)
    shared = c2[c2.entry_day.isin(c_days)]
    rows = [dict(item="C2 trades entered on a day C also entered", value=f"{len(shared)} of {len(c2)}"),
            dict(item="Days with a C2 entry", value=len(c2_days)), dict(item="Days with a C entry", value=len(c_days))]
    leg = LEG["doubled"]
    c2p = c2.assign(p=[pnl(a, b, leg) for a, b in zip(c2.credit_close, c2.tp_debit_close)])
    cp = c.assign(p=[pnl(a, b, leg) for a, b in zip(c.credit, c.exit_debit)])
    cday = cp.groupby("entry_day").p.sum()
    sh = c2p[c2p.entry_day.isin(c_days)].copy()
    sh["c_same_day"] = sh.entry_day.map(cday)
    both_lose = ((sh.p < 0) & (sh.c_same_day < 0)).sum()
    rows += [dict(item="C2 trades on C days: C2 lost", value=int((sh.p < 0).sum())),
             dict(item="...of which C also lost that day", value=int(both_lose)),
             dict(item="C2 losers NOT on a C day", value=int((c2p[~c2p.entry_day.isin(c_days)].p < 0).sum())),
             dict(item="Correlation of same-day P/L (C2 trade vs C's day), doubled cost",
                  value=round(np.corrcoef(sh.p, sh.c_same_day)[0, 1], 2) if len(sh) > 2 else None)]
    series = {"C alone ($5)": daily_pnl(c.credit, c.exit_debit, c.exit_day, leg),
              "C2 alone (TP 50%)": daily_pnl(c2.credit_close, c2.tp_debit_close, c2.tp_day_close, leg)}
    series["C + C2"] = series["C alone ($5)"].add(series["C2 alone (TP 50%)"], fill_value=0)
    if cw is not None:
        cwp = cw[cw.status == "ok"]
        series["CW alone ($10, priced)"] = daily_pnl(cwp.credit, cwp.exit_debit, pd.to_datetime(cwp.exit_day), leg)
        series["C + CW + C2 (live lineup)"] = series["C + C2"].add(series["CW alone ($10, priced)"], fill_value=0)
    dd = []
    for k, s in series.items():
        months = s.groupby(s.index.to_period("M")).sum()
        dd.append(dict(set=k, trades_or_days=len(s), total=round(s.sum()), worst_dd=worst_dd(s),
                       worst_month=round(months.min()), worst_month_when=str(months.idxmin())))
    return pd.DataFrame(rows), pd.DataFrame(dd)


# ------------------------------------------------------------------ CW: price the missing deeper puts
def implied_vol(S, K, T, price):
    lo, hi = 0.01, 3.0
    if price <= max(K * np.exp(-0.04 * T) - S * np.exp(-0.013 * T), 0) + 1e-4:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if bs_put(S, K, T, mid) > price:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def skew_price(S, k_short, k_long5, k_long10, T, p_short, p_long5):
    """Price the $10-lower put from the two traded strikes of the same day: implied vols of the short and the
    $5-lower put, the skew extended in a straight line to $10 lower (puts further down cost more vol), Black-Scholes.
    Falls back to the $5-lower put's vol if a vol can't be backed out."""
    v1, v2 = implied_vol(S, k_short, T, p_short), implied_vol(S, k_long5, T, p_long5)
    if v2 is None:
        return None
    vol = v2 + (v2 - v1) * (k_long5 - k_long10) / (k_short - k_long5) if v1 is not None else v2
    return round(bs_put(S, k_long10, T, float(np.clip(vol, 0.05, 2.0))), 2)


def cwfill(nb_bars):
    base = pd.read_csv("results/real_option_trades.csv", parse_dates=["entry_day", "exit_day", "expiration"])
    base = base[(base.strat == "C") & (base.status == "ok")].copy()
    bars = load_bars(w12.SAVED + [BARS_NB])
    rows, vol = [], []
    for r in base.itertuples():
        e, d_in, d_out = r.expiration.date(), r.entry_day.date(), r.exit_day.date()
        k_long = r.short_k - 10
        sym = occ(r.ticker, e, k_long)
        s_in, s_out = r.short_in, r.short_out
        l_in, f_in = price_on(bars, sym, d_in)
        l_out, f_out = price_on(bars, sym, d_out)
        how = "own strike"
        if l_in is None or f_in or l_out is None:
            def nb(day):
                ps = []
                for k in (k_long - 1, k_long + 1):
                    p, f = price_on(bars, occ(r.ticker, e, k), day)
                    if p is not None and not f:
                        ps.append(p)
                return float(np.mean(ps)) if len(ps) == 2 else None
            if l_in is None or f_in:
                l_in = nb(d_in)
                how = "neighbors" if l_in is not None else how
                if l_in is None:      # no real trade near the strike: Black-Scholes with the day's skew
                    l_in = skew_price(r.S_entry, r.short_k, r.long_k, k_long, r.dte / 365, r.short_in, r.long_in)
                    how = "model (skew)"
            if l_out is None:
                l_out = nb(d_out)
                if l_out is None:
                    l_out = skew_price(r.S_exit, r.short_k, r.long_k, k_long, max((e - d_out).days, 0.5) / 365,
                                       r.short_out, r.long_out)
                    how = "model (skew)"
        row = dict(ticker=r.ticker, entry_day=d_in, exit_day=d_out, short_k=r.short_k, long_k=k_long,
                   long_sym=sym, priced_by=how)
        if l_in is None or l_out is None:
            row["status"] = "no price"
        else:
            credit, debit = round(s_in - l_in, 2), round(min(max(s_out - l_out, 0.0), 10.0), 2)
            risk = (10 - credit) * 100
            row.update(credit=credit, exit_debit=debit, max_risk=round(risk), long_exit_used=l_out)
            # alternative for the trades whose entry had to be modeled: the exit's long put from the same model
            # too (a real but unsynchronized daily close can sit far from the other legs, e.g. QQQ Mar 5 2025)
            alt = debit
            if how != "own strike":
                m_out = skew_price(r.S_exit, r.short_k, r.long_k, k_long, max((e - d_out).days, 0.5) / 365,
                                   r.short_out, r.long_out)
                if m_out is not None:
                    alt = round(min(max(s_out - m_out, 0.0), 10.0), 2)
                row["long_exit_model"] = m_out
            row["exit_debit_alt"] = alt
            row["status"] = "ok" if credit > 0 and risk <= 950 else "skipped (cap)"
        rows.append(row)
        v5 = bars.get(r.long_sym, {}).get(d_in, {}).get("v")
        v10 = bars.get(sym, {}).get(d_in, {}).get("v")
        vs = bars.get(r.short_sym, {}).get(d_in, {}).get("v")
        vol.append(dict(ticker=r.ticker, entry_day=d_in, v_short=vs, v_long5=v5, v_long10=v10))
    df = pd.DataFrame(rows)
    df.to_csv("results/2026-12-19-weekly-cw-priced.csv", index=False)
    ok = df[df.status == "ok"]
    out = []
    out += score(ok.credit, ok.exit_debit, ok.exit_day, "CW $10, all 81 priced (6 from neighbor strikes or the skew model)")
    out += score(ok.credit, ok.exit_debit_alt, ok.exit_day, "CW $10, all 81 priced, the 6 exits also from the model")
    for per, m in (("2024-25", pd.to_datetime(ok.entry_day) < "2026-01-01"), ("2026", pd.to_datetime(ok.entry_day) >= "2026-01-01")):
        g = ok[m]
        out += score(g.credit, g.exit_debit_alt, g.exit_day, f"CW $10, 6 exits from the model, {per}")
    for per, m in (("2024-25", pd.to_datetime(ok.entry_day) < "2026-01-01"), ("2026", pd.to_datetime(ok.entry_day) >= "2026-01-01")):
        g = ok[m]
        out += score(g.credit, g.exit_debit, g.exit_day, f"CW $10, all priced, {per}")
    g = ok[ok.priced_by != "own strike"]
    out += score(g.credit, g.exit_debit, g.exit_day, "CW $10, the 6 trades priced from neighbors/model only")
    out += score(g.credit, g.exit_debit_alt, g.exit_day, "CW $10, the 6 trades, exits also from the model")
    gc = base[base.set_index(["ticker", "entry_day"]).index.isin(
        [(t, pd.Timestamp(d)) for t, d in zip(g.ticker, g.entry_day)])]
    out += score(gc.credit, gc.exit_debit, gc.exit_day.dt.date, "C $5 on those same 6 trades")
    base5 = base.copy()
    out += score(base5.credit, base5.exit_debit, base5.exit_day.dt.date, "C $5, same 81 trades")
    v = pd.DataFrame(vol)
    vsum = pd.DataFrame([dict(leg=leg, median_volume=v[col].median(), pct_under_10=round(100 * ((v[col].fillna(0)) < 10).mean()),
                              pct_no_trade=round(100 * v[col].isna().mean())) for leg, col in
                         (("short put (C and CW)", "v_short"), ("long put $5 lower (C)", "v_long5"),
                          ("long put $10 lower (CW)", "v_long10"))])
    return pd.DataFrame(out), df, vsum


# ------------------------------------------------------------------ save fetched bars
def save(scratch):
    files = sorted(glob.glob(os.path.join(scratch, "bars30", "*.json")))
    df = bars30_from_json(files)
    t = c2_trades()
    days = w12.tdays()
    keep = set()
    for r in t.itertuples():
        span = [d for d in days if r.entry_day <= d <= r.exit_day]
        for sym in (r.short_sym, r.long_sym):
            for d in span:
                keep.add((sym, str(d)))
    # one earlier day per symbol for stale exits: keep the last bar day before each exit day too
    df["k"] = list(zip(df.symbol, df.day))
    sel = df[df.k.isin(keep)].drop(columns="k")
    sel.to_csv(BARS30, index=False)
    print(f"saved {len(sel)} 30-min bars ({sel.symbol.nunique()} contracts) -> {BARS30}")
    nb = load_bars(glob.glob(os.path.join(scratch, "nb", "*.json")))
    rows = [dict(symbol=s, day=str(d), c=b["c"], vw=b.get("vw"), v=b.get("v")) for s, m in nb.items() for d, b in sorted(m.items())]
    pd.DataFrame(rows).sort_values(["symbol", "day"]).to_csv(BARS_NB, index=False)
    print(f"saved {len(rows)} daily bars ({len(nb)} contracts) -> {BARS_NB}")


def main(scratch=None):
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    if scratch:
        save(scratch)
    days = w12.tdays()
    bars = load_bars(w12.SAVED)
    b30 = load_bars30()
    cols = ["test", "cost", "n", "win_pct", "avg", "total", "pf", "worst_dd"]
    a, c2df = c2late(b30, bars, days)
    print("C2 3:30 PM status:", c2df.status.value_counts().to_dict())
    print(a[cols].to_string(index=False), "\n")
    ok = c2df[c2df.status == "ok"]
    print("credit at 3:30 vs close (same trades): mean", round((ok.credit_330 - ok.credit_close).mean(), 3),
          "median", round((ok.credit_330 - ok.credit_close).median(), 3))
    print("exit debit at 3:30 vs close: mean", round((ok.debit_330 - ok.debit_close).mean(), 3), "\n")
    b, cwdf, vsum = cwfill(None)
    print("CW priced status:", cwdf.status.value_counts().to_dict(), cwdf.priced_by.value_counts().to_dict())
    print(cwdf[cwdf.priced_by != "own strike"].to_string(index=False))
    print(b[cols].to_string(index=False), "\n")
    print(vsum.to_string(index=False), "\n")
    o1, o2 = overlap(c2df, bars, days)
    print(o1.to_string(index=False), "\n")
    print(o2.to_string(index=False))
    pd.concat([a.assign(part="c2 at 3:30 PM"), b.assign(part="cw priced")]).to_csv("results/2026-12-19-weekly-options.csv", index=False)
    c2df.to_csv("results/2026-12-19-weekly-c2-330-trades.csv", index=False)
    pd.concat([o1.assign(table="overlap"), o2.assign(table="drawdown")]).to_csv("results/2026-12-19-weekly-c2-overlap.csv", index=False)
    vsum.to_csv("results/2026-12-19-weekly-cw-volume.csv", index=False)
    return a, b, o1, o2


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
