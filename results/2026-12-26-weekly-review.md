# Weekly review, Sat Dec 26, 2026

Week covered: Mon Dec 21 - Thu Dec 24 (Thu half day, Fri Dec 25 closed); scoreboard: everything since Dec 4.
Sources: Alpaca paper account (orders, fills, fee activities, positions: none open), `ledger/trades.csv`, `runs/`,
GitHub Actions run list (995 runs Dec 21-26), the week's `results/` files, the Claude scheduled-task run list.
New checks: `python -m lab.weekly_dec26` -> `results/2026-12-26-weekly-c2-new6.csv` (+ `-c2-new6-trades.csv`),
`-downtrend-1993-2005.csv` (+ `-tickers.csv`), `-e-triggers-1993-2005.csv`, `-c-late-robust.csv`; scoreboard in
`-weekly-scoreboard.csv`. New data: 9,783 daily option bars for 513 contracts on 6 new ETFs
(`data/options/weekly_1226_put_bars.csv`), daily bars Jan 2023 - Dec 2026 for SMH, XBI, KRE, XOP, IYR, XRT
(`data/c2/`), and SPY, QQQ, IWM, DIA, VIX daily 1993-2005 (`data/old/*_1993_2005.csv`, Yahoo; no bad bars, one gap =
the Sep 2001 closure).
Data refreshed: VIX (Dec 21-24 appended: 17.00, 17.35, 15.68, 14.82), XLK/XLV/XLI (Dec 21-24 appended, closes = the
auditor's; their Dec 21 dividends applied to the older adjusted closes, factors 0.99848 / 0.99599 / 0.99672, raw
prices untouched), SPY 1h (Dec 21-24 appended, 25 bars; the 98 overlapping bars match to 3 cents), SPY 15m replaced
(Oct 1 - Dec 24, 60 days, 1,532 bars). SPY/QQQ/IWM/DIA daily were already current (refresh job, Dec 24).

## 1. Scoreboard since Dec 4 (paper)

Too few trades to judge anything: 25 closed trades in total, no strategy near 30. The account is flat (no open
positions), so every number is final for now. P/L after Alpaca's pass-through fees ($7.09 since Dec 4, $0.22 of it the
Dec 4 setup test). This week: 3 trades, all D's SPY breakout (-$66.42, +$30.34, -$28.26) and $1.27 of fees = -$65.61.

| | B Loose | C Big | C2 Big 2 | CW Big Wide | D Wild | E Research | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bankroll | $5,000 | $5,000 | $5,000 | $10,000 | $5,000 | $5,000 | $35,000 |
| Closed trades | 4 | 0 | 0 | 0 | 20 | 1 | 25 |
| Win rate | 0% | - | - | - | 40% | 0% | 32% |
| Total P/L (after fees) | -$227.87 | $0 | $0 | $0 | -$277.45 | -$111.30 | -$616.62 |
| % of bankroll | -4.56% | 0% | 0% | 0% | -5.55% | -2.23% | -1.76% |
| Avg win / avg loss | - / -$56.75 | - | - | - | +$51.70 / -$57.12 | - / -$111.00 | +$51.70 / -$60.20 |
| Cost per round trip vs first mid | $40.00 (4) | - | - | - | $5.00 (3 dip spreads) | $83 (1) | $32.25 (8 spreads) |
| Profit factor | 0.00 | - | - | - | 0.60 | 0.00 | 0.40 |
| Worst drawdown | -$227 (-4.5%) | $0 | $0 | $0 | -$522 (-10.4%, Dec 15 marks) | -$260 (Dec 15-18) | -$618 (-1.8%, Dec 22) |
| Open risk | $0 | $0 | $0 | $0 | $0 | $0 | $0 |
| Virtual account value | $4,772.13 | $5,000.00 | $5,000.00 | $10,000.00 | $4,722.55 | $4,888.70 | $34,383.38 |

A Small (retired Dec 5): no trades, not shown. Test-tagged rows ignored.
Cross-check: Alpaca cash $99,361.16 = $100,000 + ledger P/L (-$631.75, incl. the -$22 test) - $7.09 fees (exact).
Ledger = Alpaca: this week's 3 rows match the fills (724.85 -> 727.31; 732.35 -> 733.4737; 740.3178 -> 739.2711, 27
shares each); no filled strategy order is missing. The total's worst point is now (Dec 22), not Dec 15.

D Wild by part:

