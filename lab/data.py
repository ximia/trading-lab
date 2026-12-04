"""Price data helpers.

Prices come from Yahoo Finance's chart endpoint:
    https://query1.finance.yahoo.com/v8/finance/chart/<SYMBOL>?period1=<unix>&period2=<unix>&interval=1d
    (intervals: 1d for years of history, 1h for up to ~730 days, 15m for ~60 days)

In Claude's cloud sessions the shell has no internet, so fetch that URL with the Apify
"apify--web-fetch" tool (formats=["text"], unwrap=true). Big results get saved to a file;
pass that file (or any raw Yahoo JSON) to `load_yahoo`. Keep each request under ~5 years of
daily bars or ~1 year of hourly bars, or the response gets cut off.

    python -m lab.data <saved_tool_output_or_json> <out.csv>     # convert to CSV
"""
import json
import sys

import pandas as pd

NY = "America/New_York"


def _find_chart(obj):
    """Dig the Yahoo 'chart' payload out of whatever wrapper it arrived in."""
    if isinstance(obj, list):                       # tool-result file: [{"type":"text","text":...}]
        for item in obj:
            found = _find_chart(item.get("text") if isinstance(item, dict) else item)
            if found is not None:
                return found
        return None
    if isinstance(obj, str):
        try:
            return _find_chart(json.loads(obj))
        except (json.JSONDecodeError, TypeError):
            return None
    if isinstance(obj, dict):
        if "chart" in obj:
            return obj["chart"]
        if "body" in obj:                           # Apify web-fetch wrapper
            if "nextStep" in obj and "over the" in str(obj.get("nextStep")):
                raise ValueError("Response was cut off at the size limit: request a shorter date range.")
            return _find_chart(obj["body"])
    return None


def load_yahoo(path_or_text):
    """Return a DataFrame: ts (New York time), day, open, high, low, close, volume, adjclose, symbol."""
    try:
        with open(path_or_text) as f:
            raw = f.read()
    except (OSError, ValueError):
        raw = path_or_text
    chart = _find_chart(raw)
    if chart is None or not chart.get("result"):
        raise ValueError(f"No Yahoo chart data found (error: {chart.get('error') if chart else 'none'})")
    r = chart["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"t": r["timestamp"], "open": q["open"], "high": q["high"], "low": q["low"],
                       "close": q["close"], "volume": q["volume"]})
    adj = r["indicators"].get("adjclose")
    df["adjclose"] = adj[0]["adjclose"] if adj else df["close"]
    df["ts"] = pd.to_datetime(df.t, unit="s", utc=True).dt.tz_convert(NY)
    df["day"] = df.ts.dt.date
    df["symbol"] = r["meta"]["symbol"]
    return df.drop(columns=["t"]).dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)


def load_csv(path):
    """Load a CSV written by this module (or the repo's data/ folder)."""
    df = pd.read_csv(path)
    df["ts"] = pd.to_datetime(df.ts, utc=True).dt.tz_convert(NY)
    df["day"] = df.ts.dt.date
    if "adjclose" not in df:
        df["adjclose"] = df["close"]
    return df


def merge(*frames):
    """Combine overlapping downloads into one clean, sorted frame."""
    df = pd.concat(frames).drop_duplicates("ts").sort_values("ts")
    return df.reset_index(drop=True)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    d = load_yahoo(src)
    d.drop(columns=["day"]).to_csv(out, index=False)
    print(f"{d.symbol.iloc[0]}: {len(d)} bars, {d.ts.iloc[0]} to {d.ts.iloc[-1]} -> {out}")
