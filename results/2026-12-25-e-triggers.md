# BACKLOG #30: E's watch triggers traded mechanically (evening research, Dec 25, 2026)

**Question.** E's evening plans keep using the same chart triggers: "SPY closes back over its 50-day while above the
200-day -> call debit" (Monday Dec 28's plan), "under its 20-day while under the 200-day -> put debit", "over / under
its 200-day". AI judgment can't be backtested on old news, but these triggers can. With E's exact spread and exits,
do they make money after costs, and more than buying the same direction on any week?

**Verdict: WEAK.** The pre-set rule passes the bull "50-day reclaim" trigger (unseen 2017-26 PF 1.40 at doubled cost,
4 of 4 nearby profitable), but most of that is the bull market: a call spread bought on a random day made money too, and
the trigger's extra edge is inside luck (p 0.23 unseen, 0.30 build). It lost money in 2026 (SPY 3 wins in 10). The
bear triggers fail (they lost on 2006-16 and won only on 2017-26). The "close over the 200-day" bull trigger is the
worst of all. Nothing changes in any rule. Monday's E plan stands (its pre-set drop rule did not fire).

## Method (lab/e_triggers.py; design committed before any result, ce7db70)
- SPY, QQQ, IWM. Signal at the close of day d on dividend-adjusted closes; entry at the close of d+1.
- 4 triggers: bull50 (cross above the 50-day, above the 200-day), bull200 (cross above the 200-day), bear20 (cross
  below the 20-day, below the 200-day), bear200 (cross below the 200-day). Wrong price: none, or "swing" (bull = lowest
  low of the last 3 days, bear = highest high; closes the trade at the first close past it). 8 versions.
- E's live shape: long ~0.60 delta, short strike so the debit is ~51% of the width (the median live shape at the $500
  cap, #22), ~45 days out, ~$460 debit. Exits checked daily at the close: +50%, -50%, 10 days left, wrong price.
  One open trade per ticker per version.
- Prices 2006-2026: Black-Scholes with each ticker's volatility curve set from that day's VIX (ATM 45-day vol = VIX x
  0.85 SPY, 1.14 QQQ, 1.24 IWM; skew shape = median of the real 2024-26 curves). Check on real 2024-26 option prices
  (data/options/shape_curves.csv.gz, live picker, $500 cap).
- Costs per round trip: real $6, doubled $12 (judged), paper $24, live $32. Build 2006-16, unseen 2017-26.
- Baseline: the same spread bought every week, same direction. Pick: best bull and best bear version on build.

