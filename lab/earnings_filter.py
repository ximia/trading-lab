"""BACKLOG #19: C's rules on single stocks with an earnings filter (skip a trade when earnings fall inside the hold).

Question: C's classic RSI-2 put spreads lost on the 7 mega caps in the C2 study (results/2026-12-05-c2-more-symbols.md:
stocks PF 1.19 real, 1.00 at doubled costs). Is it the earnings gaps? If we skip any entry whose planned hold contains
an earnings release, do the remaining stock trades clear the bar?

Data
  earnings   data/events/earnings.csv (lab/earnings.py): every 8-K with Item 2.02 from SEC EDGAR, 2016-2026.
             react_day = first session that trades on the news (before 9:30 ET -> same day, else next day).
             All Item 2.02 filings count (for TSLA that includes the quarterly delivery reports, filed as 2.02).
  build      shares 2016-12 to 2023-12 (data/c2, VIX from data/vix_daily.csv): never used for the filter.
  check      the 165 priced stock trades of the C2 study, Feb 2024 - Nov 2026, real Alpaca option prices
             (results/2026-12-05-c2-trades.csv). The filter was never fitted on them, but the idea came from looking at
             this period's failure, so it is not perfectly clean.

Rule versions (fixed before looking at results)
  main       skip when an earnings react_day falls after the entry day and on or before the planned last day
             (10 trading days, or 2 trading days before the spread's expiration if sooner): the most the trade can
             be held, known at entry.
  nearby     same with a fixed window of N trading days after entry, N = 3, 5, 7, 10, 12, 15.
  7 versions x (build shares, check options) = the comparisons; costs real ($0.03/leg) and doubled ($0.06/leg).

Pass (CLAUDE.md): kept trades profitable on the check period with PF > 1.1 at DOUBLED costs (the lab's cautious bar),
better than no filter, and most nearby windows profitable and better too.

    python -m lab.earnings_filter            # writes results/2026-12-08-earnings-filter-*.csv, prints the tables
"""
import math
import sys
from datetime import date

import numpy as np
import pandas as pd

from lab.data import load_csv, merge
from lab.optreal import COSTS, load_bars, price_on, stats
from lab.rsi2 import indicators, pick_strike, rule_path

STOCKS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
BUILD_START, BUILD_END = date(2016, 12, 5), date(2024, 1, 1)      # VIX file starts Dec 5, 2016
WINDOWS = [3, 5, 7, 10, 12, 15]
MAX_HOLD, CLOSE_WITHIN = 10, 2
SHARE_COST = 0.0002                                                # round trip, as in the C2 older-period check
OUT = "results/2026-12-08-earnings-filter"


def load_earnings(path="data/events/earnings.csv"):
    e = pd.read_csv(path, parse_dates=["react_day"])
    e["react_day"] = e.react_day.dt.date
    return {t: sorted(g.react_day) for t, g in e.groupby("ticker")}


def hit(react_days, tdays, entry, n=None, last=None):
    """True if a react_day falls in (entry, end], end = `last` or the n-th trading day after entry."""
    if last is None:
        after = [d for d in tdays if d > entry]
        last = after[min(n, len(after)) - 1] if after else entry
    return any(entry < d <= last for d in react_days)


def planned_last(tdays, entry, expiration=None):
    after = [d for d in tdays if d > entry]
    last = after[min(MAX_HOLD, len(after)) - 1]
    if expiration is not None:
        left = [d for d in tdays if d <= expiration]
        forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else expiration
        last = min(last, forced)
    return last


def build_trades(earn):
    """Share trades on the older data, with the 0.30-delta strike the spread would have used (C2 vol estimate)."""
    spy = merge(load_csv("data/old/spy_daily_2006_2016.csv"), load_csv("data/spy_daily.csv"))
    spy = indicators(spy).reset_index(drop=True)
    spy["rv60"] = np.log(spy.close).diff().rolling(60).std() * math.sqrt(252)
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    rows = []
    for t in STOCKS:
        df = indicators(load_csv(f"data/c2/{t.lower()}_daily.csv")).reset_index(drop=True)
        df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
        tdays = list(df.day)
        trades, _ = rule_path(df, BUILD_START, "classic")
        for tr in trades:
            e_day, x_day = date.fromisoformat(tr["entry_day"]), date.fromisoformat(tr["exit_day"])
            if e_day >= BUILD_END or e_day not in vix.index:
                continue
            r = df[df.day == e_day].iloc[0]
            last = planned_last(tdays, e_day)
            ratio = float(np.clip(r.rv60 / spy.loc[spy.day == e_day, "rv60"].iloc[0], 0.5, 5.0))
            k = pick_strike(float(r.close), float(vix[e_day]) * ratio, 14, 0.30, "put")
            s_exit = float(df.loc[df.day == x_day, "close"].iloc[0])
            row = dict(ticker=t, entry_day=e_day, exit_day=x_day, ret=tr["return_pct"] / 100 - SHARE_COST,
                       S_entry=float(r.close), short_k=k, S_exit=s_exit, breach=s_exit < k,
                       hit_main=hit(earn[t], tdays, e_day, last=last))
            for n in WINDOWS:
                row[f"hit_{n}"] = hit(earn[t], tdays, e_day, n=n)
            row["hit_actual"] = hit(earn[t], tdays, e_day, last=x_day)     # look-ahead, diagnostic only
            rows.append(row)
    return pd.DataFrame(rows)