| Part | Trades | Wins | P/L (before fees) | Avg trade | PF | Backtest expectation | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dip spreads (wdip) | 3 | 0 | -$217.00 | -$72.33 | 0.00 | PF 1.09 real / 0.88 doubled: expected to lose | learning (<15) |
| SPY breakout (wbo) | 13 | 6 | +$0.78 | +$0.06 | 1.00 | PF 1.06 unseen at doubled cost (rejected Dec 5) | learning: 2 trades from its 15-trade bench check |
| IBS shares (wibs) | 4 | 2 | -$55.53 | -$13.88 | 0.46 | PF ~1.45 at doubled cost deciding 35 min early | learning (<15) |

D's fees are $5.70 (mostly the breakout's share sales), so its account is $4,722.55 (runs/wild_scoreboard.md shows
$4,728.25 before fees). Floor $4,000 is $723 away. The breakout's PF fell from 1.24 to 1.00 this week; it gets
benched only if it is under 0.9 after 15 trades.

### Why C, C2 and CW made no trades (3 weeks)
This week the market rallied (SPY +1.8% to 740.23; the lowest RSI(2) at any close was 37.8, XLK on Dec 22): no RSI(2)
under 10 on any ticker, so no classic signal even where the trend filter now allows it (SPY closed over its 200-day on Dec 23 and 24;
XLV too). No loose signal for B (RSI(2) never under 25 on SPY/QQQ). C2 signals vs fills since Dec 7: 1 / 0 (XLV, Dec 10).

### Fill cost vs mid (BACKLOG #14)
No new spread fill this week. Since Dec 4: 16 spread fills cost $258 vs the first-try mid; 8 closed round trips average
$32.25 (B $40, D dip $5, E $83): the "paper" cost level ($24) or worse, 2-3x the "doubled" level used for the pass bar.

### Backtest expectations vs live

| | Backtest (real option prices) | Live so far |
| --- | --- | --- |
| B Loose | 45 trades/yr, 60% wins, PF 1.35 real, 1.09 doubled | 4 closed, 0 wins, avg loss -$56.75 |
| C Big | 29/yr, 84% wins, PF 2.39 real, 1.93 doubled (3:30 PM: 2.74) | 0 (no signals) |
| C2 | 28/yr, PF 1.88 real, 2.33 with TP 50% (3:30 PM with TP: 1.50 doubled) | 0 (1 signal, unfilled); TP never ran live |
| CW | ~29/yr, PF 3.28 doubled close-priced, 2.64 at 3:30 PM | 0 (no signals) |
| D dip | PF 1.09 real, 0.88 doubled | 3 closed, 0 wins |
| D breakout | PF 1.06 unseen at doubled cost | 13, 6 wins, PF 1.00 |
| D IBS | ~31 trades/yr/ticker, PF ~1.45 doubled (deciding 35 min early) | 4 closed, 2 wins, PF 0.46 |
| E | no backtest possible (judgment) | 1 closed, -$111; Mon Dec 28 plan: SPY call debit, $500, wrong under 726.5 |

## 2. Robustness review

Versions evaluated in this review: C2 rules on 6 new ETFs (1 rule x 2 exits x 5 costs, + tickers and periods); #27 all
18 versions x 2 regimes x 2 costs on 1993-2005; #30 all 8 trigger versions + 4 weekly baselines on 1993-2005; #26
C and CW x 2 trade sets x 2 costs with leave-best-out and bootstrap. Nothing was tuned; every number is in the CSVs.

### a. C2 re-check (C asked)

New check: **C's exact rules on 6 similar ETFs never used for C's rules** (SMH, XBI, KRE, XOP, IYR, XRT: liquid US
sector / industry funds), real Alpaca daily option prices, same method as the Dec 5 C2 test (daily closes, $5 wide,
~0.30-delta short, $450 cap). 144 signals Feb 2024 - Dec 2026: **75 priced, 54 had no trade on a leg** (XRT 21 of 28,
IYR 15 of 20, KRE 11 of 29), **15 broke the $450 cap** (KRE 9: a $5 spread on a $60 ETF pays too little). Real
short-put delta median -0.27.

| C2 rules on 6 new ETFs (TP 50%) | real ($6) | doubled ($12) | $0.09 ($18) | paper ($24) | live ($32) |
| --- | --- | --- | --- | --- | --- |
| All 75 priced trades | 3.11 | **2.31** | 1.70 | 1.23 | 0.79 |
| ... 2024-25 (52) | 2.47 | 1.72 | 1.18 | 0.80 | 0.47 |
| ... 2026 (23) | 4.42 | 3.58 | 2.90 | 2.33 | 1.69 |
| Without SMH (55, rule exit) | 1.69 | **1.22** | 0.87 | 0.62 | 0.38 |
| Original C2 4 ETFs, close-priced, TP (75) | 2.21 | 1.76 | 1.39 | 1.06 | - |