## Results, model prices, doubled cost
| Version | Build PF | Build avg | Unseen PF | Unseen avg | Unseen trades | Unseen PF at live $32 |
| --- | --- | --- | --- | --- | --- | --- |
| **bull50, no wrong price (pick)** | 1.08 | +$8.9 | **1.40** | +$39.2 | 112 | 1.18 |
| bull50 + swing (Monday's setup) | 0.95 | -$5.4 | 1.32 | +$27.2 | 130 | 1.08 |
| bull200 | 0.67 | -$48.2 | 0.88 | -$15.8 | 59 | 0.75 |
| bull200 + swing | 0.70 | -$37.2 | 1.07 | +$7.6 | 60 | 0.90 |
| bear20 | 0.92 | -$10.9 | 1.29 | +$32.6 | 46 | 1.10 |
| bear20 + swing | 0.94 | -$7.1 | 1.54 | +$46.6 | 50 | 1.28 |
| **bear200, no wrong price (pick)** | 1.07 | +$8.7 | **1.34** | +$37.1 | 58 | 1.14 |
| bear200 + swing | 0.85 | -$17.8 | 1.63 | +$49.5 | 64 | 1.33 |
| Weekly bull (no skill) | 1.04 | +$5.2 | 1.24 | +$25.8 | 1,555 | 1.05 |
| Weekly bull + swing | 0.95 | -$4.2 | 1.21 | +$16.9 | 1,559 | 0.97 |
| Weekly bear (no skill) | 0.83 | -$23.6 | 0.69 | -$46.4 | 1,557 | 0.59 |

## The pass rule (fixed before looking)
| Pick | Unseen PF > 1.1 | Avg over its baseline | Tickers profitable | Nearby profitable | Result |
| --- | --- | --- | --- | --- | --- |
| bull50 | 1.40 | +$39.2 vs +$25.8 | 3 of 3 (SPY 1.27, QQQ 1.28, IWM 1.69) | 4 of 4 (1.15-1.75) | pass |
| bear200 | 1.34 | +$37.1 vs -$46.4 | 3 of 3 | 1 of 2 (240-day 0.98) | **fail** |
| bull50 + swing (Monday) | 1.32 | +$27.2 vs +$16.9 | 3 of 3 | 6 of 6 (1.20-1.64) | pass; drop rule (PF < 1.0) not hit |

## Why only "weak": noise check (added after the first results, not part of the rule)
Same number of trades on RANDOM days, same tickers, direction and wrong-price setting, doubled cost:

| Version | Build avg vs random | Luck p | Unseen avg vs random | Luck p |
| --- | --- | --- | --- | --- |
| bull50 | +$8.9 vs -$2.7 | 0.30 | +$39.2 vs +$22.4 | 0.23 |
| bull50 + swing | -$5.4 vs -$10.3 | 0.40 | +$27.2 vs +$10.2 | 0.16 |
| bull200 | -$48.2 vs -$2.7 | 0.92 | -$15.8 vs +$22.4 | 0.88 |
| bear20 + swing | -$7.1 vs -$16.8 | 0.30 | +$46.6 vs -$22.3 | 0.002 |
| bear200 | +$8.7 vs -$17.4 | 0.20 | +$37.1 vs -$44.5 | 0.008 |

- bull50 beats random days in both periods, but by an amount luck gives 1 time in 3 or 4. Its PF comes mostly from
  the market going up: 2017-26 random call spreads already made PF 1.24.
- Bear triggers beat random days strongly on 2017-26 (p 0.002-0.02) but not on 2006-16, where they lost money: no
  steady edge. The 2006-16 build had 2008 and 2011 in it, so this is not "no bear markets to test on".
- bull200 trails random days in both periods. A close back over the 200-day is a poor bull trigger by itself.
- Wrong price at the 3-day swing: lowers the bull trades' average in both periods on model prices, raises it on the
  small real 2024-26 sample. No clear effect either way.

## By year (bull50, doubled cost)
Profitable in 14 of 21 years. Losing years: 2008, 2010, 2011, 2012 (-$24), 2015, 2022 and **2026 (-$1,306 on 18 trades;
with swing -$914 on 24)**. Choppy years with failed breakouts are where it loses; 2026 is one (SPY failed reclaims
Feb 25, Sep 14, Oct 21, Oct 28, Nov 5). The weekly bull baseline also lost in 2026 (-$12,419 on 145 entries).

## Real option prices, 2024-26 entries (live picker, $500 cap, doubled cost)
| Version | Trades | Win % | PF | Avg | PF paper | Model PF, same trades | Same sign as model |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bull50 | 38 | 60.5 | 1.13 | +$12.2 | 1.00 | 0.92 | 87% |
| bull50 + swing | 43 | 48.8 | 1.38 | +$25.6 | 1.18 | 1.02 | 91% |
| bull200 + swing | 10 | 70.0 | 2.41 | +$79.8 | 2.13 | 2.89 | 100% |
| bear200 + swing | 10 | 60.0 | 4.30 | +$136.9 | 3.70 | 2.53 | 90% |
| bear20 (either) | 4 | 75.0 | 5.56 | +$231.6 | 5.08 | 2.25 | 100% |

The model is a little harsher than real prices on the bull trades and agrees in sign on 87-91% of trades. Real 2026
SPY bull50 + swing: 9 trades, -$275 (debits $379-405).

## What this means for E (habits, not rule changes)
- Monday's SPY call debit stands: its long-run setup is profitable after doubled costs (PF 1.32 unseen, 1.08 at live
  cost), but it is not much better than "being long", and it lost in 2026's chop. The plan rests on the trend + news
  read, not on the trigger alone.
- Drop "QQQ close over its 200-day" as a stand-alone bull trigger (bull200 is the worst version in both periods).
- Bear triggers need more than the cross: they were coin flips before 2017.
- E has no mechanical edge to copy here. Its value has to come from judgment, which only live paper trades can show.

Files: results/2026-12-25-e-triggers.csv (all versions), -nearby.csv, -luck.csv, -real.csv, -real-trades.csv,
-trades.csv.gz, -verdict.json. 8 versions + 12 nearby + 4 baselines tried; 4 new tests (tests/test_e_triggers.py).
Data caveat: the stitched daily files skip Dec 5-16 2016 (a 17-day hole; trades across it are priced at Dec 19).
VIX ends Dec 18 2026, so the last entries are early Nov 2026.
