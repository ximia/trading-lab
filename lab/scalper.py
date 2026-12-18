"""BACKLOG #24: EMA/VWAP QQQ 1-minute option scalper (reel @nickafischer, C's request Dec 10 2026).

The reel: a bot watches QQQ 1-minute candles and buys a call when price and the 9/21/50 EMAs and VWAP line up
bullish (a put when they line up bearish); every trade has a stop, a trailing stop and a profit lock, plus a
daily loss limit. The reel gives no expiry, strike or exit numbers, so those are chosen here on OLDER data only,
and every version tried is counted and reported.

Fixed rules (not tuned)
  bars         QQQ 1-minute SIP bars, regular hours (Alpaca, raw prices)
  indicators   EMA 9/21/50 of 1-minute closes, carried across days; VWAP resets each day (bar vwap x volume)
  entry        a 1-minute bar closes with EMA9 > EMA21 > EMA50 and close > VWAP while the bar before was not
               lined up that way -> buy a call (bear: EMA9 < EMA21 < EMA50 and close < VWAP -> buy a put).
               Entry bar between 9:45 and 15:30 ET. One trade at a time, 1 contract.
  contract     strike nearest the QQQ price at the signal (at the money)
  fills        entry at the OPEN of the next 1-minute option bar (no option trade within 3 minutes -> skip).
               Stop: when a bar's LOW reaches the stop level, exit there (at the bar's open if it gapped through).
               The trailing stop follows the best bar CLOSE since entry (a lone high print does not move it).
  time exit    15:50 ET (10 minutes before an early close) at that bar's open
  daily limit  no new trades after 3 losing trades in a day
  costs        per side: half the bid/ask spread modeled as 1% of the option price (at least $0.01) plus
               $0.0003/share fees ("real"); "doubled" = 2% (at least $0.02) plus $0.0006. Bars are trade
               prints, so this comes on top of wherever the print sat between bid and ask.
Tuned on older data (2024-02-20 .. 2025-06-30): 2 x 3 x 2 x 2 = 24 versions
  expiry       0dte (expires that day) | weekly (first Friday 5+ days out; Thursday if that Friday has no bars)
  stop         -15% | -25% | -40% of the entry price
  lock         +20% | +50%: once a bar closes this far above entry, the stop moves up to at least break-even
               and the trailing stop starts
  trail        10% | 25% under the best close since entry
Pick: the best profit factor at doubled cost on older data (100+ trades). Check on unseen 2025-07-01 onward.
Pass (CLAUDE.md): profitable on unseen data at doubled cost with PF > 1.1, AND most nearby versions (one setting
changed) profitable on unseen too.

Share-level check (no options, same signals): QQQ move in the signal's direction after 5/15/30/60 minutes, and
a reel-style hold (exit when EMA9 crosses back through EMA21, or 15:50); cost 0.01% per side (doubled 0.02%).

Raw minute data stays in the GitHub Actions cache (.cache/scalper), not in this public repo; only results are
committed. Runs in .github/workflows/research-scalper.yml (manual / on push of this file):

    python -m lab.scalper run [--out results/2026-12-10-scalper]
"""
import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

NY = "America/New_York"
START = date(2024, 2, 20)          # Alpaca option bars start Feb 2024
SPLIT = date(2025, 7, 1)           # older (tune) < SPLIT <= unseen (check)
CACHE = ".cache/scalper"

ENTRY_FIRST = "09:45"
ENTRY_LAST = "15:30"
FLAT_AT = "15:50"
MAX_LOSSES_PER_DAY = 3
FILL_WITHIN_MIN = 3

COSTS = {  # per side: (fraction of price, minimum $, fees $ per share)
    "none": (0.0, 0.0, 0.0),
    "real": (0.01, 0.01, 0.0003),
    "doubled": (0.02, 0.02, 0.0006),
}
SHARE_COSTS = {"none": 0.0, "real": 0.0001, "doubled": 0.0002}   # per side, fraction of price

EXPIRIES = ["0dte", "weekly"]
STOPS = [0.15, 0.25, 0.40]
LOCKS = [0.20, 0.50]
TRAILS = [0.10, 0.25]
MIN_TRADES_TO_PICK = 100


