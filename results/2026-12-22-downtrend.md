# BACKLOG #27: downtrend mode, dip buys in SHARES under the 200-day (Dec 22, 2026, evening research)

**Question.** C, C2 and CW only trade when the index closes above its 200-day average, so they sat idle Dec 4-18
while SPY, QQQ, IWM and DIA were under it. Put spreads under the 200-day already failed (#3 bear calls; B and D dips
lost). Do the lab's two dip buys still pay in plain shares when the close is UNDER the 200-day?

**Verdict: PASS for both families on unseen data, at doubled cost, with every nearby setting profitable.**
- **IBS dip (strong):** close in the bottom 20% of the day's range. Under the 200-day it earned MORE per trade than
  above it (unseen avg +0.81% vs +0.16% a trade, PF 2.43 vs 1.37). D's live IBS part already trades in both regimes,
  so this supports keeping it on in downtrends. No change needed.
- **RSI(2) dip (weaker):** C's signal in shares with no trend filter. Profitable under the 200-day too (unseen PF
  1.53), but only 1.12 in 2017-21 and it leans on 2022; 1.33 without its 5 best trades.
- **Candidates only** until the auditor and Saturday's weekly review re-check them. Nothing changes in any live
  strategy; a new D part would be C's decision (BACKLOG #29).

## Method (all fixed before looking at results)
- Shares, buy at the close of the signal day, one trade per ticker at a time, returns from adjusted closes
  (dividends in). Regime = the entry day's close vs its 200-day average.
