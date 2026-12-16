"""BACKLOG #22: which debit-spread SHAPE should strategy E buy with its $400-500 budget?

Live problem (Dec 7-15): E's executor buys a ~0.60-delta option and sells a ~0.30-delta one, then pulls the short
strike closer until the cost fits the cap. On a $600+ ETF that leaves a $5-7 wide, in-the-money spread costing ~60%
of its width: the most it can make is ~2/3 of what it risks, and +50% needs the spread at ~90% of its width.

This is a comparison of shapes, not a test of E's judgment (AI picks can't be backtested). Every shape gets the SAME
entries, the SAME live exits and the SAME costs.

FIXED BEFORE LOOKING AT ANY RESULT
  entries      first trading day of each week, Feb 26 2024 .. Oct 26 2026, two ways to choose the direction:
                 both   a call AND a put spread every week (no skill at all: shows what the shape itself costs)
                 trend  bull if the close is above its 20- and 50-day averages, bear if below both, else no trade
                        (a mechanical stand-in for E's "trend" check)
  tickers      main: SPY, QQQ, IWM (what E can really buy). Second group: AAPL MSFT NVDA AMZN GOOGL META TSLA
               (live quotes on those are often too wide to fill; bars can't show that, so they are a side check)
  expiration   the Friday ~45 days out (weekday rules below; falls back to one week earlier/later if not traded yet)
  shapes       long delta 0.60 (live), 0.55, 0.50, 0.45, 0.40; short strike starts at long delta - 0.30 and moves
               closer until cost (mid + $0.12) fits the cap; caps $500 and $400 -> 5 x 2 = 10 versions
  exits        E's live rules checked once a day: +50%, -50%, 10 days left (no "wrong price" level: needs a human/AI)
  costs        per leg round trip: real $0.03, doubled $0.06, paper $0.12 (= what live round trips really cost)
  build/check  shapes are compared on entries in 2024-25; 2026 is the unseen check
  decision     recommend a shape to C only if the best one on build (profit factor, doubled cost, 'both' + 'trend'
               pooled, $500 cap, main tickers) also beats the live shape on 2026 in profit factor AND average trade,
               and the nearby versions (+-0.05 delta, $400 cap) beat the live shape on 2026 too

PRICES: old option quotes aren't stored, only trades, and a 45-day in-the-money strike may trade once a day. Pricing a
spread from two last trades hours apart gives fake +50%/-50% hits. So each day's mark is built from ALL trades in the
last hour (15:00-16:00 ET): every contract's volume-weighted price against the stock's volume-weighted price in the
same hour -> implied vols -> one smooth curve per expiration (quadratic, small put/call offset, outliers trimmed).
Both legs are then priced off that curve at the same stock price. No trades that hour: yesterday's curve, today's
stock price ("carried").

    python -m lab.e_shape fetch <out.csv.gz>          # GitHub Actions: read-only market data -> daily curves
    python -m lab.e_shape score <curves.csv.gz> <results prefix>
"""
import json
import math
import os
import sys
import time
from datetime import date, timedelta
from statistics import NormalDist

import numpy as np
import pandas as pd

from lab.data import load_csv

NY = "America/New_York"
START, SPLIT, LAST_ENTRY = date(2024, 2, 26), date(2026, 1, 1), date(2026, 10, 26)
MAIN = ["SPY", "QQQ", "IWM"]
STOCKS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
TICKERS = MAIN + STOCKS
LONGS = [0.60, 0.55, 0.50, 0.45, 0.40]
CAPS = [500, 400]
GAP = 0.30                         # short delta starts this far under the long delta (live: 0.60 / 0.30)
ENTRY_HALF = 0.12                  # $ a share over mid when the cap is checked (live checks the natural price)
TAKE, STOP, EXIT_DTE = 0.50, 0.50, 10
LEG = {"real": 0.03, "doubled": 0.06, "paper": 0.12}
R, Q = 0.043, {"SPY": 0.012, "QQQ": 0.005, "IWM": 0.011}
MIN_POINTS = 5
N = NormalDist()
CURVES = "data/options/shape_curves.csv.gz"


# ---------------------------------------------------------------------------------------------- pricing
def bs(S, K, T, vol, kind, q=0.0, r=R):
    if T <= 1e-6 or vol <= 1e-6:
        return max(S - K, 0.0) if kind == "C" else max(K - S, 0.0)
    sd = vol * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / sd
    call = S * math.exp(-q * T) * N.cdf(d1) - K * math.exp(-r * T) * N.cdf(d1 - sd)
    return call if kind == "C" else call - S * math.exp(-q * T) + K * math.exp(-r * T)


