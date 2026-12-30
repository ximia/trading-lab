# BACKLOG #32: turn of the month in shares as a D part (evening research, Dec 29 2026)

Code: `lab/tom_shares.py` (design committed before any result, f73dda4). Run: `python -m lab.tom_shares`.
Files: `results/2026-12-29-tom-shares-summary.csv` (20 versions x periods x costs), `-tickers.csv`, `-books.csv`
(D's $ books), `-years.csv` (backlog rule by year), `-luck.csv` (random-day check).
Data: daily bars only, SPY/QQQ/IWM/DIA, `data/old` 1993-2005 + 2006-2016 chained to `data/` (same loader as #31).
Dividends included (adjusted closes).

## Verdict: WEAK as a signal, FAIL as a D part. No proposal.
- The turn of the month passes the lab's rule on data it never saw (1993-2005): the backlog rule (buy the close 2 days
  before the month's last day, sell the close of the 3rd day of the new month) has median PF 1.72 at doubled cost,
  4 of 4 tickers profitable; the version picked on seen data (E4 X3) 1.59, 4 of 4; its 5 neighbours all profitable.
- But most of that is the market going up. Against the same number of trades with the same hold on random days,
  the rule's edge is borderline in 1993-2005 (luck p 0.06-0.14), absent in 2006-2016 (p 0.49-0.68, random days did
  as well), and borderline in 2017-2026 (p 0.08-0.34).
- As a D part it does not add value next to D's live IBS part. Sharing IBS's 2 slots, it pushes out better IBS trades
  (2006-16: $6,662 -> $5,368, drawdown -$827 -> -$1,318). With its own SPY slot it adds money in 2 of 3 periods
  but deepens drawdowns by 2-41% (41% in 2006-16). Split over 4 tickers at $625, it adds money in only 1 of 3.

## Design (fixed before results)
| Item | Setting |
| --- | --- |
| Rule | buy at the close E trading days before the month's last day (0 = last day), sell at the close of day X of the next month |
| Versions | E 1-4 x X 1-5 = 20 (backlog rule E2 X3 fixed in advance) |
| Seen (pick here) | entries 2006-2026 (Dec 5 research night looked at 2007-26 with E 1-3, X 2-4) |
| Unseen (check) | entries 1993-2005: SPY from 1993, DIA 1998, QQQ 1999, IWM 2000 |
| Cost | 0.02% a round trip (doubled, judged); 0.05% stress |
| Pick | highest median PF on seen data, doubled cost |
| Pass | backlog rule AND pick: unseen median PF > 1.1, 3+ of 4 profitable; more than half of the pick's neighbours > 1.0 |
| D part | D's live IBS rule ($2,500, 2 open, both regimes) alone vs + TOM (shared slots / own SPY slot / 4 x $625) |
| D candidate | TOM passes AND adds $ in all 3 periods AND worst $ drawdown at most 25% deeper, each period |

Fixes after the first run (data, not tuning): the turns around Nov/Dec 2016 are skipped (the two Yahoo files leave out
Dec 5-14 2016, which moved "day 3" to Dec 15); the labels of short months were printed one year late. Changes are
tiny (seen trades 1004 -> 996). Added after the first run: the random-day luck check (it can only weaken the result).

## 1. The signal, doubled cost (median of 4 tickers)
| Version | Seen 2006-26 PF | Unseen 1993-2005 PF | 2006-16 PF | 2017-26 PF |
| --- | --- | --- | --- | --- |
| E2 X3 (backlog rule) | 1.44 | 1.72 (min 1.42, 4 of 4) | 1.14 | 1.84 |
| E4 X3 (pick on seen) | 1.89 | 1.59 (min 1.16, 4 of 4) | 1.79 | 1.98 |
| E1 X1 (worst on seen) | 1.06 | 1.68 | 1.01 | 1.12 |
| All 20 versions, unseen | | 1.50-1.89, all 20 profitable on 3-4 tickers | | |

The best timing flips by period: E4 (buy 4 days before the end) is best on 2006-16 and 2017-26, but E3/E4 have the
deepest 1993-2005 drawdowns (-45% to -58% on one ticker fully invested); E2 is best on 1993-2005. The effect is broad, the
exact days are noise. Stress cost 0.05% changes little (unseen backlog rule 1.67).

Backlog rule by ticker (doubled cost):
| Ticker | 1993-2005 trades / win % / avg / PF | 2006-2016 PF | 2017-2026 PF | Years profitable |
| --- | --- | --- | --- | --- |
| SPY | 155 / 65% / +0.52% / 1.77 | 1.16 | 1.90 | 23 of 34 |
| QQQ | 82 / 56% / +0.69% / 1.42 | 1.26 | 1.77 | 21 of 28 |
| IWM | 68 / 63% / +0.81% / 1.88 | 1.04 | 1.32 | 18 of 27 |
| DIA | 96 / 62% / +0.48% / 1.67 | 1.11 | 1.98 | 19 of 29 |

## 2. Luck check: rule vs random entry days (same number of trades, same holds, doubled cost, 2,000 draws)
| Ticker | 1993-2005 rule / random / p | 2006-2016 rule / random / p | 2017-2026 rule / random / p |
| --- | --- | --- | --- |
| SPY | 1.77 / 1.26 / 0.06 | 1.16 / 1.19 / 0.54 | 1.90 / 1.42 / 0.15 |
| QQQ | 1.42 / 1.02 / 0.14 | 1.26 / 1.25 / 0.49 | 1.77 / 1.42 / 0.21 |
| IWM | 1.88 / 1.15 / 0.07 | 1.04 / 1.16 / 0.68 | 1.32 / 1.20 / 0.34 |
| DIA | 1.67 / 1.15 / 0.09 | 1.11 / 1.24 / 0.67 | 1.98 / 1.34 / 0.08 |

p = share of random draws with a PF at least the rule's. Under 0.05 would be a clear edge; none is.

## 3. As a D part: D's $ book, doubled cost ($2,500 a trade)
| Version | 1993-2005 total / worst DD | 2006-2016 total / worst DD | 2017-2026 total / worst DD |
| --- | --- | --- | --- |
| IBS alone (live) | $6,447 / -$1,598 | $6,662 / -$827 | $6,895 / -$630 |
| + TOM sharing the 2 slots | $6,698 / -$1,899 | $5,368 / -$1,318 | $7,651 / -$638 |
| + TOM on SPY, own slot | $6,750 / -$1,737 | $6,568 / -$1,165 | $7,938 / -$642 |
| + TOM 4 x $625, own $2,500 | $6,307 / -$1,564 | $5,920 / -$1,004 | $7,583 / -$688 |

Sharing slots, TOM took 135-167 trades a period and blocked 72-107 IBS trades on the same ticker; its own trades
made +$1,126 / -$447 / +$1,346. The own-slot SPY version also raises D's exposure to $7,500 on a $5,000 bankroll.
None meets the D-part bar (adds $ in all 3 periods and drawdown at most 25% deeper).

## Context for E (not a rule)
E holds a SPY call spread over this very turn (Dec 29 close is the backlog rule's entry day). The Dec -> Jan turn
alone on SPY: 32 trades, 62% wins, avg +0.18%, PF 1.20 (doubled cost): a small tailwind, no reason to change the trade.

## What this means
- Turn of the month is real in the sense that the days around month-end have been up days, but in 2006-16 any 6-day
  window did as well, and D already has a better use for its two $2,500 slots (IBS). Keep the backlog line as weak.
- Same lesson as #31 and #8: a share edge on index ETFs that is mostly market drift does not earn a slot in D.

Paper trading only. Not financial advice.
