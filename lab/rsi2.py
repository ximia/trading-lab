"""RSI(2) dip-buy strategy: live signal state, forward-test trades, and option strike picking.

Two versions (--version classic | loose).
LOOSE: ENTRY near the close when RSI(2) < 25 (no trend filter); EXIT at the close 3 trading days later.
Classic rules (the version that passed testing on SPY, QQQ, IWM and DIA):
  ENTRY  near the close when RSI(2) < 10 AND the close is above its 200-day average
  EXIT   at the close on the first day the close is above its 5-day average,
         or after 10 trading days, whichever comes first
RSI(2) uses Wilder smoothing (alpha = 1/2) on dividend-adjusted closes.

Commands
  python -m lab.rsi2 state  --csv data/spy_daily.csv [--price 735.20] [--start 2026-12-07]
      Uses completed daily bars plus, if given, today's live price as a provisional close.
      Prints JSON: today's RSI(2), averages, entry/exit signals, and the rule-based
      position path since --start (the forward test).
  python -m lab.rsi2 strike --price 735.2 --vix 18.5 --dte 14 --delta 0.30 --kind put
      Strike (whole dollars) whose Black-Scholes delta is closest to --delta, using the VIX
      as the volatility. Use it when the broker's option chain has no greeks.
"""
import argparse
import json
from math import erf, exp, log, sqrt
from statistics import NormalDist

import numpy as np
import pandas as pd

from lab.data import load_csv

ENTRY_RSI, MAX_HOLD = 10, 10

VERSIONS = {
    # classic: passed every test on SPY, QQQ, IWM, DIA (~8-12 signals a year per ticker)
    "classic": dict(entry=10, trend=True, exit="sma5"),
    # loose: RSI(2) < 25, no trend filter, sell after 3 trading days (~25 signals a year per ticker)
    "loose": dict(entry=25, trend=False, exit="days3"),
    # wild: strategy D's dip part. RSI(2) < 30, no trend filter, sell after 3 trading days.
    # Dec 4 study (results/2026-12-04-wild-d.md): profitable on unseen 2024-2026 data on SPY, QQQ, IWM, DIA.
    "wild": dict(entry=30, trend=False, exit="days3"),
}


def indicators(d):
    d = d.copy()
    c = d["adjclose"]
    delta = c.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    d["rsi2"] = 100 - 100 / (1 + up / dn)
    d["sma5"] = c.rolling(5).mean()
    d["sma200"] = c.rolling(200).mean()
    return d


def with_live_price(d, price, today):
    """Append today's live price as a provisional bar (replacing any partial bar for today).

    adjclose is measured against the newest bar in the file, so a live price newer than the file is
    already on that scale (factor 1.0), even on an ex-dividend day when every older close was lowered.
    Replaying an old day: use that day's own factor (dividends that went ex after it)."""
    rest = d[d.day >= today]
    factor = float(rest.adjclose.iloc[0] / rest.close.iloc[0]) if len(rest) else 1.0
    d = d[d.day < today].copy()
    row = {"ts": pd.Timestamp(today).tz_localize("America/New_York"), "day": today,
           "open": price, "high": price, "low": price, "close": price, "adjclose": price * factor}
    return pd.concat([d, pd.DataFrame([row])], ignore_index=True)


def _exit_now(r, held, v):
    if v["exit"] == "days3":
        return held >= 3, "held 3 days"
    if r.adjclose > r.sma5:
        return True, "close above 5-day avg"
    return held >= MAX_HOLD, "10-day limit"


def rule_path(d, start, version="classic"):
    """Walk the rules from `start` and return the trades and any open position."""
    v = VERSIONS[version]
    trades, pos = [], None
    for i in range(len(d)):
        r = d.iloc[i]
        if r.day < start or (v["trend"] and np.isnan(r.sma200)):
            continue
        if pos is None:
            if r.rsi2 < v["entry"] and (not v["trend"] or r.adjclose > r.sma200):
                pos = {"entry_day": str(r.day), "entry": round(float(r.adjclose), 2), "i": i}
        else:
            held = i - pos["i"]
            done, why = _exit_now(r, held, v)
            if done:
                trades.append({**{k: v2 for k, v2 in pos.items() if k != "i"}, "exit_day": str(r.day),
                               "exit": round(float(r.adjclose), 2),
                               "return_pct": round((r.adjclose / pos["entry"] - 1) * 100, 2), "reason": why})
                pos = None
    open_pos = None
    if pos is not None:
        open_pos = {k: v for k, v in pos.items() if k != "i"}
        open_pos["days_held"] = len(d) - 1 - pos["i"]
    return trades, open_pos


