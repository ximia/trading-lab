"""Weekly review Sat Dec 12, 2026: robustness checks the original tests did not run.

  c2new     C2 = C's exact rules on 5 NEW sector ETFs (XLY, XLP, XLU, XLB, XLC: the remaining SPDR sector funds;
            never used for C's rules), real Alpaca option bars, same method as lab/c2_symbols.py. Only the
            strike closest to the model strike was fetched (no fallback grids), so "no price" can be a bit higher.
  c2cost    the original C2 trades (DIA, XLK, XLV, XLI) and C at $0.09 per leg, with and without TP 50%
  cw        CW neighbors on C's exact trades: same 0.30-delta short with the long $7 / $8 / $10 lower, and a
            ~0.40-delta short with the long $10 / $5 lower. ($7.50 is not a listed width: SPY/QQQ/IWM strikes are
            $1 apart, so $7 and $8 bracket it.) Max risk cap = width x 100 - 50 (C $450, CW $950).
  overnight #8 "after a down day" overnight hold (buy the close, sell the next open) on 10 sector ETFs that the
            research never used, 2017-2026, costs 0.01% / 0.02% / 0.04% per round trip

    python -m lab.weekly_dec12        # prints every table; writes results/2026-12-12-weekly-*.csv
Bars: data/options/weekly_1212_put_bars.csv (compact copy of every option bar fetched for this review).
"""
import glob
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

import lab.c2_symbols as c2
from lab.data import load_csv
from lab.optreal import load_bars, occ, price_on, stats
from lab.overnight import nights, pick
from lab.rsi2 import pick_strike
from lab.weekly_robust import share_stats

BARS = "data/options/weekly_1212_put_bars.csv"
SAVED = ["data/options/rsi2_put_bars.csv", "data/options/c2_put_bars.csv", "data/options/night_put_bars.csv", BARS]
LEG = {"real": 0.03, "doubled": 0.06, "x3 ($0.09)": 0.09, "paper": 0.12}   # $ per leg, round trip
NEW_ETFS = ["XLY", "XLP", "XLU", "XLB", "XLC"]
SPLIT_2025 = [(date(2025, 12, 5), 2)]
END = date(2026, 11, 30)


def pnl(credit, debit, leg):
    return (credit - debit) * 100 - 2 * leg * 100


def tdays():
    return sorted(set(load_csv("data/spy_daily.csv").day))


def take_profit(rows, bars, days, tp=0.5):
    """Exit at the first daily close after entry where the spread costs <= (1 - tp) x credit (night_tests method)."""
    out = []
    for r in rows.itertuples():
        exit_debit, exit_day = r.exit_debit, r.exit_day
        for d in [x for x in days if r.entry_day < x < r.exit_day]:
            s, _ = price_on(bars, r.short_sym, d)
            lg, _ = price_on(bars, r.long_sym, d)
            if s is None or lg is None:
                continue
            debit = max(s - lg, 0.0)
            if debit <= (1 - tp) * r.credit:
                exit_debit, exit_day = debit, d
                break
        out.append((exit_day, exit_debit))
    return out


def score(credit, debit, days, label, extra=None):
    rows = []
    for cname, leg in LEG.items():
        s = stats([pnl(c, d, leg) for c, d in zip(credit, debit)], days)
        rows.append(dict(test=label, cost=cname, **(extra or {}), **s))
    return rows


