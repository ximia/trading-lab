"""BACKLOG #25: thin-strike guard for the RSI-2 put credit spreads, tested on real option bars.

Live problem (weekly review Dec 12): the ~0.30-delta short put, or its partner $5 lower, sometimes has no market
(C2 XLV Dec 10, D DIA Dec 7 and Dec 11, holiday expirations). Proposed guard: when the model pair can't be traded,
use the nearest strike within $d that can (and its partner $5 lower), same expiration.

Backtest stand-in for "can be traded": both legs have a daily bar (at least one trade) on the entry day.
Nothing else changes: same signals, expirations, exits (rule exit or 2 trading days before expiry), $5 width,
$450 cap, entry/exit at the daily close, costs per leg round trip (real $0.03, doubled $0.06, paper $0.12).

Groups (signals Feb 20 2024 - Nov 2026):
  index   B loose SPY/QQQ, C classic SPY/QQQ/IWM, D wild SPY/QQQ/IWM/DIA (vol ratio clip 0.7-2.5, as lab/optreal.py)
  c2      C2 classic DIA/XLK/XLV/XLI                                  (clip 0.5-5, splits as lab/c2_symbols.py)
  c2new   classic on XLY/XLP/XLU/XLB/XLC (weekly review Dec 12)       (same)
Baseline = the $1-grid strike nearest the model 0.30-delta strike (what the live picker aims at).

Versions (counted): guard distance d = $1, $2, $3 x tie-break when two strikes are equally near: lower (further
from the money, safer) or higher = 6. Picked on 2024-25 only; checked on 2026 (unseen).
Second check ("paired"): on thin tickers, every trade the baseline COULD price is re-priced at the nearest
neighbor strike that traded: does moving the strike $1-2 change the result by itself?

    python -m lab.strike_guard plan  <dir>            # trades + fetch batches (<dir>/guard_batches.json)
    python -m lab.strike_guard price <dir> [files..]  # score from saved bars (+ data/options/*.csv)
"""
import glob
import json
import math
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

from lab import c2_symbols as c2
from lab.data import load_csv
from lab.optreal import CLOSE_WITHIN, SHORT_DELTA, load_bars, occ, pick_expiration, stats
from lab.rsi2 import indicators, pick_strike, rule_path

