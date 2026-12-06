# C2: C Big's exact rules on 13 more symbols, real option prices (BACKLOG #15)

Chat session, Sat Dec 5, 2026 (C asked to run it tonight instead of Monday). Code: `lab/c2_symbols.py`.
Data: `data/c2/` (daily bars), `data/options/c2_put_bars.csv` (22,299 daily option bars, 1,080 put contracts).
Trades: `results/2026-12-05-c2-trades.csv`. Older-period check: `results/2026-12-05-c2-old-period.csv`.

## Question
C asked to keep C exactly as it is and test a copy on more symbols so it trades more often. Do C's rules make money
on DIA, 5 sector ETFs (XLK, XLF, XLE, XLV, XLI) and 7 mega caps (AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA)?

## Method (nothing tuned)
- C's live rules, unchanged: RSI(2) < 10 and close above the 200-day average; exit when the close is above the 5-day
  average or after 10 days (or 2 trading days before expiry). Bull put spread: Friday expiration closest to 14 days,
  short put ~0.30 delta, long put $5 lower, skip if max risk > $450. Entry and exit at the daily close, Feb 20 2024 -
  Nov 2026, real Alpaca option bars (same method as results/2026-12-04-real-option-prices.md).
- All 13 tickers are new to C's rules, so the whole window is unseen data for them.
- Forced by the new tickers, not tuning: strikes use the real price of the day (NVDA split 10:1 in Jun 2024; XLK and
  XLE split 2:1 on Dec 5, 2025); stocks list strikes every $1, $2.50 or $5, so each short put used the closest grid
  that has real prices; vol estimate clip widened to 0.5-5 for single stocks. Real short-put delta (backed out of
  the prices): median -0.27 (middle half -0.30 to -0.24), close to the live -0.30.
- Costs per spread, round trip: real $6 ($0.03/leg), doubled $12, paper $24 ($0.12/leg).
- Versions tried: 1 rule set. Groups (all / ETFs / stocks) were set in the code before the results. Picking single
  tickers afterwards is selection risk, so a ticker is kept only if it also passes the older-period share check.
- 336 signals: 254 priced, 46 no price (a leg didn't trade: mostly XLF, XLI, XLE, XLV), 36 skipped (risk over $450).

## Results (1 contract per trade)

| Group | Trades | Win % | Avg (real) | Total | PF real | PF doubled | PF paper | Worst drawdown | 2024-25 PF | 2026 PF |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C (SPY, QQQ, IWM), for comparison | 81 | 84 | +$20.9 | +$1,695 | 2.39 | 1.93 | 1.16 | -$762 | | |
| All 13 new symbols | 254 | 75 | +$8.1 | +$2,063 | 1.30 | 1.07 | 0.70 | -$1,183 | 1.45 | 1.05 |
| 6 ETFs | 89 | 72 | +$12.1 | +$1,077 | 1.61 | 1.28 | 0.77 | -$615 | 1.76 | 1.31 |
| 7 stocks | 165 | 77 | +$6.0 | +$986 | 1.19 | 1.00 | 0.67 | -$1,012 | 1.33 | 0.98 |
| **4 ETFs: DIA, XLK, XLV, XLI** | 77 | 73 | +$15.8 | +$1,215 | **1.88** | **1.50** | 0.91 | -$300 | 2.40 | 1.15 |

Break-even cost per leg (round trip): C $0.135, 4 ETFs $0.109, all 13 $0.071, stocks $0.060.

### By ticker (real costs) and the older-period check (share moves, 2016-2021, never used)

| Ticker | Option trades | Avg | PF real | PF doubled | Older period: trades / PF (0.02% cost) | Keep? |
| --- | --- | --- | --- | --- | --- | --- |
| DIA | 27 | +$8.1 | 1.33 | 1.08 | 36 / 1.33 | yes |
| XLK | 24 | +$15.0 | 1.63 | 1.36 | 39 / 1.88 | yes |
| XLV | 14 | +$22.6 | 3.72 | 2.61 | 47 / 1.12 | yes |
| XLI | 12 | +$26.8 | 8.16 | 5.90 | 46 / 1.25 | yes |
| XLE | 11 | -$16.2 | 0.53 | 0.40 | 28 / 0.78 | no: fails both tests |
| XLF | 1 | - | - | - | 40 / 1.40 | no: a $5 spread doesn't fit a ~$50 ETF (19 of 27 had no price, 7 over the risk cap) |
| AAPL | 24 | +$11.4 | 1.40 | 1.18 | 47 / 2.69 | no (stock group fails) |
| MSFT | 18 | +$8.8 | 1.40 | 1.12 | 47 / 7.77 | no (stock group fails) |
| NVDA | 29 | +$20.4 | 1.69 | 1.47 | 47 / 2.37 | no (stock group fails) |
| AMZN | 30 | +$14.9 | 1.76 | 1.43 | 47 / 2.16 | no (stock group fails) |
| GOOGL | 25 | -$18.9 | 0.59 | 0.49 | 52 / 2.38 | no |
| META | 19 | +$1.6 | 1.05 | 0.88 | 45 / 2.39 | no |
| TSLA | 20 | -$2.2 | 0.95 | 0.81 | 32 / 1.49 | no |

Single stocks: the dip signal itself worked on shares in 2016-2021 (PF 1.5-7.8), but the 2-week put spreads did not
(PF 1.19, 1.00 at doubled costs, 0.98 in 2026). Likely reasons: wider option bid/ask and earnings gaps inside the
2-week hold (not tested here). Per-stock numbers are 18-30 trades each: too few to pick winners from.

## Overlap with C
49 of the 77 four-ETF entries fell on days C also entered (the same market dips). Together, C + the 4 ETFs:
158 trades, PF 2.12, worst drawdown -$1,046 (C alone: 81 trades, PF 2.39, worst drawdown -$762). About twice the
trades (~57 a year instead of ~29), but more money at risk on the same bad days.

## Verdict
| Idea | Verdict |
| --- | --- |
| C2 on all 13 symbols | **fail**: doubled-cost PF 1.07 (< 1.1), 2026 PF 1.05. Same problem as B: too little edge per trade for the costs |
| C2 on single stocks | **fail**: PF 1.00 at doubled costs, 0.98 in 2026 |
| C2 on DIA, XLK, XLV, XLI | **weak pass, candidate**: PF 1.88 real / 1.50 doubled, held in both halves (2026 only 1.15 on 28 trades), all four passed the older-period share check. Loses at paper-level costs (0.91), like everything except C. The 4 were chosen after seeing results (XLE and XLF dropped for clear reasons), so the weekly review should re-check before it counts |

## Next
1. C decides: run "C2" (C's rules on DIA, XLK, XLV, XLI, $5,000 virtual, tag `c2ps`) on paper now, or wait for
   Saturday's weekly review to re-check it first.
2. Weekly review: re-check C2 (another period with option prices when available, doubled costs, fills).
3. New idea from this test (BACKLOG): C's rules on single stocks with an earnings filter (skip a trade if earnings
   fall inside the hold).

Paper trading only. Not financial advice.
