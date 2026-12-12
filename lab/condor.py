"""BACKLOG #10: 0DTE iron condors on calm days (evening research, Dec 11 2026).

Idea: on a quiet day, sell an iron condor that expires the same day (sell an out-of-the-money put and call,
buy wings further out) and keep the credit if the index stays between the short strikes until the close.

Fixed rules (set before any result was seen, not tuned)
  tickers      SPY (main test); QQQ = second-ticker check with the same versions
  expiry       the same day (0DTE). Days with no option bars for a leg are skipped and counted
  price        underlying = open of the 1-minute SIP bar at the entry time (raw prices)
  strikes      short put = floor(price x (1 - distance)), short call = ceil(price x (1 + distance)),
               long put = short put - wing, long call = short call + wing ($1 strikes on SPY/QQQ 0DTE)
  fills        each leg at the OPEN of its first 1-minute option bar in [entry, entry + 5 min); a leg with no
               trade in that window -> no trade that day ("no price"). Credit <= 0 -> no trade
  exit         hold to the close. Settlement = close of the day's last regular-hours 1-minute bar (early-close
               days included). Legs in the money are bought/sold back at intrinsic value; others expire
  costs        per leg per side: max(1% of the price, $0.01) + $0.0005/share fees ("real");
               "doubled" = max(2%, $0.02) + $0.001; "none" for reference. Entry: 4 legs; exit: only legs
               that finish in the money. Bars are trade prints, so this comes on top of wherever the print sat
  size         1 condor; max loss = wing x 100 - credit
Tuned on older data (2024-02-20 .. 2025-06-30): 2 x 3 x 2 x 4 = 48 versions
  entry        10:00 | 12:00 ET
  distance     0.5% | 0.75% | 1.0% from the price to each short strike
  wing         $2 | $5
  calm filter  none | vix20: yesterday's VIX close < 20 | orng: first 30 minutes' range (9:30-10:00) < 0.5%
               of the open | noevent: not an FOMC, CPI or jobs-report day (data/events/us_events.csv)
Pick: best profit factor at doubled cost on older SPY data (60+ trades). Check on unseen 2025-07-01 onward.
Pass (CLAUDE.md): SPY unseen at doubled cost profitable with PF > 1.1, AND most nearby versions (one setting
changed) profitable on unseen too. QQQ (same version) is reported as an extra check.

Raw minute data stays in the GitHub Actions cache (.cache/condor), not in this public repo; only results are
committed. Runs in .github/workflows/research-condor.yml (manual / on push of this file):

    python -m lab.condor run [--out results/2026-12-11-condor]
"""
import argparse
import json
import math
import os
import sys
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

NY = "America/New_York"
START = date(2024, 2, 20)          # Alpaca option bars start Feb 2024
SPLIT = date(2025, 7, 1)           # older (tune) < SPLIT <= unseen (check)
CACHE = ".cache/condor"
TICKERS = ["SPY", "QQQ"]
MAIN = "SPY"

ENTRIES = ["10:00", "12:00"]
DISTS = [0.005, 0.0075, 0.01]
WINGS = [2, 5]
FILTERS = ["none", "vix20", "orng", "noevent"]
VIX_MAX = 20.0
ORNG_MAX = 0.005
FILL_WITHIN_MIN = 5
WINDOW = ("10:00", "12:06")        # option bars fetched per day (covers both entry windows)
MIN_TRADES_TO_PICK = 60

COSTS = {  # per leg per side: (fraction of price, minimum $, fees $ per share)
    "none": (0.0, 0.0, 0.0),
    "real": (0.01, 0.01, 0.0005),
    "doubled": (0.02, 0.02, 0.001),
}
EVENTS = "data/events/us_events.csv"
VIX = "data/vix_daily.csv"


def versions():
    return [dict(entry=e, dist=d, wing=w, filter=f) for e in ENTRIES for d in DISTS for w in WINGS for f in FILTERS]


def pxcol(entry):
    return f"px_{entry.replace(':', '')}"


def vname(v):
    return f"{v['entry'].replace(':', '')} d{v['dist'] * 100:g}% w{v['wing']} {v['filter']}"


# ---------------------------------------------------------------------- contracts and P/L
def occ(ticker, exp, kind, strike):
    return f"{ticker}{exp:%y%m%d}{kind}{int(round(strike * 1000)):08d}"


def strikes(price, dist, wing):
    sp = math.floor(price * (1 - dist))
    sc = math.ceil(price * (1 + dist))
    return {"sp": sp, "lp": sp - wing, "sc": sc, "lc": sc + wing}