def delta(S, K, T, vol, kind, q=0.0, r=R):
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    c = math.exp(-q * T) * N.cdf(d1)
    return c if kind == "C" else c - math.exp(-q * T)


def implied_vol(S, K, T, price, kind, q=0.0):
    lo, hi = 0.03, 3.0
    if price <= bs(S, K, T, lo, kind, q) or price >= bs(S, K, T, hi, kind, q):
        return None
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, T, m, kind, q) < price else (lo, m)
    return (lo + hi) / 2


def fit_curve(S, T, pts, q=0.0):
    """pts: [(strike, 'C'|'P', price, volume)] from the same hour as stock price S.
    Returns dict(a, b, c, d, n, err, lo, hi): iv = a + b*x + c*x^2 + d*(put), x = ln(K/S)/sqrt(T); err = median
    absolute price miss in $ (fitted vs traded). None if there are too few usable points."""
    rows = []
    for k, kind, p, v in pts:
        iv = implied_vol(S, k, T, p, kind, q)
        if iv is not None and p >= 0.05:
            rows.append((math.log(k / S) / math.sqrt(T), 1.0 if kind == "P" else 0.0, iv, min(v, 200) ** 0.5, k, kind, p))
    if len(rows) < MIN_POINTS:
        return None
    a = np.array([r[:4] for r in rows], dtype=float)
    x, put, iv, w = a.T
    both = 0 < put.sum() < len(put)
    cols = [np.ones_like(x), x] + ([x * x] if len(x) >= 8 else []) + ([put] if both else [])
    X = np.column_stack(cols)
    ww = w.copy()
    for _ in range(6):                                   # trim outliers (stale prints) with Tukey weights
        coef, *_ = np.linalg.lstsq(X * ww[:, None], iv * ww, rcond=None)
        res = iv - X @ coef
        s = max(1.4826 * np.median(np.abs(res)), 0.002)
        ww = w * np.sqrt(np.clip(1 - (res / (4.685 * s)) ** 2, 0, None) ** 2 + 1e-9)
    coef = list(coef)
    out = dict(a=coef[0], b=coef[1], c=coef[2] if len(x) >= 8 else 0.0, d=coef[-1] if both else 0.0,
               n=len(rows), lo=min(r[4] for r in rows), hi=max(r[4] for r in rows))
    miss = [abs(price(S, r[4], T, r[5], out, q) - r[6]) for r in rows]
    out["err"] = float(np.median(miss))
    return out


def vol_at(S, K, T, kind, cv):
    x = float(np.clip(math.log(K / S) / math.sqrt(T), -1.2, 1.2))
    return float(np.clip(cv["a"] + cv["b"] * x + cv["c"] * x * x + (cv["d"] if kind == "P" else 0.0), 0.04, 3.0))


def price(S, K, T, kind, cv, q=0.0):
    return bs(S, K, T, vol_at(S, K, T, kind, cv), kind, q)


# ---------------------------------------------------------------------------------------------- entries
def daily(t):
    p = f"data/{t.lower()}_daily.csv"
    df = load_csv(p if os.path.exists(p) else f"data/c2/{t.lower()}_daily.csv").reset_index(drop=True)
    for n in (20, 50):
        df[f"ma{n}"] = df.close.rolling(n).mean()
    df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
    return df.set_index("day")


def weeks(days):
    """First trading day of each week inside the test window."""
    out, seen = [], set()
    for d in sorted(days):
        wk = d.isocalendar()[:2]
        if wk not in seen:
            seen.add(wk)
            if START <= d <= LAST_ENTRY:
                out.append(d)
    return out


def expirations(d, tdays):
    """Fridays 30-60 days out, closest to 45 first (Thursday when Friday is a market holiday)."""
    fr = [d + timedelta(days=n) for n in range(38, 54) if (d + timedelta(days=n)).weekday() == 4]
    out = []
    for e in sorted(fr, key=lambda e: (abs((e - d).days - 45), e)):
        out.append(e if e in tdays or e > max(tdays) else e - timedelta(days=1))
    return out