# ------------------------------------------------------------------ C2 on new ETFs
def c2new(folder):
    c2.ETFS, c2.STOCKS, c2.TICKERS = NEW_ETFS, [], NEW_ETFS
    c2.SPLITS.update({t: SPLIT_2025 for t in ("XLY", "XLU", "XLB")})
    if not os.path.exists(os.path.join(folder, "c2_trades.csv")):
        c2.plan(folder)
    df = c2.price(folder, SAVED + glob.glob(os.path.join(folder, "bars", "*")))
    df = df[pd.to_datetime(df.entry_day).dt.date <= END]
    status = df.groupby(["ticker", "status"]).size().unstack(fill_value=0)
    ok = df[df.status == "ok"].copy()
    for c in ("entry_day", "exit_day"):
        ok[c] = pd.to_datetime(ok[c]).dt.date
    bars = load_bars(SAVED + glob.glob(os.path.join(folder, "bars", "*")))
    days = tdays()
    rows = []
    for name, g in [("5 new ETFs", ok)] + [(t, ok[ok.ticker == t]) for t in NEW_ETFS]:
        if len(g) == 0:
            rows.append(dict(test=f"C2 rules, {name}", cost="real", n=0))
            continue
        rows += score(g.credit, g.exit_debit, g.exit_day, f"C2 rules, {name}")
        tp = take_profit(g, bars, days)
        rows += score(g.credit, [x[1] for x in tp], [x[0] for x in tp], f"C2 rules + TP 50%, {name}")
    for per, g in (("2024-25", ok[ok.entry_day < date(2026, 1, 1)]), ("2026", ok[ok.entry_day >= date(2026, 1, 1)])):
        rows += score(g.credit, g.exit_debit, g.exit_day, f"C2 rules, 5 new ETFs, {per}")
    return pd.DataFrame(rows), status, ok


# ------------------------------------------------------------------ C2 / C at higher cost
def c2cost():
    bars = load_bars(SAVED)
    days = tdays()
    t = pd.read_csv("results/2026-12-05-c2-trades.csv")
    t = t[(t.status == "ok") & t.ticker.isin(["DIA", "XLK", "XLV", "XLI"])].copy()
    c = pd.read_csv("results/real_option_trades.csv")
    c = c[(c.status == "ok") & (c.strat == "C")].copy()
    rows = []
    for name, g in (("C2 (DIA, XLK, XLV, XLI)", t), ("C (SPY, QQQ, IWM)", c)):
        for col in ("entry_day", "exit_day"):
            g[col] = pd.to_datetime(g[col]).dt.date
        rows += score(g.credit, g.exit_debit, g.exit_day, f"{name}, rule exit")
        tp = take_profit(g, bars, days)
        rows += score(g.credit, [x[1] for x in tp], [x[0] for x in tp], f"{name}, TP 50%")
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ CW neighbors
VERSIONS = {"W5 (C)": (0.30, 5), "W7": (0.30, 7), "W8": (0.30, 8), "W10 (CW live)": (0.30, 10),
            "0.40d W10": (0.40, 10), "0.40d W5": (0.40, 5)}


def cw_trades():
    c = pd.read_csv("results/real_option_trades.csv", parse_dates=["entry_day", "exit_day", "expiration"])
    c = c[c.strat == "C"]
    rows = []
    for r in c.itertuples():
        e = r.expiration.date()
        k40 = pick_strike(r.S_entry, r.vol_est, r.dte, 0.40, "put")
        for v, (dl, w) in VERSIONS.items():
            sk = r.short_k if dl == 0.30 else k40
            rows.append(dict(version=v, width=w, cap=w * 100 - 50, ticker=r.ticker, entry_day=r.entry_day.date(),
                             exit_day=r.exit_day.date(), expiration=e, S_entry=r.S_entry, short_k=sk, long_k=sk - w,
                             short_sym=occ(r.ticker, e, sk), long_sym=occ(r.ticker, e, sk - w)))
    return pd.DataFrame(rows)


