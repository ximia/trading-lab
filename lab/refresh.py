"""Nightly refresh of the research history files in data/ (GitHub Actions, after the close).

Same source and format as the existing files (Yahoo Finance chart data, see lab/data.py). Yahoo refuses
GitHub's runners (HTTP 429), so the daily stock files fall back to Alpaca daily bars in the same format.
Each file is fully re-downloaded so dividend-adjusted closes stay consistent, and only replaced
if the new download looks complete and agrees with the old one; otherwise the old file stays
and the problem is reported. Daily files keep their rows older than the download window (since
Dec 30, 2026), so their start no longer creeps forward one day a night. These files are for
research only: the trader pulls LIVE prices from Alpaca at the moment it trades.

    python -m lab.refresh
"""
import io
import os
import sys
import time

import pandas as pd
import requests

from lab.data import NY, load_csv, load_yahoo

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


def fetch_alpaca_daily(symbol, days, client=None):
    """Daily bars from Alpaca (all-exchange SIP) in the same shape as the Yahoo files: split-adjusted
    open/high/low/close, dividend-adjusted adjclose, each bar stamped 09:30 New York like Yahoo's."""
    if client is None:
        from lab.broker import Alpaca
        client = Alpaca()
    raw = client.daily_bars(symbol, days=days, adjustment="split")
    adj = client.daily_bars(symbol, days=days, adjustment="all")
    df = raw.drop(columns=["adjclose"]).merge(
        adj[["day", "close"]].rename(columns={"close": "adjclose"}), on="day", how="left")
    df["adjclose"] = df["adjclose"].fillna(df["close"])
    df["ts"] = pd.to_datetime(df["day"].astype(str)).dt.tz_localize(NY) + pd.Timedelta(hours=9, minutes=30)
    return df.sort_values("ts").reset_index(drop=True)


def fetch(symbol, interval, days, alpaca=fetch_alpaca_daily):
    """Yahoo first (the files' original source). Yahoo answers GitHub's runners with HTTP 429 (every run
    Dec 7-8, 2026), so daily stock files fall back to Alpaca. ^VIX and the intraday files have no fallback."""
    try:
        return fetch_yahoo(symbol, interval, days)
    except RuntimeError as e:
        if interval != "1d" or symbol.startswith("^"):
            raise
        try:
            df = alpaca(symbol, days)
        except Exception as e2:                    # noqa: BLE001 - report both failures
            raise RuntimeError(f"{e}; Alpaca fallback: {e2}") from None
        df.attrs["source"] = "Alpaca (Yahoo refused)"
        return df


def check_new(old, new, interval, days=None):
    """Return a reason the new download should NOT replace the old file, or ''.
    The row count is compared with the old rows inside the same look-back window (daily files now keep
    rows older than the window, see keep_old_start)."""
    if new.close.isna().any():
        return "missing closes"
    win = old
    if days and len(old):
        win = old[old.ts >= old.ts.iloc[-1] - pd.Timedelta(days=days)]
    if len(win) and len(new) < 0.9 * len(win):
        return f"only {len(new)} rows vs {len(win)} before"
    if len(old) and new.ts.iloc[-1] < old.ts.iloc[-1]:
        return f"ends {new.ts.iloc[-1]} before the old file ({old.ts.iloc[-1]})"
    both = old[["ts", "close"]].merge(new[["ts", "close"]], on="ts", suffixes=("_old", "_new")).tail(40)
    if len(both):
        diff = ((both.close_new / both.close_old) - 1).abs().median()
        if diff > 0.01:
            return f"closes differ from the old file by {diff:.1%} (median of the last 40 shared bars)"
    return ""


def keep_old_start(old, new):
    """Daily files keep their oldest rows. The download is a rolling 3,660 days, so replacing the whole file
    dropped one day from its start every night and silently widened the hole between data/old/*_2006_2016.csv
    (ends Dec 2 2016; DIA Dec 8) and data/*_daily.csv: Dec 5-14 2016 on Dec 22, Dec 5-21 by Dec 30 (auditor
    Dec 30). Rows of the old file before the download's first day are put back in front, their adjclose
    rescaled by the ratio on the download's first day so the adjusted series stays continuous."""
    if not len(old) or not len(new):
        return new
    first = new.day.iloc[0]
    head = old[old.day < first]
    shared = old[old.day == first]
    if head.empty or shared.empty or not float(shared.adjclose.iloc[0]):
        return new
    head = head.copy()
    head["adjclose"] = head.adjclose * (float(new.adjclose.iloc[0]) / float(shared.adjclose.iloc[0]))
    return pd.concat([head, new], ignore_index=True)


def refresh(files=FILES, fetch=fetch, now=None):
    now_ny = (now or pd.Timestamp.now(tz="UTC")).tz_convert("America/New_York")
    rows, problems = [], []
    for sym, iv, days, path in files:
        try:
            old = load_csv(path) if os.path.exists(path) else pd.DataFrame(columns=["ts", "close"])
            header = list(pd.read_csv(path, nrows=0).columns) if os.path.exists(path) else \
                ["open", "high", "low", "close", "volume", "adjclose", "ts"]
            new = fetch(sym, iv, days)
            source = new.attrs.get("source", "")
            if iv == "1d" and now_ny.hour < 17:              # drop a bar for a day still trading
                new = new[new.day < now_ny.date()]
                if len(old):
                    old = old[old.day < now_ny.date()]
            why = check_new(old, new, iv, days)
            if why:
                problems.append(f"{path}: kept the old file ({why})")
                rows.append((path, "KEPT OLD", why))
                continue
            if iv == "1d":
                new = keep_old_start(old, new)
            buf = io.StringIO()
            new[[c for c in header if c in new.columns]].to_csv(buf, index=False)
            with open(path, "w") as f:
                f.write(buf.getvalue())
            rows.append((path, "OK", f"{len(new)} bars, last {new.ts.iloc[-1]}" + (f", from {source}" if source else "")))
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
    # a run that refreshed nothing at all shows as failed in GitHub Actions (it used to look green)
    return 1 if rows and all(r[1] == "FAILED" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
