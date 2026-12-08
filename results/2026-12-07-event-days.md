# Big-event days (BACKLOG #11), evening research Dec 7, 2026

Question (C, Dec 7): do the bots do worse when they open a trade right before or on a big scheduled event,
so they should skip those days? Code: `lab/event_days.py` (`python -m lab.event_days`). Test: `tests/test_event_days.py`.

**Verdict: FAIL. No skip rule passed (0 of 72 versions).** Do not add an event-day skip to any bot.
For C, CW and C2 a skip would have cut their best trades.

## Data
- Event dates come from the official archives, saved in `data/events/us_events.csv` (2006 to Dec 4, 2026):
  158 FOMC decision days (federalreserve.gov meeting pages; scheduled meetings only), 250 CPI days and 251 jobs-report
  days (bls.gov release archives). Holiday weeks come from the price data (weekday market closures).
- Share moves, 2007-2026: SPY, QQQ, IWM (old and new files joined), DIA from 2017. Costs 0.01% and 0.02% (doubled).
- Real option prices, Feb 2024 to Nov 2026: the C, CW, C2, B and D-dip trades priced in earlier studies.
- D's SPY first-hour breakout: hourly bars Dec 2024 to Dec 2026.

## Method (rules set before looking)
Skip rule = "don't open a new trade when EVENT falls in WINDOW". Events: FOMC, CPI, jobs, any of the 3, holiday week.
Windows: event is tomorrow (eve), today (day), either, or in the next 2 days. 18 versions per strategy, 4 strategies
= 72 versions. Pick candidates on 2007-2018 only; check on 2019-2026 (unseen), then on the option-priced trades.
Candidate: at least 15 skipped trades, skipped trades lose (PF under 1.0), PF of the kept trades 0.10+ higher.
Pass: also true on 2019-2026 with kept PF over 1.1, most nearby versions agree, option trades agree.

## Results (doubled costs, profit factor)
Rule "skip if any big event is today or tomorrow" (the broad version C would use):

| Strategy | No skip 2007-18 | Skipped 2007-18 | No skip 2019-26 | Skipped 2019-26 | Kept 2019-26 |
| --- | --- | --- | --- | --- | --- |
| classic (C, CW, C2) | 1.54 | 1.19 (66) | 1.99 | 2.99 (67) | 1.77 |
| loose (B) | 1.19 | 1.03 (247) | 1.46 | 1.24 (239) | 1.57 |
| wild (D dip) | 1.18 | 1.02 (265) | 1.41 | 1.16 (276) | 1.56 |
| IBS (D shares) | 1.55 | 0.96 (279) | 1.87 | 1.49 (252) | 2.02 |

(number of skipped trades in brackets). The skipped trades still made money on unseen data in every strategy,
so skipping would lower total profit even where the PF goes up.

Same rule on real option prices (Feb 2024-Nov 2026):

| Strategy | Trades | Skipped trades | Skipped PF | Kept PF |
| --- | --- | --- | --- | --- |
| C Big | 81 | 23 | 15.49 | 1.40 |
| CW Big Wide | 75 | 22 | 82.05 | 4.77 |
| C2 Big 2 | 77 | 25 | 1.08 | 1.79 |
| B Loose | 125 | 29 | 0.83 | 1.25 |
| D dip | 292 | 83 | 0.74 | 0.96 |

- C and CW: entries around big events were their BEST trades. Sharp drops often happen on news days, and that is
  exactly when C's signal fires. Skipping them would gut C.
- 6 of 72 versions were candidates on 2007-2018 (classic: jobs eve+day, any day; IBS: jobs eve+day, jobs next2,
  any eve, any eve+day). All 6 failed on 2019-2026: their skipped trades were profitable (PF 1.23-5.69).
- Holiday weeks: no effect (classic skipped PF 3.33 older / 1.80 newer).
- D breakout: FOMC days lost in both periods (PF 0.43 on 10 trades, then 0.79 on 5): too few trades to act on.
  Any-event days: 1.25 (31 trades) built period, 0.63 (21) unseen. Holiday weeks flip (0.74, then 1.71).

## One weak lead (not a pass)
B's and D's dip entries made the day BEFORE an event (the trade holds through the news) were a bit worse in most
checks: option-priced B skipped PF 0.45 (15 trades) vs kept 1.29, D 0.43 (45) vs 1.04; shares 2019-26 (wild)
1.11 vs 1.50; 5 sector ETFs never used here (XLK, XLV, XLI, XLF, XLE, 2017-26, a follow-up I chose AFTER looking)
0.79 vs 1.31 for wild, 0.93 vs 1.14 for loose. But on 2007-2018 shares the same trades made money (PF 1.31-1.32),
and B's 2026 option trades flip (4.15 on 7). Added as BACKLOG #21 (priority 2) for the weekly review to re-check
with live trades. Not a rule change.

## Versions tried
72 share versions (decide), 90 option-trade comparisons and 10 breakout comparisons (reported, not used to pick),
6 sector-ETF comparisons picked after looking. About 178 comparisons in all, so a few will look good by luck:
that is why only a version that holds everywhere could pass.

CSV files: `results/2026-12-07-event-days-{verdict,shares,options,breakout,sectors}.csv`.