def cw(folder):
    tr = cw_trades()
    bars = load_bars(SAVED + glob.glob(os.path.join(folder, "bars", "*")))
    res = []
    for r in tr.itertuples():
        row = r._asdict()
        s_in, f1 = price_on(bars, r.short_sym, r.entry_day)
        l_in, f2 = price_on(bars, r.long_sym, r.entry_day)
        s_out, _ = price_on(bars, r.short_sym, r.exit_day)
        l_out, _ = price_on(bars, r.long_sym, r.exit_day)
        if None in (s_in, l_in, s_out, l_out) or f1 or f2:
            row["status"] = "no price"
        else:
            credit, debit = s_in - l_in, max(s_out - l_out, 0.0)
            risk = (r.width - credit) * 100
            row.update(credit=round(credit, 2), exit_debit=round(debit, 2), max_risk=round(risk))
            row["status"] = "ok" if credit > 0 and risk <= r.cap else "skipped"
        res.append(row)
    df = pd.DataFrame(res)
    key = ["ticker", "entry_day"]
    ok = df[df.status == "ok"]
    common = set.intersection(*[set(map(tuple, g[key].values)) for _, g in ok.groupby("version")])
    rows = []
    for v in VERSIONS:
        g = ok[ok.version == v]
        gc = g[[tuple(x) in common for x in g[key].values]]
        for label, gg in (("own trades", g), ("same trades in every version", gc)):
            extra = dict(version=v, set=label, avg_credit=round(gg.credit.mean(), 2),
                         avg_risk=round(gg.max_risk.mean()))
            rows += score(gg.credit, gg.exit_debit, gg.exit_day, "CW neighbors", extra)
        for per, gg in (("2024-25", g[g.entry_day < date(2026, 1, 1)]), ("2026", g[g.entry_day >= date(2026, 1, 1)])):
            rows += score(gg.credit, gg.exit_debit, gg.exit_day, "CW neighbors", dict(version=v, set=per))
    status = df.groupby(["version", "status"]).size().unstack(fill_value=0)
    return pd.DataFrame(rows), status, df


# ------------------------------------------------------------------ #8 overnight on sector ETFs
SECTORS = ["XLK", "XLV", "XLI", "XLF", "XLE", "XLY", "XLP", "XLU", "XLB", "XLC"]


def overnight():
    rows = []
    for t in SECTORS:
        d = load_csv(f"data/c2/{t.lower()}_daily.csv").drop_duplicates("day").sort_values("day").reset_index(drop=True)
        n = nights(d)
        n = n[(n.day >= date(2017, 1, 1)) & ~n.bad_open]
        for v in ("down", "every"):
            g = pick(n, v)
            for cname, cst in (("real 0.01%", 0.0001), ("doubled 0.02%", 0.0002), ("0.04%", 0.0004)):
                rows.append(dict(ticker=t, version=v, cost=cname, years=f"{n.day.min().year}-{n.day.max().year}",
                                 nights_per_yr=round(len(g) / max(1, (n.day.max() - n.day.min()).days / 365.25)),
                                 **share_stats(g.ret - cst)))
        g = pick(n, "down")
        for per, lo, hi in (("2017-2019", 2017, 2020), ("2020-2022", 2020, 2023), ("2023-2026", 2023, 2027)):
            gg = g[(pd.to_datetime(g.day).dt.year >= lo) & (pd.to_datetime(g.day).dt.year < hi)]
            rows.append(dict(ticker=t, version="down", cost=f"doubled 0.02%, {per}", **share_stats(gg.ret - 0.0002)))
    return pd.DataFrame(rows)


def save_bars(folders):
    bars = load_bars(sum((glob.glob(os.path.join(f, "bars", "*")) for f in folders), []))
    rows = [dict(symbol=s, day=str(d), c=b["c"], vw=b.get("vw"), v=b.get("v")) for s, m in bars.items()
            for d, b in sorted(m.items())]
    pd.DataFrame(rows).sort_values(["symbol", "day"]).to_csv(BARS, index=False)
    print(f"saved {len(rows)} bars for {len(bars)} contracts -> {BARS}")


