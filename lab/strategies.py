"""Strategy library + the round-1 study (Dec 4, 2026).

Run the whole study:  python -m lab.strategies
Strategy research on SPY (and QQQ as a second check).

Method: for each strategy family, try many parameter versions on the OLDER data
(train), pick the best one by train results, then see how it does on the NEWER
data it never saw (test). A rule only "passes" if it is profitable in both.

Returns are in % of the underlying's price per trade, after a 0.01% round-trip
cost (roughly an at-the-money SPY option's spread translated to the stock).
"""
import itertools
import numpy as np
import pandas as pd

COST = 0.0001          # 0.01% per round trip
TODAY = pd.Timestamp.now(tz="America/New_York").date()   # bars from today (still trading) are dropped


# ---------------------------------------------------------------- data
def load_daily(path, before=None):
    before = before or TODAY
    d = pd.read_csv(path)
    d["ts"] = pd.to_datetime(d.ts, utc=True).dt.tz_convert("America/New_York")
    d["day"] = d.ts.dt.date
    d = d[d.day < before].reset_index(drop=True)
    if "adjclose" not in d:
        d["adjclose"] = d["close"]
    f = d.adjclose / d.close                 # dividend adjustment for swing trades
    for c in ["open", "high", "low", "close"]:
        d["a" + c] = d[c] * f
    d["prev_close"] = d.close.shift()
    d["gap"] = d.open / d.prev_close - 1
    d["c2c"] = d.aclose.pct_change()
    d["o2c"] = d.close / d.open - 1
    for n in [5, 10, 20, 50, 100, 200]:
        d[f"sma{n}"] = d.aclose.rolling(n).mean()
    delta = d.aclose.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    d["rsi2"] = 100 - 100 / (1 + up / dn)
    return d


def load_intraday(path, before=None):
    before = before or TODAY
    h = pd.read_csv(path)
    h["ts"] = pd.to_datetime(h.ts, utc=True).dt.tz_convert("America/New_York")
    h["day"] = h.ts.dt.date
    h = h[h.day < before]
    # keep only full regular sessions (drop early-close / partial days)
    full = h.groupby("day").size()
    h = h[h.day.isin(full[full == full.mode()[0]].index)]
    return h.reset_index(drop=True)


# ---------------------------------------------------------------- stats
def stats(rets, days_in_period=None):
    r = np.asarray(rets, dtype=float)
    if len(r) == 0:
        return dict(trades=0, win_pct=np.nan, avg_win=np.nan, avg_loss=np.nan,
                    pf=np.nan, total_pct=0.0, max_dd_pct=0.0)
    wins, losses = r[r > 0], r[r <= 0]
    eq = np.cumprod(1 + r)
    dd = (eq / np.maximum.accumulate(eq) - 1).min()
    return dict(trades=len(r), win_pct=(r > 0).mean() * 100,
                avg_win=wins.mean() * 100 if len(wins) else 0.0,
                avg_loss=losses.mean() * 100 if len(losses) else 0.0,
                pf=wins.sum() / -losses.sum() if losses.sum() < 0 else np.inf,
                total_pct=(eq[-1] - 1) * 100, max_dd_pct=dd * 100)


# ---------------------------------------------------------------- daily day-trades (open -> close)
def dt_gap(d, x, mode, sides):
    """Gap fade/follow, open->close same day."""
    out = []
    for _, r in d.iterrows():
        if np.isnan(r.gap) or abs(r.gap) < x:
            continue
        up_gap = r.gap > 0
        long = (not up_gap) if mode == "fade" else up_gap
        if sides == "long only" and not long:
            continue
        out.append((r.day, (r.o2c if long else -r.o2c) - COST))
    return out


def dt_after_down(d, y):
    """Buy the open after a down day of at least y, sell the close."""
    out = []
    prev = d.c2c.shift()
    for i, r in d.iterrows():
        if not np.isnan(prev[i]) and prev[i] <= -y:
            out.append((r.day, r.o2c - COST))
    return out


def dt_trend(d, n, sides):
    """Long open->close when yesterday closed above its n-day average; short when below."""
    out = []
    above = (d.aclose > d[f"sma{n}"]).shift()
    valid = d[f"sma{n}"].shift().notna()
    for i, r in d.iterrows():
        if not valid[i]:
            continue
        if above[i]:
            out.append((r.day, r.o2c - COST))
        elif sides == "both":
            out.append((r.day, -r.o2c - COST))
    return out