def symbols(ticker, day, k):
    return {"sp": occ(ticker, day, "P", k["sp"]), "lp": occ(ticker, day, "P", k["lp"]),
            "sc": occ(ticker, day, "C", k["sc"]), "lc": occ(ticker, day, "C", k["lc"])}


def intrinsic(k, s):
    return {"sp": max(k["sp"] - s, 0.0), "lp": max(k["lp"] - s, 0.0),
            "sc": max(s - k["sc"], 0.0), "lc": max(s - k["lc"], 0.0)}


def cost_side(price, level):
    frac, lo, fee = COSTS[level]
    return max(frac * price, lo) + fee if (frac or lo) else 0.0


def condor_pnl(px, k, settle, level):
    """px: entry prices of the 4 legs (sp, lp, sc, lc). Short sp/sc, long lp/lc. Returns P/L for 1 condor."""
    credit = px["sp"] + px["sc"] - px["lp"] - px["lc"]
    iv = intrinsic(k, settle)
    value = iv["sp"] - iv["lp"] + iv["sc"] - iv["lc"]
    cost = sum(cost_side(px[x], level) for x in ("sp", "lp", "sc", "lc"))
    cost += sum(cost_side(v, level) for v in iv.values() if v > 0)
    return {"credit": round(credit, 4), "value": round(value, 4), "cost": round(cost * 100, 2),
            "pnl": round((credit - value - cost) * 100, 2)}


# ---------------------------------------------------------------------- day table (underlying)
def day_table(m):
    """m: regular-hours 1-minute bars (ts NY tz, open, high, low, close). One row per complete day."""
    m = m.sort_values("ts").copy()
    m["day"] = m.ts.dt.date
    m["hm"] = m.ts.dt.strftime("%H:%M")
    rows = []
    for d, g in m.groupby("day"):
        first = g[g.hm < "10:00"]
        if len(first) < 20 or first.hm.iloc[0] > "09:35":
            continue
        o = float(first.open.iloc[0])
        r = {"day": d, "open": o, "orng": (first.high.max() - first.low.min()) / o,
             "settle": float(g.close.iloc[-1]), "last_hm": g.hm.iloc[-1]}
        for t in ENTRIES:
            hi = (pd.Timestamp(f"2000-01-01 {t}") + pd.Timedelta(minutes=FILL_WITHIN_MIN)).strftime("%H:%M")
            at = g[(g.hm >= t) & (g.hm < hi)]
            r[pxcol(t)] = float(at.open.iloc[0]) if len(at) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def add_filters(days, vix, events):
    """vix: DataFrame(day, close). events: set of event days. Adds vix_prev, calm flags."""
    days = days.sort_values("day").reset_index(drop=True)
    v = vix.sort_values("day")
    vd, vc = list(v.day), list(v.close)
    prev = []
    j = 0
    for d in days.day:
        while j < len(vd) and vd[j] < d:
            j += 1
        prev.append(vc[j - 1] if j > 0 else np.nan)
    days["vix_prev"] = prev
    days["f_none"] = True
    days["f_vix20"] = days.vix_prev < VIX_MAX
    days["f_orng"] = days.orng < ORNG_MAX
    days["f_noevent"] = ~days.day.isin(events)
    return days


# ---------------------------------------------------------------------- simulation
def price_at(book, day, sym, entry):
    """Open of the first option bar in [entry, entry + 5 min). book[(day, sym)] = (hm array, open array)."""
    b = book.get((day, sym))
    if b is None:
        return None
    hi = (pd.Timestamp(f"2000-01-01 {entry}") + pd.Timedelta(minutes=FILL_WITHIN_MIN)).strftime("%H:%M")
    hm, op = b
    i = np.searchsorted(hm, entry)
    if i < len(hm) and hm[i] < hi and op[i] > 0:
        return float(op[i])
    return None