def strikes(t, S, vol, dte):
    """Strike grid to fetch, calls and puts: from the 0.60-delta side to where a $500 spread can reach."""
    s = vol * math.sqrt(dte / 365)
    step = 1.0 if t in MAIN else (2.5 if S < 250 else 5.0)
    reach = 22 if t in MAIN else 26

    def grid(lo, hi):
        st = step if (hi - lo) / step <= 48 else 2 * step        # very high volatility: every second strike
        return [float(k) for k in np.arange(math.floor(lo / st) * st, hi + st, st)]
    calls = grid(S * math.exp(-0.36 * s), min(S * math.exp(1.35 * s), S * math.exp(0.32 * s) + reach))[:50]
    puts = grid(max(S * math.exp(-1.35 * s), S * math.exp(-0.32 * s) - reach), S * math.exp(0.36 * s))[-50:]
    return calls, puts


def occ(t, exp_, kind, k):
    return f"{t}{exp_:%y%m%d}{kind}{int(round(k * 1000)):08d}"


def parse(sym):
    i = len(sym) - 15
    return sym[:i], sym[i + 6], int(sym[i + 7:]) / 1000


# ---------------------------------------------------------------------------------------------- fetch
def fetch(out_csv, budget_min=95):
    """One row per ticker x entry week x day: stock price of the last hour, the fitted curve, traded strikes.
    Saves as it goes; run it again to continue where a stopped run left off."""
    t0 = time.time()
    from lab.scalper import Fetcher
    f = Fetcher()
    spot = {}
    for t in TICKERS:
        params = {"symbols": t, "timeframe": "1Hour", "start": "2024-02-20", "end": "2026-12-12", "feed": "sip",
                  "adjustment": "raw", "limit": 10000}
        while True:
            r = f.get("/v2/stocks/bars", params)
            for b in (r.get("bars") or {}).get(t, []):
                ts = pd.Timestamp(b["t"]).tz_convert(NY)
                if ts.hour == 15:
                    spot[(t, ts.date())] = b["vw"]
            if not r.get("next_page_token"):
                break
            params["page_token"] = r["next_page_token"]
    print(f"stock last-hour prices: {len(spot)} ({f.calls} requests)", flush=True)
    d = {t: daily(t) for t in {*TICKERS, "SPY"}}
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    tdays = set(d["SPY"].index)
    rows, log = [], []
    if os.path.exists(out_csv):
        rows = pd.read_csv(out_csv, keep_default_na=False, na_values=[""]).to_dict("records")
    done = {str(x["entry"]) for x in rows}

    def save():
        os.makedirs(os.path.dirname(out_csv) or ".", exist_ok=True)
        pd.DataFrame(rows).to_csv(out_csv, index=False)

    def grab(todo):
        """todo: [(ticker, entry, expiration, symbols)] of one week -> {symbol: {day: (vw, volume)}}, {symbol: days}"""
        syms = [s for x in todo for s in x[3]]
        last, seen = {}, {}
        a, b = min(x[1] for x in todo), max(x[2] for x in todo) - timedelta(days=EXIT_DTE - 4)
        for i in range(0, len(syms), 100):
            params = {"symbols": ",".join(syms[i:i + 100]), "timeframe": "1Hour", "start": str(a), "end": str(b),
                      "limit": 10000}
            while True:
                r = f.get("/v1beta1/options/bars", params)
                for s, bars in (r.get("bars") or {}).items():
                    for x in bars:
                        ts = pd.Timestamp(x["t"]).tz_convert(NY)
                        seen.setdefault(s, set()).add(ts.date())
                        if ts.hour == 15:
                            last.setdefault(s, {})[ts.date()] = (x["vw"], x["v"])
                if not r.get("next_page_token"):
                    break
                params["page_token"] = r["next_page_token"]
        return last, seen

    for wk in weeks(tdays):
        if str(wk) in done:
            continue
        if time.time() - t0 > budget_min * 60:
            print(f"time budget used at {wk}: run again to continue", flush=True)
            break
        pending = {t: 0 for t in TICKERS}
        while pending:
            todo = []
            for t, n in pending.items():
                exps = expirations(wk, tdays)
                S = spot.get((t, wk))
                if S is None or wk not in d[t].index or n >= len(exps):
                    log.append((t, wk, "no data" if n == 0 else "no expiration traded"))
                    continue
                vx = float(vix[vix.index <= wk].iloc[-1]) / 100
                ratio = float(np.clip(d[t].rv60[wk] / d["SPY"].rv60[wk], 0.5, 5))
                cs, ps = strikes(t, S, vx * ratio, (exps[n] - wk).days)
                todo.append((t, wk, exps[n], [occ(t, exps[n], "C", k) for k in cs] +
                             [occ(t, exps[n], "P", k) for k in ps]))
            if not todo:
                break
            last, seen = grab(todo)
            again = {}
            for t, _, exp_, syms in todo:
                if sum(wk in seen.get(s, ()) for s in syms) < MIN_POINTS:
                    again[t] = pending[t] + 1            # this expiration isn't trading yet: try the next closest
                    continue
                end = exp_ - timedelta(days=EXIT_DTE - 4)
                listed = {k: ";".join(f"{parse(s)[2]:g}" for s in syms if s in seen and parse(s)[1] == k) for k in "CP"}
                for day in sorted(x for x in tdays if wk <= x <= end):
                    S = spot.get((t, day))
                    if S is None:
                        continue
                    pts = [(parse(s)[2], parse(s)[1], *last[s][day]) for s in syms if day in last.get(s, {})]
                    cv = fit_curve(S, (exp_ - day).days / 365, pts, Q.get(t, 0.0)) or {}
                    rows.append(dict(ticker=t, entry=wk, expiration=exp_, day=day, S=round(S, 3), pts=len(pts),
                                     **{k: round(v, 5) for k, v in cv.items()},
                                     calls=listed["C"] if day == wk else "", puts=listed["P"] if day == wk else ""))
            pending = again
        print(f"{wk}: {len(rows)} curve rows, {f.calls} requests", flush=True)
        save()
    save()
    print(f"saved {len(rows)} rows to {out_csv}; not priced: {len(log)} {log[:12]}")