def main(scratch=None):
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    if scratch and glob.glob(os.path.join(scratch, "cw", "bars", "*")):
        save_bars([os.path.join(scratch, "c2new"), os.path.join(scratch, "cw")])
    if not scratch:                      # re-run from the saved bars only
        import tempfile
        scratch = tempfile.mkdtemp()
        for sub in ("c2new", "cw"):
            os.makedirs(os.path.join(scratch, sub, "bars"), exist_ok=True)
    cols = ["test", "cost", "n", "win_pct", "avg", "total", "pf", "worst_dd"]
    a, st, ok = c2new(os.path.join(scratch, "c2new"))
    print("C2 new ETFs, status:\n", st.to_string(), "\n")
    print(a[cols].to_string(index=False), "\n")
    print("real short-put delta:", ok.short_delta_real.describe().round(3).to_dict(), "\n")
    b = c2cost()
    print(b[cols].to_string(index=False), "\n")
    c, st2, cwdf = cw(os.path.join(scratch, "cw"))
    cc = cw_cautious(cwdf)
    cc.to_csv("results/2026-12-12-weekly-cw-neighbors.csv", index=False)
    print(cc[cc.cost == "doubled"][["version", "fill", "filled_in", "avg_risk", "n", "pf", "worst_dd", "pf_2024-25",
                                    "pf_2026"]].to_string(index=False), "\n")
    print("CW neighbors, status:\n", st2.to_string(), "\n")
    print(c[["version", "set", "cost", "n", "win_pct", "avg", "total", "pf", "worst_dd", "avg_credit",
             "avg_risk"]].to_string(index=False), "\n")
    o = overnight()
    print(o[["ticker", "version", "cost", "n", "nights_per_yr", "win_pct", "avg_pct", "pf", "worst_dd_pct"]]
          .to_string(index=False))
    pd.concat([a.assign(part="c2 new ETFs"), b.assign(part="c2 cost"), c.assign(part="cw neighbors")]) \
        .to_csv("results/2026-12-12-weekly-options.csv", index=False)
    o.to_csv("results/2026-12-12-weekly-overnight-sectors.csv", index=False)
    ok.to_csv("results/2026-12-12-weekly-c2-new-etf-trades.csv", index=False)
    return a, b, c, o



def cw_cautious(df):
    """Same 81 priced C trades for every version. A trade a version could not price is filled in like the research
    night did for $10 (cautious): a C ($5) loser loses (version avg risk / C avg risk) x as much, a C winner earns the
    same. 'harsh': a missing C loser loses the version's full average risk, a missing winner earns $0."""
    base = pd.read_csv("results/real_option_trades.csv")
    base = base[(base.strat == "C") & (base.status == "ok")].copy()
    base["entry_day"] = pd.to_datetime(base.entry_day).dt.date
    base["exit_day"] = pd.to_datetime(base.exit_day).dt.date
    c_risk = base.max_risk.mean()
    rows = []
    for v in VERSIONS:
        g = df[(df.version == v)].set_index(["ticker", "entry_day"])
        okv = g[g.status == "ok"]
        v_risk = okv.max_risk.mean()
        for cname, leg in LEG.items():
            for mode in ("cautious", "harsh"):
                p, filled = [], 0
                for r in base.itertuples():
                    k = (r.ticker, r.entry_day)
                    if k in okv.index:
                        x = okv.loc[k]
                        p.append(pnl(x.credit, x.exit_debit, leg))
                    else:
                        filled += 1
                        c5 = pnl(r.credit, r.exit_debit, leg)
                        if mode == "cautious":
                            p.append(c5 * v_risk / c_risk if c5 < 0 else c5)
                        else:
                            p.append(-v_risk if c5 < 0 else 0.0)
                s = stats(p, base.exit_day)
                per = {}
                for lab_, m in (("2024-25", base.entry_day < date(2026, 1, 1)), ("2026", base.entry_day >= date(2026, 1, 1))):
                    per[f"pf_{lab_}"] = stats(np.array(p)[m.values], base.exit_day[m]).get("pf")
                rows.append(dict(version=v, fill=mode, cost=cname, filled_in=filled, avg_risk=round(v_risk),
                                 avg_credit=round(okv.credit.mean(), 2), **s, **per))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