# ---------------------------------------------------------------- daily swing trades
def sw_rsi2(d, t, exit_rule, trend):
    """Connors-style RSI(2) pullback: buy the close when RSI2 < t."""
    out, i, n = [], 0, len(d)
    while i < n - 1:
        r = d.iloc[i]
        ok = r.rsi2 < t and (trend == "none" or (not np.isnan(r.sma200) and r.aclose > r.sma200))
        if not ok:
            i += 1
            continue
        entry, j = r.aclose, i + 1
        while j < n:
            x = d.iloc[j]
            if (exit_rule == "close>sma5" and x.aclose > x.sma5) or \
               (exit_rule == "rsi2>70" and x.rsi2 > 70) or \
               (exit_rule == "3 days" and j - i >= 3) or j - i >= 10:
                break
            j += 1
        j = min(j, n - 1)
        out.append((d.iloc[j].day, d.iloc[j].aclose / entry - 1 - COST))
        i = j + 1
    return out


def sw_trend(d, n):
    """Hold while the close is above its n-day average (enter/exit at the close)."""
    out, inpos, entry = [], False, 0
    for i in range(len(d)):
        r = d.iloc[i]
        if np.isnan(r[f"sma{n}"]):
            continue
        if not inpos and r.aclose > r[f"sma{n}"]:
            inpos, entry = True, r.aclose
        elif inpos and r.aclose < r[f"sma{n}"]:
            out.append((r.day, r.aclose / entry - 1 - COST)); inpos = False
    if inpos:
        out.append((d.iloc[-1].day, d.iloc[-1].aclose / entry - 1 - COST))
    return out


# ---------------------------------------------------------------- intraday (hourly / 15-min)
def by_day(h):
    return {k: g.reset_index(drop=True) for k, g in h.groupby("day")}


def run_stop_exit(bars, start, side, entry, stop, target):
    """Walk bars after `start`; exit at stop, target, or the last close."""
    for k in range(start + 1, len(bars)):
        b = bars.iloc[k]
        if side == 1:
            if stop is not None and b.low <= stop:
                return min(b.open, stop)
            if target is not None and b.high >= target:
                return max(b.open, target)
        else:
            if stop is not None and b.high >= stop:
                return max(b.open, stop)
            if target is not None and b.low <= target:
                return min(b.open, target)
    return bars.close.iloc[-1]


def id_orb(days, daily, or_bars, stop_mode, filt, target_r, sides):
    """Opening range breakout: range = first `or_bars` bars; enter on a later bar CLOSE outside it."""
    out = []
    keys = sorted(days)
    dmap = daily.set_index("day")
    for prev, cur in zip(keys[:-1], keys[1:]):
        bars = days[cur]
        orh, orl = bars.high[:or_bars].max(), bars.low[:or_bars].min()
        mid = (orh + orl) / 2
        prev_close = days[prev].close.iloc[-1]
        last_entry_bar = len(bars) - 2
        for k in range(or_bars, last_entry_bar + 1):
            b = bars.iloc[k]
            side = 1 if b.close > orh else -1 if b.close < orl else 0
            if side == 0:
                continue
            if sides == "long only" and side == -1:
                break
            if filt == "with gap" and np.sign(bars.open.iloc[0] - prev_close) != side:
                break
            if filt == "with trend":
                if cur not in dmap.index or prev not in dmap.index:
                    break
                p = dmap.loc[prev]
                if np.isnan(p.sma20) or np.sign(p.aclose - p.sma20) != side:
                    break
            stop = {"opposite side": orl if side == 1 else orh, "middle": mid, "none": None}[stop_mode]
            target = None
            if target_r and stop is not None:
                target = b.close + side * target_r * abs(b.close - stop)
            ex = run_stop_exit(bars, k, side, b.close, stop, target)
            out.append((cur, side * (ex / b.close - 1) - COST))
            break
    return out