def versions():
    return [dict(expiry=e, stop=s, lock=l, trail=t) for e in EXPIRIES for s in STOPS for l in LOCKS for t in TRAILS]


def vname(v):
    return f"{v['expiry']} stop{int(v['stop'] * 100)} lock{int(v['lock'] * 100)} trail{int(v['trail'] * 100)}"


# ---------------------------------------------------------------------- indicators and signals
def prepare(m):
    """m: QQQ 1-minute bars with ts (NY tz), open, high, low, close, volume, vwap. Adds day, minute, EMAs, VWAP."""
    m = m.sort_values("ts").reset_index(drop=True).copy()
    m["day"] = m.ts.dt.date
    m["hm"] = m.ts.dt.strftime("%H:%M")
    for n in (9, 21, 50):
        m[f"ema{n}"] = m.close.ewm(span=n, adjust=False).mean()
    pv = (m.vwap.fillna(m.close) * m.volume)
    m["svwap"] = pv.groupby(m.day).cumsum() / m.volume.groupby(m.day).cumsum().replace(0, np.nan)
    m["bull"] = (m.ema9 > m.ema21) & (m.ema21 > m.ema50) & (m.close > m.svwap)
    m["bear"] = (m.ema9 < m.ema21) & (m.ema21 < m.ema50) & (m.close < m.svwap)
    # session times: flat 15:50 or 10 minutes before an early close; last entry 15:30 or 20 minutes before flat
    last = m.groupby("day").ts.max()
    flat = {d: min(pd.Timestamp(f"{d} {FLAT_AT}", tz=NY), t + pd.Timedelta(minutes=1) - pd.Timedelta(minutes=10))
            for d, t in last.items()}
    m["flat_at"] = m.day.map(flat)
    return m


def signals(m):
    """New line-ups. ts = signal bar start; the trade enters on the bar starting at ts + 1 minute."""
    prev_day = m.day.shift(1)
    out = []
    for kind, d in (("bull", 1), ("bear", -1)):
        new = m[kind] & ~m[kind].shift(1, fill_value=False) & (prev_day == m.day)
        out.append(pd.DataFrame({"ts": m.ts[new], "day": m.day[new], "dir": d, "price": m.close[new],
                                 "flat_at": m.flat_at[new]}))
    s = pd.concat(out).sort_values("ts").reset_index(drop=True)
    entry = s.ts + pd.Timedelta(minutes=1)
    first = pd.to_datetime(s.day.astype(str) + " " + ENTRY_FIRST).dt.tz_localize(NY)
    last = pd.to_datetime(s.day.astype(str) + " " + ENTRY_LAST).dt.tz_localize(NY)
    last = pd.concat([last, s.flat_at - pd.Timedelta(minutes=20)], axis=1).min(axis=1)
    keep = (entry >= first) & (entry <= last) & (s.day >= START)
    return s[keep].reset_index(drop=True)


# ---------------------------------------------------------------------- contracts
def occ(exp, kind, strike):
    return f"QQQ{exp:%y%m%d}{'C' if kind > 0 else 'P'}{int(round(strike * 1000)):08d}"


def weekly_exp(day):
    d = day + timedelta(days=5)
    while d.weekday() != 4:
        d += timedelta(days=1)
    return d


def contract(sig_day, direction, price, expiry, thursday=False):
    exp = sig_day if expiry == "0dte" else weekly_exp(sig_day)
    if thursday:
        exp -= timedelta(days=1)
    return occ(exp, direction, round(price))


# ---------------------------------------------------------------------- simulation
def cost_side(price, level):
    frac, lo, fee = COSTS[level]
    return max(frac * price, lo) + fee if frac or lo else 0.0