def simulate(ticker, days, book, v):
    """Returns (trades frame with P/L at every cost level, counts of skips)."""
    trades, skips = [], {"filtered": 0, "no stock bar": 0, "no price": 0, "no credit": 0}
    for r in days.itertuples(index=False):
        if r.day < START:
            continue
        if not getattr(r, f"f_{v['filter']}"):
            skips["filtered"] += 1
            continue
        p = getattr(r, pxcol(v["entry"]))
        if p is None or not np.isfinite(p):
            skips["no stock bar"] += 1
            continue
        k = strikes(p, v["dist"], v["wing"])
        syms = symbols(ticker, r.day, k)
        px = {leg: price_at(book, r.day, s, v["entry"]) for leg, s in syms.items()}
        if any(x is None for x in px.values()):
            skips["no price"] += 1
            continue
        if px["sp"] + px["sc"] - px["lp"] - px["lc"] <= 0:
            skips["no credit"] += 1
            continue
        row = {"day": r.day, "ticker": ticker, "price": round(p, 2), "settle": round(r.settle, 2),
               **{f"k_{x}": k[x] for x in k}, **{f"px_{x}": px[x] for x in px}}
        for level in COSTS:
            res = condor_pnl(px, k, r.settle, level)
            row["credit"], row["value"] = res["credit"], res["value"]
            row[f"pnl_{level}"], row[f"cost_{level}"] = res["pnl"], res["cost"]
        row["inside"] = k["sp"] <= r.settle <= k["sc"]
        trades.append(row)
    return pd.DataFrame(trades), skips


def stats(pnl):
    pnl = pd.Series(pnl, dtype=float)
    if pnl.empty:
        return dict(n=0, wins=0, win_rate=np.nan, pf=np.nan, avg=np.nan, total=0.0, max_dd=0.0, worst=np.nan)
    gain, loss = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    eq = pnl.cumsum()
    return dict(n=len(pnl), wins=int((pnl > 0).sum()), win_rate=round((pnl > 0).mean(), 3),
                pf=round(gain / loss, 3) if loss > 0 else np.inf, avg=round(pnl.mean(), 2),
                total=round(pnl.sum(), 2), max_dd=round((eq - eq.cummax()).min(), 2), worst=round(pnl.min(), 2))


def neighbors(v):
    out = []
    for key, grid in (("entry", ENTRIES), ("dist", DISTS), ("wing", WINGS), ("filter", FILTERS)):
        for val in grid:
            if val != v[key]:
                out.append(vname({**v, key: val}))
    return out


