"""BACKLOG #30 (evening research, Dec 25 2026): E's watch triggers traded mechanically.

E's evening plans keep coming back to the same few chart triggers: "SPY closes back over its 50-day while above the
200-day -> SPY call debit" (the plan for Mon Dec 28), "closes under its 20-day while under the 200-day -> put debit",
"closes over / under its 200-day". AI judgment can't be backtested on old news, but these triggers can. Question: with
E's exact spread and exits, do they make money after costs, and more than buying the same direction on any week?

FIXED BEFORE LOOKING AT ANY RESULT
  tickers    SPY, QQQ, IWM (E's main names). Signals on dividend-adjusted closes (like the live structure table).
  triggers   at the close of day d (cross = yesterday on the other side of the average):
               bull50   close crosses ABOVE its 50-day and is above its 200-day   -> call debit
               bull200  close crosses ABOVE its 200-day                           -> call debit
               bear20   close crosses BELOW its 20-day and is below its 200-day   -> put debit
               bear200  close crosses BELOW its 200-day                           -> put debit
             entry at the close of d+1 (the executor buys the next day; ~10:10 ET live)
  wrong      none, or "swing": bull = the lowest low of days d-2..d, bear = the highest high (the Dec 24 plan used
             the Dec 23 low); the trade closes at the first daily close past it -> 4 x 2 = 8 versions
  trades     one open trade per ticker per version (a new trigger while one is open is skipped)
  structure  E's live shape: long ~0.60 delta, short strike so the debit is ~51% of the width (the median live
             shape at the $500 cap, #22), Friday closest to 45 days out (38-53), ~$460 debit
  exits      E's live rules checked once a day at the close: +50%, -50%, 10 days left, the wrong price
  costs      per spread round trip: real $6, doubled $12 (judged), paper $24, live $32 (what live fills cost)
  prices     long history (2006-2026): Black-Scholes on each day's close with each ticker's volatility curve set
             from that day's VIX (ATM = VIX x the ticker's median ratio, skew = its median relative shape, both from
             the real 2024-26 curves in data/options/shape_curves.csv.gz). The live 2024-26 check prices the same
             triggers on those real curves with the live picker ($500 cap), see lab/e_shape.py.
  build      entries 2006-2016; unseen 2017-2026 (VIX file ends Dec 18 2026: later trades can't finish)
  baseline   the same structure bought on the first trading day of EVERY week, same direction (call for bull,
             put for bear), same wrong-price setting: the "no skill" bar a trigger must beat
  pick       on build, doubled cost, 3 tickers pooled: the best bull version and the best bear version by PF
  pass       the pick on unseen (model, doubled cost, pooled): PF > 1.1, average trade above its baseline's,
             2+ of 3 tickers profitable, and more than half of its nearby versions profitable (PF > 1.0):
             nearby = trigger average x0.8 / x1.2, the 200-day filter 150 / 250 (bull50, bear20), swing 2 / 5 days
             (swing versions). The real 2024-26 option trades are reported, not judged (too few).
  E plan     if bull50+swing (Monday's exact setup) loses on unseen at doubled cost (PF < 1.0) AND trails the weekly
             bull baseline, the Dec 28 SPY plan is dropped; otherwise it stands.

    python -m lab.e_triggers      # prints tables, writes results/2026-12-25-e-triggers*.csv
"""
import json
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from lab import e_shape as es
from lab.data import load_csv
from lab.downtrend import stitch

TICKERS = ("SPY", "QQQ", "IWM")
BUILD = ("2006-2016 (build)", date(2006, 1, 1), date(2017, 1, 1))
UNSEEN = ("2017-2026 (unseen)", date(2017, 1, 1), date(2027, 1, 1))
TRIGGERS = {"bull50": ("C", 50, "above"), "bull200": ("C", 200, None),
            "bear20": ("P", 20, "below"), "bear200": ("P", 200, None)}
WRONG = ("none", "swing")
SWING = 3
LONG_DELTA, COST_FRAC, DEBIT_USD = 0.60, 0.51, 460.0
TAKE, STOP, EXIT_DTE = 0.50, 0.50, 10
COSTS = {"real": 6.0, "doubled": 12.0, "paper": 24.0, "live": 32.0}
OUT = "results/2026-12-25-e-triggers"