- Families and nearby grid (9 versions each, 18 in all):
  - RSI: RSI(2) < 5 / 10 / 15; sell at the first close above the 5-day average or after 5 / 10 / 15 days
    (main = C's rule: < 10, 10 days).
  - IBS: IBS < 0.1 / 0.2 / 0.3; sell at the first close with IBS > 0.8 or after 3 / 5 / 7 days
    (main = D's live rule: < 0.2, 5 days).
- Build = entries 2006-2016 (`data/old`), unseen = entries 2017-2026 (`data/`, warmed up with the old files; the two
  downloads are chained by returns, with a 7-day gap Dec 5-14 2016). SPY, QQQ, IWM, DIA.
- Costs per round trip: 0.01% (lab standard), **0.02% doubled (judged)**, 0.05% stress.
- Pick = in each family, the "under" version with the best median profit factor across the 4 tickers on the build
  period at doubled cost. Pass = that pick on unseen data has median PF > 1.1, 3+ of 4 tickers profitable, and 5+ of
  the 8 nearby versions profitable.
- Code: `lab/downtrend.py`, tests `tests/test_downtrend.py` (4). Files: `results/2026-12-22-downtrend-versions.csv`
  (every version x regime x period x ticker x cost), `-summary.csv`, `-trades.csv`, `-by-year.csv`.
- Data check: no bar with the close outside its high-low range, no flat bars. The index ETFs were under their
  200-day on 15-31% of days (IWM 31% in both periods).

## Picks (under the 200-day, doubled cost)

| Family | Picked on 2006-16 | Build median PF | Unseen median PF | Unseen min PF (ticker) | Tickers profitable | Nearby profitable | Unseen trades | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IBS | IBS < 0.2, max 7 days | 1.95 | **2.31** | 2.02 | 4 of 4 | 8 of 8 | 329 (33 a year) | PASS |
| RSI | RSI(2) < 15, max 10 days | 1.74 | **1.53** | 1.20 | 4 of 4 | 8 of 8 | 199 (20 a year) | PASS |

Per ticker, unseen 2017-2026, doubled cost:

| Version | Ticker | Trades | Win % | Avg trade | PF | Worst drawdown (fully invested) |
| --- | --- | --- | --- | --- | --- | --- |
| IBS < 0.2, 7d | SPY | 67 | 73 | +0.96% | 2.61 | -10.7% |
| IBS < 0.2, 7d | QQQ | 73 | 73 | +1.17% | 2.42 | -11.9% |
| IBS < 0.2, 7d | IWM | 116 | 66 | +0.71% | 2.02 | -13.1% |
| IBS < 0.2, 7d | DIA | 73 | 75 | +0.74% | 2.20 | -8.6% |
| RSI < 15, 10d | SPY | 41 | 78 | +0.43% | 1.45 | -19.0% |
| RSI < 15, 10d | QQQ | 44 | 70 | +0.83% | 1.99 | -14.6% |
| RSI < 15, 10d | IWM | 71 | 73 | +0.59% | 1.60 | -24.6% |
| RSI < 15, 10d | DIA | 43 | 67 | +0.20% | 1.20 | -25.9% |

Build-period drawdowns were bigger (IBS -15.7% to -29.6%, RSI -9.4% to -22.5%): 2008 sits in the build.

## All 9 nearby versions, unseen, under the 200-day, doubled cost (median PF of 4 tickers)

| IBS | max 3d | max 5d | max 7d |
| --- | --- | --- | --- |
| < 0.1 | 1.85 | 2.79 | 2.61 |
| < 0.2 | 1.64 | 2.43 (D's rule) | **2.31 (pick)** |
| < 0.3 | 1.71 | 2.06 | 2.06 |

| RSI(2) | max 5d | max 10d | max 15d |
| --- | --- | --- | --- |
| < 5 | 2.10 | 3.64 (87 trades) | 3.64 (87 trades) |
| < 10 | 1.56 | 1.47 (C's rule) | 1.79 |
| < 15 | 1.56 | **1.53 (pick)** | 1.65 |

## Under vs above the 200-day (main versions, doubled cost)

| Version | Period | Under: PF / avg trade (median ticker) / trades | Above: PF / avg trade / trades | All days PF |
| --- | --- | --- | --- | --- |
| IBS < 0.2, 5d (D's rule) | build | 1.89 / +0.81% / 482 | 1.54 / +0.23% / 844 | 1.73 |
| IBS < 0.2, 5d (D's rule) | unseen | **2.43 / +0.81% / 340** | 1.37 / +0.16% / 946 | 1.65 |
| RSI < 10, 10d (C's rule) | build | 1.50 / +0.53% / 175 | 1.78 / +0.41% / 327 | 1.67 |
| RSI < 10, 10d (C's rule) | unseen | 1.47 / +0.45% / 159 | 1.94 / +0.40% / 336 | 1.60 |

## Robustness (pooled 4 tickers, doubled cost)

| Check | IBS pick | D's IBS rule (5d) | RSI pick | C's RSI rule |
| --- | --- | --- | --- | --- |
| Unseen 2017-21 | 2.60 (113) | 2.91 (117) | 1.12 (61) | 1.01 (53) |
| Unseen 2022-26 | 2.08 (216) | 1.99 (223) | 2.12 (138) | 2.53 (106) |
| Unseen without 2022 | 2.84 | 3.01 | 1.48 | 1.50 |
| Unseen without 2020 and 2022 | 1.99 | 2.13 | 2.45 | 3.27 |
| Unseen without its 5 best trades | 2.06 | 2.06 | 1.33 | 1.28 |
| Stress cost 0.05% (median PF, unseen) | 2.26 | - | 1.49 | - |
| Losing years (pooled) | 2015, 2018 | - | 2009, 2018, 2020 | - |

Pooled unseen by year (IBS pick): 2018 PF 0.58 (30 trades), 2019 4.20, 2020 5.59, 2021 1.46 (6), 2022 1.72 (141),
2023 2.80, 2025 4.60, 2026 3.26 (19). No entries under the 200-day in 2024 (and 1 in 2017).

## What it means
- In dollars, at D's $2,500 a trade: the IBS pick averages about $21 a trade after the doubled 0.02% cost (~33 trades
  a year across 4 tickers when they are under the 200-day); the RSI pick about $13 (~20 a year). Small, steady
  money, with drawdowns of 10-25% of the position in a crash.
- D's IBS part already buys these dips in downtrends, so the lab was NOT fully idle Dec 4-18 (IBS: 4 trades,
  -$55.53). Its live sample is tiny (4 closed); the research says the downtrend half is its best half.
- The RSI share dip is a real but thinner edge and overlaps IBS (about 40% of its entry days are also IBS entry
  days). If C wants a "downtrend mode", the cheapest version is a D share part that buys C's RSI(2) signal
  (< 10-15) in shares when the index is under its 200-day, sized like IBS (BACKLOG #29, proposal, C decides).
- Options are still out under the 200-day: this result is for shares only (#3, B and D dips as spreads failed).
- Caveats: signals use the daily close; the live trader decides ~3:20-3:40 PM ET (IBS at 3:30 vs the close was
  fine in research night #5). Two bear stretches (2020, 2022) hold about half the unseen trades. 18 versions tried.

## Auditor check (Dec 23, 2026)
- Re-run `python -m lab.downtrend`: all 4 result CSVs come back byte for byte, same verdicts. Regime and signals use
  only the entry day's close (no look-ahead); costs are taken off every trade; 18 versions, all reported.
- Caveat the write-up did not state: 2017-26 is unseen for the under/over-the-200-day split, but not for the rule
  families themselves. Research night #5 (Dec 5) already showed IBS < 0.2 on 2017-26, and round 1 picked the RSI(2)
  settings on data through 2023. Both picks sit one step from those rules, so the risk is small, but it is not a
  fully clean out-of-sample test.
- Extra tickers the study never used (9 sector ETFs, data/c2, entries 2017 to Dec 18 2026, under the 200-day,
  doubled cost 0.02%, scratch script on lab.downtrend's own functions):

| Version | Median PF (9 ETFs) | Lowest | Profitable | Trades | Above the 200-day (median PF) |
| --- | --- | --- | --- | --- | --- |
| IBS pick (< 0.2, 7 days) | 1.97 | 1.09 (XLE) | 9 of 9 | 840 | 1.39 |
| D's IBS rule (< 0.2, 5 days) | 2.06 | 1.16 (XLE) | 9 of 9 | 888 | 1.33 |
| RSI pick (< 15, 10 days) | 1.68 | 0.88 (XLE) | 7 of 9 (XLE, XLU lose) | 538 | 1.33 |
| C's RSI rule (< 10, 10 days) | 1.79 | 0.67 (XLE) | 7 of 9 | 410 | 1.39 |

  At the 0.05% stress cost the IBS pick keeps 1.92 (9 of 9) and the RSI pick 1.63 (7 of 9). Pooled by year the IBS
  pick loses in 2018 (0.89) and 2024 (0.78, 20 trades); without its 5 best trades it keeps 1.77 (RSI pick 1.36).
- Verdict: holds on extra tickers. Same picture as the study: IBS is the strong one, the RSI share dip is real but
  thinner. Still a candidate until Saturday's review.