def run_trade(bars, entry_after, flat_at, stop, lock, trail, level):
    """bars: one contract's 1-minute bars that day (ts sorted), numpy-ready dict of arrays.
    Returns dict or None when no fill. Long option only."""
    ts, o, lo, c = bars["ts"], bars["open"], bars["low"], bars["close"]
    i = np.searchsorted(ts, entry_after)
    if i >= len(ts) or ts[i] > entry_after + np.timedelta64(FILL_WITHIN_MIN - 1, "m") or ts[i] >= flat_at:
        return None
    entry = o[i]
    if not entry or entry <= 0:
        return None
    stop_lvl = entry * (1 - stop)
    peak = entry
    locked = False
    exit_px, exit_ts, why = None, None, None
    for j in range(i, len(ts)):
        if ts[j] >= flat_at:
            exit_px, exit_ts, why = o[j], ts[j], "time"
            break
        lvl = stop_lvl
        if locked:
            lvl = max(stop_lvl, entry, peak * (1 - trail))
        if o[j] <= lvl and j > i:
            exit_px, exit_ts, why = o[j], ts[j], "trail" if locked else "stop"
            break
        if lo[j] <= lvl:
            exit_px, exit_ts, why = lvl, ts[j], "trail" if locked else "stop"
            break
        peak = max(peak, c[j])
        if not locked and peak >= entry * (1 + lock):
            locked = True
    if exit_px is None:
        exit_px, exit_ts, why = c[-1], ts[-1], "last bar"
    cost = cost_side(entry, level) + cost_side(exit_px, level)
    return {"entry": float(entry), "exit": float(exit_px), "exit_ts": exit_ts, "why": why,
            "pnl": round((exit_px - entry - cost) * 100, 2), "cost": round(cost * 100, 2)}


def simulate(sigs, book, v, level):
    """sigs: signals frame with a 'sym' column for this expiry. book: {(day, sym): bars dict}. One trade at a time."""
    trades = []
    free_from = None
    losses = {}
    for r in sigs.itertuples(index=False):
        if r.sym is None:
            continue
        entry_after = np.datetime64(r.ts.tz_convert("UTC").tz_localize(None) + pd.Timedelta(minutes=1), "ns")
        if free_from is not None and entry_after <= free_from:
            continue
        if losses.get(r.day, 0) >= MAX_LOSSES_PER_DAY:
            continue
        bars = book.get((r.day, r.sym))
        if bars is None:
            continue
        flat = np.datetime64(r.flat_at.tz_convert("UTC").tz_localize(None), "ns")
        t = run_trade(bars, entry_after, flat, v["stop"], v["lock"], v["trail"], level)
        if t is None:
            continue
        free_from = t["exit_ts"]
        if t["pnl"] < 0:
            losses[r.day] = losses.get(r.day, 0) + 1
        t.update(day=r.day, ts=r.ts, dir=r.dir, sym=r.sym)
        trades.append(t)
    return pd.DataFrame(trades)


def stats(pnl):
    pnl = pd.Series(pnl, dtype=float)
    if pnl.empty:
        return dict(n=0, wins=0, win_rate=np.nan, pf=np.nan, avg=np.nan, total=0.0, max_dd=0.0)
    gain, loss = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    eq = pnl.cumsum()
    return dict(n=len(pnl), wins=int((pnl > 0).sum()), win_rate=round((pnl > 0).mean(), 3),
                pf=round(gain / loss, 3) if loss > 0 else np.inf, avg=round(pnl.mean(), 2),
                total=round(pnl.sum(), 2), max_dd=round((eq - eq.cummax()).min(), 2))