def check_trades(earn):
    tr = pd.read_csv("results/2026-12-05-c2-trades.csv")
    tr = tr[(tr.group == "stock") & (tr.status == "ok")].copy()
    for c in ("entry_day", "exit_day", "expiration"):
        tr[c] = pd.to_datetime(tr[c]).dt.date
    days = {t: list(indicators(load_csv(f"data/c2/{t.lower()}_daily.csv")).day) for t in STOCKS}
    tr["hit_main"] = [hit(earn[r.ticker], days[r.ticker], r.entry_day,
                          last=planned_last(days[r.ticker], r.entry_day, r.expiration)) for r in tr.itertuples()]
    for n in WINDOWS:
        tr[f"hit_{n}"] = [hit(earn[r.ticker], days[r.ticker], r.entry_day, n=n) for r in tr.itertuples()]
    tr["hit_actual"] = [hit(earn[r.ticker], days[r.ticker], r.entry_day, last=r.exit_day) for r in tr.itertuples()]
    tr["breach"] = tr.S_exit < tr.short_k
    return tr


def share_stats(ret):
    ret = pd.Series(ret, dtype=float)
    if len(ret) == 0:
        return dict(n=0)
    w, l = ret[ret > 0].sum(), -ret[ret < 0].sum()
    return dict(n=len(ret), win_pct=round(100 * (ret > 0).mean()), avg_pct=round(100 * ret.mean(), 2),
                pf=round(w / l, 2) if l > 0 else float("inf"))


def tables(b, c):
    versions = ["main"] + [str(n) for n in WINDOWS] + ["actual"]
    rows = []
    for v in versions:
        col = f"hit_{v}"
        kb, sb = b[~b[col]], b[b[col]]
        kc, sc = c[~c[col]], c[c[col]]
        r = dict(version=v if v in ("main", "actual") else f"{v} days")
        for name, g in (("build_kept", kb), ("build_skipped", sb)):
            s = share_stats(g.ret)
            r.update({f"{name}_n": s["n"], f"{name}_pf": s.get("pf"), f"{name}_avg_pct": s.get("avg_pct"),
                      f"{name}_breach_pct": round(100 * g.breach.mean()) if len(g) else None})
        for name, g in (("check_kept", kc), ("check_skipped", sc)):
            for cost in ("real", "double"):
                s = stats(g[f"pnl_{cost}"], g.exit_day)
                r.update({f"{name}_{cost}_n": s["n"], f"{name}_{cost}_pf": s.get("pf"),
                          f"{name}_{cost}_avg": s.get("avg"), f"{name}_{cost}_total": s.get("total")})
            r[f"{name}_breach_pct"] = round(100 * g.breach.mean()) if len(g) else None
        k24, k26 = kc[pd.to_datetime(kc.entry_day) < "2026-01-01"], kc[pd.to_datetime(kc.entry_day) >= "2026-01-01"]
        r["check_kept_double_pf_2024_25"] = stats(k24.pnl_double, k24.exit_day).get("pf")
        r["check_kept_double_pf_2026"] = stats(k26.pnl_double, k26.exit_day).get("pf")
        r["check_kept_double_worst_dd"] = stats(kc.pnl_double, kc.exit_day).get("worst_dd")
        rows.append(r)
    return pd.DataFrame(rows)


def by_ticker(c, col="hit_main"):
    rows = []
    for t in STOCKS:
        g = c[c.ticker == t]
        k, s = g[~g[col]], g[g[col]]
        rows.append(dict(ticker=t, all_n=len(g), all_double_pf=stats(g.pnl_double, g.exit_day).get("pf"),
                         kept_n=len(k), kept_double_pf=stats(k.pnl_double, k.exit_day).get("pf"),
                         kept_double_total=stats(k.pnl_double, k.exit_day).get("total"),
                         skipped_n=len(s), skipped_double_total=stats(s.pnl_double, s.exit_day).get("total")))
    return pd.DataFrame(rows)