def state(csv, price=None, start=None, today=None, version="classic"):
    return state_from_df(load_csv(csv), price, start, today, version, label=csv)


def state_from_df(d, price=None, start=None, today=None, version="classic", label="?"):
    """Same as state(), from a DataFrame with ts/day/open/high/low/close/adjclose columns.
    Used by the GitHub Actions scripts, which load bars straight from Alpaca."""
    today = today or pd.Timestamp.now(tz="America/New_York").date()
    d = with_live_price(d, price, today) if price else d[d.day < today].reset_index(drop=True)
    d = indicators(d)
    last = d.iloc[-1]
    start = pd.Timestamp(start).date() if start else d.day.iloc[-60]
    v = VERSIONS[version]
    trades, open_pos = rule_path(d, start, version)
    today_s = str(last.day)
    # rule_path already acts on today's (provisional) bar: an entry today shows up as an open
    # position dated today, an exit today as a closed trade dated today.
    entry_signal = bool(open_pos is not None and open_pos["entry_day"] == today_s)
    exit_signal = any(t["exit_day"] == today_s for t in trades)
    return {
        "version": version,
        "symbol": str(d["symbol"].dropna().iloc[0]) if "symbol" in d else label,
        "as_of": str(last.day), "price_used": round(float(last.close), 2),
        "provisional_live_price": bool(price),
        "rsi2": round(float(last.rsi2), 2), "sma5": round(float(last.sma5), 2), "sma200": round(float(last.sma200), 2),
        "above_200day": bool(last.adjclose > last.sma200),
        "entry_signal_today": entry_signal,
        "rule_position_open": open_pos is not None, "open_position": open_pos,
        "exit_signal_today": exit_signal,
        "forward_test_start": str(start), "closed_trades": trades,
    }


# ---------------------------------------------------------------- option helpers (Black-Scholes)
def _ncdf(x):
    return 0.5 * (1 + erf(x / sqrt(2)))


def bs_call(S, K, T, vol, r=0.04, q=0.013):
    if T <= 1e-6:
        return max(S - K, 0.0)
    d1 = (log(S / K) + (r - q + vol * vol / 2) * T) / (vol * sqrt(T))
    return S * exp(-q * T) * _ncdf(d1) - K * exp(-r * T) * _ncdf(d1 - vol * sqrt(T))


def bs_put(S, K, T, vol, r=0.04, q=0.013):
    if T <= 1e-6:
        return max(K - S, 0.0)
    return bs_call(S, K, T, vol, r, q) - S * exp(-q * T) + K * exp(-r * T)


def strike_for_delta(S, T, vol, call_delta, r=0.04, q=0.013):
    d1 = NormalDist().inv_cdf(call_delta / exp(-q * T))
    return round(S * exp(-(d1 * vol * sqrt(T) - (r - q + vol * vol / 2) * T)))


def pick_strike(price, vix, dte, delta, kind):
    T, vol = dte / 365, vix / 100
    call_delta = delta if kind == "call" else exp(-0.013 * T) - delta
    return strike_for_delta(price, T, vol, call_delta)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("state")
    s1.add_argument("--csv", required=True)
    s1.add_argument("--price", type=float)
    s1.add_argument("--start")
    s1.add_argument("--version", choices=list(VERSIONS), default="classic")
    s2 = sub.add_parser("strike")
    for a in ["price", "vix", "delta"]:
        s2.add_argument(f"--{a}", type=float, required=True)
    s2.add_argument("--dte", type=int, required=True)
    s2.add_argument("--kind", choices=["call", "put"], required=True)
    a = ap.parse_args()
    if a.cmd == "state":
        print(json.dumps(state(a.csv, a.price, a.start, version=a.version), indent=2))
    else:
        print(pick_strike(a.price, a.vix, a.dte, a.delta, a.kind))
