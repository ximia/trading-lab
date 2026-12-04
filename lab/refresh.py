"""Nightly refresh of the research history files in data/ (GitHub Actions, after the close).

Same source and format as the existing files (Yahoo Finance chart data, see lab/data.py).
Each file is fully re-downloaded so dividend-adjusted closes stay consistent, and only replaced
if the new download looks complete and agrees with the old one; otherwise the old file stays
and the problem is reported. These files are for research only: the trader pulls LIVE prices
from Alpaca at the moment it trades.

    python -m lab.refresh
"""
import io
import os
import sys
import time

import pandas as pd
import requests

from lab.data import load_csv, load_yahoo

FILES = [  # symbol, interval, days of history, file
    ("SPY", "1d", 3660, "data/spy_daily.csv"),
    ("QQQ", "1d", 3660, "data/qqq_daily.csv"),
    ("IWM", "1d", 3660, "data/iwm_daily.csv"),
    ("DIA", "1d", 3660, "data/dia_daily.csv"),
    ("^VIX", "1d", 3660, "data/vix_daily.csv"),
    ("SPY", "1h", 729, "data/spy_1h.csv"),
    ("SPY", "15m", 59, "data/spy_15m.csv"),
]
HOSTS = ["https://query1.finance.yahoo.com", "https://query2.finance.yahoo.com"]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


def fetch_yahoo(symbol, interval, days):
    end = int(time.time())
    start = end - days * 86400
    last = None
    for host in HOSTS:
        for attempt in range(2):
            try:
                r = requests.get(f"{host}/v8/finance/chart/{symbol}", headers=UA, timeout=30,
                                 params={"period1": start, "period2": end, "interval": interval,
                                         "includePrePost": "false", "events": "div,splits"})
                if r.status_code == 200:
                    return load_yahoo(r.text)
                last = f"HTTP {r.status_code}"
            except (requests.RequestException, ValueError) as e:
                last = f"{type(e).__name__}: {e}"
            time.sleep(3)
    raise RuntimeError(f"Yahoo {symbol} {interval}: {last}")


def check_new(old, new, interval):
    """Return a reason the new download should NOT replace the old file, or ''."""
    if new.close.isna().any():
        return "missing closes"
    if len(old) and len(new) < 0.9 * len(old):
        return f"only {len(new)} rows vs {len(old)} before"
    if len(old) and new.ts.iloc[-1] < old.ts.iloc[-1]:
        return f"ends {new.ts.iloc[-1]} before the old file ({old.ts.iloc[-1]})"
    both = old[["ts", "close"]].merge(new[["ts", "close"]], on="ts", suffixes=("_old", "_new")).tail(40)
    if len(both):
        diff = ((both.close_new / both.close_old) - 1).abs().median()
        if diff > 0.01:
            return f"closes differ from the old file by {diff:.1%} (median of the last 40 shared bars)"
    return ""


def refresh(files=FILES, fetch=fetch_yahoo, now=None):
    now_ny = (now or pd.Timestamp.now(tz="UTC")).tz_convert("America/New_York")
    rows, problems = [], []
    for sym, iv, days, path in files:
        try:
            old = load_csv(path) if os.path.exists(path) else pd.DataFrame(columns=["ts", "close"])
            header = list(pd.read_csv(path, nrows=0).columns) if os.path.exists(path) else \
                ["open", "high", "low", "close", "volume", "adjclose", "ts"]
            new = fetch(sym, iv, days)
            if iv == "1d" and now_ny.hour < 17:              # drop a bar for a day still trading
                new = new[new.day < now_ny.date()]
                if len(old):
                    old = old[old.day < now_ny.date()]
            why = check_new(old, new, iv)
            if why:
                problems.append(f"{path}: kept the old file ({why})")
                rows.append((path, "KEPT OLD", why))
                continue
            buf = io.StringIO()
            new[[c for c in header if c in new.columns]].to_csv(buf, index=False)
            with open(path, "w") as f:
                f.write(buf.getvalue())
            rows.append((path, "OK", f"{len(new)} bars, last {new.ts.iloc[-1]}"))
        except Exception as e:
            problems.append(f"{path}: {e}")
            rows.append((path, "FAILED", str(e)[:200]))
    return rows, problems


def main():
    from lab import notify
    rows, problems = refresh()
    md = ["# Data refresh", "", "| File | Result | Detail |", "| --- | --- | --- |"]
    md += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    notify.summary("\n".join(md))
    if problems:
        notify.push("Lab data refresh: problem", "\n".join(problems)[:1500], priority="default", tags=["warning"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