# ---------------------------------------------------------------------------------------------- data
def load_prices():
    data = {}
    for t in TICKERS:
        old = load_csv(f"data/old/{t.lower()}_daily_2006_2016.csv").drop_duplicates("day").sort_values("day")
        new = load_csv(f"data/{t.lower()}_daily.csv").drop_duplicates("day").sort_values("day")
        data[t] = stitch(old.reset_index(drop=True), new.reset_index(drop=True))
    return data


def load_vix():
    old = load_csv("data/old/vix_daily_2006_2016.csv")
    new = load_csv("data/vix_daily.csv")
    v = pd.concat([old[old.day < new.day.min()], new]).drop_duplicates("day").sort_values("day")
    return v.set_index("day").close


def vix_on(vix, d):
    """VIX close on day d, or the last one before it (VIX and ETF holidays differ by a few days); None after the file
    ends (a trade can't be priced past the data)."""
    if d > vix.index[-1] or d < vix.index[0]:
        return None
    i = vix.index.searchsorted(d, side="right") - 1
    return float(vix.iloc[i])


def calibrate(path=es.CURVES):
    """Per ticker: ATM 45-day vol / VIX (median) and the curve's relative skew b/a, c/a, d/a (medians), from the real
    2024-26 curves on entry days. These are pricing constants, not rule settings."""
    c = pd.read_csv(path)
    c = c[(c.day == c.entry) & (c.n >= es.MIN_POINTS) & c.ticker.isin(TICKERS)].copy()
    c["day"] = pd.to_datetime(c.day).dt.date
    vix = load_vix()
    c["vix"] = c.day.map(lambda d: vix_on(vix, d))
    out = {}
    for t, g in c.groupby("ticker"):
        out[t] = dict(ratio=float((g.a / (g.vix / 100)).median()), b=float((g.b / g.a).median()),
                      c=float((g.c / g.a).median()), d=float((g.d / g.a).median()), n=int(len(g)))
    return out


def curve(vix, cal):
    atm = vix / 100 * cal["ratio"]
    return dict(a=atm, b=atm * cal["b"], c=atm * cal["c"], d=atm * cal["d"])


# ---------------------------------------------------------------------------------------------- signals
def signals(df, trig, ma=None, filt=200, swing=SWING):
    """Signal rows for one trigger: list of (signal index, kind, wrong level for the swing setting)."""
    kind, base_ma, side = TRIGGERS[trig]
    ma = ma or base_ma
    adj = df.adj.to_numpy()
    sma = df.adj.rolling(ma).mean().to_numpy()
    f = df.adj.rolling(filt).mean().to_numpy()
    lows, highs = df.low.to_numpy(), df.high.to_numpy()
    out = []
    for i in range(max(ma, filt) + 1, len(df) - 1):
        if np.isnan(sma[i - 1]) or np.isnan(f[i]):
            continue
        up = adj[i] > sma[i] and adj[i - 1] <= sma[i - 1]
        dn = adj[i] < sma[i] and adj[i - 1] >= sma[i - 1]
        if kind == "C" and up and (side is None or adj[i] > f[i]):
            out.append((i, "C", float(lows[i - swing + 1:i + 1].min())))
        elif kind == "P" and dn and (side is None or adj[i] < f[i]):
            out.append((i, "P", float(highs[i - swing + 1:i + 1].max())))
    return out


def weekly(df, kind, swing=SWING):
    """Baseline: the first trading day of every week, same direction; signal day = the day before entry."""
    out, seen = [], set()
    days = df.day.to_list()
    for i in range(201, len(df) - 1):
        wk = days[i + 1].isocalendar()[:2]
        if wk in seen:
            continue
        seen.add(wk)
        lvl = df.low.iloc[i - swing + 1:i + 1].min() if kind == "C" else df.high.iloc[i - swing + 1:i + 1].max()
        out.append((i, kind, float(lvl)))
    return out