# ---------------------------------------------------------------------- share-level check
def share_checks(m, sigs):
    """Forward QQQ returns after each signal (entry at the next bar's open) and a reel-style hold."""
    m = m.reset_index(drop=True)
    pos = {t: i for i, t in enumerate(m.ts)}
    day = m.day.values
    last_of_day = m.groupby("day").cumcount(ascending=False).values + np.arange(len(m))   # index of the day's last bar
    o, c, e9, e21 = m.open.values, m.close.values, m.ema9.values, m.ema21.values
    flat_ok = (m.ts < m.flat_at).values
    rows = []
    for r in sigs.itertuples(index=False):
        i = pos.get(r.ts)
        if i is None or i + 1 > last_of_day[i]:
            continue
        for h in (5, 15, 30, 60):
            j = min(i + h, last_of_day[i])
            rows.append({"test": f"+{h} min", "day": r.day, "ret": r.dir * (c[j] / o[i + 1] - 1)})
    # reel-style hold: exit at the next bar's open once EMA9 crosses back through EMA21, or at the flat time
    free = -1
    for r in sigs.itertuples(index=False):
        i = pos.get(r.ts)
        if i is None or i + 1 <= free or i + 1 > last_of_day[i]:
            continue
        k = i + 1
        j = k
        while j + 1 <= last_of_day[i] and flat_ok[j + 1]:
            if (e9[j] < e21[j]) if r.dir > 0 else (e9[j] > e21[j]):
                break
            j += 1
        exit_px = o[j + 1] if j + 1 <= last_of_day[i] else c[j]
        free = j + 1
        rows.append({"test": "hold to EMA9/21 cross", "day": r.day, "ret": r.dir * (exit_px / o[k] - 1)})
    df = pd.DataFrame(rows)
    out = []
    for (test, older), g in df.groupby(["test", df.day < SPLIT]):
        for level, c in SHARE_COSTS.items():
            net = g.ret - 2 * c
            st = stats(net * 10000)              # in basis points per trade
            out.append({"test": test, "period": "older" if older else "unseen", "cost": level,
                        "n": st["n"], "win_rate": st["win_rate"], "pf": st["pf"],
                        "avg_bp": round(net.mean() * 10000, 2)})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------- data (GitHub Actions, read-only)
class Fetcher:
    """Read-only Alpaca market data with a polite pace (free plan: 200 requests a minute)."""

    def __init__(self):
        from lab.broker import Alpaca
        self.api = Alpaca()
        self.calls = 0

    def get(self, path, params):
        time.sleep(0.32)
        self.calls += 1
        return self.api._data(path, params=params)

    def stock_minutes(self, symbol, start, end):
        return self.stock_bars(symbol, start, end, "1Min")

    def stock_bars(self, symbol, start, end, timeframe):
        params = {"symbols": symbol, "timeframe": timeframe, "start": start, "end": end, "feed": "sip",
                  "adjustment": "raw", "limit": 10000}
        rows = []
        while True:
            r = self.get("/v2/stocks/bars", params)
            rows += (r.get("bars") or {}).get(symbol, [])
            tok = r.get("next_page_token")
            if not tok:
                return rows
            params["page_token"] = tok

    def option_minutes(self, symbols, start, end):
        rows = []
        for k in range(0, len(symbols), 100):
            params = {"symbols": ",".join(symbols[k:k + 100]), "timeframe": "1Min", "start": start, "end": end,
                      "limit": 10000}
            while True:
                r = self.get("/v1beta1/options/bars", params)
                for sym, bars in (r.get("bars") or {}).items():
                    for b in bars:
                        b["sym"] = sym
                        rows.append(b)
                tok = r.get("next_page_token")
                if not tok:
                    break
                params["page_token"] = tok
        return rows