By ticker (TP, doubled): SMH 197.6 (20 trades, 19 wins: semiconductors tripled 196 -> 560 in the window), XBI 3.35
(22), XRT 1.26 (7), IYR 1.86 (4), XOP 0.70 (13), KRE 0.46 (9). Worst drawdown -$197 (doubled).

What it says: the signal makes money before costs on most similar ETFs (4 of 6 at doubled cost), so C2's 4 were not a
one-off lucky pick. But the 6-ETF total rests on one fund in a historic run (SMH = 83% of the profit); without it the
rest clear 1.1 only at doubled cost and lose at $18 a round trip. And half the signals (69 of 144) could not be traded
at the model strike: the same liquidity wall as the Dec 12 check (100 of 131 on XLY/XLP/XLU/XLB/XLC). For C2 live, the
question stays fills, not the signal.

TP closes this week vs the backtest: none. C2 held nothing; its take-profit has still never run live.

**Verdict: keep on watch (C decides).** Unchanged retire test: retire if most of its first ~10 signals go unfilled
or its fills cost more than ~$18 a round trip vs mid. After 3 weeks it has 1 signal and 0 fills.

### b. CW re-check

The neighbors were run with real option prices on Dec 12 ($7 and $8 wide bracket $7.50, which is not a listed width:
SPY/QQQ/IWM strikes are $1 apart; 0.40-delta short with $10 and $5 widths): all PF 2.3-2.8 at doubled cost (cautious
fill-in). Dec 19 priced the 6 missing deep puts (3.28 doubled). Dec 21 (#26) priced CW at 3:30 PM (2.64 doubled,
1.64 at the live $32).