# ---------------------------------------------------------------------------------------------- scoring
def pick(S, T, kind, ks, cv, long_d, cap, q=0.0):
    """Live picker (lab/research.py) on the fitted curve: (long strike, short strike, mid cost) or None."""
    dl = {k: abs(delta(S, k, T, vol_at(S, k, T, kind, cv), kind, q)) for k in ks}
    if len(dl) < 2:
        return None
    kl = min(dl, key=lambda k: abs(dl[k] - long_d))
    ks0 = min(dl, key=lambda k: abs(dl[k] - (long_d - GAP)))
    if kind == "C":
        shorts = sorted([k for k in dl if kl < k <= max(ks0, kl + 1)], reverse=True)
    else:
        shorts = sorted([k for k in dl if min(ks0, kl - 1) <= k < kl])
    for k in shorts:
        mid = price(S, kl, T, kind, cv, q) - price(S, k, T, kind, cv, q)
        nat = mid + ENTRY_HALF
        if 0 < nat * 100 <= cap and nat < abs(k - kl):
            return kl, k, mid
    return None


def run_trade(g, kind, long_d, cap, q=0.0):
    """g: the curve rows of one ticker/entry week, day order (first row = entry day). Returns a dict with status."""
    first = g[0]
    if not first["n"] >= MIN_POINTS:
        return dict(status="no price on entry day")
    exp_ = first["expiration"]
    ks = [float(x) for x in str(first["calls" if kind == "C" else "puts"]).split(";") if x and x != "nan"]
    T0 = (exp_ - first["day"]).days / 365
    got = pick(first["S"], T0, kind, ks, first, long_d, cap, q)
    if got is None:
        return dict(status="no spread fits")
    kl, k, debit = got
    width, cv, carried = abs(k - kl), first, 0
    for r in g[1:]:
        dte = (exp_ - r["day"]).days
        if r["n"] >= MIN_POINTS:
            cv = r
        else:
            carried += 1
        v = price(r["S"], kl, dte / 365, kind, cv, q) - price(r["S"], k, dte / 365, kind, cv, q)
        v = float(np.clip(v, 0.0, width))
        why = ("take profit" if v >= debit * (1 + TAKE) else "stop" if v <= debit * (1 - STOP)
               else "10 days left" if dte <= EXIT_DTE else "")
        if why:
            t = dict(exit=r["day"], why=why, long_k=kl, short_k=k, width=width, debit=round(debit, 3),
                     exit_value=round(v, 3), cost_pct=round(100 * debit / width, 1), held=(r["day"] - first["day"]).days,
                     max_gain_pct=round(100 * (width / debit - 1), 1), carried=carried)
            for name, c in LEG.items():
                t[f"pnl_{name}"] = round((v - debit) * 100 - 2 * c * 100, 2)
            return {**t, "status": "ok"}
    return dict(status="no exit found")


