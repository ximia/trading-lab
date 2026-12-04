"""Morning numbers pushed to C's phone before the open (GitHub Actions, no AI).

Levels for SPY/QQQ/IWM, the VIX, RSI(2) and the closing prices that would trigger a signal
today, the lab's open spreads with their exit prices, and the trader's last run.

    python -m lab.morning
"""
import json
import os
import sys
from datetime import timedelta

import pandas as pd

from lab import config as C, notify
from lab.broker import Alpaca, BrokerError
from lab.positions import legs_text, spread_book
from lab.rsi2 import MAX_HOLD, indicators, state_from_df, with_live_price

NY, PT = "America/New_York", "America/Los_Angeles"


def last_row(bars, price, today):
    return indicators(with_live_price(bars, price, today)).iloc[-1]


def boundary(pred, lo, hi, steps=40):
    """Lowest price where pred(price) turns True (pred False at lo, True at hi)."""
    if pred(lo) or not pred(hi):
        return None
    for _ in range(steps):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if pred(mid) else (mid, hi)
    return hi


def triggers(bars, today):
    """Closing prices today that would fire each signal (raw prices, like a quote)."""
    c = float(bars.close.iloc[-1])
    lo, hi = c * 0.5, c * 1.5
    rsi_at = lambda p: last_row(bars, p, today).rsi2
    loose = boundary(lambda p: rsi_at(p) >= 25, lo, hi)
    rsi10 = boundary(lambda p: rsi_at(p) >= 10, lo, hi)
    above = boundary(lambda p: (lambda r: r.adjclose > r.sma200)(last_row(bars, p, today)), lo, hi)
    classic = None
    if rsi10 is not None and above is not None and rsi10 > above:
        classic = (above, rsi10)                 # needs a close between these two
    exit5 = boundary(lambda p: (lambda r: r.adjclose > r.sma5)(last_row(bars, p, today)), lo, hi)
    return {"loose_below": loose, "classic_range": classic, "rsi10_below": rsi10, "above200_from": above,
            "classic_exit_above": exit5}


def fetch_vix():
    try:
        from lab.refresh import fetch_yahoo
        d = fetch_yahoo("^VIX", "1d", 7)
        return float(d.close.iloc[-1])
    except Exception:
        return None


def build(b, repo="."):
    clock = b.clock()
    today = pd.Timestamp(clock["timestamp"]).tz_convert(NY).date()
    cal = [pd.Timestamp(c["date"]).date() for c in b.calendar(today - timedelta(days=10), today)]
    if today not in cal:
        return None, None                                # market closed today: no push
    prev_day = max(d for d in cal if d < today)
    lines = [f"Morning numbers - {today:%a %b %d}"]
    sigs = {}
    for t in C.TICKER_ORDER:
        try:
            bars = b.daily_bars(t)
            bars = bars[bars.day < today].reset_index(drop=True)
            now = b.latest_price(t)
        except BrokerError as e:
            lines.append(f"{t}: data error ({str(e)[:60]})")
            continue
        y = bars.iloc[-1]
        lines.append(f"{t} close {y.close:.2f}  H {y.high:.2f}  L {y.low:.2f}  last {now:.2f}")
        d = indicators(bars).iloc[-1]
        sigs[t] = (bars, d, triggers(bars, today))
    vix = fetch_vix()
    lines.append(f"VIX {vix:.2f}" if vix else "VIX n/a")

    lines += ["", "RSI(2) watch (signal if today's close is...)"]
    for t, (bars, d, tr) in sigs.items():
        lines.append(f"{t} RSI {d.rsi2:.0f}, {'above' if d.adjclose > d.sma200 else 'below'} 200d avg")
        if tr["classic_range"]:
            lo, hi = tr["classic_range"]
            lines.append(f"  classic: {lo:.2f} to {hi:.2f}")
        else:
            why = f"needs RSI<10 (<= {tr['rsi10_below']:.2f}) and above 200d (> {tr['above200_from']:.2f})" \
                if tr["rsi10_below"] and tr["above200_from"] else "n/a"
            lines.append(f"  classic: can't fire ({why})")
        if t in ("SPY", "QQQ"):
            lines.append(f"  loose (B): <= {tr['loose_below']:.2f}" if tr["loose_below"] else "  loose: n/a")

    lines += ["", "Open lab spreads"]
    try:
        book = spread_book(b.orders(after=C.ORDERS_SINCE))
    except BrokerError as e:
        book = {"open": [], "closed": []}
        lines.append(f"(could not read orders: {str(e)[:60]})")
    order = {s["key"]: i for i, s in enumerate(sorted(C.STRATEGIES, key=lambda s: s["key"]))}
    for sp in sorted(book["open"], key=lambda x: (order[C.TAG_TO_STRATEGY[x["tag"]]["key"]], x["ticker"])):
        s = C.TAG_TO_STRATEGY[sp["tag"]]
        hint = ""
        if sp["ticker"] in sigs:
            bars = sigs[sp["ticker"]][0]
            st = state_from_df(bars, None, C.START, today, s["version"], sp["ticker"])
            held = (st["open_position"] or {}).get("days_held", -1) + 1      # counting today
            limit = 3 if s["version"] == "loose" else MAX_HOLD
            if st["open_position"] and held >= limit:
                hint = ", exits at today's close (time limit)"
            elif s["version"] == "classic":
                ex = sigs[sp["ticker"]][2]["classic_exit_above"]
                hint = f", exits if close > {ex:.2f}" if ex else ""
            elif st["open_position"]:
                hint = f", exits in {limit - held} trading day(s)"
        risk = f"risk ${sp['risk_usd']:.0f}" if sp["risk_usd"] is not None else ""
        lines.append(f"{s['key']} {sp['tag']} {sp['ticker']} {legs_text(sp)} {risk}{hint}")
    if not book["open"]:
        lines.append("none")

    lines.append("")
    try:
        with open(os.path.join(repo, "runs", "last_trader.json")) as f:
            last = json.load(f)
        missed = pd.Timestamp(last["date"]).date() < prev_day
        lines.append(f"Trader last ran {last['date']} ({last['mode']}): {last['actions']} actions, "
                     f"worst problem: {last['worst']}" + (f"  MISSED {prev_day}!" if missed else ""))
    except (OSError, ValueError, KeyError):
        lines.append("Trader: no runs yet")
    lines.append("Paper trading only.")
    return f"Morning numbers {today:%a %b %d}", "\n".join(lines)


def main():
    b = Alpaca()
    b.assert_paper()
    title, text = build(b)
    if title is None:
        print("Market closed today: no morning numbers.")
        return 0
    notify.summary("```\n" + text + "\n```")
    notify.push(title, text, priority="low")
    return 0


if __name__ == "__main__":
    sys.exit(main())