def id_momentum(days, thr, entry_bar):
    """Intraday momentum: first-bar return (vs yesterday's close) predicts the end of the day."""
    out = []
    keys = sorted(days)
    for prev, cur in zip(keys[:-1], keys[1:]):
        bars = days[cur]
        r0 = bars.close.iloc[0] / days[prev].close.iloc[-1] - 1
        if abs(r0) < thr:
            continue
        side = 1 if r0 > 0 else -1
        e = bars.open.iloc[entry_bar]
        out.append((cur, side * (bars.close.iloc[-1] / e - 1) - COST))
    return out


def id_first_bar(days, thr, mode):
    """First bar moved > thr (open->close): follow or fade it until the close."""
    out = []
    for cur, bars in sorted(days.items()):
        r0 = bars.close.iloc[0] / bars.open.iloc[0] - 1
        if abs(r0) < thr:
            continue
        side = (1 if r0 > 0 else -1) * (1 if mode == "follow" else -1)
        out.append((cur, side * (bars.close.iloc[-1] / bars.close.iloc[0] - 1) - COST))
    return out


def id_pd_retest(days, stop_mode):
    """EllyD prior-day high/low breakout + retest (same rules as the first backtest)."""
    out, TOL = [], 0.0005
    keys = sorted(days)
    for prev, cur in zip(keys[:-1], keys[1:]):
        p, bars = days[prev], days[cur]
        pdh, pdl = p.high.max(), p.low.min()
        up = dn = False
        for k in range(len(bars) - 1):
            b = bars.iloc[k]
            side = 0
            if up and b.low <= pdh * (1 + TOL) and b.close > pdh:
                side, stop = 1, b.low
            elif dn and b.high >= pdl * (1 - TOL) and b.close < pdl:
                side, stop = -1, b.high
            if side:
                if stop_mode == "none":
                    ex = bars.close.iloc[-1]
                else:
                    ex = run_stop_exit(bars, k, side, b.close, stop, None)
                out.append((cur, side * (ex / b.close - 1) - COST))
                break
            up |= b.close > pdh
            dn |= b.close < pdl
    return out


# ---------------------------------------------------------------- harness
def evaluate(family, variants, fn, split_day, data_label):
    rows = []
    for params in variants:
        trades = fn(*params)
        tr = [r for dday, r in trades if dday < split_day]
        te = [r for dday, r in trades if dday >= split_day]
        s_tr, s_te = stats(tr), stats(te)
        rows.append(dict(family=family, data=data_label, params=" | ".join(str(p) for p in params if not isinstance(p, (pd.DataFrame, dict))),
                         **{f"tr_{k}": v for k, v in s_tr.items()},
                         **{f"te_{k}": v for k, v in s_te.items()}))
    return pd.DataFrame(rows)