def study(days_by, book_by, out):
    rows, all_trades, skip_rows = [], {}, []
    for ticker in TICKERS:
        days, book = days_by.get(ticker), book_by.get(ticker, {})
        if days is None or days.empty:
            continue
        for v in versions():
            t, sk = simulate(ticker, days, book, v)
            skip_rows.append({"ticker": ticker, "version": vname(v), **sk, "trades": len(t)})
            if t.empty:
                continue
            all_trades[(ticker, vname(v))] = t
            for period, g in (("older", t[t.day < SPLIT]), ("unseen", t[t.day >= SPLIT]), ("all", t)):
                for level in COSTS:
                    rows.append({"ticker": ticker, "version": vname(v), **v, "cost": level, "period": period,
                                 **stats(g[f"pnl_{level}"]),
                                 "inside_rate": round(g.inside.mean(), 3) if len(g) else np.nan,
                                 "avg_credit": round(g.credit.mean() * 100, 2) if len(g) else np.nan})
    res = pd.DataFrame(rows)
    res.to_csv(f"{out}-versions.csv", index=False)
    pd.DataFrame(skip_rows).to_csv(f"{out}-skips.csv", index=False)

    lines = [f"versions tried: {len(versions())} (x {len(TICKERS)} tickers x {len(COSTS)} cost levels)"]
    for ticker in TICKERS:
        d = days_by.get(ticker)
        if d is not None and len(d):
            d = d[d.day >= START]
            lines.append(f"{ticker}: {len(d)} days {d.day.min()} .. {d.day.max()}; calm days: vix20 "
                         f"{int(d.f_vix20.sum())}, orng {int(d.f_orng.sum())}, noevent {int(d.f_noevent.sum())}")
    sk = pd.DataFrame(skip_rows)
    if len(sk):
        for ticker, g in sk[sk.version.str.endswith(" none")].groupby("ticker"):
            lines.append(f"{ticker} no-filter versions: trades {int(g.trades.sum())}, no price "
                         f"{int(g['no price'].sum())}, no credit {int(g['no credit'].sum())}, "
                         f"no stock bar {int(g['no stock bar'].sum())}")
    main = res[res.ticker == MAIN]
    older = main[(main.period == "older") & (main.cost == "doubled") & (main.n >= MIN_TRADES_TO_PICK)]
    if older.empty:
        lines.append("no SPY version has 60+ older trades: nothing to pick")
    else:
        best = older.sort_values(["pf", "total"], ascending=False).iloc[0]
        name = best.version
        lines.append(f"picked on older SPY (doubled cost): {name}: n {best.n}, win {best.win_rate}, PF {best.pf}, "
                     f"avg ${best.avg}, total ${best.total}, max DD ${best.max_dd}, avg credit ${best.avg_credit}")
        uns = main[(main.version == name) & (main.period == "unseen")].set_index("cost")
        for level in COSTS:
            if level in uns.index:
                u = uns.loc[level]
                lines.append(f"  unseen SPY {level}: n {u.n}, win {u.win_rate}, PF {u.pf}, avg ${u.avg}, "
                             f"total ${u.total}, max DD ${u.max_dd}, worst ${u.worst}")
        v = next(x for x in versions() if vname(x) == name)
        nb = neighbors(v)
        un = main[(main.version.isin(nb)) & (main.period == "unseen") & (main.cost == "doubled")]
        prof = int((un.total > 0).sum())
        lines.append(f"  nearby versions profitable on unseen SPY (doubled): {prof} of {len(un)}")
        for r in un.sort_values("version").itertuples(index=False):
            lines.append(f"    {r.version}: n {r.n}, PF {r.pf}, total ${r.total}")
        u = uns.loc["doubled"] if "doubled" in uns.index else None
        ok = u is not None and u.total > 0 and u.pf > 1.1 and prof > len(un) / 2
        q = res[(res.ticker == "QQQ") & (res.version == name) & (res.cost == "doubled")].set_index("period")
        for period in ("older", "unseen"):
            if period in q.index:
                r = q.loc[period]
                lines.append(f"  QQQ check {period} (doubled): n {r.n}, PF {r.pf}, avg ${r.avg}, total ${r.total}")
        lines.append(f"VERDICT: {'PASS' if ok else 'FAIL'}")
        t = all_trades.get((MAIN, name))
        if t is not None:
            t.to_csv(f"{out}-picked-trades.csv", index=False)
            t = t.copy()
            t["half"] = [f"{d.year}-H{1 if d.month <= 6 else 2}" for d in t.day]
            by = t.groupby("half").pnl_doubled.apply(lambda p: pd.Series(stats(p))).unstack()
            lines.append("picked version by half-year (SPY, doubled cost):")
            lines += ["  " + x for x in by[["n", "win_rate", "pf", "avg", "total", "worst"]].to_string().splitlines()]
            w = t.nsmallest(5, "pnl_doubled")[["day", "price", "settle", "k_sp", "k_sc", "credit", "pnl_doubled"]]
            lines.append("worst 5 trades:")
            lines += ["  " + x for x in w.to_string(index=False).splitlines()]
    ud = main[(main.period == "unseen") & (main.cost == "doubled")]
    lines.append(f"unseen SPY doubled: {int((ud.total > 0).sum())} of {len(ud)} versions profitable; best PF "
                 f"{ud.pf.max()} (seen after the fact, not a pick)")
    od = main[(main.period == "older") & (main.cost == "doubled")]
    lines.append(f"older SPY doubled: {int((od.total > 0).sum())} of {len(od)} versions profitable")
    # how often the price stays between the short strikes (no filter), per entry and distance
    lines.append("stay-inside rate (SPY, no filter, $5 wing; older / unseen):")
    for e in ENTRIES:
        for dd in DISTS:
            nm = vname(dict(entry=e, dist=dd, wing=5, filter="none"))
            a = main[(main.version == nm) & (main.cost == "doubled")].set_index("period")
            if "older" in a.index and "unseen" in a.index:
                lines.append(f"  {nm}: {a.loc['older'].inside_rate} / {a.loc['unseen'].inside_rate}; "
                             f"avg credit ${a.loc['older'].avg_credit} / ${a.loc['unseen'].avg_credit}")
    txt = "\n".join(lines)
    print(txt)
    open(f"{out}-summary.txt", "w").write(txt + "\n")
    return res