def exit_before(earn, b, c):
    """Version 8, added after the 'actual' diagnostic (see results file): keep C's entries, but close any trade still
    open at the close of the session BEFORE an earnings reaction day; if that session is the entry day, skip."""
    out = {}
    # build period: shares
    rows = []
    for t in STOCKS:
        df = load_csv(f"data/c2/{t.lower()}_daily.csv")
        tdays, close = list(df.day), df.set_index("day").adjclose
        for r in b[b.ticker == t].itertuples():
            react = [d for d in earn[t] if r.entry_day < d <= r.exit_day]
            x, status = r.exit_day, "same"
            if react:
                x = max(d for d in tdays if d < react[0])
                status = "skip" if x <= r.entry_day else "early"
            if status == "skip":
                continue
            ret = close[x] / close[r.entry_day] - 1 - SHARE_COST
            k_close = float(df.loc[df.day == x, "close"].iloc[0])
            rows.append(dict(ticker=t, ret=ret, breach=k_close < r.short_k, status=status))
    bb = pd.DataFrame(rows)
    out["build"] = dict(**share_stats(bb.ret), breach_pct=round(100 * bb.breach.mean()),
                        early=int((bb.status == "early").sum()), skipped=len(b) - len(bb))
    # check period: real option prices on the new exit day
    bars = load_bars(["data/options/c2_put_bars.csv"])
    rows = []
    for r in c.itertuples():
        react = [d for d in earn[r.ticker] if r.entry_day < d <= r.exit_day]
        if not react:
            rows.append(dict(ticker=r.ticker, exit_day=r.exit_day, status="same", real=r.pnl_real,
                             double=r.pnl_double))
            continue
        tdays = list(load_csv(f"data/c2/{r.ticker.lower()}_daily.csv").day)
        x = max(d for d in tdays if d < react[0])
        if x <= r.entry_day:
            rows.append(dict(ticker=r.ticker, exit_day=r.exit_day, status="skip"))
            continue
        s_out, f1 = price_on(bars, r.short_sym, x)
        l_out, f2 = price_on(bars, r.long_sym, x)
        if s_out is None or l_out is None:
            rows.append(dict(ticker=r.ticker, exit_day=x, status="no price"))
            continue
        debit = max(s_out - l_out, 0.0)
        pnl0 = (r.credit - debit) * 100
        rows.append(dict(ticker=r.ticker, exit_day=x, status="early" + (" (stale)" if f1 or f2 else ""),
                         real=pnl0 - 2 * COSTS["real"] * 100, double=pnl0 - 4 * COSTS["real"] * 100))
    cc = pd.DataFrame(rows)
    ok = cc[cc.status.isin(["same", "early", "early (stale)"])]
    out["check_status"] = cc.status.value_counts().to_dict()
    for cost in ("real", "double"):
        out[f"check_{cost}"] = stats(ok[cost], ok.exit_day)
    e = ok[ok.status.str.startswith("early")]
    out["check_early_trades"] = dict(n=len(e), real_total=round(e.real.sum()), double_total=round(e.double.sum()))
    out["check_held_through_orig"] = dict(n=int(c.hit_actual.sum()),
                                          real_total=round(c[c.hit_actual].pnl_real.sum()),
                                          double_total=round(c[c.hit_actual].pnl_double.sum()))
    ok24 = ok[pd.to_datetime(ok.exit_day) < "2026-01-01"]
    ok26 = ok[pd.to_datetime(ok.exit_day) >= "2026-01-01"]
    out["check_double_pf_2024_25"] = stats(ok24.double, ok24.exit_day).get("pf")
    out["check_double_pf_2026"] = stats(ok26.double, ok26.exit_day).get("pf")
    cc.to_csv(f"{OUT}-exit-before.csv", index=False)
    return out


def main():
    earn = load_earnings()
    b, c = build_trades(earn), check_trades(earn)
    t = tables(b, c)
    bt = by_ticker(c)
    eb = exit_before(earn, b, c)
    print("exit before earnings:", eb)
    base_b, base_c = share_stats(b.ret), {k: stats(c[f"pnl_{k}"], c.exit_day) for k in ("real", "double")}
    b.to_csv(f"{OUT}-build.csv", index=False)
    c.to_csv(f"{OUT}-check.csv", index=False)
    t.to_csv(f"{OUT}-versions.csv", index=False)
    bt.to_csv(f"{OUT}-tickers.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    print("build (shares, no filter):", base_b, "breach %", round(100 * b.breach.mean()))
    print("check (options, no filter):", base_c, "breach %", round(100 * c.breach.mean()))
    print(t.T.to_string())
    print(bt.to_string())
    return b, c, t


if __name__ == "__main__":
    main()
    sys.exit(0)