START, SPLIT, END = date(2024, 2, 20), date(2026, 1, 1), date(2026, 11, 30)
W, CAP = 5, 450
LEG = {"real": 0.03, "doubled": 0.06, "paper": 0.12}
GROUPS = {
    "index": [("B", "loose", ["SPY", "QQQ"]), ("C", "classic", ["SPY", "QQQ", "IWM"]),
              ("D", "wild", ["SPY", "QQQ", "IWM", "DIA"])],
    "c2": [("C2", "classic", ["DIA", "XLK", "XLV", "XLI"])],
    "c2new": [("C2new", "classic", ["XLY", "XLP", "XLU", "XLB", "XLC"])],
}
THIN = {"DIA", "XLK", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLC"}
SPLITS = {"XLK": [(date(2025, 12, 5), 2)], **{t: [(date(2025, 12, 5), 2)] for t in ("XLY", "XLU", "XLB")}}
SAVED = sorted(glob.glob("data/options/*_put_bars.csv"))
RESCUE_J = (-3, -2, -1, 1, 2, 3)
PAIRED_J = (-1, 1)


def split_factor(t, day):
    return math.prod(r for d, r in SPLITS.get(t, []) if day < d)


def daily(t):
    p = f"data/{t.lower()}_daily.csv"
    if not os.path.exists(p):
        p = f"data/c2/{t.lower()}_daily.csv"
    df = indicators(load_csv(p)).reset_index(drop=True)
    df["rv60"] = np.log(df.close).diff().rolling(60).std() * math.sqrt(252)
    return df


def trades():
    spy = daily("SPY")
    vix = load_csv("data/vix_daily.csv").set_index("day").close
    tdays = sorted(set(spy.day))
    tset = set(tdays)
    rows = []
    for group, strats in GROUPS.items():
        lo, hi = (0.7, 2.5) if group == "index" else (0.5, 5.0)
        for key, version, tickers in strats:
            for t in tickers:
                df = daily(t)
                for tr in rule_path(df, START, version)[0]:
                    e_day, x_rule = date.fromisoformat(tr["entry_day"]), date.fromisoformat(tr["exit_day"])
                    if e_day > END:
                        continue
                    exp_ = pick_expiration(t, e_day, tset)
                    left = [x for x in tdays if x <= exp_]
                    forced = left[-1 - CLOSE_WITHIN] if len(left) > CLOSE_WITHIN else exp_
                    x_day = min(x_rule, forced)
                    r = df[df.day == e_day].iloc[0]
                    S = float(r.close) * split_factor(t, e_day)
                    S_x = float(df.loc[df.day == x_day, "close"].iloc[0]) * split_factor(t, x_day)
                    ratio = float(np.clip(r.rv60 / spy.loc[spy.day == e_day, "rv60"].iloc[0], lo, hi))
                    vol = float(vix.get(e_day, np.nan)) * ratio
                    dte = (exp_ - e_day).days
                    k = float(round(pick_strike(S, vol, dte, SHORT_DELTA, "put")))
                    rows.append(dict(group=group, strat=key, ticker=t, entry_day=e_day, exit_day=x_day,
                                     expiration=exp_, dte=dte, S_entry=round(S, 2), S_exit=round(S_x, 2),
                                     vol_est=round(vol, 2), k_model=k,
                                     split_span=any(e_day < d <= x_day for d, _ in SPLITS.get(t, []))))
    return pd.DataFrame(rows)


def traded(bars, sym, day):
    return day in bars.get(sym, {})


def close_on(bars, sym, day):
    """Close on `day`, else the last close before it ('stale'); None if never traded by then."""
    m = bars.get(sym, {})
    if day in m:
        return m[day]["c"], ""
    prev = [x for x in m if x < day]
    return (m[max(prev)]["c"], "stale") if prev else (None, "missing")


def plan(folder):
    tr = trades()
    os.makedirs(folder, exist_ok=True)
    tr.to_csv(os.path.join(folder, "guard_trades.csv"), index=False)
    bars = load_bars(SAVED + glob.glob(os.path.join(folder, "bars", "*")))
    need = {}

    def want(sym, a, b):
        x, y = need.get(sym, (a, b))
        need[sym] = (min(x, a), max(y, b))

    for r in tr[~tr.split_span].itertuples():
        K = r.k_model
        base_ok = traded(bars, occ(r.ticker, r.expiration, K), r.entry_day) and \
            traded(bars, occ(r.ticker, r.expiration, K - W), r.entry_day)
        js = RESCUE_J if not base_ok else (PAIRED_J if r.ticker in THIN else ())
        for j in (0,) + tuple(js):
            for k in (K + j, K + j - W):
                want(occ(r.ticker, r.expiration, k), r.entry_day, r.exit_day)
    # skip symbols whose saved bars already span the needed window (first saved bar on/before the entry day)
    syms = []
    for s, (a, b) in need.items():
        m = bars.get(s, {})
        if m and min(m) <= a and max(m) >= b:
            continue
        syms.append(s)
    syms.sort(key=lambda s: (need[s][0], s))
    batches, cur = [], []
    for s in syms:
        if cur and (len(cur) == 100 or (need[s][1] - need[cur[0]][0]).days > 30):
            batches.append(cur)
            cur = []
        cur.append(s)
    if cur:
        batches.append(cur)
    out = [{"symbols": ",".join(b), "start": str(min(need[s][0] for s in b)), "end": str(max(need[s][1] for s in b))}
           for b in batches]
    with open(os.path.join(folder, "guard_batches.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(tr)} signals ({int(tr.split_span.sum())} span a split); {len(need)} contracts needed, "
          f"{len(syms)} to fetch in {len(out)} batches")
    print(tr.groupby(["group", "strat", "ticker"]).size().to_string())


def pair_at(bars, r, k):
    """Credit spread at short strike k: entry and exit prices, or None if a leg has no trade on the entry day."""
    ss, ls = occ(r.ticker, r.expiration, k), occ(r.ticker, r.expiration, k - W)
    if not (traded(bars, ss, r.entry_day) and traded(bars, ls, r.entry_day)):
        return None
    s_in, l_in = bars[ss][r.entry_day]["c"], bars[ls][r.entry_day]["c"]
    s_out, f1 = close_on(bars, ss, r.exit_day)
    l_out, f2 = close_on(bars, ls, r.exit_day)
    return dict(short_k=k, short_in=s_in, long_in=l_in, short_out=s_out, long_out=l_out,
                exit_flags=",".join(x for x in (f1, f2) if x))


def score(p):
    """Add credit, risk and P/L per cost level; status ok / skipped."""
    credit = p["short_in"] - p["long_in"]
    debit = max(p["short_out"] - p["long_out"], 0.0)
    risk = (W - credit) * 100
    p.update(credit=round(credit, 2), exit_debit=round(debit, 2), max_risk=round(risk))
    if credit <= 0:
        p["status"] = "skipped (no credit)"
    elif risk > CAP:
        p["status"] = "skipped (limit)"
    else:
        p["status"] = "ok"
        for name, c in LEG.items():
            p[f"pnl_{name}"] = round((credit - debit) * 100 - 2 * c * 100, 2)
    return p


def neighbors(K, d, tie):
    """Strikes within $d of K on the $1 grid, nearest first; equal distance -> 'lower' or 'higher' first."""
    out = []
    for dist in range(1, d + 1):
        pair = [K - dist, K + dist] if tie == "lower" else [K + dist, K - dist]
        out += pair
    return out


def price(folder, files):
    tr = pd.read_csv(os.path.join(folder, "guard_trades.csv"), parse_dates=["entry_day", "exit_day", "expiration"])
    for c in ("entry_day", "exit_day", "expiration"):
        tr[c] = tr[c].dt.date
    tr = tr[~tr.split_span].reset_index(drop=True)
    bars = load_bars(SAVED + list(files))
    rows, paired = [], []
    for r in tr.itertuples():
        base = {k: v for k, v in r._asdict().items() if k != "Index"}
        base["period"] = "2024-25" if r.entry_day < SPLIT else "2026"
        b = pair_at(bars, r, r.k_model)
        if b is not None:
            rows.append({**base, **score(b), "version": "baseline", "how": "model strike"})
            if r.ticker in THIN:                       # paired: same signal at the nearest traded neighbor
                for k in neighbors(r.k_model, 1, "lower"):
                    n = pair_at(bars, r, k)
                    if n is not None:
                        n = score(n)
                        bb = rows[-1]
                        if n["status"] == "ok" and bb["status"] == "ok":
                            paired.append({**base, "base_k": r.k_model, "alt_k": k,
                                           "base_doubled": bb["pnl_doubled"], "alt_doubled": n["pnl_doubled"],
                                           "base_credit": bb["credit"], "alt_credit": n["credit"]})
                        break
            continue
        rows.append({**base, "status": "no trade at model strike", "version": "baseline", "how": "-"})
        for d in (1, 2, 3):
            for tie in ("lower", "higher"):
                got = None
                for k in neighbors(r.k_model, d, tie):
                    got = pair_at(bars, r, k)
                    if got is not None:
                        break
                v = f"d{d}-{tie}"
                if got is None:
                    rows.append({**base, "status": "no trade within $%d" % d, "version": v, "how": "-"})
                else:
                    rows.append({**base, **score(got), "version": v,
                                 "how": f"moved {got['short_k'] - r.k_model:+g}"})
    df, pr = pd.DataFrame(rows), pd.DataFrame(paired)
    df.to_csv(os.path.join(folder, "guard_priced.csv"), index=False)
    pr.to_csv(os.path.join(folder, "guard_paired.csv"), index=False)
    return df, pr


VERSIONS = ["d1-lower", "d1-higher", "d2-lower", "d2-higher", "d3-lower", "d3-higher"]


def _st(x, col="pnl_doubled"):
    return stats(x[col], x.exit_day) if len(x) else dict(n=0)


def summary(df, pr):
    """One row per version x period x group: failed signals, rescued trades and their P/L at doubled cost,
    baseline trades, and baseline + rescued together (= the strategy with the guard)."""
    base = df[df.version == "baseline"]
    info = {"signals": len(base),
            "baseline_status": {f"{g}|{s}": int(n) for (g, s), n in base.groupby(["group", "status"]).size().items()}}
    lines = []
    for v in VERSIONS:
        res = df[df.version == v]
        for grp in ("all", "index", "c2", "c2new"):
            for per in ("2024-25", "2026", "all"):
                sel = (lambda x: x if grp == "all" else x[x.group == grp])
                g = sel(res if per == "all" else res[res.period == per])
                b = sel(base if per == "all" else base[base.period == per])
                ok, b_ok = g[g.status == "ok"], b[b.status == "ok"]
                s, sb, sc = _st(ok), _st(b_ok), _st(pd.concat([b_ok, ok]))
                lines.append(dict(version=v, group=grp, period=per, signals=len(b), failed=len(g),
                                  found=int((~g.status.str.startswith("no trade")).sum()), rescued_ok=len(ok),
                                  resc_pf=s.get("pf"), resc_avg=s.get("avg"), resc_total=s.get("total"),
                                  resc_win=s.get("win_pct"), base_n=sb.get("n"), base_pf=sb.get("pf"),
                                  base_avg=sb.get("avg"), comb_n=sc.get("n"), comb_pf=sc.get("pf"),
                                  comb_avg=sc.get("avg"), comb_dd=sc.get("worst_dd")))
    tab = pd.DataFrame(lines)
    pair = pd.DataFrame()
    if len(pr):
        pr = pr.copy()
        pr["diff"] = pr.alt_doubled - pr.base_doubled
        rows = []
        for (grp, per), g in list(pr.groupby(["group", "period"])) + [(("all", "all"), pr)]:
            sb = stats(g.base_doubled, g.exit_day)
            sa = stats(g.alt_doubled, g.exit_day)
            rows.append(dict(group=grp, period=per, n=len(g), base_pf=sb["pf"], base_avg=sb["avg"],
                             alt_pf=sa["pf"], alt_avg=sa["avg"], avg_diff=round(g["diff"].mean(), 1),
                             alt_better=int((g["diff"] > 0).sum()), alt_worse=int((g["diff"] < 0).sum()),
                             moved_down=int((g.alt_k < g.base_k).sum())))
        pair = pd.DataFrame(rows)
    return info, tab, pair


def fetch(folder, out_csv):
    """Fetch the planned batches (daily option bars, read-only market data) into one compact CSV."""
    from lab.scalper import Fetcher
    f = Fetcher()
    batches = json.load(open(os.path.join(folder, "guard_batches.json")))
    rows = []
    for i, b in enumerate(batches):
        params = {"symbols": b["symbols"], "timeframe": "1Day", "start": b["start"], "end": b["end"], "limit": 10000}
        while True:
            r = f.get("/v1beta1/options/bars", params)
            for sym, bars in (r.get("bars") or {}).items():
                for x in bars:
                    rows.append(dict(symbol=sym, day=x["t"][:10], c=x["c"], vw=x.get("vw"), v=x.get("v")))
            tok = r.get("next_page_token")
            if not tok:
                break
            params["page_token"] = tok
        print(f"batch {i + 1}/{len(batches)}: {len(rows)} bars so far", flush=True)
    df = pd.DataFrame(rows).drop_duplicates(["symbol", "day"]).sort_values(["symbol", "day"])
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    df.to_csv(out_csv, index=False)
    print(f"saved {len(df)} bars for {df.symbol.nunique()} contracts to {out_csv} ({f.calls} requests)")


BARS_CSV = "data/options/guard_put_bars.csv"


def write_results(folder, out):
    files = [BARS_CSV] if os.path.exists(BARS_CSV) else []
    df, pr = price(folder, files + glob.glob(os.path.join(folder, "bars", "*")))
    info, tab, pair = summary(df, pr)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    df.to_csv(out + "-trades.csv", index=False)
    tab.to_csv(out + "-versions.csv", index=False)
    pr.to_csv(out + "-paired.csv", index=False)
    with open(out + "-summary.txt", "w") as fh:
        fh.write(json.dumps(info, indent=1) + "\n\n" + tab.to_string() + "\n\n" + pair.to_string() + "\n")
    print(json.dumps(info, indent=1))
    print(tab[tab.group == "all"].to_string())
    print(pair.to_string())


if __name__ == "__main__":
    cmd, folder = sys.argv[1], sys.argv[2]
    if cmd == "plan":
        plan(folder)
    elif cmd == "fetch":                       # GitHub Actions: plan + fetch (needs ALPACA_* keys)
        plan(folder)
        fetch(folder, BARS_CSV)
    elif cmd == "run":                         # plan + fetch + results (GitHub Actions)
        plan(folder)
        fetch(folder, BARS_CSV)
        write_results(folder, sys.argv[3])
    else:                                      # price <dir> <out prefix>: score from saved bars
        write_results(folder, sys.argv[3] if len(sys.argv) > 3 else os.path.join(folder, "guard"))
