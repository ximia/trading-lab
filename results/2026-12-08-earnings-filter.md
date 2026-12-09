# #19: C's rules on single stocks with an earnings filter: FAIL

Evening research, Tue Dec 8, 2026. Code: `lab/earnings.py` (earnings dates), `lab/earnings_filter.py` (the test),
`tests/test_earnings.py`. Data: `data/events/earnings.csv`. Per-trade files: `results/2026-12-08-earnings-filter-*.csv`.

## Question
In the C2 study (results/2026-12-05-c2-more-symbols.md) C's exact rules lost on the 7 mega caps as put spreads
(165 trades, PF 1.19 real, 1.00 at doubled costs, 0.98 in 2026), although the same dip signal made money on their
shares. The guess was earnings gaps inside the 2-week hold. If we skip (or exit before) earnings, do the stock
spreads clear the bar?

## Data
- Earnings dates: every 8-K with Item 2.02 ("Results of Operations") from SEC EDGAR for AAPL, MSFT, NVDA, AMZN, GOOGL,
  META, TSLA, 2016-2026 (EDGAR 8-K lists fetched with the Apify web-fetch tool). 4 a year per company (a few extra:
  AAPL Jan 2019 and NVDA Jan 2019 / Aug 2022 pre-announcements); TSLA 8 a year because its delivery reports are
  also filed as Item 2.02 (all counted: the company files them as results news).
  Reaction day = the same session if EDGAR accepted the filing before 9:30 ET, otherwise the next session.
- Build period (never used for this filter): shares, Dec 2016 - Dec 2023, 370 classic signals on the 7 stocks.
  "Breach" = the stock closed under the 0.30-delta short strike the spread would have used (C2 vol estimate).
- Check period: the 165 priced stock spreads from the C2 study, Feb 2024 - Nov 2026, real Alpaca option prices.
  Not perfectly clean: the filter was not fitted on it, but the idea came from this period's failure.
- Costs: real $0.03/leg, doubled $0.06/leg round trip (as in C2); shares 0.02%.

## Versions (fixed before the results, except #8)
1. main: skip an entry if an earnings reaction day falls inside the most the trade can be held (10 trading days, or
   2 days before the spread's expiration if sooner).
2-7. nearby: fixed windows of 3, 5, 7, 10, 12, 15 trading days after entry.
8. exit before earnings: keep every entry, but close at the session before an earnings reaction day (skip if that
   is the entry day). Added after seeing the look-ahead diagnostic below, so it is a second look, not a clean test.
Diagnostic only (not tradeable, uses the real exit): trades that were actually still open at earnings.

## Results

No filter (baseline): build shares 370 trades, PF 2.05, breach 9%. Check spreads 165 trades, PF 1.19 real / 1.00 doubled.

| Version | Build: kept PF (n) | Build: skipped PF (n) | Check: kept PF real | Check: kept PF doubled (n) | Check: skipped PF doubled (n) | Kept 2026 PF doubled |
| --- | --- | --- | --- | --- | --- | --- |
| main (planned hold) | 1.85 (303) | 2.93 (67) | 1.17 | **0.98** (145) | 1.13 (20) | 0.87 |
| 3 days | 1.94 (351) | 4.15 (19) | 1.20 | 1.00 (155) | 0.98 (10) | 1.00 |
| 5 days | 1.97 (333) | 2.59 (37) | 1.22 | 1.02 (149) | 0.87 (16) | 0.97 |
| 7 days | 1.88 (315) | 2.87 (55) | 1.17 | 0.97 (146) | 1.15 (19) | 0.87 |
| 10 days | 1.85 (303) | 2.93 (67) | 1.16 | 0.97 (139) | 1.14 (26) | 0.88 |
| 12 days | 1.87 (292) | 2.72 (78) | 1.17 | 0.98 (134) | 1.09 (31) | 0.86 |
| 15 days | 1.85 (281) | 2.70 (89) | 1.29 | 1.08 (125) | 0.83 (40) | 1.14 |
| exit before earnings | 1.97 (365) | - | 1.13 | **0.94** (163) | - | 0.90 |
| (diagnostic) actually held through | 2.13 (345) | 1.64 (25) | 1.25 | 1.04 (154) | 0.75 (11) | 0.93 |

- Build period: trades with earnings in the window did BETTER on shares (main: PF 2.93 vs 1.85; breach 7% vs 9%).
  The older data gave no reason to skip earnings at all.
- Check period: 0 of 8 versions reach PF 1.1 at doubled costs; the main version (0.98) is worse than no filter (1.00).
  The skipped trades were profitable (main: +$102 at doubled costs on 20 trades).
- Exit before earnings is worse still: the 9 early exits lost -$439 (real) vs -$121 if held (pre-earnings option
  prices are inflated, and the trades still open are the ones already under water).
- Only the look-ahead diagnostic shows trades held through earnings doing worse (breach 27% vs 11%; build 20% vs 8%),
  and that can't be known at entry; version 8 is the tradeable form of it and it failed.

By ticker (check period, main version, doubled costs): the losers lose without earnings.

| Ticker | All trades | All PF | Kept | Kept PF | Kept total | Skipped | Skipped total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | 24 | 1.18 | 23 | 1.03 | +$19 | 1 | +$110 |
| MSFT | 18 | 1.12 | 15 | 1.96 | +$193 | 3 | -$142 |
| NVDA | 29 | 1.47 | 24 | 1.40 | +$297 | 5 | +$121 |
| AMZN | 30 | 1.43 | 28 | 1.47 | +$285 | 2 | -$17 |
| GOOGL | 25 | 0.49 | 24 | 0.49 | -$618 | 1 | -$4 |
| META | 19 | 0.88 | 17 | 1.72 | +$234 | 2 | -$317 |
| TSLA | 20 | 0.81 | 14 | 0.42 | -$516 | 6 | +$351 |

## Verdict: FAIL
Earnings are not what sinks C's rules on single stocks. Skipping or exiting before earnings does not lift the stock
spreads over the bar (best kept PF at doubled costs 1.08, needed > 1.1; main version 0.98, worse than no filter).
The losses sit in GOOGL and TSLA trades with no earnings inside; costs remain the likelier cause (break-even only
~$0.06/leg for stocks vs $0.135 for C). Dropping GOOGL/TSLA after looking would be picking winners in hindsight:
not proposed. Stocks stay out of C's rules; no change to any live strategy.

Comparisons counted: 8 rule versions + 1 diagnostic, each on build shares and check spreads (real and doubled costs),
plus 2 period splits and a 7-ticker breakdown: about 60 numbers looked at. With this many, a lone "pass" would have
needed the nearby windows to agree; none came close.
