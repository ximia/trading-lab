"""Earnings dates for the 7 mega caps from SEC EDGAR (8-K filings with Item 2.02 "Results of Operations").

BACKLOG #19 needs past earnings dates. EDGAR is the primary source: every quarterly results release is filed as an
8-K with Item 2.02, stamped with the time EDGAR accepted it. The evening research fetched each company's 8-K list
(atom feed, 100 a page) with the Apify web-fetch tool:

    https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=<cik>&type=8-K&dateb=&owner=include&count=100&output=atom
    (and &start=100 for the second page)

    python -m lab.earnings <saved fetch outputs...> [--extra extra.csv] --out data/events/earnings.csv

Output columns: ticker, filed, accepted (EDGAR time, New York), items, accession, react_day.
react_day = the first regular session that can trade on the news: the same day if EDGAR accepted the 8-K before
9:30 ET, otherwise the next trading day (trading days from data/spy_daily.csv + data/c2 bars).
"""
import argparse
import json
import re
import sys

import pandas as pd

CIKS = {"0000320193": "AAPL", "0000789019": "MSFT", "0001045810": "NVDA", "0001018724": "AMZN",
        "0001652044": "GOOGL", "0001326801": "META", "0001318605": "TSLA"}
NY = "America/New_York"


def parse_feed(text):
    """Rows (one per 8-K that lists Item 2.02) from the text of one EDGAR atom page."""
    m = re.findall(r"\n ([^\n]+) \((\d{10})\)\n", text)
    if not m:
        raise ValueError("no company line")
    ticker = CIKS.get(m[-1][1])
    rows = []
    # each filing block: accession, ..., form type line, ..., "Filed: <date> AccNo: <acc> ...", form desc, accepted
    for block in text.split("urn:tag:sec.gov,2008:accession-number=")[1:]:
        acc = block.split()[0]
        filed = re.search(r"Filed:&lt;/b&gt; (\d{4}-\d{2}-\d{2})", block)
        items = re.findall(r"Item (\d\.\d\d):", block)
        form = re.search(r"\n (8-K[^\n]*?) - ", block)
        acc_t = re.search(r"\n (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[-+]\d{2}:\d{2})\n", block)
        if not (filed and acc_t and form) or "2.02" not in items:
            continue
        if not form.group(1).strip().startswith("8-K") or "Amend" in form.group(1):
            continue
        rows.append(dict(ticker=ticker, filed=filed.group(1),
                         accepted=pd.Timestamp(acc_t.group(1)).tz_convert(NY).strftime("%Y-%m-%d %H:%M"),
                         items=" ".join(items), accession=acc))
    return rows


def trading_days():
    days = set()
    for p in ["data/spy_daily.csv", "data/c2/aapl_daily.csv"]:
        d = pd.read_csv(p)
        days |= set(pd.to_datetime(d.ts, utc=True).dt.tz_convert(NY).dt.date)
    return sorted(days)


def react_day(accepted, days):
    t = pd.Timestamp(accepted)
    d = t.date()
    same = t.hour * 60 + t.minute < 9 * 60 + 30
    for day in days:
        if day > d or (same and day == d):
            return day
    return None


def build(files, extra=None):
    rows = []
    for f in files:
        with open(f) as fh:
            raw = fh.read()
        try:
            text = json.loads(raw)["body"]
        except ValueError:
            text = raw
        rows += parse_feed(text)
    df = pd.DataFrame(rows)
    if extra:
        df = pd.concat([df, pd.read_csv(extra)], ignore_index=True)
    df = df.drop_duplicates("accession").sort_values(["ticker", "accepted"]).reset_index(drop=True)
    days = trading_days()
    df["react_day"] = [react_day(a, days) for a in df.accepted]
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--extra")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = build(a.files, a.extra)
    out.to_csv(a.out, index=False)
    print(out.groupby("ticker").agg(n=("filed", "size"), first=("filed", "min"), last=("filed", "max")))
    sys.exit(0)
