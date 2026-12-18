"""BACKLOG #9: opening range breakout with VWAP and volume filters (evening research, Dec 17 2026).

Idea: mark the high and low of the first 5, 15 or 30 minutes. Buy when a 5-minute bar closes above that range
(short when it closes below), stop at the other side of the range, be flat by the close. Filters: only trade
the side VWAP favors, only on a volume burst. Flat every night, so it is the kind of rule C's prop account allows
(flat by 4:45 PM ET, BACKLOG #12). The plain first-hour version was rejected Dec 5 (SPY unseen PF 1.06 doubled).

Fixed rules (written before any result was seen, not tuned)
  tickers      SPY (pick and main test); QQQ = second-ticker check with the picked version
  bars         5-minute SIP bars, raw prices, regular hours (a bar is named by its start time, 09:30 = first)
  range        high/low of the first N minutes: N = 5 | 15 | 30 (1, 3 or 6 bars)
  signal       the first 5-minute bar after the range, starting before 12:00 ET, whose CLOSE is above the range
               high (long) or below the range low (short) AND passes the filter. One trade a day at most
  entry        the OPEN of the next 5-minute bar (no look-ahead). Skip if that open is already past the stop
  filters      none
               vwap: session VWAP (from 09:30, volume-weighted bar VWAPs) at the signal bar is above the range
                     midpoint for a long, below it for a short (buyers/sellers have been in control)
               vol:  signal bar volume >= 1.5 x the average volume of the same 5-minute slot over the previous
                     20 trading days (relative volume)
               both: vwap and vol
  exits        eod: stop at the other side of the range, else out at the close of the day's last bar
               2r:  same stop, target = entry + 2 x (entry - stop); else out at the last bar's close
               Stop and target inside one bar: the stop counts first. A bar that opens past a level fills at its
               open (gap), otherwise at the level
  costs        per side, share of the price: none | real 0.01% | doubled 0.02% (as lab/scalper.py). Futures check:
               1 MES / 1 MNQ at DOUBLED micro costs ($7.00 / $6.00 a round trip, lab/futures.py MARKETS),
               notional from the ES/SPY and NQ/QQQ daily price ratio (data/futures/)
  size         returns in % of the price per trade; dollars shown on $20,000 (D's breakout cap)
Versions: 3 ranges x 4 filters x 2 exits = 24 (SPY), the picked one also on QQQ.
Tune on older data 2016-01-04 .. 2021-12-31; check on unseen 2022-01-03 onward.
Pick: best profit factor at doubled cost on older SPY data (200+ trades).
Pass (CLAUDE.md): SPY unseen at doubled cost profitable with PF > 1.1, AND most nearby versions (one setting
changed) profitable on SPY unseen at doubled cost. QQQ, the futures-cost check, long/short split and each year
are reported as extra checks.

Raw bars stay in the GitHub Actions cache (.cache/orb), not in this public repo; only results are committed.
Runs in .github/workflows/research-orb.yml (manual / on push of this file):

    python -m lab.orb_vwap run [--out results/2026-12-17-orb-vwap]
"""
import argparse
import os
import sys
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

NY = "America/New_York"
START = date(2016, 1, 1)
SPLIT = date(2022, 1, 1)            # older (tune) < SPLIT <= unseen (check)
CACHE = ".cache/orb"
TICKERS = ["SPY", "QQQ"]
MAIN = "SPY"

RANGES = [5, 15, 30]
FILTERS = ["none", "vwap", "vol", "both"]
EXITS = ["eod", "2r"]
LAST_SIGNAL = "12:00"
RVOL, RVOL_DAYS = 1.5, 20
COSTS = {"none": 0.0, "real": 0.0001, "doubled": 0.0002}     # per side, fraction of price
FUT = {"SPY": ("es", "MES", 5.0, 7.00), "QQQ": ("nq", "MNQ", 2.0, 6.00)}   # doubled round trip, 1 micro
NOTIONAL = 20000
MIN_TRADES_TO_PICK = 200


def versions():
    return [dict(rng=r, filt=f, exit=e) for r in RANGES for f in FILTERS for e in EXITS]


def vname(v):
    return f"or{v['rng']} {v['filt']} {v['exit']}"


def nearby(v):
    out = []
    i = RANGES.index(v["rng"])
    out += [dict(v, rng=RANGES[j]) for j in (i - 1, i + 1) if 0 <= j < len(RANGES)]
    out += [dict(v, filt=f) for f in FILTERS if f != v["filt"]]
    out += [dict(v, exit=e) for e in EXITS if e != v["exit"]]
    return out