# ---------------------------------------------------------------------------------------------- model trade
def expiry(d):
    fr = [d + timedelta(days=n) for n in range(38, 54) if (d + timedelta(days=n)).weekday() == 4]
    return min(fr, key=lambda e: (abs((e - d).days - 45), e))


def long_strike(S, T, kind, cv, q):
    """Continuous strike with |delta| = LONG_DELTA on the curve."""
    lo, hi = S * 0.5, S * 1.5
    for _ in range(60):
        k = (lo + hi) / 2
        dlt = abs(es.delta(S, k, T, es.vol_at(S, k, T, kind, cv), kind, q))
        # call delta falls as the strike rises; put |delta| rises
        if (kind == "C") == (dlt > LONG_DELTA):
            lo = k
        else:
            hi = k
    return (lo + hi) / 2


def short_strike(S, T, kind, cv, q, kl, frac=COST_FRAC):
    """Strike on the far side of kl where the spread's cost is `frac` of its width."""
    pl = es.price(S, kl, T, kind, cv, q)
    sign = 1 if kind == "C" else -1
    lo, hi = 1e-4 * S, 0.6 * S                       # width
    for _ in range(60):
        w = (lo + hi) / 2
        cost = pl - es.price(S, kl + sign * w, T, kind, cv, q)
        if cost / w > frac:
            lo = w
        else:
            hi = w
    w = (lo + hi) / 2
    return kl + sign * w


def model_trade(df, i_entry, kind, wrong, vix, cal, q):
    """Price one E spread from the entry close; returns dict (exit index, why, ret) or None if it can't finish."""
    d0, S0 = df.day.iloc[i_entry], float(df.close.iloc[i_entry])
    v0 = vix_on(vix, d0)
    if v0 is None:
        return None
    exp_ = expiry(d0)
    T0 = (exp_ - d0).days / 365
    cv0 = curve(v0, cal)
    kl = long_strike(S0, T0, kind, cv0, q)
    ksh = short_strike(S0, T0, kind, cv0, q, kl)
    width = abs(ksh - kl)
    debit = es.price(S0, kl, T0, kind, cv0, q) - es.price(S0, ksh, T0, kind, cv0, q)
    for j in range(i_entry + 1, len(df)):
        dj = df.day.iloc[j]
        vj = vix_on(vix, dj)
        if vj is None:
            return None
        dte = (exp_ - dj).days
        S, cv = float(df.close.iloc[j]), curve(vj, cal)
        T = max(dte, 1) / 365              # the data has one 17-day hole (Dec 2-19 2016): never price at T <= 0
        v = es.price(S, kl, T, kind, cv, q) - es.price(S, ksh, T, kind, cv, q)
        v = float(np.clip(v, 0.0, width))
        broke = wrong is not None and ((kind == "C" and S < wrong) or (kind == "P" and S > wrong))
        why = ("take profit" if v >= debit * (1 + TAKE) else "stop" if v <= debit * (1 - STOP)
               else "wrong price" if broke else "10 days left" if dte <= EXIT_DTE else "")
        if why:
            return dict(exit_i=j, exit=dj, why=why, ret=v / debit - 1, held=(dj - d0).days,
                        cost_pct=round(100 * debit / width, 1))
    return None


def run_version(data, vix, cal, trig, wrong, ma=None, filt=200, swing=SWING, sigs=None):
    """All non-overlapping model trades of one version on the 3 tickers."""
    rows = []
    for t in TICKERS:
        df = data[t]
        q = es.Q.get(t, 0.0)
        ss = sigs[t] if sigs is not None else signals(df, trig, ma, filt, swing)
        busy_until = -1
        for i, kind, lvl in ss:
            ie = i + 1
            if ie <= busy_until or ie >= len(df):
                continue
            tr = model_trade(df, ie, kind, lvl if wrong == "swing" else None, vix, cal[t], q)
            if tr is None:
                continue
            if sigs is None:                         # triggers don't overlap; the weekly baseline does
                busy_until = tr["exit_i"]
            rows.append(dict(ticker=t, signal=df.day.iloc[i], entry=df.day.iloc[ie], kind=kind,
                             wrong_level=round(lvl, 2), **{k: v for k, v in tr.items() if k != "exit_i"}))
    out = pd.DataFrame(rows)
    if len(out):
        for name, c in COSTS.items():
            out[f"pnl_{name}"] = (DEBIT_USD * out.ret - c).round(2)
    return out


