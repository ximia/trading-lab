"""RSI(2) dip-buy strategy: live signal state, forward-test trades, and option strike picking.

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
    """Append today's live price as a provisional bar (replacing any partial bar for today)."""
    d = d[d.day < today].copy()
    factor = d.adjclose.iloc[-1] / d.close.iloc[-1]          # 1.0 unless a dividend went ex since
    row = {"ts": pd.Timestamp(today).tz_localize("America/New_York"), "day": today,
           "open": price, "high": price, "low": price, "close": price, "adjclose": price * factor}
    return pd.concat([d, pd.DataFrame([row])], ignore_index=True)


def rule_path(d, start):
    """Walk the rules from `start` and return the trades and any open position."""
    trades, pos = [], None
    for i in range(len(d)):
        r = d.iloc[i]
        if r.day < start or np.isnan(r.sma200):
            continue
        if pos is None:
            if r.rsi2 < ENTRY_RSI and r.adjclose > r.sma200:
                pos = {"entry_day": str(r.day), "entry": round(float(r.adjclose), 2), "i": i}
        else:
            held = i - pos["i"]
            if r.adjclose > r.sma5 or held >= MAX_HOLD:
                trades.append({**{k: v for k, v in pos.items() if k != "i"}, "exit_day": str(r.day),
                               "exit": round(float(r.adjclose), 2),
                               "return_pct": round((r.adjclose / pos["entry"] - 1) * 100, 2),
                               "reason": "close above 5-day avg" if r.adjclose > r.sma5 else "10-day limit"})
                pos = None
    open_pos = None
    if pos is not None:
        open_pos = {k: v for k, v in pos.items() if k != "i"}
        open_pos["days_held"] = len(d) - 1 - pos["i"]
    return trades, open_pos


def state(csv, price=None, start=None, today=None):
    d = load_csv(csv)
    today = today or pd.Timestamp.now(tz="America/New_York").date()
    d = with_live_price(d, price, today) if price else d[d.day < today].reset_index(drop=True)
    d = indicators(d)
    last = d.iloc[-1]
    start = pd.Timestamp(start).date() if start else d.day.iloc[-60]
    trades, open_pos = rule_path(d, start)
    entry_signal = bool(last.rsi2 < ENTRY_RSI and last.adjclose > last.sma200)
    exit_signal = bool(open_pos is not None and (last.adjclose > last.sma5 or open_pos["days_held"] >= MAX_HOLD))
    return {
        "symbol": str(d["symbol"].dropna().iloc[0]) if "symbol" in d else csv,
        "as_of": str(last.day), "price_used": round(float(last.close), 2),
        "provisional_live_price": bool(price),
        "rsi2": round(float(last.rsi2), 2), "sma5": round(float(last.sma5), 2), "sma200": round(float(last.sma200), 2),
        "above_200day": bool(last.adjclose > last.sma200),
        "entry_signal_today": entry_signal and open_pos is None,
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
    s2 = sub.add_parser("strike")
    for a in ["price", "vix", "delta"]:
        s2.add_argument(f"--{a}", type=float, required=True)
    s2.add_argument("--dte", type=int, required=True)
    s2.add_argument("--kind", choices=["call", "put"], required=True)
    a = ap.parse_args()
    if a.cmd == "state":
        print(json.dumps(state(a.csv, a.price, a.start), indent=2))
    else:
        print(pick_strike(a.price, a.vix, a.dte, a.delta, a.kind))
