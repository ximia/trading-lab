"""Offline checks for the earnings dates parser (lab/earnings.py) and the #19 filter windows (lab/earnings_filter.py)."""
from datetime import date

import pandas as pd

from lab.earnings import parse_feed, react_day
from lab.earnings_filter import hit, planned_last

FEED = """webmaster@sec.gov
 Apple Inc.
 0001140361-26-042798
 2026-11-09
 8-K
 urn:tag:sec.gov,2008:accession-number=0001140361-26-042798
 &lt;b&gt;Filed:&lt;/b&gt; 2026-11-09 &lt;b&gt;AccNo:&lt;/b&gt; 0001140361-26-042798&lt;br&gt;Item 8.01: Other Events&lt;br&gt;Item 9.01: Financial Statements and Exhibits
 8-K - Current report
 2026-11-09T16:30:40-05:00
 urn:tag:sec.gov,2008:accession-number=0000320193-26-000024
 &lt;b&gt;Filed:&lt;/b&gt; 2026-11-02 &lt;b&gt;AccNo:&lt;/b&gt; 0000320193-26-000024&lt;br&gt;Item 2.02: Results of Operations and Financial Condition&lt;br&gt;Item 9.01: Financial Statements and Exhibits
 8-K - Current report
 2026-11-02T16:30:23-05:00
 urn:tag:sec.gov,2008:accession-number=0000320193-26-000009
 &lt;b&gt;Filed:&lt;/b&gt; 2026-07-30 &lt;b&gt;AccNo:&lt;/b&gt; 0000320193-26-000009&lt;br&gt;Item 2.02: Results of Operations and Financial Condition
 8-K/A [Amend] - Current report
 2026-07-30T16:31:00-04:00
 https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000320193
 Apple Inc. (0000320193)
 2026-12-08T19:47:25-05:00"""


def test_parse_feed_keeps_item_202_only():
    rows = parse_feed(FEED)
    assert len(rows) == 1                          # 8.01 report and the amendment are dropped
    r = rows[0]
    assert r["ticker"] == "AAPL" and r["filed"] == "2026-11-02" and r["accepted"] == "2026-11-02 16:30"
    assert r["items"] == "2.02 9.01"


def test_react_day_before_and_after_the_open():
    days = [d for d in pd.bdate_range("2026-10-26", "2026-11-06").date]
    assert react_day("2026-11-02 16:30", days) == date(2026, 11, 3)     # after the close -> next session
    assert react_day("2026-11-02 08:00", days) == date(2026, 11, 2)     # before the open -> same session
    assert react_day("2026-11-06 16:05", days) is None                  # no later day in the list


def test_hit_windows():
    days = [d for d in pd.bdate_range("2026-11-02", "2026-11-27").date]
    entry = date(2026, 11, 3)
    assert hit([date(2026, 11, 3)], days, entry, n=5) is False         # priced in before entry
    assert hit([date(2026, 11, 4)], days, entry, n=1) is True
    assert hit([date(2026, 11, 10)], days, entry, n=5) is True          # 5th trading day after entry
    assert hit([date(2026, 11, 11)], days, entry, n=5) is False
    last = planned_last(days, entry, expiration=date(2026, 11, 13))     # 2 trading days before expiry
    assert last == date(2026, 11, 11)
    assert hit([date(2026, 11, 12)], days, entry, last=last) is False