def period(df, per):
    return df[(df.entry >= per[1]) & (df.entry < per[2])] if len(df) else df


def stats(x, col="pnl_doubled"):
    if not len(x):
        return dict(n=0, win=np.nan, pf=np.nan, avg=np.nan)
    p = x[col]
    loss = -p[p < 0].sum()
    return dict(n=int(len(x)), win=round(100 * (p > 0).mean(), 1),
                pf=round(float(p[p > 0].sum() / loss), 2) if loss else np.inf, avg=round(float(p.mean()), 1))


# ---------------------------------------------------------------------------------------------- real 2024-26 check
def real_trades(trades, data, path=es.CURVES):
    """Price each model trade entered Feb 26 2024+ on the real curves with the live picker ($500 cap, 0.60 delta).
    Uses the curve set of the entry's week (its expiration is 37-46 days from the week's first day)."""
    c = pd.read_csv(path)
    for col in ("entry", "expiration", "day"):
        c[col] = pd.to_datetime(c[col]).dt.date
    c["n"] = c["n"].fillna(0)
    groups = {(t, e): g.sort_values("day").to_dict("records") for (t, e), g in c.groupby(["ticker", "entry"])}
    weeks = {}
    for (t, e) in groups:
        weeks[(t, e.isocalendar()[:2])] = e
    out = []
    for r in trades.itertuples():
        wk = weeks.get((r.ticker, r.entry.isocalendar()[:2]))
        if wk is None:
            continue
        g = groups[(r.ticker, wk)]
        first_rows = g[0]
        rows = [x for x in g if x["day"] >= r.entry]
        if not rows or rows[0]["day"] != r.entry or rows[0]["n"] < es.MIN_POINTS:
            out.append(dict(ticker=r.ticker, entry=r.entry, kind=r.kind, status="no curve that day"))
            continue
        kind, q = r.kind, es.Q.get(r.ticker, 0.0)
        ks = [float(x) for x in str(first_rows["calls" if kind == "C" else "puts"]).split(";") if x and x != "nan"]
        exp_ = rows[0]["expiration"]
        got = es.pick(rows[0]["S"], (exp_ - r.entry).days / 365, kind, ks, rows[0], 0.60, 500, q)
        if got is None:
            out.append(dict(ticker=r.ticker, entry=r.entry, kind=kind, status="no spread fits"))
            continue
        kl, k, debit = got
        width, cv = abs(k - kl), rows[0]
        closes = data[r.ticker].set_index("day").close
        wrong = r.wrong_level if getattr(r, "use_wrong", False) else None
        res = None
        for x in rows[1:]:
            dte = (exp_ - x["day"]).days
            if x["n"] >= es.MIN_POINTS:
                cv = x
            v = es.price(x["S"], kl, dte / 365, kind, cv, q) - es.price(x["S"], k, dte / 365, kind, cv, q)
            v = float(np.clip(v, 0.0, width))
            px = float(closes.get(x["day"], x["S"]))
            broke = wrong is not None and ((kind == "C" and px < wrong) or (kind == "P" and px > wrong))
            why = ("take profit" if v >= debit * (1 + TAKE) else "stop" if v <= debit * (1 - STOP)
                   else "wrong price" if broke else "10 days left" if dte <= EXIT_DTE else "")
            if why:
                res = dict(exit=x["day"], why=why, long_k=kl, short_k=k, debit=round(debit, 2), exit_value=round(v, 2))
                for name, cst in COSTS.items():
                    res[f"pnl_{name}"] = round((v - debit) * 100 - cst, 2)
                break
        out.append(dict(ticker=r.ticker, entry=r.entry, kind=kind, status="ok" if res else "no exit found",
                        model_pnl_doubled=r.pnl_doubled, **(res or {})))
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------- noise check
def every_day(df, kind, swing=SWING):
    """Every trading day as an entry (signal = the day before), for the luck check."""
    out = []
    for i in range(201, len(df) - 1):
        lvl = df.low.iloc[i - swing + 1:i + 1].min() if kind == "C" else df.high.iloc[i - swing + 1:i + 1].max()
        out.append((i, kind, float(lvl)))
    return out