def trades(curves):
    df = pd.read_csv(curves)
    for c in ("entry", "expiration", "day"):
        df[c] = pd.to_datetime(df[c]).dt.date
    df["n"] = df["n"].fillna(0)
    d = {t: daily(t) for t in {*TICKERS, "SPY"}}
    rows = []
    for (t, wk), g in df.groupby(["ticker", "entry"], sort=False):
        g = g.sort_values("day").to_dict("records")
        px = d[t]
        if g[0]["day"] != wk or wk not in px.index:
            continue
        # a stock split inside the trade changes strikes: raw price / split-adjusted close jumps
        f = [x["S"] / px.close[x["day"]] for x in g if x["day"] in px.index]
        if max(f) / min(f) > 1.2:
            continue
        r = px.loc[wk]
        trend = "C" if r.close > max(r.ma20, r.ma50) else "P" if r.close < min(r.ma20, r.ma50) else ""
        T0 = (g[0]["expiration"] - wk).days / 365
        end = [x for x in g if (x["expiration"] - x["day"]).days >= EXIT_DTE][-1]
        hold = max((end["day"] - wk).days, 1) / 365
        atm = g[0].get("a")
        for kind in "CP":
            sign = 1 if kind == "C" else -1
            z = sign * math.log(end["S"] / g[0]["S"]) / (atm * math.sqrt(hold)) if atm and atm == atm else np.nan
            for ld in LONGS:
                for cap in CAPS:
                    base = dict(ticker=t, group="main" if t in MAIN else "stocks", entry=wk,
                                period="2024-25" if wk < SPLIT else "2026", kind=kind, trend=trend == kind,
                                long_delta=ld, cap=cap, z=round(z, 3), dte=round(T0 * 365))
                    rows.append({**base, **run_trade(g, kind, ld, cap, Q.get(t, 0.0))})
    return pd.DataFrame(rows)


def stats(x, col="pnl_doubled"):
    if not len(x):
        return dict(n=0)
    p = x[col]
    loss = -p[p < 0].sum()
    eq = x.groupby("exit")[col].sum().sort_index().cumsum()
    return dict(n=len(x), win=round(100 * (p > 0).mean(), 1), pf=round(p[p > 0].sum() / loss, 2) if loss else np.inf,
                avg=round(p.mean(), 1), total=round(p.sum()),
                ret=round(100 * p.sum() / (x.debit.sum() * 100), 1),        # % of the money put at risk
                worst_dd=round(float((eq - eq.cummax().clip(lower=0)).min())))


def tables(df):
    ok = df[df.status == "ok"]
    out = {}
    L = []
    for grp in ("main", "stocks"):
        for cap in CAPS:
            for ld in LONGS:
                a = df[(df.group == grp) & (df.cap == cap) & (df.long_delta == ld)
                       & df.status.isin(["ok", "no spread fits"])]
                g = a[a.status == "ok"]
                L.append(dict(group=grp, cap=cap, long_delta=ld, weeks=len(a), fits_pct=round(100 * len(g) / len(a), 1),
                              width=g.width.median(), debit=round(g.debit.median(), 2), cost_pct=g.cost_pct.median(),
                              max_gain_pct=g.max_gain_pct.median(),
                              tp=round(100 * (g.why == "take profit").mean(), 1),
                              stop=round(100 * (g.why == "stop").mean(), 1),
                              time=round(100 * (g.why == "10 days left").mean(), 1), held=round(g.held.mean(), 1)))
    out["shape"] = pd.DataFrame(L)
    L = []
    for grp in ("main", "stocks"):
        for per in ("2024-25", "2026"):
            for proxy in ("both", "trend", "pooled"):
                for cap in CAPS:
                    for ld in LONGS:
                        g = ok[(ok.group == grp) & (ok.period == per) & (ok.cap == cap) & (ok.long_delta == ld)]
                        if proxy == "trend":
                            g = g[g.trend]
                        elif proxy == "pooled":
                            g = pd.concat([g, g[g.trend]])
                        s = stats(g)
                        L.append(dict(group=grp, period=per, proxy=proxy, cap=cap, long_delta=ld, **s,
                                      pf_real=stats(g, "pnl_real").get("pf"), pf_paper=stats(g, "pnl_paper").get("pf"),
                                      avg_paper=stats(g, "pnl_paper").get("avg")))
    out["results"] = pd.DataFrame(L)
    L = []
    for grp in ("main", "stocks"):
        for ld in LONGS:
            g = ok[(ok.group == grp) & (ok.cap == 500) & (ok.long_delta == ld)]
            right, wrong = g[g.z > 0].pnl_doubled, g[g.z <= 0].pnl_doubled
            b = {name: round(g[(g.z > lo) & (g.z <= hi)].pnl_doubled.mean(), 1)
                 for name, lo, hi in (("far_wrong", -99, -1), ("wrong", -1, 0), ("right", 0, 1), ("far_right", 1, 99))}
            need = -wrong.mean() / (right.mean() - wrong.mean())
            L.append(dict(group=grp, long_delta=ld, n=len(g), **b, avg_right=round(right.mean(), 1),
                          avg_wrong=round(wrong.mean(), 1), breakeven_right_pct=round(100 * need, 1)))
    out["payoff"] = pd.DataFrame(L)
    return out