def _frame(rows):
    df = pd.DataFrame(rows).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume",
                                            "vw": "vwap"})
    df["ts"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    return df.drop(columns=[c for c in ("t", "n") if c in df.columns])


def load_minutes(fetch, end_day):
    """QQQ regular-hours 1-minute bars, cached by month."""
    os.makedirs(CACHE, exist_ok=True)
    parts = []
    month = date(START.year, START.month, 1) - timedelta(days=1)
    month = date(month.year, month.month, 1)                 # one month early: EMA warm-up
    while month <= end_day:
        nxt = date(month.year + month.month // 12, month.month % 12 + 1, 1)
        path = f"{CACHE}/qqq_{month:%Y-%m}.csv.gz"
        complete = nxt <= end_day
        if os.path.exists(path) and complete:
            df = pd.read_csv(path)
            df["ts"] = pd.to_datetime(df.ts, utc=True).dt.tz_convert(NY)
        else:
            stop = min(nxt, end_day + timedelta(days=1))
            rows = fetch.stock_minutes("QQQ", f"{month}T00:00:00Z", f"{stop}T00:00:00Z")
            df = _frame(rows)
            hm = df.ts.dt.strftime("%H:%M")
            df = df[(hm >= "09:30") & (hm < "16:00")]
            df[["ts", "open", "high", "low", "close", "volume", "vwap"]].to_csv(path, index=False)
            print(f"  fetched QQQ {month:%Y-%m}: {len(df)} bars", flush=True)
        parts.append(df[["ts", "open", "high", "low", "close", "volume", "vwap"]])
        month = nxt
    return pd.concat(parts).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def load_options(fetch, wanted):
    """wanted: {day: set(symbols)}. Day files cached under .cache/scalper/opt/. Returns {(day, sym): bars dict}."""
    os.makedirs(f"{CACHE}/opt", exist_ok=True)
    book = {}
    for n, (day, syms) in enumerate(sorted(wanted.items())):
        path, seen_path = f"{CACHE}/opt/{day}.csv.gz", f"{CACHE}/opt/{day}.json"
        have = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()
        seen = set(json.load(open(seen_path))) if os.path.exists(seen_path) else set()
        todo = sorted(set(syms) - seen)
        if todo:
            start = pd.Timestamp(f"{day} 09:30", tz=NY).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
            end = pd.Timestamp(f"{day} 16:15", tz=NY).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
            rows = fetch.option_minutes(todo, start, end)
            if rows:
                new = pd.DataFrame(rows)[["sym", "t", "o", "h", "l", "c", "v"]]
                have = pd.concat([have, new]) if len(have) else new
                have.to_csv(path, index=False)
            json.dump(sorted(seen | set(todo)), open(seen_path, "w"))
        if len(have):
            have = have[have.sym.isin(syms)]
            t = pd.to_datetime(have.t, utc=True).dt.tz_localize(None).values.astype("datetime64[ns]")
            have = have.assign(_t=t).sort_values("_t")
            for sym, g in have.groupby("sym"):
                book[(day, sym)] = {"ts": g._t.values, "open": g.o.values.astype(float),
                                    "low": g.l.values.astype(float), "close": g.c.values.astype(float)}
        if n % 50 == 0:
            print(f"  options {day}: {len(syms)} contracts ({fetch.calls if fetch else 0} requests so far)", flush=True)
    return book


# ---------------------------------------------------------------------- the study
def study(m, book_for, out):
    m = prepare(m)
    sigs = signals(m)
    days = m[m.day >= START].day.nunique()
    print(f"QQQ bars {len(m)}, days {days}, signals {len(sigs)} ({len(sigs) / max(days, 1):.1f} a day): "
          f"bull {int((sigs.dir > 0).sum())}, bear {int((sigs.dir < 0).sum())}", flush=True)

    shares = share_checks(m, sigs)
    shares.to_csv(f"{out}-shares.csv", index=False)

    rows, picked_trades = [], {}
    for expiry in EXPIRIES:
        s = sigs.copy()
        s["sym"] = [contract(d, k, p, expiry) for d, k, p in zip(s.day, s.dir, s.price)]
        book = book_for(s, expiry)
        if expiry == "weekly":            # Friday holiday: try Thursday
            miss = [(d, k, p) for d, k, p, sym in zip(s.day, s.dir, s.price, s.sym) if (d, sym) not in book]
            alt = {(d, contract(d, k, p, expiry)): contract(d, k, p, expiry, thursday=True) for d, k, p in miss}
            s2 = s.copy()
            s2["sym"] = [alt.get((d, sym), sym) for d, sym in zip(s.day, s.sym)]
            book.update(book_for(s2[s2.sym != s.sym], expiry))
            s = s2
        priced = sum((d, sym) in book for d, sym in zip(s.day, s.sym))
        print(f"{expiry}: {priced} of {len(s)} signals have option bars", flush=True)
        for v in versions():
            if v["expiry"] != expiry:
                continue
            for level in COSTS:
                t = simulate(s, book, v, level)
                if t.empty:
                    continue
                picked_trades[(vname(v), level)] = t
                for period, g in (("older", t[t.day < SPLIT]), ("unseen", t[t.day >= SPLIT]), ("all", t)):
                    rows.append({"version": vname(v), **v, "cost": level, "period": period, **stats(g.pnl),
                                 "trades_per_day": round(len(g) / max(g.day.nunique(), 1), 2)})
    res = pd.DataFrame(rows)
    res.to_csv(f"{out}-versions.csv", index=False)

    # pick on older data only
    older = res[(res.period == "older") & (res.cost == "doubled") & (res.n >= MIN_TRADES_TO_PICK)]
    lines = [f"versions tried: {len(versions())} option versions x 3 cost levels; share checks: 5 tests",
             f"signals: {len(sigs)} over {days} days"]
    if older.empty:
        lines.append("no version has 100+ older trades: nothing to pick")
    else:
        best = older.sort_values("pf", ascending=False).iloc[0]
        name = best.version
        uns = res[(res.version == name) & (res.period == "unseen")].set_index("cost")
        lines.append(f"picked on older (doubled cost): {name}: PF {best.pf}, n {best.n}, avg ${best.avg}")
        for level in COSTS:
            if level in uns.index:
                u = uns.loc[level]
                lines.append(f"  unseen {level}: n {u.n}, win {u.win_rate}, PF {u.pf}, avg ${u.avg}, "
                             f"total ${u.total}, max DD ${u.max_dd}")
        v = next(x for x in versions() if vname(x) == name)
        nb = []
        for key, grid in (("stop", STOPS), ("lock", LOCKS), ("trail", TRAILS), ("expiry", EXPIRIES)):
            for val in grid:
                if val != v[key]:
                    nb.append(vname({**v, key: val}))
        un = res[(res.version.isin(nb)) & (res.period == "unseen") & (res.cost == "doubled")]
        prof = int((un.total > 0).sum())
        lines.append(f"  nearby versions profitable on unseen (doubled): {prof} of {len(un)}")
        u = uns.loc["doubled"] if "doubled" in uns.index else None
        ok = u is not None and u.total > 0 and u.pf > 1.1 and prof > len(un) / 2
        lines.append(f"VERDICT: {'PASS' if ok else 'FAIL'}")
        t = picked_trades.get((name, "doubled"))
        if t is not None:
            t.to_csv(f"{out}-picked-trades.csv", index=False)
            t["half"] = [f"{d.year}-H{1 if d.month <= 6 else 2}" for d in t.day]
            by = t.groupby("half").pnl.apply(lambda p: pd.Series(stats(p))).unstack()
            lines.append("picked version by half-year (doubled cost):")
            lines += ["  " + l for l in by[["n", "win_rate", "pf", "avg", "total"]].to_string().splitlines()]
            lines.append("exit reasons: " + ", ".join(f"{k} {v}" for k, v in t.why.value_counts().items()))
    best_un = res[(res.period == "unseen") & (res.cost == "doubled")].sort_values("pf", ascending=False)
    lines.append(f"unseen doubled: {int((best_un.total > 0).sum())} of {len(best_un)} versions profitable; "
                 f"best PF {best_un.pf.max()} (seen after the fact, not a pick)")
    txt = "\n".join(lines)
    print(txt)
    open(f"{out}-summary.txt", "w").write(txt + "\n\nshare checks:\n" + shares.to_string(index=False) + "\n")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--out", default="results/2026-12-10-scalper")
    ap.add_argument("--end", default=None, help="last day (default: yesterday or today after the close)")
    a = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    end_day = date.fromisoformat(a.end) if a.end else (now - timedelta(hours=22)).date()
    fetch = Fetcher()
    m = load_minutes(fetch, end_day)
    print(f"QQQ minutes: {len(m)} bars, {m.ts.min()} .. {m.ts.max()} ({fetch.calls} requests)", flush=True)

    def book_for(s, expiry):
        wanted = {}
        for d, sym in zip(s.day, s.sym):
            wanted.setdefault(d, set()).add(sym)
        return load_options(fetch, wanted)

    study(m, book_for, a.out)
    print(f"done: {fetch.calls} data requests")


if __name__ == "__main__":
    sys.exit(main())