def luck(trades, data, vix, cal, versions, draws=10000, seed=30):
    """ADDED AFTER THE FIRST RESULTS (noise check only, not part of the pass rule): for each trigger version, the
    chance that the same number of trades entered on RANDOM days of the same period, same tickers mix, same direction
    and wrong-price setting, averages as much as the trigger did (doubled cost)."""
    rng, rows, pools = np.random.default_rng(seed), [], {}
    for v in versions:
        trig, wrong = v.split("/")
        kind = TRIGGERS[trig][0]
        if (kind, wrong) not in pools:
            sigs = {t: every_day(data[t], kind) for t in TICKERS}
            pools[(kind, wrong)] = run_version(data, vix, cal, None, wrong, sigs=sigs)
        pool = pools[(kind, wrong)]
        for per in (BUILD, UNSEEN):
            g, p = period(trades[trades.version == v], per), period(pool, per)
            if not len(g):
                continue
            sims = np.zeros(draws)
            for t in TICKERS:
                k = int((g.ticker == t).sum())
                if k:
                    vals = p[p.ticker == t].pnl_doubled.to_numpy()
                    sims += vals[rng.integers(0, len(vals), (draws, k))].sum(1)
            sims /= len(g)
            rows.append(dict(version=v, period=per[0], n=len(g), avg=round(float(g.pnl_doubled.mean()), 1),
                             any_day_avg=round(float(p.pnl_doubled.mean()), 1),
                             luck_p=round(float((sims >= g.pnl_doubled.mean()).mean()), 3)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------- study
def nearby(trig, wrong):
    kind, ma, side = TRIGGERS[trig]
    out = [dict(ma=int(round(ma * 0.8)), filt=200, swing=SWING), dict(ma=int(round(ma * 1.2)), filt=200, swing=SWING)]
    if side is not None:
        out += [dict(ma=ma, filt=150, swing=SWING), dict(ma=ma, filt=250, swing=SWING)]
    if wrong == "swing":
        out += [dict(ma=ma, filt=200, swing=2), dict(ma=ma, filt=200, swing=5)]
    return out


def main():
    data, vix = load_prices(), load_vix()
    cal = calibrate()
    print("calibration (ATM 45-day vol / VIX, relative skew):", json.dumps(cal))
    allt, rows = [], []
    for trig in TRIGGERS:
        for wrong in WRONG:
            tr = run_version(data, vix, cal, trig, wrong)
            tr["version"] = f"{trig}/{wrong}"
            allt.append(tr)
    base = {}
    for kind in "CP":
        for wrong in WRONG:
            sigs = {t: weekly(data[t], kind) for t in TICKERS}
            b = run_version(data, vix, cal, None, wrong, sigs=sigs)
            b["version"] = f"weekly-{'bull' if kind == 'C' else 'bear'}/{wrong}"
            base[(kind, wrong)] = b
            allt.append(b)
    trades = pd.concat(allt, ignore_index=True)
    for v, g in trades.groupby("version", sort=False):
        for per in (BUILD, UNSEEN):
            p = period(g, per)
            row = dict(version=v, period=per[0], **stats(p))
            for cst in ("real", "paper", "live"):
                s = stats(p, f"pnl_{cst}")
                row[f"pf_{cst}"], row[f"avg_{cst}"] = s["pf"], s["avg"]
            for t in TICKERS:
                row[f"pf_{t}"] = stats(p[p.ticker == t]).get("pf")
            for why in ("take profit", "stop", "wrong price", "10 days left"):
                row[why] = round(100 * (p.why == why).mean(), 1) if len(p) else np.nan
            rows.append(row)
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(res.to_string(index=False))

    # picks on build
    trig_rows = res[~res.version.str.startswith("weekly") & (res.period == BUILD[0])].set_index("version")
    picks = {}
    for side, names in (("bull", ("bull50", "bull200")), ("bear", ("bear20", "bear200"))):
        cand = trig_rows.loc[[f"{n}/{w}" for n in names for w in WRONG]]
        picks[side] = cand.pf.astype(float).idxmax()

    # nearby + verdict
    verdict, near_rows = {}, []
    for side, v in list(picks.items()) + [("monday", "bull50/swing")]:
        trig, wrong = v.split("/")
        kind = TRIGGERS[trig][0]
        u = res[(res.version == v) & (res.period == UNSEEN[0])].iloc[0]
        b = res[(res.version == f"weekly-{'bull' if kind == 'C' else 'bear'}/{wrong}") & (res.period == UNSEEN[0])].iloc[0]
        nb = []
        for s in nearby(trig, wrong):
            tr = period(run_version(data, vix, cal, trig, wrong, ma=s["ma"], filt=s["filt"], swing=s["swing"]), UNSEEN)
            st = stats(tr)
            nb.append(dict(base=v, **s, **st))
        near_rows += nb
        prof = sum(1 for x in nb if x["n"] and x["pf"] > 1.0)
        tick = sum(1 for t in TICKERS if u[f"pf_{t}"] == u[f"pf_{t}"] and u[f"pf_{t}"] > 1.0)
        verdict[side] = dict(version=v, unseen_pf=float(u.pf), unseen_avg=float(u.avg), n=int(u.n),
                             baseline=f"weekly-{'bull' if kind == 'C' else 'bear'}/{wrong}",
                             baseline_pf=float(b.pf), baseline_avg=float(b.avg), tickers_profitable=tick,
                             nearby_profitable=f"{prof} of {len(nb)}",
                             passes=bool(u.pf > 1.1 and u.avg > b.avg and tick >= 2 and prof > len(nb) / 2))
    near = pd.DataFrame(near_rows)
    print("\nnearby (unseen, doubled cost):\n", near.to_string(index=False))
    mon = verdict["monday"]
    verdict["monday"]["drop_e_plan"] = bool(mon["unseen_pf"] < 1.0 and mon["unseen_avg"] < mon["baseline_avg"])
    print("\nverdict:", json.dumps(verdict, indent=1, default=str))

    lk = luck(trades, data, vix, cal, [f"{t}/{w}" for t in TRIGGERS for w in WRONG])
    print("\nnoise check (added after the first results): trigger vs random days, doubled cost:\n", lk.to_string(index=False))
    lk.to_csv(f"{OUT}-luck.csv", index=False)

    # real 2024-26 check on the trigger versions
    real = []
    for v, g in trades[~trades.version.str.startswith("weekly")].groupby("version"):
        g = g[g.entry >= es.START].copy()
        g["use_wrong"] = v.endswith("swing")
        r = real_trades(g, data)
        if len(r):
            r["version"] = v
            real.append(r)
    real = pd.concat(real, ignore_index=True) if real else pd.DataFrame()
    if len(real):
        ok = real[real.status == "ok"]
        rr = []
        for v, g in ok.groupby("version"):
            rr.append(dict(version=v, **stats(g), pf_paper=stats(g, "pnl_paper")["pf"],
                           model_pf_same_trades=stats(g.rename(columns={"pnl_doubled": "x", "model_pnl_doubled":
                                                                       "pnl_doubled"}))["pf"],
                           sign_agree=round(100 * (np.sign(g.pnl_doubled) == np.sign(g.model_pnl_doubled)).mean(), 1)))
        rr = pd.DataFrame(rr)
        print("\nreal option prices, 2024-26 entries (doubled cost):\n", rr.to_string(index=False))
        rr.to_csv(f"{OUT}-real.csv", index=False)
        real.to_csv(f"{OUT}-real-trades.csv", index=False)
    res.to_csv(f"{OUT}.csv", index=False)
    near.to_csv(f"{OUT}-nearby.csv", index=False)
    trades.to_csv(f"{OUT}-trades.csv.gz", index=False)
    with open(f"{OUT}-verdict.json", "w") as f:
        json.dump(dict(calibration=cal, picks=picks, verdict=verdict), f, indent=1, default=str)
    return res, near, verdict


if __name__ == "__main__":
    main()