def main():
    spy = load_daily("data/spy_daily.csv")
    qqq = load_daily("data/qqq_daily.csv")
    h1 = load_intraday("data/spy_1h.csv")
    m15 = load_intraday("data/spy_15m.csv")
    days_h = by_day(h1)
    days_15 = by_day(m15)

    D_SPLIT = pd.Timestamp("2024-01-01").date()   # SPY daily: train 2016-23, test 2024-26
    Q_SPLIT = pd.Timestamp("2024-01-01").date()   # QQQ daily: train 2021-23, test 2024-26
    H_SPLIT = pd.Timestamp("2026-02-01").date()   # SPY hourly: train Dec 24-Jan 26, test Feb-Dec 26

    res = []
    for tick, d, split in [("SPY", spy, D_SPLIT), ("QQQ", qqq, Q_SPLIT)]:
        res.append(evaluate("Gap fade/follow (day trade)",
                            [(d, x, m, s) for x in [0.001, 0.0025, 0.005, 0.0075, 0.01]
                             for m in ["fade", "follow"] for s in ["both", "long only"]],
                            dt_gap, split, tick + " daily"))
        res.append(evaluate("Buy after a down day (day trade)",
                            [(d, y) for y in [0.0, 0.005, 0.01, 0.015, 0.02]],
                            dt_after_down, split, tick + " daily"))
        res.append(evaluate("Trend filter, open to close (day trade)",
                            [(d, n, s) for n in [10, 20, 50, 100, 200] for s in ["both", "long only"]],
                            dt_trend, split, tick + " daily"))
        res.append(evaluate("RSI(2) pullback (swing, 1-10 days)",
                            [(d, t, e, tf) for t in [5, 10, 15, 20, 25, 30]
                             for e in ["close>sma5", "rsi2>70", "3 days"] for tf in ["sma200", "none"]],
                            sw_rsi2, split, tick + " daily"))
        res.append(evaluate("Trend following (swing, weeks-months)",
                            [(d, n) for n in [20, 50, 100, 200]], sw_trend, split, tick + " daily"))

    res.append(evaluate("Opening range breakout (day trade)",
                        [(days_h, spy, 1, s, f, t, sd)
                         for s in ["opposite side", "middle", "none"]
                         for f in ["none", "with gap", "with trend"]
                         for t in [None, 1, 2] for sd in ["both", "long only"]],
                        id_orb, H_SPLIT, "SPY 1-hour"))
    res.append(evaluate("Intraday momentum (day trade)",
                        [(days_h, thr, eb) for thr in [0.0, 0.0025, 0.005, 0.01] for eb in [5, 6]],
                        id_momentum, H_SPLIT, "SPY 1-hour"))
    res.append(evaluate("First-hour follow/fade (day trade)",
                        [(days_h, thr, m) for thr in [0.0, 0.0025, 0.005, 0.0075] for m in ["follow", "fade"]],
                        id_first_bar, H_SPLIT, "SPY 1-hour"))
    res.append(evaluate("Prior-day high/low retest (video setup)",
                        [(days_h, s) for s in ["bar", "none"]],
                        id_pd_retest, H_SPLIT, "SPY 1-hour"))

    allres = pd.concat(res, ignore_index=True)
    allres.to_csv("results/research_all_variants.csv", index=False)

    # buy-and-hold / baselines
    base = []
    for tick, d, split in [("SPY", spy, D_SPLIT), ("QQQ", qqq, Q_SPLIT)]:
        for lab, sub in [("train", d[d.day < split]), ("test", d[d.day >= split])]:
            bh = (sub.aclose.iloc[-1] / sub.aclose.iloc[0] - 1) * 100
            o2c = (np.prod(1 + sub.o2c) - 1) * 100
            base.append(dict(ticker=tick, period=lab, start=sub.day.iloc[0], end=sub.day.iloc[-1],
                             buy_hold_pct=bh, every_day_open_to_close_pct=o2c,
                             o2c_up_days_pct=(sub.o2c > 0).mean() * 100))
    base = pd.DataFrame(base)
    base.to_csv("results/research_baselines.csv", index=False)

    # pick the best TRAIN version per family/data (min trades), then show its TEST result
    MIN_TR = {"daily": 30, "1-hour": 20}
    picks = []
    for (fam, data), g in allres.groupby(["family", "data"]):
        mt = MIN_TR["daily" if "daily" in data else "1-hour"]
        g = g[g.tr_trades >= mt]
        if g.empty:
            continue
        best = g.sort_values("tr_total_pct", ascending=False).iloc[0]
        n_pos_tr = (g.tr_total_pct > 0).sum()
        n_both = ((g.tr_total_pct > 0) & (g.te_total_pct > 0)).sum()
        picks.append(dict(family=fam, data=data, best_params=best.params,
                          tr_trades=best.tr_trades, tr_win=best.tr_win_pct, tr_total=best.tr_total_pct,
                          tr_pf=best.tr_pf, te_trades=best.te_trades, te_win=best.te_win_pct,
                          te_total=best.te_total_pct, te_pf=best.te_pf, te_dd=best.te_max_dd_pct,
                          versions=len(g), pos_train=n_pos_tr, pos_both=n_both))
    picks = pd.DataFrame(picks)
    picks.to_csv("results/research_best_per_family.csv", index=False)
    pd.set_option("display.width", 250)
    print(base.round(2).to_string(index=False))
    print()
    print(picks.round(2).to_string(index=False))

    # 15-min sanity check of the ORB on the newest 60 days (all of it is out-of-sample)
    print("\n15-min ORB (first 30 min range) on last ~60 days, a few versions:")
    for s, f, sd in [("opposite side", "none", "both"), ("middle", "none", "both"),
                     ("opposite side", "with trend", "both"), ("middle", "with trend", "long only")]:
        st = stats([r for _, r in id_orb(days_15, spy, 2, s, f, None, sd)])
        print(f"  stop={s:13s} filter={f:10s} sides={sd:9s} ->", {k: round(v, 2) for k, v in st.items()})


if __name__ == "__main__":
    main()
