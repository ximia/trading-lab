# BACKLOG #25: thin-strike guard (evening research, Dec 14, 2026)

**Question.** When the ~0.30-delta short put (or its partner $5 lower) can't be traded, should the bots use the
nearest strike within $1-3 that can, instead of skipping the trade? (Live misses: D DIA Dec 7 and Dec 11, C2 XLV
Dec 10, holiday expirations.)

**Verdict: FAIL.** None of the 6 guard versions made money on the trades it added in the older (build) data, so
there is no version to carry forward. The added trades did well in 2026 (unseen), but a rule that loses on the
data it was built on doesn't pass. Keep the current behavior: skip a signal when the exact pair can't be traded.
Skipping isn't throwing away an edge. Over 2024-26 the trades a guard would have added are about break-even
(best version PF 1.08 on 117 trades at doubled cost).

## Method (lab/strike_guard.py, data via .github/workflows/research-guard.yml)
- Signals Feb 20 2024 - Nov 2026, the live rules: B loose SPY/QQQ, C classic SPY/QQQ/IWM, D wild SPY/QQQ/IWM/DIA,
  C2 classic DIA/XLK/XLV/XLI, plus the weekly review's 5 extra sector ETFs (XLY/XLP/XLU/XLB/XLC, "C2new").
  828 signals. Friday expiration closest to 14 days, $5 wide, $450 cap, exit at the rule exit or 2 trading days
  before expiry, all at the daily close (same as lab/optreal.py and lab/c2_symbols.py).
- "Can be traded" = both legs had at least one trade on the entry day (daily option bars from Alpaca).
  Baseline = the $1-grid strike nearest the model 0.30-delta strike.
- Guard versions (6): distance $1 / $2 / $3, and tie-break lower (further from the money) / higher.
  Picked on 2024-25 only, checked on 2026. Costs: doubled ($0.06 a leg, round trip) unless noted.
- New data: data/options/guard_put_bars.csv (16,503 daily bars, 1,869 contracts), fetched read-only on GitHub Actions.

## How often the model strike can't be traded
| Group | Signals | Model pair traded | Model pair not traded | Over the $450 cap / no credit |
| --- | --- | --- | --- | --- |
| B, C, D (SPY, QQQ, IWM, DIA) | 582 | 498 | 57 (10%) | 27 |
| C2 (DIA, XLK, XLV, XLI) | 115 | 49 | 55 (48%) | 11 |
| 5 extra sector ETFs | 131 | 18 | 100 (76%) | 13 |

Where the misses are: DIA 19 of 117, XLK 19/29, XLV 17/25, XLI 16/30, the 5 extra ETFs 100/131. SPY/QQQ/IWM misses
(41) are mostly weekly expirations that had no trades yet 14-16 days out, or odd strikes on them (e.g. SPY Dec 5 2025:
only the 640 put traded on Nov 20, not 636 or 631). The live picker only uses listed expirations, so for SPY/QQQ/IWM
the test overstates the problem.

## The trades the guard adds (doubled cost)
| Version | Build 2024-25: trades | PF | Avg | Total | Unseen 2026: trades | PF | Avg | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| $1, lower first | 42 | 0.61 | -$12.2 | -$513 | 27 | 0.87 | -$2.8 | -$75 |
| $1, higher first | 47 | 0.67 | -$11.1 | -$522 | 26 | 0.98 | -$0.5 | -$12 |
| $2, lower first | 69 | 0.77 | -$7.5 | -$520 | 42 | 2.01 | +$14.9 | +$627 |
| **$2, higher first** (best on build) | 76 | 0.82 | -$5.9 | -$447 | 41 | 2.12 | +$16.8 | +$690 |
| $3, lower first | 73 | 0.68 | -$11.0 | -$801 | 46 | 1.79 | +$12.0 | +$550 |
| $3, higher first | 80 | 0.74 | -$9.1 | -$728 | 45 | 1.89 | +$13.6 | +$613 |

All 6 lose on the build data, so nothing passes the bar (unseen PF > 1.1 AND most nearby versions profitable).
2026 flips to profitable for 5 of 6, which shows how noisy a few dozen extra trades are.

## Strategy by strategy: model-strike trades vs trades the $2-higher guard adds (doubled cost)
| Strategy | Model strike 2024-25 | Model strike 2026 | Added 2024-25 | Added 2026 |
| --- | --- | --- | --- | --- |
| C (SPY/QQQ/IWM) | 52 trades, PF 1.52 | 29, PF 3.84 | 4, all wins (+$126) | 2, PF 0.27 (-$40) |
| C2 (DIA/XLK/XLV/XLI) | 28, PF 5.69 | 21, PF 0.63 | 25, PF 0.76 | 10, PF 3.25 |
| D wild dip (4 ETFs) | 191, PF 0.75 | 101, PF 1.19 | 18, PF 0.90 | 13, PF 2.56 |
| B loose (SPY/QQQ) | 79, PF 1.11 | 46, PF 1.06 | 8, PF 1.24 | 5, PF 1.98 |
| 5 extra ETFs | 15, PF 4.16 | 3, PF 0.41 | 21, PF 0.53 | 11, PF 1.93 |

C barely needs a guard (6 extra trades in 3 years). C2 is where it would matter most, and there the added
trades lost in 2024-25 (PF 0.76 on 25) while the model-strike trades won big (5.69).

## Side check: does moving the strike $1 change a trade by itself?
On thin tickers, every trade the model strike COULD price was re-priced $1 away (the nearest neighbor that
traded; 74 of 87 moved down). 87 pairs: model strike PF 0.71 (avg -$9.3) vs moved PF 1.21 (avg +$4.7); moved better
51 times, worse 36. By period it flips (C2 2024-25 moved worse by -$9.8 a trade, 2026 better by +$48.9), so a $1
move is mostly noise, not a cost or a gain.

## Counts and limits
- Versions tried: 6 (plus the side check). Data: Alpaca daily option bars only (no quotes), so "traded that day"
  stands in for "had a market"; a live order can fill on a strike that printed no trade, and vice versa.
- Exits ignore C2's 50% take-profit (strike choice only). Entry and exit at the day's last trade, stale exit
  prices allowed (as in the earlier option studies).
- Files: results/2026-12-14-strike-guard-trades.csv (every signal x version), -versions.csv (by group/period),
  -by-strategy.csv, -paired.csv, -summary.txt.

## What this means for the live bots
- No rule change proposed. Skipping a signal whose strikes can't be traded costs little: those trades were not
  better than break-even.
- C2's sector ETFs are thin: half of C2's signals (48%) had no trade at the model strike. That supports the C2
  "retire test" from the Dec 12 weekly review (most early signals unfilled or expensive).
- Holiday expirations (Dec 24/31): the trader already moves to another expiration when legs clash; a missing
  partner strike still means skip, which this test says is fine.
