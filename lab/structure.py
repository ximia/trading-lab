"""Market structure snapshot for strategy E's evening research (no AI, no orders).

For each daily-bar CSV (from `python -m lab.data`): last close, day change, 20/50/200-day averages,
recent highs/lows, swing points, RSI(2)/RSI(14), ATR(14) and simple candlestick tags for the last bars.

    python -m lab.structure bars/SPY.csv bars/QQQ.csv ...      # one table per ticker + a summary table
"""
import os
import sys

import numpy as np
import pandas as pd

from lab.data import load_csv


def rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def atr(df, n=14):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def candle_tags(df, i):
    """Plain-word tags for bar i: engulfing, hammer, shooting star, inside day, gaps, big range."""
    o, h, l, c = df.open.iloc[i], df.high.iloc[i], df.low.iloc[i], df.close.iloc[i]
    po, ph, pl, pc = df.open.iloc[i - 1], df.high.iloc[i - 1], df.low.iloc[i - 1], df.close.iloc[i - 1]
    body, rng = abs(c - o), max(h - l, 1e-9)
    upper, lower = h - max(o, c), min(o, c) - l
    tags = []
    if c > o and pc < po and c >= po and o <= pc:
        tags.append("bull engulfing")
    if c < o and pc > po and c <= po and o >= pc:
        tags.append("bear engulfing")
    if lower >= 2 * body and upper <= body and rng > 0:
        tags.append("hammer")
    if upper >= 2 * body and lower <= body and rng > 0:
        tags.append("shooting star")
    if h <= ph and l >= pl:
        tags.append("inside day")
    if o > ph:
        tags.append(f"gap up {100 * (o / pc - 1):.1f}%")
    elif o < pl:
        tags.append(f"gap down {100 * (o / pc - 1):.1f}%")
    a = atr(df.iloc[: i + 1]).iloc[-1]
    if rng > 1.8 * a:
        tags.append("wide range")
    tags.append(f"close at {100 * (c - l) / rng:.0f}% of range")
    return ", ".join(tags)


def swings(df, k=3, last=4):
    """Last swing highs and lows: a bar higher (lower) than the k bars on each side."""
    hs, ls = [], []
    for i in range(k, len(df) - k):
        win = df.iloc[i - k: i + k + 1]
        if df.high.iloc[i] == win.high.max():
            hs.append((df.day.iloc[i], round(df.high.iloc[i], 2)))
        if df.low.iloc[i] == win.low.min():
            ls.append((df.day.iloc[i], round(df.low.iloc[i], 2)))
    return hs[-last:], ls[-last:]


def snapshot(df):
    df = df.reset_index(drop=True)
    c = df.close
    s = {"ticker": df.symbol.iloc[0], "day": df.day.iloc[-1], "close": c.iloc[-1],
         "chg%": 100 * (c.iloc[-1] / c.iloc[-2] - 1), "chg5d%": 100 * (c.iloc[-1] / c.iloc[-6] - 1)}
    for n in (20, 50, 200):
        ma = c.rolling(n).mean()
        s[f"ma{n}"] = ma.iloc[-1]
        s[f"vs{n}%"] = 100 * (c.iloc[-1] / ma.iloc[-1] - 1)
        s[f"ma{n}_slope%"] = 100 * (ma.iloc[-1] / ma.iloc[-11] - 1)   # change over 10 bars
    s["rsi2"], s["rsi14"] = rsi(c, 2).iloc[-1], rsi(c, 14).iloc[-1]
    s["atr14"] = atr(df).iloc[-1]
    s["atr%"] = 100 * s["atr14"] / c.iloc[-1]
    s["hi20"], s["lo20"] = df.high.iloc[-20:].max(), df.low.iloc[-20:].min()
    s["hi52w"], s["lo52w"] = df.high.iloc[-252:].max(), df.low.iloc[-252:].min()
    s["off_hi52w%"] = 100 * (c.iloc[-1] / s["hi52w"] - 1)
    return s


def report(path, bars=5):
    df = load_csv(path)
    if "symbol" not in df.columns:          # data/<ticker>_daily.csv (Alpaca refresh) has no symbol column
        df["symbol"] = os.path.basename(path).split("_")[0].split(".")[0].upper()
    s = snapshot(df)
    hs, ls = swings(df)
    out = [f"## {s['ticker']} {s['day']}: close {s['close']:.2f} ({s['chg%']:+.2f}% day, {s['chg5d%']:+.2f}% 5d)",
           f"MA20 {s['ma20']:.2f} ({s['vs20%']:+.1f}%, slope {s['ma20_slope%']:+.1f}%/10d) | "
           f"MA50 {s['ma50']:.2f} ({s['vs50%']:+.1f}%, {s['ma50_slope%']:+.1f}%) | "
           f"MA200 {s['ma200']:.2f} ({s['vs200%']:+.1f}%, {s['ma200_slope%']:+.1f}%)",
           f"RSI2 {s['rsi2']:.1f} RSI14 {s['rsi14']:.1f} ATR14 {s['atr14']:.2f} ({s['atr%']:.1f}%) | "
           f"20d {s['lo20']:.2f}-{s['hi20']:.2f} | 52w {s['lo52w']:.2f}-{s['hi52w']:.2f} ({s['off_hi52w%']:+.1f}% off high)",
           "swing highs: " + ", ".join(f"{d} {p}" for d, p in hs),
           "swing lows:  " + ", ".join(f"{d} {p}" for d, p in ls),
           "| day | open | high | low | close | candle |", "| --- | --- | --- | --- | --- | --- |"]
    for i in range(len(df) - bars, len(df)):
        r = df.iloc[i]
        out.append(f"| {r.day} | {r.open:.2f} | {r.high:.2f} | {r.low:.2f} | {r.close:.2f} | {candle_tags(df, i)} |")
    return s, "\n".join(out)


if __name__ == "__main__":
    rows = []
    for p in sys.argv[1:]:
        s, text = report(p)
        rows.append(s)
        print(text, "\n")
    t = pd.DataFrame(rows).set_index("ticker")
    cols = ["close", "chg%", "chg5d%", "vs20%", "vs50%", "vs200%", "ma200_slope%", "rsi2", "rsi14", "atr%", "off_hi52w%"]
    print(t[cols].round(2).to_markdown())