New check (this week): **does CW lean on a few big winners?** Same 81 trades at 3:30 PM prices (6 at close/model
prices, as in #26), leave-best-out and 10,000 bootstrap resamples:

| 3:30 PM, all 81 trades | PF | Without best 5 | Without best 10 | Bootstrap 5th pct | Chance PF < 1 |
| --- | --- | --- | --- | --- | --- |
| CW doubled ($12) | 2.64 | 2.19 | 1.84 | 1.43 | 0.2% |
| CW live ($32) | 1.64 | 1.31 | 1.05 | 0.92 | 7.8% |
| C doubled ($12) | 2.74 | 2.23 | 1.87 | 1.50 | 0.3% |
| C live ($32) | 1.06 | 0.78 | 0.59 | 0.60 | 41% |

(The 75 trades priced at 3:30 alone flatter CW: 4.94 doubled, because the 6 unpriced include its two worst.)
Live fills vs C's: none to compare. Neither has traded yet.

**Verdict: keep.** CW holds at doubled cost without its 10 best trades. At the live fill cost so far its margin is
real but thin without its best 10 (1.05), so its first fills matter, and C at that cost is a coin flip (41%).

### c. D's IBS part

- Live: 4 entries, 4 exits, 2 wins, -$55.53 (PF 0.46); no IBS trade since Dec 16 (no IBS under 0.2 at any trader run
  Dec 17-24: lowest IWM 0.23 on Dec 22). Backtest: ~31 trades a year per ticker, PF 1.5-1.7 at doubled cost at the close, ~1.45
  deciding 35 minutes early. 4 trades say nothing yet (needs 15+).
- SPY skipped because the breakout was active: 10 of 14 trading days since Dec 7 (this week Dec 23 and 24; SPY closed
  with IBS 0.95 and 0.94, so nothing missed). SPY closed under 0.2 on 3 skipped days, all in the week of Dec 14: cost so
  far about one entry.
- New evidence from the #27 check below: D's live rule (IBS < 0.2, 5 days) on 1993-2005 made PF 1.54 under the
  200-day vs 1.27 above it (doubled cost, 4 of 4 tickers profitable under), but QQQ's dips in the 2000-02 crash
  compounded to a -46% drawdown (fully invested): at $2,500 a trade that is about -$1,150 over two years.

### d. This week's research: pass/weak ideas re-checked

| # | Idea | Researcher (results file) | Weekly review check | Verdict |
| --- | --- | --- | --- | --- |
| 26 | C/CW priced 30 min before the close | PASS on timing (2026-12-21) | without best 5/10 trades + bootstrap (above) | **confirmed** (doubled: C 1.87, CW 1.84 w/o best 10; at live cost C is a coin flip) |
| 27 | Downtrend mode: dip buys in shares under the 200-day | PASS, shares (2026-12-22; auditor: 9 sector ETFs) | 1993-2005, never used (table below) | **confirmed**, with a crash caveat |
| 28 | Trend filter for B/D dip spreads | FAIL (2026-12-23) | none needed | - |
| 21 | Event-eve skip for B/D | FAIL (2026-12-24) | none needed | - |
| 30 | E's watch triggers traded mechanically | WEAK (2026-12-25) | 1993-2005, never used (table below) | **rejected** |

#27 on 1993-2005 (under the 200-day 27-49% of days; QQQ 49%), shares, doubled cost 0.02%:

| Version | Median PF (4 tickers) | Lowest | Tickers profitable | Trades | Worst drawdown (one ticker, fully invested) | Above the 200-day |
| --- | --- | --- | --- | --- | --- | --- |
| IBS pick (< 0.2, 7 days) | 1.42 | 1.28 (QQQ) | 4 of 4 | 438 | -55.5% (QQQ 2000-02) | 1.27 |
| D's IBS rule (< 0.2, 5 days) | 1.54 | 1.26 (QQQ) | 4 of 4 | 468 | -46.1% (QQQ) | 1.27 |
| RSI pick (< 15, 10 days) | 1.47 | 1.14 (QQQ) | 4 of 4 | 255 | -35.0% (QQQ) | 1.89 |
| C's RSI rule (< 10, 10 days) | 1.55 | 1.44 | 4 of 4 | 207 | -30.1% (QQQ) | 3.61 |

All 18 versions are profitable under the 200-day (median PF 1.37-2.11; 4 of 4 tickers in every one) and hold at the
0.05% stress cost (1.33-2.04). So the edge was there in a third, independent period. The catch is the crash: in
2000-02 QQQ's dips kept failing, and a ticker traded alone lost 30-55% before recovering. Lower than in the study's
2017-26 (IBS pick 2.31) and 2006-16 (1.95). Before #29 goes live it needs a crash guard or a hard size cap (new #31).

#30 on 1993-2005 (same VIX-priced model; doubled cost, SPY/QQQ/IWM pooled):

| Version | Trades | PF | Losing years | Weekly baseline (same direction) | 2006-16 / 2017-26 (study) |
| --- | --- | --- | --- | --- | --- |
| bull50 / none | 83 | 0.81 | 8 of 12 | 0.75 | 1.08 / 1.40 |
| bull50 / swing (Monday's setup) | 95 | 0.77 | 7 of 13 | 0.74 | 0.95 / 1.32 |
| bull200 / none | 57 | 1.17 | 4 of 10 | 0.75 | 0.67 / 0.88 |
| bear20 / none | 64 | 1.01 | 5 of 9 | 1.10 | - |
| bear200 / none | 58 | 0.64 | 6 of 10 | 1.10 | 1.07 / 1.34 |

bull50 loses money in 1993-2005 and beats a call spread bought every week by only 0.03-0.06 of PF; the trigger
ranking flips from period to period (bull200 is the best here and the worst in 2006-26). That is noise, not an
edge. No rule depended on it (E's plans are judgment), so nothing changes; E's habit list should not lean on the
50-day reclaim as evidence. Caveat: SPY options were not listed before 2005; this is the model price of the trigger.

Backlog re-ordered (notes/BACKLOG.md): #18 patient orders stays first (waits on C): C at live cost is a coin flip and
CW without its best 10 trades barely clears 1.0. New #31 crash guard for the downtrend share dips (priority 1, before
#29), #32 turn-of-month in shares as a D part (priority 2, re-check on 1993-2005 first), #33 D's IBS on more tickers /
a bigger cap (priority 2). #29 stays a proposal, now confirmed with the crash caveat.

### e. B probation (retire if its first 10 closed trades cost more than ~$14 per spread vs mid, or PF < 1)

| | Closed trades | Cost per round trip vs mid | PF | Status |
| --- | --- | --- | --- | --- |
| B Loose | 4 of 10 (no signal this week) | $40 ($27, $71, $48, $14) | 0.00 (0 wins, -$227) | **cost test can no longer be passed** (since Dec 19) |

$160 spent on 4 round trips: even 6 more fills exactly at mid average $16 > $14. The retire proposal waits on C.

## 3. Outside clock (cron-job.org -> clock.yml)

| Day | Clock ticks (of 132) | Morning numbers | E executor | D Wild checks (of 36) | Trader (acting run) | Refresh |
| --- | --- | --- | --- | --- | --- | --- |
| Mon Dec 21 | 132 | 13:20 UTC | 4 (14:10, 15:10, 19:10, 20:10) | 36 | 20:20 | 22:05 |
| Tue Dec 22 | 132 | 13:20 | 4 | 36 | 20:20 | 22:05 |
| Wed Dec 23 | 132 | 13:20 | 4 | 36 | 20:20 | 22:05 |
| Thu Dec 24 (1 PM ET close) | 132 | 13:20 | 4 | 36 (flatten 17:45 UTC worked) | 17:20 (half-day slot) | 22:05 |
| Fri Dec 25 (closed) | 132 | ran, nothing to do | ran, nothing | 36, nothing | no report (market closed) | ran (commit "data: refresh 2026-12-25", no new bars) |

No missed day: 144 of 144 D Wild checks, every job on time, 995 runs all "success". Each trading day has its
runs/<date>-trader.md; last self-check clean. Claude tasks: auditor and evening research ran every weekday (journal
Dec 21-25; the Dec 25 auditor stopped at once, market closed); the 12:38 backup close check ran daily (Dec 25: 12 s).
GitHub's own timer still adds ~10-15 late runs a day (harmless; the jobs check the market clock). Timer test still fires.
The cron-job.org clock does not know market holidays (it fired 132 times on Christmas); harmless, as the jobs check.

## 4. Audit items

| Item | Status |
| --- | --- |
| load_all_bars crashed on 30-min option files (Dec 23, research code) | Fixed Dec 23 |
| IBS cap counted shares just sold (Dec 14, medium) | Fixed; not exercised live since (no IBS signal) |
| Leg clash between strategies (Dec 11) / script gave up on an exit (Dec 9) | Fixed |
| VIX can't refresh from GitHub (Dec 8, 18) and morning numbers "VIX n/a" (Dec 21) | Open: hand top-ups (this review appended Dec 21-24) |
| optreal doesn't cap exit debit at the width (Dec 18, research only) | Open (no live effect) |
| Take-profit on an inflated mid (Dec 14: E, same trigger in C2) | Open, proposal waiting on C (price floor) |
| IBS decides 35 min early (Dec 7, 9, 16); exit-day re-entry (Dec 14) | Open (known; rule questions for C, small) |
| Thin/holiday strikes: C2 XLV (Dec 10), D DIA (Dec 7, 11) | Open (rules). Next week: Dec 31 expirations, Jan 1 closed |
| 12:38 backup ran ~1 minute (Dec 17) | Open: still untested on a B/C signal day |
| D Wild 3 PM slot missed (Dec 18) | Watch: no miss since (144/144 this week) |
| E can't buy 5 of its 10 names (Dec 11) | Open (#22 failed; E plans only names that fit) |
| Housekeeping: timer-test.yml, research-*.yml (5 manual jobs), 3 stuck queued runs (Dec 7) | Open, C's call |

No new problem found this week.

## 5. Proposals for C (C decides in chat; nothing was changed)
1. **Retire B Loose** (from Dec 19, still open). Its probation cost test can't be passed; 0 wins in 4. Frees $5,000.
2. **Patient orders first (#18).** The robustness checks say fills, not signals, decide the lab now: C at the live $32
   round-trip cost is a coin flip (41% chance PF < 1), CW without its best 10 trades is 1.05, C2's new-ETF check
   loses at $18. A clone with a first limit better than mid and longer waits, measured live, is the most valuable test.
3. **Downtrend share part (#29) only with a crash guard.** The dip buy under the 200-day is now confirmed in a third
   period (1993-2005, all 18 versions profitable), but QQQ in 2000-02 lost 30-55% fully invested. If C wants it,
   evening research tests a guard first (#31), then C decides on a small paper part.
Keep CW as is; C2 stays on watch (same retire test).

## 6. Backlog changes
#14 (no new fills), #15 C2 Dec 26 line (6 new ETFs: keep on watch), #16 CW Dec 26 line (leave-best-out: keep),
#26 confirmed, #27 confirmed (crash caveat), #30 rejected, #29 updated; new #31 (1), #32 (2), #33 (2).

Paper trading only. Not financial advice.