# ---------------------------------------------------------------------- prepare
def prepare(m):
    """m: 5-minute bars (ts NY tz, open, high, low, close, volume, optional vwap). Adds day, hm, k (bar number
    from 09:30), session VWAP and relative volume. Keeps days that start at 09:30."""
    m = m.copy().sort_values("ts").reset_index(drop=True)
    m["day"] = m.ts.dt.date
    m["hm"] = m.ts.dt.strftime("%H:%M")
    m = m[(m.hm >= "09:30") & (m.hm < "16:00")].reset_index(drop=True)
    first = m.groupby("day").hm.transform("min")
    m = m[first == "09:30"].reset_index(drop=True)
    mins = (m.ts.dt.hour * 60 + m.ts.dt.minute) - (9 * 60 + 30)
    m["k"] = (mins // 5).astype(int)
    bar_vw = m["vwap"] if "vwap" in m and m["vwap"].notna().all() else (m.high + m.low + m.close) / 3
    pv = (bar_vw * m.volume).groupby(m.day).cumsum()
    vv = m.volume.groupby(m.day).cumsum()
    m["svwap"] = np.where(vv > 0, pv / vv.replace(0, np.nan), m.close)
    piv = m.pivot_table(index="day", columns="hm", values="volume", aggfunc="sum")
    avg = piv.rolling(RVOL_DAYS, min_periods=10).mean().shift(1)
    lk = avg.stack().rename("avgvol").reset_index()
    m = m.merge(lk, on=["day", "hm"], how="left")
    m["rvol"] = m.volume / m.avgvol
    return m


def fut_ratio(ticker, path="data"):
    """Daily futures/ETF price ratio (ES/SPY, NQ/QQQ) for the futures-cost check."""
    from lab.data import load_csv
    f = load_csv(f"{path}/futures/{FUT[ticker][0]}_daily.csv")[["day", "close"]].rename(columns={"close": "f"})
    e = load_csv(f"{path}/{ticker.lower()}_daily.csv")[["day", "close"]].rename(columns={"close": "e"})
    r = f.merge(e, on="day").dropna()
    return pd.Series((r.f / r.e).values, index=pd.to_datetime(r.day)).sort_index()


# ---------------------------------------------------------------------- one day
def day_trade(g, v):
    """g: one day's prepared bars (sorted). Returns a trade dict or None."""
    nb = v["rng"] // 5
    o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values
    k, hm, vw, rv = g.k.values, g.hm.values, g.svwap.values, g.rvol.values
    rng_idx = np.where(k < nb)[0]
    if len(rng_idx) < nb or len(g) < nb + 2:
        return None
    orh, orl = h[rng_idx].max(), l[rng_idx].min()
    mid = (orh + orl) / 2
    for i in range(len(g) - 1):
        if k[i] < nb:
            continue
        if hm[i] >= LAST_SIGNAL:
            return None
        side = 1 if c[i] > orh else -1 if c[i] < orl else 0
        if side == 0:
            continue
        f = v["filt"]
        ok_vwap = (vw[i] > mid) if side == 1 else (vw[i] < mid)
        ok_vol = bool(np.isfinite(rv[i]) and rv[i] >= RVOL)
        if (f == "vwap" and not ok_vwap) or (f == "vol" and not ok_vol) or (f == "both" and not (ok_vwap and ok_vol)):
            continue
        j = i + 1
        entry = o[j]
        stop = orl if side == 1 else orh
        if (entry - stop) * side <= 0:
            return None                      # opened past the stop: no valid trade
        target = entry + side * 2 * abs(entry - stop) if v["exit"] == "2r" else None
        ex, why = c[-1], "close"
        for t in range(j, len(g)):
            if side == 1:
                if l[t] <= stop:
                    ex, why = (o[t] if (t > j and o[t] < stop) else stop), "stop"
                    break
                if target is not None and h[t] >= target:
                    ex, why = (o[t] if (t > j and o[t] > target) else target), "target"
                    break
            else:
                if h[t] >= stop:
                    ex, why = (o[t] if (t > j and o[t] > stop) else stop), "stop"
                    break
                if target is not None and l[t] <= target:
                    ex, why = (o[t] if (t > j and o[t] < target) else target), "target"
                    break
        return {"day": g.day.iloc[0], "side": side, "signal": hm[i], "entry": float(entry), "exit": float(ex),
                "stop": float(stop), "why": why, "gross": side * (ex / entry - 1)}
    return None


_GROUPS = {}


def trades_for(m, v):
    key = (id(m), len(m), m.ts.iloc[0], m.ts.iloc[-1]) if len(m) else None
    if key not in _GROUPS:                     # split into days once per frame (24 versions reuse it)
        _GROUPS.clear()
        _GROUPS[key] = [g for _, g in m.groupby("day", sort=True)]
    rows = [t for g in _GROUPS[key] if (t := day_trade(g, v))]
    return pd.DataFrame(rows, columns=["day", "side", "signal", "entry", "exit", "stop", "why", "gross"])


def net(t, level, ticker=None, ratio=None):
    if level == "fut2x":
        r = ratio.reindex(pd.to_datetime(t.day), method="ffill").values
        _, _, mult, rt = FUT[ticker]
        return t.gross.values - rt / (mult * r * t.entry.values)
    return t.gross.values - 2 * COSTS[level]


def stats(r):
    r = np.asarray(r, dtype=float)
    if len(r) == 0:
        return {"n": 0, "win": np.nan, "pf": np.nan, "avg_bp": np.nan, "total_pct": 0.0, "worst_dd_pct": 0.0,
                "per_trade_usd": np.nan}
    g, b = r[r > 0].sum(), -r[r < 0].sum()
    eq = np.cumsum(r)
    dd = (eq - np.maximum.accumulate(np.maximum(eq, 0))).min()
    return {"n": len(r), "win": round(100 * (r > 0).mean(), 1), "pf": round(g / b, 3) if b > 0 else np.inf,
            "avg_bp": round(1e4 * r.mean(), 2), "total_pct": round(100 * r.sum(), 2),
            "worst_dd_pct": round(100 * dd, 2), "per_trade_usd": round(NOTIONAL * r.mean(), 2)}


def period(days):
    return np.where(pd.Series(days).values < SPLIT, "older", "unseen")


# ---------------------------------------------------------------------- study
def study(mins, out, ratios=None):
    """mins: {ticker: prepared bars}. Writes <out>-versions.csv, -picked-trades.csv, -summary.txt."""
    rows, book = [], {}
    for v in versions():
        t = trades_for(mins[MAIN], v)
        book[vname(v)] = t
        for lvl in COSTS:
            r = net(t, lvl)
            for p in ("older", "unseen"):
                sel = period(t.day) == p
                rows.append({"ticker": MAIN, "version": vname(v), **v, "cost": lvl, "period": p, **stats(r[sel])})
    res = pd.DataFrame(rows)
    old = res[(res.period == "older") & (res.cost == "doubled") & (res.n >= MIN_TRADES_TO_PICK)]
    best = old.sort_values("pf", ascending=False).iloc[0]
    pick = dict(rng=int(best.rng), filt=best.filt, exit=best.exit)
    name = vname(pick)
    L = [f"BACKLOG #9 opening range breakout + VWAP/volume filters. Versions tried: {len(versions())} on {MAIN} "
         f"(x 3 cost levels), the pick also on QQQ. Older {mins[MAIN].day.min()} .. {SPLIT - timedelta(days=1)}, "
         f"unseen {SPLIT} .. {mins[MAIN].day.max()}.",
         f"Picked on older {MAIN} (best PF at doubled cost, {MIN_TRADES_TO_PICK}+ trades): {name}"]
    show = ["n", "win", "pf", "avg_bp", "total_pct", "worst_dd_pct", "per_trade_usd"]
    sub = res[res.version == name].set_index(["period", "cost"])[show]
    L += ["", f"{MAIN} {name}:"] + ["  " + x for x in sub.to_string().splitlines()]
    un = res[(res.version == name) & (res.period == "unseen") & (res.cost == "doubled")].iloc[0]
    nb = [vname(x) for x in nearby(pick)]
    nbr = res[(res.version.isin(nb)) & (res.period == "unseen") & (res.cost == "doubled")]
    n_prof = int((nbr.total_pct > 0).sum())
    passed = bool(un.total_pct > 0 and un.pf > 1.1 and n_prof > len(nb) / 2)
    L += ["", f"Nearby versions (one setting changed), {MAIN} unseen doubled cost: {n_prof} of {len(nb)} profitable"]
    L += ["  " + x for x in nbr[["version", "n", "pf", "avg_bp", "total_pct"]].to_string(index=False).splitlines()]
    L += ["", f"VERDICT: {'PASS (candidate)' if passed else 'FAIL'} (unseen PF {un.pf} at doubled cost, "
              f"{n_prof}/{len(nb)} nearby profitable)"]
    # extra checks
    t = book[name]
    per = period(t.day)
    L += ["", f"{MAIN} {name} long vs short (doubled cost):"]
    for p in ("older", "unseen"):
        for s, lab in ((1, "long"), (-1, "short")):
            sel = (per == p) & (t.side.values == s)
            L.append(f"  {p} {lab}: {stats(net(t, 'doubled')[sel])}")
    L += ["", f"{MAIN} {name} by year (doubled cost):"]
    yrs = pd.Series([d.year for d in t.day])
    for y in sorted(yrs.unique()):
        L.append(f"  {y}: {stats(net(t, 'doubled')[(yrs == y).values])}")
    L += ["", f"{MAIN} {name} exits: " + ", ".join(f"{k} {v}" for k, v in t.why.value_counts().items())]
    if "QQQ" in mins:
        tq = trades_for(mins["QQQ"], pick)
        L += ["", f"QQQ {name} (same version):"]
        for p in ("older", "unseen"):
            sel = period(tq.day) == p
            for lvl in ("real", "doubled"):
                L.append(f"  {p} {lvl}: {stats(net(tq, lvl)[sel])}")
        if ratios:
            L += ["", "Futures cost check (1 micro, doubled round-trip cost, unseen):"]
            for tk, tt in ((MAIN, t), ("QQQ", tq)):
                if tk in ratios:
                    sel = period(tt.day) == "unseen"
                    L.append(f"  {FUT[tk][1]}: {stats(net(tt, 'fut2x', tk, ratios[tk])[sel])}")
    ud = res[(res.period == "unseen") & (res.cost == "doubled")]
    od = res[(res.period == "older") & (res.cost == "doubled")]
    L += ["", f"All {len(versions())} versions, doubled cost: older {int((od.total_pct > 0).sum())} profitable, "
              f"unseen {int((ud.total_pct > 0).sum())} profitable; best unseen PF {ud.pf.max()} "
              f"(seen after the fact, not a pick)"]
    gross_un = res[(res.period == "unseen") & (res.cost == "none")]
    L.append(f"Before costs, unseen: {int((gross_un.total_pct > 0).sum())} of {len(gross_un)} profitable, "
             f"median avg trade {gross_un.avg_bp.median()} bp (real cost = 2 bp a round trip, doubled 4 bp)")
    txt = "\n".join(L)
    print(txt)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    res.to_csv(f"{out}-versions.csv", index=False)
    t.assign(period=per).to_csv(f"{out}-picked-trades.csv", index=False)
    open(f"{out}-summary.txt", "w").write(txt + "\n")
    return res, pick, passed


# ---------------------------------------------------------------------- data (GitHub Actions, read-only)
def load_bars(fetch, ticker, end_day):
    """Regular-hours 5-minute SIP bars, cached by month in .cache/orb."""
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
            rows = fetch.stock_bars(ticker, f"{month}T00:00:00Z", f"{stop}T00:00:00Z", "5Min")
            df = _frame(rows) if rows else pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume",
                                                                 "vwap"])
            if len(df):
                hm = df.ts.dt.strftime("%H:%M")
                df = df[(hm >= "09:30") & (hm < "16:00")]
            if "vwap" not in df:
                df["vwap"] = np.nan
            df[["ts", "open", "high", "low", "close", "volume", "vwap"]].to_csv(path, index=False)
            print(f"  fetched {ticker} {month:%Y-%m}: {len(df)} bars", flush=True)
        parts.append(df[["ts", "open", "high", "low", "close", "volume", "vwap"]])
        month = nxt
    return pd.concat(parts).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--out", default="results/2026-12-17-orb-vwap")
    ap.add_argument("--end", default=None, help="last day (default: yesterday, or today after the close)")
    a = ap.parse_args(argv)
    from lab.scalper import Fetcher
    now = datetime.now(timezone.utc)
    end_day = date.fromisoformat(a.end) if a.end else (now - timedelta(hours=22)).date()
    fetch = Fetcher()
    mins = {}
    for tk in TICKERS:
        raw = load_bars(fetch, tk, end_day)
        mins[tk] = prepare(raw)
        print(f"{tk}: {len(raw)} bars, {mins[tk].day.nunique()} days ({fetch.calls} requests)", flush=True)
    ratios = {}
    for tk in TICKERS:
        try:
            ratios[tk] = fut_ratio(tk)
        except (OSError, KeyError) as e:
            print(f"no futures ratio for {tk}: {e}")
    study(mins, a.out, ratios)
    print(f"done: {fetch.calls} data requests")


if __name__ == "__main__":
    sys.exit(main())