def paired(df):
    """Same entries, every shape that fits: average P/L (doubled cost) minus the live shape's, with a 95% range from
    re-drawing whole weeks (trades in one week move together). Added after the design, as a noise check only."""
    rng, rows = np.random.default_rng(22), []
    for grp in ("main", "stocks"):
        for per in ("2024-25", "2026", "all"):
            g = df[(df.group == grp) & (df.cap == 500) & (df.status == "ok")]
            g = g if per == "all" else g[g.period == per]
            w = g.pivot_table(index=["entry", "ticker", "kind"], columns="long_delta", values="pnl_doubled").dropna()
            if not len(w):
                continue
            for ld in LONGS[1:]:
                diff = (w[ld] - w[0.60]).groupby("entry")
                tot, n = diff.sum().to_numpy(), diff.count().to_numpy()
                i = rng.integers(0, len(n), (4000, len(n)))
                boot = tot[i].sum(1) / n[i].sum(1)
                rows.append(dict(group=grp, period=per, long_delta=ld, n=len(w), live_avg=round(w[0.60].mean(), 1),
                                 avg=round(w[ld].mean(), 1), diff=round((w[ld] - w[0.60]).mean(), 1),
                                 lo=round(np.percentile(boot, 2.5), 1), hi=round(np.percentile(boot, 97.5), 1)))
    return pd.DataFrame(rows)


def verdict(res):
    """The decision rule from the docstring, on the main tickers at doubled cost."""
    m = res[(res.group == "main") & (res.proxy == "pooled")].set_index(["period", "cap", "long_delta"])
    build = m.loc[("2024-25", 500)].pf
    best = float(build.drop(0.60).idxmax())
    live = m.loc[("2026", 500, 0.60)]
    near = [(500, round(best + x, 2)) for x in (-0.05, 0.05) if round(best + x, 2) in LONGS and round(best + x, 2) != 0.60]
    near.append((400, best))
    beats = {}
    for cap, ld in [(500, best)] + near:
        a, b = m.loc[("2026", cap, ld)], m.loc[("2026", cap, 0.60)]
        beats[f"{ld:.2f}/${cap}"] = dict(pf=float(a.pf), live_pf=float(b.pf), avg=float(a.avg), live_avg=float(b.avg),
                                         beats=bool(a.pf > b.pf and a.avg > b.avg))
    return dict(best_on_build=best, build_pf={str(k): float(v) for k, v in build.items()},
                live_2026=dict(pf=float(live.pf), avg=float(live.avg)), checks_2026=beats,
                better_than_live_on_build=bool(build[best] > build[0.60]),
                recommend=bool(build[best] > build[0.60] and all(x["beats"] for x in beats.values())))


def score(curves, out):
    df = trades(curves)
    t = tables(df)
    t["paired"] = paired(df)
    v = verdict(t["results"])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    df.to_csv(out + "-trades.csv.gz", index=False)
    for name, tab in t.items():
        tab.to_csv(f"{out}-{name}.csv", index=False)
        print(f"\n== {name}\n{tab.to_string()}")
    with open(out + "-verdict.json", "w") as f:
        json.dump(v, f, indent=1)
    print(json.dumps(v, indent=1))
    return df, t, v


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2] if len(sys.argv) > 2 else CURVES)
    else:
        score(sys.argv[2], sys.argv[3])