# ---------------------------------------------------------------------- data (GitHub Actions, read-only)
def load_minutes(fetch, ticker, end_day):
    """Regular-hours 1-minute SIP bars, cached by month."""
    from lab.scalper import _frame
    os.makedirs(CACHE, exist_ok=True)
    parts = []
    month = date(START.year, START.month, 1)
    while month <= end_day:
        nxt = date(month.year + month.month // 12, month.month % 12 + 1, 1)
        path = f"{CACHE}/{ticker.lower()}_{month:%Y-%m}.csv.gz"
        if os.path.exists(path) and nxt <= end_day:
            df = pd.read_csv(path)
            df["ts"] = pd.to_datetime(df.ts, utc=True).dt.tz_convert(NY)
        else:
            stop = min(nxt, end_day + timedelta(days=1))
            rows = fetch.stock_minutes(ticker, f"{month}T00:00:00Z", f"{stop}T00:00:00Z")
            df = _frame(rows) if rows else pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
            if len(df):
                hm = df.ts.dt.strftime("%H:%M")
                df = df[(hm >= "09:30") & (hm < "16:00")]
            df[["ts", "open", "high", "low", "close", "volume"]].to_csv(path, index=False)
            print(f"  fetched {ticker} {month:%Y-%m}: {len(df)} bars", flush=True)
        parts.append(df[["ts", "open", "high", "low", "close", "volume"]])
        month = nxt
    return pd.concat(parts).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def wanted_symbols(ticker, days):
    want = {}
    for r in days.itertuples(index=False):
        if r.day < START:
            continue
        s = set()
        for e in ENTRIES:
            p = getattr(r, pxcol(e))
            if not np.isfinite(p):
                continue
            for dd in DISTS:
                for w in WINGS:
                    s |= set(symbols(ticker, r.day, strikes(p, dd, w)).values())
        if s:
            want[r.day] = s
    return want


def load_options(fetch, ticker, wanted):
    """wanted: {day: set(symbols)}. Day files cached under .cache/condor/opt/. Returns {(day, sym): (hm, open)}."""
    os.makedirs(f"{CACHE}/opt", exist_ok=True)
    book = {}
    for n, (day, syms) in enumerate(sorted(wanted.items())):
        path, seen_path = f"{CACHE}/opt/{ticker}_{day}.csv.gz", f"{CACHE}/opt/{ticker}_{day}.json"
        have = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()
        seen = set(json.load(open(seen_path))) if os.path.exists(seen_path) else set()
        todo = sorted(set(syms) - seen)
        if todo:
            start = pd.Timestamp(f"{day} {WINDOW[0]}", tz=NY).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
            end = pd.Timestamp(f"{day} {WINDOW[1]}", tz=NY).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
            rows = fetch.option_minutes(todo, start, end)
            if rows:
                new = pd.DataFrame(rows)[["sym", "t", "o", "h", "l", "c", "v"]]
                have = pd.concat([have, new]) if len(have) else new
                have.to_csv(path, index=False)
            json.dump(sorted(seen | set(todo)), open(seen_path, "w"))
        if len(have):
            have = have[have.sym.isin(syms)].copy()
            have["hm"] = pd.to_datetime(have.t, utc=True).dt.tz_convert(NY).dt.strftime("%H:%M")
            have = have.sort_values("hm")
            for sym, g in have.groupby("sym"):
                book[(day, sym)] = (g.hm.values, g.o.values.astype(float))
        if n % 50 == 0:
            print(f"  {ticker} options {day}: {len(syms)} contracts ({fetch.calls} requests so far)", flush=True)
    return book


def load_vix(path=VIX):
    v = pd.read_csv(path)
    v["day"] = pd.to_datetime(v.ts.str[:10]).dt.date
    return v[["day", "close"]]


def load_event_days(path=EVENTS):
    ev = pd.read_csv(path)
    return set(pd.to_datetime(ev.date).dt.date)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--out", default="results/2026-12-11-condor")
    ap.add_argument("--end", default=None, help="last day (default: yesterday, or today after the close)")
    a = ap.parse_args(argv)
    from lab.scalper import Fetcher
    now = datetime.now(timezone.utc)
    end_day = date.fromisoformat(a.end) if a.end else (now - timedelta(hours=22)).date()
    fetch = Fetcher()
    vix, events = load_vix(), load_event_days()
    days_by, book_by = {}, {}
    for ticker in TICKERS:
        m = load_minutes(fetch, ticker, end_day)
        days = add_filters(day_table(m), vix, events)
        days_by[ticker] = days
        print(f"{ticker}: {len(m)} minute bars, {len(days)} days ({fetch.calls} requests)", flush=True)
        book_by[ticker] = load_options(fetch, ticker, wanted_symbols(ticker, days))
        print(f"{ticker}: option series loaded: {len(book_by[ticker])} ({fetch.calls} requests)", flush=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    study(days_by, book_by, a.out)
    print(f"done: {fetch.calls} data requests")


if __name__ == "__main__":
    sys.exit(main())
